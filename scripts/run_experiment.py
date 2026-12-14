"""Locked experiment runner for the RIVF 2026 cross-sectional ranking benchmark.

Stages reproduce the recorded pipeline in order:

    data        panel construction, target definition, outer split boundaries
    experiment  seeded model execution for every market/horizon/fold/seed context
    metrics     date-level group metrics and their aggregations

The locked design is read from ``config/paper_config.yaml`` unchanged. The
``--smoke`` path reads ``config/smoke_config.yaml``, runs one fold and one seed
on the synthetic sample panel in ``data/sample/``, and exists only to check that
the code executes. It is not the reported experiment.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data import (  # noqa: E402
    file_records,
    load_config,
    make_outer_splits,
    prepare_panel,
    sha256,
    source_path,
    write_json,
)
from src.experiment import run_context  # noqa: E402
from src.legacy_models import ALL_METHODS  # noqa: E402
from src.metrics import (  # noqa: E402
    aggregate_metrics,
    equal_market_macro,
    evaluate_predictions,
)

STAGES = ("data", "experiment", "metrics", "all")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=STAGES, default="all")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="defaults to config/paper_config.yaml (locked design)",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="use config/smoke_config.yaml, one outer fold and one seed",
    )
    return parser.parse_args()


def resolve_config(args: argparse.Namespace) -> tuple[Path, dict]:
    if args.config is not None:
        path = args.config if args.config.is_absolute() else ROOT / args.config
    elif args.smoke:
        path = ROOT / "config" / "smoke_config.yaml"
    else:
        path = ROOT / "config" / "paper_config.yaml"
    return path, load_config(path)


def stage_data(config: dict, config_path: Path, output: Path) -> dict:
    started = time.perf_counter()
    panel, groups = prepare_panel(config)
    splits = make_outer_splits(panel, config)
    output.mkdir(parents=True, exist_ok=True)
    panel_path = output / "cross_sectional_targets.parquet"
    groups_path = output / "ranking_groups.csv"
    splits_path = output / "outer_splits.csv"
    panel.to_parquet(panel_path, index=False)
    groups.to_csv(groups_path, index=False, lineterminator="\n")
    splits.to_csv(splits_path, index=False, lineterminator="\n")

    invariant = (
        panel.groupby(["market", "date", "horizon"])["target_excess_return"]
        .mean()
        .abs()
        .max()
    )
    if float(invariant) > 1e-12:
        raise ValueError("group mean excess return is not zero")
    manifest = {
        "status": "completed",
        "design_lock_sha256": sha256(config_path),
        "target_formula": (
            "future stock return minus equal-weight future same-market return"
        ),
        "rank_group": ["market", "date", "horizon"],
        "rows": len(panel),
        "groups": len(groups),
        "markets": sorted(panel["market"].unique().tolist()),
        "horizons": sorted(int(value) for value in panel["horizon"].unique()),
        "date_start": panel["date"].min(),
        "date_end": panel["date"].max(),
        "minimum_group_assets": int(groups["assets"].min()),
        "maximum_abs_group_mean_excess_return": float(invariant),
        "source_files": file_records(
            [source_path(str(market), config) for market in config["data"]["markets"]]
        ),
        "created_files": file_records([panel_path, groups_path, splits_path]),
        "environment": {"python": sys.version, "platform": platform.platform()},
        "runtime_seconds": time.perf_counter() - started,
    }
    write_json(output / "target_manifest.json", manifest)
    return manifest


def stage_experiment(
    config: dict, config_path: Path, output: Path, *, smoke: bool
) -> dict:
    manifest_path = output / "target_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"{manifest_path} is missing; run --stage data first")
    target_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    design_hash = sha256(config_path)
    if target_manifest["design_lock_sha256"] != design_hash:
        raise ValueError("targets were built under a different design lock")

    panel = pd.read_parquet(output / "cross_sectional_targets.parquet")
    for column in ["date", "future_date", "group_label_end_date"]:
        panel[column] = pd.to_datetime(panel[column]).dt.normalize()
    splits = pd.read_csv(
        output / "outer_splits.csv", parse_dates=["test_start", "test_end"]
    )
    seeds = [int(config["validation"]["seeds"][0])] if smoke else [
        int(seed) for seed in config["validation"]["seeds"]
    ]
    contexts = 0
    started = time.perf_counter()
    for market in config["data"]["markets"]:
        market_predictions: list[pd.DataFrame] = []
        audits: list[dict] = []
        market_splits = (
            splits[splits["market"].eq(market)]
            .sort_values(["horizon", "outer_fold"])
            .head(2 if smoke else None)
        )
        for _, split in market_splits.iterrows():
            for seed in seeds:
                predictions, audit = run_context(
                    panel, split, seed=seed, config=config
                )
                market_predictions.append(predictions)
                audits.append(audit)
                contexts += 1
                print(
                    json.dumps(
                        {
                            "market": market,
                            "horizon": int(split["horizon"]),
                            "outer_fold": int(split["outer_fold"]),
                            "seed": seed,
                            "test_groups": audit["test_groups"],
                            "prediction_rows": len(predictions),
                        }
                    ),
                    flush=True,
                )
        market_dir = output / "predictions" / f"market={market}"
        market_dir.mkdir(parents=True, exist_ok=True)
        pd.concat(market_predictions, ignore_index=True).to_parquet(
            market_dir / "predictions.parquet", index=False
        )
        pd.DataFrame(audits).to_csv(
            market_dir / "context_audit.csv", index=False, lineterminator="\n"
        )
    return {
        "status": "completed",
        "contexts": contexts,
        "methods": ALL_METHODS,
        "runtime_seconds": time.perf_counter() - started,
    }


def stage_metrics(config: dict, output: Path) -> dict:
    frames = [
        pd.read_parquet(path)
        for path in sorted((output / "predictions").glob("market=*/predictions.parquet"))
    ]
    if not frames:
        raise FileNotFoundError("no prediction files; run --stage experiment first")
    predictions = pd.concat(frames, ignore_index=True)
    group_frame = evaluate_predictions(predictions)
    metrics_dir = output / "metrics"
    metrics_dir.mkdir(parents=True, exist_ok=True)
    group_frame.to_csv(
        metrics_dir / "group_metrics.csv", index=False, lineterminator="\n"
    )
    aggregate_metrics(group_frame, ["market", "horizon"]).to_csv(
        metrics_dir / "metrics_by_market_horizon.csv", index=False, lineterminator="\n"
    )
    aggregate_metrics(group_frame, ["market"]).to_csv(
        metrics_dir / "metrics_by_market.csv", index=False, lineterminator="\n"
    )
    if group_frame["seed"].nunique() > 1:
        aggregate_metrics(group_frame, ["seed"]).to_csv(
            metrics_dir / "metrics_by_seed.csv", index=False, lineterminator="\n"
        )
        aggregate_metrics(group_frame, ["outer_fold"]).to_csv(
            metrics_dir / "metrics_by_fold.csv", index=False, lineterminator="\n"
        )
    equal_market_macro(group_frame).to_csv(
        metrics_dir / "metrics_macro_equal_market.csv",
        index=False,
        lineterminator="\n",
    )
    return {
        "status": "completed",
        "group_rows": len(group_frame),
        "methods": int(group_frame["method"].nunique()),
        "markets": int(group_frame["market"].nunique()),
        "seeds": int(group_frame["seed"].nunique()),
    }


def main() -> int:
    args = parse_args()
    config_path, config = resolve_config(args)
    output = args.output if args.output.is_absolute() else ROOT / args.output
    payload: dict[str, object] = {
        "config": str(config_path.relative_to(ROOT)),
        "config_sha256": sha256(config_path),
        "smoke": args.smoke,
    }
    stages = ["data", "experiment", "metrics"] if args.stage == "all" else [args.stage]
    for stage in stages:
        if stage == "data":
            payload["data"] = stage_data(config, config_path, output)
        elif stage == "experiment":
            payload["experiment"] = stage_experiment(
                config, config_path, output, smoke=args.smoke
            )
        else:
            payload["metrics"] = stage_metrics(config, output)
    print(json.dumps(payload, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

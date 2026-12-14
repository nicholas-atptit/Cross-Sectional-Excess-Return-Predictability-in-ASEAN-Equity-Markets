"""Recompute the three inference families reported in the paper.

The frozen record is ``results/inference/CANONICAL_INFERENCE.csv`` (83 rows):

* ``zero_68``                -- 68 predictability-against-zero tests, 20,000
                               horizon-aware circular moving-block replicates,
                               one Benjamini-Hochberg family over all 68 tests;
* ``paired_5_candidates``    -- five candidate-minus-baseline macro comparisons,
                               5,000 paired replicates, one BH family;
* ``paired_10_market_horizon`` -- the selected pair in ten market-horizon cells,
                               5,000 paired replicates, one BH family.

Every input is the published date-level metric file
``results/metrics/group_metrics.csv``: one Rank IC per
market/horizon/fold/seed/date/method, with no security identifiers and no
prices. Run::

    python scripts/reproduce_inference.py --verify

The zero family is written with the seed schedule of the canonical frozen
implementation and must reproduce the archived file byte for byte. The paired
families are compared numerically against the frozen record.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MARKETS = ["ID", "MY", "TH", "VN", "PH"]
HORIZONS = [20, 40]
FOLDS = [0, 1, 2, 3]
SEEDS = [11, 23, 37, 53, 71]
BASELINE = "HISTORICAL_MEAN_EXCESS_RETURN"
CANDIDATES = [
    "POOLED_RIDGE_RANKER",
    "PAIRWISE_LOGISTIC_RANKER",
    "LGBM_LAMBDARANK",
    "POOLED_LGBM_RANK_REGRESSION",
    "SIMPLE_RANK_ENSEMBLE",
]
SELECTED = "POOLED_LGBM_RANK_REGRESSION"
ZERO_BASE_SEED = 20_260_730
PAIRED_BASE_SEED = 20_260_729
ZERO_REPLICATES = 20_000
PAIRED_REPLICATES = 5_000
BLOCK_LENGTH = 2
FROZEN_ZERO_SHA256 = "7791b2f5f1a73536785b9f58fee276a5fe9a141318dc5453b90dc3a63c05e4f0"
# Platform-tolerant bands, measured by rebuilding the zero family under three
# independently salted seed streams on the reference machine: the maximum drift
# across all 68 rows was 3.32e-3 for interval endpoints and 9.52e-3 for adjusted
# p-values, with point estimates bit-identical and every BH decision unchanged.
# The bands are roughly 1.5x and 2x those observed maxima.
CI_BAND = 5e-3
P_BAND = 2e-2


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stable_seed(label: str, base: int) -> int:
    digest = hashlib.sha256(label.encode("utf-8")).digest()
    return int((base + int.from_bytes(digest[:4], "big")) % (2**32 - 1))


def circular(values: np.ndarray, replicates: int, block: int, seed: int) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        raise ValueError("moving-block bootstrap requires at least two values")
    blocks = int(np.ceil(len(values) / block))
    rng = np.random.default_rng(int(seed))
    starts = rng.integers(0, len(values), size=(replicates, blocks))
    offsets = np.arange(block, dtype=int)
    indexes = (starts[:, :, None] + offsets[None, None, :]) % len(values)
    return values[indexes.reshape(replicates, -1)[:, : len(values)]].mean(axis=1)


def benjamini_hochberg(values) -> np.ndarray:
    raw = np.asarray(list(values), dtype=float)
    order = np.argsort(raw)
    output = np.empty(len(raw), dtype=float)
    running = 1.0
    for position in range(len(raw) - 1, -1, -1):
        running = min(running, raw[order[position]] * len(raw) / (position + 1))
        output[order[position]] = min(1.0, running)
    return output


def frame_fingerprint(frame: pd.DataFrame) -> str:
    columns = ["market", "horizon", "outer_fold", "date", "rank_ic"]
    ordered = frame[columns].sort_values(["market", "horizon", "outer_fold", "date"])
    return hashlib.sha256(
        ordered.to_csv(
            index=False, float_format="%.17g", date_format="%Y-%m-%d"
        ).encode("utf-8")
    ).hexdigest()


def read_metrics(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, parse_dates=["date"])
    required = {
        "market",
        "horizon",
        "outer_fold",
        "seed",
        "date",
        "method",
        "rank_ic",
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"metric file misses columns: {sorted(missing)}")
    if not np.isfinite(frame["rank_ic"]).all():
        raise ValueError("Rank IC contains non-finite values")
    return frame


def zero_test(
    frame: pd.DataFrame, method: str, scope_type: str, scope_value: str
) -> dict:
    market_draws = []
    for market_index, (_, market_frame) in enumerate(
        frame.sort_values(["market", "horizon", "date"]).groupby("market", sort=True)
    ):
        cell_draws, weights = [], []
        for cell_index, (_, cell_frame) in enumerate(
            market_frame.groupby("horizon", sort=True)
        ):
            values = cell_frame.sort_values("date")["rank_ic"].to_numpy(dtype=float)
            label = (
                f"{method}|{scope_type}|{scope_value}|{frame_fingerprint(frame)}"
                f"|market={market_index}|cell={cell_index}"
            )
            cell_draws.append(
                circular(
                    values,
                    ZERO_REPLICATES,
                    BLOCK_LENGTH,
                    stable_seed(label, ZERO_BASE_SEED),
                )
            )
            weights.append(len(values))
        market_draws.append(
            np.average(
                np.column_stack(cell_draws), axis=1, weights=np.asarray(weights, float)
            )
        )
    draws = np.mean(np.column_stack(market_draws), axis=1)
    observed = float(frame.groupby("market")["rank_ic"].mean().mean())
    centered = draws - observed
    return {
        "analysis_id": f"{method}|{scope_type}|{scope_value}",
        "method": method,
        "scope_type": scope_type,
        "scope_value": str(scope_value),
        "frame_fingerprint": frame_fingerprint(frame),
        "macro_mean_rank_ic": observed,
        "ci_low": float(np.quantile(draws, 0.025)),
        "ci_high": float(np.quantile(draws, 0.975)),
        "raw_p_value": float(
            (np.count_nonzero(np.abs(centered) >= abs(observed)) + 1)
            / (ZERO_REPLICATES + 1)
        ),
        "market_count": int(frame["market"].nunique()),
        "horizon_count": int(frame["horizon"].nunique()),
        "date_observations": int(len(frame)),
        "positive_ic_observations": int((frame["rank_ic"] > 0).sum()),
        "positive_ic_date_rate": float((frame["rank_ic"] > 0).mean()),
        "bootstrap_replicates": ZERO_REPLICATES,
        "block_lengths": "20:2;40:2",
        "bootstrap_seed": ZERO_BASE_SEED,
        "resampling_grain": "market_horizon_date_series",
        "aggregation_grain": (
            "equal_market_mean_of_observation_count_weighted_horizon_means"
        ),
    }


def build_zero_family(metrics: pd.DataFrame, methods: list[str]) -> pd.DataFrame:
    rows: list[dict] = []
    for method in methods:
        method_rows = metrics[metrics["method"].eq(method)]
        aggregate = method_rows.groupby(
            ["market", "horizon", "outer_fold", "date"], as_index=False
        ).agg(rank_ic=("rank_ic", "mean"))
        horizon_means = (
            aggregate.groupby(["market", "horizon"])["rank_ic"]
            .mean()
            .groupby("horizon")
            .mean()
        )
        best_horizon = int(horizon_means.idxmax())
        scopes = [("overall", "all", aggregate)]
        scopes += [
            ("market", market, aggregate[aggregate["market"].eq(market)])
            for market in MARKETS
        ]
        scopes += [
            ("horizon", str(horizon), aggregate[aggregate["horizon"].eq(horizon)])
            for horizon in HORIZONS
        ]
        scopes += [
            (
                "market_horizon",
                f"{market}|{horizon}",
                aggregate[
                    aggregate["market"].eq(market) & aggregate["horizon"].eq(horizon)
                ],
            )
            for market in MARKETS
            for horizon in HORIZONS
        ]
        scopes += [
            ("fold", str(fold), aggregate[aggregate["outer_fold"].eq(fold)])
            for fold in FOLDS
        ]
        scopes += [
            (
                "seed",
                str(seed),
                method_rows[method_rows["seed"].eq(seed)][
                    ["market", "horizon", "outer_fold", "date", "rank_ic"]
                ],
            )
            for seed in SEEDS
        ]
        scopes += [
            ("excluding_thailand", "exclude_TH", aggregate[aggregate["market"] != "TH"])
        ]
        scopes += [
            (
                "excluding_best_horizon",
                f"exclude_{best_horizon}",
                aggregate[aggregate["horizon"] != best_horizon],
            )
        ]
        scopes += [
            (
                "leave_one_market_out",
                f"exclude_{market}",
                aggregate[aggregate["market"] != market],
            )
            for market in MARKETS
        ]
        rows.extend(
            zero_test(frame, method, scope_type, scope_value)
            for scope_type, scope_value, frame in scopes
        )
    result = (
        pd.DataFrame(rows)
        .sort_values(["method", "scope_type", "scope_value"])
        .reset_index(drop=True)
    )
    result["adjusted_p_value_bh"] = benjamini_hochberg(
        result["raw_p_value"].to_numpy(float)
    )
    result["ci_excludes_zero_positive"] = result["ci_low"] > 0
    result["significant_raw_0_05"] = result["raw_p_value"] < 0.05
    result["significant_bh_0_05"] = result["adjusted_p_value_bh"] < 0.05
    return result


def seed_mean_frame(metrics: pd.DataFrame) -> pd.DataFrame:
    selected = metrics[metrics["method"].isin(CANDIDATES + [BASELINE])]
    wide = (
        selected.pivot_table(
            index=["market", "horizon", "outer_fold", "seed", "date"],
            columns="method",
            values="rank_ic",
            aggfunc="first",
        )
        .reset_index()
    )
    return wide.groupby(
        ["market", "horizon", "outer_fold", "date"], as_index=False
    ).agg({method: "mean" for method in CANDIDATES + [BASELINE]})


def build_paired_family(seed_mean: pd.DataFrame) -> pd.DataFrame:
    rows = [
        paired_macro(seed_mean, candidate, index)
        for index, candidate in enumerate(CANDIDATES)
    ]
    pair = pd.DataFrame(rows)
    pair["adjusted_p_value_bh"] = benjamini_hochberg(pair["empirical_p_value"])
    return pair


def paired_macro(seed_mean: pd.DataFrame, candidate: str, candidate_index: int) -> dict:
    """One candidate minus the baseline, equal-market macro, 5,000 replicates.

    The archived implementation advances the base seed by the candidate index:
    ``20260729 + candidate_index*1009 + market_index*1009 + cell_index*9176 +
    sum(ord(market))``.
    """
    diffs = seed_mean[["market", "horizon", "outer_fold", "date"]].copy()
    diffs["difference"] = seed_mean[candidate] - seed_mean[BASELINE]
    base = PAIRED_BASE_SEED + candidate_index * 1009
    market_draws = []
    for market_index, (market, market_frame) in enumerate(
        diffs.sort_values(["market", "date"]).groupby("market", sort=True)
    ):
        cell_draws, weights = [], []
        for cell_index, (_, cell_frame) in enumerate(
            market_frame.groupby("horizon", sort=True)
        ):
            values = cell_frame.sort_values("date")["difference"].to_numpy(float)
            cell_draws.append(
                circular(
                    values,
                    PAIRED_REPLICATES,
                    BLOCK_LENGTH,
                    base
                    + market_index * 1009
                    + cell_index * 9176
                    + sum(map(ord, market)),
                )
            )
            weights.append(len(values))
        market_draws.append(
            np.average(
                np.column_stack(cell_draws), axis=1, weights=np.asarray(weights, float)
            )
        )
    draws = np.mean(np.column_stack(market_draws), axis=1)
    observed = float(diffs.groupby("market")["difference"].mean().mean())
    p_value = 2.0 * min(
        (np.count_nonzero(draws <= 0) + 1) / (PAIRED_REPLICATES + 1),
        (np.count_nonzero(draws >= 0) + 1) / (PAIRED_REPLICATES + 1),
    )
    return {
        "candidate": candidate,
        "baseline": BASELINE,
        "groups": int(diffs[["market", "horizon", "date"]].drop_duplicates().shape[0]),
        "mean_difference": observed,
        "ci_low": float(np.quantile(draws, 0.025)),
        "ci_high": float(np.quantile(draws, 0.975)),
        "empirical_p_value": float(min(1.0, p_value)),
    }


def build_cell_family(seed_mean: pd.DataFrame) -> pd.DataFrame:
    diffs = seed_mean[["market", "horizon", "outer_fold", "date"]].copy()
    diffs["difference"] = seed_mean[SELECTED] - seed_mean[BASELINE]
    records = []
    for market, horizon in sorted(
        {(market, int(horizon)) for market, horizon in zip(diffs["market"], diffs["horizon"])}
    ):
        frame = diffs[diffs["market"].eq(market) & diffs["horizon"].eq(horizon)]
        values = frame.sort_values("date")["difference"].to_numpy(float)
        draws = circular(
            values,
            PAIRED_REPLICATES,
            BLOCK_LENGTH,
            PAIRED_BASE_SEED + len(records) * 1009 + horizon + sum(map(ord, market)),
        )
        p_value = 2.0 * min(
            (np.count_nonzero(draws <= 0) + 1) / (PAIRED_REPLICATES + 1),
            (np.count_nonzero(draws >= 0) + 1) / (PAIRED_REPLICATES + 1),
        )
        records.append(
            {
                "market": market,
                "horizon": horizon,
                "groups": len(values),
                "mean_difference": float(values.mean()),
                "ci_low": float(np.quantile(draws, 0.025)),
                "ci_high": float(np.quantile(draws, 0.975)),
                "empirical_p_value": float(min(1.0, p_value)),
            }
        )
    cell = pd.DataFrame(records)
    cell["adjusted_p_value_bh"] = benjamini_hochberg(cell["empirical_p_value"])
    return cell


def compare(
    frozen: pd.DataFrame,
    family: str,
    frame: pd.DataFrame,
    mapping: dict[str, dict[str, str]],
    tolerance: float = 1e-10,
) -> list[str]:
    problems: list[str] = []
    subset = frozen[frozen["family"].eq(family)].set_index("inference_id")
    if len(subset) != len(frame):
        problems.append(f"{family}: expected {len(subset)} rows, got {len(frame)}")
    for row in frame.to_dict(orient="records"):
        identifier = mapping[family]["id"](row)
        if identifier not in subset.index:
            problems.append(f"{family}: missing frozen row {identifier}")
            continue
        target = subset.loc[identifier]
        for field, column in mapping[family]["fields"].items():
            left = float(row[field])
            right = float(target[column])
            if abs(left - right) > tolerance:
                problems.append(
                    f"{family}: {identifier} {field} {left!r} != frozen {right!r}"
                )
    return problems


def compare_platform_tolerant(
    frozen: pd.DataFrame,
    family: str,
    frame: pd.DataFrame,
    mapping: dict[str, dict[str, str]],
    *,
    ci_tolerance: float,
    p_tolerance: float,
) -> list[str]:
    """Compare without assuming an identical bootstrap stream.

    The zero-family seed is derived from a fingerprint of the aggregated metric
    frame. Group means of five values are not bit-stable across summation
    implementations, so a platform can produce a different fingerprint, hence a
    different (equally valid) replicate stream. Point estimates and counts must
    still match exactly; interval endpoints and p-values must stay inside a band
    measured empirically by re-running with salted streams (see the module
    docstring).
    """
    problems: list[str] = []
    subset = frozen[frozen["family"].eq(family)].set_index("inference_id")
    if len(subset) != len(frame):
        problems.append(f"{family}: expected {len(subset)} rows, got {len(frame)}")
    decisions: list[bool] = []
    for row in frame.to_dict(orient="records"):
        identifier = mapping[family]["id"](row)
        if identifier not in subset.index:
            problems.append(f"{family}: missing frozen row {identifier}")
            continue
        target = subset.loc[identifier]
        for field, column in mapping[family]["fields"].items():
            left = float(row[field])
            right = float(target[column])
            if field in ("macro_mean_rank_ic", "mean_difference"):
                if abs(left - right) > 1e-12:
                    problems.append(
                        f"{family}: {identifier} {field} differs by {abs(left - right):.3e}; "
                        "point estimates must agree to 1e-12"
                    )
                continue
            tolerance = p_tolerance if "p_value" in field else ci_tolerance
            if abs(left - right) > tolerance:
                problems.append(
                    f"{family}: {identifier} {field} differs by {abs(left - right):.3e} "
                    f"(band {tolerance:.1e})"
                )
        if "adjusted_p_value_bh" in row and "bh_adjusted_p" in target:
            decisions.append(
                bool(row["adjusted_p_value_bh"] < 0.05)
                == bool(target["bh_adjusted_p"] < 0.05)
            )
    if decisions and not all(decisions):
        problems.append(f"{family}: BH significance decisions differ from the frozen record")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--metrics", type=Path, default=ROOT / "results" / "metrics" / "group_metrics.csv"
    )
    parser.add_argument(
        "--frozen",
        type=Path,
        default=ROOT / "results" / "inference" / "CANONICAL_INFERENCE.csv",
    )
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="strict comparison against the frozen record and the archived zero-family hash "
        "(passes only on a platform that reproduces the archived byte stream)",
    )
    parser.add_argument(
        "--verify-estimates",
        action="store_true",
        help="platform-tolerant comparison: estimates exact, intervals and p-values within a "
        "measured Monte Carlo band; used by continuous integration",
    )
    args = parser.parse_args()

    metrics = read_metrics(args.metrics)
    zero = build_zero_family(metrics, [SELECTED, BASELINE])
    seed_mean = seed_mean_frame(metrics)
    pair = build_paired_family(seed_mean)
    cell = build_cell_family(seed_mean)

    payload: dict[str, object] = {
        "metrics_sha256": sha256(args.metrics),
        "zero_rows": len(zero),
        "paired_rows": len(pair),
        "cell_rows": len(cell),
    }
    if args.output is not None:
        args.output.mkdir(parents=True, exist_ok=True)
        zero.to_csv(args.output / "zero_family.csv", index=False, lineterminator="\n")
        pair.to_csv(args.output / "paired_family.csv", index=False, lineterminator="\n")
        cell.to_csv(args.output / "cell_family.csv", index=False, lineterminator="\n")
        payload["zero_sha256"] = sha256(args.output / "zero_family.csv")
        payload["zero_matches_archive"] = payload["zero_sha256"] == FROZEN_ZERO_SHA256

    problems: list[str] = []
    if args.verify or args.verify_estimates:
        if args.output is None:
            temp = ROOT / "outputs" / "inference_reproduction"
            temp.mkdir(parents=True, exist_ok=True)
            zero.to_csv(temp / "zero_family.csv", index=False, lineterminator="\n")
            payload["zero_sha256"] = sha256(temp / "zero_family.csv")
            payload["zero_matches_archive"] = (
                payload["zero_sha256"] == FROZEN_ZERO_SHA256
            )
        frozen = pd.read_csv(args.frozen)
        mapping = {
            "zero_68": {
                "id": lambda row: row["analysis_id"],
                "fields": {
                    "macro_mean_rank_ic": "estimate",
                    "ci_low": "ci_lower",
                    "ci_high": "ci_upper",
                    "raw_p_value": "raw_p",
                },
            },
            "paired_5_candidates": {
                "id": lambda row: f"{row['candidate']}|paired_macro",
                "fields": {
                    "mean_difference": "estimate",
                    "ci_low": "ci_lower",
                    "ci_high": "ci_upper",
                },
            },
            "paired_10_market_horizon": {
                "id": lambda row: f"{row['market']}|{row['horizon']}|paired_cell",
                "fields": {
                    "mean_difference": "estimate",
                    "ci_low": "ci_lower",
                    "ci_high": "ci_upper",
                },
            },
        }
        if args.verify_estimates:
            payload["comparison"] = "platform_tolerant"
            payload["tolerance"] = {"interval_endpoint": CI_BAND, "p_value": P_BAND}
            for family, frame in (
                ("zero_68", zero),
                ("paired_5_candidates", pair),
                ("paired_10_market_horizon", cell),
            ):
                problems += compare_platform_tolerant(
                    frozen,
                    family,
                    frame,
                    mapping,
                    ci_tolerance=CI_BAND,
                    p_tolerance=P_BAND,
                )
        else:
            problems += compare(frozen, "zero_68", zero, mapping)
            problems += compare(frozen, "paired_5_candidates", pair, mapping)
            problems += compare(frozen, "paired_10_market_horizon", cell, mapping)
        if args.verify and not payload.get("zero_matches_archive"):
            problems.append(
                "zero family does not reproduce the archived SHA-256 "
                f"{FROZEN_ZERO_SHA256}"
            )
        payload["verification"] = "PASS" if not problems else "FAIL"
        payload["problems"] = problems[:20]

    print(json.dumps(payload, indent=2, default=str))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())

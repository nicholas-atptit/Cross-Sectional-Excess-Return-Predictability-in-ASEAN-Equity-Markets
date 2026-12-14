from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pandas as pd

from .data import select_test_rows, select_training_rows
from .legacy_models import ALL_METHODS, fit_and_score


PREDICTION_COLUMNS = [
    "market",
    "ticker",
    "date",
    "future_date",
    "horizon",
    "outer_fold",
    "seed",
    "target_excess_return",
    "target_rank",
    "relevance_grade",
    "future_return",
    "market_future_return",
    "method",
    "score",
]


def run_context(
    panel: pd.DataFrame,
    split: pd.Series,
    *,
    seed: int,
    config: dict[str, Any],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    started = time.perf_counter()
    market = str(split["market"])
    horizon = int(split["horizon"])
    fold = int(split["outer_fold"])
    test_start = pd.Timestamp(split["test_start"])
    train = select_training_rows(
        panel,
        horizon=horizon,
        test_start=test_start,
        config=config,
    )
    test = select_test_rows(panel, split)
    if train["group_label_end_date"].max() >= test["date"].min():
        raise ValueError("outer context contains an unmatured training label")
    scores, diagnostics = fit_and_score(
        train,
        test,
        seed=int(seed),
        target_market=market,
        config=config,
    )
    rows: list[pd.DataFrame] = []
    base = test[
        [
            "market",
            "ticker",
            "date",
            "future_date",
            "horizon",
            "target_excess_return",
            "target_rank",
            "relevance_grade",
            "future_return",
            "market_future_return",
        ]
    ].copy()
    base["outer_fold"] = fold
    base["seed"] = int(seed)
    for method in ALL_METHODS:
        frame = base.copy()
        frame["method"] = method
        frame["score"] = scores[method]
        rows.append(frame)
    predictions = pd.concat(rows, ignore_index=True)[PREDICTION_COLUMNS]
    if predictions.duplicated(
        [
            "market",
            "ticker",
            "date",
            "horizon",
            "outer_fold",
            "seed",
            "method",
        ]
    ).any():
        raise ValueError("duplicate long-form prediction keys")
    audit = {
        "market": market,
        "horizon": horizon,
        "outer_fold": fold,
        "seed": int(seed),
        "test_start": test_start,
        "test_end": pd.Timestamp(split["test_end"]),
        "training_rows": diagnostics.training_rows,
        "training_groups": diagnostics.training_groups,
        "training_markets": diagnostics.training_markets,
        "training_max_label_end_date": train["group_label_end_date"].max(),
        "test_rows": len(test),
        "test_groups": test["date"].nunique(),
        "methods": len(ALL_METHODS),
        "prediction_rows": len(predictions),
        "pairwise_rows": diagnostics.pairwise_rows,
        "maturity_passed": bool(
            train["group_label_end_date"].max() < test["date"].min()
        ),
        "runtime_seconds": time.perf_counter() - started,
    }
    return predictions, audit


def write_market_run(
    output_dir: Path,
    *,
    predictions: list[pd.DataFrame],
    audits: list[dict[str, Any]],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    combined = pd.concat(predictions, ignore_index=True)
    combined.to_parquet(output_dir / "predictions.parquet", index=False)
    pd.DataFrame(audits).to_csv(output_dir / "context_audit.csv", index=False)

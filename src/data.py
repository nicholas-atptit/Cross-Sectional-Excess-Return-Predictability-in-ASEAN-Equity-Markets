from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT
# Publication adaptation (the only change to this file): the archived project
# lived at <repository>/papers/paper_05_cross_sectional_ranking and is published
# at the repository root, so the data root is the repository itself and the
# locked source pattern keeps a leading archive prefix that is stripped here.
REPOSITORY_ROOT = ROOT
ARCHIVE_PREFIX = "papers/paper_05_cross_sectional_ranking/"

RAW_FEATURES = [
    "momentum_20",
    "momentum_60",
    "momentum_120",
    "reversal_5",
    "historical_mean_excess_return_252",
    "volatility_20",
    "volatility_60",
    "beta_60",
    "residual_momentum_60",
]
MODEL_FEATURES = [f"{name}_rank" for name in RAW_FEATURES]
GROUP_KEYS = ["market", "date", "horizon"]


def load_config(path: str | Path = PROJECT / "config" / "paper_config.yaml") -> dict[str, Any]:
    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = ROOT / resolved
    payload = yaml.safe_load(resolved.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("design lock must contain a mapping")
    return payload


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8"
    )


def source_path(market: str, config: dict[str, Any]) -> Path:
    pattern = str(config["data"]["source_pattern"])
    if pattern.startswith(ARCHIVE_PREFIX):
        pattern = pattern[len(ARCHIVE_PREFIX) :]
    root = Path(os.environ.get("ASEAN_DATA_ROOT", str(REPOSITORY_ROOT)))
    return root / pattern.format(market=market)


def _rolling_mean(
    frame: pd.DataFrame, column: str, window: int, minimum: int
) -> pd.Series:
    return frame.groupby("ticker", sort=False)[column].transform(
        lambda values: values.rolling(window, min_periods=minimum).mean()
    )


def _rolling_std(
    frame: pd.DataFrame, column: str, window: int, minimum: int
) -> pd.Series:
    return frame.groupby("ticker", sort=False)[column].transform(
        lambda values: values.rolling(window, min_periods=minimum).std()
    )


def build_market_features(market: str, config: dict[str, Any]) -> pd.DataFrame:
    path = source_path(market, config)
    frame = pd.read_parquet(path)
    required = {"market", "ticker", "date", "adj_close"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"{market} source misses columns: {sorted(missing)}")
    work = frame[["market", "ticker", "date", "adj_close"]].copy()
    work["date"] = pd.to_datetime(work["date"], errors="coerce").dt.normalize()
    work["adj_close"] = pd.to_numeric(work["adj_close"], errors="coerce")
    work = (
        work.dropna(subset=["date", "adj_close"])
        .sort_values(["ticker", "date"])
        .reset_index(drop=True)
    )
    if work.duplicated(["market", "ticker", "date"]).any():
        raise ValueError(f"{market} contains duplicate market/ticker/date rows")
    ticker = work.groupby("ticker", sort=False, group_keys=False)
    work["return_1"] = ticker["adj_close"].pct_change(fill_method=None)
    for window in (5, 20, 60, 120):
        work[f"return_{window}"] = ticker["adj_close"].pct_change(
            window, fill_method=None
        )
    work["momentum_20"] = work["return_20"]
    work["momentum_60"] = work["return_60"]
    work["momentum_120"] = work["return_120"]
    work["reversal_5"] = -work["return_5"]
    work["volatility_20"] = _rolling_std(work, "return_1", 20, 10)
    work["volatility_60"] = _rolling_std(work, "return_1", 60, 30)

    daily = (
        work.groupby(["market", "date"], as_index=False)
        .agg(market_return_1=("return_1", "mean"))
        .sort_values(["market", "date"])
    )
    daily["_market_proxy"] = (
        1.0 + daily["market_return_1"].fillna(0.0)
    ).groupby(daily["market"]).cumprod()
    daily["market_momentum_60"] = daily.groupby("market", sort=False)[
        "_market_proxy"
    ].pct_change(60, fill_method=None)
    work = work.merge(
        daily[["market", "date", "market_return_1", "market_momentum_60"]],
        on=["market", "date"],
        how="left",
        validate="many_to_one",
    )
    work["daily_excess_return"] = work["return_1"] - work["market_return_1"]
    work["historical_mean_excess_return_252"] = _rolling_mean(
        work, "daily_excess_return", 252, 60
    )

    work["_stock_market_product"] = work["return_1"] * work["market_return_1"]
    work["_market_square"] = work["market_return_1"] ** 2
    mean_xy = _rolling_mean(work, "_stock_market_product", 60, 30)
    mean_x = _rolling_mean(work, "return_1", 60, 30)
    mean_m = _rolling_mean(work, "market_return_1", 60, 30)
    mean_m2 = _rolling_mean(work, "_market_square", 60, 30)
    denominator = (mean_m2 - mean_m**2).replace(0.0, np.nan)
    work["beta_60"] = (mean_xy - mean_x * mean_m) / denominator
    work["residual_momentum_60"] = (
        work["momentum_60"] - work["beta_60"] * work["market_momentum_60"]
    )

    pieces: list[pd.DataFrame] = []
    minimum_assets = int(config["data"]["minimum_group_assets"])
    for horizon in config["data"]["horizons"]:
        horizon = int(horizon)
        target = work.copy()
        grouped = target.groupby("ticker", sort=False, group_keys=False)
        target["future_adj_close"] = grouped["adj_close"].shift(-horizon)
        target["future_date"] = grouped["date"].shift(-horizon)
        target["future_return"] = (
            target["future_adj_close"] / target["adj_close"] - 1.0
        )
        target["horizon"] = horizon
        target = target.dropna(
            subset=["future_adj_close", "future_date", "future_return"]
        ).copy()
        target["group_size"] = target.groupby(GROUP_KEYS)[
            "ticker"
        ].transform("size")
        target = target[target["group_size"] >= minimum_assets].copy()
        target["market_future_return"] = target.groupby(GROUP_KEYS)[
            "future_return"
        ].transform("mean")
        target["target_excess_return"] = (
            target["future_return"] - target["market_future_return"]
        )
        target["target_rank"] = target.groupby(GROUP_KEYS)[
            "target_excess_return"
        ].rank(method="average", pct=True)
        grades = np.floor(
            np.clip(target["target_rank"].to_numpy() - 1.0e-12, 0.0, 1.0)
            * int(config["target"]["relevance_grades"])
        )
        target["relevance_grade"] = np.clip(
            grades, 0, int(config["target"]["relevance_grades"]) - 1
        ).astype("int8")
        target["group_label_end_date"] = target.groupby(GROUP_KEYS)[
            "future_date"
        ].transform("max")
        for feature in RAW_FEATURES:
            values = pd.to_numeric(target[feature], errors="coerce").replace(
                [np.inf, -np.inf], np.nan
            )
            medians = values.groupby(
                [target["market"], target["date"], target["horizon"]]
            ).transform("median")
            filled = values.fillna(medians)
            target[feature] = filled
            target[f"{feature}_rank"] = (
                filled.groupby(
                    [target["market"], target["date"], target["horizon"]]
                ).rank(method="average", pct=True)
                - 0.5
            ).fillna(0.0)
        target = target.dropna(subset=MODEL_FEATURES).copy()
        pieces.append(target)
    output = pd.concat(pieces, ignore_index=True)
    output["date"] = pd.to_datetime(output["date"]).dt.normalize()
    output["future_date"] = pd.to_datetime(output["future_date"]).dt.normalize()
    output["group_label_end_date"] = pd.to_datetime(
        output["group_label_end_date"]
    ).dt.normalize()
    if output.duplicated(["market", "ticker", "date", "horizon"]).any():
        raise ValueError(f"{market} contains duplicate target rows")
    if (output["future_date"] <= output["date"]).any():
        raise ValueError(f"{market} contains non-future target dates")
    return output.sort_values(
        ["horizon", "date", "ticker"]
    ).reset_index(drop=True)


def prepare_panel(config: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    pieces = [
        build_market_features(str(market), config)
        for market in config["data"]["markets"]
    ]
    panel = pd.concat(pieces, ignore_index=True)
    group_audit = (
        panel.groupby(GROUP_KEYS, as_index=False)
        .agg(
            assets=("ticker", "size"),
            future_return_mean=("future_return", "mean"),
            market_future_return=("market_future_return", "first"),
            excess_return_mean=("target_excess_return", "mean"),
            target_rank_min=("target_rank", "min"),
            target_rank_max=("target_rank", "max"),
            label_end_date=("group_label_end_date", "max"),
        )
        .sort_values(GROUP_KEYS)
        .reset_index(drop=True)
    )
    return panel, group_audit


def make_outer_splits(
    panel: pd.DataFrame, config: dict[str, Any]
) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    folds = int(config["validation"]["outer_folds"])
    window = int(config["validation"]["outer_test_window_dates"])
    for market in config["data"]["markets"]:
        for horizon_value in config["data"]["horizons"]:
            horizon = int(horizon_value)
            subset = panel[
                panel["market"].eq(market) & panel["horizon"].eq(horizon)
            ]
            dates = np.asarray(sorted(subset["date"].unique()), dtype="datetime64[ns]")
            required = folds * window
            if len(dates) < required:
                raise ValueError(
                    f"{market} h={horizon} needs {required} dates, found {len(dates)}"
                )
            outer_dates = dates[-required:]
            for fold in range(folds):
                block = outer_dates[fold * window : (fold + 1) * window]
                evaluation = block[::horizon]
                if len(evaluation) < 3:
                    raise ValueError(
                        f"{market} h={horizon} fold={fold} has too few groups"
                    )
                records.append(
                    {
                        "market": market,
                        "horizon": horizon,
                        "outer_fold": fold,
                        "test_start": pd.Timestamp(block[0]),
                        "test_end": pd.Timestamp(block[-1]),
                        "raw_test_dates": len(block),
                        "evaluation_dates": len(evaluation),
                        "evaluation_date_values": "|".join(
                            pd.Timestamp(value).date().isoformat()
                            for value in evaluation
                        ),
                    }
                )
    return pd.DataFrame(records)


def evaluation_dates(split: pd.Series | dict[str, Any]) -> pd.DatetimeIndex:
    return pd.to_datetime(str(split["evaluation_date_values"]).split("|"))


def select_training_rows(
    panel: pd.DataFrame,
    *,
    horizon: int,
    test_start: pd.Timestamp,
    config: dict[str, Any],
) -> pd.DataFrame:
    eligible = panel[
        panel["horizon"].eq(int(horizon))
        & panel["group_label_end_date"].lt(pd.Timestamp(test_start))
    ].copy()
    stride = int(config["validation"]["training_group_stride"])
    maximum = int(config["validation"]["maximum_training_rows"])
    pieces: list[pd.DataFrame] = []
    per_market_cap = max(1, maximum // len(config["data"]["markets"]))
    for market in config["data"]["markets"]:
        market_frame = eligible[eligible["market"].eq(market)]
        dates = np.asarray(
            sorted(market_frame["date"].unique()), dtype="datetime64[ns]"
        )
        selected_dates = dates[::stride]
        sampled = market_frame[market_frame["date"].isin(selected_dates)]
        if len(sampled) > per_market_cap:
            retained_dates = np.asarray(
                sorted(sampled["date"].unique()), dtype="datetime64[ns]"
            )
            approximate_groups = max(
                1,
                int(
                    np.ceil(
                        per_market_cap
                        / max(float(sampled.groupby("date").size().mean()), 1.0)
                    )
                ),
            )
            sampled = sampled[
                sampled["date"].isin(retained_dates[-approximate_groups:])
            ]
        pieces.append(sampled)
    selected = pd.concat(pieces, ignore_index=True)
    if selected.empty:
        raise ValueError("training selection is empty")
    if selected["group_label_end_date"].max() >= pd.Timestamp(test_start):
        raise ValueError("training selection contains an unmatured label")
    return selected.sort_values(
        ["market", "date", "ticker"]
    ).reset_index(drop=True)


def select_test_rows(
    panel: pd.DataFrame,
    split: pd.Series | dict[str, Any],
) -> pd.DataFrame:
    dates = evaluation_dates(split)
    test = panel[
        panel["market"].eq(split["market"])
        & panel["horizon"].eq(int(split["horizon"]))
        & panel["date"].isin(dates)
    ].copy()
    if test.empty:
        raise ValueError("test selection is empty")
    return test.sort_values(["date", "ticker"]).reset_index(drop=True)


def file_records(paths: Iterable[Path]) -> list[dict[str, Any]]:
    return [
        {
            "path": path.relative_to(ROOT).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
        for path in paths
    ]

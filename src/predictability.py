from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd


FIXED_METHODS = (
    "POOLED_LGBM_RANK_REGRESSION",
    "HISTORICAL_MEAN_EXCESS_RETURN",
)
FIXED_MARKETS = ("ID", "MY", "TH", "VN", "PH")
FIXED_HORIZONS = (20, 40)
FIXED_FOLDS = (0, 1, 2, 3)
FIXED_SEEDS = (11, 23, 37, 53, 71)
GROUP_KEYS = ["market", "horizon", "outer_fold", "date"]
BOOTSTRAP_REPLICATES = 20_000
BOOTSTRAP_SEED = 20_260_730


@dataclass(frozen=True)
class ZeroTestResult:
    macro_mean_rank_ic: float
    median_rank_ic: float
    ci_low: float
    ci_high: float
    raw_p_value: float
    positive_ic_date_rate: float
    ic_information_ratio: float
    market_count: int
    horizon_count: int
    date_observations: int
    positive_ic_observations: int
    bootstrap_replicates: int
    block_lengths: str


def stable_seed(label: str, base_seed: int = BOOTSTRAP_SEED) -> int:
    digest = hashlib.sha256(label.encode("utf-8")).digest()
    offset = int.from_bytes(digest[:4], "big")
    return int((base_seed + offset) % (2**32 - 1))


def prepare_metric_rows(frame: pd.DataFrame) -> pd.DataFrame:
    required = {
        "method",
        "market",
        "horizon",
        "outer_fold",
        "seed",
        "date",
        "rank_ic",
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")
    selected = frame.loc[frame["method"].isin(FIXED_METHODS)].copy()
    selected["date"] = pd.to_datetime(selected["date"])
    duplicate_keys = [
        "method",
        "market",
        "horizon",
        "outer_fold",
        "seed",
        "date",
    ]
    if selected.duplicated(duplicate_keys).any():
        raise ValueError("duplicate method-market-horizon-fold-seed-date rows")
    if set(selected["method"]) != set(FIXED_METHODS):
        raise ValueError("one or more fixed methods are absent")
    if set(selected["market"]) != set(FIXED_MARKETS):
        raise ValueError("market coverage differs from the locked markets")
    if set(selected["horizon"].astype(int)) != set(FIXED_HORIZONS):
        raise ValueError("horizon coverage differs from the locked horizons")
    if set(selected["outer_fold"].astype(int)) != set(FIXED_FOLDS):
        raise ValueError("fold coverage differs from the locked folds")
    if set(selected["seed"].astype(int)) != set(FIXED_SEEDS):
        raise ValueError("seed coverage differs from the locked seeds")
    if not np.isfinite(selected["rank_ic"]).all():
        raise ValueError("Rank IC contains non-finite values")

    baseline = selected[
        selected["method"] == "HISTORICAL_MEAN_EXCESS_RETURN"
    ]
    baseline_spread = baseline.groupby(GROUP_KEYS, observed=True)[
        "rank_ic"
    ].agg(lambda values: float(values.max() - values.min()))
    if float(baseline_spread.max()) > 1e-15:
        raise ValueError("baseline Rank IC is not identical across seeds")
    return selected.sort_values(duplicate_keys).reset_index(drop=True)


def aggregate_locked_seeds(method_frame: pd.DataFrame) -> pd.DataFrame:
    return (
        method_frame.groupby(GROUP_KEYS, as_index=False, observed=True)
        .agg(rank_ic=("rank_ic", "mean"), seed_count=("seed", "nunique"))
        .sort_values(["market", "horizon", "date"])
        .reset_index(drop=True)
    )


def horizon_block_length(horizon: int) -> int:
    if int(horizon) not in FIXED_HORIZONS:
        raise ValueError(f"unlocked horizon: {horizon}")
    return 2


def circular_moving_block_means(
    values: np.ndarray,
    *,
    replicates: int,
    block_length: int,
    rng: np.random.Generator,
) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or len(values) < 2:
        raise ValueError("moving-block bootstrap requires at least two values")
    length = len(values)
    block_length = max(1, min(int(block_length), length))
    block_count = int(np.ceil(length / block_length))
    starts = rng.integers(0, length, size=(replicates, block_count))
    offsets = np.arange(block_length, dtype=int)
    indexes = (starts[:, :, None] + offsets[None, None, :]) % length
    samples = values[indexes.reshape(replicates, -1)[:, :length]]
    return samples.mean(axis=1)


def observed_statistics(frame: pd.DataFrame) -> dict[str, float | int]:
    if frame.empty:
        raise ValueError("cannot summarize an empty test frame")
    market_rows: list[dict[str, float]] = []
    for _, market_frame in frame.groupby("market", sort=True, observed=True):
        values = market_frame["rank_ic"].to_numpy(dtype=float)
        standard_deviation = float(np.std(values, ddof=1))
        information_ratio = (
            float(np.mean(values)) / standard_deviation
            if standard_deviation > 0
            else np.nan
        )
        market_rows.append(
            {
                "mean": float(np.mean(values)),
                "median": float(np.median(values)),
                "positive_rate": float(np.mean(values > 0.0)),
                "information_ratio": information_ratio,
            }
        )
    market_stats = pd.DataFrame(market_rows)
    return {
        "macro_mean_rank_ic": float(market_stats["mean"].mean()),
        "median_rank_ic": float(market_stats["median"].mean()),
        "positive_ic_date_rate": float(
            market_stats["positive_rate"].mean()
        ),
        "ic_information_ratio": float(
            market_stats["information_ratio"].mean()
        ),
        "market_count": int(frame["market"].nunique()),
        "horizon_count": int(frame["horizon"].nunique()),
        "date_observations": int(len(frame)),
        "positive_ic_observations": int(
            np.count_nonzero(frame["rank_ic"].to_numpy(dtype=float) > 0.0)
        ),
    }


def bootstrap_zero_test(
    frame: pd.DataFrame,
    *,
    label: str,
    replicates: int = BOOTSTRAP_REPLICATES,
    base_seed: int = BOOTSTRAP_SEED,
) -> ZeroTestResult:
    if replicates < 10_000:
        raise ValueError("at least 10,000 bootstrap replicates are required")
    stats = observed_statistics(frame)
    market_draws: list[np.ndarray] = []
    block_labels: set[str] = set()
    for market_index, (_, market_frame) in enumerate(
        frame.sort_values(["market", "horizon", "date"]).groupby(
            "market", sort=True, observed=True
        )
    ):
        cell_draws: list[np.ndarray] = []
        cell_weights: list[int] = []
        for cell_index, (horizon, cell_frame) in enumerate(
            market_frame.groupby("horizon", sort=True, observed=True)
        ):
            values = (
                cell_frame.sort_values("date")["rank_ic"].to_numpy(dtype=float)
            )
            block_length = horizon_block_length(int(horizon))
            block_labels.add(f"{int(horizon)}:{block_length}")
            rng = np.random.default_rng(
                stable_seed(
                    f"{label}|market={market_index}|cell={cell_index}",
                    base_seed,
                )
            )
            cell_draws.append(
                circular_moving_block_means(
                    values,
                    replicates=replicates,
                    block_length=block_length,
                    rng=rng,
                )
            )
            cell_weights.append(len(values))
        market_draws.append(
            np.average(
                np.column_stack(cell_draws),
                axis=1,
                weights=np.asarray(cell_weights, dtype=float),
            )
        )
    draws = np.mean(np.column_stack(market_draws), axis=1)
    observed = float(stats["macro_mean_rank_ic"])
    centered_error = draws - observed
    extreme = int(np.count_nonzero(np.abs(centered_error) >= abs(observed)))
    raw_p_value = float((extreme + 1.0) / (replicates + 1.0))
    return ZeroTestResult(
        macro_mean_rank_ic=observed,
        median_rank_ic=float(stats["median_rank_ic"]),
        ci_low=float(np.quantile(draws, 0.025)),
        ci_high=float(np.quantile(draws, 0.975)),
        raw_p_value=raw_p_value,
        positive_ic_date_rate=float(stats["positive_ic_date_rate"]),
        ic_information_ratio=float(stats["ic_information_ratio"]),
        market_count=int(stats["market_count"]),
        horizon_count=int(stats["horizon_count"]),
        date_observations=int(stats["date_observations"]),
        positive_ic_observations=int(
            stats["positive_ic_observations"]
        ),
        bootstrap_replicates=replicates,
        block_lengths=";".join(sorted(block_labels)),
    )


def benjamini_hochberg(values: Iterable[float]) -> np.ndarray:
    raw = np.asarray(list(values), dtype=float)
    if raw.ndim != 1 or len(raw) == 0:
        raise ValueError("BH adjustment requires at least one p-value")
    order = np.argsort(raw)
    ranked = raw[order]
    adjusted = np.empty_like(ranked)
    running = 1.0
    count = len(raw)
    for position in range(count - 1, -1, -1):
        running = min(
            running, ranked[position] * count / float(position + 1)
        )
        adjusted[position] = running
    output = np.empty_like(adjusted)
    output[order] = np.clip(adjusted, 0.0, 1.0)
    return output


def classify_predictability(results: pd.DataFrame) -> tuple[str, dict]:
    primary = results[results["scope_type"] == "overall"].set_index("method")
    exclude_th = results[
        results["scope_type"] == "excluding_thailand"
    ].set_index("method")
    exclude_best = results[
        results["scope_type"] == "excluding_best_horizon"
    ].set_index("method")
    lomo = results[results["scope_type"] == "leave_one_market_out"]

    method_primary_pass: dict[str, bool] = {}
    for method in FIXED_METHODS:
        row = primary.loc[method]
        method_primary_pass[method] = bool(
            row["macro_mean_rank_ic"] > 0.0
            and row["ci_low"] > 0.0
            and row["adjusted_p_value_bh"] < 0.05
            and row["positive_ic_date_rate"] > 0.50
        )
    full_checks = {
        "both_models_primary_pass": all(method_primary_pass.values()),
        "both_models_excluding_thailand_ci_low_above_zero": bool(
            (exclude_th["ci_low"] > 0.0).all()
        ),
        "both_models_excluding_best_horizon_ci_low_above_zero": bool(
            (exclude_best["ci_low"] > 0.0).all()
        ),
        "all_leave_one_market_out_ci_lows_above_zero": bool(
            len(lomo) == len(FIXED_METHODS) * len(FIXED_MARKETS)
            and (lomo["ci_low"] > 0.0).all()
        ),
    }
    if all(full_checks.values()):
        classification = "CROSS_SECTIONAL_PREDICTABILITY_SUPPORTED"
    elif any(method_primary_pass.values()):
        classification = "PARTIAL_PREDICTABILITY_SUPPORT"
    else:
        classification = "NO_PREDICTABILITY_EVIDENCE"
    return classification, {
        "method_primary_pass": method_primary_pass,
        "full_support_checks": full_checks,
    }

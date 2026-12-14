from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import ndcg_score


GROUP_METRIC_KEYS = [
    "market",
    "horizon",
    "outer_fold",
    "seed",
    "date",
    "method",
]


def spearman_rank_ic(target: np.ndarray, score: np.ndarray) -> float:
    target = np.asarray(target, dtype=float)
    score = np.asarray(score, dtype=float)
    if len(target) < 2 or np.nanstd(target) == 0 or np.nanstd(score) == 0:
        return 0.0
    value = spearmanr(target, score, nan_policy="omit").statistic
    return 0.0 if not np.isfinite(value) else float(value)


def group_metrics(group: pd.DataFrame) -> dict[str, float | int]:
    target = group["target_excess_return"].to_numpy(dtype=float)
    score = group["score"].to_numpy(dtype=float)
    relevance = group["relevance_grade"].to_numpy(dtype=float)
    size = len(group)
    top_count = max(1, int(np.ceil(size * 0.2)))
    score_order = np.argsort(-score, kind="mergesort")
    target_order = np.argsort(-target, kind="mergesort")
    predicted_top = set(score_order[:top_count].tolist())
    actual_top = set(target_order[:top_count].tolist())
    predicted_bottom = score_order[-top_count:]
    top_precision = len(predicted_top.intersection(actual_top)) / top_count
    ndcg = ndcg_score(
        relevance.reshape(1, -1),
        score.reshape(1, -1),
        k=min(20, size),
        ignore_ties=False,
    )
    spread = float(target[score_order[:top_count]].mean()) - float(
        target[predicted_bottom].mean()
    )
    rank_ic = spearman_rank_ic(target, score)
    return {
        "assets": size,
        "rank_ic": rank_ic,
        "ndcg_at_20": float(ndcg),
        "top_quintile_precision": float(top_precision),
        "top_minus_bottom_excess_return": spread,
        "positive_rank_ic": float(rank_ic > 0.0),
    }


def evaluate_predictions(predictions: pd.DataFrame) -> pd.DataFrame:
    records: list[dict[str, object]] = []
    for keys, group in predictions.groupby(GROUP_METRIC_KEYS, sort=True):
        record = dict(zip(GROUP_METRIC_KEYS, keys))
        record.update(group_metrics(group))
        records.append(record)
    return pd.DataFrame(records)


def aggregate_metrics(
    group_frame: pd.DataFrame, by: Iterable[str]
) -> pd.DataFrame:
    keys = [*by, "method"]
    return (
        group_frame.groupby(keys, as_index=False)
        .agg(
            groups=("rank_ic", "size"),
            mean_rank_ic=("rank_ic", "mean"),
            median_rank_ic=("rank_ic", "median"),
            mean_ndcg_at_20=("ndcg_at_20", "mean"),
            mean_top_quintile_precision=("top_quintile_precision", "mean"),
            mean_top_minus_bottom_excess_return=(
                "top_minus_bottom_excess_return",
                "mean",
            ),
            positive_rank_ic_rate=("positive_rank_ic", "mean"),
        )
        .sort_values(keys)
        .reset_index(drop=True)
    )


def equal_market_macro(group_frame: pd.DataFrame) -> pd.DataFrame:
    by_market = aggregate_metrics(group_frame, ["market"])
    return (
        by_market.groupby("method", as_index=False)
        .agg(
            market_count=("market", "nunique"),
            groups=("groups", "sum"),
            mean_rank_ic=("mean_rank_ic", "mean"),
            median_market_rank_ic=("mean_rank_ic", "median"),
            mean_ndcg_at_20=("mean_ndcg_at_20", "mean"),
            mean_top_quintile_precision=(
                "mean_top_quintile_precision", "mean"
            ),
            mean_top_minus_bottom_excess_return=(
                "mean_top_minus_bottom_excess_return", "mean"
            ),
            positive_rank_ic_rate=("positive_rank_ic_rate", "mean"),
        )
        .sort_values("mean_rank_ic", ascending=False)
        .reset_index(drop=True)
    )


def benjamini_hochberg(values: Iterable[float]) -> np.ndarray:
    raw = np.asarray(list(values), dtype=float)
    order = np.argsort(raw)
    ranked = raw[order]
    adjusted = np.empty_like(ranked)
    running = 1.0
    count = len(raw)
    for position in range(count - 1, -1, -1):
        running = min(running, ranked[position] * count / (position + 1))
        adjusted[position] = running
    output = np.empty_like(adjusted)
    output[order] = np.clip(adjusted, 0.0, 1.0)
    return output


def circular_block_sample(
    values: np.ndarray,
    *,
    samples: int,
    block_length: int,
    seed: int,
) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    if len(values) == 0:
        raise ValueError("cannot bootstrap an empty array")
    block_length = max(1, min(int(block_length), len(values)))
    blocks = int(np.ceil(len(values) / block_length))
    output = np.empty(samples, dtype=float)
    offsets = np.arange(block_length)
    for sample in range(samples):
        starts = rng.integers(0, len(values), size=blocks)
        indexes = (starts[:, None] + offsets[None, :]) % len(values)
        output[sample] = values[indexes.ravel()[: len(values)]].mean()
    return output


def equal_market_bootstrap(
    differences: pd.DataFrame,
    *,
    samples: int,
    block_length: int,
    seed: int,
) -> dict[str, float | int]:
    observed_market = differences.groupby("market")["difference"].mean()
    observed = float(observed_market.mean())
    market_draws: list[np.ndarray] = []
    for index, (market, market_frame) in enumerate(
        differences.sort_values(["market", "date"]).groupby("market", sort=True)
    ):
        cell_draws: list[np.ndarray] = []
        cell_weights: list[int] = []
        if "horizon" in market_frame.columns:
            cells = market_frame.groupby("horizon", sort=True)
        else:
            cells = [(0, market_frame)]
        for cell_index, (_, frame) in enumerate(cells):
            values = (
                frame.groupby("date")["difference"].mean().to_numpy(dtype=float)
            )
            cell_draws.append(
                circular_block_sample(
                    values,
                    samples=samples,
                    block_length=block_length,
                    seed=seed
                    + index * 1009
                    + cell_index * 9176
                    + sum(map(ord, str(market))),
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
    p_value = 2.0 * min(
        (np.count_nonzero(draws <= 0.0) + 1.0) / (samples + 1.0),
        (np.count_nonzero(draws >= 0.0) + 1.0) / (samples + 1.0),
    )
    return {
        "market_count": len(market_draws),
        "groups": differences[
            [
                "market",
                *(["horizon"] if "horizon" in differences.columns else []),
                "date",
            ]
        ]
        .drop_duplicates()
        .shape[0],
        "mean_difference": observed,
        "ci_low": float(np.quantile(draws, 0.025)),
        "ci_high": float(np.quantile(draws, 0.975)),
        "empirical_p_value": float(min(p_value, 1.0)),
    }

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from lightgbm import LGBMRanker, LGBMRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge

from .data import MODEL_FEATURES


MARKETS = ["ID", "MY", "TH", "VN", "PH"]
BASELINES = [
    "MOMENTUM",
    "REVERSAL",
    "HISTORICAL_MEAN_EXCESS_RETURN",
    "LOW_VOLATILITY",
    "BETA",
    "RESIDUAL_MOMENTUM",
    "LOCAL_RIDGE_RANKER",
    "LOCAL_HIST_GB_RANK_REGRESSION",
    "EQUAL_WEIGHT_LINEAR_SIGNAL",
]
CANDIDATES = [
    "POOLED_RIDGE_RANKER",
    "PAIRWISE_LOGISTIC_RANKER",
    "LGBM_LAMBDARANK",
    "POOLED_LGBM_RANK_REGRESSION",
    "SIMPLE_RANK_ENSEMBLE",
]
ABLATIONS = [
    "ENSEMBLE_NO_RIDGE",
    "ENSEMBLE_NO_PAIRWISE",
    "ENSEMBLE_NO_LAMBDARANK",
    "ENSEMBLE_NO_LGBM_REGRESSION",
]
ALL_METHODS = BASELINES + CANDIDATES + ABLATIONS


@dataclass
class FitDiagnostics:
    training_rows: int
    training_groups: int
    training_markets: int
    pairwise_rows: int


def _base_matrix(frame: pd.DataFrame) -> np.ndarray:
    values = frame[MODEL_FEATURES].to_numpy(dtype=float)
    return np.nan_to_num(values, nan=0.0, posinf=0.0, neginf=0.0)


def linear_matrix(frame: pd.DataFrame) -> np.ndarray:
    base = _base_matrix(frame)
    interactions = [
        base * frame["market"].eq(market).to_numpy(dtype=float)[:, None]
        for market in MARKETS
    ]
    return np.column_stack([base, *interactions])


def tree_matrix(frame: pd.DataFrame) -> np.ndarray:
    market_code = (
        frame["market"].map({market: i for i, market in enumerate(MARKETS)})
        .fillna(-1)
        .to_numpy(dtype=float)
    )
    return np.column_stack([_base_matrix(frame), market_code])


def equal_market_weights(frame: pd.DataFrame) -> np.ndarray:
    counts = frame["market"].value_counts()
    market_count = max(len(counts), 1)
    return frame["market"].map(
        {market: len(frame) / (market_count * count) for market, count in counts.items()}
    ).to_numpy(dtype=float)


def within_group_rank(frame: pd.DataFrame, score: np.ndarray) -> np.ndarray:
    temp = frame[["market", "date", "horizon"]].copy()
    temp["_score"] = np.asarray(score, dtype=float)
    return (
        temp.groupby(["market", "date", "horizon"])["_score"]
        .rank(method="average", pct=True)
        .to_numpy(dtype=float)
    )


def baseline_scores(test: pd.DataFrame) -> dict[str, np.ndarray]:
    simple = np.column_stack(
        [
            test["momentum_20_rank"],
            test["momentum_60_rank"],
            test["momentum_120_rank"],
            test["reversal_5_rank"],
            test["historical_mean_excess_return_252_rank"],
            -test["volatility_60_rank"],
            test["residual_momentum_60_rank"],
        ]
    )
    return {
        "MOMENTUM": test["momentum_60_rank"].to_numpy(dtype=float),
        "REVERSAL": test["reversal_5_rank"].to_numpy(dtype=float),
        "HISTORICAL_MEAN_EXCESS_RETURN": test[
            "historical_mean_excess_return_252_rank"
        ].to_numpy(dtype=float),
        "LOW_VOLATILITY": -test["volatility_60_rank"].to_numpy(dtype=float),
        "BETA": test["beta_60_rank"].to_numpy(dtype=float),
        "RESIDUAL_MOMENTUM": test["residual_momentum_60_rank"].to_numpy(
            dtype=float
        ),
        "EQUAL_WEIGHT_LINEAR_SIGNAL": np.nanmean(simple, axis=1),
    }


def generate_pairwise_rows(
    train: pd.DataFrame,
    matrix: np.ndarray,
    *,
    maximum_pairs_per_group: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    pairs: list[np.ndarray] = []
    labels: list[int] = []
    weights: list[float] = []
    temp = train.reset_index(drop=True)
    groups = temp.groupby(["market", "date", "horizon"], sort=False).indices
    market_counts = temp["market"].value_counts()
    for indexes in groups.values():
        positions = np.asarray(indexes, dtype=int)
        if len(positions) < 2:
            continue
        order = positions[
            np.argsort(
                temp.loc[positions, "target_excess_return"].to_numpy(dtype=float)
            )
        ]
        possible = min(maximum_pairs_per_group, len(order) // 2)
        if possible <= 0:
            continue
        low_pool = order[: max(possible, len(order) // 2)]
        high_pool = order[-max(possible, len(order) // 2) :]
        low = rng.choice(low_pool, size=possible, replace=len(low_pool) < possible)
        high = rng.choice(
            high_pool, size=possible, replace=len(high_pool) < possible
        )
        market = str(temp.loc[positions[0], "market"])
        group_weight = len(temp) / (
            max(len(market_counts), 1) * float(market_counts[market])
        )
        for lower, upper in zip(low, high):
            if temp.loc[upper, "target_excess_return"] <= temp.loc[
                lower, "target_excess_return"
            ]:
                continue
            difference = matrix[upper] - matrix[lower]
            pairs.extend([difference, -difference])
            labels.extend([1, 0])
            weights.extend([group_weight, group_weight])
    if not pairs:
        raise ValueError("pairwise construction produced no rows")
    return (
        np.asarray(pairs, dtype=float),
        np.asarray(labels, dtype=int),
        np.asarray(weights, dtype=float),
    )


def _ranker_training_order(
    train: pd.DataFrame,
) -> tuple[pd.DataFrame, np.ndarray]:
    ordered = train.sort_values(["market", "date", "horizon", "ticker"]).copy()
    group_sizes = (
        ordered.groupby(["market", "date", "horizon"], sort=False)
        .size()
        .to_numpy(dtype=int)
    )
    return ordered, group_sizes


def fit_and_score(
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    seed: int,
    target_market: str,
    config: dict[str, Any],
) -> tuple[dict[str, np.ndarray], FitDiagnostics]:
    scores = baseline_scores(test)
    pooled_x = linear_matrix(train)
    pooled_test_x = linear_matrix(test)
    weights = equal_market_weights(train)
    target_rank = train["target_rank"].to_numpy(dtype=float)

    pooled_ridge = Ridge(alpha=float(config["models"]["pooled_ridge"]["alpha"]))
    pooled_ridge.fit(pooled_x, target_rank, sample_weight=weights)
    scores["POOLED_RIDGE_RANKER"] = pooled_ridge.predict(pooled_test_x)

    local = train[train["market"].eq(target_market)].copy()
    local_x = _base_matrix(local)
    local_test_x = _base_matrix(test)
    local_ridge = Ridge(alpha=float(config["models"]["local_ridge"]["alpha"]))
    local_ridge.fit(local_x, local["target_rank"].to_numpy(dtype=float))
    scores["LOCAL_RIDGE_RANKER"] = local_ridge.predict(local_test_x)

    hist_config = config["models"]["local_hist_gb"]
    local_hist = HistGradientBoostingRegressor(
        max_iter=int(hist_config["max_iter"]),
        learning_rate=float(hist_config["learning_rate"]),
        max_leaf_nodes=int(hist_config["max_leaf_nodes"]),
        min_samples_leaf=int(hist_config["min_samples_leaf"]),
        l2_regularization=float(hist_config["l2_regularization"]),
        random_state=int(seed),
    )
    local_hist.fit(local_x, local["target_rank"].to_numpy(dtype=float))
    scores["LOCAL_HIST_GB_RANK_REGRESSION"] = local_hist.predict(local_test_x)

    pair_config = config["models"]["pairwise_logistic"]
    pair_x, pair_y, pair_weight = generate_pairwise_rows(
        train,
        pooled_x,
        maximum_pairs_per_group=int(pair_config["maximum_pairs_per_group"]),
        seed=int(seed),
    )
    pairwise = LogisticRegression(
        C=float(pair_config["C"]),
        max_iter=int(pair_config["max_iter"]),
        solver="lbfgs",
        random_state=int(seed),
    )
    pairwise.fit(pair_x, pair_y, sample_weight=pair_weight)
    scores["PAIRWISE_LOGISTIC_RANKER"] = pairwise.decision_function(
        pooled_test_x
    )

    ordered, group_sizes = _ranker_training_order(train)
    rank_x = tree_matrix(ordered)
    rank_test_x = tree_matrix(test)
    rank_weight = equal_market_weights(ordered)
    rank_config = config["models"]["lgbm_lambdarank"]
    ranker = LGBMRanker(
        objective=str(rank_config["objective"]),
        metric=str(rank_config["metric"]),
        n_estimators=int(rank_config["n_estimators"]),
        learning_rate=float(rank_config["learning_rate"]),
        num_leaves=int(rank_config["num_leaves"]),
        max_depth=int(rank_config["max_depth"]),
        min_child_samples=int(rank_config["min_child_samples"]),
        subsample=float(rank_config["subsample"]),
        colsample_bytree=float(rank_config["colsample_bytree"]),
        reg_lambda=float(rank_config["reg_lambda"]),
        random_state=int(seed),
        n_jobs=int(rank_config["n_jobs"]),
        verbosity=-1,
    )
    ranker.fit(
        rank_x,
        ordered["relevance_grade"].to_numpy(dtype=int),
        group=group_sizes,
        sample_weight=rank_weight,
        eval_at=list(rank_config["ndcg_at"]),
    )
    scores["LGBM_LAMBDARANK"] = ranker.predict(rank_test_x)

    regression_config = config["models"]["pooled_lgbm_rank_regression"]
    regressor = LGBMRegressor(
        objective=str(regression_config["objective"]),
        n_estimators=int(regression_config["n_estimators"]),
        learning_rate=float(regression_config["learning_rate"]),
        num_leaves=int(regression_config["num_leaves"]),
        max_depth=int(regression_config["max_depth"]),
        min_child_samples=int(regression_config["min_child_samples"]),
        subsample=float(regression_config["subsample"]),
        colsample_bytree=float(regression_config["colsample_bytree"]),
        reg_lambda=float(regression_config["reg_lambda"]),
        random_state=int(seed),
        n_jobs=int(regression_config["n_jobs"]),
        verbosity=-1,
    )
    regressor.fit(
        tree_matrix(train),
        target_rank,
        sample_weight=weights,
    )
    scores["POOLED_LGBM_RANK_REGRESSION"] = regressor.predict(rank_test_x)

    member_names = list(config["models"]["ensemble"]["members"])
    ranked_members = {
        name: within_group_rank(test, scores[name]) for name in member_names
    }
    scores["SIMPLE_RANK_ENSEMBLE"] = np.mean(
        np.column_stack([ranked_members[name] for name in member_names]), axis=1
    )
    excluded = {
        "ENSEMBLE_NO_RIDGE": "POOLED_RIDGE_RANKER",
        "ENSEMBLE_NO_PAIRWISE": "PAIRWISE_LOGISTIC_RANKER",
        "ENSEMBLE_NO_LAMBDARANK": "LGBM_LAMBDARANK",
        "ENSEMBLE_NO_LGBM_REGRESSION": "POOLED_LGBM_RANK_REGRESSION",
    }
    for method, omitted in excluded.items():
        retained = [name for name in member_names if name != omitted]
        scores[method] = np.mean(
            np.column_stack([ranked_members[name] for name in retained]), axis=1
        )
    missing = set(ALL_METHODS).difference(scores)
    if missing:
        raise ValueError(f"missing scores for methods: {sorted(missing)}")
    return scores, FitDiagnostics(
        training_rows=len(train),
        training_groups=train[["market", "date", "horizon"]]
        .drop_duplicates()
        .shape[0],
        training_markets=train["market"].nunique(),
        pairwise_rows=len(pair_y),
    )

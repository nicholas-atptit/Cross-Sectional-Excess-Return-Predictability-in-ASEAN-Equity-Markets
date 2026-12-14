"""Inference-utility and published-artifact consistency tests.

These run without any market data: they check the bootstrap and multiplicity
helpers, and they re-check the frozen inference table against its own family
definitions.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts.reproduce_inference import (
    benjamini_hochberg,
    build_cell_family,
    build_paired_family,
    circular,
    seed_mean_frame,
    zero_test,
)

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "results" / "inference" / "CANONICAL_INFERENCE.csv"


def test_bootstrap_is_seeded_and_bounded():
    values = np.linspace(-0.05, 0.10, 60)
    first = circular(values, 500, 2, 12345)
    second = circular(values, 500, 2, 12345)
    other = circular(values, 500, 2, 999)
    assert np.array_equal(first, second)
    assert not np.array_equal(first, other)
    assert first.min() >= values.min() - 1e-12
    assert first.max() <= values.max() + 1e-12


def test_benjamini_hochberg_properties():
    raw = np.array([0.001, 0.02, 0.04, 0.03, 0.9])
    adjusted = benjamini_hochberg(raw)
    assert np.all(adjusted >= raw - 1e-15)
    assert np.all(adjusted <= 1.0)
    order = np.argsort(raw)
    assert np.all(np.diff(adjusted[order]) >= -1e-15)
    assert benjamini_hochberg([0.05])[0] == pytest.approx(0.05)


def synthetic_metrics(seeds=(11, 23)) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    records = []
    markets = ["ID", "MY", "TH", "VN", "PH"]
    methods = [
        "POOLED_RIDGE_RANKER",
        "PAIRWISE_LOGISTIC_RANKER",
        "LGBM_LAMBDARANK",
        "POOLED_LGBM_RANK_REGRESSION",
        "SIMPLE_RANK_ENSEMBLE",
        "HISTORICAL_MEAN_EXCESS_RETURN",
    ]
    for market in markets:
        for horizon in (20, 40):
            for fold in range(2):
                for seed in seeds:
                    for day in range(6):
                        for method in methods:
                            level = 0.04 if method == "HISTORICAL_MEAN_EXCESS_RETURN" else 0.05
                            records.append(
                                {
                                    "market": market,
                                    "horizon": horizon,
                                    "outer_fold": fold,
                                    "seed": seed,
                                    "date": pd.Timestamp("2024-01-01")
                                    + pd.Timedelta(days=day),
                                    "method": method,
                                    "rank_ic": float(rng.normal(level, 0.1)),
                                }
                            )
    return pd.DataFrame(records)


def test_zero_test_is_deterministic():
    metrics = synthetic_metrics()
    frame = metrics[metrics["method"].eq("POOLED_LGBM_RANK_REGRESSION")]
    first = zero_test(frame, "POOLED_LGBM_RANK_REGRESSION", "overall", "all")
    second = zero_test(frame, "POOLED_LGBM_RANK_REGRESSION", "overall", "all")
    assert first == second
    assert first["ci_low"] <= first["macro_mean_rank_ic"] <= first["ci_high"]
    assert 0.0 <= first["raw_p_value"] <= 1.0
    assert first["bootstrap_replicates"] == 20_000
    assert first["date_observations"] == len(frame)


def test_paired_and_cell_families_bh():
    metrics = synthetic_metrics()
    seed_mean = seed_mean_frame(metrics)
    pair = build_paired_family(seed_mean)
    assert len(pair) == 5
    assert pair["adjusted_p_value_bh"].between(0.0, 1.0).all()
    assert (pair["adjusted_p_value_bh"] >= pair["empirical_p_value"] - 1e-15).all()
    cell = build_cell_family(seed_mean)
    assert len(cell) == 10
    assert cell["adjusted_p_value_bh"].between(0.0, 1.0).all()
    assert cell["ci_low"].le(cell["ci_high"]).all()


def test_frozen_inference_families_are_consistent():
    if not FROZEN.exists():  # pragma: no cover
        pytest.skip("frozen inference table not present")
    frozen = pd.read_csv(FROZEN)
    counts = frozen.groupby("family").size().to_dict()
    assert counts == {
        "zero_68": 68,
        "paired_5_candidates": 5,
        "paired_10_market_horizon": 10,
    }
    for family in ("paired_5_candidates", "paired_10_market_horizon"):
        block = frozen[frozen["family"].eq(family)]
        recomputed = benjamini_hochberg(block["raw_p"].to_numpy(float))
        assert np.allclose(recomputed, block["bh_adjusted_p"].to_numpy(float), atol=1e-12)
    zero = frozen[frozen["family"].eq("zero_68")]
    recomputed = benjamini_hochberg(zero["raw_p"].to_numpy(float))
    assert np.allclose(recomputed, zero["bh_adjusted_p"].to_numpy(float), atol=1e-12)
    assert (zero["ci_lower"] <= zero["ci_upper"]).all()

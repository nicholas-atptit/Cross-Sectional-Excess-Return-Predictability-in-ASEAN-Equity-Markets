"""End-to-end smoke test on a synthetic panel.

The panel is simulated (see ``scripts/synthetic_panel.py``) and exists only to
exercise the real code path: feature construction, target and rank definition,
outer split boundaries, purged training selection, model fitting for all 18
registered methods, and group metrics. No reported number is produced here.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from scripts.synthetic_panel import synthetic_panel
from src.data import (
    GROUP_KEYS,
    MODEL_FEATURES,
    make_outer_splits,
    prepare_panel,
    select_test_rows,
    select_training_rows,
)
from src.experiment import run_context
from src.legacy_models import ALL_METHODS
from src.metrics import aggregate_metrics, equal_market_macro, evaluate_predictions

SESSIONS = 700
MARKETS = ("ID", "MY")


@pytest.fixture(scope="module")
def environment():
    import shutil
    import tempfile

    root = Path(tempfile.mkdtemp(prefix="rivf_a146_smoke_"))
    panel = synthetic_panel(markets=MARKETS, sessions=SESSIONS)
    for market, frame in panel.groupby("market", sort=True):
        destination = (
            root / "data" / "sample" / "synthetic" / f"market={market}" / "part-00000.parquet"
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        frame.to_parquet(destination, index=False)
    config = yaml.safe_load(
        (Path(__file__).resolve().parents[1] / "config" / "smoke_config.yaml").read_text(
            encoding="utf-8"
        )
    )
    config["data"]["markets"] = list(MARKETS)
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("ASEAN_DATA_ROOT", str(root))
    built, groups = prepare_panel(config)
    splits = make_outer_splits(built, config)
    yield {"config": config, "panel": built, "groups": groups, "splits": splits, "root": root}
    monkeypatch.undo()
    shutil.rmtree(root, ignore_errors=True)


def test_target_construction(environment):
    panel = environment["panel"]
    assert panel["market"].nunique() == len(MARKETS)
    assert set(panel["horizon"].unique()) == {20, 40}
    assert not panel.duplicated(["market", "ticker", "date", "horizon"]).any()
    assert (panel["future_date"] > panel["date"]).all()
    assert panel["target_rank"].between(0.0, 1.0).all()
    assert panel["relevance_grade"].between(0, 4).all()
    assert panel[MODEL_FEATURES].notna().all().all()

    group_mean = (
        panel.groupby(GROUP_KEYS)["target_excess_return"].mean().abs().max()
    )
    assert group_mean < 1e-12
    assert panel.groupby(GROUP_KEYS).size().min() >= 10


def test_outer_splits(environment):
    splits = environment["splits"]
    config = environment["config"]
    expected = (
        len(MARKETS)
        * len(config["data"]["horizons"])
        * int(config["validation"]["outer_folds"])
    )
    assert len(splits) == expected
    horizon = splits["horizon"].to_numpy()
    evaluation = splits["evaluation_dates"].to_numpy()
    window = int(config["validation"]["outer_test_window_dates"])
    for raw, dates, h in zip(splits["raw_test_dates"], evaluation, horizon):
        assert raw == window
        assert dates == len(range(0, window, int(h)))
    assert set(splits["evaluation_dates"][splits["horizon"] == 20]) == {7}
    assert set(splits["evaluation_dates"][splits["horizon"] == 40]) == {4}


def test_purged_training_selection(environment):
    panel = environment["panel"]
    config = environment["config"]
    split = environment["splits"].iloc[0]
    train = select_training_rows(
        panel,
        horizon=int(split["horizon"]),
        test_start=pd.Timestamp(split["test_start"]),
        config=config,
    )
    test = select_test_rows(panel, split)
    assert len(train) and len(test)
    assert train["group_label_end_date"].max() < test["date"].min()
    assert set(train["market"]) == set(MARKETS)
    keys = ["market", "ticker", "date", "horizon"]
    assert not set(map(tuple, train[keys].to_numpy())).intersection(
        set(map(tuple, test[keys].to_numpy()))
    )


@pytest.fixture(scope="module")
def context(environment):
    config = environment["config"]
    panel = environment["panel"]
    split = environment["splits"].iloc[0]
    predictions, audit = run_context(panel, split, seed=11, config=config)
    return {"predictions": predictions, "audit": audit, "split": split}


def test_context_contract(context):
    predictions = context["predictions"]
    audit = context["audit"]
    assert audit["maturity_passed"] is True
    assert audit["methods"] == len(ALL_METHODS) == 18
    assert set(predictions["method"]) == set(ALL_METHODS)
    assert len(predictions) == audit["test_rows"] * len(ALL_METHODS)
    assert not predictions.duplicated(
        ["market", "ticker", "date", "horizon", "outer_fold", "seed", "method"]
    ).any()
    assert np.isfinite(predictions["score"].to_numpy(dtype=float)).all()


def test_context_is_seed_deterministic(environment, context):
    panel = environment["panel"]
    config = environment["config"]
    split = context["split"]
    again, _ = run_context(panel, split, seed=11, config=config)
    original = context["predictions"].sort_values(
        ["method", "date", "ticker"]
    )["score"].to_numpy()
    repeated = again.sort_values(["method", "date", "ticker"])["score"].to_numpy()
    assert np.allclose(original, repeated, rtol=0.0, atol=1e-12)


def test_metrics_pipeline(context):
    predictions = context["predictions"]
    audit = context["audit"]
    group_frame = evaluate_predictions(predictions)
    assert len(group_frame) == audit["test_groups"] * len(ALL_METHODS)
    assert np.isfinite(group_frame["rank_ic"]).all()
    assert group_frame["ndcg_at_20"].between(0.0, 1.0).all()
    assert group_frame["top_quintile_precision"].between(0.0, 1.0).all()
    assert set(group_frame["positive_rank_ic"].unique()) <= {0.0, 1.0}

    macro = equal_market_macro(group_frame)
    assert len(macro) == len(ALL_METHODS)
    assert macro["market_count"].eq(1).all()
    by_market_horizon = aggregate_metrics(group_frame, ["market", "horizon"])
    assert len(by_market_horizon) == len(ALL_METHODS)

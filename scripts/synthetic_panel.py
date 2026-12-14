"""Deterministic synthetic panel used only to smoke-test the pipeline.

This is **not** research data and must never be presented as such. It exists so
that a reader without access to the licensed ASEAN price histories can still
execute the full data -> target -> split -> model -> metric path and see that it
runs. Prices are simulated: a common market factor plus an idiosyncratic
random walk and a small cross-sectional drift, drawn from a fixed seed.

Tickers are named ``SYNnnn`` so that no simulated series can be mistaken for a
listed security.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

MARKETS = ("ID", "MY")


def synthetic_panel(
    *,
    markets: tuple[str, ...] = MARKETS,
    tickers_per_market: int = 12,
    sessions: int = 760,
    seed: int = 20260714,
    start: str = "2019-01-02",
) -> pd.DataFrame:
    """Return a long panel with the columns the pipeline requires."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start=start, periods=sessions)
    frames = []
    for market_index, market in enumerate(markets):
        market_step = rng.normal(0.0002, 0.009, size=sessions)
        for ticker_index in range(tickers_per_market):
            beta = 0.6 + 0.8 * rng.random()
            drift = rng.normal(0.0, 0.00012)
            idiosyncratic = rng.normal(0.0, 0.013, size=sessions)
            returns = drift + beta * market_step + idiosyncratic
            prices = 100.0 * (1.0 + drift * 5) * np.cumprod(1.0 + returns)
            frames.append(
                pd.DataFrame(
                    {
                        "market": market,
                        "ticker": f"SYN{market_index}{ticker_index:03d}",
                        "date": dates,
                        "adj_close": prices,
                    }
                )
            )
    panel = pd.concat(frames, ignore_index=True)
    panel["date"] = pd.to_datetime(panel["date"]).dt.normalize()
    return panel.sort_values(["market", "ticker", "date"]).reset_index(drop=True)

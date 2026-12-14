"""Regenerate the four figures prepared for the six-page version from published tables.

Inputs are the archived inference and metric tables that ship with this
repository, so no proprietary data is needed::

    python scripts/make_figures.py --output outputs/figures

Figure 3 (``figure03_paired_rank_ic_differences``) is the manuscript's Fig. 1.
Rendered files are written with the local Matplotlib version; they are
numerically equivalent to the archived figures but not guaranteed to be
byte-identical, because font metrics and rendering differ across versions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COLORS = {
    "POOLED_LGBM_RANK_REGRESSION": "#245B78",
    "HISTORICAL_MEAN_EXCESS_RETURN": "#B68125",
}
LABELS = {
    "POOLED_LGBM_RANK_REGRESSION": "Pooled LightGBM rank regression",
    "HISTORICAL_MEAN_EXCESS_RETURN": "Historical mean excess return",
}
MARKETS = ["ID", "MY", "PH", "TH", "VN"]


def save(fig: plt.Figure, name: str, output: Path) -> None:
    fig.tight_layout()
    fig.savefig(output / f"{name}.png", dpi=220, bbox_inches="tight")
    fig.savefig(output / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def figure1(zero: pd.DataFrame, output: Path) -> None:
    frame = zero[(zero.scope_type == "overall") & (zero.scope_value == "all")].sort_values(
        "method"
    )
    y = np.arange(len(frame))
    fig, ax = plt.subplots(figsize=(8.0, 3.2))
    for yi, (_, row) in zip(y, frame.iterrows()):
        ax.errorbar(
            row.macro_mean_rank_ic,
            yi,
            xerr=[
                [row.macro_mean_rank_ic - row.ci_low],
                [row.ci_high - row.macro_mean_rank_ic],
            ],
            fmt="o",
            color=COLORS[row.method],
            capsize=4,
            lw=2,
            ms=6,
            label=LABELS[row.method],
        )
    ax.axvline(0, color="#555", lw=1)
    ax.set_yticks(y, [LABELS[method] for method in frame.method])
    ax.set_xlabel("Equal-market mean Rank IC (95% moving-block CI)")
    ax.set_title("Predictability against zero")
    ax.grid(axis="x", alpha=0.25)
    save(fig, "figure01_zero_test_confidence_intervals", output)


def figure2(metrics: pd.DataFrame, output: Path) -> None:
    frame = metrics[metrics.method.isin(COLORS)].copy()
    frame["cell"] = frame.market + "-" + frame.horizon.astype(int).astype(str)
    cells = [f"{market}-{horizon}" for market in MARKETS for horizon in (20, 40)]
    x = np.arange(len(cells))
    width = 0.36
    fig, ax = plt.subplots(figsize=(8.0, 3.6))
    for offset, method in zip([-width / 2, width / 2], COLORS):
        values = [
            float(frame[(frame.method == method) & (frame.cell == cell)].mean_rank_ic.iloc[0])
            for cell in cells
        ]
        ax.bar(x + offset, values, width, label=LABELS[method], color=COLORS[method])
    ax.axhline(0, color="#555", lw=1)
    ax.set_xticks(x, cells, rotation=45, ha="right")
    ax.set_ylabel("Mean Rank IC")
    ax.set_title("Mean Rank IC by market and horizon")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(axis="y", alpha=0.25)
    save(fig, "figure02_mean_rank_ic_market_horizon", output)


def figure3(cells: pd.DataFrame, output: Path) -> None:
    frame = cells.copy()
    frame["cell"] = frame.market + "-" + frame.horizon.astype(int).astype(str)
    frame = frame.sort_values(["market", "horizon"])
    y = np.arange(len(frame))
    fig, ax = plt.subplots(figsize=(8.0, 4.5))
    ax.errorbar(
        frame.mean_difference,
        y,
        xerr=[frame.mean_difference - frame.ci_low, frame.ci_high - frame.mean_difference],
        fmt="o",
        color="#245B78",
        capsize=3,
        lw=1.5,
    )
    ax.axvline(0, color="#555", lw=1)
    ax.set_yticks(y, frame.cell)
    ax.set_xlabel("Candidate minus baseline Rank IC (95% paired CI)")
    ax.set_title("Paired differences by market and horizon")
    ax.grid(axis="x", alpha=0.25)
    save(fig, "figure03_paired_rank_ic_differences", output)


def figure4(zero: pd.DataFrame, output: Path) -> None:
    frame = zero[zero.scope_type == "leave_one_market_out"].copy()
    frame["label"] = (
        frame.method.map(LABELS)
        + ", omit "
        + frame.scope_value.str.replace("exclude_", "", regex=False)
    )
    frame = frame.sort_values(["method", "scope_value"])
    y = np.arange(len(frame))
    fig, ax = plt.subplots(figsize=(8.0, 5.2))
    for yi, (_, row) in zip(y, frame.iterrows()):
        ax.errorbar(
            row.macro_mean_rank_ic,
            yi,
            xerr=[
                [row.macro_mean_rank_ic - row.ci_low],
                [row.ci_high - row.macro_mean_rank_ic],
            ],
            fmt="o",
            color=COLORS[row.method],
            capsize=3,
            lw=1.5,
        )
    ax.axvline(0, color="#555", lw=1)
    ax.set_yticks(y, frame.label, fontsize=8)
    ax.set_xlabel("Equal-market mean Rank IC (95% moving-block CI)")
    ax.set_title("Leave-one-market-out predictability intervals")
    ax.grid(axis="x", alpha=0.25)
    save(fig, "figure04_leave_one_market_out_intervals", output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs" / "figures")
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.mkdir(parents=True, exist_ok=True)

    zero = pd.read_csv(ROOT / "results" / "inference" / "CANONICAL_ZERO_TEST_FAMILY.csv")
    metrics = pd.read_csv(ROOT / "results" / "metrics" / "metrics_by_market_horizon.csv")
    cells = pd.read_csv(ROOT / "results" / "inference" / "PRIMARY_CELL_BOOTSTRAP.csv")

    figure1(zero, output)
    figure2(metrics, output)
    figure3(cells, output)
    figure4(zero, output)

    manifest = {
        path.name: {
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bytes": path.stat().st_size,
        }
        for path in sorted(output.glob("figure*"))
    }
    (output / "FIGURE_HASHES.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

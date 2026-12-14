# Reproducibility

Five things can be checked here, and they are not equally strong. They are
listed in the order in which an independent reader can reach them.

| # | Claim | Status in this repository | How it was checked |
|---|---|---|---|
| 1 | The code executes end to end on a synthetic panel | **Reproduced** | `pytest tests` -> 11 passed; `run_experiment.py --smoke` -> 4 contexts, 18 methods, 504 group metrics |
| 2 | The 83 reported inferential results follow from the published date-level metrics | **Reproduced** | `reproduce_inference.py --verify` -> PASS; zero family byte-identical to the archived file |
| 3 | The manuscript figures follow from the published tables | **Partially reproduced** | `make_figures.py` regenerates all four; same content and near-identical pixel dimensions, not byte-identical |
| 4 | The row-level results (548,010 predictions, 19,800 group metrics) follow from the price panel | **Not re-executed here** | The licensed panel is not redistributable; the archived outputs are published instead |
| 5 | The original zero-test export can be regenerated | **Cannot be reproduced** | Documented provenance defect; superseded by the canonical family. See `../results/superseded/README.md` |

Nothing in this repository has been re-run against the proprietary panel while
preparing the publication. Claim 2 is the strongest available evidence for the
reported numbers, and it is a genuine end-to-end recomputation from published
inputs.

## Environment

The locked run recorded Python 3.13.5 on Windows 11 with:

| Library | Version |
|---|---|
| numpy | 2.2.6 |
| pandas | 2.3.3 |
| scipy | 1.17.1 |
| scikit-learn | 1.8.0 |
| lightgbm | 4.6.0 |
| pyarrow | 23.0.1 |
| pyyaml | 6.0.3 |

`requirements.txt` pins these. `matplotlib` is required only to regenerate
figures and is not part of the recorded execution environment.

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

The inference reproduction was verified under exactly this pin set; a different
pandas or numpy version can change float formatting and therefore any byte-level
hash, although the estimates will agree.

## Commands

```bash
# 1. smoke test: synthetic panel, no licensed data, about 2 s
pytest tests -q
python scripts/run_experiment.py --smoke --stage all

# 2. recompute every reported interval and p-value from published metrics
python scripts/reproduce_inference.py --verify

# 3. regenerate the four manuscript figures from published tables
python scripts/make_figures.py --output outputs/figures
```

Expected output of step 2:

```json
{
  "metrics_sha256": "b2d69398f640b651a668547a99121adbf1da15f042bfd6c5921f9b8e73cff9d2",
  "zero_rows": 68,
  "paired_rows": 5,
  "cell_rows": 10,
  "zero_sha256": "7791b2f5f1a73536785b9f58fee276a5fe9a141318dc5453b90dc3a63c05e4f0",
  "zero_matches_archive": true,
  "verification": "PASS"
}
```

Step 2 takes about a minute: 68 zero tests x 20,000 replicates plus 15 paired
tests x 5,000. Step 1 takes a few seconds.

## Full re-execution, if you hold the inputs

```bash
export ASEAN_DATA_ROOT=/path/to/harmonised/parquet     # per-market partitions
python scripts/run_experiment.py --stage data          # targets, groups, splits
python scripts/run_experiment.py --stage experiment    # 200 contexts x 18 methods
python scripts/run_experiment.py --stage metrics       # 19,800 group metrics
python scripts/reproduce_inference.py --verify --metrics outputs/metrics/group_metrics.csv
```

The archived run recorded 200 contexts over 5 markets, 2 horizons, 4 folds, and
5 seeds; the recorded context runtimes sum to 576 s (9.6 minutes), with a
per-context maximum of 3.6 s, 40,687-53,382 training rows and
1,544-2,002 training groups per context, and 548,010 long-form prediction rows.
A single machine with no GPU is sufficient; peak memory is dominated by the
panel (about 568,604 rows x 41 columns) and stays well under 1 GB.

Reproduction will not be bit-identical unless your harmonised panel matches the
archived one byte for byte. Point estimates from the same panel and the same
pinned libraries are deterministic given the fixed seeds; the stochastic method
rows can differ in the last digits across operating systems.

## Reported tables and figures

| Manuscript item | Recreate with |
|---|---|
| Table I | `results/tables/S02_feature_dictionary.csv` (construction text; timing is manuscript-only) |
| Table II | `results/tables/T01_market_coverage.csv` |
| Table III | `results/tables/T02_design_models.csv`, `config/paper_config.yaml` |
| Table IV | `results/tables/T03_primary_macro.csv` |
| Table V | `results/tables/T03_primary_macro.csv`, `T05_candidate_vs_baseline.csv`, `results/inference/CANONICAL_ZERO_TEST_FAMILY.csv` |
| Table VI | `results/tables/T06_market_horizon.csv` |
| Table VII | Hypothesis statuses: `docs/METHODOLOGY.md` and the manuscript |
| Fig. 1 | `python scripts/make_figures.py` -> `figure03_paired_rank_ic_differences` |

`results/README.md` explains why the archived export numbering differs from the
manuscript's.

## The one documented defect

The zero-test bootstrap seed was derived from a label string, and the
implementation that produced the first release of those exports is not retained:
the archived code, inputs, and libraries regenerate a third deterministic file
that matches neither the release export nor the canonical family. The paper
discloses this and reports the canonical family; only zero-test intervals and
their adjusted p-values changed, by about 0.0007 in the interval endpoints, and
no conclusion moved.

`results/superseded/` keeps the pre-revision exports as evidence, with the three
relevant hashes and a field-by-field comparison. `scripts/reproduce_inference.py`
implements the canonical schedule and is the only inference code path in this
repository.

## What a reader should not conclude

- That the paper's headline numbers have been re-derived from prices here. They
  have not; claims 2 and 3 are the ceiling without the licensed panel.
- That the figures are byte-identical to the submission files. Matplotlib
  version and font metrics differ.
- That the archived exports in `results/tables/` are byte-identical to the
  manuscript's tables. Some are, some are the working draft's rendering of the
  same numbers, and four Table V cells are assembled from two files.

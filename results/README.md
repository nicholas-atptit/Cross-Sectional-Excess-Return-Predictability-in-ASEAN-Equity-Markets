# Results archive

Everything here is derived from the locked experiment. No file in this
directory contains prices, security identifiers, or provider rows; the
row-level panel and prediction files stay out of the repository for the reasons
given in `../data/README.md`.

## Layout

| Path | Content |
|---|---|
| `inference/CANONICAL_INFERENCE.csv` | Frozen record of all 83 inferential results: 68 zero tests, five candidate-versus-baseline macro comparisons, ten selected-pair market-horizon cells. |
| `inference/CANONICAL_ZERO_TEST_FAMILY.csv` | The 68-row zero-test family with its seed schedule and Benjamini-Hochberg adjustment. Reproduced byte for byte by `scripts/reproduce_inference.py`. |
| `inference/PAIRWISE_TEST_FAMILY.csv` | The five candidate-minus-baseline macro comparisons before assembly. |
| `inference/PRIMARY_CELL_BOOTSTRAP.csv` | The ten selected-pair market-horizon comparisons. |
| `inference/CANONICAL_INFERENCE_MANIFEST.json` | Hashes, replicate counts, seed derivation, and the code hashes the frozen record was assembled under. |
| `metrics/group_metrics.csv` | One Rank IC per market, horizon, fold, seed, date, and method: 19,800 rows. This is the input to every inferential result and the only row-level file published. |
| `metrics/metrics_*.csv` | Aggregations of the above by market, market-horizon, seed, fold, and the equal-market macro. |
| `metrics/outer_splits.csv` | Test windows and evaluation dates for all 40 contexts. |
| `metrics/context_audit.csv` | Training rows, training groups, label-maturity dates, and runtime per context. |
| `tables/` | Archived table exports from the full-length working manuscript: `T01`-`T09` and `S01`-`S10`, minus the files listed under `superseded/`. |
| `figures/manuscript/` | The four figures prepared for the six-page version. `figure03_paired_rank_ic_differences` is the paper's Fig. 1. |
| `figures/experiment/`, `figures/supplementary/` | The ten full-length figures and three supplementary figures. |
| `evidence/` | Validation, robustness-guard, leakage, fold, and data-quality audits produced by the locked run. |
| `superseded/` | Pre-revision exports that are retained as evidence of a documented inference-provenance defect and are **not** results. See `superseded/README.md`. |
| `sensitivity/` | Block-length L = 1-4 recomputation of all three inference families (the manuscript's Supplementary Table S1 and Sections S2-S3), with its own `README.md`, the authors' summary, and the machine-readable reproducibility audit. |
| `ARTIFACT_MANIFEST.csv` | Machine-readable register of every published research artifact: ID, path, size, SHA-256, kind, manuscript relation, reproduction status, and modification from the archive. Verified by `../scripts/verify_artifacts.py`. |

## Table numbering

The manuscript uses Tables I-VII. The archived exports use the numbering of the
full-length working draft (`T01`-`T10`, `S01`-`S10`), which is not the
manuscript's numbering. The mapping that has been checked value by value is:

| Manuscript | Archived source |
|---|---|
| Table I (predictors and information timing) | Construction and minimum-history wording: `tables/S02_feature_dictionary.csv`. The timing column is a manuscript addition and has no archived export. |
| Table II (market coverage and evaluation sample) | `tables/T01_market_coverage.csv` |
| Table III (comparator and candidate families) | `tables/T02_design_models.csv` |
| Table IV (method leaderboard) | `tables/T03_primary_macro.csv`, 14 non-ablation rows |
| Table V (primary macro tests) | `tables/T03_primary_macro.csv` + `tables/T05_candidate_vs_baseline.csv`; zero-test columns and the paired family come from `inference/CANONICAL_ZERO_TEST_FAMILY.csv` and `inference/CANONICAL_INFERENCE.csv` |
| Table VI (market-horizon cells) | `tables/T06_market_horizon.csv` |
| Table VII (hypothesis status) | No archived export; the statuses are stated in `../docs/METHODOLOGY.md` and in the manuscript. `superseded/T10_claim_boundaries_precanonical.csv` is the stale draft version and must not be used. |

Table VI is the only manuscript table whose numbers are fully contained in a
single published file. For Table IV and Table V the archived export and the
canonical inference files agree; where the two differ, the canonical files in
`inference/` are authoritative because they are the ones the paper reports.

## Reproducing

```bash
# inference: 83 rows, zero family byte-identical to the archive
python scripts/reproduce_inference.py --verify

# figures from the published tables
python scripts/make_figures.py --output outputs/figures
```

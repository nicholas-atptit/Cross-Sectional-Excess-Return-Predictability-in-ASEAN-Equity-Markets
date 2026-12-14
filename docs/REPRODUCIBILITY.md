# Reproducibility

Six things can be checked here, and they are not equally strong. They are
listed in the order in which an independent reader can reach them.

| # | Claim | Status in this repository | How it was checked |
|---|---|---|---|
| 1 | The code executes end to end on a synthetic panel | **Reproduced** | `pytest tests` -> 11 passed; `run_experiment.py --smoke` -> 4 contexts, 18 methods, 504 group metrics |
| 2 | The 83 reported inferential results follow from the published date-level metrics | **Reproduced** | `reproduce_inference.py --verify` -> PASS; zero family byte-identical to the archived file. Byte identity is reference-platform-bound; other platforms pass `--verify-estimates` instead (see below) |
| 3 | The manuscript figures follow from the published tables | **Partially reproduced** | `make_figures.py` regenerates all four; same content and near-identical pixel dimensions, not byte-identical |
| 4 | The row-level results (548,010 predictions, 19,800 group metrics) follow from the price panel | **Not re-executed here** | The licensed panel is not redistributable; the archived outputs are published instead |
| 5 | The original zero-test export can be regenerated | **Cannot be reproduced** | Documented provenance defect; superseded by the canonical family. See `../results/superseded/README.md` |
| 6 | The block-length sensitivity tables (L = 1-4) follow from the same metrics | **Archived, cross-verified** | `results/sensitivity/`: the L = 2 files equal the reproduced canonical inference exactly (68/5/10 rows, max difference 0, 0, 1.11e-16); L = 1, 3, 4 are archived and were not recomputed here |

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
# 0. verify every published artifact against its recorded size and SHA-256
python scripts/verify_artifacts.py

# 1. smoke test: synthetic panel, no licensed data, about 2 s
pytest tests -q
python scripts/run_experiment.py --smoke --stage all

# 2. recompute every reported interval and p-value from published metrics
#    --verify            strict: byte-identical zero family (reference platform)
#    --verify-estimates  portable: estimates exact, intervals/p-values in band
python scripts/reproduce_inference.py --verify

# 3. regenerate the four manuscript figures from published tables
python scripts/make_figures.py --output outputs/figures
```

Steps 0-2 need no licensed data and no credentials. They are also what the
GitHub Actions workflow `.github/workflows/verify.yml` runs on every push to
`main`. That workflow clones the repository with `git init
--object-format=sha256` rather than `actions/checkout`, because this repository
is stored with SHA-256 object names and `actions/checkout` initialises a SHA-1
repository, which cannot fetch SHA-256 objects.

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

## Artifact integrity

`results/ARTIFACT_MANIFEST.csv` is the machine-readable register: 102 rows, one
per published research artifact, each with a stable artifact ID, repository-
relative path, byte size, SHA-256, kind, the manuscript element it supports, its
reproduction status, and any modification from the archived implementation.

Reproduction status takes one of eight values: `reproduced`,
`partially_reproduced`, `archived`, `archived_crossverified`, `superseded`,
`synthetic`, `validated`, and `not_applicable` where a numeric status would be
meaningless. Counts are `archived` 64, `validated` 12, `superseded` 10,
`synthetic` 6, `reproduced` 5, `archived_crossverified` 3,
`partially_reproduced` 1, `not_applicable` 1.

`scripts/verify_artifacts.py` checks all three properties that can go wrong:

- every row resolves to a file whose size and SHA-256 match the record;
- no row points outside the repository;
- no file under `src/`, `scripts/`, `tests/`, `config/`, `data/sample/` or
  `results/` is missing from the manifest.

The manifest does not contain its own hash, and it must be regenerated after any
change to a covered file; otherwise the verifier fails, which is the intended
behaviour.

## Why the byte-level inference check is platform-bound

The canonical zero-family seed is derived from a label that includes a SHA-256
fingerprint of the aggregated metric frame. The aggregation is a mean of five
seed-level Rank IC values per group, and a mean of five floats is not bit-stable
across summation implementations: on one machine, `pandas` groupby mean differs
from `math.fsum` by up to 5.6e-17 and from `numpy.mean` by up to 1.1e-16.

A single last-bit difference changes the fingerprint, which reseeds every cell,
which produces a different but equally valid replicate stream. Consequences,
measured:

| Observation | Value |
|---|---|
| Same machine, three salted streams | point estimates bit-identical; max interval shift 3.32e-3; max BH p shift 9.52e-3; all 68 BH decisions unchanged |
| Linux CI (run 49372267135), same pinned libraries | zero-family file hash `9198894b…` instead of the archived `7791b2f5…`; point estimates unchanged; visible interval shifts ≤ 7.5e-4 |

So the byte-level reproduction holds on the reference platform and does not
transfer bitwise. Two checks exist for this reason:

- `--verify` is strict: byte-identical zero family plus 1e-10 agreement on every
  field. It passes on the reference platform and is what the archived hash
  claim refers to.
- `--verify-estimates` is portable: point estimates and counts must agree to
  1e-12, interval endpoints within 5e-3, p-values within 2e-2, and every BH
  significance decision must be unchanged. The bands are about 1.5x and 2x the
  maxima measured under salted streams. Continuous integration uses this mode.

This is a property of the frozen seed schedule, not a defect introduced by the
publication, and the schedule is not modified here.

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

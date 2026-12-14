# Provenance and exclusion register

## Archive location

Artifacts are identified by portable logical identifiers rather than local
filesystem paths:

| Identifier | Refers to |
|---|---|
| `ARCHIVE:A146` | The authors' research archive root for this paper. Path withheld; not part of the published tree. |
| `ARCHIVE:A146/paper05` | The paper-local implementation directory inside that archive. |
| `ARCHIVE:A146/revision` | Revision working directories for the six-page version. |
| `ARTIFACT:CAMERA-READY-A146` | The author-held camera-ready PDF, filename `a146-luong stamped-e.pdf`. |

| Item | Value |
|---|---|
| Research workspace | `ARCHIVE:A146` |
| Implementation directory | `ARCHIVE:A146/paper05`, relative path `papers/paper_05_cross_sectional_ranking/` |
| Git state of that directory | **Untracked** in the archive working tree at commit `fa139c1ce55768ed6bcbd4d360243fa820c889b7`, branch `revision/efi2026-reviewer-response` |
| Camera-ready manuscript | `ARTIFACT:CAMERA-READY-A146`, 6 pages, pp. 860-865, SHA-256 `a88c56702ba9cd5dd104dd189e5b39b638fd2530cbde74e0d4a3c9b0afa053d5` |
| Revision working directory | `ARCHIVE:A146/revision` (`paper_outputs/rivf2026_full_revision_v1/`, `paper_outputs/rivf2026_reverification/`) |
| Block-length sensitivity workspace | `ARCHIVE:A146/revision` (`paper2_minor_revision_final_v3/`), see `results/sensitivity/README.md` |

Because the implementation directory is not tracked by Git, its identity is
recorded here by file hash rather than by a commit or tree object. A reader
cannot check out a commit to obtain it; they can only compare hashes.

## Source mapping

`src/` is the archived implementation at its original relative paths, with one
documented exception.

| Published path | Archive path | Byte-identical |
|---|---|---|
| `src/__init__.py` | `papers/paper_05_cross_sectional_ranking/src/__init__.py` | yes |
| `src/experiment.py` | same | yes |
| `src/legacy_models.py` | same | yes |
| `src/metrics.py` | same | yes |
| `src/predictability.py` | same | yes — hash `52d18db57587c71a…`, the `locked_source_sha256` recorded by the canonical inference script |
| `src/data.py` | same | **no** — data-root resolution only, see below |
| `config/paper_config.yaml` | `papers/paper_05_cross_sectional_ranking/config/paper_config.yaml` | yes — hash `46793a42…`, the frozen design lock |

`src/data.py` changes, in full:

1. `REPOSITORY_ROOT` now equals the repository root instead of `parents[1]`,
   because the published layout is flat.
2. `source_path()` strips the archive prefix
   `papers/paper_05_cross_sectional_ranking/` from the locked
   `data.source_pattern` before resolving it, and honours an `ASEAN_DATA_ROOT`
   override.

No formula, window, threshold, ordering, or seed was touched. `README.md`,
`docs/METHODOLOGY.md`, and `docs/REPRODUCIBILITY.md` state the same adaptation.

## New files (no archive counterpart)

| Path | Purpose |
|---|---|
| `README.md`, `CITATION.cff`, `requirements.txt`, `.gitignore`, `.gitattributes` | Publication metadata |
| `docs/*.md`, `results/README.md`, `results/superseded/README.md`, `data/README.md`, `data/sample/README.md` | Documentation |
| `scripts/run_experiment.py` | Stage driver replacing archive-local ad-hoc scripts |
| `scripts/reproduce_inference.py` | Consolidated inference reproduction, implementing the archived schedules exactly |
| `scripts/make_figures.py` | Figure regeneration from published tables |
| `scripts/synthetic_panel.py`, `scripts/make_synthetic_sample.py` | Deterministic synthetic sample for the smoke test |
| `tests/conftest.py`, `tests/test_pipeline.py`, `tests/test_inference.py` | Test suite |
| `config/smoke_config.yaml` | Smoke-only reduced configuration, labelled as such |
| `data/sample/synthetic/` | Simulated panel, 18,240 rows |

## Shipped derived files

Copies are byte-identical to the archive originals; the mapping and per-file
SHA-256 are in `results/README.md`, `results/inference/CANONICAL_INFERENCE_MANIFEST.json`,
and the `archive_path` fields recorded when the files were staged.

| Published group | Archive origin |
|---|---|
| `results/inference/*` | `paper_outputs/rivf2026_full_revision_v1/CANONICAL_*`, `paper_outputs/rivf2026_reverification/{PAIRWISE_TEST_FAMILY.csv,fresh/primary_cell_bootstrap.csv}` |
| `results/metrics/*` | `paper_outputs/rivf2026_reverification/fresh/` |
| `results/tables/*` | `papers/paper_05_cross_sectional_ranking/outputs/tables/tables/csv/` |
| `results/figures/manuscript/*` | `paper_outputs/rivf2026_full_revision_v1/figures/*.png` |
| `results/figures/experiment/*` | `papers/paper_05_cross_sectional_ranking/outputs/figures/figures/png/*.png` |
| `results/figures/supplementary/*` | `…/figures/figures/supplementary/png/*.png` |
| `results/evidence/*` | `paper_outputs/rivf2026_reverification/{DATA_AUDIT,FOLD_AUDIT,TEMPORAL_LEAKAGE_AUDIT}.csv`, `papers/paper_05_cross_sectional_ranking/outputs/{final_validation.json,robustness_checks.csv,primary_result_summary.json,positive_ic_date_rates.csv,ablation_results.csv}` |
| `results/superseded/*` | Pre-revision zero-test exports; see `results/superseded/README.md` |

## Exclusion register

| Category | Items | Bytes | Reason | Access route |
|---|---|---|---|---|
| Licensed price panel | 7 Parquet partitions (5 claim-eligible, 2 exploratory) | 6.81 MB | Vendor-sourced prices; redistribution rights not established | Re-acquire from the sources in `data/README.md` under their licences |
| Row-level derived data | `cross_sectional_targets.parquet` (83.8 MB), `predictions_cross_sectional.parquet` (2.6 MB), 6 context `predictions.parquet` files | 88.76 MB | Reveal per-security forward returns; derived from the restricted panel | Regenerate with `run_experiment.py` from your own inputs |
| Camera-ready manuscript | `a146-luong stamped-e.pdf` (6 pp., IEEE stamp, ISBN 979-8-3195-7893-8) | 294,940 B | IEEE copyright; permission to redistribute not established | IEEE / RIVF proceedings |
| Manuscript drafts | 9 files (DOCX, PDF, TEX, MD, cover letter, title page, supplementary) | 2.93 MB | Superseded drafts; copyright; contain internal revision notes | Not published |
| Formatted supplementary document (six-page version) | `PAPER2_SUPPLEMENTARY_STATISTICAL_CHECKS.docx` / `.pdf` | 2 files | IEEE-copyrighted manuscript material; its underlying tables are published in `results/sensitivity/` | Not published |
| Reviewer response and revision correspondence | `PAPER2_RESPONSE_TO_REVIEWER.docx` / `.pdf`, reviewer comments, change ledgers | 2 + several files | Private review correspondence; not a research artifact | Not published |
| Model wrappers | 19 small modules under `src/models/` | ~20 KB | Documentation-only wrappers; they import a repository-level `shared` package that is not part of this paper and are not on the executed path (`legacy_models.py` holds the executed implementations) | Archive only |
| Presentation notebooks | 7 notebooks | ~30 KB | Depend on the same `shared` package and on archive-local paths; presentation artifacts, not the experiment | Archive only |
| Release archives | 2 ZIPs (80.1 MB, 5.0 MB) | 85.11 MB | Duplicate of files published here, plus the restricted panel and row-level predictions | Not published |
| Legacy track | `supplementary/legacy_track/` scripts and tests | — | Hard-code the pre-refactor `paper_e_cross_sectional_ranking` path and cannot run outside the archive; superseded by `scripts/run_experiment.py` | Archive only |
| Environment and caches | `.venv`, `__pycache__`, `.ipynb_checkpoints`, `audit_tmp_basetemp` | — | Machine-specific | Not published |
| Internal audit reports | Manuscript claim audits, reference audits, poster QA, reviewer-fit assessments | — | Owner-facing process records containing draft claims and unpublished commentary | Not published |

No credentials, `.env` files, cloud configuration, SSH keys, browser profiles,
reviewer correspondence, or conference submission material existed in the
candidate set; the publication gate re-checked the staged tree for each of these
classes before the commit.

## What the archive contains that this repository does not

The 12-page full revision (`paper_outputs/rivf2026_full_revision_v1`) and the
journal-length working draft (`manuscript/export`) contain longer results,
additional figures, and a fourth research question that the six-page
camera-ready does not carry. They are not published: the six-page paper is the
authority for this repository, and publishing a superseded draft alongside it
would create two conflicting statements of the same study.

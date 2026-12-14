# Block-length sensitivity (manuscript Supplementary Table S1, Sections S2-S3)

The manuscript states that repeating the design at block lengths L = 1, 2, 3, 4,
with all 68 zero tests, the five candidate comparisons, and the ten
selected-pair cells recomputed at each L, preserves both macro conclusions;
that seven BH-adjusted zero-test decisions change; and that the ID-20 cell
passes its ten-test family only at L = 4. This directory contains the tables
that support those statements.

## Status

**Archived results, cross-verified.** The sensitivity run was executed on
26 October 2026 against the frozen date-level metrics; no model was retrained.
The tables were not recomputed from prices by this repository. What *was*
checked here, on the published files:

| Check | Result |
|---|---|
| L = 2 zero family equals the published canonical family | 68/68 rows, max absolute difference **0.0** |
| L = 2 five-candidate paired family equals the published table | 5/5 rows, max absolute difference **0.0** |
| L = 2 ten-cell paired family equals the published table | 10/10 rows, max absolute difference **1.11e-16** |
| Two clean executions agree | `run1` and `run2` artifacts byte-identical for every checked file |
| BH crossings counted independently | **7** zero-family BH crossings over **6** analysis IDs, plus 2 nominal-only crossings and 1 paired ten-cell crossing |
| Point estimates invariant across L | Candidate 0.067091, baseline 0.064585, paired difference 0.002507 at every L |

The L = 2 rows agreeing with the separately reproduced canonical inference
(`../inference/`) is the strongest available check: two workspaces produced the
same numbers from the same metrics.

## What the tables show

| L | Candidate 95% CI | Baseline 95% CI | Paired difference 95% CI | Paired BH p | Ten-cell BH passes |
|---|---|---|---|---|---|
| 1 | [0.039051, 0.095478] | [0.026960, 0.101660] | [-0.028488, 0.033782] | 0.874625 | 0 of 10 |
| 2 (primary) | [0.038721, 0.096189] | [0.028859, 0.101449] | [-0.027990, 0.033441] | 0.869026 | 0 of 10 |
| 3 | [0.037535, 0.097249] | [0.029017, 0.100038] | [-0.028377, 0.033127] | 0.879824 | 0 of 10 |
| 4 | [0.036728, 0.097616] | [0.030649, 0.098767] | [-0.028501, 0.033647] | 0.872226 | **1 of 10** (ID-20, raw p 0.004799, BH p 0.047990) |

Both selected methods keep a positive macro mean, a positive lower interval
limit, a 68-family BH p below 0.05, and a positive-IC rate of 137/220
(candidate) and 127/220 (baseline) at every L, so macro H1 is supported
throughout. Every paired interval includes zero and every paired BH p exceeds
0.05, so H2 remains unsupported throughout. All ten leave-one-market-out
intervals stay above zero at every L.

The ID-20 result at L = 4 is a local sensitivity finding. It is not corrected
for examining four block lengths, it does not establish macro H2, and it does
not establish cross-market uniformity.

## Files

| File | Rows | Content |
|---|---|---|
| `BLOCK_LENGTH_SENSITIVITY.csv` | 12 | Summary: estimate, interval, raw and BH p, replicate count, family size, and conclusion flag for both zero tests and the paired comparison at each L. |
| `BLOCK_LENGTH_SENSITIVITY.md` | - | The revision workspace's own summary of the run, including the exact procedure, the dependence diagnostics, and the limits. Reproduced verbatim. |
| `ZERO_FAMILY_L1..L4.csv` | 68 each | The full zero-test family at each L, with the same columns as `../inference/CANONICAL_ZERO_TEST_FAMILY.csv`. |
| `PAIRED_FIVE_FAMILY_L1..L4.csv` | 5 each | The five candidate-minus-baseline macro comparisons at each L. |
| `PAIRED_TEN_CELL_FAMILY_L1..L4.csv` | 10 each | The ten selected-pair market-horizon cells at each L. |
| `CHANGED_ZERO_TESTS_ALL_L.csv` | 24 | The six scope-qualified analysis IDs whose BH decision changes at some L, with all four L rows for each. This is the superset from which the seven crossings are counted; it is not a list of seven rows. |
| `ALL_SIGNIFICANCE_CROSSINGS.csv` | 10 | Inventory of every crossing against L = 2: 7 zero-family BH crossings, 2 zero-family nominal-only crossings, 1 paired ten-cell crossing. |
| `SEVEN_SIGNIFICANCE_DECISIONS_AUDIT.md` | - | The revision workspace's exact audit of the seven crossings, including the individual claim impact of each. Reproduced verbatim. |
| `BOOTSTRAP_REPRODUCIBILITY_AUDIT.json` | - | Machine-readable record of independent BH and primary-draw checks for each L (24 checks, tolerance 1e-12). |
| `RANK_IC_SERIAL_DEPENDENCE.csv` | 120 | Lagged autocorrelation of the candidate, baseline, and paired-difference Rank IC series, lags 1-4 within ten market-horizon cells. Lag-1 correlations range from -0.330172 to 0.371814. |

Provenance for each file, with its SHA-256, is in `../ARTIFACT_MANIFEST.csv`
under artifact IDs `SENS-*`.

## Deliberately not included

| Item | Reason |
|---|---|
| `PAPER2_SUPPLEMENTARY_STATISTICAL_CHECKS.docx` / `.pdf` | Formatted supplementary document (IEEE-copyrighted manuscript material). The numbers it renders are the CSVs here. |
| `audit/run1/zero_random_stream_schedule.csv`, `paired_random_stream_schedule.csv` | Per-cell seed derivation for the sensitivity streams. Implementation internals; the schedule formula is described in `BLOCK_LENGTH_SENSITIVITY.md`. |
| `audit/BASELINE_FAMILY_LINEAGE.md`, `MANUSCRIPT_CLAIM_IMPACT_AUDIT.csv`, reviewer responses | Internal audit and revision-correspondence files. Not research artifacts. |

`BLOCK_LENGTH_SENSITIVITY.md` and `SEVEN_SIGNIFICANCE_DECISIONS_AUDIT.md` cite a
few of those internal files by name. The citations are left as written; the
cited files are not published, and nothing in this repository depends on them.

## Limits

No optimal-block-length claim is made and no independence test is performed.
The four specifications are not a multiplicity-corrected family; the crossings
are reported as sensitivity, not as additional hypotheses. Cells contain 28
(h=20) and 16 (h=40) observations, so L = 4 leaves only four blocks per h=40
resample. Development selection of the candidate and baseline is untouched by
any of this.

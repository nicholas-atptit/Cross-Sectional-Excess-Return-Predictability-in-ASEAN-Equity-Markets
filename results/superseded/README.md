# Superseded exports: stochastic-inference provenance drift

These files are retained as audit evidence. They are **not** results, and no
number in them should be quoted.

## What happened

The locked experiment produced its date-level Rank IC table normally. The
zero-test family, however, derives its bootstrap seed from a label string
(`method | scope | frame fingerprint | market index | cell index`). The
implementation that produced the first release of the zero-test exports is not
retained: the archived release code, the archived inputs, and the archived
NumPy 2.1.3 / pandas 2.2.3 versions regenerate a third, deterministic file that
matches neither the release export nor the canonical one.

Verified hashes:

| Artefact | SHA-256 |
|---|---|
| Original release export (`ORIGINAL_predictability_zero_tests.csv`) | `14f34657ae9e9e100eaad5d913b50503379010c2b5c03d5d8051099a11f4fde5` |
| Retained-code diagnostic regeneration | `fe0fe389598878a334e604096a9b4e81d0448ef77e50607cecd96acd16e46a38` |
| Canonical family (`../inference/CANONICAL_ZERO_TEST_FAMILY.csv`) | `7791b2f5f1a73536785b9f58fee276a5fe9a141318dc5453b90dc3a63c05e4f0` |

The canonical family fixes a fully specified seed schedule
(`BASE_SEED + first four bytes of SHA-256(scope-qualified label) mod 2^32-1`)
and reproduces byte for byte in three clean processes, including
`scripts/reproduce_inference.py` in this repository.

## What changed in the paper

Only zero-test intervals and their Benjamini-Hochberg adjusted p-values. The
point estimates, the estimand, the paired comparisons, and conclusions H1-H3
are unchanged. The manuscript discloses this repair in Section III.

| Quantity | Pre-revision | Canonical |
|---|---|---|
| Candidate 95% CI | [0.037979, 0.095370] | [0.038721, 0.096189] |
| Candidate BH-adjusted p | 0.000340 | 0.000309 |
| Baseline 95% CI | [0.028033, 0.100642] | [0.028859, 0.101449] |
| Baseline BH-adjusted p | 0.001391 | 0.001774 |

## File list

| File | Original role |
|---|---|
| `ORIGINAL_predictability_zero_tests.csv` | The release zero-test family (68 rows), pre-revision. |
| `S06_all_zero_tests.csv` -> `S06_all_zero_tests_precanonical.csv` | Working-manuscript export of the same 68 tests. |
| `S07_leave_one_market_out.csv` -> `..._precanonical.csv` | Leave-one-market-out zero tests with stale intervals. |
| `S05_seed_fold_results.csv` -> `..._precanonical.csv` | Seed and fold zero tests with stale intervals. |
| `T04_zero_tests.csv` -> `..._precanonical.csv` | Table export of the same stale tests. |
| `T07_seed_fold_stability.csv` -> `..._precanonical.csv` | Table export of the same stale seed/fold tests. |
| `T08_robustness_lomo.csv` -> `..._precanonical.csv` | Robustness table carrying stale leave-one-out intervals. |
| `T10_claim_boundaries.csv` -> `..._precanonical.csv` | Claim table quoting the stale candidate and baseline intervals and p-values. |
| `leave_one_market_out.csv` -> `..._precanonical.csv` | Evidence export with stale intervals. |
| `predictability_zero_summary.json` -> `..._precanonical.json` | Summary of the stale family. |

To confirm that a file belongs here, compare its `ci_low`/`ci_high` for a given
`analysis_id` against `../inference/CANONICAL_ZERO_TEST_FAMILY.csv`; the
superseded files disagree in every row.

Files that are **not** here - for example `../tables/T06_market_horizon.csv` -
were checked against the canonical cell bootstrap and agree with it. The paired
families were unaffected by the repair.

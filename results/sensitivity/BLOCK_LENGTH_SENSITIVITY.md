# Bootstrap block-length sensitivity

Executed 26 October 2026. The reviewed six-page PDF's canonical L=2 zero-test family was reproduced byte for byte: SHA-256 7791b2f5f1a73536785b9f58fee276a5fe9a141318dc5453b90dc3a63c05e4f0. All canonical zero, five-candidate paired and ten-cell paired numerical fields reconciled within 1e-12. The older locked five-candidate family differs in two unselected methods; see audit/BASELINE_FAMILY_LINEAGE.md. No source result was overwritten.

| L | Candidate 95% CI | Candidate BH p | Baseline 95% CI | Baseline BH p | Paired delta 95% CI | Paired BH p |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | [0.039051, 0.095478] | 0.000378 | [0.026960, 0.101660] | 0.002644 | [-0.028488, 0.033782] | 0.874625 |
| 2 (primary) | [0.038721, 0.096189] | 0.000309 | [0.028859, 0.101449] | 0.001774 | [-0.027990, 0.033441] | 0.869026 |
| 3 | [0.037535, 0.097249] | 0.000340 | [0.029017, 0.100038] | 0.001133 | [-0.028377, 0.033127] | 0.879824 |
| 4 | [0.036728, 0.097616] | 0.000283 | [0.030649, 0.098767] | 0.000756 | [-0.028501, 0.033647] | 0.872226 |

Point estimates are identical at every L: candidate 0.06709135190065288, baseline 0.06458482423268731 (aggregation-order differences <=3e-17 in retained summaries), paired difference 0.00250652766796555. All columns use two-sided percentile 95% intervals. The downloadable 12-row CSV contains unadjusted p-values, adjusted p-values, replicate counts and family sizes without six-decimal rounding.

## Stable primary conclusions

For each L, both selected methods retain positive equal-market macro Rank IC, positive lower confidence limits, 68-family BH p<.05 and positive-IC group fractions above .50: candidate 137/220 and baseline 127/220. Thus macro H1 is supported. Every paired interval includes zero and its five-candidate-family BH p exceeds .05; H2 remains unsupported. This is absence of demonstrated superiority, not equivalence. At primary L=2, no selected-pair market-horizon comparison passes the ten-cell BH family. At L=4, ID-20 alone passes that family (raw p=0.004799040, BH p=0.047990402). This local sensitivity result does not establish macro H2 or cross-market uniformity and is not corrected for examining four block lengths. All ten leave-one-market-out zero-test intervals remain above zero, with their original family correction. H3 remains a descriptive heterogeneity boundary.

## Changed secondary decisions

Seven row-by-L zero-test decisions change relative to L=2; these are not omitted in favor of a blanket robustness claim:

| block_length | analysis_id | L2_bh | sensitivity_bh | L2_significant | sensitivity_significant |
| --- | --- | --- | --- | --- | --- |
| 1 | HISTORICAL_MEAN_EXCESS_RETURN|excluding_best_horizon|exclude_40 | 0.0380615115585684 | 0.0571337286794196 | True | False |
| 1 | HISTORICAL_MEAN_EXCESS_RETURN|horizon|20 | 0.0433883067751374 | 0.0558422078896055 | True | False |
| 1 | HISTORICAL_MEAN_EXCESS_RETURN|market|VN | 0.0320804472596883 | 0.0675222052850845 | True | False |
| 1 | POOLED_LGBM_RANK_REGRESSION|fold|0 | 0.0330633468326583 | 0.0603874568176353 | True | False |
| 1 | POOLED_LGBM_RANK_REGRESSION|market_horizon|ID|40 | 0.0688465576721163 | 0.0490795973021861 | False | True |
| 3 | POOLED_LGBM_RANK_REGRESSION|market_horizon|ID|20 | 0.0618294666662015 | 0.031958402079896 | False | True |
| 4 | POOLED_LGBM_RANK_REGRESSION|market_horizon|ID|20 | 0.0618294666662015 | 0.0437233952255875 | False | True |

In particular, the baseline's h=20 zero test and its duplicate best-horizon-exclusion scope fail the BH .05 threshold at L=1, whereas they pass at L=2. These sensitivity results do not support universal local or horizon-level significance. They do not overturn either primary macro conclusion.

## Dependence and limits

The 120 short-lag diagnostics cover candidate, baseline and paired-difference series at lags 1-4 within ten market-horizon cells. Lag-1 sample correlations range from -0.330172 to 0.371814. Cells contain only 28 h=20 and 16 h=40 observations. Chronological lag distance changes at folds: there are three six-session boundary gaps per market-horizon cell, so forward labels overlap there (14 sessions for h=20; 34 for h=40). Evaluation stride therefore does not establish independent IC observations, even before considering predictor persistence and market conditions.

L=2 is pragmatic: it preserves short adjacent dependence while using 14 blocks for n=28 and eight for n=16. L=4 leaves only four blocks per h=40 resample. No optimal-block-length claim or independence test is made. The original separate-cell design preserves chronology and pairing but does not jointly resample cross-market or cross-horizon dependence; varying L does not validate those assumptions or cure developmental model selection.

## Exact procedure and verification

Within market x horizon, circular blocks are sampled from chronologically ordered, seed-averaged Rank IC values. Horizons are weighted by observed group counts (28:16 within market); the five market means receive equal weight. The paired test resamples the difference using matched dates. Zero tests retain 20,000 replicates and centered-error p-values; paired tests retain 5,000 replicates and the original two-tail sign p-values. Add-one corrections are preserved.

Each L recomputes all 68 zero tests, five candidate comparisons and ten selected-pair cells. Scope-qualified SHA-256 zero labels and the retained indexed paired schedules are recorded in audit/run1; the same deterministic streams are used across L as common random numbers, with L explicitly recorded in each output. No multiplicity guarantee across the four sensitivity specifications is asserted.

Two clean processes reproduce all 16 CSV artifacts byte for byte. A second implementation independently verifies primary zero/paired draws and scipy's BH adjustment for all families (24 checks). Thirty input/metric/target checks pass, including a separate algebraic Spearman calculation. See bootstrap_reproducibility_audit.json and the executed code/logs. No model was retrained.


## V2 exact audit correction

The seven previously reported events are seven BH-adjusted zero-test row-by-L crossings, covering six scope-qualified analysis IDs and five distinct observation/estimand scopes. All seven remain nominally significant under both compared specifications. They are not changes to primary L=2 inference. The broader audit additionally finds one paired ten-cell BH crossing (ID-20, L4) and two nominal-only zero-test crossings (candidate ID-40, L3/L4). See SEVEN_SIGNIFICANCE_DECISIONS_AUDIT.md and ALL_SIGNIFICANCE_CROSSINGS.csv for exact raw/BH values, families and classifications. No bootstrap or model training was rerun.

# Exact audit of the seven secondary significance decisions

All values are read from the previously executed L1/2/3/4 families. No training or bootstrap was rerun. Every complete family's BH correction was independently recalculated from its retained raw p-values and reconciled within 1e-12. Run1/run2 family hashes match. All 83 primary L2 family rows reconcile to the frozen submitted canonical L2 references; there are **zero changes to primary L2 inference**.

## What the seven actually count

There are exactly **seven BH-adjusted zero-test row-by-L threshold crossings**, involving six scope-qualified analysis IDs and five distinct observation/estimand scopes. They are comparisons of alternative L against primary L2, not seven revised primary hypotheses. The same Candidate ID20 zero-test analysis crosses at both L3 and L4. Baseline horizon20 and excluding-best-horizon40 use identical observations/estimands but retain different scope-qualified random streams and are separate rows in the original declared 68-test family; no family is silently deduplicated.

All seven rows remain nominally significant (raw p<.05) under both L2 and the crossing alternative. Thus all seven are genuine BH crossings, not nominal crossings mislabeled as multiplicity-adjusted findings. Significance uses the original strict p<.05 rule.

| analysis_id | alternative_L | L2_raw_p | L2_BH_p | alternative_raw_p | alternative_BH_p | L2_BH_significant | alternative_BH_significant |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline|excluding_best_horizon|exclude_40 | 1 | 0.022948853 | 0.038061512 | 0.034448278 | 0.057133729 | True | False |
| Baseline|horizon|20 | 1 | 0.026798660 | 0.043388307 | 0.032848358 | 0.055842208 | True | False |
| Baseline|market|VN | 1 | 0.018399080 | 0.032080447 | 0.042697865 | 0.067522205 | True | False |
| Candidate|fold|0 | 1 | 0.019449028 | 0.033063347 | 0.037298135 | 0.060387457 | True | False |
| Candidate|market_horizon|ID|40 | 1 | 0.044547773 | 0.068846558 | 0.028148593 | 0.049079597 | False | True |
| Candidate|market_horizon|ID|20 | 3 | 0.039098045 | 0.061829467 | 0.018799060 | 0.031958402 | False | True |
| Candidate|market_horizon|ID|20 | 4 | 0.039098045 | 0.061829467 | 0.027648618 | 0.043723395 | False | True |

### Individual claim impacts

| analysis_id | alternative_L | market | horizon | decision_change_type | manuscript_claim_impact |
| --- | --- | --- | --- | --- | --- |
| HISTORICAL_MEAN_EXCESS_RETURN|excluding_best_horizon|exclude_40 | 1 | ID,MY,TH,VN,PH | 20 | BH-adjusted only | Baseline h20 predictability is not BH-robust at L1. Requires horizon-specific qualification in III.C/V and supplement; macro H1 remains supported. |
| HISTORICAL_MEAN_EXCESS_RETURN|horizon|20 | 1 | ID,MY,TH,VN,PH | 20 | BH-adjusted only | Baseline h20 predictability is not BH-robust at L1. Requires horizon-specific qualification in III.C/V and supplement; macro H1 remains supported. |
| HISTORICAL_MEAN_EXCESS_RETURN|market|VN | 1 | VN | 20,40 | BH-adjusted only | Baseline VN zero-test evidence is not BH-robust at L1. Supports local heterogeneity qualification, not a change to macro H1. |
| POOLED_LGBM_RANK_REGRESSION|fold|0 | 1 | ID,MY,TH,VN,PH | 20,40 | BH-adjusted only | Candidate fold0 zero-test evidence is not BH-robust at L1. Supports temporal variability qualification; primary macro findings are unchanged. |
| POOLED_LGBM_RANK_REGRESSION|market_horizon|ID|40 | 1 | ID | 40 | BH-adjusted only | Candidate local zero-test evidence becomes BH-significant only in this sensitivity specification. This is not a candidate-minus-baseline superiority test and cannot establish macro H2. |
| POOLED_LGBM_RANK_REGRESSION|market_horizon|ID|20 | 3 | ID | 20 | BH-adjusted only | Candidate local zero-test evidence becomes BH-significant only in this sensitivity specification. This is not a candidate-minus-baseline superiority test and cannot establish macro H2. |
| POOLED_LGBM_RANK_REGRESSION|market_horizon|ID|20 | 4 | ID | 20 | BH-adjusted only | Candidate local zero-test evidence becomes BH-significant only in this sensitivity specification. This is not a candidate-minus-baseline superiority test and cannot establish macro H2. |

Market/horizon and full hypothesis labels are provided without abbreviation in SEVEN_SIGNIFICANCE_DECISIONS_AUDIT.csv. Market/fold scopes pool both h20/h40; the horizon20/exclude40 scopes cover all five markets. All seven belong to the same complete 68-test zero family, separately recomputed per L. CHANGED_ZERO_TESTS_ALL_L.csv provides all four L values and CIs for each analysis ID, not only its crossing specification.

## Additional findings the earlier narrative missed

| analysis_id | alternative_L | L2_raw_p | L2_BH_p | alternative_raw_p | alternative_BH_p | L2_BH_significant | alternative_BH_significant |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Candidate|market_horizon|ID|40 | 3 | 0.044547773 | 0.068846558 | 0.071696415 | 0.110803551 | False | False |
| Candidate|market_horizon|ID|40 | 4 | 0.044547773 | 0.068846558 | 0.107344633 | 0.148968062 | False | False |
| ('ID', 20) | 4 | 0.017996401 | 0.179964007 | 0.004799040 | 0.047990402 | False | True |

Candidate ID40 zero-test raw p crosses upward through .05 at L3 and L4, but its BH p is already above .05 at L2 and remains above .05. These are **two nominal-only** crossings and are not part of the seven BH crossings.

The paired ID20 comparison also crosses its separate **ten-cell BH** threshold at L4: raw p=.004799040, BH p=.047990402 versus L2 raw p=.017996401, BH p=.179964007. It remains nominally significant in both. This is an **eighth BH row-by-L crossing overall**, distinct from the seven zero-test crossings. The earlier claim that no paired cell passes BH at any L was incorrect and is corrected in V2. No five-candidate-family threshold crossing occurs.

The L4 ID20 result is a sensitivity-specific local finding. Its per-L ten-test BH correction does not correct selection across four examined block lengths. It cannot replace the prespecified L2 result or establish macro H2, broad superiority or uniformity.

## Consequences for manuscript claims

Primary macro H1 remains supported for both methods at every L; every candidate/baseline macro CI is above zero. Every macro paired CI contains zero, and macro H2 superiority remains unsupported. Primary Tables V-VII and Fig.1 retain L2 evidence; captions/body now state that scope explicitly. Section IV.B reports the L4 ID20 exception, and Section V limits local robustness. The abstract's primary results are unchanged. The conclusion is clarified as macro stability only. The supplement and response distinguish seven zero-family BH crossings, one additional paired-cell BH crossing, and two nominal-only crossings.

The seven crossings are not altered p-values or failed primary reproduction. They show local/horizon/fold sensitivity. The scientific problem was incomplete cross-family reporting and overly broad narrative, not evidence that the primary macro conclusions reverse. V2 corrects that problem without modifying any experimental output.

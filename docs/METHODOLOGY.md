# Methodology

This document restates the design that the code in `src/` executes. It adds no
method and removes none. Every value here is read from
`config/paper_config.yaml`, the frozen design lock (SHA-256
`46793a4266339f7c6f840947789a085de7de480d1077896d16c1e2c86290f130`), or from
the manuscript. Where the two could diverge, the manuscript is authoritative and
the difference is noted.

## 1. Estimand

The question is whether stocks can be ordered by their future *market-relative*
return out of sample, and separately whether a pooled machine-learning learner
adds reliable ordering value over strong baselines. The estimand is the
date-level Spearman rank correlation between a predicted score and the realised
within-market excess return. It is not directional accuracy, not a return, and
not a measure of profitability.

## 2. Markets, universe, sample

| Market | Index | Securities | Coverage |
|---|---|---|---|
| ID | IDX30 | 25 | 2016-01-04 – 2026-05-29 |
| MY | FBM KLCI | 27 | 2016-01-04 – 2026-05-29 |
| TH | SET50 | 27 | 2016-01-04 – 2026-05-29 |
| VN | VN30 | 30 | 2016-01-04 – 2026-06-01 |
| PH | PSEi | 30 | 2021-01-04 – 2026-06-01 |

139 securities, 288,482 source rows. The universe is the June 2026 constituent
list observed retrospectively; it is not point-in-time membership. Target
construction yields 568,604 stock-horizon rows in 21,264 eligible groups of
10-30 securities, and 220 evaluation groups.

## 3. Target

For stock *i*, market *m*, date *t*, horizon *h* (20 or 40 local sessions):

```
r(i,m,t,h) = P(i,m,t+h) / P(i,m,t) - 1
e(i,m,t,h) = r(i,m,t,h) - (1/N(m,t)) * sum_j r(j,m,t,h)
y(i,m,t,h) = percentile_rank(e(i,m,t,h))  within (market, date, horizon)
```

`P` is adjusted close. The group is retained only when it has at least 10
securities. Ranks use average ties and are expressed as a fraction. Relevance
grades for LambdaRank are `floor(clip(y - 1e-12, 0, 1) * 5)` clipped to 0-4.
`group_label_end_date` is the maximum `future_date` within the group and drives
purging.

## 4. Predictors

Nine signals, all derived from adjusted prices available at or before the
prediction date:

| Name | Construction |
|---|---|
| `momentum_20`, `momentum_60`, `momentum_120` | Adjusted-price percentage change over 20, 60, 120 sessions |
| `reversal_5` | Negative five-session percentage change |
| `historical_mean_excess_return_252` | 252-row rolling mean of daily stock return minus the same-date equal-weight same-market return, minimum 60 observations |
| `volatility_20`, `volatility_60` | Rolling sample standard deviation of daily returns, minimum 10 and 30 observations |
| `beta_60` | Rolling covariance of stock and equal-weight market daily returns divided by rolling market-return variance, minimum 30 observations |
| `residual_momentum_60` | 60-session momentum minus `beta_60` times 60-session momentum of a compounded equal-weight market proxy |

Normalisation is within each market-date-horizon group: non-finite values are
replaced by the contemporaneous cross-sectional median, values are converted to
average-tie percentile ranks, ranks are centred at 0.5 by subtracting 0.5, and
any still-undefined centred rank is set to zero. The lock names a
training-median fallback; because an all-missing group would receive one
constant and therefore the same centred rank zero, the two policies produce
identical model inputs. That equivalence was audited; the documentation, not the
behaviour, was inconsistent.

Pooled linear models receive the nine centred ranks plus market interactions.
Tree models receive the nine centred ranks plus an integer market code. No
volume, liquidity, fundamental, macro, or market-state variable enters any
model.

## 5. Models

Nine baselines, five pooled candidates, four exploratory ablations. All
hyperparameters were fixed before the outer evaluation; no outer-test tuning was
performed.

Baselines: `MOMENTUM` (`momentum_60_rank`), `REVERSAL` (`reversal_5_rank`),
`HISTORICAL_MEAN_EXCESS_RETURN` (`historical_mean_excess_return_252_rank`),
`LOW_VOLATILITY` (`-volatility_60_rank`), `BETA` (`beta_60_rank`),
`RESIDUAL_MOMENTUM` (`residual_momentum_60_rank`), `EQUAL_WEIGHT_LINEAR_SIGNAL`
(mean of seven rank signals), `LOCAL_RIDGE_RANKER` (ridge, alpha 10, trained on
the target market only), `LOCAL_HIST_GB_RANK_REGRESSION`
(HistGradientBoosting, 60 iterations, learning rate 0.05, 15 leaves, minimum 30
samples per leaf, L2 2.0).

Candidates, each trained with equal total weight per market:

| Candidate | Specification |
|---|---|
| `POOLED_RIDGE_RANKER` | Ridge on ranks plus market interactions, alpha 10 |
| `PAIRWISE_LOGISTIC_RANKER` | Logistic regression on within-group upper-minus-lower feature differences, C 0.1, at most 12 pairs per group, L-BFGS, 1,000 iterations |
| `LGBM_LAMBDARANK` | LightGBM LambdaRank, NDCG metric at 5/10/20, 80 estimators, learning rate 0.05, 15 leaves, depth 4, minimum 40 child samples, subsample 0.8, column sample 0.8, L2 5.0 |
| `POOLED_LGBM_RANK_REGRESSION` | LightGBM `regression_l2` on ranks plus market code, otherwise the same tree settings |
| `SIMPLE_RANK_ENSEMBLE` | Equal-weight mean of the within-group percentile ranks of the four candidates above |

Ablations: `ENSEMBLE_NO_RIDGE`, `ENSEMBLE_NO_PAIRWISE`,
`ENSEMBLE_NO_LAMBDARANK`, `ENSEMBLE_NO_LGBM_REGRESSION` — the ensemble with one
member removed. These are descriptive only; no interval or p-value is attached.

## 6. Validation

Four expanding purged outer folds per market and horizon. The last
`4 x 126 = 504` eligible dates of each market-horizon series form four
consecutive 126-date blocks. Within a block, evaluation dates are taken at the
horizon stride, producing 7 evaluation dates per 20-session fold and 4 per
40-session fold, hence 28 and 16 observations per market and 44 unique dates per
market.

Training rows are those whose `group_label_end_date` is strictly earlier than
the first test date, so no training label overlaps the test window. Training
dates are sampled every fifth date. The nominal 120,000-row cap is divided
equally across the five markets; realised contexts contain 40,687-53,382 rows
and 1,544-2,002 groups.

Seeds: 11, 23, 37, 53, 71. The deterministic baselines are computed once and
collapsed; only stochastic methods differ across seeds.

`src/experiment.py` asserts label maturity before fitting and raises if the
outer context contains an unmatured training label.

## 7. Metrics

Primary: date-level Spearman Rank IC between score and realised excess return.
A group with fewer than two assets, or zero variance in either input, scores
zero. Secondary diagnostics: NDCG@20, top-quintile precision, positive-IC rate,
and an uncosted top-minus-bottom realised excess-return difference. The last is
a diagnostic only: no turnover, spread, tax, impact, capacity, or execution cost
is modelled, and it is not interpreted as profitability.

## 8. Aggregation and inference

Rank IC is averaged within market, then averaged across the five markets with
equal weight. For stochastic methods, seed-level metrics are averaged within a
group before inference so that repeated seeds are not treated as independent
observations. This leaves 220 market-date-horizon observations.

| Family | Tests | Replicates | Block | Adjustment |
|---|---|---|---|---|
| Predictability against zero | 68 | 20,000 | 2, horizon-aware | one BH family over 68 |
| Candidate vs baseline, macro | 5 | 5,000 | 2 | one BH family over 5 |
| Selected pair, market-horizon cells | 10 | 5,000 | 2 | one BH family over 10 |

Resampling is circular moving-block at the market-horizon date-series level, and
draws are combined across horizons by observation count and across markets with
equal weight. Zero tests use a two-sided empirical p-value centred on the
observed statistic; paired tests use a two-sided empirical p-value on the
difference draws. Block length 2 is a declared choice, not an optimum; the
manuscript reports a block-length sensitivity check in its supplement.

Seed schedule: for the zero family, `seed = (20260730 + first four bytes of
SHA-256(label)) mod (2^32 - 1)` with
`label = method|scope_type|scope_value|frame_fingerprint|market=i|cell=j`. For
the paired macro family,
`seed = 20260729 + candidate_index*1009 + market_index*1009 + cell_index*9176 +
sum(ord(market))`. For the paired cell family,
`seed = 20260729 + cell_index*1009 + horizon + sum(ord(market))`. These are the
schedules that `scripts/reproduce_inference.py` implements and that reproduce
the archived tables.

## 9. Leakage controls

- All rolling windows are trailing; the only negative shift in `src/data.py`
  constructs `future_return`, `future_date`, and `future_adj_close`.
- Cross-sectional median imputation and ranking use only same-date
  observations, which is information-safe for a same-date estimand.
- Purging is by label maturity, not by a fixed gap: the maximum label-end date
  in the training set must precede the test start.
- Hyperparameters are fixed before the outer runs; no test-window tuning.
- Candidate and baseline selection use the same locked outer evidence, which
  makes the comparison developmental rather than independently confirmed.
- The leakage audit is reproduced in `results/evidence/TEMPORAL_LEAKAGE_AUDIT.csv`
  and the fold audit in `results/evidence/FOLD_AUDIT.csv`.

## 10. Implementation map

| File | Role |
|---|---|
| `src/data.py` | Config loading, feature construction, target definition, group audit, outer split boundaries, purged training and test selection |
| `src/legacy_models.py` | Method registry and all 18 model fits (`fit_and_score`) |
| `src/experiment.py` | One purged context: training selection, fitting, long-form prediction rows, maturity assertion |
| `src/metrics.py` | Group metrics, aggregation, BH adjustment, circular block bootstrap |
| `src/predictability.py` | Locked zero-test scope definitions and the predictability classifier |
| `scripts/run_experiment.py` | Stage driver: data, experiment, metrics |
| `scripts/reproduce_inference.py` | Recomputes all three inference families from published group metrics |

### Packaging adaptations

Three changes were made when the archive was published; none touches the design:

1. `src/data.py` resolves the data root as the repository root and strips the
   archive's `papers/paper_05_cross_sectional_ranking/` prefix from the locked
   source pattern. Behaviour is unchanged; `ASEAN_DATA_ROOT` can override the
   root.
2. `scripts/run_experiment.py`, `scripts/reproduce_inference.py`, and
   `scripts/make_figures.py` are new orchestration entry points. The archived
   project was driven by ad-hoc scripts that hard-coded archive paths; those
   scripts are listed in `docs/PROVENANCE.md` and were not shipped, because they
   cannot run outside the archive.
3. `config/smoke_config.yaml` and `data/sample/` were added for the smoke test
   and are labelled synthetic throughout.

The remaining `src/` files are byte-identical to the archived implementation;
hashes are in `docs/PROVENANCE.md`.

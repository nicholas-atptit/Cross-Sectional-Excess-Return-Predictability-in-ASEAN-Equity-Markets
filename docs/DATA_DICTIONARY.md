# Data dictionary

Schemas for every dataset in the repository. Column semantics were taken from
the code that produces them (`src/data.py`, `src/metrics.py`,
`scripts/reproduce_inference.py`), not from prose, and the published files were
inspected directly.

## 1. Input panel (not redistributed)

`claim_status=claim_eligible/market={market}/part-00000.parquet`, four columns as
in `../data/README.md`: `market` (string), `ticker` (string), `date` (date),
`adj_close` (float).

## 2. Derived panel (`outputs/cross_sectional_targets.parquet`, 41 columns)

Produced by `scripts/run_experiment.py --stage data`. Written to `outputs/`,
which is git-ignored because it contains per-security returns.

| Column | Type | Definition |
|---|---|---|
| `market`, `ticker`, `date` | string, string, datetime | Key from the input panel. |
| `adj_close` | float | Adjusted close at `date`. |
| `return_1`, `return_5`, `return_20`, `return_60`, `return_120` | float | Ticker-local percentage change over 1, 5, 20, 60, 120 sessions. |
| `momentum_20`, `momentum_60`, `momentum_120` | float | Equal to `return_*` for the same window. |
| `reversal_5` | float | `-return_5`. |
| `volatility_20`, `volatility_60` | float | Rolling standard deviation of `return_1` over 20 (min 10) and 60 (min 30) rows. |
| `market_return_1` | float | Equal-weight mean `return_1` across the market on `date`. |
| `market_momentum_60` | float | 60-session percentage change of a compounded equal-weight market proxy. |
| `daily_excess_return` | float | `return_1 - market_return_1`. |
| `historical_mean_excess_return_252` | float | 252-row rolling mean of `daily_excess_return`, minimum 60 observations. |
| `_stock_market_product`, `_market_square` | float | Rolling-input helpers for `beta_60`; present in the saved panel, unused downstream. |
| `beta_60` | float | `(mean(xy) - mean(x)mean(y)) / (mean(y^2) - mean(y)^2)` over 60 rows, minimum 30, where `x` is stock return and `y` is market return. |
| `residual_momentum_60` | float | `momentum_60 - beta_60 * market_momentum_60`. |
| `future_adj_close`, `future_date` | float, datetime | `adj_close` and `date` shifted back by `horizon` within ticker. |
| `future_return` | float | `future_adj_close / adj_close - 1`. |
| `horizon` | int | 20 or 40. |
| `group_size` | int | Number of securities in the market-date-horizon group. |
| `market_future_return` | float | Equal-weight mean `future_return` within the group. |
| `target_excess_return` | float | `future_return - market_future_return`. Group mean is zero by construction. |
| `target_rank` | float | Average-tie percentile rank of `target_excess_return` within the group, in (0, 1]. |
| `relevance_grade` | int8 | `floor(clip(target_rank - 1e-12, 0, 1) * 5)` clipped to 0-4. |
| `group_label_end_date` | datetime | Maximum `future_date` in the group; the purge boundary. |
| `<feature>_rank` | float | Nine columns: centred at 0.5 percentile rank of the feature within the group, undefined set to 0. These are the model inputs. |

Rows whose `horizon`-shifted target would be undefined are dropped, as are
groups with fewer than 10 securities.

## 3. `results/metrics/group_metrics.csv` (19,800 rows)

One row per market, horizon, outer fold, seed, date, and method.

| Column | Definition |
|---|---|
| `assets` | Group size. |
| `rank_ic` | Spearman correlation between `score` and `target_excess_return`; 0 if undefined. |
| `ndcg_at_20` | NDCG at `min(20, assets)` using `relevance_grade` as gain. |
| `top_quintile_precision` | Overlap of predicted and realised top `ceil(0.2 * assets)` divided by that count. |
| `top_minus_bottom_excess_return` | Realised mean excess return of the predicted top quintile minus the predicted bottom quintile. Uncosted; not profitability. |
| `positive_rank_ic` | 1.0 when `rank_ic > 0`, else 0.0. |

## 4. `results/metrics/metrics_*.csv`

`aggregate_metrics` output: `groups`, `mean_rank_ic`, `median_rank_ic`,
`mean_ndcg_at_20`, `mean_top_quintile_precision`,
`mean_top_minus_bottom_excess_return`, `positive_rank_ic_rate`, grouped by
`market`, `[market, horizon]`, `seed`, or `outer_fold`. `metrics_macro_equal_market.csv`
additionally reports `market_count` and `median_market_rank_ic` after averaging
market means with equal weight.

## 5. `results/metrics/outer_splits.csv` and `context_audit.csv`

`outer_splits.csv`: `market`, `horizon`, `outer_fold`, `test_start`, `test_end`,
`raw_test_dates` (always 126), `evaluation_dates` (7 for h=20, 4 for h=40),
`evaluation_date_values` (pipe-separated ISO dates).

`context_audit.csv`: one row per fitted context with `training_rows`,
`training_groups`, `training_markets`, `training_max_label_end_date`,
`test_rows`, `test_groups`, `methods`, `prediction_rows`, `pairwise_rows`,
`maturity_passed`, `runtime_seconds`.

## 6. `results/inference/CANONICAL_INFERENCE.csv` (83 rows)

| Column | Definition |
|---|---|
| `inference_id` | Family-specific key, e.g. `POOLED_LGBM_RANK_REGRESSION|overall|all`. |
| `family` | `zero_68`, `paired_5_candidates`, or `paired_10_market_horizon`. |
| `method` | Method name, or `candidate vs baseline` for paired families. |
| `scope` | `scope_type|scope_value` for zero tests; `macro_220_groups` or `market|horizon` for paired. |
| `estimate` | Macro mean Rank IC (zero) or mean paired difference (paired). |
| `ci_lower`, `ci_upper` | 2.5% and 97.5% quantiles of the bootstrap draws. |
| `raw_p`, `bh_adjusted_p` | Two-sided empirical p-value and its within-family BH adjustment. |
| `bootstrap_seed` | Human-readable seed derivation. |
| `replicate_count`, `block_length` | 20,000/2 for zero; 5,000/2 for paired. |
| `resampling_grain`, `aggregation_grain` | Text description of the resampling and weighting. |
| `code_sha256` | Hash of the archived script that produced the family. |
| `software_versions` | JSON of the pinned library versions. |
| `input_prediction_sha256` | Hash of the row-level prediction file used in the archived assembly; that file is not redistributed. |
| `canonical_status` | `CANONICAL` for every row. |

`CANONICAL_ZERO_TEST_FAMILY.csv` carries the same `analysis_id`,
`macro_mean_rank_ic`, `ci_*`, `raw_p_value`, `adjusted_p_value_bh` fields plus
`frame_fingerprint` (SHA-256 of the input metric frame) and the observation
counts. `PAIRWISE_TEST_FAMILY.csv` and `PRIMARY_CELL_BOOTSTRAP.csv` are the
paired inputs to the assembly.

## 7. `results/tables/*.csv`

Exports of the full-length working manuscript, in that draft's numbering. Column
names are human-readable (`Method`, `Mean Rank IC`, `95% CI`, ...) and the
mapping to the manuscript's Tables I-VII is in `../results/README.md`.

## 8. `results/evidence/*.csv`

`DATA_AUDIT.csv`: one row per market with source row counts, missing-value and
duplicate counts, adjustment status, and quality flags.
`FOLD_AUDIT.csv`: one row per market, horizon, and fold with training and test
boundaries, purge gap, and maturity pass.
`TEMPORAL_LEAKAGE_AUDIT.csv`: one row per predictor with its information cutoff
and implementation check.
`robustness_checks.csv`: the twelve prespecified guards and their pass flags.
`positive_ic_date_rates.csv`: positive-IC counts and rates per analysis id.
`ablation_results.csv`: the four leave-one-out ensemble contrasts.
`final_validation.json`, `primary_result_summary.json`: execution completeness
and the selected-pair summary.

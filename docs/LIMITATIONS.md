# Limitations

The paper states its own limitations; this document restates them, adds the ones
that matter for anyone reading the code, and separates what the evidence
supports from what it does not.

## 1. What this benchmark does not establish

- **No profitability, no economic value.** The top-minus-bottom quintile
  diagnostic is an uncosted realised excess-return difference. Turnover,
  spreads, taxes, market impact, capacity, portfolio constraints, and execution
  are absent. No number here is a strategy return.
- **No deployability.** The design is retrospective. Nothing was traded, and no
  prospective holdout exists.
- **No causality.** Cross-market differences and model differences are
  descriptive. No institutional, macro, or policy cause was measured.
- **No equivalence.** Failure to reject a zero paired difference is not evidence
  that the candidate and the baseline perform equally. The paired interval
  spans both signs.
- **No universal claim about machine learning.** Five pooled candidates under
  one feature set and one validation design do not support a general statement
  that ML fails in asset pricing. They support a narrower one: in this
  benchmark, the selected learner did not establish reliable incremental ranking
  value over a strong target-aligned rule.
- **Rank IC is not accuracy or return.** It measures monotone association. Two
  methods with the same Rank IC can differ entirely in return magnitude.

## 2. Sample and universe

| Limitation | Consequence |
|---|---|
| Universe is the June 2026 constituent list observed retrospectively (139 securities, five headline indices) | Survivorship and historical-membership bias. Index additions and deletions after each historical date are known to the sample definition. The 139 figure is not point-in-time membership. |
| Not the population of ASEAN listed stocks | Results describe five large-cap indices, not ASEAN equity markets generally. |
| PH history starts 2021-01-04 | Fewer observations and a different macro regime for one of five markets; the equal-market macro gives PH the same weight as a ten-year series. |
| VN and PH closes are used under a close-as-adjusted research assumption | Corporate-action adjustment semantics were not independently certified. If they are wrong, VN and PH returns and labels are affected; this is disclosed, not repaired. |
| VN contains 40 OHLC-bound violations across 21 tickers | Audited row by row: no model price, predictor, label, or evaluation observation is affected. These remain source-quality diagnostics. |
| PH has no volume coverage | Volume is not a model input, so this is a provenance gap rather than an experiment blocker. |

## 3. Informational scope

- Price-derived signals only. Nine features from adjusted close; no volume,
  liquidity, fundamentals, macro variables, or market-state indicators.
- No market-state conditioning, so the paper cannot say when predictability
  holds. It reports where and at which horizon, which is a weaker statement.
- No feature-group attribution or component-necessity inference. The four
  ensemble ablations are descriptive contrasts without intervals.

## 4. Validation and statistical power

- 220 primary observations, from 44 unique dates per market: 28 at h=20 and 16
  at h=40. The h=40 cells are thin, and cell-level intervals are correspondingly
  wide.
- Horizon-stride sampling does not create independent observations. Forward
  windows still overlap, and six-session gaps at fold boundaries do not remove
  that dependence.
- Block length 2 is a pragmatic choice, not an optimum. The block-length
  sensitivity check (L = 1-4) is published in `../results/sensitivity/`: the macro
  H1 and H2 conclusions hold at every L, seven BH-adjusted zero-test decisions
  change, and one cell (ID-20) passes its ten-test family only at L=4. That cell
  result is not corrected for examining four block lengths and does not establish
  macro H2 or cross-market uniformity.
- Circular moving-block resampling at the market-horizon level with equal market
  weighting is a declared design, not a universally valid correction. If
  dependence is stronger than the block structure captures, uncertainty is
  understated.
- Benjamini-Hochberg is applied to families of related tests. Its guarantee is
  weakened by dependence among them; the reported adjustment should be read as
  the declared design rather than a universal error-rate bound.
- Five seeds. Seed-level averaging prevents pseudo-replication in inference but
  does not explore model instability beyond those five draws.
- One prespecified robustness guard failed: NDCG@20 is not non-worse for the
  selected candidate (see `results/evidence/robustness_checks.csv`). H2 required
  non-worse secondary diagnostics, so H2 fails on breadth criteria as well as on
  the paired interval. This is reported, not explained away.

## 5. Selection and confirmation

- The candidate and the baseline were selected on the same outer evidence that
  is used to compare them. The comparison is therefore developmental, not
  independently confirmed, and is exposed to data snooping.
- No prospective holdout and no pre-registration were used. The design lock
  fixes the configuration before the outer runs, which limits but does not
  remove selection effects.

## 6. Inference provenance

The first release of the zero-test exports cannot be regenerated from the
archived code, inputs, and libraries; the seed schedule that produced it is not
retained. The paper discloses this and reports a canonical family with a fully
specified schedule that reproduces byte for byte. Only zero-test intervals and
their adjusted p-values changed. No point estimate, estimand, or conclusion
moved. `results/superseded/README.md` records the three hashes and the exact
field changes.

A second, smaller property of the same schedule: because the seed is derived
from a fingerprint of the aggregated metric frame, and a mean of five floats is
not bit-stable across summation implementations, the byte-identical
reproduction holds on the reference platform but not across platforms. Point
estimates, counts, and every BH significance decision are invariant; interval
endpoints move by at most 3.3e-3 for a genuinely different replicate stream.
`docs/REPRODUCIBILITY.md` gives the measurements and the two verification modes.

## 7. Limitations of this repository

- The licensed price panel is not redistributed, so the row-level results cannot
  be re-derived here. What can be re-derived is the inference, from published
  date-level metrics, and that reproduction is exact.
- The figures regenerate numerically but not byte-identically, because the
  Matplotlib version and font metrics differ from the submission environment.
- The archived table exports use the full-length working draft's numbering, not
  the manuscript's. `results/README.md` gives the mapping that was checked.
- The manuscript's formatted supplementary document is not published; its
  underlying tables are, in `results/sensitivity/`. The percentage and rounding
  conventions of the formatted document are therefore not reproducible here,
  only the values it reports.
- No licence has been assigned to this repository by the authors. Until one is,
  default copyright applies and reuse requires permission.

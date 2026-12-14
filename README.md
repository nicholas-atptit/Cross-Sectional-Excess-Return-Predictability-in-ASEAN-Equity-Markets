# Cross-Sectional Excess-Return Predictability in ASEAN Equity Markets: A Comparative Benchmark of Machine Learning and Traditional Methods

Research code and replication materials for the RIVF 2026 conference paper of the
same title.

| | |
|---|---|
| **Venue** | 2026 RIVF International Conference on Computing and Communication Technologies (RIVF) |
| **Camera-ready** | 6 pages, pp. 860-865, ISBN 979-8-3195-7893-8, (c) 2026 IEEE |
| **Authors** | Luong Minh Quan (Posts and Telecommunications Institute of Technology), Nguyen Nguyet Ha (National Economics University) |
| **DOI** | None established. Do not cite one. |
| **Repository role** | Code, configuration, and aggregate results. Not the manuscript. |

This repository does not redistribute the price panel, the row-level predictions,
or the camera-ready PDF. It does publish every aggregate table behind the
paper's numbers, and the inference can be recomputed exactly from what is here.

---

## 1. Research overview

Equity forecasting is usually posed as a directional question, and a directional
forecast can succeed by capturing a broad market move without identifying which
stocks will outperform their national peers. This study isolates the relative
question. For each market, date, and horizon, future stock returns are demeaned
by the equal-weight return of eligible same-market stocks, converted to
within-group percentile ranks, and evaluated with date-level Spearman Rank IC.

The paper separates two claims that are often conflated: whether future
market-relative returns are predictably rankable at all, and whether a pooled
machine-learning learner adds reliable ordering value over a demanding,
target-aligned baseline. The design answers the first affirmatively at the
regional macro level and the second negatively.

## 2. Objectives and questions

- **RQ1.** Are future market-relative returns predictably rankable out of sample
  across the five studied markets?
- **RQ2.** Does pooled machine learning provide reliable incremental ranking
  value over strong naive and statistical baselines?
- **RQ3.** How heterogeneous is performance across markets, horizons, seeds, and
  folds?
- **Descriptive extension.** Which saved ensemble components contribute
  materially to ranking performance? Reported without inferential claims.

Hypotheses as evaluated: **H1** each fixed selected method has positive
equal-market macro Rank IC; **H2** the selected pooled candidate reliably exceeds
the strongest eligible baseline on paired observations; **H3** predictability and
relative model performance are sufficiently uniform across markets and horizons.

## 3. Main contributions

1. A same-market excess-return target with rank-native evaluation, so that the
   estimand matches the ranking decision rather than a directional one.
2. A harmonised five-market ASEAN benchmark: 139 securities, two horizons, nine
   baselines, five pooled candidates, and four exploratory ensemble ablations,
   under one frozen configuration.
3. Information-safe temporal validation: expanding purged folds, label-maturity
   purging rather than a fixed gap, horizon-stride evaluation, and a training
   stride that prevents date-level pseudo-replication.
4. Dependence-aware inference with declared multiplicity: circular moving-block
   bootstrap at the market-horizon date level, seed collapsing before inference,
   equal-market aggregation, and three declared Benjamini-Hochberg families
   (68 zero tests, 5 candidate comparisons, 10 selected-pair cells).
5. A bounded negative result on incremental machine-learning value, with the
   candidate-versus-baseline interval, breadth counts, and a failed robustness
   guard all reported.

The contribution is an evaluation benchmark, not a new algorithm.

## 4. Dataset and market coverage

| Market | Index | Securities | Coverage | Target groups | Evaluation groups |
|---|---|---|---|---|---|
| ID | IDX30 | 25 | 2016-01-04 - 2026-05-29 | 4,516 | 44 |
| MY | FBM KLCI | 27 | 2016-01-04 - 2026-05-29 | 4,516 | 44 |
| TH | SET50 | 27 | 2016-01-04 - 2026-05-29 | 4,516 | 44 |
| VN | VN30 | 30 | 2016-01-04 - 2026-06-01 | 5,132 | 44 |
| PH | PSEi | 30 | 2021-01-04 - 2026-06-01 | 2,584 | 44 |
| **Total** | | **139** | | **21,264** | **220** |

288,482 source rows produce 568,604 stock-horizon rows. The universe is the June
2026 constituent list observed retrospectively: it is **not** point-in-time
membership and carries survivorship and historical-membership bias. ID, MY, and
TH use provider-adjusted closes. VN and PH are used under a documented
close-as-adjusted research assumption; that assumption was not independently
certified. See `data/README.md`.

Only market, ticker, date, and adjusted close enter the experiment: no volume,
liquidity, fundamental, or macro data.

## 5. Excess-return prediction framework

```
r(i,m,t,h) = P(i,m,t+h) / P(i,m,t) - 1
e(i,m,t,h) = r(i,m,t,h) - (1/N(m,t)) * sum_j r(j,m,t,h)
y(i,m,t,h) = percentile_rank(e(i,m,t,h))     within (market, date, horizon)
```

Groups with fewer than 10 securities are dropped. Ranks use average ties.
Relevance grades for LambdaRank are a five-level discretisation of `y`.

```mermaid
flowchart LR
  A["Adjusted-close panel<br/>5 markets, 139 securities"] --> B["9 trailing price signals"]
  A --> C["Forward 20/40-session returns"]
  C --> D["Same-market excess return<br/>e = r - mean_m(r)"]
  D --> E["Within-group percentile rank<br/>target y"]
  B --> F["Within-group centred ranks<br/>model inputs"]
  E --> G["4 expanding purged folds<br/>126-date blocks, horizon stride"]
  F --> G
  G --> H["9 baselines / 5 pooled candidates<br/>4 ensemble ablations"]
  H --> I["Date-level Spearman Rank IC<br/>seed-averaged within group"]
  I --> J["Equal-market macro aggregation<br/>220 observations"]
  J --> K["Paired 5,000-replicate bootstrap<br/>zero 20,000-replicate bootstrap<br/>BH families 5 / 10 / 68"]
```

## 6. Traditional and machine-learning benchmark

**Baselines (9).** Six deterministic single-signal rules (momentum, reversal,
historical mean excess return, low volatility, beta, residual momentum), an
equal-weight linear signal, local ridge rank regression, and a local histogram
gradient-boosted rank regression. Historical mean excess return is treated as a
substantive persistence comparator, not a placeholder.

**Pooled candidates (5).** Pooled ridge rank regression, pairwise logistic
ranking, LightGBM LambdaRank, LightGBM rank regression, and an equal-rank
ensemble of those four. Each is trained with equal total weight per market.

**Ablations (4).** The ensemble with one member removed, retained for
descriptive contrast only.

Hyperparameters are frozen in `config/paper_config.yaml` and listed in
`docs/METHODOLOGY.md`. No outer-test tuning was performed.

## 7. Experimental design

Four expanding purged outer folds per market and horizon. The last
`4 x 126 = 504` eligible dates form four consecutive 126-date blocks; evaluation
dates are taken at the horizon stride, giving 7 dates per 20-session fold and 4
per 40-session fold. Training rows require a label-end date strictly earlier than
the first test date, are sampled every fifth date, and are capped at 120,000
rows allocated equally across markets. Seeds: 11, 23, 37, 53, 71.

The archived run covers 200 contexts (5 markets x 2 horizons x 4 folds x 5 seeds),
18 methods per context, 548,010 long-form prediction rows, and 19,800 date-level
group metrics.

## 8. Evaluation methodology

Primary metric: date-level Spearman Rank IC between predicted score and realised
within-market excess return. Secondary diagnostics: NDCG@20, top-quintile
precision, positive-IC rate, and an uncosted top-minus-bottom realised
excess-return difference.

Aggregation: mean within market, then equal weight across the five markets,
leaving 220 market-date-horizon observations. Seed-level metrics are averaged
within a group before inference so that repeated seeds are not treated as
independent dates.

Inference: circular moving-block bootstrap with block length 2, resampled within
market and horizon, 5,000 replicates for paired comparisons and 20,000 for
predictability against zero. Three declared BH families: 68 zero tests, five
candidate-versus-baseline macro comparisons, ten selected-pair market-horizon
cells. H1 requires a positive macro mean, an interval above zero, adjusted
p < 0.05, and a positive-IC date rate above 0.50. H2 additionally requires
breadth across markets, cells, seeds, and folds, non-worse secondary
diagnostics, and prespecified robustness guards.

## 9. Main empirical findings

| Quantity | Candidate (pooled LightGBM rank regression) | Baseline (historical mean excess return) |
|---|---|---|
| Equal-market mean Rank IC | 0.067091 | 0.064585 |
| 95% moving-block CI | [0.038721, 0.096189] | [0.028859, 0.101449] |
| BH-adjusted p (68-test family) | 0.000309 | 0.001774 |
| Positive-IC groups | 137 / 220 (62.27%) | 127 / 220 (57.73%) |

**H1 is supported** for both fixed methods at the equal-market macro level.

**H2 is not supported.** The paired candidate-minus-baseline difference is
0.002507 with a 95% CI of [-0.027990, 0.033441] and a five-test BH-adjusted
p of 0.869026. The candidate leads in 1 of 5 markets and 3 of 10 market-horizon
cells, and one prespecified robustness guard — NDCG@20 not worse — fails. The
interval does not establish equivalence.

**H3 is not supported.** Local results are heterogeneous across markets,
horizons, seeds, and folds; H3 is diagnosed from local estimates and has no
formal equality test.

**Ablations are descriptive only.** Removing LambdaRank lowers the ensemble's
macro Rank IC by 0.001850 and removing pooled LightGBM rank regression by
0.018567, without intervals or multiplicity correction.

![Candidate-minus-baseline Rank IC by market and horizon. Error bars are two-sided 95% paired moving-block intervals; no cell passes the separate ten-test BH family.](results/figures/manuscript/figure03_paired_rank_ic_differences.png)

*Figure 1 of the paper, regenerated from the published inference tables by
`scripts/make_figures.py`.*

**Block-length sensitivity.** Repeating all three families at L = 1, 3, 4 leaves
the two headline conclusions unchanged: both methods keep a positive macro mean,
a positive lower limit, and a 68-family BH p below 0.05, and every paired
interval still includes zero. Seven BH-adjusted zero-test decisions change, and
the ID-20 cell passes its ten-test family only at L = 4 (raw p 0.004799, BH
p 0.047990), which is a local sensitivity result and not evidence for H2. The
tables are in `results/sensitivity/`.

Cross-sectional predictability is therefore supported at the regional macro
level, while statistically reliable incremental machine-learning superiority and
cross-market uniformity are not. The benchmark is retrospective and establishes
neither profitability nor prospective deployability.

## 10. Repository structure

```
.
├── README.md
├── CITATION.cff
├── requirements.txt
├── config/
│   ├── paper_config.yaml          # frozen design lock, byte-identical to the archive
│   └── smoke_config.yaml          # synthetic smoke-only configuration
├── data/
│   ├── README.md                  # required schema, provenance, redistribution status
│   └── sample/synthetic/          # simulated panel for the smoke test
├── src/
│   ├── data.py                    # features, targets, group audit, splits, purged selection
│   ├── legacy_models.py           # method registry; all 18 fits
│   ├── experiment.py             # one purged context
│   ├── metrics.py                # Rank IC, NDCG, aggregation, bootstrap, BH
│   └── predictability.py         # locked zero-test scopes
├── scripts/
│   ├── run_experiment.py         # stage driver: data, experiment, metrics
│   ├── reproduce_inference.py    # 83 inference rows from published metrics
│   ├── make_figures.py           # manuscript figures from published tables
│   ├── verify_artifacts.py       # checksum and coverage check of the manifest
│   ├── synthetic_panel.py        # deterministic simulated panel
│   └── make_synthetic_sample.py  # writes data/sample/
├── tests/
│   ├── test_pipeline.py          # end-to-end smoke on synthetic data
│   └── test_inference.py         # bootstrap, BH, frozen-table consistency
├── results/
│   ├── ARTIFACT_MANIFEST.csv     # 102 artifacts: path, size, SHA-256, status
│   ├── inference/                # canonical 83-row inference record
│   ├── metrics/                  # date-level Rank IC and aggregations
│   ├── tables/                   # archived table exports
│   ├── sensitivity/              # block-length L=1-4 families (Supplementary Table S1)
│   ├── figures/                  # manuscript, experiment, supplementary figures
│   ├── evidence/                 # leakage, fold, data-quality, robustness audits
│   └── superseded/               # pre-revision exports, retained as audit evidence
├── .github/workflows/
│   └── verify.yml                # checksums, tests, inference reproduction
└── docs/
    ├── METHODOLOGY.md
    ├── DATA_DICTIONARY.md
    ├── REPRODUCIBILITY.md
    ├── LIMITATIONS.md
    └── PROVENANCE.md
```

## 11. Installation

Python 3.13 with the pinned versions recorded by the locked run:

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

| Library | Version |
|---|---|
| numpy | 2.2.6 |
| pandas | 2.3.3 |
| scipy | 1.17.1 |
| scikit-learn | 1.8.0 |
| lightgbm | 4.6.0 |
| pyarrow | 23.0.1 |
| pyyaml | 6.0.3 |
| matplotlib | any recent version (figures only) |

## 12. Data preparation

Obtain adjusted-close histories for the five indices under your own data licence
and write one Parquet partition per market:

```
<root>/claim_status=claim_eligible/market={ID,MY,TH,VN,PH}/part-00000.parquet
```

Required columns: `market`, `ticker`, `date`, `adj_close`. Set `ASEAN_DATA_ROOT`
to `<root>`; it defaults to this repository's `data/` directory. The pipeline
normalises dates, drops rows with missing prices, rejects duplicate
market/ticker/date keys, and builds every feature and label itself. Full schema
and provenance: `data/README.md` and `docs/DATA_DICTIONARY.md`.

For the synthetic sample, no preparation is needed — it ships in `data/sample/`.

## 13. Reproducing experiments

```bash
# checksums: every published artifact against its recorded SHA-256
python scripts/verify_artifacts.py

# smoke: synthetic panel, seconds, no licensed data
pytest tests -q
python scripts/run_experiment.py --smoke --stage all

# inference: recompute all 83 reported intervals and p-values (about a minute)
python scripts/reproduce_inference.py --verify

# figures: regenerate the four manuscript figures
python scripts/make_figures.py --output outputs/figures

# full experiment, if you hold the panel
export ASEAN_DATA_ROOT=/path/to/harmonised
python scripts/run_experiment.py --stage data
python scripts/run_experiment.py --stage experiment
python scripts/run_experiment.py --stage metrics
python scripts/reproduce_inference.py --verify --metrics outputs/metrics/group_metrics.csv
```

The first three steps require no licensed data and no credentials; they are the
ones the GitHub Actions workflow `.github/workflows/verify.yml` executes.

### What has actually been verified

| Claim | Status |
|---|---|
| Code runs end to end (synthetic panel) | **Reproduced** — 11 tests pass; 4 contexts, 18 methods, 504 group metrics |
| 83 inference rows follow from published date-level metrics | **Reproduced** — `--verify` PASS; zero family byte-identical (`7791b2f5…`) |
| Published artifacts match their recorded checksums | **Verified** — 102/102 rows in `results/ARTIFACT_MANIFEST.csv`, no unlisted file |
| Block-length sensitivity at L=2 matches the reproduced inference | **Cross-verified** — 68/5/10 rows, max difference 0, 0, 1.11e-16; L=1,3,4 are archived, not recomputed here |
| Manuscript figures follow from published tables | **Partially reproduced** — same content, near-identical dimensions, not byte-identical |
| Row-level results follow from the price panel | **Not re-executed** — the licensed panel is withheld |
| Original zero-test export can be regenerated | **Not reproducible** — documented seed-provenance defect, superseded by the canonical family |

`docs/REPRODUCIBILITY.md` gives the commands, expected output, and the limits of
each claim. No result in this repository has been re-derived from prices while
preparing the publication, and none is claimed to have been.

## 14. Data availability and restrictions

| Item | Status |
|---|---|
| Vendor adjusted-close rows (all five markets) | Not redistributed. Redistribution rights not established. |
| Row-level targets and predictions | Not redistributed. They reveal per-security forward returns. |
| Date-level Rank IC, aggregate tables, inference, figures | Published. No prices, no security identifiers. |
| Synthetic sample panel | Published and labelled; not research data. |
| Camera-ready PDF | Not published. IEEE copyright. |

The sources are documented in `data/README.md` so the panel can be rebuilt under
the appropriate licence. Re-derived inputs will not be byte-identical to the
archived ones, so exact point estimates require the original files.

## 15. Computational requirements

No GPU. The archived run recorded 200 contexts with a per-context maximum of 3.6
s and a total of 576 s of context runtime, on 40,687-53,382 training rows and
1,544-2,002 training groups per context. Peak memory is dominated by the panel
(568,604 rows x 41 columns) and stays well under 1 GB. The inference reproduction
is single-threaded and finishes in about a minute. Training is seeded and
deterministic for a fixed panel and pinned libraries; stochastic method rows can
differ in the last digits across operating systems.

## 16. Research limitations

Current-constituent universe with survivorship and historical-membership bias;
VN/PH close-as-adjusted treatment is an assumption, not a certified property;
price-only features with no fundamentals, volume, liquidity, or market state; 220
inferential observations and only 16 horizon-40 dates per market; block length 2
is pragmatic, not optimal, and overlapping forward windows mean the observations
are not independent; BH over dependent tests weakens the multiplicity guarantee;
candidate and baseline were selected on the same outer evidence, so the
comparison is developmental; non-rejection of H2 is not equivalence; ablations
carry no inference; and no profitability, causality, or deployability claim is
supported. One prespecified robustness guard (NDCG@20 not worse) failed.

Full treatment, including the block-length sensitivity result and the
inference-provenance repair, in `docs/LIMITATIONS.md`.

## 17. Citation

```bibtex
@inproceedings{luong2026crosssectional,
  title     = {Cross-Sectional Excess-Return Predictability in {ASEAN} Equity Markets:
               A Comparative Benchmark of Machine Learning and Traditional Methods},
  author    = {Luong, Minh Quan and Nguyen, Nguyet Ha},
  booktitle = {2026 RIVF International Conference on Computing and Communication
               Technologies (RIVF)},
  pages     = {860--865},
  year      = {2026},
  publisher = {IEEE},
  isbn      = {979-8-3195-7893-8}
}
```

Machine-readable metadata is in `CITATION.cff`. No DOI is asserted because none
has been verified.

Repository maintenance (this code, packaging, and documentation) is not the same
as academic authorship. Both authors above authored the paper; see
`docs/PROVENANCE.md` for what was added or adapted for publication.

## 18. Authors and affiliations

| Author | Affiliation | Contact |
|---|---|---|
| Luong Minh Quan | Posts and Telecommunications Institute of Technology, Hanoi, Vietnam | quanlm.b24kd070@stu.ptit.edu.vn |
| Nguyen Nguyet Ha | National Economics University, Hanoi, Vietnam | 11230058@st.neu.edu.vn |

## 19. Acknowledgements

The camera-ready manuscript contains no acknowledgement section and no funding
statement, so none is asserted here.

## 20. License

No licence has been assigned to this repository by the authors. Default copyright
applies: reuse, redistribution, or derivative work requires the authors'
permission. A licence should be added before any external reuse is expected.

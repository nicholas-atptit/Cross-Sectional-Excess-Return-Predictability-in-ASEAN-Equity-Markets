# Synthetic sample

`synthetic/` contains simulated daily prices for two fictional market codes and
24 simulated series. It exists so that `scripts/run_experiment.py --smoke` and
`tests/` can execute the real pipeline — feature construction, target and rank
definition, purged splits, model fitting, metrics — without any licensed data.

**This is not research data.** No number computed from it appears in the paper.

| Property | Value |
|---|---|
| Generator | `../../scripts/make_synthetic_sample.py`, calling `../../scripts/synthetic_panel.py` |
| Seed | `20260714` |
| Tickers | `SYN000` … `SYN011` per market |
| Markets | `ID`, `MY` (labels only; the series are simulated) |
| Sessions | 760 business days from 2019-01-02 |
| Model | Common market factor per market, ticker beta in [0.6, 1.4], idiosyncratic normal noise, small ticker drift |
| Rows | 18,240 |
| Layout | `synthetic/market=<code>/part-00000.parquet`, matching the pipeline's source pattern |

Verify the committed bytes:

```bash
cd data/sample/synthetic && sha256sum -c SHA256SUMS.txt
```

Regenerate (the files must be byte-identical, since the generator is
deterministic):

```bash
python scripts/make_synthetic_sample.py
```

The two market labels are used because the pipeline aggregates equal-weighted
across markets; they carry no economic meaning here.

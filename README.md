# ETF Evaluation Engine

A dependency-free Python starter for transparent, evidence-first ETF research. It separates unverified evidence from confirmed ratings, calculates holdings overlap and risk statistics, and never authorizes trades. All bundled examples are invented.

## Quick start
Requires Python 3.10+.
```sh
python engine.py score evidence.json --as-of 2026-01-01
python engine.py overlap holdings_a.csv holdings_b.csv
python engine.py performance nav.csv
python -m unittest -v
```

## Methodology
The nine categories allocate 100 points across 19 weighted rows: holdings quality (20), valuation (20), risk-adjusted performance (15), diversification (10), earnings growth (10), tax/domicile (10), expense/tracking (5), dividend sustainability (5), macro exposure (5). See WEIGHTS in engine.py for subcriteria. The default qualification hurdle is 80. It is a screening convention, not a recommendation or prediction.

Evidence JSON consists of criterion, points, state, source, and as_of (ISO date). States are missing, provisional, verified, or approved_policy (tax assumptions only). The scorer validates limits, dates, unique criteria and mandatory provenance. A reviewer must determine points and verify original sources; a source string alone is not proof. Stale evidence is excluded; the default freshness limit is 365 days and can be adjusted per run. A verified final score requires all weighted rows to be reviewed or approved policy. Missing evidence is never normalized to a full score. A provisional ceiling assumes no revision to currently assessed points; the verified ceiling allows improvement in all unverified points.

The holdings tool imports full normalized weights (fractions, not percentages), with stable security identifiers and total weight approximately one. Overlap is the sum of minimum common security weights. The caller must verify matching identifiers, dates, coverage, and compatible holdings conventions. No inference from top-ten holdings.

The performance tool takes a regularly spaced, dividend-reinvested total-return NAV series in one currency. It returns cumulative return, sample-volatility annualized with the selected observation frequency, annualized arithmetic Sharpe with a user-supplied annual risk-free rate, and maximum drawdown. Use suitable complete observation periods; the tool does not detect missing trading days or infer source accuracy.

## Project status
Prototype, not a complete automated research platform. No live feeds, data redistribution, forecast models, brokerage access, or automatic point-awarding thresholds are included. Automatic sourcing adapters, metric-specific freshness limits, fully documented scoring bands, provider licensing review, and independent validation remain future work. No claim of community usage or eligibility for any support program.

## Contributing
Use public or synthetic examples only. Do not include portfolio balances, positions, account identifiers, credentials, private spreadsheets, or proprietary data. Submit reproducible tests with changes. Licensed under MIT. See LICENSE.

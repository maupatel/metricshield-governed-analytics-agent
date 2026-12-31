# Data contracts and SLOs (DA unit, Dec 30, 2026)

MetricShield refuses for two different reasons, and they must not blur:

1. The question is not allowed or not answerable from definitions (RAG gate).
2. The table behind the metric is not currently trustworthy (this contract).

## Contract shape

`data/contracts/fct_daily_store_sales.json` declares, per table: owner,
grain, required columns, accepted values, completeness floors per column,
a freshness SLO (newest `loaded_at` within 30 hours for a daily table
loaded by 06:00 CT), and a minimum row volume.

## Receipts, not vibes

`src/metricshield/contracts.py` checks every rule and returns one receipt
per rule: rule name, pass or fail, and the measured value against the
threshold. `contract_verdict` answers only when every rule passes, and a
refusal names the exact failed rules, for example `freshness.slo` or
`completeness.refunds`. That naming is the product: a user who hears which
rule failed can fix the pipeline instead of arguing with the agent.

## Why these rules

- Grain uniqueness catches double loads, the classic silent revenue
  inflator.
- Accepted values catch a new region code landing before reporting knows
  about it.
- Completeness floors are per column because `refunds` missing at 10%
  breaks net revenue while `orders` missing does not.
- Freshness is an SLO with an owner, not a hope. A stale table produces a
  refusal, not a confident answer from yesterday.

## Next DA steps

- Lineage receipt: which contract version gated each answer.
- Accuracy SLO: reconcile `gross_sales` against a control total.
- dbt-style model layer over the synthetic warehouse with the same checks
  expressed as tests.

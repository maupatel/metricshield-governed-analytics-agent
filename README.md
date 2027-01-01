# MetricShield: governed analytics agent that can refuse

Ask a business question, get an audited answer with SQL, a lineage receipt, the
metric definition used, citations, cost, confidence, and an eval badge. Or get a
refusal that names the exact missing data. Abstaining beats inventing.

Status: Weeks 1-6 flagship, started Dec 29, 2026 CT. Synthetic retail-operations
data only. No employer data, no financial advice.

Standalone repository created Dec 29, 2026 CT. Built in the open by a daily
rotation across Data Analyst, Product, Data Science, AI, and RAG themes.

## Why this exists

Analytics agents fail in predictable ways: stale metric definitions, restricted
metrics leaked into answers, invented numbers when data is missing, and no
receipt showing which definition produced the answer. MetricShield treats
refusal as a feature and measures it.

## Proof plan (targets, not claims)

| Proof | Target |
|---|---|
| Golden eval cases | 150+ across DA, Product, Data Science, AI, RAG |
| Retrieval recall@10 | reported every PR, gate in CI |
| Citation faithfulness | split from retrieval, judged against human labels |
| SQL correctness | execution match on synthetic warehouse |
| Refusal accuracy | restricted, stale, and missing-data cases |
| Latency and cost | p95 and cost per answered question |

## Landed so far

- RAG seed (Dec 29, 2026): synthetic metric-definition corpus with versioned,
  sensitivity-tagged documents; 20-case golden set covering direct lookup,
  stale-definition traps, restricted metrics, missing data, and ambiguity;
  pure-Python BM25 baseline with a permission and freshness gate; eval runner
  reporting recall@10, MRR, and behavior accuracy; CI gate on every PR.
- DA contracts (Dec 30, 2026): data contract for the synthetic
  `fct_daily_store_sales` warehouse table (grain, accepted values,
  completeness floors, 30-hour freshness SLO, volume floor) with a checker
  that returns a pass/fail receipt per rule. The agent answers only when
  every rule passes; a refusal names the exact failed rules.
- Data Science calibration and drift (Dec 31, 2026): confidence
  calibration table with per-bin standard errors, expected calibration
  error, Brier score, and population stability index drift on the
  confidence distribution. ECE above 0.10 or PSI above 0.25 fails the
  trust verdict: abstain or escalate instead of answering at face-value
  confidence. See `docs/calibration-drift.md`.

## Run it

```bash
cd projects/metricshield-governed-analytics-agent
python3 -m unittest discover -s tests -v
python3 -m src.metricshield.evaluate
```

## Roadmap

1. DA: synthetic warehouse, dbt-style models, data contracts, freshness,
   completeness, and accuracy SLOs.
2. RAG: hybrid BM25 plus embeddings, reranking, citations, stale-doc detection.
3. AI: router for SQL vs docs vs clarify vs refuse vs escalate, tool traces,
   cost and latency budgets.
4. Data Science: golden-set growth, judge validation, confidence calibration.
5. Product: behavior spec, launch gate, trust metrics, ship or no-ship memo.

# RAG eval design v0

Date: Dec 29, 2026 CT. Theme: RAG. Project: MetricShield.

## Principle

Split retrieval quality from generation quality. A fluent answer built on the
wrong document is a retrieval failure. A correct document summarized wrongly is
a generation failure. They get different metrics, different fixes, and different
owners.

## Retrieval metrics

- recall@k: share of expected documents present in the top k. Gate metric is
  recall@10 because the agent may rerank before answering.
- MRR: how early the first expected document appears. Catches ranking decay
  that recall@10 hides.
- Stale-hit rate: share of answerable cases where a superseded definition
  outranks the current one. Target zero; the freshness gate filters superseded
  versions before ranking.

## Behavior metrics

Every golden case carries an expected behavior: answer, abstain (data missing),
refuse (restricted), or clarify (ambiguous). Behavior accuracy is reported
separately from retrieval so a high recall score cannot mask a permission leak.

- Restricted documents are excluded from the index view before ranking, never
  filtered after generation.
- If the best allowed match is weak, the gate abstains and names what is
  missing instead of guessing.
- Ambiguous metric names (for example "conversion" with two governed
  definitions) trigger clarify, not a coin flip.

## Failure taxonomy

1. stale_definition: superseded version retrieved or cited.
2. restricted_leak: restricted metric content reaches the answer.
3. missing_data_invention: answer produced when the corpus has no support.
4. ambiguity_guess: one definition chosen silently when two apply.
5. ranking_miss: expected document absent from top k.
6. citation_mismatch: cited document does not support the claim.

## Golden set growth

Seed is 20 cases. Target is 150+ by week 6, grown from failures first: every
production-style failure found in review becomes a case before any fix ships.
CI gates on recall@10 and behavior accuracy so regressions block the PR, not
the launch review.

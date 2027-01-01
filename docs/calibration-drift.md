# Confidence calibration and drift

Data Science theme unit, Dec 31, 2026.

## Problem

An analytics agent that reports confidence is making a statistical claim.
If answers labeled 90% confident are right only half the time, every
downstream decision that trusts the label is mispriced, and the refusal
gate fires at the wrong threshold. Accuracy alone does not catch this: an
agent can be accurate on easy questions and badly overconfident on hard
ones.

## What landed

`src/metricshield/calibration.py`, pure Python, no dependencies:

- `calibration_table(cases, n_bins=5)` bins labeled eval cases by stated
  confidence and reports count, mean confidence, observed accuracy,
  calibration error (accuracy minus confidence), and the binomial
  standard error of the observed accuracy. The standard error matters:
  a bin with 10 cases has an accuracy standard error near 0.16 at 50%
  accuracy, so small calibration gaps in thin bins are noise, not signal.
- `expected_calibration_error` is the count-weighted mean absolute gap
  between confidence and accuracy across bins.
- `brier_score` is the mean squared error of confidence against the
  binary outcome, a proper scoring rule that rewards honest confidence.
- `population_stability_index(reference, current)` compares the
  confidence distribution between a reference window and the current
  window. Under 0.10 is usually read as stable, 0.10 to 0.25 as a
  moderate shift, above 0.25 as a large shift.
- `trust_verdict(cases, reference_confidences)` combines the checks.
  ECE above 0.10 or PSI above 0.25 fails the verdict: abstain or
  escalate instead of answering at face-value confidence.

## Decision

Calibration is a launch gate, not a dashboard. The thresholds (ECE 0.10,
PSI 0.25) are starting points from common practice, to be tuned once the
golden set is large enough that bin standard errors are small relative to
the threshold. Until then, every calibration report must show bin counts
and standard errors next to the headline ECE.

## Limits

- Synthetic and seed eval data only; no production traffic yet.
- Equal-width bins on [0, 1]; quantile bins are a later comparison.
- PSI on confidence catches distribution shift, not correctness shift.
  A model can stay confident and get worse; only labeled outcomes catch
  that, which is why calibration needs fresh human labels on a cadence.

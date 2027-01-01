"""Confidence calibration and score drift for MetricShield evals.

Data Science theme unit: an analytics agent that reports confidence must
prove the number means something. If the agent says 90% confident, about
90% of those answers should be right. This module bins past eval cases by
stated confidence, compares mean confidence with observed accuracy per bin
(with a standard error, so thin bins cannot masquerade as reliable), and
summarizes the gap as expected calibration error (ECE) and Brier score.

It also measures drift in the confidence distribution itself with the
population stability index (PSI) between a reference window and a current
window. A shifted confidence distribution is an early warning that the
question mix, the corpus, or the model changed before accuracy visibly
drops.

Gate: if ECE exceeds 0.10 or PSI exceeds 0.25, the agent should abstain
or escalate instead of answering at face-value confidence. Thresholds are
starting points to be tuned on labeled data, not universal constants.

Synthetic data only. No employer data.
"""

import math

ECE_LIMIT = 0.10
PSI_LIMIT = 0.25
PSI_EPSILON = 1e-4


def calibration_table(cases, n_bins=5):
    """Bin cases by stated confidence.

    cases: iterable of {"confidence": float in [0, 1], "correct": bool}.
    Returns one dict per non-empty bin, lowest confidence first:
    bin, count, mean_confidence, observed_accuracy, calibration_error
    (accuracy minus confidence), accuracy_se (binomial standard error of
    the observed accuracy).
    """
    if n_bins < 1:
        raise ValueError("n_bins must be at least 1")
    buckets = [[] for _ in range(n_bins)]
    for case in cases:
        confidence = float(case["confidence"])
        if not 0.0 <= confidence <= 1.0:
            raise ValueError(f"confidence out of [0, 1]: {confidence}")
        index = min(int(confidence * n_bins), n_bins - 1)
        buckets[index].append((confidence, bool(case["correct"])))
    table = []
    for index, bucket in enumerate(buckets):
        if not bucket:
            continue
        count = len(bucket)
        mean_confidence = sum(c for c, _ in bucket) / count
        accuracy = sum(1 for _, ok in bucket if ok) / count
        table.append({
            "bin": index + 1,
            "count": count,
            "mean_confidence": mean_confidence,
            "observed_accuracy": accuracy,
            "calibration_error": accuracy - mean_confidence,
            "accuracy_se": math.sqrt(accuracy * (1.0 - accuracy) / count),
        })
    return table


def expected_calibration_error(cases, n_bins=5):
    """Count-weighted mean absolute calibration error across bins."""
    cases = list(cases)
    if not cases:
        raise ValueError("cases must be non-empty")
    table = calibration_table(cases, n_bins=n_bins)
    total = sum(row["count"] for row in table)
    return sum(
        row["count"] / total * abs(row["calibration_error"]) for row in table
    )


def brier_score(cases):
    """Mean squared error of confidence against the binary outcome."""
    cases = list(cases)
    if not cases:
        raise ValueError("cases must be non-empty")
    return sum(
        (float(case["confidence"]) - (1.0 if case["correct"] else 0.0)) ** 2
        for case in cases
    ) / len(cases)


def population_stability_index(reference, current, n_bins=5):
    """PSI between two confidence samples, binned on [0, 1].

    PSI under 0.10 is usually read as stable, 0.10 to 0.25 as moderate
    shift, and above 0.25 as a large shift. Empty bins are floored at
    PSI_EPSILON so a vanished bin raises PSI instead of crashing.
    """
    reference = [float(v) for v in reference]
    current = [float(v) for v in current]
    if not reference or not current:
        raise ValueError("reference and current must be non-empty")
    if n_bins < 1:
        raise ValueError("n_bins must be at least 1")

    def shares(values):
        counts = [0] * n_bins
        for value in values:
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"value out of [0, 1]: {value}")
            counts[min(int(value * n_bins), n_bins - 1)] += 1
        return [max(c / len(values), PSI_EPSILON) for c in counts]

    psi = 0.0
    for ref_share, cur_share in zip(shares(reference), shares(current)):
        psi += (cur_share - ref_share) * math.log(cur_share / ref_share)
    return psi


def trust_verdict(cases, reference_confidences=None):
    """Decide whether stated confidence can be taken at face value.

    Returns {trusted, ece, brier, psi, failed_checks}. PSI is None when
    no reference window is supplied. A failed check means abstain or
    escalate rather than answer at face-value confidence.
    """
    cases = list(cases)
    ece = expected_calibration_error(cases)
    psi = None
    if reference_confidences is not None:
        psi = population_stability_index(
            reference_confidences,
            [float(case["confidence"]) for case in cases],
        )
    failed = []
    if ece > ECE_LIMIT:
        failed.append(f"ece {ece:.3f} exceeds {ECE_LIMIT}")
    if psi is not None and psi > PSI_LIMIT:
        failed.append(f"psi {psi:.3f} exceeds {PSI_LIMIT}")
    return {
        "trusted": not failed,
        "ece": ece,
        "brier": brier_score(cases),
        "psi": psi,
        "failed_checks": failed,
    }

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from metricshield.calibration import (
    brier_score,
    calibration_table,
    expected_calibration_error,
    population_stability_index,
    trust_verdict,
)


def cases(confidence, n_correct, n_total):
    return (
        [{"confidence": confidence, "correct": True}] * n_correct
        + [{"confidence": confidence, "correct": False}] * (n_total - n_correct)
    )


class TestCalibration(unittest.TestCase):
    def test_perfectly_calibrated_bins_have_zero_ece(self):
        data = cases(0.5, 5, 10) + cases(0.9, 9, 10)
        self.assertAlmostEqual(expected_calibration_error(data), 0.0)

    def test_overconfident_agent_has_large_ece(self):
        # Says 90% confident, right half the time: ECE = |0.5 - 0.9|.
        data = cases(0.9, 5, 10)
        self.assertAlmostEqual(expected_calibration_error(data), 0.4)

    def test_table_reports_count_and_standard_error(self):
        table = calibration_table(cases(0.9, 5, 10))
        self.assertEqual(len(table), 1)
        row = table[0]
        self.assertEqual(row["count"], 10)
        self.assertAlmostEqual(row["observed_accuracy"], 0.5)
        # sqrt(0.5 * 0.5 / 10)
        self.assertAlmostEqual(row["accuracy_se"], 0.15811388300841898)

    def test_brier_score_hand_computed(self):
        data = [
            {"confidence": 1.0, "correct": True},
            {"confidence": 0.0, "correct": False},
            {"confidence": 0.5, "correct": True},
        ]
        self.assertAlmostEqual(brier_score(data), 0.25 / 3)

    def test_confidence_out_of_range_raises(self):
        with self.assertRaises(ValueError):
            calibration_table([{"confidence": 1.2, "correct": True}])

    def test_psi_zero_for_identical_distributions(self):
        sample = [0.1, 0.3, 0.5, 0.7, 0.9] * 4
        self.assertAlmostEqual(
            population_stability_index(sample, sample), 0.0
        )

    def test_psi_large_for_shifted_distribution(self):
        reference = [0.1] * 50 + [0.5] * 50
        current = [0.5] * 50 + [0.9] * 50
        self.assertGreater(
            population_stability_index(reference, current), 0.25
        )

    def test_trust_verdict_flags_overconfidence(self):
        verdict = trust_verdict(cases(0.9, 5, 10))
        self.assertFalse(verdict["trusted"])
        self.assertEqual(len(verdict["failed_checks"]), 1)

    def test_trust_verdict_passes_calibrated_and_stable(self):
        data = cases(0.5, 5, 10) + cases(0.9, 9, 10)
        reference = [0.5] * 10 + [0.9] * 10
        verdict = trust_verdict(data, reference_confidences=reference)
        self.assertTrue(verdict["trusted"])
        self.assertAlmostEqual(verdict["psi"], 0.0)


if __name__ == "__main__":
    unittest.main()

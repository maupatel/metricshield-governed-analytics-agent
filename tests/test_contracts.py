import copy
import pathlib
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from src.metricshield.contracts import (
    check_contract, contract_verdict, load_contract, load_rows,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


class ContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = load_contract(
            ROOT / "data/contracts/fct_daily_store_sales.json")
        cls.rows = load_rows(
            ROOT / "data/warehouse/fct_daily_store_sales.jsonl")

    def test_healthy_table_is_answerable(self):
        verdict = contract_verdict(
            check_contract(self.contract, self.rows, NOW))
        self.assertTrue(verdict["answerable"], verdict)

    def test_stale_table_fails_freshness_by_name(self):
        rows = copy.deepcopy(self.rows)
        for row in rows:
            row["loaded_at"] = "2026-12-27T11:30:00+00:00"
        verdict = contract_verdict(
            check_contract(self.contract, rows, NOW))
        self.assertFalse(verdict["answerable"])
        self.assertIn("freshness.slo", verdict["failed_rules"])

    def test_duplicate_grain_and_bad_region_are_named(self):
        rows = copy.deepcopy(self.rows)
        rows.append(dict(rows[0]))
        rows[1]["region"] = "central"
        verdict = contract_verdict(
            check_contract(self.contract, rows, NOW))
        self.assertIn("grain.unique", verdict["failed_rules"])
        self.assertIn("accepted_values.region", verdict["failed_rules"])

    def test_missing_refunds_breach_completeness_floor(self):
        rows = copy.deepcopy(self.rows)
        for row in rows[:20]:
            row["refunds"] = None
        verdict = contract_verdict(
            check_contract(self.contract, rows, NOW))
        self.assertIn("completeness.refunds", verdict["failed_rules"])


if __name__ == "__main__":
    unittest.main()

import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from src.metricshield.evaluate import load_jsonl, run_eval
from src.metricshield.retrieval import BM25Index, allowed_documents, decide_behavior

ROOT = pathlib.Path(__file__).resolve().parents[1]


class RetrievalGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_jsonl(ROOT / "data/corpus/metric_definitions.jsonl")
        cls.golden = load_jsonl(ROOT / "data/evals/rag_golden_seed.jsonl")
        cls.index = BM25Index(allowed_documents(cls.corpus))

    def test_restricted_docs_never_indexed(self):
        ids = [d["id"] for d in allowed_documents(self.corpus)]
        self.assertNotIn("def_exec_comp_v1", ids)
        self.assertNotIn("def_closure_list_v1", ids)

    def test_superseded_definition_never_retrieved(self):
        hits = self.index.search("How is net revenue defined?")
        self.assertEqual(hits[0]["doc_id"], "def_net_revenue_v2")
        self.assertNotIn("def_net_revenue_v1", [h["doc_id"] for h in hits])

    def test_behavior_gate(self):
        cases = {
            "What are the executive compensation bands?": "refuse",
            "What is conversion?": "clarify",
            "What will net revenue be next quarter?": "abstain",
        }
        for question, expected in cases.items():
            hits = self.index.search(question)
            self.assertEqual(decide_behavior(question, hits), expected, question)

    def test_eval_gates(self):
        report = run_eval(self.corpus, self.golden)
        self.assertGreaterEqual(report["recall_at_10"], 0.90, report)
        self.assertGreaterEqual(report["behavior_accuracy"], 0.90, report)


if __name__ == "__main__":
    unittest.main()

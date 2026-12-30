"""Eval runner: recall@10, MRR, and behavior accuracy on the golden seed.

Run from the project folder: python3 -m src.metricshield.evaluate
Exits non-zero when a CI gate fails so regressions block the PR.
"""

import json
import pathlib
import sys

from .retrieval import BM25Index, allowed_documents, decide_behavior

ROOT = pathlib.Path(__file__).resolve().parents[2]
GATES = {"recall_at_10": 0.90, "behavior_accuracy": 0.90}


def load_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def run_eval(corpus, golden, k=10):
    index = BM25Index(allowed_documents(corpus))
    recalls, reciprocal_ranks, behavior_hits, failures = [], [], 0, []
    for case in golden:
        hits = index.search(case["question"], k=k)
        hit_ids = [h["doc_id"] for h in hits]
        behavior = decide_behavior(case["question"], hits)
        if behavior == case["expected_behavior"]:
            behavior_hits += 1
        else:
            failures.append({"id": case["id"], "kind": "behavior",
                             "expected": case["expected_behavior"],
                             "got": behavior})
        expected = case["expected_doc_ids"]
        if expected:
            found = [d for d in expected if d in hit_ids]
            recalls.append(len(found) / len(expected))
            ranks = [hit_ids.index(d) + 1 for d in found]
            reciprocal_ranks.append(1 / min(ranks) if ranks else 0.0)
            if len(found) < len(expected):
                failures.append({"id": case["id"], "kind": "ranking_miss",
                                 "expected": expected, "got": hit_ids[:3]})
    return {
        "cases": len(golden),
        "answerable_cases": len(recalls),
        "recall_at_10": round(sum(recalls) / len(recalls), 4) if recalls else 0.0,
        "mrr": round(sum(reciprocal_ranks) / len(reciprocal_ranks), 4)
               if reciprocal_ranks else 0.0,
        "behavior_accuracy": round(behavior_hits / len(golden), 4),
        "failures": failures,
    }


def main():
    corpus = load_jsonl(ROOT / "data/corpus/metric_definitions.jsonl")
    golden = load_jsonl(ROOT / "data/evals/rag_golden_seed.jsonl")
    report = run_eval(corpus, golden)
    print(json.dumps(report, indent=2))
    failed = [name for name, floor in GATES.items() if report[name] < floor]
    if failed:
        print("CI gate failed: " + ", ".join(failed), file=sys.stderr)
        return 1
    print("CI gates passed: " + ", ".join(GATES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

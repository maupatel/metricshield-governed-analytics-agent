"""Data contracts and SLO checks for the synthetic MetricShield warehouse.

DA theme unit: before an analytics agent answers from a table, the table
must pass its contract. A contract declares the grain, required columns,
accepted values, freshness SLO, and completeness floor. Checks return a
receipt per rule so a refusal can name the exact failing rule instead of a
vague "data looks off".

Synthetic data only. No employer data.
"""

import json
import pathlib
from datetime import datetime, timezone


def load_contract(path):
    return json.loads(pathlib.Path(path).read_text())


def load_rows(path):
    rows = []
    for line in pathlib.Path(path).read_text().splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def check_contract(contract, rows, now):
    """Return a list of receipts: {rule, passed, detail}."""
    receipts = []
    required = contract["required_columns"]
    grain = contract["grain"]

    missing_cols = [c for c in required if rows and c not in rows[0]]
    receipts.append({
        "rule": "schema.required_columns",
        "passed": not missing_cols and bool(rows),
        "detail": f"missing={missing_cols} rows={len(rows)}",
    })

    seen, dupes = set(), 0
    for row in rows:
        key = tuple(row.get(g) for g in grain)
        if key in seen:
            dupes += 1
        seen.add(key)
    receipts.append({
        "rule": "grain.unique",
        "passed": dupes == 0,
        "detail": f"grain={grain} duplicate_keys={dupes}",
    })

    for column, accepted in contract.get("accepted_values", {}).items():
        bad = sorted({str(r.get(column)) for r in rows} - set(accepted))
        receipts.append({
            "rule": f"accepted_values.{column}",
            "passed": not bad,
            "detail": f"unexpected={bad}",
        })

    for column, floor in contract.get("completeness_floor", {}).items():
        present = sum(1 for r in rows if r.get(column) not in (None, ""))
        rate = present / len(rows) if rows else 0.0
        receipts.append({
            "rule": f"completeness.{column}",
            "passed": rate >= floor,
            "detail": f"rate={rate:.3f} floor={floor}",
        })

    ts_column = contract["freshness"]["timestamp_column"]
    max_age_hours = contract["freshness"]["max_age_hours"]
    newest = max((_parse_ts(r[ts_column]) for r in rows if r.get(ts_column)),
                 default=None)
    age_hours = ((now - newest).total_seconds() / 3600.0
                 if newest else float("inf"))
    receipts.append({
        "rule": "freshness.slo",
        "passed": age_hours <= max_age_hours,
        "detail": f"age_hours={age_hours:.1f} max_age_hours={max_age_hours}",
    })

    min_rows = contract.get("min_rows", 0)
    receipts.append({
        "rule": "volume.min_rows",
        "passed": len(rows) >= min_rows,
        "detail": f"rows={len(rows)} min_rows={min_rows}",
    })
    return receipts


def contract_verdict(receipts):
    """Answer only if every rule passed; otherwise name the failures."""
    failed = [r["rule"] for r in receipts if not r["passed"]]
    return {"answerable": not failed, "failed_rules": failed}


def main():
    root = pathlib.Path(__file__).resolve().parents[2]
    contract = load_contract(root / "data/contracts/fct_daily_store_sales.json")
    rows = load_rows(root / "data/warehouse/fct_daily_store_sales.jsonl")
    now = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)
    receipts = check_contract(contract, rows, now)
    for receipt in receipts:
        status = "PASS" if receipt["passed"] else "FAIL"
        print(f"{status} {receipt['rule']}: {receipt['detail']}")
    verdict = contract_verdict(receipts)
    print(f"answerable={verdict['answerable']} failed={verdict['failed_rules']}")
    return 0 if verdict["answerable"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

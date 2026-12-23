"""Real-Estate Agency Classifier — classify engine.

ready / needs_data / at_risk / blocked with reasons. Built on the real-estate agency domain pack (scripts/domain.py): every
severity, score and bucket below is explained from property listing rules, and
missing data is reported, never invented. Offline, stdlib only.
"""
import re
from collections import Counter

from domain import SPEC, WEIGHTS, assess, as_number, metric_health, missing_fields

SEVERITY_LABEL = {0: "clean", 1: "watch", 2: "at_risk", 3: "blocked"}
GUARDRAILS = ["No external send/publish/spend without human approval",
              "Missing data stays blank, never invented",
              "No secrets or personal data in output"]


def _base(records):
    return {"skill": SPEC["name"], "domain": SPEC["domain"],
            "entity": SPEC["entity"], "algorithm": SPEC["algorithm"],
            "records_in": len(records), "guardrails": GUARDRAILS}


def _key(record, index):
    value = record.get(SPEC["key"]) if isinstance(record, dict) else None
    return str(value) if value not in (None, "") else f"row-{index}"


def _duplicates(records):
    keys = [_key(r, i) for i, r in enumerate(records)
            if isinstance(r, dict) and r.get(SPEC["key"]) not in (None, "")]
    return sorted(k for k, n in Counter(keys).items() if n > 1)

def run(records, compare=None):
    """Bucket records for triage; every placement carries its reasons."""
    out = _base(records)
    buckets = {"ready": [], "needs_data": [], "at_risk": [], "blocked": []}
    for i, record in enumerate(records):
        severity, reasons = assess(record)
        missing = missing_fields(record)
        if severity == 3:
            bucket = "blocked"
        elif missing:
            bucket = "needs_data"
        elif severity == 2:
            bucket = "at_risk"
        else:
            bucket = "ready"
        buckets[bucket].append({"index": i, "key": _key(record, i),
                                "reasons": reasons, "record": record})
    out["buckets"] = buckets
    out["counts"] = {name: len(items) for name, items in buckets.items()}
    out["routing"] = {"ready": "proceed", "needs_data": "request missing fields",
                      "at_risk": "human review", "blocked": "stop and unblock"}
    out["duplicate_keys"] = _duplicates(records)
    return out

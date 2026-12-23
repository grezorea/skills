"""Real-Estate Agency Calculator — calculate engine.

count/total/mean/median/min/max/p90 per metric, null-safe. Built on the real-estate agency domain pack (scripts/domain.py): every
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

def _stats(values):
    if not values:
        return {"count": 0, "total": None, "average": None, "median": None,
                "min": None, "max": None, "p90": None}
    ordered = sorted(values)
    mid = len(ordered) // 2
    median = (ordered[mid] if len(ordered) % 2
              else (ordered[mid - 1] + ordered[mid]) / 2)
    p90 = ordered[min(len(ordered) - 1, int(0.9 * len(ordered)))]
    return {"count": len(values), "total": round(sum(values), 2),
            "average": round(sum(values) / len(values), 4),
            "median": round(median, 4), "min": ordered[0],
            "max": ordered[-1], "p90": p90}


def run(records, compare=None):
    """Null-safe metric statistics plus verdict counts per metric."""
    out = _base(records)
    metrics = {}
    for metric in SPEC["metrics"]:
        values, verdicts = [], {"ok": 0, "watch": 0, "breach": 0, "unknown": 0}
        for record in records:
            value = as_number(record.get(metric)) if isinstance(record, dict) else None
            if value is not None:
                values.append(value)
            verdicts[metric_health(record)[metric]["verdict"]] += 1
        metrics[metric] = {**_stats(values), "verdicts": verdicts,
                           "missing_values": len(records) - len(values)}
    out["metrics"] = metrics
    out["duplicate_keys"] = _duplicates(records)
    out["note"] = "Averages exclude missing values; counts show the exclusion."
    return out

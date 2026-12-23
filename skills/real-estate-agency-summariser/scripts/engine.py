"""Real-Estate Agency Summariser — summarise engine.

totals, group breakdown, worst records, decisions needed. Built on the real-estate agency domain pack (scripts/domain.py): every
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
    """Review brief: totals, group breakdown, worst records, decisions."""
    out = _base(records)
    severities = [assess(r)[0] for r in records]
    groups = {}
    for record in records:
        group = record.get(SPEC["group"]) if isinstance(record, dict) else None
        groups[str(group) if group not in (None, "") else "(blank)"] = \
            groups.get(str(group) if group not in (None, "") else "(blank)", 0) + 1
    worst = sorted(range(len(records)),
                   key=lambda i: (-severities[i], i))[:5]
    metric_averages = {}
    for metric in SPEC["metrics"]:
        values = [as_number(r.get(metric)) for r in records if isinstance(r, dict)]
        values = [v for v in values if v is not None]
        metric_averages[metric] = (round(sum(values) / len(values), 4)
                                   if values else None)
    out["brief"] = {
        "total": len(records),
        "incomplete": sum(1 for r in records if missing_fields(r)),
        "by_severity": {label: severities.count(level)
                        for level, label in SEVERITY_LABEL.items()},
        f"by_{SPEC['group']}": groups,
        "metric_averages": metric_averages,
        "worst_records": [{"key": _key(records[i], i),
                           "severity": SEVERITY_LABEL[severities[i]],
                           "reasons": assess(records[i])[1]} for i in worst
                          if severities[i] > 0],
        "duplicate_keys": _duplicates(records),
        "decisions_needed": (["unblock blocked records"]
                             if 3 in severities else [])
                            + (["review at-risk records"]
                               if 2 in severities else [])
                            or ["none - routine monitoring"],
    }
    return out

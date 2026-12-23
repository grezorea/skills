"""Real-Estate Agency Comparator — compare engine.

key-based added/removed/changed with field-level diffs. Built on the real-estate agency domain pack (scripts/domain.py): every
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

def _index(records):
    indexed, unkeyed = {}, 0
    for record in records:
        key = record.get(SPEC["key"]) if isinstance(record, dict) else None
        if key in (None, ""):
            unkeyed += 1
        else:
            indexed[str(key)] = record
    return indexed, unkeyed


def run(records, compare=None):
    """Key-based diff: added, removed, changed with field-level changes."""
    out = _base(records)
    first, unkeyed_first = _index(records)
    second, unkeyed_second = _index(compare or [])
    changed = []
    for key in sorted(set(first) & set(second)):
        diffs = {}
        fields = set(first[key]) | set(second[key])
        for field in sorted(fields):
            if first[key].get(field) != second[key].get(field):
                diffs[field] = {"before": first[key].get(field),
                                "after": second[key].get(field)}
        if diffs:
            changed.append({"key": key, "changes": diffs,
                            "severity_before": SEVERITY_LABEL[assess(first[key])[0]],
                            "severity_after": SEVERITY_LABEL[assess(second[key])[0]]})
    out.update({
        "key_field": SPEC["key"],
        "added": sorted(set(second) - set(first)),
        "removed": sorted(set(first) - set(second)),
        "changed": changed,
        "unchanged": len(set(first) & set(second)) - len(changed),
        "unkeyed": {"first": unkeyed_first, "second": unkeyed_second},
        "note": "Unkeyed records cannot be matched and are reported, not guessed.",
    })
    return out

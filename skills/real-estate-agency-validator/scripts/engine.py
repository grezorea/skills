"""Real-Estate Agency Validator — validate engine.

type, format, vocabulary and cross-field defects, no fixes invented. Built on the real-estate agency domain pack (scripts/domain.py): every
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

def _defects(record):
    defects = []
    if not isinstance(record, dict):
        return ["record is not an object"]
    for field in missing_fields(record):
        defects.append(f"required field missing or blank: {field}")
    for metric in SPEC["metrics"]:
        if metric in record and record[metric] not in (None, "") \
                and as_number(record[metric]) is None:
            defects.append(f"metric {metric} is not numeric: {record[metric]!r}")
        value = as_number(record.get(metric))
        if value is not None and value < 0:
            defects.append(f"metric {metric} is negative: {value:g}")
    severity, reasons = assess(record)
    defects.extend(r for r in reasons if "complete record" not in r
                   and not r.startswith("missing required"))
    return defects


def run(records, compare=None):
    """List every defect; valid means zero defects, fixes are never invented."""
    out = _base(records)
    results = [{"index": i, "key": _key(r, i), "valid": not _defects(r),
                "defects": _defects(r)} for i, r in enumerate(records)]
    dupes = _duplicates(records)
    out["results"] = results
    out["valid"] = sum(1 for r in results if r["valid"])
    out["invalid"] = len(results) - out["valid"]
    out["duplicate_keys"] = dupes
    out["decision"] = ("accept" if not out["invalid"] and not dupes
                       else "return for correction, do not auto-fix")
    return out

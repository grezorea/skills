"""Real-Estate Agency Audit — audit engine.

findings with severity, evidence and next action per record. Built on the real-estate agency domain pack (scripts/domain.py): every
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
    """Audit each record: severity, evidence, metric verdicts, next action."""
    out = _base(records)
    findings = []
    for i, record in enumerate(records):
        severity, reasons = assess(record)
        findings.append({
            "index": i, "key": _key(record, i),
            "severity": SEVERITY_LABEL[severity],
            "missing": missing_fields(record), "reasons": reasons,
            "metrics": metric_health(record),
            "next_action": ("resolve blockers before proceeding" if severity == 3
                            else "human review of reasons" if severity == 2
                            else "monitor" if severity == 1 else "none"),
        })
    dupes = _duplicates(records)
    out["findings"] = findings
    out["duplicate_keys"] = dupes
    out["summary"] = {
        label: sum(1 for f in findings if f["severity"] == label)
        for label in SEVERITY_LABEL.values()}
    out["clean"] = out["summary"]["clean"]
    out["decision"] = ("stop: blocked records present" if out["summary"]["blocked"]
                       else "review at-risk records" if out["summary"]["at_risk"]
                       else "proceed with monitoring")
    return out

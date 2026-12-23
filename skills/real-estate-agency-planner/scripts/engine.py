"""Real-Estate Agency Planner — plan engine.

severity-ordered steps with owner placeholder and approval gate. Built on the real-estate agency domain pack (scripts/domain.py): every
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
    """Severity-ordered plan: blocked first, each step approval-gated."""
    out = _base(records)
    assessed = []
    for i, record in enumerate(records):
        severity, reasons = assess(record)
        assessed.append((severity, i, record, reasons))
    assessed.sort(key=lambda item: (-item[0], item[1]))
    plan = []
    for step, (severity, i, record, reasons) in enumerate(assessed, start=1):
        owner = record.get("owner") if isinstance(record, dict) else None
        plan.append({
            "step": step, "key": _key(record, i),
            "severity": SEVERITY_LABEL[severity],
            "action": ("Unblock: " if severity == 3 else
                       "Resolve: " if severity == 2 else
                       "Check: " if severity == 1 else "Confirm: ")
                      + "; ".join(reasons),
            "owner": owner or "unassigned - assign before starting",
            "due_hint": ("today" if severity == 3 else "this week"
                         if severity == 2 else "next cycle"),
            "approval_required": severity >= 2,
            "done_when": "re-run shows severity clean or watch with reason noted",
        })
    out["plan"] = plan
    out["blocked_steps"] = sum(1 for p in plan if p["severity"] == "blocked")
    out["next"] = "Approve blocked/at-risk steps explicitly before anyone acts."
    return out

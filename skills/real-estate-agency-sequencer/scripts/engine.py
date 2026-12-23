"""Real-Estate Agency Sequencer — sequence engine.

day-offset sequence whose pace depends on record severity. Built on the real-estate agency domain pack (scripts/domain.py): every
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

PACES = {3: [0, 1, 2, 4, 7], 2: [0, 2, 4, 7, 10],
         1: [0, 3, 7, 12], 0: [0, 7, 14]}
ACTIONS = ["Prepare draft from record evidence",
           "Human approval of exact wording/action",
           "Send or execute the approved step",
           "Check reply/result and record outcome",
           "Follow up once if no result",
           "Close, or escalate with reasons"]


def run(records, compare=None):
    """Follow-up sequence per record; worse severity means a faster pace."""
    out = _base(records)
    sequences = []
    for i, record in enumerate(records):
        severity, reasons = assess(record)
        days = PACES[severity]
        sequences.append({
            "key": _key(record, i), "severity": SEVERITY_LABEL[severity],
            "why_this_pace": reasons,
            "steps": [{"day": day, "action": ACTIONS[min(n, len(ACTIONS) - 1)],
                       "approval_required": n > 0,
                       "stop_if": "opt-out, complaint, or goal already met"}
                      for n, day in enumerate(days)],
        })
    out["sequences"] = sequences
    out["fastest_pace_records"] = sum(1 for s in sequences
                                      if s["severity"] == "blocked")
    out["note"] = "Sequence is a plan only; nothing is sent by this skill."
    return out

"""Real-Estate Agency Scorer — score engine.

weighted 0-100 score: completeness, metric health, risk penalty. Built on the real-estate agency domain pack (scripts/domain.py): every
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

def _score(record):
    """Weighted 0-100: completeness, metric health, risk penalty, explained."""
    severity, reasons = assess(record)
    missing = missing_fields(record)
    completeness = 1 - len(missing) / max(1, len(SPEC["required"]))
    verdicts = metric_health(record)
    known = [v for v in verdicts.values() if v["verdict"] != "unknown"]
    metric_points = (sum({"ok": 1.0, "watch": 0.5, "breach": 0.0}[v["verdict"]]
                         for v in known) / len(known)) if known else 0.5
    risk_points = {0: 1.0, 1: 0.75, 2: 0.4, 3: 0.0}[severity]
    total = round(WEIGHTS["completeness"] * completeness
                  + WEIGHTS["metrics"] * metric_points
                  + WEIGHTS["risk"] * risk_points)
    breakdown = {"completeness": round(WEIGHTS["completeness"] * completeness, 1),
                 "metrics": round(WEIGHTS["metrics"] * metric_points, 1),
                 "risk": round(WEIGHTS["risk"] * risk_points, 1)}
    return max(0, min(100, total)), breakdown, reasons


def run(records, compare=None):
    """Score and rank; ties keep input order so ranking is reproducible."""
    out = _base(records)
    ranked = []
    for i, record in enumerate(records):
        score, breakdown, reasons = _score(record)
        ranked.append({"index": i, "key": _key(record, i), "score": score,
                       "band": ("strong" if score >= 80 else "fair" if score >= 55
                                else "weak" if score >= 35 else "critical"),
                       "breakdown": breakdown, "reasons": reasons,
                       "record": record})
    ranked.sort(key=lambda r: (-r["score"], r["index"]))
    out["ranked"] = ranked
    out["average_score"] = (round(sum(r["score"] for r in ranked) / len(ranked), 1)
                            if ranked else None)
    out["weights"] = WEIGHTS
    out["next"] = "Work the critical band first; scores explain, humans decide."
    return out

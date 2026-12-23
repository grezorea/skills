"""Real-Estate Agency Extractor — extract engine.

amounts, dates, counts and risk phrases pulled from notes. Built on the real-estate agency domain pack (scripts/domain.py): every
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

AMOUNT = re.compile(r"(?:rs\.?|pkr|usd|\$|£|€)\s?([\d,]+(?:\.\d+)?)", re.I)
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
COUNT = re.compile(r"\b(\d+)\s+(items?|documents?|orders?|units?|days?|hours?)\b", re.I)
PERCENT = re.compile(r"([\d.]+)\s?%")


def _extract_notes(record):
    notes = str(record.get("notes", "")) if isinstance(record, dict) else ""
    return {
        "amounts": [float(a.replace(",", "")) for a in AMOUNT.findall(notes)],
        "dates": DATE.findall(notes),
        "counts": [{"count": int(n), "unit": unit.lower()}
                   for n, unit in COUNT.findall(notes)],
        "percents": [float(p) for p in PERCENT.findall(notes)],
        "risk_phrases": [r for r in SPEC["risks"] if r in notes.lower()],
    }


def run(records, compare=None):
    """Structured fields verbatim + note extractions; absent stays absent."""
    out = _base(records)
    extracted = []
    for i, record in enumerate(records):
        fields = {f: (record.get(f) if isinstance(record, dict) else None)
                  for f in SPEC["required"]}
        metrics = {m: as_number(record.get(m)) if isinstance(record, dict) else None
                   for m in SPEC["metrics"]}
        extracted.append({"index": i, "key": _key(record, i), "fields": fields,
                          "metrics": metrics, "from_notes": _extract_notes(record),
                          "missing": missing_fields(record)})
    out["extracted"] = extracted
    out["with_risk_phrases"] = sum(1 for e in extracted
                                   if e["from_notes"]["risk_phrases"])
    out["note"] = "Extraction copies evidence; it never fills a missing field."
    return out

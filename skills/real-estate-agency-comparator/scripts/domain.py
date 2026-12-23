"""Real-Estate Agency Comparator — domain rule pack for real-estate agency property listing records.

Real domain rules live here, separate from the compare engine: field specs,
thresholds, vocabulary and cross-field consistency checks. Changing a
threshold here changes behaviour everywhere; nothing is hard-coded in the CLI.
"""
import re

SPEC = {'name': 'real-estate-agency-comparator', 'domain': 'real-estate agency', 'entity': 'property listing', 'required': ['listing_id', 'area', 'price', 'status'], 'metrics': ['days_on_market', 'viewings', 'offers'], 'risks': ['stale listing', 'price mismatch'], 'algorithm': 'compare', 'key': 'listing_id', 'group': 'area'}
THRESHOLDS = {'days_on_market_watch': 60, 'days_on_market_breach': 90, 'viewings_without_offer_watch': 15, 'viewings_without_offer_breach': 30}
VOCAB = {'statuses': ['draft', 'active', 'under-offer', 'sold', 'rented', 'withdrawn']}
# Algorithm-specific weights: the compare task values these signals differently
# from sibling tasks, so scores/severities are not interchangeable.
WEIGHTS = {'completeness': 40, 'metrics': 40, 'risk': 20}
TASK_PROFILE = {'decision': 'key-based diff; unkeyed rows reported, never matched by guess', 'contract': ['added', 'removed', 'changed', 'unchanged'], 'checkpoint': 'reviewer confirms removals are real, not export gaps'}


def is_blank(value):
    return value in (None, "", [], {})


def missing_fields(record):
    """Required fields that are absent/blank. Never invents a value."""
    if not isinstance(record, dict):
        return list(SPEC["required"])
    return [f for f in SPEC["required"] if is_blank(record.get(f))]


def as_number(value):
    """float(value) for real numbers/numeric strings, else None (bool excluded)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip().replace(",", ""))
        except ValueError:
            return None
    return None


def count_of(value):
    """Count for list-or-number fields (e.g. documents received/missing)."""
    if isinstance(value, list):
        return len(value)
    number = as_number(value)
    return int(number) if number is not None else None


def risk_hits(record):
    text = " ".join(str(v) for v in record.values()).lower() if isinstance(record, dict) else ""
    return [risk for risk in SPEC["risks"] if risk in text]


def domain_findings(record):
    """Listing rules: status, price integrity, staleness, viewing conversion."""
    findings = []
    status = str(record.get("status", "")).strip().lower()
    if status and status not in VOCAB["statuses"]:
        findings.append((2, f"unknown listing status '{status}'"))
    price = as_number(record.get("price"))
    if status in ("active", "under-offer"):
        if price is None or price <= 0:
            findings.append((3, f"status {status} but price is {record.get('price')!r} - cannot market"))
    if status == "draft" and price:
        findings.append((1, "draft listing already carries a price - confirm before publishing"))
    days = as_number(record.get("days_on_market"))
    if days is not None and status == "active":
        if days > THRESHOLDS["days_on_market_breach"]:
            findings.append((3, f"{days:g} days on market - stale listing, reprice or refresh"))
        elif days > THRESHOLDS["days_on_market_watch"]:
            findings.append((1, f"{days:g} days on market - ageing"))
    viewings = as_number(record.get("viewings"))
    offers = as_number(record.get("offers"))
    if viewings is not None and offers is not None and offers == 0 and status == "active":
        if viewings >= THRESHOLDS["viewings_without_offer_breach"]:
            findings.append((3, f"{viewings:g} viewings, zero offers - price mismatch likely"))
        elif viewings >= THRESHOLDS["viewings_without_offer_watch"]:
            findings.append((2, f"{viewings:g} viewings, zero offers - check price and presentation"))
    if status in ("sold", "rented") and offers is not None and offers == 0:
        findings.append((2, f"status {status} but zero offers recorded - verify the record"))
    if offers is not None and offers > 0 and status == "draft":
        findings.append((2, "offers recorded on a draft listing - status is wrong"))
    return findings


def verdict_for(metric, value):
    if value is None:
        return "unknown"
    if metric == "days_on_market":
        return "breach" if value > THRESHOLDS["days_on_market_breach"] else                "watch" if value > THRESHOLDS["days_on_market_watch"] else "ok"
    if metric == "viewings":
        return "watch" if value >= THRESHOLDS["viewings_without_offer_watch"] else "ok"
    if metric == "offers":
        return "ok" if value > 0 else "watch"
    return "ok"


def assess(record):
    """Return (severity 0-3, reasons) for one property listing record.

    0 clean, 1 watch, 2 at risk, 3 blocked. Reasons are explainable strings
    a human can act on; missing data raises severity, it is never filled in.
    """
    if not isinstance(record, dict):
        return 3, ["record is not an object"]
    severity, reasons = 0, []
    missing = missing_fields(record)
    if missing:
        severity = max(severity, 2)
        reasons.append("missing required: " + ", ".join(missing))
    for level, reason in domain_findings(record):
        severity = max(severity, level)
        reasons.append(reason)
    for risk in risk_hits(record):
        severity = max(severity, 2)
        reasons.append("risk phrase present: " + risk)
    if not reasons:
        reasons.append("complete record, no real-estate agency rule triggered")
    return severity, reasons


def metric_health(record):
    """Per-metric verdicts using real-estate agency thresholds (ok/watch/breach/unknown)."""
    verdicts = {}
    for metric in SPEC["metrics"]:
        value = as_number(record.get(metric)) if isinstance(record, dict) else None
        verdicts[metric] = {"value": value, "verdict": verdict_for(metric, value)}
    return verdicts

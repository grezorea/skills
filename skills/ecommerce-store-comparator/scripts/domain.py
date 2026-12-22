"""E-Commerce Store Comparator — domain rule pack for e-commerce store order records.

Real domain rules live here, separate from the compare engine: field specs,
thresholds, vocabulary and cross-field consistency checks. Changing a
threshold here changes behaviour everywhere; nothing is hard-coded in the CLI.
"""
import re

SPEC = {'name': 'ecommerce-store-comparator', 'domain': 'e-commerce store', 'entity': 'order', 'required': ['order_id', 'channel', 'status', 'value'], 'metrics': ['conversion_rate', 'refund_rate', 'dispatch_hours'], 'risks': ['stock mismatch', 'address error'], 'algorithm': 'compare', 'key': 'order_id', 'group': 'channel'}
THRESHOLDS = {'dispatch_hours_watch': 24, 'dispatch_hours_breach': 48, 'refund_rate_watch': 0.05, 'refund_rate_breach': 0.1, 'conversion_rate_floor': 0.005}
VOCAB = {'statuses': ['pending', 'paid', 'packed', 'dispatched', 'delivered', 'cancelled', 'refunded']}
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
    """E-commerce order rules: status flow, dispatch speed, refund pressure."""
    findings = []
    status = str(record.get("status", "")).strip().lower()
    if status and status not in VOCAB["statuses"]:
        findings.append((2, f"unknown order status '{status}'"))
    value = as_number(record.get("value"))
    if status in ("paid", "packed", "dispatched", "delivered"):
        if value is None or value <= 0:
            findings.append((3, f"status {status} but value is {value} - revenue cannot be trusted"))
    if status == "cancelled" and value:
        findings.append((1, "cancelled order still carries value - exclude from revenue"))
    dispatch = as_number(record.get("dispatch_hours"))
    if dispatch is not None and status in ("dispatched", "delivered", "packed"):
        if dispatch > THRESHOLDS["dispatch_hours_breach"]:
            findings.append((3, f"dispatch took {dispatch:g}h - breach, expect complaints"))
        elif dispatch > THRESHOLDS["dispatch_hours_watch"]:
            findings.append((1, f"dispatch took {dispatch:g}h - slower than watch level"))
    refund = as_number(record.get("refund_rate"))
    if refund is not None:
        rate = refund / 100 if refund > 1 else refund
        if rate > THRESHOLDS["refund_rate_breach"]:
            findings.append((3, f"refund rate {rate:.0%} - product or listing problem"))
        elif rate > THRESHOLDS["refund_rate_watch"]:
            findings.append((1, f"refund rate {rate:.0%} above watch level"))
    conversion = as_number(record.get("conversion_rate"))
    if conversion is not None:
        rate = conversion / 100 if conversion > 1 else conversion
        if rate < THRESHOLDS["conversion_rate_floor"]:
            findings.append((1, f"conversion {rate:.2%} near zero - listing/traffic mismatch"))
    return findings


def verdict_for(metric, value):
    if value is None:
        return "unknown"
    if metric == "dispatch_hours":
        return "breach" if value > THRESHOLDS["dispatch_hours_breach"] else \
               "watch" if value > THRESHOLDS["dispatch_hours_watch"] else "ok"
    if metric == "refund_rate":
        rate = value / 100 if value > 1 else value
        return "breach" if rate > THRESHOLDS["refund_rate_breach"] else \
               "watch" if rate > THRESHOLDS["refund_rate_watch"] else "ok"
    if metric == "conversion_rate":
        rate = value / 100 if value > 1 else value
        return "watch" if rate < THRESHOLDS["conversion_rate_floor"] else "ok"
    return "ok"


def assess(record):
    """Return (severity 0-3, reasons) for one order record.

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
        reasons.append("complete record, no e-commerce store rule triggered")
    return severity, reasons


def metric_health(record):
    """Per-metric verdicts using e-commerce store thresholds (ok/watch/breach/unknown)."""
    verdicts = {}
    for metric in SPEC["metrics"]:
        value = as_number(record.get(metric)) if isinstance(record, dict) else None
        verdicts[metric] = {"value": value, "verdict": verdict_for(metric, value)}
    return verdicts

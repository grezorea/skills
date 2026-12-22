"""Accounting Firm Comparator — domain rule pack for accounting firm client engagement records.

Real domain rules live here, separate from the compare engine: field specs,
thresholds, vocabulary and cross-field consistency checks. Changing a
threshold here changes behaviour everywhere; nothing is hard-coded in the CLI.
"""
import re

SPEC = {'name': 'accounting-firm-comparator', 'domain': 'accounting firm', 'entity': 'client engagement', 'required': ['client', 'period', 'documents_received', 'documents_missing'], 'metrics': ['close_days', 'missing_docs', 'review_hours'], 'risks': ['late filing', 'unreconciled balance'], 'algorithm': 'compare', 'key': 'client', 'group': 'period'}
THRESHOLDS = {'close_days_watch': 10, 'close_days_breach': 15, 'review_hours_min': 0.5, 'review_hours_overload': 20, 'doc_completeness_min': 0.8}
VOCAB = {'period_pattern': '^\\d{4}-(0[1-9]|1[0-2])$'}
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
    """Accounting close rules: document completeness, close speed, review."""
    findings = []
    received = count_of(record.get("documents_received"))
    missing_docs = count_of(record.get("documents_missing"))
    if received is not None and missing_docs is not None and (received + missing_docs) > 0:
        completeness = received / (received + missing_docs)
        if completeness < THRESHOLDS["doc_completeness_min"]:
            findings.append((3, f"document completeness {completeness:.0%} below "
                                f"{THRESHOLDS['doc_completeness_min']:.0%} - close blocked"))
        elif missing_docs:
            findings.append((1, f"{missing_docs} document(s) still missing"))
    metric_missing = as_number(record.get("missing_docs"))
    if metric_missing is not None and missing_docs is not None and int(metric_missing) != missing_docs:
        findings.append((2, "missing_docs metric disagrees with documents_missing"))
    close_days = as_number(record.get("close_days"))
    if close_days is not None:
        if close_days > THRESHOLDS["close_days_breach"]:
            findings.append((3, f"close took {close_days:g} days - filing deadline risk"))
        elif close_days > THRESHOLDS["close_days_watch"]:
            findings.append((1, f"close took {close_days:g} days - slower than watch level"))
    review = as_number(record.get("review_hours"))
    if review is not None:
        if review <= 0:
            findings.append((2, "review_hours is 0 - no senior review recorded"))
        elif review > THRESHOLDS["review_hours_overload"]:
            findings.append((1, f"review_hours {review:g} suggests rework or understaffing"))
    period = record.get("period")
    if period and not re.match(VOCAB["period_pattern"], str(period)):
        findings.append((2, "period is not YYYY-MM, periods will not sort or dedupe"))
    return findings


def verdict_for(metric, value):
    if value is None:
        return "unknown"
    if metric == "close_days":
        return "breach" if value > THRESHOLDS["close_days_breach"] else \
               "watch" if value > THRESHOLDS["close_days_watch"] else "ok"
    if metric == "missing_docs":
        return "breach" if value >= 5 else "watch" if value > 0 else "ok"
    if metric == "review_hours":
        return "breach" if value <= 0 else \
               "watch" if value > THRESHOLDS["review_hours_overload"] else "ok"
    return "ok"


def assess(record):
    """Return (severity 0-3, reasons) for one client engagement record.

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
        reasons.append("complete record, no accounting firm rule triggered")
    return severity, reasons


def metric_health(record):
    """Per-metric verdicts using accounting firm thresholds (ok/watch/breach/unknown)."""
    verdicts = {}
    for metric in SPEC["metrics"]:
        value = as_number(record.get(metric)) if isinstance(record, dict) else None
        verdicts[metric] = {"value": value, "verdict": verdict_for(metric, value)}
    return verdicts

"""Software Agency Comparator — domain rule pack for software agency client project records.

Real domain rules live here, separate from the compare engine: field specs,
thresholds, vocabulary and cross-field consistency checks. Changing a
threshold here changes behaviour everywhere; nothing is hard-coded in the CLI.
"""
import re

SPEC = {'name': 'software-agency-comparator', 'domain': 'software agency', 'entity': 'client project', 'required': ['client', 'scope', 'deadline', 'owner'], 'metrics': ['utilisation', 'margin', 'overdue_tasks'], 'risks': ['scope creep', 'key-person dependency'], 'algorithm': 'compare', 'key': 'client', 'group': 'owner'}
THRESHOLDS = {'margin_watch': 0.1, 'utilisation_floor': 0.5, 'utilisation_ceiling': 0.95, 'overdue_watch': 3, 'overdue_breach': 8, 'scope_min_chars': 20}
VOCAB = {'deadline_pattern': '^\\d{4}-\\d{2}-\\d{2}$'}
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
    """Agency delivery rules: scope clarity, margin, overdue load, utilisation."""
    findings = []
    scope = str(record.get("scope", "")).strip()
    if scope and len(scope) < THRESHOLDS["scope_min_chars"]:
        findings.append((2, f"scope is only {len(scope)} characters - too vague to price or deliver"))
    deadline = record.get("deadline")
    if deadline and not re.match(VOCAB["deadline_pattern"], str(deadline)):
        findings.append((2, "deadline is not YYYY-MM-DD, projects will not sort by urgency"))
    margin = as_number(record.get("margin"))
    if margin is not None:
        rate = margin / 100 if margin > 1 else margin
        if rate < 0:
            findings.append((3, f"margin {rate:.0%} - project is losing money"))
        elif rate < THRESHOLDS["margin_watch"]:
            findings.append((1, f"margin {rate:.0%} below watch level - one overrun wipes it out"))
    overdue = as_number(record.get("overdue_tasks"))
    if overdue is not None:
        if overdue >= THRESHOLDS["overdue_breach"]:
            findings.append((3, f"{overdue:g} overdue tasks - delivery plan has broken down"))
        elif overdue >= THRESHOLDS["overdue_watch"]:
            findings.append((1, f"{overdue:g} overdue tasks"))
    utilisation = as_number(record.get("utilisation"))
    if utilisation is not None:
        rate = utilisation / 100 if utilisation > 1 else utilisation
        if rate > THRESHOLDS["utilisation_ceiling"]:
            findings.append((2, f"utilisation {rate:.0%} - team has no slack, burnout/quality risk"))
        elif rate < THRESHOLDS["utilisation_floor"]:
            findings.append((1, f"utilisation {rate:.0%} - bench capacity wasted"))
    if record.get("client") and not str(record.get("owner", "")).strip():
        findings.append((2, "no named owner - no escalation path when delivery slips"))
    return findings


def verdict_for(metric, value):
    if value is None:
        return "unknown"
    if metric == "margin":
        rate = value / 100 if value > 1 else value
        return "breach" if rate < 0 else "watch" if rate < THRESHOLDS["margin_watch"] else "ok"
    if metric == "overdue_tasks":
        return "breach" if value >= THRESHOLDS["overdue_breach"] else                "watch" if value >= THRESHOLDS["overdue_watch"] else "ok"
    if metric == "utilisation":
        rate = value / 100 if value > 1 else value
        return "breach" if rate > THRESHOLDS["utilisation_ceiling"] else                "watch" if rate < THRESHOLDS["utilisation_floor"] else "ok"
    return "ok"


def assess(record):
    """Return (severity 0-3, reasons) for one client project record.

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
        reasons.append("complete record, no software agency rule triggered")
    return severity, reasons


def metric_health(record):
    """Per-metric verdicts using software agency thresholds (ok/watch/breach/unknown)."""
    verdicts = {}
    for metric in SPEC["metrics"]:
        value = as_number(record.get(metric)) if isinstance(record, dict) else None
        verdicts[metric] = {"value": value, "verdict": verdict_for(metric, value)}
    return verdicts

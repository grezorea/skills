"""Dental Clinic Comparator — domain rule pack for dental clinic patient appointment records.

Real domain rules live here, separate from the compare engine: field specs,
thresholds, vocabulary and cross-field consistency checks. Changing a
threshold here changes behaviour everywhere; nothing is hard-coded in the CLI.
"""
import re

SPEC = {'name': 'dental-clinic-comparator', 'domain': 'dental clinic', 'entity': 'patient appointment', 'required': ['patient_ref', 'treatment', 'appointment_at', 'confirmed'], 'metrics': ['no_show_rate', 'chair_utilisation', 'recall_due'], 'risks': ['unconfirmed booking', 'missing consent'], 'algorithm': 'compare', 'key': 'patient_ref', 'group': 'treatment'}
THRESHOLDS = {'no_show_watch': 0.1, 'no_show_breach': 0.2, 'chair_utilisation_floor': 0.5, 'chair_utilisation_ceiling': 0.95, 'recall_due_watch_days': 90, 'recall_due_breach_days': 180}
VOCAB = {'treatments': ['checkup', 'cleaning', 'filling', 'root-canal', 'extraction', 'implant', 'orthodontics', 'whitening', 'emergency'], 'invasive': ['root-canal', 'extraction', 'implant'], 'confirmed_true': ['true', 'yes', 'y', 'confirmed', '1'], 'confirmed_false': ['false', 'no', 'n', 'unconfirmed', '0']}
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


def _confirmed_state(record):
    value = record.get("confirmed")
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in VOCAB["confirmed_true"]:
        return True
    if text in VOCAB["confirmed_false"]:
        return False
    return None


def domain_findings(record):
    """Dental diary rules: confirmation, consent, treatment, chair use."""
    findings = []
    treatment = str(record.get("treatment", "")).strip().lower()
    if treatment and treatment not in VOCAB["treatments"]:
        findings.append((2, f"unknown treatment category '{treatment}' - diary cannot plan chair time"))
    confirmed = _confirmed_state(record)
    if confirmed is False:
        findings.append((2, "appointment is unconfirmed - no-show risk, reminder needed"))
    elif confirmed is None and record.get("confirmed") not in (None, ""):
        findings.append((2, f"confirmed value {record.get('confirmed')!r} does not parse as yes/no"))
    if treatment in VOCAB["invasive"]:
        consent = record.get("consent")
        if consent not in (True, "true", "yes", "signed", "recorded"):
            findings.append((3, f"{treatment} is invasive but no consent recorded - do not treat"))
    appointment = str(record.get("appointment_at", ""))
    if appointment and not re.match(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2})?", appointment):
        findings.append((2, "appointment_at is not an ISO date/datetime, diary will not sort"))
    no_show = as_number(record.get("no_show_rate"))
    if no_show is not None:
        rate = no_show / 100 if no_show > 1 else no_show
        if rate > THRESHOLDS["no_show_breach"]:
            findings.append((3, f"no-show rate {rate:.0%} - confirmation process is failing"))
        elif rate > THRESHOLDS["no_show_watch"]:
            findings.append((1, f"no-show rate {rate:.0%} above watch level"))
    chair = as_number(record.get("chair_utilisation"))
    if chair is not None:
        rate = chair / 100 if chair > 1 else chair
        if rate > THRESHOLDS["chair_utilisation_ceiling"]:
            findings.append((1, f"chair utilisation {rate:.0%} leaves no emergency slack"))
        elif rate < THRESHOLDS["chair_utilisation_floor"]:
            findings.append((1, f"chair utilisation {rate:.0%} - clinical capacity wasted"))
    recall = as_number(record.get("recall_due"))
    if recall is not None:
        if recall > THRESHOLDS["recall_due_breach_days"]:
            findings.append((2, f"recall {recall:g} days overdue - patient may be lost"))
        elif recall > THRESHOLDS["recall_due_watch_days"]:
            findings.append((1, f"recall {recall:g} days overdue"))
    return findings


def verdict_for(metric, value):
    if value is None:
        return "unknown"
    if metric == "no_show_rate":
        rate = value / 100 if value > 1 else value
        return "breach" if rate > THRESHOLDS["no_show_breach"] else                "watch" if rate > THRESHOLDS["no_show_watch"] else "ok"
    if metric == "chair_utilisation":
        rate = value / 100 if value > 1 else value
        return "watch" if rate > THRESHOLDS["chair_utilisation_ceiling"] or                rate < THRESHOLDS["chair_utilisation_floor"] else "ok"
    if metric == "recall_due":
        return "breach" if value > THRESHOLDS["recall_due_breach_days"] else                "watch" if value > THRESHOLDS["recall_due_watch_days"] else "ok"
    return "ok"


def assess(record):
    """Return (severity 0-3, reasons) for one patient appointment record.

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
        reasons.append("complete record, no dental clinic rule triggered")
    return severity, reasons


def metric_health(record):
    """Per-metric verdicts using dental clinic thresholds (ok/watch/breach/unknown)."""
    verdicts = {}
    for metric in SPEC["metrics"]:
        value = as_number(record.get(metric)) if isinstance(record, dict) else None
        verdicts[metric] = {"value": value, "verdict": verdict_for(metric, value)}
    return verdicts

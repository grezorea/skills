---
name: dental-clinic-comparator
description: Dental Clinic Comparator — compare two record sets and explain differences for a dental clinic (patient appointment records: patient_ref, treatment, appointment_at, confirmed), tracking no_show_rate, chair_utilisation, recall_due and watching unconfirmed booking / missing consent. Use when a dental clinic team needs this compare done from exported records with explained, approval-gated output. Offline, stdlib only, never invents missing data.
---

# Dental Clinic Comparator

Chair time is perishable: unconfirmed bookings and missing consent waste clinical slots and create safety risk. This skill compare two record sets and explain differences: key-based added/removed/changed with field-level diffs.

## When to use
- You have an export of patient appointment records (JSON list, or
  `{"records": [...], "compare_records": [...]}`) and need a compare a human
  can review line by line before acting.
- Do not use it to send, publish, charge or message anyone: output is a
  review artefact, and every external step needs explicit human approval.

## Workflow
1. Confirm the export source and lawful basis. Required fields:
   patient_ref, treatment, appointment_at, confirmed. Metrics read when present:
   no_show_rate, chair_utilisation, recall_due.
2. Run `python3 scripts/tool.py examples/input.json` to see the shape, then
   run it on the real export (same JSON shape). Edge behaviour:
   `examples/edge.json`.
3. Review with a human: severities/scores/buckets are explained from the
   dental clinic rules in `scripts/domain.py`; missing stays blank.
4. Approve next actions explicitly. Feed outcomes (corrections, replies,
   opt-outs) back before the next run so thresholds stay honest.

## Domain rules (dental clinic)
- `confirmation_state`: confirmed must parse to a real yes/no; unconfirmed appointments are at risk of no-show.
- `invasive_consent`: root-canal/extraction/implant without consent recorded is blocked.
- `appointment_format`: appointment_at must be an ISO date/datetime so the diary sorts and dedupes.
- `treatment_vocabulary`: treatment must be a known clinical category, not free text.
- `no_show_pressure`: no_show_rate >20% breach, >10% watch.
- `chair_utilisation_band`: chair utilisation below 50% wastes capacity, above 95% leaves no emergency slack.
- `recall_overdue`: recall_due (days overdue) >180 breach, >90 watch.
- Thresholds live in `config.json` / `scripts/domain.py` (`THRESHOLDS`);
  tune them per business, then re-run the tests.
- Method detail: [references/method.md](references/method.md);
  field definitions: [references/field-guide.md](references/field-guide.md).

## Failure modes
- Non-object rows, wrong types and blank fields are reported per record,
  never crashed on and never silently repaired.
- Invalid JSON or a wrong top-level shape exits with code 2 and an error.
- Duplicate `patient_ref` values are surfaced, because they double-count.
- Rates given as percents (>1) are normalised where the domain pack says so;
  ambiguous values stay visible in the output for a human to judge.

## Guardrails
- No invented facts, prices, clients or metrics. No secrets/payment data.
- Personal data stays local; external actions need human approval.
- Quality gate: 8+ files, 300+ lines, domain pack + engine modules,
  normal/edge examples, normal/edge/invalid tests — see README.

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

# Field guide — Dental Clinic Classifier

Entity: patient appointment (dental clinic). Key field: `patient_ref`
(duplicates are surfaced). Grouping field: `treatment`.

## Required fields
- `patient_ref` (required): patient appointment field; blank counts as missing.
- `treatment` (required): patient appointment field; blank counts as missing.
- `appointment_at` (required): patient appointment field; blank counts as missing.
- `confirmed` (required): patient appointment field; blank counts as missing.

## Metrics
- `no_show_rate` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `chair_utilisation` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `recall_due` (metric): numeric; text/blank reads as unknown, never zero-filled.

## Optional fields
- `notes`: free text scanned for amounts, dates, counts, percents and the
  risk phrases unconfirmed booking; missing consent.
- `owner`: used by planner/sequencer output; absent reads as unassigned.

## Conventions
- Dates as `YYYY-MM-DD`; periods as `YYYY-MM` where the pack requires it.
- Rates may be fractions (0.05) or percents (5) where documented; the pack
  normalises values above 1 for rate metrics and shows its working.
- Counts may be numbers or lists (a list counts its items) where documented.
- Unknown extra fields are preserved in record echoes and ignored by rules.
- Personal data: export only what the task needs; outputs stay local.

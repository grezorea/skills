# Field guide — Software Agency Classifier

Entity: client project (software agency). Key field: `client`
(duplicates are surfaced). Grouping field: `owner`.

## Required fields
- `client` (required): client project field; blank counts as missing.
- `scope` (required): client project field; blank counts as missing.
- `deadline` (required): client project field; blank counts as missing.
- `owner` (required): client project field; blank counts as missing.

## Metrics
- `utilisation` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `margin` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `overdue_tasks` (metric): numeric; text/blank reads as unknown, never zero-filled.

## Optional fields
- `notes`: free text scanned for amounts, dates, counts, percents and the
  risk phrases scope creep; key-person dependency.
- `owner`: used by planner/sequencer output; absent reads as unassigned.

## Conventions
- Dates as `YYYY-MM-DD`; periods as `YYYY-MM` where the pack requires it.
- Rates may be fractions (0.05) or percents (5) where documented; the pack
  normalises values above 1 for rate metrics and shows its working.
- Counts may be numbers or lists (a list counts its items) where documented.
- Unknown extra fields are preserved in record echoes and ignored by rules.
- Personal data: export only what the task needs; outputs stay local.

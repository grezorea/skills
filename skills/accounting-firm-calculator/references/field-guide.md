# Field guide — Accounting Firm Calculator

Entity: client engagement (accounting firm). Key field: `client`
(duplicates are surfaced). Grouping field: `period`.

## Required fields
- `client` (required): client engagement field; blank counts as missing.
- `period` (required): client engagement field; blank counts as missing.
- `documents_received` (required): client engagement field; blank counts as missing.
- `documents_missing` (required): client engagement field; blank counts as missing.

## Metrics
- `close_days` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `missing_docs` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `review_hours` (metric): numeric; text/blank reads as unknown, never zero-filled.

## Optional fields
- `notes`: free text scanned for amounts, dates, counts, percents and the
  risk phrases late filing; unreconciled balance.
- `owner`: used by planner/sequencer output; absent reads as unassigned.

## Conventions
- Dates as `YYYY-MM-DD`; periods as `YYYY-MM` where the pack requires it.
- Rates may be fractions (0.05) or percents (5) where documented; the pack
  normalises values above 1 for rate metrics and shows its working.
- Counts may be numbers or lists (a list counts its items) where documented.
- Unknown extra fields are preserved in record echoes and ignored by rules.
- Personal data: export only what the task needs; outputs stay local.

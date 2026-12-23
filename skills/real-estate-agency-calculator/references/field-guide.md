# Field guide — Real-Estate Agency Calculator

Entity: property listing (real-estate agency). Key field: `listing_id`
(duplicates are surfaced). Grouping field: `area`.

## Required fields
- `listing_id` (required): property listing field; blank counts as missing.
- `area` (required): property listing field; blank counts as missing.
- `price` (required): property listing field; blank counts as missing.
- `status` (required): property listing field; blank counts as missing.

## Metrics
- `days_on_market` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `viewings` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `offers` (metric): numeric; text/blank reads as unknown, never zero-filled.

## Optional fields
- `notes`: free text scanned for amounts, dates, counts, percents and the
  risk phrases stale listing; price mismatch.
- `owner`: used by planner/sequencer output; absent reads as unassigned.

## Conventions
- Dates as `YYYY-MM-DD`; periods as `YYYY-MM` where the pack requires it.
- Rates may be fractions (0.05) or percents (5) where documented; the pack
  normalises values above 1 for rate metrics and shows its working.
- Counts may be numbers or lists (a list counts its items) where documented.
- Unknown extra fields are preserved in record echoes and ignored by rules.
- Personal data: export only what the task needs; outputs stay local.

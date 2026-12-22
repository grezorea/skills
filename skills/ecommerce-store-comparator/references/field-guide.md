# Field guide — E-Commerce Store Comparator

Entity: order (e-commerce store). Key field: `order_id`
(duplicates are surfaced). Grouping field: `channel`.

## Required fields
- `order_id` (required): order field; blank counts as missing.
- `channel` (required): order field; blank counts as missing.
- `status` (required): order field; blank counts as missing.
- `value` (required): order field; blank counts as missing.

## Metrics
- `conversion_rate` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `refund_rate` (metric): numeric; text/blank reads as unknown, never zero-filled.
- `dispatch_hours` (metric): numeric; text/blank reads as unknown, never zero-filled.

## Optional fields
- `notes`: free text scanned for amounts, dates, counts, percents and the
  risk phrases stock mismatch; address error.
- `owner`: used by planner/sequencer output; absent reads as unassigned.

## Conventions
- Dates as `YYYY-MM-DD`; periods as `YYYY-MM` where the pack requires it.
- Rates may be fractions (0.05) or percents (5) where documented; the pack
  normalises values above 1 for rate metrics and shows its working.
- Counts may be numbers or lists (a list counts its items) where documented.
- Unknown extra fields are preserved in record echoes and ignored by rules.
- Personal data: export only what the task needs; outputs stay local.

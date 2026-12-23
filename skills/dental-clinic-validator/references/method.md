# Method — Dental Clinic Validator

## What this skill does
It validate records and list every defect for a dental clinic. Chair time is perishable: unconfirmed bookings and missing consent waste clinical slots and create safety risk. The output is type, format, vocabulary and cross-field defects, no fixes invented.
Everything runs offline on the export you supply; no network, no sending,
no spending, and no value is ever invented to fill a gap.

## Inputs and provenance
Records come from your own system export (JSON). Required fields are
patient_ref, treatment, appointment_at, confirmed; metrics no_show_rate, chair_utilisation, recall_due are read
when present and reported as unknown when absent. Keep the export's source
and date with the output so a reviewer can reproduce the run exactly.

## Severity model
Every patient appointment record is assessed 0-3 by the domain pack:
0 clean (complete, no rule triggered), 1 watch (slow/minor signal),
2 at risk (missing required data or a risk phrase: unconfirmed booking; missing consent),
3 blocked (a hard dental clinic rule breached). Severity is the maximum of
all findings, and each finding carries a plain-language reason.

## Domain checks, in order
1. `confirmation_state` — confirmed must parse to a real yes/no; unconfirmed appointments are at risk of no-show.
2. `invasive_consent` — root-canal/extraction/implant without consent recorded is blocked.
3. `appointment_format` — appointment_at must be an ISO date/datetime so the diary sorts and dedupes.
4. `treatment_vocabulary` — treatment must be a known clinical category, not free text.
5. `no_show_pressure` — no_show_rate >20% breach, >10% watch.
6. `chair_utilisation_band` — chair utilisation below 50% wastes capacity, above 95% leaves no emergency slack.
7. `recall_overdue` — recall_due (days overdue) >180 breach, >90 watch.

## Thresholds (config.json, mirrored in scripts/domain.py)
- `no_show_watch` = 0.1
- `no_show_breach` = 0.2
- `chair_utilisation_floor` = 0.5
- `chair_utilisation_ceiling` = 0.95
- `recall_due_watch_days` = 90
- `recall_due_breach_days` = 180
These are starting points from common dental clinic practice, not
universal truth. A high-volume business and a boutique firm should tune
them differently; change the config, re-run the tests, and note the change
with the output so results stay comparable over time.

## How the validate uses severity
The engine (`scripts/engine.py`) is specific to the validate task: it consumes
severity, reasons, missing fields and metric verdicts from the domain pack
and shapes them into type, format, vocabulary and cross-field defects, no fixes invented. Weights in the domain pack differ per task,
so a sibling skill's output is not interchangeable with this one.

## Edge cases handled
- Blank/absent required fields: reported, severity raised, never filled.
- Wrong types (text where a number belongs): metric verdict `unknown`,
  defect listed by the validator, no crash anywhere.
- Non-object rows: severity blocked with an explicit reason.
- Duplicate `patient_ref` keys: surfaced, since they double-count totals.
- Rates as percents vs fractions: normalised only where the pack documents.
- Empty input: a valid empty result, not an error.
- Invalid JSON / wrong shape: exit code 2, error on stderr, no partial output.

## Verification
`tests/test_tool.py` covers the normal example, the edge example, empty
input, domain-rule firing (clean and blocked samples), and invalid-input
exit codes. Run `python3 -m unittest discover -s tests -v` after any
threshold or rule change; a red suite means do not trust the output.

## Human approval points
Review reasons before acting; approve any external message, charge or
publish separately and explicitly. Record outcomes (corrections, replies,
opt-outs) and feed them back before the next run.

## Limitations
Literal risk-phrase matching, threshold-based judgement, and export quality
bound the result. This skill explains its reasoning so a human can overrule
it — that overrule, recorded, is part of the method.

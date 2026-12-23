# Method — Software Agency Validator

## What this skill does
It validate records and list every defect for a software agency. Agency delivery lives or dies on scope clarity, margin and overdue work: vague scope plus negative margin is a project quietly losing money. The output is type, format, vocabulary and cross-field defects, no fixes invented.
Everything runs offline on the export you supply; no network, no sending,
no spending, and no value is ever invented to fill a gap.

## Inputs and provenance
Records come from your own system export (JSON). Required fields are
client, scope, deadline, owner; metrics utilisation, margin, overdue_tasks are read
when present and reported as unknown when absent. Keep the export's source
and date with the output so a reviewer can reproduce the run exactly.

## Severity model
Every client project record is assessed 0-3 by the domain pack:
0 clean (complete, no rule triggered), 1 watch (slow/minor signal),
2 at risk (missing required data or a risk phrase: scope creep; key-person dependency),
3 blocked (a hard software agency rule breached). Severity is the maximum of
all findings, and each finding carries a plain-language reason.

## Domain checks, in order
1. `scope_clarity` — scope shorter than 20 characters is too vague to price or deliver against.
2. `deadline_format` — deadline must be YYYY-MM-DD so projects sort by urgency.
3. `margin_health` — negative margin breach, margin below 10% watch.
4. `overdue_load` — overdue_tasks >=8 breach, >=3 watch.
5. `utilisation_band` — utilisation above 95% burns the team, below 50% wastes bench.
6. `owner_present` — a project without a named owner has no escalation path.

## Thresholds (config.json, mirrored in scripts/domain.py)
- `margin_watch` = 0.1
- `utilisation_floor` = 0.5
- `utilisation_ceiling` = 0.95
- `overdue_watch` = 3
- `overdue_breach` = 8
- `scope_min_chars` = 20
These are starting points from common software agency practice, not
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
- Duplicate `client` keys: surfaced, since they double-count totals.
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

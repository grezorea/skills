# Software Agency Validator

Validate records and list every defect for a software agency, from exported client project
records. Agency delivery lives or dies on scope clarity, margin and overdue work: vague scope plus negative margin is a project quietly losing money. Output: type, format, vocabulary and cross-field defects, no fixes invented, with reasons a human can audit.

## Purpose
Turn a raw client project export into a decision-ready validate without
inventing data: completeness, software agency domain rules and risk phrases
(scope creep; key-person dependency) are checked explicitly, and anything missing is
reported as missing.

## Inputs
JSON file: a list of records, or `{"records": [...],
"compare_records": [...]}` (compare set used by the comparator).
Required per record: `client`, `scope`, `deadline`, `owner`.
Metrics read when present: `utilisation`, `margin`, `overdue_tasks`.
Optional: `notes` (free text), `owner`. See `references/field-guide.md`.

## Run
```bash
python3 scripts/tool.py examples/input.json
python3 scripts/tool.py examples/edge.json --out result.json
python3 -m unittest discover -s tests -v
```

## Output
Structured JSON: skill/domain/entity, records_in, the validate result with
per-record reasons, duplicate `client` keys where relevant, and the
guardrails. Exit code 2 with a clear error on invalid JSON/shape.

## Domain checks
- `scope_clarity` — scope shorter than 20 characters is too vague to price or deliver against
- `deadline_format` — deadline must be YYYY-MM-DD so projects sort by urgency
- `margin_health` — negative margin breach, margin below 10% watch
- `overdue_load` — overdue_tasks >=8 breach, >=3 watch
- `utilisation_band` — utilisation above 95% burns the team, below 50% wastes bench
- `owner_present` — a project without a named owner has no escalation path

## Example
`examples/input.json` holds three realistic client project records (clean,
watch and blocked) plus a compare set; `examples/edge.json` holds missing
fields, wrong types, an unknown vocabulary value, a non-object row and a
duplicate key. Run both before trusting the skill on real data.

## Limitations
- Rules encode common software agency practice, not your firm's policy:
  tune `config.json` thresholds and re-run tests before production use.
- Risk-phrase detection is literal text matching, not judgement.
- It never sends, publishes, charges or messages; approval stays human.

## Layout
`SKILL.md` (agent instructions), `scripts/tool.py` (CLI),
`scripts/domain.py` (software agency rule pack), `scripts/engine.py`
(validate logic), `references/` (method + field guide), `examples/`
(normal + edge), `tests/` (normal/edge/invalid), `config.json` (thresholds).

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

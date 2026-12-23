# Dental Clinic Validator

Validate records and list every defect for a dental clinic, from exported patient appointment
records. Chair time is perishable: unconfirmed bookings and missing consent waste clinical slots and create safety risk. Output: type, format, vocabulary and cross-field defects, no fixes invented, with reasons a human can audit.

## Purpose
Turn a raw patient appointment export into a decision-ready validate without
inventing data: completeness, dental clinic domain rules and risk phrases
(unconfirmed booking; missing consent) are checked explicitly, and anything missing is
reported as missing.

## Inputs
JSON file: a list of records, or `{"records": [...],
"compare_records": [...]}` (compare set used by the comparator).
Required per record: `patient_ref`, `treatment`, `appointment_at`, `confirmed`.
Metrics read when present: `no_show_rate`, `chair_utilisation`, `recall_due`.
Optional: `notes` (free text), `owner`. See `references/field-guide.md`.

## Run
```bash
python3 scripts/tool.py examples/input.json
python3 scripts/tool.py examples/edge.json --out result.json
python3 -m unittest discover -s tests -v
```

## Output
Structured JSON: skill/domain/entity, records_in, the validate result with
per-record reasons, duplicate `patient_ref` keys where relevant, and the
guardrails. Exit code 2 with a clear error on invalid JSON/shape.

## Domain checks
- `confirmation_state` — confirmed must parse to a real yes/no; unconfirmed appointments are at risk of no-show
- `invasive_consent` — root-canal/extraction/implant without consent recorded is blocked
- `appointment_format` — appointment_at must be an ISO date/datetime so the diary sorts and dedupes
- `treatment_vocabulary` — treatment must be a known clinical category, not free text
- `no_show_pressure` — no_show_rate >20% breach, >10% watch
- `chair_utilisation_band` — chair utilisation below 50% wastes capacity, above 95% leaves no emergency slack
- `recall_overdue` — recall_due (days overdue) >180 breach, >90 watch

## Example
`examples/input.json` holds three realistic patient appointment records (clean,
watch and blocked) plus a compare set; `examples/edge.json` holds missing
fields, wrong types, an unknown vocabulary value, a non-object row and a
duplicate key. Run both before trusting the skill on real data.

## Limitations
- Rules encode common dental clinic practice, not your firm's policy:
  tune `config.json` thresholds and re-run tests before production use.
- Risk-phrase detection is literal text matching, not judgement.
- It never sends, publishes, charges or messages; approval stays human.

## Layout
`SKILL.md` (agent instructions), `scripts/tool.py` (CLI),
`scripts/domain.py` (dental clinic rule pack), `scripts/engine.py`
(validate logic), `references/` (method + field guide), `examples/`
(normal + edge), `tests/` (normal/edge/invalid), `config.json` (thresholds).

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

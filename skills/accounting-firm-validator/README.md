# Accounting Firm Validator

Validate records and list every defect for a accounting firm, from exported client engagement
records. Month-end close: completeness of client documents drives filing risk. Output: type, format, vocabulary and cross-field defects, no fixes invented, with reasons a human can audit.

## Purpose
Turn a raw client engagement export into a decision-ready validate without
inventing data: completeness, accounting firm domain rules and risk phrases
(late filing; unreconciled balance) are checked explicitly, and anything missing is
reported as missing.

## Inputs
JSON file: a list of records, or `{"records": [...],
"compare_records": [...]}` (compare set used by the comparator).
Required per record: `client`, `period`, `documents_received`, `documents_missing`.
Metrics read when present: `close_days`, `missing_docs`, `review_hours`.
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
- `doc_completeness` — received/(received+missing) below 0.80 blocks close
- `close_speed` — close_days >15 breach, >10 watch
- `review_coverage` — review_hours 0 means no senior review happened
- `missing_consistency` — missing_docs metric must match documents_missing
- `period_format` — period must be YYYY-MM so periods sort and dedupe

## Example
`examples/input.json` holds three realistic client engagement records (clean,
watch and blocked) plus a compare set; `examples/edge.json` holds missing
fields, wrong types, an unknown vocabulary value, a non-object row and a
duplicate key. Run both before trusting the skill on real data.

## Limitations
- Rules encode common accounting firm practice, not your firm's policy:
  tune `config.json` thresholds and re-run tests before production use.
- Risk-phrase detection is literal text matching, not judgement.
- It never sends, publishes, charges or messages; approval stays human.

## Layout
`SKILL.md` (agent instructions), `scripts/tool.py` (CLI),
`scripts/domain.py` (accounting firm rule pack), `scripts/engine.py`
(validate logic), `references/` (method + field guide), `examples/`
(normal + edge), `tests/` (normal/edge/invalid), `config.json` (thresholds).

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

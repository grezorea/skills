# E-Commerce Store Validator

Validate records and list every defect for a e-commerce store, from exported order
records. Order flow: dispatch speed and refund rate drive margin and reviews. Output: type, format, vocabulary and cross-field defects, no fixes invented, with reasons a human can audit.

## Purpose
Turn a raw order export into a decision-ready validate without
inventing data: completeness, e-commerce store domain rules and risk phrases
(stock mismatch; address error) are checked explicitly, and anything missing is
reported as missing.

## Inputs
JSON file: a list of records, or `{"records": [...],
"compare_records": [...]}` (compare set used by the comparator).
Required per record: `order_id`, `channel`, `status`, `value`.
Metrics read when present: `conversion_rate`, `refund_rate`, `dispatch_hours`.
Optional: `notes` (free text), `owner`. See `references/field-guide.md`.

## Run
```bash
python3 scripts/tool.py examples/input.json
python3 scripts/tool.py examples/edge.json --out result.json
python3 -m unittest discover -s tests -v
```

## Output
Structured JSON: skill/domain/entity, records_in, the validate result with
per-record reasons, duplicate `order_id` keys where relevant, and the
guardrails. Exit code 2 with a clear error on invalid JSON/shape.

## Domain checks
- `status_vocabulary` — status must be a known order state
- `dispatch_speed` — dispatch_hours >48 breach, >24 watch
- `refund_pressure` — refund_rate >10% breach, >5% watch
- `value_sanity` — paid/dispatched orders must have value > 0
- `duplicate_order` — same order_id twice means double-counted revenue

## Example
`examples/input.json` holds three realistic order records (clean,
watch and blocked) plus a compare set; `examples/edge.json` holds missing
fields, wrong types, an unknown vocabulary value, a non-object row and a
duplicate key. Run both before trusting the skill on real data.

## Limitations
- Rules encode common e-commerce store practice, not your firm's policy:
  tune `config.json` thresholds and re-run tests before production use.
- Risk-phrase detection is literal text matching, not judgement.
- It never sends, publishes, charges or messages; approval stays human.

## Layout
`SKILL.md` (agent instructions), `scripts/tool.py` (CLI),
`scripts/domain.py` (e-commerce store rule pack), `scripts/engine.py`
(validate logic), `references/` (method + field guide), `examples/`
(normal + edge), `tests/` (normal/edge/invalid), `config.json` (thresholds).

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

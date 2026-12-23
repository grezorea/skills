# Real-Estate Agency Validator

Validate records and list every defect for a real-estate agency, from exported property listing
records. Listings age in public: days on market, viewings without offers and price integrity decide whether a listing needs repricing or refreshing. Output: type, format, vocabulary and cross-field defects, no fixes invented, with reasons a human can audit.

## Purpose
Turn a raw property listing export into a decision-ready validate without
inventing data: completeness, real-estate agency domain rules and risk phrases
(stale listing; price mismatch) are checked explicitly, and anything missing is
reported as missing.

## Inputs
JSON file: a list of records, or `{"records": [...],
"compare_records": [...]}` (compare set used by the comparator).
Required per record: `listing_id`, `area`, `price`, `status`.
Metrics read when present: `days_on_market`, `viewings`, `offers`.
Optional: `notes` (free text), `owner`. See `references/field-guide.md`.

## Run
```bash
python3 scripts/tool.py examples/input.json
python3 scripts/tool.py examples/edge.json --out result.json
python3 -m unittest discover -s tests -v
```

## Output
Structured JSON: skill/domain/entity, records_in, the validate result with
per-record reasons, duplicate `listing_id` keys where relevant, and the
guardrails. Exit code 2 with a clear error on invalid JSON/shape.

## Domain checks
- `status_vocabulary` — status must be draft/active/under-offer/sold/rented/withdrawn
- `price_integrity` — an active/under-offer listing with price <= 0 or non-numeric cannot be marketed
- `staleness` — active listing >90 days on market breach, >60 watch
- `viewing_conversion` — many viewings with zero offers signals price mismatch
- `sold_without_offer` — sold/rented with zero offers recorded is a data inconsistency to verify
- `duplicate_listing` — same listing_id twice double-counts stock

## Example
`examples/input.json` holds three realistic property listing records (clean,
watch and blocked) plus a compare set; `examples/edge.json` holds missing
fields, wrong types, an unknown vocabulary value, a non-object row and a
duplicate key. Run both before trusting the skill on real data.

## Limitations
- Rules encode common real-estate agency practice, not your firm's policy:
  tune `config.json` thresholds and re-run tests before production use.
- Risk-phrase detection is literal text matching, not judgement.
- It never sends, publishes, charges or messages; approval stays human.

## Layout
`SKILL.md` (agent instructions), `scripts/tool.py` (CLI),
`scripts/domain.py` (real-estate agency rule pack), `scripts/engine.py`
(validate logic), `references/` (method + field guide), `examples/`
(normal + edge), `tests/` (normal/edge/invalid), `config.json` (thresholds).

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

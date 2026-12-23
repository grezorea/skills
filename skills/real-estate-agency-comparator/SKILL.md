---
name: real-estate-agency-comparator
description: Real-Estate Agency Comparator — compare two record sets and explain differences for a real-estate agency (property listing records: listing_id, area, price, status), tracking days_on_market, viewings, offers and watching stale listing / price mismatch. Use when a real-estate agency team needs this compare done from exported records with explained, approval-gated output. Offline, stdlib only, never invents missing data.
---

# Real-Estate Agency Comparator

Listings age in public: days on market, viewings without offers and price integrity decide whether a listing needs repricing or refreshing. This skill compare two record sets and explain differences: key-based added/removed/changed with field-level diffs.

## When to use
- You have an export of property listing records (JSON list, or
  `{"records": [...], "compare_records": [...]}`) and need a compare a human
  can review line by line before acting.
- Do not use it to send, publish, charge or message anyone: output is a
  review artefact, and every external step needs explicit human approval.

## Workflow
1. Confirm the export source and lawful basis. Required fields:
   listing_id, area, price, status. Metrics read when present:
   days_on_market, viewings, offers.
2. Run `python3 scripts/tool.py examples/input.json` to see the shape, then
   run it on the real export (same JSON shape). Edge behaviour:
   `examples/edge.json`.
3. Review with a human: severities/scores/buckets are explained from the
   real-estate agency rules in `scripts/domain.py`; missing stays blank.
4. Approve next actions explicitly. Feed outcomes (corrections, replies,
   opt-outs) back before the next run so thresholds stay honest.

## Domain rules (real-estate agency)
- `status_vocabulary`: status must be draft/active/under-offer/sold/rented/withdrawn.
- `price_integrity`: an active/under-offer listing with price <= 0 or non-numeric cannot be marketed.
- `staleness`: active listing >90 days on market breach, >60 watch.
- `viewing_conversion`: many viewings with zero offers signals price mismatch.
- `sold_without_offer`: sold/rented with zero offers recorded is a data inconsistency to verify.
- `duplicate_listing`: same listing_id twice double-counts stock.
- Thresholds live in `config.json` / `scripts/domain.py` (`THRESHOLDS`);
  tune them per business, then re-run the tests.
- Method detail: [references/method.md](references/method.md);
  field definitions: [references/field-guide.md](references/field-guide.md).

## Failure modes
- Non-object rows, wrong types and blank fields are reported per record,
  never crashed on and never silently repaired.
- Invalid JSON or a wrong top-level shape exits with code 2 and an error.
- Duplicate `listing_id` values are surfaced, because they double-count.
- Rates given as percents (>1) are normalised where the domain pack says so;
  ambiguous values stay visible in the output for a human to judge.

## Guardrails
- No invented facts, prices, clients or metrics. No secrets/payment data.
- Personal data stays local; external actions need human approval.
- Quality gate: 8+ files, 300+ lines, domain pack + engine modules,
  normal/edge examples, normal/edge/invalid tests — see README.

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

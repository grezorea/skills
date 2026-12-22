---
name: ecommerce-store-comparator
description: E-Commerce Store Comparator — compare two record sets and explain differences for a e-commerce store (order records: order_id, channel, status, value), tracking conversion_rate, refund_rate, dispatch_hours and watching stock mismatch / address error. Use when a e-commerce store team needs this compare done from exported records with explained, approval-gated output. Offline, stdlib only, never invents missing data.
---

# E-Commerce Store Comparator

Order flow: dispatch speed and refund rate drive margin and reviews. This skill compare two record sets and explain differences: key-based added/removed/changed with field-level diffs.

## When to use
- You have an export of order records (JSON list, or
  `{"records": [...], "compare_records": [...]}`) and need a compare a human
  can review line by line before acting.
- Do not use it to send, publish, charge or message anyone: output is a
  review artefact, and every external step needs explicit human approval.

## Workflow
1. Confirm the export source and lawful basis. Required fields:
   order_id, channel, status, value. Metrics read when present:
   conversion_rate, refund_rate, dispatch_hours.
2. Run `python3 scripts/tool.py examples/input.json` to see the shape, then
   run it on the real export (same JSON shape). Edge behaviour:
   `examples/edge.json`.
3. Review with a human: severities/scores/buckets are explained from the
   e-commerce store rules in `scripts/domain.py`; missing stays blank.
4. Approve next actions explicitly. Feed outcomes (corrections, replies,
   opt-outs) back before the next run so thresholds stay honest.

## Domain rules (e-commerce store)
- `status_vocabulary`: status must be a known order state.
- `dispatch_speed`: dispatch_hours >48 breach, >24 watch.
- `refund_pressure`: refund_rate >10% breach, >5% watch.
- `value_sanity`: paid/dispatched orders must have value > 0.
- `duplicate_order`: same order_id twice means double-counted revenue.
- Thresholds live in `config.json` / `scripts/domain.py` (`THRESHOLDS`);
  tune them per business, then re-run the tests.
- Method detail: [references/method.md](references/method.md);
  field definitions: [references/field-guide.md](references/field-guide.md).

## Failure modes
- Non-object rows, wrong types and blank fields are reported per record,
  never crashed on and never silently repaired.
- Invalid JSON or a wrong top-level shape exits with code 2 and an error.
- Duplicate `order_id` values are surfaced, because they double-count.
- Rates given as percents (>1) are normalised where the domain pack says so;
  ambiguous values stay visible in the output for a human to judge.

## Guardrails
- No invented facts, prices, clients or metrics. No secrets/payment data.
- Personal data stays local; external actions need human approval.
- Quality gate: 8+ files, 300+ lines, domain pack + engine modules,
  normal/edge examples, normal/edge/invalid tests — see README.

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

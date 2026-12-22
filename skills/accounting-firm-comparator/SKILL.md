---
name: accounting-firm-comparator
description: Accounting Firm Comparator — compare two record sets and explain differences for a accounting firm (client engagement records: client, period, documents_received, documents_missing), tracking close_days, missing_docs, review_hours and watching late filing / unreconciled balance. Use when a accounting firm team needs this compare done from exported records with explained, approval-gated output. Offline, stdlib only, never invents missing data.
---

# Accounting Firm Comparator

Month-end close: completeness of client documents drives filing risk. This skill compare two record sets and explain differences: key-based added/removed/changed with field-level diffs.

## When to use
- You have an export of client engagement records (JSON list, or
  `{"records": [...], "compare_records": [...]}`) and need a compare a human
  can review line by line before acting.
- Do not use it to send, publish, charge or message anyone: output is a
  review artefact, and every external step needs explicit human approval.

## Workflow
1. Confirm the export source and lawful basis. Required fields:
   client, period, documents_received, documents_missing. Metrics read when present:
   close_days, missing_docs, review_hours.
2. Run `python3 scripts/tool.py examples/input.json` to see the shape, then
   run it on the real export (same JSON shape). Edge behaviour:
   `examples/edge.json`.
3. Review with a human: severities/scores/buckets are explained from the
   accounting firm rules in `scripts/domain.py`; missing stays blank.
4. Approve next actions explicitly. Feed outcomes (corrections, replies,
   opt-outs) back before the next run so thresholds stay honest.

## Domain rules (accounting firm)
- `doc_completeness`: received/(received+missing) below 0.80 blocks close.
- `close_speed`: close_days >15 breach, >10 watch.
- `review_coverage`: review_hours 0 means no senior review happened.
- `missing_consistency`: missing_docs metric must match documents_missing.
- `period_format`: period must be YYYY-MM so periods sort and dedupe.
- Thresholds live in `config.json` / `scripts/domain.py` (`THRESHOLDS`);
  tune them per business, then re-run the tests.
- Method detail: [references/method.md](references/method.md);
  field definitions: [references/field-guide.md](references/field-guide.md).

## Failure modes
- Non-object rows, wrong types and blank fields are reported per record,
  never crashed on and never silently repaired.
- Invalid JSON or a wrong top-level shape exits with code 2 and an error.
- Duplicate `client` values are surfaced, because they double-count.
- Rates given as percents (>1) are normalised where the domain pack says so;
  ambiguous values stay visible in the output for a human to judge.

## Guardrails
- No invented facts, prices, clients or metrics. No secrets/payment data.
- Personal data stays local; external actions need human approval.
- Quality gate: 8+ files, 300+ lines, domain pack + engine modules,
  normal/edge examples, normal/edge/invalid tests — see README.

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

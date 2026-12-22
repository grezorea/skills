---
name: accounting-firm-comparator
description: Compare two record sets and explain differences for a accounting firm (client engagement records: client, period, documents_received, documents_missing), tracking close_days, missing_docs, review_hours and watching late filing / unreconciled balance. Use when a accounting firm team needs this comparator done from exported records. Offline, approval-gated, never invents missing data.
---

# Accounting Firm Comparator

## Workflow
1. Confirm the export source and lawful basis; required fields: client, period, documents_received, documents_missing.
2. Run `python3 scripts/tool.py examples/input.json` on the real export (same JSON shape).
3. Review output with a human: every finding/score/plan step is explained; missing stays blank.
4. Approve next actions explicitly — this skill never sends, publishes or spends by itself.
5. Feed outcomes back (replies, corrections, opt-outs) before the next run.

## Domain rules
- Entity: client engagement. Metrics: close_days, missing_docs, review_hours.
- Risks watched: late filing; unreconciled balance.
- Detail: [references/method.md](references/method.md).

## Guardrails
- No invented facts, prices, clients or metrics. No secrets/payment data.
- Personal data stays local; external actions need human approval.

## License
Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

---
name: invoice-generator
description: Use when the user needs an invoice or quotation generated from structured details (client, items, prices, currency, terms) as clean HTML + plain text, when document numbers must be allocated and tracked in a register so they are never reused, or when a tidy PDF filename/path is needed for filing. Supports 50/50 advance/balance terms, tax and discount calculation, and an optional QR verification code. Do not use to invent prices, tax rates, addresses or payment details the user has not provided.
license: Non-commercial use and distribution with attribution to Grezorea; selling is not permitted. See LICENSE.md.
---

# Invoice Generator

Generate a clean, professional invoice or quotation from JSON input using
only the Python standard library. Output is a self-contained, print-friendly
HTML file (all-white, flat, no external assets) plus a plain-text version,
a JSON summary with totals, and a suggested PDF path such as
`invoices/<country>/<client-slug>/<NUMBER>.pdf`.

## When to use

- The user gives client + item + price details and asks for an invoice or quotation.
- A document number must be allocated safely (never reused) and recorded.
- A quotation needs 50/50 terms: 50% advance before work, 50% on delivery.
- The document needs a verification link, optionally as a QR code.

## Inputs

A JSON file — see `references/input-schema.md` for every field and
`examples/sample-invoice.json` / `examples/sample-quotation.json` for
ready-to-edit examples (placeholders only, no real account numbers).

Required: `seller.name`, `client.name`, non-empty `items`
(each `description`, `quantity`, `unit_price`), and either a `number`
in the JSON or a `--register` CSV to allocate one from.

## Workflow

1. **Collect and confirm the facts.** Client legal/display name spelling,
   country, currency, each item description/quantity/unit price, tax rate
   (only if the user states one), discount, and terms. Ask about anything
   missing — never fill gaps with plausible inventions.
2. **Write the JSON input** following `references/input-schema.md`.
   Payment instructions stay as a placeholder unless the user explicitly
   provides payment details for this confirmed client at payment stage.
3. **Check the next number** (optional preview, does not reserve):
   `python3 scripts/invoice.py next-number --register register.csv --prefix INV`
4. **Create the document:**
   `python3 scripts/invoice.py create input.json --out-dir out --register register.csv`
   This allocates a number if the JSON has none, refuses duplicates,
   writes `<NUMBER>.html` and `<NUMBER>.txt`, appends a register row, and
   prints a JSON summary (totals, schedule, files, `suggested_pdf_path`,
   warnings). Read the warnings and act on them before sending anything.
5. **Preview before sending.** Show the user the HTML/text and the totals.
   A human approves the exact document before it goes to a client.
6. **File it** under the suggested PDF path when exporting to PDF
   (print the HTML to PDF from a browser), keeping the register CSV as
   the single source of truth for numbers and totals.

## Terms options

`50/50` (advance + balance schedule), `full-advance`, `on-delivery`,
`net-7` / `net-14` / `net-30` / `net-60` (due date computed from issue
date), or any custom string, printed as-is with a warning and no
automatic schedule.

## QR verification code

If the JSON has `verification_url`, the HTML embeds a QR code for it when
the optional `qrcode` package is installed (`pip install qrcode`).
Without it, a clearly labelled SVG **placeholder** plus the URL in text is
emitted. Never draw a fake QR pattern, and tell the user which of the two
happened if they plan to print it.

## Human-touch guidance

- Write item descriptions the way a person would on a real invoice:
  what was done, for what, in plain words — not marketing copy.
- Accompany the document with a short, plain, human email: greeting,
  one line on what the invoice covers, the total and terms, thanks.
  No hype, no HTML-heavy template look.
- Double-check names, currency and totals against the agreement before
  sending; a wrong total damages trust more than a slow invoice.
- If a total looks surprising versus the quote, flag it to the user
  instead of silently sending.

## Guardrails

- **Never invent** prices, tax rates, tax IDs, addresses, bank/payment
  account numbers, or client details. Missing fact = ask, or leave a
  clearly marked placeholder.
- **No payment account numbers in templates or examples.** The tool warns
  when `payment_instructions`/`notes` contain a long digit sequence;
  treat that warning seriously. Real payment details belong only in a
  private channel to a confirmed client at payment stage.
- **Numbers are never reused.** Always use the register; if a document is
  cancelled, keep its register row and mark the status — do not recycle
  the number.
- **Approval gate:** generating a draft is fine; issuing/sending an
  invoice or quotation to a client needs the user's explicit approval
  of the exact document.
- Keep invoice files and the register private; they contain client and
  pricing information. Do not publish them or make them publicly indexed.
- This tool calculates; it is not tax or legal advice. Tax treatment is
  whatever the user specifies.

## Output

- `<NUMBER>.html` — clean print-ready document (print to PDF if needed).
- `<NUMBER>.txt` — plain-text version for email/records.
- Register CSV row: `number,type,issue_date,client_name,currency,total,status,pdf_filename`.
- Stdout JSON summary including `suggested_pdf_path` and `warnings`.

## References

- `references/input-schema.md` — full field reference, money maths, numbering rules.
- `examples/` — sample invoice and quotation JSON (placeholders only).
- `tests/test_invoice.py` — run `python3 -m unittest discover -s tests -v`.

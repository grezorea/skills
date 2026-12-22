# Invoice Generator — Input Schema Reference

Input is one JSON object. Money values may be numbers or numeric strings
(`150`, `150.00`, `"150.00"`); they are handled with `Decimal` and rounded
half-up to cents.

## Fields

| Field | Required | Notes |
|---|---|---|
| `type` | no (default `invoice`) | `invoice` or `quotation` |
| `number` | one of `number` / `--register` | e.g. `INV-2026-0001`. If omitted, allocated from the register. Duplicates in the register are refused. |
| `issue_date` | no (default today) | `YYYY-MM-DD` |
| `due_date` | no | `YYYY-MM-DD`. Computed automatically for `net-*` terms if omitted. |
| `currency` | no (default `USD`) | 3-letter code. Symbols are shown for USD/EUR/GBP/PKR/INR/AED/SAR/AUD/CAD/JPY; other codes print as `CODE 123.00`. |
| `seller` | yes | `name` required; optional `email`, `address`, `phone`, `tax_id` |
| `client` | yes | `name` required; optional `email`, `address`, `phone`, `tax_id`, `country` (used in the suggested PDF path) |
| `items` | yes, non-empty | Each: `description` (required), `quantity` (default 1, must be > 0), `unit_price` (required, ≥ 0), optional per-item `tax_rate_percent` |
| `tax_rate_percent` | no (default 0) | Global rate 0–100, overridden per item. Only set a rate the user has actually specified — never assume one. |
| `discount` | no | `{"type": "percent", "value": 10}` or `{"type": "amount", "value": 50}` |
| `discount_amount` | no | Shorthand fixed discount; ignored if `discount` is present |
| `terms` | no (default `net-14`) | `50/50`, `full-advance`, `on-delivery`, `net-7/14/30/60`, or custom text printed as-is (with a warning) |
| `payment_instructions` | no | Placeholder text only in templates/examples. Long digit sequences trigger a warning (looks like an account number). |
| `notes` | no | Free text, e.g. quotation validity |
| `verification_url` | no | Link printed in text; rendered as a QR code in HTML if the optional `qrcode` package is installed, otherwise as a labelled placeholder + URL |

## Money maths

1. `line_total = round(quantity × unit_price)`
2. `subtotal = Σ line_total`
3. `discount` from percent of subtotal or fixed amount (must not exceed subtotal)
4. `tax` = per-line tax on line totals, scaled by `(subtotal − discount) / subtotal`
   so the discount is applied before tax
5. `total = subtotal − discount + tax`
6. `50/50` schedule: advance = `round(total / 2)`, balance = `total − advance`
   (the two always sum exactly to the total, even with an odd cent)

## Number management

- Format: `PREFIX-YEAR-NNNN` (default prefixes `INV` / `QUO`, width 4).
- `next-number` scans the register CSV for that prefix+year and returns
  max sequence + 1. Gaps are never back-filled; numbers are never reused.
- `next-number --reserve` appends a `reserved` row to hold the number.
- `create --register` allocates (if needed), refuses duplicates, and
  appends the issued row.
- Register columns: `number,type,issue_date,client_name,currency,total,status,pdf_filename`.
  Keep one register per business; back it up; it is the source of truth.

## Suggested PDF path

`invoices/<country-slug>/<client-slug>/<NUMBER>.pdf` when `client.country`
is set, otherwise `invoices/<client-slug>/<NUMBER>.pdf`
(`quotations/...` for quotations). Export the HTML to PDF (browser print)
and file it at that path, privately.

## QR code dependency

Core tool: standard library only. QR rendering uses the optional
third-party `qrcode` package if present:

```bash
pip install qrcode   # optional; enables real scannable QR codes
```

Without it, the HTML contains a dashed placeholder box labelled
"QR placeholder" plus the verification URL in text — visibly a placeholder,
never a fake code. A pure-Python QR encoder was deliberately not bundled:
a subtly wrong encoder would produce unscannable codes on financial
documents, which is worse than an honest placeholder.

## Exit codes

`0` success (JSON summary on stdout, warnings on stderr) ·
`2` validation/usage error (message on stderr, nothing written).

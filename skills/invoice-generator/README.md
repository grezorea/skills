# Invoice Generator

A public AI-agent skill by **Grezorea** that generates clean invoice and
quotation documents (HTML + plain text) from JSON input, with
register-based number management so document numbers are never reused.

- Python 3.10+ standard library only (optional `qrcode` package for real
  QR codes; without it you get a clearly labelled placeholder).
- Items, quantity, discount, per-item/global tax, totals — calculated
  with `Decimal`, rounded half-up to cents.
- Terms: `50/50` advance/balance schedule, `full-advance`, `on-delivery`,
  `net-7/14/30/60`, or custom text.
- Suggested PDF filing path, e.g. `invoices/japan/acme-widgets-ltd/INV-2026-0001.pdf`.
- No payment account numbers in examples — placeholders only, and the tool
  warns if your input looks like it contains an account number.

## Quick start

```bash
cd invoice-generator

# Preview the next number (does not reserve it)
python3 scripts/invoice.py next-number --register register.csv --prefix INV

# Create an invoice from the sample (number allocated from the register)
python3 scripts/invoice.py create examples/sample-invoice.json \
    --out-dir out --register register.csv

# Create a quotation the same way
python3 scripts/invoice.py create examples/sample-quotation.json \
    --out-dir out --register register.csv
```

Output: `out/INV-2026-0001.html`, `out/INV-2026-0001.txt`, a register row,
and a JSON summary on stdout including totals, the 50/50 schedule,
`suggested_pdf_path`, and any warnings. Print the HTML to PDF from a
browser and file it at the suggested path.

Reserve a number without creating the document yet:

```bash
python3 scripts/invoice.py next-number --register register.csv \
    --prefix QUO --reserve --doc-type quotation --client-name "Beta Retail Co"
```

## Input format

See [`references/input-schema.md`](references/input-schema.md) for every
field, the money maths, and numbering rules. Agent guidance (workflow,
human-touch, guardrails) is in [`SKILL.md`](SKILL.md).

## Tests

```bash
python3 -m unittest discover -s tests -v   # 30 tests, no network
```

## License

Non-commercial use and distribution with attribution to Grezorea;
selling is not permitted. See [`LICENSE.md`](LICENSE.md).

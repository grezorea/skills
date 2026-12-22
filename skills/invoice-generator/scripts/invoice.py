#!/usr/bin/env python3
"""Invoice / quotation generator (Python standard library only).

Reads a JSON document describing an invoice or quotation and writes:
  * a clean, self-contained, print-friendly HTML file (all-white, flat), and
  * a plain-text version suitable for email bodies or records.

It also manages document numbers through a register CSV so a number is
never reused, and suggests a tidy PDF path such as
``invoices/<country>/<client-slug>/<NUMBER>.pdf``.

QR codes: if the optional third-party ``qrcode`` package happens to be
installed, a real QR code (inline SVG) encoding ``verification_url`` is
embedded. Otherwise a clearly labelled SVG placeholder is emitted instead.
A fake, unscannable QR pattern is never drawn. The core tool needs no
third-party packages at all; ``qrcode`` is purely optional
(``pip install qrcode``).

No payment account numbers belong in examples or templates. Use
placeholders and add real payment details only through your own private
process, at payment stage, for a confirmed client.

Usage:
    python3 invoice.py create input.json --out-dir out --register register.csv
    python3 invoice.py next-number --register register.csv --prefix INV
    python3 invoice.py next-number --register register.csv --prefix QUO --reserve

Exit codes: 0 success, 2 validation / usage error.
"""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

CENT = Decimal("0.01")
REGISTER_FIELDS = [
    "number", "type", "issue_date", "client_name",
    "currency", "total", "status", "pdf_filename",
]
CURRENCY_SYMBOLS = {
    "USD": "$", "EUR": "€", "GBP": "£", "PKR": "Rs ", "INR": "₹",
    "AED": "AED ", "SAR": "SAR ", "AUD": "A$", "CAD": "C$", "JPY": "¥",
}
KNOWN_TERMS = {"50/50", "full-advance", "on-delivery",
               "net-7", "net-14", "net-30", "net-60"}
# 12+ digits (allowing spaces/dashes) looks like an account/card number.
LONG_DIGIT_RE = re.compile(r"\b\d[\d -]{10,}\d\b")


class InvoiceError(ValueError):
    """Raised for any invalid input; reported to the user, exit code 2."""


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def to_decimal(value, field: str) -> Decimal:
    """Convert int/float/str/Decimal to Decimal, or raise InvoiceError."""
    if isinstance(value, bool) or value is None:
        raise InvoiceError(f"{field} must be a number, got {value!r}")
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise InvoiceError(f"{field} must be a number, got {value!r}") from None


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def fmt_money(value: Decimal, currency: str) -> str:
    symbol = CURRENCY_SYMBOLS.get(currency, currency + " ")
    return f"{symbol}{money(value):,.2f}"


def slugify(text: str) -> str:
    """ASCII slug: 'Acme Widgets (Ltd.)' -> 'acme-widgets-ltd'."""
    ascii_text = unicodedata.normalize("NFKD", str(text)).encode(
        "ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_text).strip("-").lower()
    return slug or "client"


def safe_number(number: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "-", str(number).strip())
    if not cleaned:
        raise InvoiceError("document number must not be empty")
    return cleaned


def suggest_pdf_path(doc: dict) -> str:
    """e.g. invoices/japan/acme-widgets/INV-2026-0001.pdf"""
    folder = "quotations" if doc["type"] == "quotation" else "invoices"
    client = doc.get("client") or {}
    parts = [folder]
    if client.get("country"):
        parts.append(slugify(client["country"]))
    parts.append(slugify(client.get("name", "client")))
    parts.append(safe_number(doc["number"]) + ".pdf")
    return "/".join(parts)


# --------------------------------------------------------------------------
# Validation and calculation
# --------------------------------------------------------------------------

def validate_and_calculate(raw: dict) -> dict:
    """Validate raw JSON data and return a normalised doc with totals.

    Money maths (all Decimal, ROUND_HALF_UP to cents):
      line_total = quantity * unit_price
      subtotal   = sum(line_total)
      discount   = percent of subtotal, or a fixed amount
      tax        = per-line tax on line totals, scaled down in proportion
                   to any discount (so discount is applied before tax)
      total      = subtotal - discount + tax
    """
    if not isinstance(raw, dict):
        raise InvoiceError("input JSON must be an object")

    doc_type = str(raw.get("type", "invoice")).strip().lower()
    if doc_type not in ("invoice", "quotation"):
        raise InvoiceError("type must be 'invoice' or 'quotation'")

    seller = raw.get("seller") or {}
    client = raw.get("client") or {}
    if not str(seller.get("name", "")).strip():
        raise InvoiceError("seller.name is required")
    if not str(client.get("name", "")).strip():
        raise InvoiceError("client.name is required")

    currency = str(raw.get("currency", "USD")).strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise InvoiceError(f"currency must be a 3-letter code, got {currency!r}")

    issue_date_raw = raw.get("issue_date") or date.today().isoformat()
    try:
        issue_date = date.fromisoformat(str(issue_date_raw))
    except ValueError:
        raise InvoiceError(
            f"issue_date must be YYYY-MM-DD, got {issue_date_raw!r}") from None

    terms = str(raw.get("terms", "net-14")).strip()
    due_date = None
    if raw.get("due_date"):
        try:
            due_date = date.fromisoformat(str(raw["due_date"]))
        except ValueError:
            raise InvoiceError(
                f"due_date must be YYYY-MM-DD, got {raw['due_date']!r}") from None
    elif terms.lower() in ("net-7", "net-14", "net-30", "net-60"):
        due_date = issue_date + timedelta(days=int(terms.split("-")[1]))

    items_raw = raw.get("items")
    if not isinstance(items_raw, list) or not items_raw:
        raise InvoiceError("items must be a non-empty list")

    global_tax = to_decimal(raw.get("tax_rate_percent", 0), "tax_rate_percent")
    if not (Decimal(0) <= global_tax <= Decimal(100)):
        raise InvoiceError("tax_rate_percent must be between 0 and 100")

    items, subtotal, raw_tax = [], Decimal(0), Decimal(0)
    for i, item in enumerate(items_raw, start=1):
        if not isinstance(item, dict):
            raise InvoiceError(f"items[{i}] must be an object")
        description = str(item.get("description", "")).strip()
        if not description:
            raise InvoiceError(f"items[{i}].description is required")
        quantity = to_decimal(item.get("quantity", 1), f"items[{i}].quantity")
        unit_price = to_decimal(item.get("unit_price"), f"items[{i}].unit_price")
        if quantity <= 0:
            raise InvoiceError(f"items[{i}].quantity must be greater than 0")
        if unit_price < 0:
            raise InvoiceError(f"items[{i}].unit_price must not be negative")
        tax_rate = to_decimal(
            item.get("tax_rate_percent", global_tax),
            f"items[{i}].tax_rate_percent")
        if not (Decimal(0) <= tax_rate <= Decimal(100)):
            raise InvoiceError(
                f"items[{i}].tax_rate_percent must be between 0 and 100")
        line_total = money(quantity * unit_price)
        subtotal += line_total
        raw_tax += line_total * tax_rate / Decimal(100)
        items.append({
            "description": description,
            "quantity": quantity,
            "unit_price": money(unit_price),
            "tax_rate_percent": tax_rate,
            "line_total": line_total,
        })

    # Discount: {"type": "percent"|"amount", "value": n} or discount_amount.
    discount = Decimal(0)
    if isinstance(raw.get("discount"), dict):
        d_type = str(raw["discount"].get("type", "amount")).lower()
        d_value = to_decimal(raw["discount"].get("value", 0), "discount.value")
        if d_type == "percent":
            if not (Decimal(0) <= d_value <= Decimal(100)):
                raise InvoiceError("discount percent must be between 0 and 100")
            discount = money(subtotal * d_value / Decimal(100))
        elif d_type == "amount":
            discount = money(d_value)
        else:
            raise InvoiceError("discount.type must be 'percent' or 'amount'")
    elif raw.get("discount_amount") is not None:
        discount = money(to_decimal(raw["discount_amount"], "discount_amount"))
    if discount < 0:
        raise InvoiceError("discount must not be negative")
    if discount > subtotal:
        raise InvoiceError("discount must not exceed the subtotal")

    taxable = subtotal - discount
    tax = money(raw_tax * taxable / subtotal) if subtotal > 0 else Decimal("0.00")
    total = money(taxable + tax)

    # Payment schedule derived from terms.
    schedule = []
    terms_key = terms.lower()
    if terms_key == "50/50":
        advance = money(total / 2)
        schedule = [
            {"label": "Advance (50%) — due before work starts",
             "amount": advance},
            {"label": "Balance (50%) — due on delivery",
             "amount": money(total - advance)},
        ]
    elif terms_key == "full-advance":
        schedule = [{"label": "Full amount — due in advance", "amount": total}]
    elif terms_key == "on-delivery":
        schedule = [{"label": "Full amount — due on delivery", "amount": total}]

    warnings = []
    for field in ("payment_instructions", "notes"):
        value = str(raw.get(field, ""))
        if LONG_DIGIT_RE.search(value):
            warnings.append(
                f"{field} contains a long digit sequence that looks like an "
                "account/card number. Keep payment account numbers out of "
                "templates and examples; share them only privately, at "
                "payment stage, with a confirmed client.")
    if terms_key not in KNOWN_TERMS:
        warnings.append(
            f"terms {terms!r} is not a known option "
            f"({', '.join(sorted(KNOWN_TERMS))}); it will be printed as-is "
            "as custom terms, with no automatic payment schedule.")

    return {
        "type": doc_type,
        "number": safe_number(raw["number"]) if raw.get("number") else None,
        "issue_date": issue_date.isoformat(),
        "due_date": due_date.isoformat() if due_date else None,
        "currency": currency,
        "seller": seller,
        "client": client,
        "items": items,
        "subtotal": money(subtotal),
        "discount": money(discount),
        "tax": tax,
        "total": total,
        "terms": terms,
        "schedule": schedule,
        "payment_instructions": str(raw.get("payment_instructions", "")).strip(),
        "notes": str(raw.get("notes", "")).strip(),
        "verification_url": str(raw.get("verification_url", "")).strip(),
        "warnings": warnings,
    }


# --------------------------------------------------------------------------
# Register CSV and number management
# --------------------------------------------------------------------------

def read_register(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def append_register(path: Path, row: dict) -> None:
    exists = path.exists() and path.stat().st_size > 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=REGISTER_FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in REGISTER_FIELDS})


def next_number(register: Path, prefix: str, year: int, width: int = 4) -> str:
    """Next unused ``PREFIX-YEAR-NNNN`` based on the register's max sequence.

    Numbers are never reused: the sequence only ever moves past the
    highest number already present for that prefix and year.
    """
    prefix = re.sub(r"[^A-Za-z0-9]", "", prefix).upper()
    if not prefix:
        raise InvoiceError("prefix must contain letters or digits")
    if width < 1:
        raise InvoiceError("width must be at least 1")
    pattern = re.compile(
        rf"^{re.escape(prefix)}-{year}-(\d+)$", re.IGNORECASE)
    highest = 0
    for row in read_register(register):
        match = pattern.match(str(row.get("number", "")).strip())
        if match:
            highest = max(highest, int(match.group(1)))
    return f"{prefix}-{year}-{highest + 1:0{width}d}"


def ensure_number_unused(register: Path, number: str) -> None:
    for row in read_register(register):
        if str(row.get("number", "")).strip().lower() == number.lower():
            raise InvoiceError(
                f"number {number} already exists in register {register}; "
                "numbers must never be reused")


# --------------------------------------------------------------------------
# QR code (optional dependency, graceful placeholder)
# --------------------------------------------------------------------------

def qr_svg(url: str) -> tuple[str, bool]:
    """Return (svg_markup, is_real_qr).

    Uses the optional ``qrcode`` package when installed. Otherwise returns
    a clearly labelled placeholder box — never a fake QR pattern.
    """
    if not url:
        return "", False
    try:
        import qrcode  # type: ignore
        import qrcode.image.svg  # type: ignore
    except ImportError:
        label = html.escape(url)
        placeholder = (
            '<svg width="140" height="140" viewBox="0 0 140 140" '
            'xmlns="http://www.w3.org/2000/svg" role="img" '
            'aria-label="QR code placeholder">'
            '<rect x="2" y="2" width="136" height="136" fill="#ffffff" '
            'stroke="#999999" stroke-dasharray="6 4"/>'
            '<text x="70" y="58" text-anchor="middle" font-size="12" '
            'fill="#555555">QR placeholder</text>'
            '<text x="70" y="76" text-anchor="middle" font-size="9" '
            'fill="#777777">install the optional</text>'
            '<text x="70" y="90" text-anchor="middle" font-size="9" '
            'fill="#777777">\'qrcode\' package for a</text>'
            '<text x="70" y="104" text-anchor="middle" font-size="9" '
            'fill="#777777">real, scannable code</text>'
            "</svg>"
            f'<div class="qr-url">{label}</div>'
        )
        return placeholder, False
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage)
    buffer = io.BytesIO()
    img.save(buffer)
    svg = buffer.getvalue().decode("utf-8")
    # Strip XML declaration so it embeds cleanly in HTML.
    svg = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg)
    return svg + f'<div class="qr-url">{html.escape(url)}</div>', True


# --------------------------------------------------------------------------
# Rendering: HTML and plain text
# --------------------------------------------------------------------------

def _party_lines(party: dict) -> list[str]:
    lines = [str(party.get("name", "")).strip()]
    for key in ("address", "email", "phone", "tax_id"):
        if party.get(key):
            lines.append(str(party[key]).strip())
    return [line for line in lines if line]


def _qty_text(quantity: Decimal) -> str:
    return format(quantity.normalize(), "f") if quantity == quantity.to_integral() \
        else format(quantity.normalize(), "f")


def render_text(doc: dict) -> str:
    cur = doc["currency"]
    title = doc["type"].upper()
    out = [title, "=" * len(title), ""]
    out.append(f"Number:     {doc['number']}")
    out.append(f"Issue date: {doc['issue_date']}")
    if doc["due_date"]:
        out.append(f"Due date:   {doc['due_date']}")
    out.append(f"Terms:      {doc['terms']}")
    out.append("")
    out.append("From:")
    out += ["  " + line for line in _party_lines(doc["seller"])]
    out.append("")
    out.append("Bill to:" if doc["type"] == "invoice" else "Prepared for:")
    out += ["  " + line for line in _party_lines(doc["client"])]
    out.append("")
    out.append("-" * 72)
    for item in doc["items"]:
        out.append(item["description"])
        out.append(
            f"  {_qty_text(item['quantity'])} x "
            f"{fmt_money(item['unit_price'], cur)}"
            f"  =  {fmt_money(item['line_total'], cur)}")
    out.append("-" * 72)
    out.append(f"Subtotal: {fmt_money(doc['subtotal'], cur)}")
    if doc["discount"]:
        out.append(f"Discount: -{fmt_money(doc['discount'], cur)}")
    if doc["tax"]:
        out.append(f"Tax:      {fmt_money(doc['tax'], cur)}")
    out.append(f"TOTAL:    {fmt_money(doc['total'], cur)}")
    if doc["schedule"]:
        out.append("")
        out.append("Payment schedule:")
        for entry in doc["schedule"]:
            out.append(f"  {entry['label']}: {fmt_money(entry['amount'], cur)}")
    if doc["payment_instructions"]:
        out.append("")
        out.append("Payment instructions:")
        out.append("  " + doc["payment_instructions"])
    if doc["notes"]:
        out.append("")
        out.append("Notes:")
        out.append("  " + doc["notes"])
    if doc["verification_url"]:
        out.append("")
        out.append(f"Verify this document: {doc['verification_url']}")
    out.append("")
    return "\n".join(out)


def render_html(doc: dict) -> str:
    cur = doc["currency"]
    esc = html.escape
    title = doc["type"].capitalize()
    qr_markup, _is_real = qr_svg(doc["verification_url"])

    def party_html(party: dict) -> str:
        lines = _party_lines(party)
        if not lines:
            return ""
        head = f"<strong>{esc(lines[0])}</strong>"
        rest = "<br>".join(esc(line) for line in lines[1:])
        return head + ("<br>" + rest if rest else "")

    rows = "\n".join(
        "<tr>"
        f"<td>{esc(item['description'])}</td>"
        f"<td class=\"num\">{esc(_qty_text(item['quantity']))}</td>"
        f"<td class=\"num\">{esc(fmt_money(item['unit_price'], cur))}</td>"
        f"<td class=\"num\">{esc(fmt_money(item['line_total'], cur))}</td>"
        "</tr>"
        for item in doc["items"])

    totals = [f"<tr><td>Subtotal</td><td class=\"num\">"
              f"{esc(fmt_money(doc['subtotal'], cur))}</td></tr>"]
    if doc["discount"]:
        totals.append(f"<tr><td>Discount</td><td class=\"num\">"
                      f"-{esc(fmt_money(doc['discount'], cur))}</td></tr>")
    if doc["tax"]:
        totals.append(f"<tr><td>Tax</td><td class=\"num\">"
                      f"{esc(fmt_money(doc['tax'], cur))}</td></tr>")
    totals.append(f"<tr class=\"grand\"><td>Total ({esc(cur)})</td>"
                  f"<td class=\"num\">{esc(fmt_money(doc['total'], cur))}</td></tr>")

    schedule_html = ""
    if doc["schedule"]:
        entries = "".join(
            f"<li>{esc(e['label'])}: "
            f"<strong>{esc(fmt_money(e['amount'], cur))}</strong></li>"
            for e in doc["schedule"])
        schedule_html = f"<h2>Payment schedule</h2><ul>{entries}</ul>"

    optional = ""
    if doc["payment_instructions"]:
        optional += (f"<h2>Payment instructions</h2>"
                     f"<p>{esc(doc['payment_instructions'])}</p>")
    if doc["notes"]:
        optional += f"<h2>Notes</h2><p>{esc(doc['notes'])}</p>"

    due = (f"<div>Due date: {esc(doc['due_date'])}</div>"
           if doc["due_date"] else "")
    qr_block = (f'<div class="qr">{qr_markup}'
                f'<div class="qr-caption">Scan to verify</div></div>'
                if qr_markup else "")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{esc(title)} {esc(doc['number'])}</title>
<style>
  body {{ font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial,
         sans-serif; color: #1a1a1a; background: #ffffff;
         max-width: 760px; margin: 40px auto; padding: 0 24px;
         line-height: 1.5; }}
  h1 {{ font-size: 28px; margin: 0 0 4px; letter-spacing: .02em; }}
  h2 {{ font-size: 15px; margin: 28px 0 8px; text-transform: uppercase;
        letter-spacing: .06em; color: #444; }}
  .meta {{ color: #444; margin-bottom: 24px; }}
  .parties {{ display: flex; gap: 48px; flex-wrap: wrap; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
  th, td {{ text-align: left; padding: 8px 6px;
            border-bottom: 1px solid #e5e5e5; vertical-align: top; }}
  th {{ font-size: 12px; text-transform: uppercase; letter-spacing: .06em;
        color: #555; }}
  .num {{ text-align: right; white-space: nowrap; }}
  .totals {{ width: 300px; margin-left: auto; }}
  .totals .grand td {{ font-weight: 700; font-size: 17px;
                       border-bottom: none; border-top: 2px solid #1a1a1a; }}
  .footer {{ display: flex; justify-content: space-between;
             align-items: flex-end; margin-top: 40px; }}
  .qr {{ text-align: right; }}
  .qr svg {{ width: 140px; height: 140px; }}
  .qr-url {{ font-size: 11px; color: #555; word-break: break-all;
             max-width: 200px; }}
  .qr-caption {{ font-size: 11px; color: #777; }}
  @media print {{ body {{ margin: 0; }} }}
</style>
</head>
<body>
<h1>{esc(title)}</h1>
<div class="meta">
  <div>Number: {esc(doc['number'])}</div>
  <div>Issue date: {esc(doc['issue_date'])}</div>
  {due}
  <div>Terms: {esc(doc['terms'])}</div>
</div>
<div class="parties">
  <div><h2>From</h2><p>{party_html(doc['seller'])}</p></div>
  <div><h2>{'Bill to' if doc['type'] == 'invoice' else 'Prepared for'}</h2>
  <p>{party_html(doc['client'])}</p></div>
</div>
<h2>Items</h2>
<table>
  <thead><tr><th>Description</th><th class="num">Qty</th>
  <th class="num">Unit price</th><th class="num">Amount</th></tr></thead>
  <tbody>
{rows}
  </tbody>
</table>
<table class="totals"><tbody>
{''.join(totals)}
</tbody></table>
{schedule_html}
{optional}
<div class="footer"><div></div>{qr_block}</div>
</body>
</html>
"""


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def cmd_create(args: argparse.Namespace) -> int:
    input_path = Path(args.input)
    try:
        raw = json.loads(input_path.read_text(encoding="utf-8"),
                         parse_float=Decimal)
    except FileNotFoundError:
        raise InvoiceError(f"input file not found: {input_path}") from None
    except json.JSONDecodeError as exc:
        raise InvoiceError(f"input is not valid JSON: {exc}") from None

    doc = validate_and_calculate(raw)
    register = Path(args.register) if args.register else None

    if doc["number"] is None:
        if register is None:
            raise InvoiceError(
                "no number in input JSON and no --register given; provide "
                "one so numbers are managed and never reused")
        prefix = args.prefix or ("QUO" if doc["type"] == "quotation" else "INV")
        year = args.year or int(doc["issue_date"][:4])
        doc["number"] = next_number(register, prefix, year, args.width)
    elif register is not None:
        ensure_number_unused(register, doc["number"])

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = safe_number(doc["number"])
    html_path = out_dir / f"{stem}.html"
    text_path = out_dir / f"{stem}.txt"
    html_path.write_text(render_html(doc), encoding="utf-8")
    text_path.write_text(render_text(doc), encoding="utf-8")

    pdf_path = suggest_pdf_path(doc)
    if register is not None:
        append_register(register, {
            "number": doc["number"],
            "type": doc["type"],
            "issue_date": doc["issue_date"],
            "client_name": str(doc["client"].get("name", "")),
            "currency": doc["currency"],
            "total": f"{doc['total']:.2f}",
            "status": "issued" if doc["type"] == "invoice" else "sent",
            "pdf_filename": pdf_path,
        })

    summary = {
        "number": doc["number"],
        "type": doc["type"],
        "currency": doc["currency"],
        "subtotal": f"{doc['subtotal']:.2f}",
        "discount": f"{doc['discount']:.2f}",
        "tax": f"{doc['tax']:.2f}",
        "total": f"{doc['total']:.2f}",
        "schedule": [{"label": e["label"], "amount": f"{e['amount']:.2f}"}
                     for e in doc["schedule"]],
        "html_file": str(html_path),
        "text_file": str(text_path),
        "suggested_pdf_path": pdf_path,
        "register": str(register) if register else None,
        "warnings": doc["warnings"],
    }
    print(json.dumps(summary, indent=2))
    for warning in doc["warnings"]:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


def cmd_next_number(args: argparse.Namespace) -> int:
    register = Path(args.register)
    number = next_number(register, args.prefix, args.year, args.width)
    if args.reserve:
        append_register(register, {
            "number": number,
            "type": args.doc_type,
            "issue_date": date.today().isoformat(),
            "client_name": args.client_name or "",
            "status": "reserved",
        })
    print(json.dumps({
        "next_number": number,
        "register": str(register),
        "reserved": bool(args.reserve),
    }, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate invoice/quotation HTML + text from JSON, "
                    "with register-based number management.")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create", help="create a document from JSON input")
    create.add_argument("input", help="path to input JSON file")
    create.add_argument("--out-dir", default="out",
                        help="output directory (default: out)")
    create.add_argument("--register",
                        help="register CSV; allocates a number if the JSON "
                             "has none, checks duplicates, appends a row")
    create.add_argument("--prefix",
                        help="number prefix when allocating (default INV/QUO)")
    create.add_argument("--year", type=int,
                        help="number year when allocating (default: issue year)")
    create.add_argument("--width", type=int, default=4,
                        help="sequence width when allocating (default: 4)")
    create.set_defaults(func=cmd_create)

    nxt = sub.add_parser("next-number",
                         help="show (or reserve) the next unused number")
    nxt.add_argument("--register", required=True, help="register CSV path")
    nxt.add_argument("--prefix", default="INV", help="prefix (default: INV)")
    nxt.add_argument("--year", type=int, default=date.today().year,
                     help="year (default: current year)")
    nxt.add_argument("--width", type=int, default=4,
                     help="sequence width (default: 4)")
    nxt.add_argument("--reserve", action="store_true",
                     help="append a 'reserved' row so the number is held")
    nxt.add_argument("--doc-type", choices=["invoice", "quotation"],
                     default="invoice", help="type recorded when reserving")
    nxt.add_argument("--client-name", help="client recorded when reserving")
    nxt.set_defaults(func=cmd_next_number)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except InvoiceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

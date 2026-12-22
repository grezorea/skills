"""Unit tests for scripts/invoice.py — no network, stdlib unittest only.

Run from the skill folder:
    python3 -m unittest discover -s tests -v
"""
import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "invoice", SKILL_DIR / "scripts" / "invoice.py")
invoice = importlib.util.module_from_spec(spec)
sys.modules["invoice"] = invoice
spec.loader.exec_module(invoice)


def base_doc(**overrides):
    doc = {
        "type": "invoice",
        "number": "INV-2026-0001",
        "issue_date": "2026-12-22",
        "currency": "USD",
        "seller": {"name": "Example Studio", "email": "hello@example.com"},
        "client": {"name": "Acme Widgets Ltd", "country": "Japan",
                   "email": "accounts@example.com"},
        "items": [
            {"description": "Automation setup", "quantity": 2,
             "unit_price": 150},
            {"description": "Training session", "quantity": 1,
             "unit_price": 100},
        ],
        "terms": "50/50",
        "payment_instructions": "Placeholder: add payment details privately.",
    }
    doc.update(overrides)
    return doc


class CalculationTests(unittest.TestCase):
    def test_subtotal_and_total_no_tax(self):
        doc = invoice.validate_and_calculate(base_doc())
        self.assertEqual(doc["subtotal"], Decimal("400.00"))
        self.assertEqual(doc["tax"], Decimal("0.00"))
        self.assertEqual(doc["total"], Decimal("400.00"))

    def test_tax_applied(self):
        doc = invoice.validate_and_calculate(base_doc(tax_rate_percent=10))
        self.assertEqual(doc["tax"], Decimal("40.00"))
        self.assertEqual(doc["total"], Decimal("440.00"))

    def test_percent_discount_before_tax(self):
        doc = invoice.validate_and_calculate(base_doc(
            tax_rate_percent=10,
            discount={"type": "percent", "value": 25}))
        # 400 - 100 = 300 taxable; 10% tax = 30; total 330.
        self.assertEqual(doc["discount"], Decimal("100.00"))
        self.assertEqual(doc["tax"], Decimal("30.00"))
        self.assertEqual(doc["total"], Decimal("330.00"))

    def test_amount_discount(self):
        doc = invoice.validate_and_calculate(base_doc(discount_amount=50))
        self.assertEqual(doc["total"], Decimal("350.00"))

    def test_per_item_tax_rates(self):
        doc = invoice.validate_and_calculate(base_doc(items=[
            {"description": "Taxed", "quantity": 1, "unit_price": 100,
             "tax_rate_percent": 20},
            {"description": "Untaxed", "quantity": 1, "unit_price": 100,
             "tax_rate_percent": 0},
        ]))
        self.assertEqual(doc["tax"], Decimal("20.00"))
        self.assertEqual(doc["total"], Decimal("220.00"))

    def test_fifty_fifty_schedule_splits_odd_cent(self):
        doc = invoice.validate_and_calculate(base_doc(items=[
            {"description": "Work", "quantity": 1, "unit_price": "100.01"}]))
        amounts = [e["amount"] for e in doc["schedule"]]
        self.assertEqual(amounts, [Decimal("50.01"), Decimal("50.00")])
        self.assertEqual(sum(amounts), doc["total"])

    def test_net_terms_set_due_date(self):
        doc = invoice.validate_and_calculate(base_doc(terms="net-14"))
        self.assertEqual(doc["due_date"], "2027-01-05")
        self.assertEqual(doc["schedule"], [])

    def test_full_advance_schedule(self):
        doc = invoice.validate_and_calculate(base_doc(terms="full-advance"))
        self.assertEqual(len(doc["schedule"]), 1)
        self.assertEqual(doc["schedule"][0]["amount"], Decimal("400.00"))

    def test_custom_terms_warn_and_print_as_is(self):
        doc = invoice.validate_and_calculate(base_doc(terms="Pay when ready"))
        self.assertEqual(doc["terms"], "Pay when ready")
        self.assertTrue(any("custom terms" in w for w in doc["warnings"]))

    def test_long_digit_sequence_warns(self):
        doc = invoice.validate_and_calculate(base_doc(
            payment_instructions="Send to 1234 5678 9012 3456 please"))
        self.assertTrue(any("account/card number" in w
                            for w in doc["warnings"]))


class ValidationTests(unittest.TestCase):
    def test_missing_client_name_rejected(self):
        with self.assertRaises(invoice.InvoiceError):
            invoice.validate_and_calculate(base_doc(client={}))

    def test_empty_items_rejected(self):
        with self.assertRaises(invoice.InvoiceError):
            invoice.validate_and_calculate(base_doc(items=[]))

    def test_negative_unit_price_rejected(self):
        with self.assertRaises(invoice.InvoiceError):
            invoice.validate_and_calculate(base_doc(items=[
                {"description": "X", "quantity": 1, "unit_price": -5}]))

    def test_bad_currency_rejected(self):
        with self.assertRaises(invoice.InvoiceError):
            invoice.validate_and_calculate(base_doc(currency="DOLLARS"))

    def test_discount_over_subtotal_rejected(self):
        with self.assertRaises(invoice.InvoiceError):
            invoice.validate_and_calculate(base_doc(discount_amount=9999))

    def test_bad_type_rejected(self):
        with self.assertRaises(invoice.InvoiceError):
            invoice.validate_and_calculate(base_doc(type="receipt"))


class NumberingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.register = Path(self.tmp.name) / "register.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def test_first_number_when_no_register(self):
        self.assertEqual(
            invoice.next_number(self.register, "INV", 2026),
            "INV-2026-0001")

    def test_next_number_is_max_plus_one_never_reused(self):
        invoice.append_register(self.register, {"number": "INV-2026-0001"})
        invoice.append_register(self.register, {"number": "INV-2026-0007"})
        invoice.append_register(self.register, {"number": "QUO-2026-0099"})
        invoice.append_register(self.register, {"number": "INV-2025-0050"})
        self.assertEqual(
            invoice.next_number(self.register, "INV", 2026),
            "INV-2026-0008")

    def test_duplicate_number_rejected(self):
        invoice.append_register(self.register, {"number": "INV-2026-0001"})
        with self.assertRaises(invoice.InvoiceError):
            invoice.ensure_number_unused(self.register, "inv-2026-0001")

    def test_register_header_written_once(self):
        invoice.append_register(self.register, {"number": "INV-2026-0001"})
        invoice.append_register(self.register, {"number": "INV-2026-0002"})
        with self.register.open() as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 2)
        self.assertEqual(list(rows[0].keys()), invoice.REGISTER_FIELDS)


class RenderingTests(unittest.TestCase):
    def test_pdf_path_suggestion(self):
        doc = invoice.validate_and_calculate(base_doc())
        self.assertEqual(invoice.suggest_pdf_path(doc),
                         "invoices/japan/acme-widgets-ltd/INV-2026-0001.pdf")

    def test_quotation_pdf_path(self):
        doc = invoice.validate_and_calculate(
            base_doc(type="quotation", number="QUO-2026-0003",
                     client={"name": "Beta Co"}))
        self.assertEqual(invoice.suggest_pdf_path(doc),
                         "quotations/beta-co/QUO-2026-0003.pdf")

    def test_html_escapes_and_contains_totals(self):
        doc = invoice.validate_and_calculate(base_doc(items=[
            {"description": "<script>alert(1)</script>", "quantity": 1,
             "unit_price": 10}]))
        page = invoice.render_html(doc)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("$10.00", page)
        self.assertIn("INV-2026-0001", page)

    def test_text_contains_schedule_and_total(self):
        doc = invoice.validate_and_calculate(base_doc())
        text = invoice.render_text(doc)
        self.assertIn("TOTAL:    $400.00", text)
        self.assertIn("Advance (50%)", text)
        self.assertIn("$200.00", text)

    def test_qr_placeholder_when_library_missing_or_labelled(self):
        svg, is_real = invoice.qr_svg("https://example.com/verify/INV-1")
        self.assertIn("https://example.com/verify/INV-1", svg)
        if not is_real:
            self.assertIn("QR placeholder", svg)

    def test_no_qr_without_url(self):
        self.assertEqual(invoice.qr_svg(""), ("", False))

    def test_slugify(self):
        self.assertEqual(invoice.slugify("Acme Widgets (Ltd.)"),
                         "acme-widgets-ltd")
        self.assertEqual(invoice.slugify("!!!"), "client")


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write_input(self, data):
        path = self.dir / "input.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_create_writes_files_and_register_row(self):
        import contextlib
        import io
        data = base_doc()
        del data["number"]  # allocated from register
        input_path = self._write_input(data)
        register = self.dir / "register.csv"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = invoice.main([
                "create", str(input_path),
                "--out-dir", str(self.dir / "out"),
                "--register", str(register)])
        self.assertEqual(code, 0)
        summary = json.loads(out.getvalue())
        self.assertEqual(summary["number"], "INV-2026-0001")
        self.assertEqual(summary["total"], "400.00")
        self.assertTrue(Path(summary["html_file"]).exists())
        self.assertTrue(Path(summary["text_file"]).exists())
        with register.open() as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(rows[0]["number"], "INV-2026-0001")
        self.assertEqual(rows[0]["pdf_filename"],
                         "invoices/japan/acme-widgets-ltd/INV-2026-0001.pdf")

    def test_create_without_number_or_register_fails(self):
        data = base_doc()
        del data["number"]
        input_path = self._write_input(data)
        code = invoice.main(["create", str(input_path),
                             "--out-dir", str(self.dir / "out")])
        self.assertEqual(code, 2)

    def test_next_number_reserve_holds_number(self):
        import contextlib
        import io
        register = self.dir / "register.csv"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = invoice.main(["next-number", "--register", str(register),
                                 "--prefix", "QUO", "--year", "2026",
                                 "--reserve"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["next_number"],
                         "QUO-2026-0001")
        # Reserved, so the following call moves on.
        self.assertEqual(invoice.next_number(register, "QUO", 2026),
                         "QUO-2026-0002")


if __name__ == "__main__":
    unittest.main()

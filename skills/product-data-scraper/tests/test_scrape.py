"""Unit tests for scripts/scrape.py — local fixtures only, no network.

Run from the skill folder:
    python3 -m unittest discover -s tests -v
"""
import csv
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
spec = importlib.util.spec_from_file_location(
    "scrape", SKILL_DIR / "scripts" / "scrape.py")
scrape = importlib.util.module_from_spec(spec)
sys.modules["scrape"] = scrape
spec.loader.exec_module(scrape)

SOURCE = "https://example.com/products/trail-runner-shoes"


def fixture(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


class JsonLdTests(unittest.TestCase):
    def setUp(self):
        self.record = scrape.extract_product(
            fixture("product-jsonld.html"), SOURCE)

    def test_title_from_json_ld_not_og(self):
        self.assertEqual(self.record["title"], "Trail Runner Shoes")

    def test_price_currency_availability(self):
        self.assertEqual(self.record["price"], "129.99")
        self.assertEqual(self.record["currency"], "USD")
        self.assertEqual(self.record["availability"], "in_stock")

    def test_sku_and_brand(self):
        self.assertEqual(self.record["sku"], "TRS-001")
        self.assertEqual(self.record["brand"], "Example Brand")

    def test_description_tags_stripped(self):
        self.assertEqual(self.record["description"],
                         "Lightweight trail shoes for rough paths.")

    def test_images_resolved_deduped_no_data_uri(self):
        urls = self.record["image_urls"].split(" | ")
        self.assertEqual(urls, [
            "https://example.com/images/shoes-1.jpg",
            "https://cdn.example.com/shoes-2.jpg",
        ])
        self.assertEqual(self.record["image_count"], "2")

    def test_method_recorded(self):
        self.assertIn("json-ld", self.record["extraction_method"])


class FallbackTests(unittest.TestCase):
    def test_meta_tags(self):
        record = scrape.extract_product(
            fixture("product-meta.html"), "https://example.com/tote")
        self.assertEqual(record["title"], "Canvas Tote Bag")
        self.assertEqual(record["price"], "24.50")
        self.assertEqual(record["currency"], "EUR")
        self.assertEqual(record["availability"], "out_of_stock")
        self.assertEqual(record["image_urls"],
                         "https://example.com/images/tote.jpg")
        self.assertIn("meta", record["extraction_method"])

    def test_plain_html_h1_and_price_class(self):
        record = scrape.extract_product(
            fixture("product-plain.html"), "https://example.com/mug")
        self.assertEqual(record["title"], "Plain Ceramic Mug")
        self.assertEqual(record["price"], "1299.00")
        # Currency is not stated on the page: stays blank, never invented.
        self.assertEqual(record["currency"], "")
        self.assertEqual(record["image_urls"], "https://example.com/mug.jpg")

    def test_sparse_page_leaves_fields_blank(self):
        record = scrape.extract_product(
            fixture("product-sparse.html"), "https://example.com/mystery")
        self.assertEqual(record["title"], "Mystery Item")
        for field in ("price", "currency", "availability", "sku",
                      "brand", "description"):
            self.assertEqual(record[field], "", field)
        self.assertEqual(record["image_count"], "0")

    def test_microdata(self):
        page = """<html><body>
          <div itemscope itemtype="https://schema.org/Product">
            <span itemprop="name">Micro Widget</span>
            <span itemprop="price" content="9.99">$9.99</span>
            <meta itemprop="priceCurrency" content="GBP">
          </div></body></html>"""
        record = scrape.extract_product(page, "https://example.com/w")
        self.assertEqual(record["title"], "Micro Widget")
        self.assertEqual(record["price"], "9.99")
        self.assertEqual(record["currency"], "GBP")

    def test_broken_json_ld_is_skipped_not_fatal(self):
        page = """<html><head><title>Fallback Title</title>
          <script type="application/ld+json">{not json</script>
          </head><body></body></html>"""
        record = scrape.extract_product(page, "https://example.com/x")
        self.assertEqual(record["title"], "Fallback Title")
        self.assertEqual(record["price"], "")


class NormalisationTests(unittest.TestCase):
    def test_price_formats(self):
        self.assertEqual(scrape.normalise_price("$1,299.00"), "1299.00")
        self.assertEqual(scrape.normalise_price("1.299,00"), "1299.00")
        self.assertEqual(scrape.normalise_price(49.9), "49.90")
        self.assertEqual(scrape.normalise_price("EUR 24,50"), "24.50")

    def test_price_range_and_junk_stay_blank(self):
        self.assertEqual(scrape.normalise_price("10 - 20"), "")
        self.assertEqual(scrape.normalise_price("free"), "")
        self.assertEqual(scrape.normalise_price(None), "")
        self.assertEqual(scrape.normalise_price(True), "")

    def test_availability_normalisation(self):
        self.assertEqual(
            scrape.normalise_availability("https://schema.org/OutOfStock"),
            "out_of_stock")
        self.assertEqual(scrape.normalise_availability("PreOrder"),
                         "pre_order")
        self.assertEqual(scrape.normalise_availability(""), "")

    def test_currency_must_be_three_letters(self):
        self.assertEqual(scrape.normalise_currency("usd"), "USD")
        self.assertEqual(scrape.normalise_currency("dollars"), "")
        self.assertEqual(scrape.normalise_currency("$"), "")


class RobotsTests(unittest.TestCase):
    UA = "ProductDataScraper/1.0"

    def test_disallowed_path(self):
        allowed, _delay = scrape.parse_robots(
            "User-agent: *\nDisallow: /private/\n",
            "https://example.com/private/item", self.UA)
        self.assertFalse(allowed)

    def test_allowed_path(self):
        allowed, _delay = scrape.parse_robots(
            "User-agent: *\nDisallow: /private/\n",
            "https://example.com/products/item", self.UA)
        self.assertTrue(allowed)

    def test_crawl_delay_read(self):
        _allowed, delay = scrape.parse_robots(
            "User-agent: *\nCrawl-delay: 5\nAllow: /\n",
            "https://example.com/products/item", self.UA)
        self.assertEqual(delay, 5.0)

    def test_specific_agent_rule(self):
        allowed, _delay = scrape.parse_robots(
            "User-agent: ProductDataScraper\nDisallow: /\n\n"
            "User-agent: *\nAllow: /\n",
            "https://example.com/products/item", self.UA)
        self.assertFalse(allowed)


class CsvAndCliTests(unittest.TestCase):
    def test_csv_fixed_columns(self):
        record = scrape.extract_product(
            fixture("product-meta.html"), "https://example.com/tote")
        rows = list(csv.DictReader(io.StringIO(
            scrape.records_to_csv([record]))))
        self.assertEqual(list(rows[0].keys()), scrape.CSV_FIELDS)
        self.assertEqual(rows[0]["title"], "Canvas Tote Bag")

    def test_cli_file_mode_csv(self):
        import contextlib
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = scrape.main([
                "--file", str(FIXTURES / "product-jsonld.html"),
                "--source-url", SOURCE])
        self.assertEqual(code, 0)
        rows = list(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual(rows[0]["price"], "129.99")
        self.assertEqual(rows[0]["source_url"], SOURCE)

    def test_cli_file_mode_json_and_out_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "products.json"
            code = scrape.main([
                "--file", str(FIXTURES / "product-plain.html"),
                "--source-url", "https://example.com/mug",
                "--format", "json", "--out", str(out_path)])
            self.assertEqual(code, 0)
            data = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(data[0]["title"], "Plain Ceramic Mug")

    def test_cli_missing_file_is_error(self):
        self.assertEqual(scrape.main(["--file", "/nonexistent/page.html"]), 2)

    def test_cli_negative_delay_is_error(self):
        self.assertEqual(scrape.main([
            "--file", str(FIXTURES / "product-plain.html"),
            "--delay", "-1"]), 2)


if __name__ == "__main__":
    unittest.main()

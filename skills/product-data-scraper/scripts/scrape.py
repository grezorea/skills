#!/usr/bin/env python3
"""Robots-respecting product page scraper (Python standard library only).

Extracts product title, price, currency, availability, SKU, brand,
description and image URLs from a product page URL or a local HTML file,
and exports fixed-column CSV (or JSON).

Extraction priority, highest first:
  1. JSON-LD ``Product`` schema (including ``@graph`` and offer lists)
  2. Open Graph / product meta tags
  3. Microdata ``itemprop`` values
  4. Plain HTML fallbacks (``<title>``, first ``<h1>``, price-class text)

Fields the page does not provide stay blank. Nothing is guessed or
invented: a missing price is an empty cell, not an estimate.

Politeness and honesty:
  * robots.txt is fetched and obeyed before any URL is scraped; there is
    deliberately no flag to bypass it. A ``Crawl-delay`` larger than
    ``--delay`` wins.
  * The default User-Agent honestly identifies the tool. Set your own
    with a real contact address when running it for your organisation.
  * ``--delay`` rate-limits requests between URLs (default 1 second).
  * No login walls, paywalls or bot checks are circumvented. If a page
    needs JavaScript or a login, this tool will simply extract little or
    nothing — that is a signal to use an official API/feed or ask the
    site owner, not to work around their controls.

Usage:
    python3 scrape.py --url https://example.com/products/widget
    python3 scrape.py --urls-file urls.txt --out products.csv --delay 2
    python3 scrape.py --file page.html --source-url https://example.com/p/1

Exit codes: 0 success (even if some URLs were robots-blocked; they are
reported on stderr), 2 usage/input error.
"""

from __future__ import annotations

import argparse
import csv
import html as html_module
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path

DEFAULT_USER_AGENT = (
    "ProductDataScraper/1.0 (public skill by Grezorea; "
    "respects robots.txt; set --user-agent with your contact)"
)
CSV_FIELDS = [
    "source_url", "title", "price", "currency", "availability",
    "sku", "brand", "description", "image_urls", "image_count",
    "extracted_at_utc", "extraction_method",
]
MAX_IMAGES = 20
MAX_DESCRIPTION_CHARS = 2000

AVAILABILITY_MAP = {
    "instock": "in_stock",
    "outofstock": "out_of_stock",
    "soldout": "out_of_stock",
    "preorder": "pre_order",
    "presale": "pre_sale",
    "backorder": "back_order",
    "limitedavailability": "limited_availability",
    "discontinued": "discontinued",
    "instoreonly": "in_store_only",
    "onlineonly": "online_only",
}


class ScrapeError(ValueError):
    """Raised for invalid input; reported to the user, exit code 2."""


# --------------------------------------------------------------------------
# Normalisation helpers (blank stays blank — never invent)
# --------------------------------------------------------------------------

def clean_text(value) -> str:
    if value is None:
        return ""
    text = html_module.unescape(str(value))
    text = re.sub(r"<[^>]+>", " ", text)  # strip any embedded tags
    return re.sub(r"\s+", " ", text).strip()


def normalise_price(value) -> str:
    """Return a plain decimal string like '1299.00', or '' if unusable.

    Accepts numbers and strings such as '$1,299.00' or 'EUR 49.9'.
    A range ('10 - 20') or any non-numeric junk returns '' rather than
    guessing which end of the range was meant.
    """
    if value is None or isinstance(value, bool):
        return ""
    if isinstance(value, (int, float, Decimal)):
        try:
            return f"{Decimal(str(value)):.2f}"
        except InvalidOperation:
            return ""
    text = str(value).strip()
    if re.search(r"\d\s*[-–—]\s*\d", text):  # a range, not a price
        return ""
    text = re.sub(r"[^\d.,]", "", text)
    if not text or not any(ch.isdigit() for ch in text):
        return ""
    # '1.299,00' (European) vs '1,299.00' (US): last separator is decimal.
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        head, _, tail = text.rpartition(",")
        text = head + "." + tail if len(tail) == 2 else text.replace(",", "")
    try:
        return f"{Decimal(text):.2f}"
    except InvalidOperation:
        return ""


def normalise_currency(value) -> str:
    text = str(value or "").strip().upper()
    return text if re.fullmatch(r"[A-Z]{3}", text) else ""


def normalise_availability(value) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    tail = text.rstrip("/").rsplit("/", 1)[-1]  # schema.org/InStock -> InStock
    key = re.sub(r"[^a-z]", "", tail.lower())
    if key in AVAILABILITY_MAP:
        return AVAILABILITY_MAP[key]
    slug = re.sub(r"[^a-z0-9]+", "_", tail.lower()).strip("_")
    return slug


# --------------------------------------------------------------------------
# HTML parsing (stdlib html.parser)
# --------------------------------------------------------------------------

class ProductHTMLParser(HTMLParser):
    """Collects JSON-LD blocks, meta tags, microdata, title/h1, images,
    and text of elements whose class/id mentions 'price'."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.json_ld_blocks: list[str] = []
        self.meta: dict[str, str] = {}
        self.microdata: dict[str, str] = {}
        self.title = ""
        self.h1 = ""
        self.images: list[str] = []
        self.price_texts: list[str] = []
        self._capture: list[tuple[str, list[str]]] = []  # (kind, chunks)
        self._in_ld_json = False
        self._ld_chunks: list[str] = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "script" and attr.get("type", "").lower() == "application/ld+json":
            self._in_ld_json = True
            self._ld_chunks = []
        elif tag == "meta":
            key = (attr.get("property") or attr.get("name") or "").lower()
            if key and attr.get("content"):
                self.meta.setdefault(key, attr["content"].strip())
        elif tag == "img":
            src = attr.get("src") or attr.get("data-src") or ""
            if src and not src.startswith("data:"):
                self.images.append(src.strip())
        if attr.get("itemprop") and attr.get("content"):
            self.microdata.setdefault(attr["itemprop"].lower(),
                                      attr["content"].strip())
        marker = f"{attr.get('class', '')} {attr.get('id', '')}".lower()
        if "price" in marker and tag not in ("meta", "link", "script"):
            self._capture.append(("price", []))
        elif tag in ("title", "h1"):
            self._capture.append((tag, []))
        elif attr.get("itemprop") and tag not in ("meta", "link"):
            self._capture.append((f"itemprop:{attr['itemprop'].lower()}", []))

    def handle_data(self, data):
        if self._in_ld_json:
            self._ld_chunks.append(data)
        for _kind, chunks in self._capture:
            chunks.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._in_ld_json:
            self._in_ld_json = False
            self.json_ld_blocks.append("".join(self._ld_chunks))
            return
        if not self._capture:
            return
        # Close the innermost capture when its tag (or any block tag for
        # price/itemprop captures) ends. Simple and good enough for
        # well-formed product pages; JSON-LD/meta carry most real data.
        kind, chunks = self._capture[-1]
        text = clean_text("".join(chunks))
        if kind == tag or (kind in ("price",) or kind.startswith("itemprop:")) \
                and tag in ("span", "div", "p", "td", "li", "strong", "b",
                            "h1", "h2", "h3", "a", "data"):
            self._capture.pop()
            if not text:
                return
            if kind == "title" and not self.title:
                self.title = text
            elif kind == "h1" and not self.h1:
                self.h1 = text
            elif kind == "price":
                self.price_texts.append(text)
            elif kind.startswith("itemprop:"):
                self.microdata.setdefault(kind.split(":", 1)[1], text)


def _iter_json_ld_products(blocks: list[str]):
    """Yield every dict that looks like a schema.org Product."""
    def walk(node):
        if isinstance(node, dict):
            node_type = node.get("@type", "")
            types = node_type if isinstance(node_type, list) else [node_type]
            if any(str(t).lower() == "product" for t in types):
                yield node
            for value in node.values():
                yield from walk(value)
        elif isinstance(node, list):
            for item in node:
                yield from walk(item)

    for block in blocks:
        try:
            data = json.loads(block)
        except (json.JSONDecodeError, ValueError):
            continue  # broken JSON-LD on the page: skip, never guess
        yield from walk(data)


def _first_offer(product: dict) -> dict:
    offers = product.get("offers")
    if isinstance(offers, list):
        offers = next((o for o in offers if isinstance(o, dict)), {})
    return offers if isinstance(offers, dict) else {}


def _image_list(value) -> list[str]:
    urls: list[str] = []
    if isinstance(value, str):
        urls.append(value)
    elif isinstance(value, dict):
        if value.get("url"):
            urls.append(str(value["url"]))
    elif isinstance(value, list):
        for item in value:
            urls.extend(_image_list(item))
    return urls


def extract_product(html_text: str, source_url: str = "") -> dict:
    """Extract one product record from HTML. Missing fields stay ''."""
    parser = ProductHTMLParser()
    parser.feed(html_text)
    parser.close()

    record = {field: "" for field in CSV_FIELDS}
    record["source_url"] = source_url
    methods: list[str] = []

    # 1. JSON-LD Product schema.
    for product in _iter_json_ld_products(parser.json_ld_blocks):
        offer = _first_offer(product)
        brand = product.get("brand")
        if isinstance(brand, dict):
            brand = brand.get("name", "")
        candidates = {
            "title": clean_text(product.get("name")),
            "description": clean_text(product.get("description")),
            "sku": clean_text(product.get("sku") or product.get("mpn")
                              or product.get("gtin13") or product.get("gtin")),
            "brand": clean_text(brand),
            "price": normalise_price(
                offer.get("price", offer.get("lowPrice"))),
            "currency": normalise_currency(offer.get("priceCurrency")),
            "availability": normalise_availability(offer.get("availability")),
        }
        images = _image_list(product.get("image"))
        filled = False
        for key, value in candidates.items():
            if value and not record[key]:
                record[key] = value
                filled = True
        if images:
            record["_images"] = images
            filled = True
        if filled and "json-ld" not in methods:
            methods.append("json-ld")
        if record["title"] and record["price"]:
            break  # first complete product wins; don't merge two products

    # 2. Open Graph / product meta tags.
    meta_map = {
        "title": ("og:title", "twitter:title"),
        "description": ("og:description", "description", "twitter:description"),
        "price": ("product:price:amount", "og:price:amount"),
        "currency": ("product:price:currency", "og:price:currency"),
        "availability": ("product:availability", "og:availability"),
    }
    for field, keys in meta_map.items():
        if record[field]:
            continue
        for key in keys:
            if parser.meta.get(key):
                value = parser.meta[key]
                if field == "price":
                    value = normalise_price(value)
                elif field == "currency":
                    value = normalise_currency(value)
                elif field == "availability":
                    value = normalise_availability(value)
                else:
                    value = clean_text(value)
                if value:
                    record[field] = value
                    if "meta" not in methods:
                        methods.append("meta")
                    break

    # 3. Microdata.
    micro_map = {"title": "name", "description": "description",
                 "sku": "sku", "brand": "brand",
                 "currency": "pricecurrency", "availability": "availability"}
    for field, prop in micro_map.items():
        if not record[field] and parser.microdata.get(prop):
            value = clean_text(parser.microdata[prop])
            if field == "currency":
                value = normalise_currency(value)
            elif field == "availability":
                value = normalise_availability(value)
            if value:
                record[field] = value
                if "microdata" not in methods:
                    methods.append("microdata")
    if not record["price"] and parser.microdata.get("price"):
        price = normalise_price(parser.microdata["price"])
        if price:
            record["price"] = price
            if "microdata" not in methods:
                methods.append("microdata")

    # 4. Plain HTML fallbacks.
    if not record["title"] and (parser.h1 or parser.title):
        record["title"] = parser.h1 or parser.title
        methods.append("html")
    if not record["price"]:
        for text in parser.price_texts:
            price = normalise_price(text)
            if price:
                record["price"] = price
                if "html" not in methods:
                    methods.append("html")
                break

    # Images: JSON-LD first, then og:image, then <img> tags. De-duplicated,
    # relative URLs resolved against the source URL when known.
    raw_images: list[str] = list(record.pop("_images", []))
    if parser.meta.get("og:image"):
        raw_images.append(parser.meta["og:image"])
    raw_images.extend(parser.images)
    seen: set[str] = set()
    images: list[str] = []
    for src in raw_images:
        src = src.strip()
        if not src or src.startswith("data:"):
            continue
        absolute = urllib.parse.urljoin(source_url, src) if source_url else src
        if absolute not in seen:
            seen.add(absolute)
            images.append(absolute)
        if len(images) >= MAX_IMAGES:
            break

    record["description"] = record["description"][:MAX_DESCRIPTION_CHARS]
    record["image_urls"] = " | ".join(images)
    record["image_count"] = str(len(images))
    record["extracted_at_utc"] = datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    record["extraction_method"] = "+".join(methods) if methods else "none"
    return record


# --------------------------------------------------------------------------
# robots.txt (RFC 9309 behaviour, no bypass)
# --------------------------------------------------------------------------

def parse_robots(robots_text: str, url: str, user_agent: str):
    """Return (allowed: bool, crawl_delay: float|None) for a URL."""
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(robots_text.splitlines())
    allowed = parser.can_fetch(user_agent, url)
    delay = parser.crawl_delay(user_agent)
    return allowed, (float(delay) if delay is not None else None)


def check_robots(url: str, user_agent: str, timeout: float):
    """Fetch and apply robots.txt for a URL's origin.

    404/410 (no robots.txt) means crawling is allowed. 5xx means the
    site is having trouble: per RFC 9309, treat as fully disallowed
    rather than piling on. Network errors are treated the same way —
    when in doubt, do not scrape.
    Returns (allowed, crawl_delay, note).
    """
    parts = urllib.parse.urlsplit(url)
    robots_url = urllib.parse.urlunsplit(
        (parts.scheme, parts.netloc, "/robots.txt", "", ""))
    request = urllib.request.Request(
        robots_url, headers={"User-Agent": user_agent})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        if exc.code in (404, 410):
            return True, None, "no robots.txt (404/410); allowed"
        if 500 <= exc.code < 600:
            return False, None, f"robots.txt returned {exc.code}; not scraping"
        return False, None, f"robots.txt returned {exc.code}; not scraping"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return False, None, f"could not fetch robots.txt ({exc}); not scraping"
    allowed, delay = parse_robots(text, url, user_agent)
    note = "allowed by robots.txt" if allowed else "disallowed by robots.txt"
    return allowed, delay, note


def fetch_url(url: str, user_agent: str, timeout: float) -> str:
    request = urllib.request.Request(url, headers={
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml",
    })
    with urllib.request.urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def records_to_csv(records: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS,
                            extrasaction="ignore")
    writer.writeheader()
    for record in records:
        writer.writerow(record)
    return buffer.getvalue()


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract product data from a page URL or local HTML "
                    "file into fixed-column CSV. Respects robots.txt.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--url", help="single product page URL")
    source.add_argument("--urls-file",
                        help="text file with one product page URL per line")
    source.add_argument("--file", help="local HTML file (no network, "
                                       "no robots check needed)")
    parser.add_argument("--source-url", default="",
                        help="with --file: the page's original URL, used "
                             "as source_url and to resolve relative images")
    parser.add_argument("--out", help="output file (default: stdout)")
    parser.add_argument("--format", choices=["csv", "json"], default="csv",
                        help="output format (default: csv)")
    parser.add_argument("--delay", type=float, default=1.0,
                        help="seconds to wait between URL requests "
                             "(default: 1.0; robots Crawl-delay wins if larger)")
    parser.add_argument("--timeout", type=float, default=20.0,
                        help="per-request timeout in seconds (default: 20)")
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT,
                        help="honest User-Agent identifying you/your org")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.delay < 0:
        print("error: --delay must not be negative", file=sys.stderr)
        return 2

    records: list[dict] = []

    if args.file:
        path = Path(args.file)
        if not path.exists():
            print(f"error: file not found: {path}", file=sys.stderr)
            return 2
        html_text = path.read_text(encoding="utf-8", errors="replace")
        records.append(extract_product(html_text, args.source_url))
    else:
        if args.url:
            urls = [args.url]
        else:
            urls_path = Path(args.urls_file)
            if not urls_path.exists():
                print(f"error: file not found: {urls_path}", file=sys.stderr)
                return 2
            urls = [line.strip() for line in
                    urls_path.read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.strip().startswith("#")]
        for index, url in enumerate(urls):
            if not re.match(r"^https?://", url, re.IGNORECASE):
                print(f"skipping non-http(s) URL: {url}", file=sys.stderr)
                continue
            allowed, crawl_delay, note = check_robots(
                url, args.user_agent, args.timeout)
            if not allowed:
                print(f"skipping {url}: {note}", file=sys.stderr)
                continue
            if index > 0:
                wait = max(args.delay, crawl_delay or 0)
                if wait > 0:
                    time.sleep(wait)
            try:
                html_text = fetch_url(url, args.user_agent, args.timeout)
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                print(f"skipping {url}: fetch failed ({exc})",
                      file=sys.stderr)
                continue
            records.append(extract_product(html_text, url))

    output = (records_to_csv(records) if args.format == "csv"
              else json.dumps(records, indent=2) + "\n")
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        print(f"wrote {len(records)} record(s) to {args.out}",
              file=sys.stderr)
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

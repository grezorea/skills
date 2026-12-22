# Product Data Scraper

A public AI-agent skill by **Grezorea** that extracts product data —
title, price, currency, availability, SKU, brand, description, image
URLs — from a product page URL or a saved HTML file into fixed-column
CSV/JSON.

- Python 3.10+ standard library only (`html.parser`, `urllib`).
- Extraction priority: JSON-LD `Product` schema → Open Graph/product
  meta tags → microdata → plain HTML fallbacks.
- **robots.txt is obeyed** (no bypass flag), `Crawl-delay` is honoured,
  requests are rate-limited with `--delay`, and the User-Agent honestly
  identifies the tool.
- Fields the page does not provide stay **blank** — nothing is guessed
  or invented. Every row carries its `source_url` and timestamp.

## Quick start

```bash
cd product-data-scraper

# Offline demo on the bundled sample page (no network)
python3 scripts/scrape.py --file examples/sample-product.html \
    --source-url https://example.com/products/sample

# One live product page (robots.txt checked first)
python3 scripts/scrape.py --url https://example.com/products/widget \
    --user-agent "YourOrg ProductDataScraper/1.0 (contact: you@example.com)"

# A batch, politely, into CSV
python3 scripts/scrape.py --urls-file urls.txt --out products.csv --delay 2
```

Output columns (fixed): `source_url, title, price, currency,
availability, sku, brand, description, image_urls, image_count,
extracted_at_utc, extraction_method`. Use `--format json` for JSON.

## Notes

- JavaScript-rendered or login-walled pages will return blanks by
  design; use an official API/feed or a saved HTML file instead of
  working around access controls.
- See [`references/extraction-notes.md`](references/extraction-notes.md)
  for extraction priority, normalisation rules and limitations, and
  [`SKILL.md`](SKILL.md) for agent workflow and guardrails.

## Tests

```bash
python3 -m unittest discover -s tests -v   # 24 tests, local fixtures, no network
```

## License

Non-commercial use and distribution with attribution to Grezorea;
selling is not permitted. See [`LICENSE.md`](LICENSE.md).

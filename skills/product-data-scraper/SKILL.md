---
name: product-data-scraper
description: Use when the user needs product data (title, price, currency, availability, SKU, brand, description, image URLs) extracted from a product page URL or a saved HTML file into fixed-column CSV/JSON, for example for a catalogue, price check or dropshipping research. Respects robots.txt and rate limits. Do not use to bypass logins, paywalls, bot checks or site terms, and never fill missing fields with guesses.
license: Non-commercial use and distribution with attribution to Grezorea; selling is not permitted. See LICENSE.md.
---

# Product Data Scraper

Extract structured product data from a product page using only the Python
standard library. Extraction priority: JSON-LD `Product` schema first, then
Open Graph/product meta tags, then microdata, then plain HTML fallbacks
(`<title>`, first `<h1>`, price-class text). Output is fixed-column CSV
(or JSON). Fields the page does not provide stay **blank** — never invented.

## When to use

- Building or updating a product catalogue from supplier/brand pages.
- Checking a product's listed price/availability on a public page.
- Researching products (e.g. dropshipping) where each row needs a source link.
- Parsing a saved HTML file offline (`--file`), e.g. a page the user saved.

## Workflow

1. **Confirm scope with the user:** which sites/URLs, how many, and what
   the data is for. Prefer an official API, feed or the site owner's
   permission for anything large or recurring.
2. **Test on one URL first** and eyeball the row against the real page:
   `python3 scripts/scrape.py --url https://example.com/products/widget`
3. **Check the blanks.** Empty price/currency usually means the page is
   JavaScript-rendered, login-walled, or simply does not publish that
   field. Report that honestly; do not work around access controls.
4. **Batch politely** with a URL list and a sensible delay:
   `python3 scripts/scrape.py --urls-file urls.txt --out products.csv --delay 2`
   Set an honest `--user-agent` identifying the user/organisation with a
   real contact. Robots.txt is checked before every URL; a robots
   `Crawl-delay` larger than `--delay` automatically wins.
5. **Review before use:** spot-check rows, keep `source_url` with every
   record, and note `extraction_method` so downstream users know how
   each row was obtained.

## Output columns (fixed)

`source_url, title, price, currency, availability, sku, brand,
description, image_urls, image_count, extracted_at_utc, extraction_method`

- `price` is a plain decimal string (`1299.00`); ranges and junk stay blank.
- `currency` is a 3-letter code only when the page states it.
- `availability` is normalised (`in_stock`, `out_of_stock`, `pre_order`, …).
- `image_urls` are absolute, de-duplicated, joined with ` | ` (max 20).

## Human-touch guidance

- Always show the user a small sample (first rows + counts + how many
  blanks per field) before a big run, so format problems surface early.
- If a site blocks scraping in robots.txt, say so plainly and offer the
  legitimate alternatives: official API/feed, sitemap product data the
  site publishes, or asking the owner for a data export.
- Prices change; tell the user the extraction timestamp is in every row
  and stale prices should be re-checked before quoting a client.

## Guardrails

- **robots.txt is obeyed, always.** There is deliberately no bypass flag.
  404 robots.txt = allowed; 5xx or unreachable robots.txt = do not scrape.
- **No circumventing** logins, paywalls, CAPTCHAs/bot checks, or site
  terms. If a page needs those, stop and report.
- **Rate-limit:** keep `--delay` at 1s or more for real sites; larger for
  small sites. One honest User-Agent; never spoof a browser to evade rules.
- **Never invent data.** Blank means the page did not provide it. Do not
  infer currency from a symbol alone into the currency column, guess a
  price from a range, or copy a competitor's values into empty cells.
- **Public data only:** product pages intended for the public. Do not
  scrape personal data, private accounts, or non-public endpoints.
- Respect copyright in descriptions/images: extracting for internal
  catalogue/research use is different from republishing a retailer's
  copy and photos as your own. Flag this when the user plans to publish.
- Keep volume proportionate; for thousands of products/day, get the
  site owner's permission or a feed instead of hammering pages.

## References

- `references/extraction-notes.md` — extraction priority, robots behaviour,
  column definitions, known limitations.
- `examples/sample-product.html` — offline demo page.
- `tests/test_scrape.py` — local fixtures only, no network:
  `python3 -m unittest discover -s tests -v`.

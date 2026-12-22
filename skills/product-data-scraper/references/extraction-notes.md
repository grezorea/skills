# Product Data Scraper — Extraction Notes

## Extraction priority

For each field, the first source that provides a usable value wins:

1. **JSON-LD `Product` schema** (`application/ld+json`), including
   `@graph` wrappers, product lists, `offers` as dict or list,
   `AggregateOffer.lowPrice`, brand as string or `{"name": ...}`,
   image as string/list/`{"url": ...}`, SKU falling back to
   `mpn`/`gtin13`/`gtin`. Broken JSON-LD blocks are skipped, not fatal.
   The first product with both title and price wins; two different
   products on one page are never merged into one row.
2. **Open Graph / product meta tags**: `og:title`, `og:description`,
   `og:image`, `product:price:amount`, `product:price:currency`,
   `product:availability` (plus `twitter:` fallbacks).
3. **Microdata**: `itemprop` name/description/sku/brand/price/
   priceCurrency/availability (from `content` attribute or element text).
4. **Plain HTML**: first `<h1>` (else `<title>`), and the first numeric
   text inside an element whose class/id contains `price`.

`extraction_method` records which sources contributed
(e.g. `json-ld`, `meta`, `json-ld+html`, `none`).

## Normalisation — and what stays blank

- **Price**: `"$1,299.00"` → `1299.00`; `"1.299,00"` → `1299.00`;
  `49.9` → `49.90`. A range (`10 - 20`) or non-numeric text → blank,
  because picking an end of the range would be inventing data.
- **Currency**: only a stated 3-letter code (`USD`, `EUR`, …). A `$`
  symbol alone does not fill the currency column.
- **Availability**: schema.org values normalised —
  `InStock` → `in_stock`, `OutOfStock`/`SoldOut` → `out_of_stock`,
  `PreOrder` → `pre_order`, `BackOrder` → `back_order`, etc.
- **Description**: tags stripped, entities unescaped, whitespace
  collapsed, capped at 2000 characters.
- **Images**: JSON-LD, then `og:image`, then `<img src>`/`data-src`;
  `data:` URIs skipped, duplicates removed, relative URLs resolved
  against the source URL, capped at 20, joined with ` | `.
- Anything the page does not provide is an empty cell. Blank is data:
  it means "not published here", and a human decides what to do next.

## robots.txt behaviour

- Fetched from the URL's origin before every scrape and applied with
  `urllib.robotparser`. There is no flag to bypass it.
- `404`/`410` (no robots.txt) → allowed, per RFC 9309.
- `5xx`, other HTTP errors, or an unreachable robots.txt → **do not
  scrape** that URL; it is reported on stderr and skipped.
- A robots `Crawl-delay` larger than `--delay` wins automatically.
- Rules matching the tool's User-Agent product token are honoured
  (e.g. `User-agent: ProductDataScraper` / `Disallow: /` blocks it).

## Politeness defaults

- `--delay 1.0` seconds between URL requests (raise it for small sites).
- Honest default User-Agent identifying the tool; set `--user-agent`
  with your organisation and a real contact address for real runs.
- `--timeout 20` seconds per request. Failures skip that URL with a
  stderr note; the batch continues.

## Known limitations (by design)

- **JavaScript-rendered pages**: if price/title only appear after JS
  runs, extraction returns blanks. Use the site's official API/feed or
  a saved HTML file (`--file`) instead of evading controls.
- **Login/paywall/bot-check pages**: not circumvented, ever.
- **Variant pricing**: only the first offer is read; per-variant prices
  need the site's structured data or API.
- **Currency conversion, tax, shipping**: not calculated — the listed
  price is reported as published, with its source URL and timestamp.
- One product per page is assumed; category/listing pages will yield
  at most one (possibly incomplete) row.

## Offline mode

`--file page.html --source-url https://example.com/p/1` parses a saved
page with no network and no robots check (you already have the file).
`--source-url` is recorded and used to resolve relative image URLs.
All tests use this mode with local fixtures — no network in tests.

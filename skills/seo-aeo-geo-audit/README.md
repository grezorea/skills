# seo-aeo-geo-audit

Audit a URL or local HTML file for SEO, AEO and GEO readiness.
Explainable 0–100 scores, Markdown + JSON report. Python 3 standard
library only — nothing to install.

## Commands

```bash
# Live URL (also checks /robots.txt and /llms.txt on the same origin)
python3 scripts/audit.py https://example.com/services/

# Save both report formats
python3 scripts/audit.py https://example.com/ --format both --out-md report.md --out-json report.json

# Local file, with local site files
python3 scripts/audit.py ./page.html --robots ./robots.txt --llms ./llms.txt

# URL without site-file checks
python3 scripts/audit.py https://example.com/ --no-site-files

# Tests
python3 -m unittest discover -s tests -v
```

## Sample output (real run on a short example page)

```markdown
# SEO / AEO / GEO Audit — page.html

**Overall: 40/100** · SEO 65 · AEO 41 · GEO 15

- Title: Example Services Page for Growing Small Companies
- Words: 16 (**thin content**)
- Links: 1 internal, 0 external
- Schema types: none (0 valid JSON-LD block(s))
- robots.txt: not checked · llms.txt: not checked

## SEO — 65/100

| Check | Points | Status | Detail |
|---|---|---|---|
| Title present, 30-60 chars | 12/12 | pass | 49 chars |
| Word count (600+ full, 300+ partial) | 0/16 | fail | 16 words — thin content |
| Canonical URL | 0/6 | fail | missing |
| Valid JSON-LD schema | 0/8 | fail | 0 valid block(s), types: none |
| HTTPS | 0/0 | skipped | skipped (local file) |
```

The full report adds AEO and GEO tables plus a "Fix first" list.
JSON output carries the same data (`scores`, `checks`, `headings`,
`schema_types`, …) for dashboards or CI.

## Notes

- Scores are triage heuristics, not ranking predictions.
- Checks that cannot run are **skipped**, never silently failed.
- Only audit sites you own or have permission to review.

## License

Non-commercial use and distribution only — do not sell this skill or
work derived from it. Attribution required: **Grezorea**.

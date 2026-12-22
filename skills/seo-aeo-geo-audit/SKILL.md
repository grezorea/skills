---
name: seo-aeo-geo-audit
description: Audit a URL or local HTML file for SEO, AEO (answer-engine) and GEO (generative-engine) readiness with explainable 0-100 scores and a Markdown+JSON fix list. Use when the user asks to audit/check/review a page or website for SEO, AEO, GEO, AI-search visibility, schema/JSON-LD, thin content, meta tags, headings, internal links, robots.txt or llms.txt — or before publishing/rewriting a page.
---

# SEO / AEO / GEO Audit

## Workflow

1. **Confirm the target.** One URL or one local `.html` file per run. For a whole site, audit the homepage plus the 3–5 money pages (services/pricing) and one blog post — do not claim a full-site audit from one page.
2. **Run the audit** (Python 3, standard library only, nothing to install):
   ```bash
   python3 scripts/audit.py https://example.com/services/ --format both --out-md report.md --out-json report.json
   python3 scripts/audit.py ./page.html --robots ./robots.txt --llms ./llms.txt
   ```
   URL mode also fetches `/robots.txt` and `/llms.txt` from the same origin (`--no-site-files` skips that). Local-file mode marks HTTPS/site-file checks **skipped**, never failed.
3. **Read the report like an editor, not a score-chaser.** The three scores (SEO / AEO / GEO) are earned/possible points per named check — every deduction shows its reason. Open the page yourself and check the top "Fix first" items against what a human visitor actually sees.
4. **Prioritise fixes by impact:** missing/duplicate H1, thin content, missing meta description, no schema, blocked AI crawlers, and no direct-answer opening paragraph outrank cosmetic length tweaks.
5. **Report honestly:** give the three scores, the top 5 fixes with the exact evidence (title length, word count, schema types found), what was skipped and why, and the next step. Never present the score as a ranking or traffic prediction.
6. **After fixes, re-run** the same command and show before/after scores plus what changed.

## What it checks

- **SEO:** title/meta description presence + length, single H1, heading structure, word count / thin content (<300 words), internal vs external links, image alt coverage, canonical, viewport, `lang`, valid JSON-LD, HTTPS, robots.txt.
- **AEO:** question-style headings, FAQPage schema / FAQ section, direct-answer opening paragraph (30–80 words), lists/tables, heading hierarchy, intent-answering meta description, schema types, llms.txt.
- **GEO:** entity schema (Organization/Person/Product/…), about/contact/author links, external citations, concrete statistics, freshness signal, Open Graph tags, llms.txt, AI crawlers (GPTBot, ClaudeBot, PerplexityBot, …) not fully blocked in robots.txt.

Scoring details and the reasoning behind each check: [references/scoring-guide.md](references/scoring-guide.md).

## Human touch

- A page can score 90+ and still read like a robot wrote it. Read the copy aloud; if a person would not say it to a customer, rewrite it before touching tags.
- Statistics, reviews, ratings, client names and results in schema or copy must be **real and verifiable**. Never add aggregateRating/review schema, numbers, or claims that are not true for that business.
- Write the direct-answer paragraph for the visitor's actual question, in plain language — not keyword-stuffed for an algorithm.
- Alt text describes the image for a person who cannot see it; it is not a keyword slot.
- Ask the site owner before unblocking AI crawlers in robots.txt — some owners block them on purpose. Report the finding; the choice is theirs.

## Guardrails

- Only audit sites/files the user owns or has permission to review. One polite fetch per page plus robots.txt/llms.txt; do not crawl aggressively or bypass access controls, paywalls or bot protection.
- No invented facts: if a check could not run, it is reported as skipped/not checked. Do not fabricate schema values, addresses, ratings or dates to raise a score.
- The score is a triage heuristic. Say so in every report. Do not promise rankings, traffic or AI citations.
- No secrets in reports: strip query strings that may contain tokens before sharing a URL report.

## License

Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea**.

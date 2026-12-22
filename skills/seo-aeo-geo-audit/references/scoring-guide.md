# Scoring Guide — SEO / AEO / GEO Audit

Each area scores 0–100 as `earned points / possible points`. Checks that
cannot run (HTTPS on a local file, robots.txt not supplied) are **skipped**
and removed from the denominator, so a local audit is never punished for
things it cannot know.

## Why these checks

- **SEO** covers the basics a search engine needs to index and rank a page:
  a descriptive title (30–60 chars) and meta description (120–160), one H1,
  a real heading outline, enough substance to not be thin (<300 words is
  flagged; 600+ earns full points), internal links that show site structure,
  alt text, canonical, viewport, language, valid JSON-LD, HTTPS, robots.txt.
- **AEO** (answer-engine optimisation) covers how easily an assistant can
  lift a direct answer: question-shaped H2s, FAQ structure, an opening
  paragraph that answers in 30–80 words before going deep, scannable
  lists/tables, and an llms.txt that points AI tools at the right pages.
- **GEO** (generative-engine optimisation) covers citability and trust:
  entity schema saying *who* this is, about/contact/author pages, outbound
  citations to sources, concrete statistics instead of adjectives, a
  freshness signal, Open Graph identity, llms.txt, and robots.txt rules
  that do not fully block AI crawlers (GPTBot, ClaudeBot, PerplexityBot,
  Google-Extended, CCBot, anthropic-ai).

## Reading a score

| Score | Reading |
|---|---|
| 85–100 | Structurally sound. Spend effort on content quality and proof. |
| 65–84 | Solid base with specific gaps — work the "Fix first" list. |
| 40–64 | Indexable but weak for AI answers; fix H1/meta/schema/thin content first. |
| 0–39 | Foundations missing. Fix title, H1, meta, content depth before anything else. |

## Limits (say these out loud)

- Heuristic, single-page, no rendering: JavaScript-injected content, Core
  Web Vitals, backlinks, and competitor comparison are out of scope.
- Word count and statistic detection are pattern-based; verify by reading.
- A high score never guarantees ranking, traffic, or AI citation.

## llms.txt in one paragraph

`llms.txt` is a plain-text/Markdown file at the site root that summarises
the site and links its most important pages, so AI tools can understand it
without crawling everything. Keep it short, factual, and in sync with the
real pages. It is a proposal, not a ranking factor — present it that way.

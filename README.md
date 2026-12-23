# Grezorea Skills — Official

Advanced AI agent skills by **Grezorea** — not text-only prompts. Every
skill ships with working code (Python, standard library first), references,
examples and tests, so an AI agent can actually do the work, not just talk
about it. Built with a human touch: clear workflows, honest guardrails, and
output a person can review and trust.

## What this category is for

Grezorea-authored, Grezorea-reviewed official skills for real business roles: SEO/AEO/GEO, marketing, sales/CRM, operations, data, e-commerce, support, documents, finance/admin and HR/people. This is the flagship, highest-trust collection — every skill here is written or fully reworked by Grezorea, ships with working code, references, examples and offline tests, and carries the Grezorea non-commercial licence.

**Who it is for:** Businesses and AI-agent builders who want a skill they can trust in production work without auditing a stranger's code first.

Official skills are never copied wholesale from third parties. If an official skill was inspired by public work, that inspiration is credited in the skill's README and the implementation is Grezorea's own.

## Skills index

| Skill | What it is for | Code | Provenance | Licence |
|---|---|---|---|---|
| [seo-aeo-geo-audit](skills/seo-aeo-geo-audit/) | Audit a website/page for SEO, AEO (answer engines) and GEO (generative engines) with explainable 0–100 scores | `scripts/audit.py` | Grezorea | Grezorea non-commercial |
| [keyword-research](skills/keyword-research/) | Expand seed keywords into intent-labelled clusters with target-page suggestions; never invents search volume | `scripts/keywords.py` | Grezorea | Grezorea non-commercial |
| [lead-qualification](skills/lead-qualification/) | Score and rank B2B leads from CSV (fit, decision-maker, inbox quality), dedupe, respect opt-outs; never guesses emails, never sends | `scripts/qualify.py` | Grezorea | Grezorea non-commercial |
| [invoice-generator](skills/invoice-generator/) | Generate clean invoice/quotation documents from JSON with number management and proper file naming | `scripts/invoice.py` | Grezorea | Grezorea non-commercial |
| [product-data-scraper](skills/product-data-scraper/) | Extract structured product data (title, price, availability) respecting robots.txt; blank fields stay blank, never invented | `scripts/scrape.py` | Grezorea | Grezorea non-commercial |

More skills are added continuously, quality gate first
(see [CONTRIBUTING.md](CONTRIBUTING.md)).

## How to use in an AI agent

1. Copy a skill folder into your agent's skills directory (Claude Skills
   compatible layout: `SKILL.md` + `scripts/` + `references/`). The same
   layout works with other agents that read a `SKILL.md` instruction file.
2. The agent reads the `SKILL.md` frontmatter to decide when the skill
   applies, then follows the workflow and runs the bundled scripts.
3. Or run any script directly:
   `python3 skills/<name>/scripts/<tool>.py --help`
4. Before first use, read the skill's guardrails and licence/provenance
   line. Skills that touch other people stop for your approval first —
   that pause is part of the skill, not a bug.

## Licence

Grezorea-authored skills: **non-commercial use and distribution only** —
use them in AI agents and distribute them free with attribution to
Grezorea; do **not sell** them in any form. Imported/community skills keep
their **original licence and attribution**, which always govern that skill.
See [LICENSE.md](LICENSE.md) — read it before redistributing anything.

## The Grezorea skills family

| Repository | Category |
|---|---|
| [grezorea/skills](https://github.com/grezorea/skills) | Official — Grezorea-authored business-role skills |
| [grezorea/skills-community](https://github.com/grezorea/skills-community) | Community — contributed/curated, original licence + attribution kept |
| [grezorea/skills-developers](https://github.com/grezorea/skills-developers) | Developers — coding, testing, DevOps, API workflows |
| [grezorea/skills-apps](https://github.com/grezorea/skills-apps) | Apps — platform-use skills, one app + one job |
| [grezorea/skills-interactions](https://github.com/grezorea/skills-interactions) | Interactions — browser/screen, handoff, approval, multi-agent |

## About Grezorea

Grezorea implements AI across an organisation's systems and workflows so
work moves at the speed of thought — efficiently and at low cost.
https://grezorea.com · hello@grezorea.com

Skill by Grezorea — https://grezorea.com


## Bulk wave 1 — 2026-12-22 (50 skills; depth-gate deepening in progress)

Domain-specific skills (25 business domains x 10 task algorithms across the family), Depth audit 2026-12-22: these shipped shallow (6 files, ~177 lines) and do NOT count as verified until deepened to the depth gate (8+ files, 300+ lines, domain pack + engine modules, normal/edge examples, edge/invalid tests). Deepened and depth-gate verified: 2026-12-22 night accounting-firm-* + ecommerce-store-* (20, 140 tests); 2026-12-23 dental-clinic-*, real-estate-agency-* and software-agency-* (30, 11 files, 650-696 lines each, 210 tests passing). Remaining shallow in this repo: none of the bulk wave — all 50 bulk skills in grezorea/skills are now depth-gate verified. Shallow backlog remains in the other four repos. Full list: `accounting-firm-audit`, `accounting-firm-calculator`, `accounting-firm-classifier`, `accounting-firm-comparator`, `accounting-firm-extractor`, `accounting-firm-planner`, `accounting-firm-scorer`, `accounting-firm-sequencer`, `accounting-firm-summariser`, `accounting-firm-validator`, `dental-clinic-audit`, `dental-clinic-calculator`, `dental-clinic-classifier`, `dental-clinic-comparator`, `dental-clinic-extractor`, `dental-clinic-planner`, `dental-clinic-scorer`, `dental-clinic-sequencer`, `dental-clinic-summariser`, `dental-clinic-validator`, `ecommerce-store-audit`, `ecommerce-store-calculator`, `ecommerce-store-classifier`, `ecommerce-store-comparator`, `ecommerce-store-extractor`, `ecommerce-store-planner`, `ecommerce-store-scorer`, `ecommerce-store-sequencer`, `ecommerce-store-summariser`, `ecommerce-store-validator`, `real-estate-agency-audit`, `real-estate-agency-calculator`, `real-estate-agency-classifier`, `real-estate-agency-comparator`, `real-estate-agency-extractor`, `real-estate-agency-planner`, `real-estate-agency-scorer`, `real-estate-agency-sequencer`, `real-estate-agency-summariser`, `real-estate-agency-validator`, `seo-aeo-geo-audit`, `software-agency-audit`, `software-agency-calculator`, `software-agency-classifier`, `software-agency-comparator`, `software-agency-extractor`, `software-agency-planner`, `software-agency-scorer`, `software-agency-sequencer`, `software-agency-summariser`, `software-agency-validator`

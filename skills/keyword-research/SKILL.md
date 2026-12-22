---
name: keyword-research
description: Expand seed keywords into clustered, intent-labelled keyword lists with target-page suggestions, exported as CSV and Markdown. Use when the user asks for keyword research, keyword ideas/lists, SEO content planning, blog topic ideas from a seed term, search intent mapping, or which page a keyword should target. Works fully offline; autocomplete expansion is opt-in.
---

# Keyword Research

## Workflow

1. **Get real seeds.** Ask what the business actually sells and to whom. 2–5 seed phrases ("ai automation", "lead generation services") beat one vague word. Never seed with services the business does not offer.
2. **Expand offline** (Python 3, standard library only):
   ```bash
   python3 scripts/keywords.py "ai automation" "lead generation" --out-csv keywords.csv --out-md keywords.md
   python3 scripts/keywords.py --seeds-file seeds.txt --limit 300
   python3 scripts/keywords.py "ai automation" --modes questions,longtail   # narrower expansion
   ```
   Expansion combines modifiers (best, services, cost, near me, for small business…), question forms (what is…, how much does… cost, …vs manual process) and long-tail patterns. `--autocomplete` additionally queries a public suggest endpoint — only use it when the user is fine with a network call, and label those rows (source = `autocomplete`).
3. **Review like a human.** Delete anything the business cannot honestly serve or write about. Check intent labels (transactional / commercial / informational) against how a real buyer would search.
4. **Add measured data before prioritising.** Every row ships with `search_volume = not measured` and a difficulty **heuristic**. If the user has Search Console, Ads, or a paid keyword tool, merge those real numbers in and say which source and date they came from.
5. **Assign one primary keyword per target page** using the suggested target page column: transactional/commercial → service or pricing page, informational → blog/guide. Supporting keywords in the same cluster become H2 sections and FAQ questions, not separate thin pages.
6. **Deliver** the CSV + Markdown, the cluster summary, and the shortlist you recommend — with the reason for each pick (intent fit, page exists or needs creating, difficulty heuristic).

## Output columns

`keyword, seed, source, intent, difficulty_estimate, difficulty_score_heuristic, search_volume, cluster, suggested_target_page, local`

Intent rules, difficulty heuristic and clustering logic: [references/method.md](references/method.md).

## Human touch

- Keywords are people with a problem, not strings. Read the question list and answer the ones customers actually ask on calls.
- Prefer one genuinely useful guide that covers a cluster over ten thin pages chasing ten variants.
- Local modifiers ("near me", city/country) only belong if the business truly serves that area.
- Write titles and headings for the reader first; the keyword fits naturally or it does not go in.

## Guardrails

- **Never invent search volume, CPC, or difficulty numbers** — in the CSV, in chat, or in a client report. Unmeasured stays "not measured"; estimates stay labelled "heuristic".
- Do not promise rankings or traffic from a keyword list.
- No competitor-brand keyword stuffing, doorway pages, or keyword lists built to mislead. White-hat only.
- Autocomplete is opt-in network access; the default run is fully offline and sends nothing anywhere.

## License

Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea**.

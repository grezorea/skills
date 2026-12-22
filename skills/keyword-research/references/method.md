# Method — Keyword Research

## Expansion

Each seed expands three ways (select with `--modes`):

- **Modifiers** — commercial and qualifier patterns: best/top/affordable/
  professional/custom/automated + seed; seed + services/company/agency/
  consultant/solutions/software/tools/checklist/guide/examples/template/
  cost/pricing/near me/online/for small business/for startups/for agencies/
  for ecommerce/in <country>.
- **Questions** — what is…, how does… work, how to choose…, why use…,
  how much does… cost, benefits, getting started, is it worth it,
  …vs manual process, common mistakes. These double as FAQ/H2 material.
- **Long-tail** — beginner/step-by-step/checklist/examples phrasings that
  usually face less competition and match a specific reader.

Optional `--autocomplete` adds live suggest-endpoint completions
(source column = `autocomplete`). Everything else is offline and
deterministic: same seeds in, same list out.

## Intent

| Intent | Signals | Target page |
|---|---|---|
| transactional | buy, price, pricing, cost, hire, quote, book | service / pricing page |
| commercial | best, top, vs, compare, review, agency, services, near me | service page |
| informational | what, how, why, guide, examples, checklist, mistakes | blog / guide |

## Difficulty heuristic (labelled, not measured)

Short head terms start harder (≤2 words ≈ 70), each extra word lowers the
score, commercial words (best/agency/software…) raise it, informational
and local phrasing lower it. Output is `low/medium/high (heuristic)` plus
the raw score so a human can sort. It is a triage aid only — replace it
with measured difficulty from a real tool before committing budget.

## Volume

`search_volume` is always `not measured` in generated output. There is no
honest offline way to know volume. Merge real numbers from Google Search
Console (impressions/queries you already rank for), Google Ads Keyword
Planner, or a paid tool the user already has — and record source + date.

## Clustering

Cluster = `seed / first non-seed theme token` (e.g. `ai-automation / cost`,
`ai-automation / checklist`). One cluster ≈ one page: pick the primary
keyword, fold the rest in as sections/FAQs. If a cluster grows past
~25 keywords in the Markdown view, it probably wants splitting by intent.

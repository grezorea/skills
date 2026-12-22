# Grezorea Skills Taxonomy & Gap Analysis

The map for the five public Grezorea skills repositories: what each
category holds, where the big public catalogues are strong or thin, and
where Grezorea deliberately positions instead of copying volume.

> Benchmark counts below are the reference figures from the planning
> brief (December 2026) and move fast. Re-verify against each source
> before quoting them publicly; do not publish a count we have not
> freshly checked.

## The five categories

| Repo | Holds | Provenance | Licence regime |
|---|---|---|---|
| `grezorea/skills` (official) | Business-role skills: SEO/AEO/GEO, marketing, sales/CRM, operations, data, e-commerce, support, documents, finance/admin, HR/people | Grezorea-authored | Grezorea non-commercial (use + distribute, no sell) |
| `grezorea/skills-community` | Contributed and curated imported skills across roles | Community / imported, named author + source | Original licence kept (MIT / Apache-2.0 / BSD / CC-BY only) |
| `grezorea/skills-developers` | Coding, review, testing, debugging, APIs, DevOps, security, docs, release | Mixed, labelled per skill | Per-skill, as above |
| `grezorea/skills-apps` | Platform-use: one named app + one named job, official API first, approval gates | Mixed, labelled per skill | Per-skill; platform ToS respected, descriptive naming only |
| `grezorea/skills-interactions` | Agent-interactions: browser/screen use, forms, files, human handoff, approval gates, multi-agent, voice/chat, error recovery | Mixed, labelled per skill | Per-skill, strictest guardrails |

Routing rule: a skill lives in the repo matching its **primary job** and
links to skills it depends on in other repos. Provenance is a label on
every skill, never implied by the folder alone.

## The landscape (reference figures)

| Catalogue | Scale (brief) | Shape | Strength | Thin spot |
|---|---|---|---|---|
| Claude official skills | ~19 | Small, curated, document/creative-leaning | Quality, format standard (`SKILL.md`) | Narrow role coverage; little business-operations depth |
| Gemini skills/gems ecosystem | 50+ | Assistant-persona and productivity leaning | Reach, Google-workspace adjacency | Workflow/code depth; regional business roles |
| Kimi skills | 140+ | Broad catalogue, fast-growing | Breadth | Consistency, tests, provenance clarity |
| ChatGPT (GPTs / actions ecosystem) | Very large, app-store shaped | Persona + action wrappers | Distribution | Many prompt-only entries; weak code/tests/guardrails |
| Composio | 2,000+ app integrations | Raw connectors/toolkits per app | App coverage breadth | Connectors are not jobs: no end-to-end workflow, approval, or business outcome layer |

Pattern: the market has **breadth** (connectors, personas, catalogues)
and a small **quality core** (official curated sets). What is scarce is
the middle: skills that finish a real job, with code, tests, evidence
and a human approval point.

## Gaps Grezorea targets

1. **Platform-use, job-shaped (→ skills-apps).** Composio-style breadth
   gives an agent 2,000 doors; it does not tell the agent how to close
   the month in the accounting app or recover an abandoned cart without
   spamming. Grezorea app skills are one app + one job + guardrails +
   evidence, not another connector list.
2. **Browser/screen interaction (→ skills-interactions).** Most
   catalogues assume an API. Real small-business work lives in web UIs
   with no API. Interaction skills for forms, uploads, verification
   steps and recovery — with confirmation before anything irreversible —
   are under-served everywhere.
3. **End-to-end workflow, not single steps (→ official).** Audit →
   brief → fix list; lead → qualify → draft → human-approved send.
   Chained, outcome-shaped skills with a review point beat isolated
   prompt tricks.
4. **Regional / business-role depth (→ official + community).**
   Catalogues skew to US SaaS roles. Clinics, real estate, restaurants,
   salons, accounting firms, agencies and e-commerce operators in Gulf,
   South Asia, Africa and LatAm run on WhatsApp, cash-on-delivery,
   local invoicing and local languages — almost no catalogue serves
   them. This is Grezorea's home ground.
5. **Trust layer (→ all five).** Provenance labels, licence clarity,
   offline tests, secret scans, "blank stays blank, never invent"
   honesty rules. In a market full of prompt-only listings, verifiable
   quality is a differentiator, not paperwork.

## Grezorea positioning

- **Not the biggest catalogue — the most finishable one.** Every skill
  ships working code, references, examples, offline tests and approval
  gates. Volume grows daily through the quality gate, never around it.
- **Business outcome first.** Skills are named and shaped by the job a
  business pays for (audit, qualify, invoice, scrape-clean), matching
  Grezorea's core work: AI across an organisation's systems and
  workflows, at the speed of thought, efficiently and at low cost.
- **Free to use, never for resale.** Grezorea skills are non-commercial
  use + distribution with attribution — generous for users, closed to
  resellers. Imported work keeps its author's licence and credit.
- **Demo of the company, not a side project.** Each public skill is
  proof of how Grezorea builds: human touch, honest guardrails,
  evidence over claims. The repos are a credibility surface for
  partnerships and paid pilots, not a marketplace.

## Category growth order

1. **Official** — already seeded with 5 skills; daily additions by role.
2. **Interactions** — the differentiator; browser/screen + approval
   patterns first, because every other category depends on them.
3. **Apps** — start with the platforms Grezorea clients actually use;
   job-shaped, never connector-shaped.
4. **Developers** — review/testing/release workflows Grezorea uses
   itself, published once proven internally.
5. **Community** — opens once the review gate has run long enough to be
   trusted; curation quality over intake speed.

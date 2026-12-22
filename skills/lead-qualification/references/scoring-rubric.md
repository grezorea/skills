# Scoring Rubric — Lead Qualification

Total 0–100. Every point (and every zero) is written into the `reasons`
column so a human can disagree with the machine.

## Company fit — 35 points

| Signal | Points |
|---|---|
| Company named | 10 |
| Website with a real domain | 15 (present but unclear: 5) |
| Country in target list | 10 |
| Country known, no target list given | 6 |
| Country known, outside target list | 3 |

## Decision-maker — 35 points

| Role signal | Points |
|---|---|
| Founder, co-founder, CEO, owner, managing director, director, partner, president, principal, head of, VP, CMO/CTO/COO, proprietor | 35 |
| Manager, lead, supervisor, consultant, executive, officer, specialist | 20 |
| Role known, seniority unclear | 10 |
| Intern, trainee, assistant, student, freelancer | 3 |
| Role unknown | 0 — verify a named decision-maker by hand |

## Inbox quality — 30 points

| Signal | Points |
|---|---|
| Business-domain inbox | 16 |
| Email domain matches website domain | +6 |
| Named-person local part (e.g. `sara.khan@`) | +6 |
| Short/generic local part | +3 |
| Role inbox (`info@`, `hello@`, `sales@`, `support@`, …) | +2 |
| Free-provider inbox (Gmail/Yahoo/Outlook/…) | 8 (+ named-person bonus if applicable) |
| Disposable domain, invalid syntax, or missing email | 0 |

Missing email is never filled in by guessing a pattern. The lead can
still rank on fit + role, with the next step "find a published contact
route".

## Tiers

| Tier | Score | Next step |
|---|---|---|
| A | 75–100 | Human review, then personalised outreach draft for approval |
| B | 55–74 | Verify decision-maker + published contact route, then draft |
| C | 35–54 | Research more before any outreach |
| D | 0–34 | Hold — insufficient verified information |

## Dedupe and exclusion

- Dedupe key: email if present, else `company|website-domain`. First
  occurrence wins; removed duplicates are counted in the summary.
- Exclusion file (`.txt` lines or `.csv`): exact emails and whole domains
  both match, against the email domain **and** the website domain.
  Excluded leads are listed in the Markdown summary with the reason and
  never appear in the ranked CSV.

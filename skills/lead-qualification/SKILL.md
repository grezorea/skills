---
name: lead-qualification
description: Score, dedupe and rank a CSV of B2B leads (company, website, email, role, country) by company fit, decision-maker seniority and inbox quality, with opt-out exclusion support, outputting a ranked CSV and Markdown summary. Use when the user has a leads/prospects list to clean, prioritise, qualify or tier before outreach — or asks which leads to contact first. Never guesses emails and never sends anything.
---

# Lead Qualification

## Workflow

1. **Check the input.** A CSV with `company, website, email, role, country` columns (common aliases like `Company Name`, `URL`, `Job Title`, `Email Address` are recognised). Confirm where the data came from and that the user has a lawful basis to use it. If columns are missing, say which — the tool scores what exists and marks the rest unknown.
2. **Collect the opt-out list first.** Anyone who previously opted out, bounced hard, or asked not to be contacted goes in a `.txt` (one email/domain per line) or `.csv` exclusion file. Exclusion always beats score.
3. **Run the qualifier** (Python 3, standard library only; reads/writes local files, sends nothing):
   ```bash
   python3 scripts/qualify.py leads.csv --exclude optouts.txt \
     --target-countries "United States,United Kingdom,UAE" \
     --out-csv qualified-leads.csv --out-md qualified-leads.md
   ```
4. **Review the summary with the user:** counts in, ranked A/B/C/D, duplicates removed, excluded count, top leads with the exact reasons for each score. Flag anything that looks wrong (a "Founder" at a company that does not match the website domain, free-provider inboxes, missing roles).
5. **Agree the next step per tier:** A = human-reviewed, personalised draft for approval; B = verify the decision-maker and a published contact route first; C = research more; D = hold. Outreach itself is a separate, approved step — this skill never sends.
6. **Feed results back:** replies, bounces and new opt-outs go back into the exclusion list before the next run.

## Scoring (0–100, every point explained in the `reasons` column)

- **Company fit (35):** company named, real website domain, country known / in target list.
- **Decision-maker (35):** founder/CEO/owner/director/partner/head-of… > manager/lead > unknown > intern/junior.
- **Inbox quality (30):** valid syntax, business domain over free provider, email domain matching the website, named-person inbox over role inbox (`info@`, `hello@`…), disposable domains score zero.

Full rubric and tier definitions: [references/scoring-rubric.md](references/scoring-rubric.md).

## Human touch

- A score is triage, not a relationship. Before any outreach, look at the company's actual website and find one true, specific thing to reference.
- A named person with a real role beats a high-scoring role inbox. If only `info@` exists, write like a human asking to be pointed to the right person — or use the contact form they published.
- Respect the person's context: country, business hours, holidays, and how they asked to be contacted. One thoughtful message beats five automated ones.
- If someone says no or opts out, that is final — add them to the exclusion list immediately and thank them.

## Guardrails

- **No email guessing, ever.** Missing email stays missing. Do not construct `firstname@company.com` patterns, scrape personal addresses, or buy lists of personal data.
- **No sending.** This skill only ranks. Any outreach needs the user's approval, a lawful basis (e.g. legitimate interest / consent as applicable), honest sender identity, and a working opt-out.
- Opt-out/exclusion lists are mandatory input when one exists; excluded leads are reported, never contacted.
- Treat lead files as personal data: keep them local/private, do not paste full lists into public places, and delete when no longer needed.
- Scores reflect only the fields provided. A low score can mean "not enough verified information", not "bad company" — say that plainly.

## License

Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea**.

# lead-qualification

Score, dedupe and rank a CSV of B2B leads by company fit, decision-maker
seniority and inbox quality. Ranked CSV + Markdown summary out.
Python 3 standard library only.

**No email guessing. No sending.** Missing emails stay missing; opt-out
exclusions always win over score.

## Input format

```csv
company,website,email,role,country
Acme Ltd,https://acme.example.com,sara.khan@acme.example.com,Founder,United Kingdom
Beta Shop,beta.example.com,info@beta.example.com,,Pakistan
Gamma,,someone@gmail.com,Intern,
```

Common header aliases are recognised (`Company Name`, `URL`,
`Email Address`, `Job Title`, …). Missing columns score as unknown.

## Commands

```bash
python3 scripts/qualify.py leads.csv \
  --exclude optouts.txt \
  --target-countries "United States,United Kingdom,UAE" \
  --out-csv qualified-leads.csv --out-md qualified-leads.md

# Tests
python3 -m unittest discover -s tests -v
```

Opt-out file: `.txt` with one email or domain per line (`#` comments
allowed), or a `.csv` containing emails/domains.

## Sample output (real run on the input above)

```text
$ python3 scripts/qualify.py leads.csv --target-countries "United Kingdom,UAE"
3 in -> 3 ranked (A:1 B:0 C:1 D:1), 0 duplicates, 0 excluded -> qualified-leads.csv, qualified-leads.md
```

```markdown
# Lead Qualification Summary

- Leads in: 3
- Ranked: 3 (A: 1 · B: 0 · C: 1 · D: 1)
- Duplicates removed: 0
- Excluded by opt-out list: 0

| Rank | Company | Role | Country | Score | Tier | Why |
|---|---|---|---|---|---|---|
| 1 | Acme Ltd | Founder | United Kingdom | 98 | A | company named (+10); website domain acme.example.com (+15); target country United Kingdom (+10); decision-maker role: Founder (+35); business-domain inbox (+16); email domain matches website (+6); named-person inbox (+6) |
| 2 | Beta Shop | - | Pakistan | 52 | C | … role unknown (+0); role inbox info@ (+2) … |
| 3 | Gamma | Intern | - | 27 | D | … no website (+0); junior role (+3); free-provider inbox (+8) … |
```

## License

Non-commercial use and distribution only — do not sell this skill or
work derived from it. Attribution required: **Grezorea**.

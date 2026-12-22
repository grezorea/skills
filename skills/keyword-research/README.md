# keyword-research

Expand seed keywords into clustered, intent-labelled keyword lists with
target-page suggestions. CSV + Markdown export. Fully offline by default;
Python 3 standard library only.

**Search volume is never invented** — every row says `not measured` until
you merge real data from Search Console or a measured tool. Difficulty is
a labelled heuristic.

## Commands

```bash
# One or more seeds
python3 scripts/keywords.py "ai automation" --out-csv keywords.csv --out-md keywords.md
python3 scripts/keywords.py "ai automation" "lead generation" --limit 300

# Seeds from a file (one per line, # comments allowed)
python3 scripts/keywords.py --seeds-file seeds.txt --out-csv keywords.csv

# Narrower expansion, or print Markdown to the terminal
python3 scripts/keywords.py "ai automation" --modes questions,longtail

# Opt-in network expansion via a public suggest endpoint
python3 scripts/keywords.py "ai automation" --autocomplete --out-csv keywords.csv

# Tests
python3 -m unittest discover -s tests -v
```

## Sample output (real run)

```text
$ python3 scripts/keywords.py "ai automation" --out-csv keywords.csv --out-md keywords.md
45 keywords written -> keywords.csv -> keywords.md (search volume: not measured)
```

```csv
keyword,seed,source,intent,difficulty_estimate,difficulty_score_heuristic,search_volume,cluster,suggested_target_page,local
how much does ai automation cost,ai automation,question,transactional,low (heuristic),25,not measured,ai-automation / much,/services/ai-automation/  (service/pricing page),no
ai automation cost,ai automation,modifier,transactional,medium (heuristic),55,not measured,ai-automation / cost,/services/ai-automation/  (service/pricing page),no
ai automation pricing,ai automation,modifier,transactional,medium (heuristic),55,not measured,ai-automation / pricing,/services/ai-automation/  (service/pricing page),no
ai automation near me,ai automation,modifier,commercial,low (heuristic),30,not measured,ai-automation / near,/services/ai-automation/  (service page),yes
```

The Markdown export groups keywords by cluster with intent, difficulty
heuristic, volume status and target page, plus human next steps.

## License

Non-commercial use and distribution only — do not sell this skill or
work derived from it. Attribution required: **Grezorea**.

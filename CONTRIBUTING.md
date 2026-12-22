# Contributing & Quality Gate — Grezorea Skills — Official

Quality beats quantity. A skill is listed here only when it passes every
item below. The same gate applies in all five Grezorea skills repositories
(official, community, developers, apps, interactions); category-specific
notes are at the end.

## Every skill must have

1. `SKILL.md` — YAML frontmatter (`name`, `description` with clear
   when-to-use triggers), workflow steps, human-touch guidance, guardrails.
2. `scripts/` — real working code (Python standard library first), CLI with
   `--help`, honest errors, no silent failures. A prompt-only skill is not
   accepted unless the job genuinely needs no code, and that is justified
   in the README.
3. `references/` — at least one reference doc the agent can load on demand.
4. `tests/` — tests that pass offline (`python3 -m unittest discover`).
   Network-dependent behaviour is tested with fixtures/mocks, never live
   calls in CI.
5. `README.md` — what it is for, provenance line (see below), sample
   commands and sample output.
6. Approval gates: anything that sends, publishes, spends, deletes or
   otherwise touches other people stops for explicit human approval first.

## Provenance & licence rules (hard gate)

- Every skill README carries one provenance line:
  `Provenance: Grezorea` | `Provenance: Community` | `Provenance: Imported`.
- **Imported skills:** only **MIT, Apache-2.0, BSD, or CC-BY** licences are
  accepted. The skill folder must contain the original `LICENSE` file
  verbatim and an `ATTRIBUTION.md` with author name, source URL, licence
  name, and what (if anything) Grezorea changed.
- **Rejected outright:** proprietary code, no-licence code (no licence =
  all rights reserved, however public the repo looks), copyleft or
  non-commercial third-party licences that conflict with redistribution
  here, leaked/pirated material, and anything whose author cannot be named.
- Never remove or weaken an upstream licence or attribution. Never present
  imported work as Grezorea-authored.
- Grezorea-authored skills carry the Grezorea non-commercial licence
  (use + distribute free, no selling, attribution intact — see LICENSE.md).

## Safety & honesty gate

- **Secret scan before every push:** no API keys, tokens, passwords,
  cookies, client data, payment details, or personal data — in code,
  fixtures, examples, or commit history. Examples use obviously fake data.
- No invented facts, metrics, clients, search volumes, ratings or results.
  Blank stays blank; uncertainty is stated plainly.
- Respect robots.txt, platform terms of service and rate limits. No
  spam, no scraping behind logins, no bypassing access controls.
- No illegal activity and nothing that could damage Grezorea's or a
  contributor's reputation. White-hat only.

## Review flow

1. Open a pull request adding `skills/<skill-name>/` plus one index row in
   this repo's README table.
2. Maintainer checks: structure, tests pass offline, secret scan clean,
   provenance + licence + attribution complete, guardrails present.
3. Fix-or-reject with reasons. Merged skills are listed in the index with
   their provenance and licence shown.

## Category notes

Official skills are never copied wholesale from third parties. If an official skill was inspired by public work, that inspiration is credited in the skill's README and the implementation is Grezorea's own.

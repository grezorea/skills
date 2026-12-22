# Grezorea Skills Quality Gate

Standard: Anthropic / Google (Gemini) / Meta / OpenAI public skill quality.
Har skill is gate se guzre gi; below-gate skill quarantine, publish nahi.

## Gate checklist (per skill)
1. Clear name + description trigger (kab use hogi, kab nahi)
2. Lean SKILL.md, progressive disclosure (scripts/references alag)
3. Working scripts, error handling, exit codes, --help
4. Tests pass (offline), smoke run verified
5. Examples (input/output) + references docs
6. Guardrails: approval gates external actions par, opt-out/robots/ToS respect
7. No secrets, no client/payment data, secret scan clean
8. License + source recorded (original / permissive import / clean-room redesigned)
9. README index entry, human touch, readability/accessibility
10. Version + changelog note

## Quality score
0-100: SKILL.md 20, scripts 20, tests 20, examples 15, references 15, README/index 10.
Publish gate: >=80 aur tests pass. Score sheet (Grezorea GitHub Tasks) mein record hoga.

## Benchmarks (public standards)
- Anthropic Agent Skills: SKILL.md frontmatter, progressive disclosure, scripts/references/assets (anthropic.com / docs.claude.com skills)
- OpenAI Skills/Plugins: clear description, scoped tools, safety/approval
- Google Gemini Skills/Gems: clear instructions, examples, guardrails
- Meta AI skills/agents: capability description, safety, evaluation

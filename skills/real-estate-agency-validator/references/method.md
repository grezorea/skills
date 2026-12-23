# Method — Real-Estate Agency Validator

## What this skill does
It validate records and list every defect for a real-estate agency. Listings age in public: days on market, viewings without offers and price integrity decide whether a listing needs repricing or refreshing. The output is type, format, vocabulary and cross-field defects, no fixes invented.
Everything runs offline on the export you supply; no network, no sending,
no spending, and no value is ever invented to fill a gap.

## Inputs and provenance
Records come from your own system export (JSON). Required fields are
listing_id, area, price, status; metrics days_on_market, viewings, offers are read
when present and reported as unknown when absent. Keep the export's source
and date with the output so a reviewer can reproduce the run exactly.

## Severity model
Every property listing record is assessed 0-3 by the domain pack:
0 clean (complete, no rule triggered), 1 watch (slow/minor signal),
2 at risk (missing required data or a risk phrase: stale listing; price mismatch),
3 blocked (a hard real-estate agency rule breached). Severity is the maximum of
all findings, and each finding carries a plain-language reason.

## Domain checks, in order
1. `status_vocabulary` — status must be draft/active/under-offer/sold/rented/withdrawn.
2. `price_integrity` — an active/under-offer listing with price <= 0 or non-numeric cannot be marketed.
3. `staleness` — active listing >90 days on market breach, >60 watch.
4. `viewing_conversion` — many viewings with zero offers signals price mismatch.
5. `sold_without_offer` — sold/rented with zero offers recorded is a data inconsistency to verify.
6. `duplicate_listing` — same listing_id twice double-counts stock.

## Thresholds (config.json, mirrored in scripts/domain.py)
- `days_on_market_watch` = 60
- `days_on_market_breach` = 90
- `viewings_without_offer_watch` = 15
- `viewings_without_offer_breach` = 30
These are starting points from common real-estate agency practice, not
universal truth. A high-volume business and a boutique firm should tune
them differently; change the config, re-run the tests, and note the change
with the output so results stay comparable over time.

## How the validate uses severity
The engine (`scripts/engine.py`) is specific to the validate task: it consumes
severity, reasons, missing fields and metric verdicts from the domain pack
and shapes them into type, format, vocabulary and cross-field defects, no fixes invented. Weights in the domain pack differ per task,
so a sibling skill's output is not interchangeable with this one.

## Edge cases handled
- Blank/absent required fields: reported, severity raised, never filled.
- Wrong types (text where a number belongs): metric verdict `unknown`,
  defect listed by the validator, no crash anywhere.
- Non-object rows: severity blocked with an explicit reason.
- Duplicate `listing_id` keys: surfaced, since they double-count totals.
- Rates as percents vs fractions: normalised only where the pack documents.
- Empty input: a valid empty result, not an error.
- Invalid JSON / wrong shape: exit code 2, error on stderr, no partial output.

## Verification
`tests/test_tool.py` covers the normal example, the edge example, empty
input, domain-rule firing (clean and blocked samples), and invalid-input
exit codes. Run `python3 -m unittest discover -s tests -v` after any
threshold or rule change; a red suite means do not trust the output.

## Human approval points
Review reasons before acting; approve any external message, charge or
publish separately and explicitly. Record outcomes (corrections, replies,
opt-outs) and feed them back before the next run.

## Limitations
Literal risk-phrase matching, threshold-based judgement, and export quality
bound the result. This skill explains its reasoning so a human can overrule
it — that overrule, recorded, is part of the method.

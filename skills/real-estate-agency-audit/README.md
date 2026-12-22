# Real-Estate Agency Audit

Audit records against required fields and risk rules for a real-estate agency (property listing records: listing_id, area, price, status), tracking days_on_market, viewings, offers and watching stale listing / price mismatch. Use when a real-estate agency team needs this audit done from exported records. Offline, approval-gated, never invents missing data.

Run: `python3 scripts/tool.py examples/input.json` · Tests: `python3 -m unittest discover -s tests`

Provenance: original Grezorea, clean-room. Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

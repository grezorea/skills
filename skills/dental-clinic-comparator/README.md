# Dental Clinic Comparator

Compare two record sets and explain differences for a dental clinic (patient appointment records: patient_ref, treatment, appointment_at, confirmed), tracking no_show_rate, chair_utilisation, recall_due and watching unconfirmed booking / missing consent. Use when a dental clinic team needs this comparator done from exported records. Offline, approval-gated, never invents missing data.

Run: `python3 scripts/tool.py examples/input.json` · Tests: `python3 -m unittest discover -s tests`

Provenance: original Grezorea, clean-room. Non-commercial use and distribution only — do not sell this skill or work derived from it. Attribution required: **Grezorea** (https://grezorea.com). Original Grezorea implementation, clean-room; no third-party code copied.

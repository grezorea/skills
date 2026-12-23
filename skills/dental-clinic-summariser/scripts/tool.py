#!/usr/bin/env python3
"""Dental Clinic Summariser — CLI (stdlib only, offline).

Usage: python3 scripts/tool.py examples/input.json [--out result.json]
Input: JSON list of patient appointment records, or {"records": [...],
"compare_records": [...]}. Invalid input exits 2 with a clear error;
missing fields inside records are reported in the output, never invented.
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from domain import SPEC, missing_fields  # noqa: E402
from engine import run  # noqa: E402

__all__ = ["run", "missing", "load", "main"]


def missing(record):
    """Backwards-compatible helper: required fields missing from a record."""
    return missing_fields(record)


def load(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, dict):
        records = data.get("records", [])
        compare = data.get("compare_records", [])
    elif isinstance(data, list):
        records, compare = data, []
    else:
        raise ValueError("input must be a list or an object with 'records'")
    if not isinstance(records, list) or not isinstance(compare, list):
        raise ValueError("'records' and 'compare_records' must be lists")
    return records, compare


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON file of patient appointment records")
    parser.add_argument("--out", help="also write the JSON result to this path")
    args = parser.parse_args(argv)
    try:
        records, compare = load(args.input)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = run(records, compare)
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

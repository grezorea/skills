#!/usr/bin/env python3
"""Dental Clinic Calculator — original Grezorea skill script (stdlib only, offline)."""
import argparse, json, re, sys
SPEC = {'name': 'dental-clinic-calculator', 'domain': 'dental clinic', 'entity': 'patient appointment', 'required': ['patient_ref', 'treatment', 'appointment_at', 'confirmed'], 'metrics': ['no_show_rate', 'chair_utilisation', 'recall_due'], 'risks': ['unconfirmed booking', 'missing consent'], 'algorithm': 'calculate'}

def load(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        return data.get("records", []), data.get("compare_records", [])
    return data, []

def missing(rec):
    return [f for f in SPEC["required"] if rec.get(f) in (None, "", [])]

def run(records, compare=None):
    algo, out = SPEC["algorithm"], {"skill": SPEC["name"], "domain": SPEC["domain"],
        "entity": SPEC["entity"], "records_in": len(records)}
    if algo in ("audit", "validate"):
        out["findings"] = [{"index": i, "missing": missing(r),
            "risks": [x for x in SPEC["risks"] if x.split()[0] in json.dumps(r).lower()]}
            for i, r in enumerate(records)]
        out["clean"] = sum(1 for f in out["findings"] if not f["missing"])
    elif algo == "score":
        scored = []
        for r in records:
            pts = 100 - 20 * len(missing(r))
            reasons = ["complete record"] if not missing(r) else ["missing: " + ",".join(missing(r))]
            scored.append({"record": r, "score": max(0, pts), "reasons": reasons})
        out["ranked"] = sorted(scored, key=lambda x: -x["score"])
    elif algo == "plan":
        out["plan"] = [{"step": i + 1, "action": f"Review {SPEC['entity']} and resolve: " +
            (", ".join(missing(r)) or "confirm next step"), "owner": r.get("owner", "unassigned"),
            "approval_required": True} for i, r in enumerate(records)]
    elif algo == "classify":
        out["buckets"] = {"ready": [], "needs_data": [], "at_risk": []}
        for r in records:
            key = "needs_data" if missing(r) else ("at_risk" if any(
                x.split()[0] in json.dumps(r).lower() for x in SPEC["risks"]) else "ready")
            out["buckets"][key].append(r)
    elif algo == "extract":
        out["extracted"] = [{f: r.get(f) for f in SPEC["required"]} |
            {"numbers": re.findall(r"\d+(?:\.\d+)?", str(r.get("notes", "")))} for r in records]
    elif algo == "calculate":
        nums = {m: [float(r[m]) for r in records if isinstance(r.get(m), (int, float))]
                 for m in SPEC["metrics"]}
        out["metrics"] = {m: {"count": len(v), "total": round(sum(v), 2),
            "average": round(sum(v) / len(v), 2) if v else None} for m, v in nums.items()}
    elif algo == "summarise":
        out["brief"] = {"total": len(records),
            "incomplete": sum(1 for r in records if missing(r)),
            "metrics_tracked": SPEC["metrics"], "risks_watched": SPEC["risks"],
            "next": "Human review, then approve next actions."}
    elif algo == "sequence":
        out["sequence"] = [{"day": d, "action": a, "approval_required": d > 0}
            for d, a in enumerate(["Prepare draft", "Human approval", "Send/execute",
                                   "Check reply/result", "Follow up once", "Close or escalate"])]
        out["records"] = len(records)
    elif algo == "compare":
        a = {json.dumps(r, sort_keys=True) for r in records}
        b = {json.dumps(r, sort_keys=True) for r in (compare or [])}
        out.update({"only_in_first": len(a - b), "only_in_second": len(b - a),
                    "common": len(a & b)})
    out["guardrails"] = ["No external send/publish without human approval",
        "Missing data stays blank, never invented", "No secrets or personal data in output"]
    return out

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", help="JSON file: list of records or {records, compare_records}")
    p.add_argument("--out", help="write JSON result to this path")
    args = p.parse_args(argv)
    try:
        records, compare = load(args.input)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2
    result = run(records, compare)
    text = json.dumps(result, indent=2)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(text + "\n")
    print(text); return 0

if __name__ == "__main__":
    raise SystemExit(main())

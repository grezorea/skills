#!/usr/bin/env python3
"""Keyword research: expand seeds offline, classify, cluster, export.

Search volume is NEVER invented. Every row carries
search_volume="not measured" until a human adds real data from a
measured source (Search Console, a keyword tool they pay for, ads data).
Difficulty is a labelled heuristic estimate, not a measured metric.
Stdlib only. Network autocomplete is opt-in via --autocomplete.
"""
from __future__ import annotations
import argparse, csv, io, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

MODIFIERS = ["best", "top", "affordable", "professional", "custom", "automated",
             "for small business", "for startups", "for agencies", "for ecommerce",
             "services", "company", "agency", "consultant", "solutions", "software",
             "tools", "checklist", "guide", "examples", "template", "cost", "pricing",
             "near me", "online", "in pakistan", "in dubai", "in usa", "in uk"]
QUESTIONS = ["what is {s}", "how does {s} work", "how to choose {s}", "why use {s}",
             "how much does {s} cost", "what are the benefits of {s}",
             "how to get started with {s}", "is {s} worth it",
             "{s} vs manual process", "common mistakes in {s}"]
LONG_TAIL = ["{s} for beginners step by step", "{s} checklist for small teams",
             "how to improve {s} without hiring more staff",
             "{s} examples with real workflows", "best {s} approach for growing companies"]

TRANSACTIONAL = ("buy", "price", "pricing", "cost", "hire", "quote", "book", "order", "get a", "sign up")
COMMERCIAL = ("best", "top", "vs", "compare", "review", "agency", "company", "services", "consultant", "near me", "solutions")
INFORMATIONAL = ("what", "how", "why", "when", "guide", "examples", "checklist", "template", "mistakes", "benefits", "tutorial")
LOCAL = ("near me", "in pakistan", "in dubai", "in usa", "in uk", "in lahore", "in karachi", "in london", "in new york")
STOP = {"the", "a", "an", "for", "to", "of", "in", "with", "how", "what", "is", "does", "best", "top"}


def normalize(kw: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", kw.lower()).split())


def expand(seed: str, modes=("modifiers", "questions", "longtail")):
    s = normalize(seed)
    out = [(s, "seed")]
    if "modifiers" in modes:
        for m in MODIFIERS:
            out.append((normalize(f"{m} {s}") if m in ("best", "top", "affordable", "professional", "custom", "automated")
                        else normalize(f"{s} {m}"), "modifier"))
    if "questions" in modes:
        out += [(normalize(q.format(s=s)), "question") for q in QUESTIONS]
    if "longtail" in modes:
        out += [(normalize(t.format(s=s)), "long-tail") for t in LONG_TAIL]
    return out


def intent(kw: str) -> str:
    k = f" {kw} "
    if any(t in k for t in TRANSACTIONAL): return "transactional"
    if any(t in k for t in COMMERCIAL): return "commercial"
    if any(t in k for t in INFORMATIONAL) or kw.split()[0] in ("what", "how", "why", "when", "is"): return "informational"
    return "commercial" if len(kw.split()) <= 3 else "informational"


def difficulty(kw: str) -> tuple[str, int]:
    """Heuristic only: short + commercial head terms are usually harder."""
    words = len(kw.split())
    pts = 70 if words <= 2 else 55 if words == 3 else 40 if words == 4 else 25
    if any(t in kw for t in ("best", "top", "agency", "company", "software")): pts += 10
    if intent(kw) == "informational": pts -= 10
    if any(t in kw for t in LOCAL): pts -= 10
    pts = max(5, min(95, pts))
    label = "high (heuristic)" if pts >= 60 else "medium (heuristic)" if pts >= 35 else "low (heuristic)"
    return label, pts


def slug(text: str) -> str:
    return "-".join(normalize(text).split())[:80].strip("-")


def target_page(kw: str, seed: str) -> str:
    i = intent(kw)
    if i == "transactional": return f"/services/{slug(seed)}/  (service/pricing page)"
    if i == "commercial": return f"/services/{slug(seed)}/  (service page)"
    return f"/blog/{slug(kw)}/  (guide/article)"


def cluster_key(kw: str, seed: str) -> str:
    seed_tokens = set(normalize(seed).split())
    extra = [t for t in kw.split() if t not in STOP and t not in seed_tokens]
    theme = extra[0] if extra else "core"
    return f"{slug(seed)} / {theme}"


def autocomplete(seed: str, timeout=10):
    """Opt-in network expansion via a public suggest endpoint. Returns []."""
    url = "https://suggestqueries.google.com/complete/search?client=firefox&q=" + quote_plus(seed)
    try:
        req = Request(url, headers={"User-Agent": "keyword-research/1.0"})
        with urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        return [(normalize(x), "autocomplete") for x in data[1] if normalize(x)]
    except Exception as e:  # network is optional; never fail the run for it
        print(f"warning: autocomplete unavailable for {seed!r}: {e}", file=sys.stderr)
        return []


def research(seeds, modes=("modifiers", "questions", "longtail"), use_autocomplete=False, limit=500):
    rows, seen = [], set()
    for seed in seeds:
        candidates = expand(seed, modes)
        if use_autocomplete:
            candidates += autocomplete(seed)
        for kw, source in candidates:
            if not kw or kw in seen: continue
            seen.add(kw)
            label, pts = difficulty(kw)
            rows.append({
                "keyword": kw, "seed": normalize(seed), "source": source,
                "intent": intent(kw), "difficulty_estimate": label,
                "difficulty_score_heuristic": pts,
                "search_volume": "not measured",
                "cluster": cluster_key(kw, seed),
                "suggested_target_page": target_page(kw, seed),
                "local": "yes" if any(t in kw for t in LOCAL) else "no",
            })
            if len(rows) >= limit: return rows
    # Easiest, most specific first within each intent so a human can triage.
    order = {"transactional": 0, "commercial": 1, "informational": 2}
    rows.sort(key=lambda r: (order[r["intent"]], r["difficulty_score_heuristic"], r["keyword"]))
    return rows


FIELDS = ["keyword", "seed", "source", "intent", "difficulty_estimate",
          "difficulty_score_heuristic", "search_volume", "cluster",
          "suggested_target_page", "local"]


def to_csv(rows):
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=FIELDS)
    w.writeheader(); w.writerows(rows); return buf.getvalue()


def to_markdown(rows, seeds):
    by_intent = Counter(r["intent"] for r in rows)
    clusters = defaultdict(list)
    for r in rows: clusters[r["cluster"]].append(r)
    lines = [f"# Keyword Research — {', '.join(seeds)}", "",
             f"{len(rows)} keywords · " + " · ".join(f"{k}: {v}" for k, v in sorted(by_intent.items())),
             "", "> Search volume is **not measured** for every row. Difficulty is a labelled heuristic, "
             "not a measured metric. Add real volume from Search Console or a measured tool before prioritising by demand.", ""]
    for cluster in sorted(clusters):
        lines += [f"## Cluster: {cluster} ({len(clusters[cluster])})", "",
                  "| Keyword | Intent | Difficulty (heuristic) | Volume | Target page |",
                  "|---|---|---|---|---|"]
        for r in clusters[cluster][:25]:
            lines.append(f"| {r['keyword']} | {r['intent']} | {r['difficulty_estimate']} | not measured | {r['suggested_target_page']} |")
        if len(clusters[cluster]) > 25:
            lines.append(f"\n_…and {len(clusters[cluster]) - 25} more in the CSV._")
        lines.append("")
    lines += ["## Human next steps", "",
              "1. Delete keywords that do not match a real service or article you can honestly write.",
              "2. Add measured volume/difficulty from a real source; never copy a guessed number into a client report.",
              "3. Pick one primary keyword per target page; supporting keywords become H2/FAQ sections.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Expand seed keywords offline; export CSV/Markdown. Volume is never invented.")
    ap.add_argument("seeds", nargs="*", help="seed keywords, e.g. 'ai automation'")
    ap.add_argument("--seeds-file", help="text file, one seed per line (# comments allowed)")
    ap.add_argument("--modes", default="modifiers,questions,longtail",
                    help="comma list: modifiers,questions,longtail")
    ap.add_argument("--autocomplete", action="store_true", help="opt-in: also query a public suggest endpoint (network)")
    ap.add_argument("--limit", type=int, default=500)
    ap.add_argument("--out-csv"); ap.add_argument("--out-md")
    args = ap.parse_args(argv)
    seeds = list(args.seeds)
    if args.seeds_file:
        seeds += [l.strip() for l in Path(args.seeds_file).read_text().splitlines()
                  if l.strip() and not l.strip().startswith("#")]
    if not seeds:
        ap.error("give at least one seed keyword or --seeds-file")
    modes = tuple(m.strip() for m in args.modes.split(",") if m.strip())
    rows = research(seeds, modes, args.autocomplete, args.limit)
    if args.out_csv: Path(args.out_csv).write_text(to_csv(rows))
    if args.out_md: Path(args.out_md).write_text(to_markdown(rows, seeds))
    if not args.out_csv and not args.out_md:
        print(to_markdown(rows, seeds))
    else:
        print(f"{len(rows)} keywords written"
              + (f" -> {args.out_csv}" if args.out_csv else "")
              + (f" -> {args.out_md}" if args.out_md else "")
              + " (search volume: not measured)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

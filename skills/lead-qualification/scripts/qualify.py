#!/usr/bin/env python3
"""Qualify a CSV of leads: score, dedupe, exclude opt-outs, rank.

Guardrails built in:
- Emails are never guessed or constructed. A missing email stays missing.
- Nothing is sent. This tool only reads a CSV and writes ranked output.
- Opt-out / exclusion list (emails or domains) always wins over score.
Stdlib only.
"""
from __future__ import annotations
import argparse, csv, io, re, sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

ALIASES = {
    "company": ("company", "company_name", "business", "organisation", "organization", "name"),
    "website": ("website", "url", "domain", "site", "web"),
    "email": ("email", "email_address", "contact_email", "mail"),
    "role": ("role", "title", "job_title", "position", "designation"),
    "country": ("country", "location", "region"),
}
FREE_PROVIDERS = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com",
                  "aol.com", "proton.me", "protonmail.com", "gmx.com", "mail.com", "yandex.com"}
DISPOSABLE = {"mailinator.com", "guerrillamail.com", "10minutemail.com", "tempmail.com",
              "throwaway.email", "yopmail.com", "sharklasers.com"}
ROLE_INBOXES = {"info", "hello", "contact", "sales", "support", "admin", "office",
                "enquiries", "inquiries", "team", "hr", "careers", "noreply", "no-reply", "webmaster"}
DECISION_MAKERS = ("founder", "co-founder", "cofounder", "ceo", "chief executive", "owner",
                   "managing director", "director", "partner", "president", "principal",
                   "head of", "vp", "vice president", "cmo", "cto", "coo", "proprietor")
INFLUENCERS = ("manager", "lead", "supervisor", "consultant", "executive", "officer", "specialist")
JUNIOR = ("intern", "trainee", "assistant", "student", "freelancer")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def domain_of(value: str) -> str:
    v = (value or "").strip().lower()
    if not v: return ""
    if "@" in v: return v.rsplit("@", 1)[-1].strip(".")
    if "://" not in v: v = "https://" + v
    host = urlparse(v).netloc.split(":")[0]
    return host[4:] if host.startswith("www.") else host


def read_leads(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV has no header row")
        header_map = {}
        lowered = {h.strip().lower().replace("_", " "): h for h in reader.fieldnames if h}
        for field, aliases in ALIASES.items():
            for alias in aliases:
                alias = alias.replace("_", " ")
                if alias in lowered:
                    header_map[field] = lowered[alias]; break
        rows = []
        for raw in reader:
            row = {field: (raw.get(header_map[field]) or "").strip() if field in header_map else ""
                   for field in ALIASES}
            if any(row.values()):
                rows.append(row)
        return rows


def read_exclusions(path):
    """Opt-out file: .txt one email/domain per line, or .csv with email/domain column."""
    emails, domains = set(), set()
    if not path: return emails, domains
    text = Path(path).read_text(encoding="utf-8-sig")
    values = []
    if str(path).lower().endswith(".csv"):
        for row in csv.DictReader(io.StringIO(text)):
            values += [v for v in row.values() if v]
    else:
        values = text.splitlines()
    for v in values:
        v = v.strip().lower().strip(",")
        if not v or v.startswith("#"): continue
        if "@" in v: emails.add(v)
        else: domains.add(domain_of(v))
    return emails, domains


def score_lead(row, target_countries=()):
    reasons, score = [], 0
    company, website, email, role, country = (row["company"], row["website"],
                                              row["email"].lower(), row["role"], row["country"])
    # Company fit (0-35)
    if company: score += 10; reasons.append("company named (+10)")
    else: reasons.append("no company name (+0)")
    web_domain = domain_of(website)
    if web_domain and "." in web_domain:
        score += 15; reasons.append(f"website domain {web_domain} (+15)")
    elif website:
        score += 5; reasons.append("website present but domain unclear (+5)")
    else:
        reasons.append("no website (+0)")
    if country:
        if target_countries and country.lower() in target_countries:
            score += 10; reasons.append(f"target country {country} (+10)")
        elif target_countries:
            score += 3; reasons.append(f"country {country}, outside target list (+3)")
        else:
            score += 6; reasons.append(f"country known: {country} (+6)")
    else:
        reasons.append("country unknown (+0)")
    # Decision-maker (0-35)
    r = role.lower()
    if any(t in r for t in DECISION_MAKERS):
        score += 35; reasons.append(f"decision-maker role: {role} (+35)")
    elif any(t in r for t in INFLUENCERS):
        score += 20; reasons.append(f"influencer/manager role: {role} (+20)")
    elif any(t in r for t in JUNIOR):
        score += 3; reasons.append(f"junior role: {role} (+3)")
    elif role:
        score += 10; reasons.append(f"role known, seniority unclear: {role} (+10)")
    else:
        reasons.append("role unknown (+0) — verify a named decision-maker by hand")
    # Inbox quality (0-30). Never guess an address.
    if not email:
        reasons.append("no email in source data (+0) — do not guess one; find a published contact route")
    elif not EMAIL_RE.match(email):
        reasons.append(f"email fails syntax check: {email} (+0)")
    else:
        local, edomain = email.split("@", 1)
        if edomain in DISPOSABLE:
            reasons.append(f"disposable email domain {edomain} (+0)")
        else:
            if edomain in FREE_PROVIDERS:
                score += 8; reasons.append(f"free-provider inbox {edomain} (+8)")
            else:
                score += 16; reasons.append(f"business-domain inbox {edomain} (+16)")
                if web_domain and edomain == web_domain:
                    score += 6; reasons.append("email domain matches website (+6)")
            if local in ROLE_INBOXES:
                score += 2; reasons.append(f"role inbox {local}@ (+2) — a named person is better")
            elif re.search(r"[._-]", local) or len(local) >= 4:
                score += 6; reasons.append("named-person inbox (+6)")
            else:
                score += 3; reasons.append("short/generic local part (+3)")
    score = min(100, score)
    tier = "A" if score >= 75 else "B" if score >= 55 else "C" if score >= 35 else "D"
    next_step = {"A": "Human review, then personalised outreach draft for approval",
                 "B": "Verify decision-maker + published contact route, then draft",
                 "C": "Research more before any outreach",
                 "D": "Hold — insufficient verified information"}[tier]
    return score, tier, "; ".join(reasons), next_step


def qualify(rows, exclusions=(set(), set()), target_countries=()):
    excl_emails, excl_domains = exclusions
    targets = tuple(c.strip().lower() for c in target_countries if c.strip())
    ranked, excluded, seen = [], [], {}
    duplicates = 0
    for row in rows:
        email = row["email"].strip().lower()
        edomain = domain_of(email) if email else ""
        web_domain = domain_of(row["website"])
        if (email and email in excl_emails) or (edomain and edomain in excl_domains) \
                or (web_domain and web_domain in excl_domains):
            excluded.append({**row, "reason": "on opt-out/exclusion list"}); continue
        key = email or (f"{row['company'].strip().lower()}|{web_domain}" if row["company"] or web_domain else "")
        if key and key in seen:
            duplicates += 1; continue
        if key: seen[key] = True
        score, tier, reasons, next_step = score_lead(row, targets)
        ranked.append({**row, "email": email, "score": score, "tier": tier,
                       "reasons": reasons, "next_step": next_step})
    ranked.sort(key=lambda r: (-r["score"], r["company"].lower(), r["email"]))
    for i, r in enumerate(ranked, 1): r["rank"] = i
    return ranked, excluded, duplicates


OUT_FIELDS = ["rank", "company", "website", "email", "role", "country",
              "score", "tier", "reasons", "next_step"]


def to_csv(ranked):
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=OUT_FIELDS, extrasaction="ignore")
    w.writeheader(); w.writerows(ranked); return buf.getvalue()


def to_markdown(ranked, excluded, duplicates, total_in):
    tiers = Counter(r["tier"] for r in ranked)
    countries = Counter(r["country"] or "(unknown)" for r in ranked)
    lines = ["# Lead Qualification Summary", "",
             f"- Leads in: {total_in}",
             f"- Ranked: {len(ranked)} (A: {tiers.get('A',0)} · B: {tiers.get('B',0)} · C: {tiers.get('C',0)} · D: {tiers.get('D',0)})",
             f"- Duplicates removed: {duplicates}",
             f"- Excluded by opt-out list: {len(excluded)}",
             "- Countries: " + ", ".join(f"{c} ({n})" for c, n in countries.most_common(10)),
             "", "## Top leads (human review before any outreach)", "",
             "| Rank | Company | Role | Country | Score | Tier | Why |",
             "|---|---|---|---|---|---|---|"]
    for r in ranked[:20]:
        why = r["reasons"].replace("|", "\\|")
        lines.append(f"| {r['rank']} | {r['company'] or '(unnamed)'} | {r['role'] or '-'} | "
                     f"{r['country'] or '-'} | {r['score']} | {r['tier']} | {why} |")
    if excluded:
        lines += ["", "## Excluded (opt-out — never contact)", ""]
        lines += [f"- {e['company'] or e['email'] or e['website']} — {e['reason']}" for e in excluded]
    lines += ["", "## Guardrails applied", "",
              "- No email addresses were guessed or constructed; missing stays missing.",
              "- Nothing was sent. Drafts need human approval, a lawful basis, and an opt-out route.",
              "- Scores are triage heuristics from the fields provided, not proof of fit or consent.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score/rank a leads CSV. No email guessing, no sending.")
    ap.add_argument("csv", help="input CSV with company,website,email,role,country columns")
    ap.add_argument("--exclude", help="opt-out file (.txt lines or .csv) of emails/domains")
    ap.add_argument("--target-countries", default="", help="comma list, e.g. 'United States,United Kingdom,UAE'")
    ap.add_argument("--out-csv", default="qualified-leads.csv")
    ap.add_argument("--out-md", default="qualified-leads.md")
    args = ap.parse_args(argv)
    try:
        rows = read_leads(args.csv)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    ranked, excluded, dupes = qualify(rows, read_exclusions(args.exclude),
                                      args.target_countries.split(",") if args.target_countries else ())
    Path(args.out_csv).write_text(to_csv(ranked))
    Path(args.out_md).write_text(to_markdown(ranked, excluded, dupes, len(rows)))
    tiers = Counter(r["tier"] for r in ranked)
    print(f"{len(rows)} in -> {len(ranked)} ranked "
          f"(A:{tiers.get('A',0)} B:{tiers.get('B',0)} C:{tiers.get('C',0)} D:{tiers.get('D',0)}), "
          f"{dupes} duplicates, {len(excluded)} excluded -> {args.out_csv}, {args.out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

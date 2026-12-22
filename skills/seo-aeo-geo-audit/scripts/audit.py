#!/usr/bin/env python3
"""SEO / AEO / GEO audit for a URL or a local HTML file. Stdlib only.

Scores are explainable heuristics (earned / possible points per check),
not a ranking prediction. No data is invented: checks that cannot run
(e.g. HTTPS on a local file) are marked "skipped" and excluded.
"""
from __future__ import annotations
import argparse, json, re, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, urljoin
from urllib.request import Request, urlopen
from urllib.error import URLError

UA = "seo-aeo-geo-audit/1.0 (+https://grezorea.com)"
QUESTION_STARTS = ("what", "why", "how", "when", "where", "who", "which", "can", "does", "is", "are", "should")
AI_BOTS = ("gptbot", "claudebot", "perplexitybot", "google-extended", "ccbot", "anthropic-ai")


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self._in_title = False
        self.meta = {}; self.canonical = ""; self.lang = ""
        self.headings = []          # (level, text)
        self._heading = None; self._buf = []
        self.links = []; self.images = []  # (src, alt|None)
        self.jsonld = []; self._in_jsonld = False; self._json_buf = []
        self.text_parts = []; self.paragraphs = []; self._in_p = False; self._p_buf = []
        self.lists = 0; self.tables = 0; self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript"):
            if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
                self._in_jsonld = True; self._json_buf = []
            else:
                self._skip += 1
            return
        if tag == "html": self.lang = a.get("lang", "") or ""
        elif tag == "title": self._in_title = True
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key: self.meta[key] = a.get("content", "") or ""
        elif tag == "link" and (a.get("rel") or "").lower() == "canonical":
            self.canonical = a.get("href", "") or ""
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading = int(tag[1]); self._buf = []
        elif tag == "a" and a.get("href"): self.links.append(a["href"])
        elif tag == "img": self.images.append((a.get("src", ""), a.get("alt")))
        elif tag in ("ul", "ol"): self.lists += 1
        elif tag == "table": self.tables += 1
        elif tag == "p": self._in_p = True; self._p_buf = []

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            if tag == "script" and self._in_jsonld:
                self.jsonld.append("".join(self._json_buf)); self._in_jsonld = False
            elif self._skip: self._skip -= 1
            return
        if tag == "title": self._in_title = False
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self._heading:
            self.headings.append((self._heading, " ".join("".join(self._buf).split())))
            self._heading = None
        elif tag == "p" and self._in_p:
            txt = " ".join("".join(self._p_buf).split())
            if txt: self.paragraphs.append(txt)
            self._in_p = False

    def handle_data(self, data):
        if self._in_jsonld: self._json_buf.append(data); return
        if self._skip: return
        if self._in_title: self.title += data
        if self._heading: self._buf.append(data)
        if self._in_p: self._p_buf.append(data)
        if data.strip(): self.text_parts.append(data.strip())


def schema_types(blocks):
    types, valid = [], 0
    def walk(o):
        if isinstance(o, dict):
            t = o.get("@type")
            if isinstance(t, str): types.append(t)
            elif isinstance(t, list): types.extend(str(x) for x in t)
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    for b in blocks:
        try:
            walk(json.loads(b)); valid += 1
        except (ValueError, TypeError):
            pass
    return sorted(set(types)), valid


def fetch(url, timeout=15):
    req = Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    with urlopen(req, timeout=timeout) as r:
        raw = r.read(3_000_000)
        charset = r.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace"), r.geturl(), r.status


def fetch_text(url, timeout=10):
    try:
        text, _, status = fetch(url, timeout)
        return text if status == 200 else None
    except Exception:
        return None


def check(name, earned, possible, detail):
    status = "skipped" if possible == 0 else ("pass" if earned >= possible else ("warn" if earned > 0 else "fail"))
    return {"check": name, "earned": earned, "possible": possible, "status": status, "detail": detail}


def score(checks):
    possible = sum(c["possible"] for c in checks)
    earned = sum(c["earned"] for c in checks)
    return round(100 * earned / possible) if possible else 0


def audit_html(html, source, base_url=None, robots_txt=None, llms_txt=None, is_https=None):
    p = PageParser(); p.feed(html)
    title = " ".join(p.title.split())
    desc = (p.meta.get("description") or "").strip()
    text = " ".join(p.text_parts)
    words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text))
    h1 = [t for lvl, t in p.headings if lvl == 1]
    q_headings = [t for _, t in p.headings
                  if t.rstrip().endswith("?") or t.lower().split(" ")[0].strip("?:") in QUESTION_STARTS]
    host = urlparse(base_url).netloc.lower() if base_url else ""
    internal, external = [], []
    for href in p.links:
        if href.startswith(("#", "mailto:", "tel:", "javascript:")): continue
        full = urljoin(base_url or "", href)
        h = urlparse(full).netloc.lower()
        (internal if (not h or h == host) else external).append(full)
    types, valid_ld = schema_types(p.jsonld)
    imgs = len(p.images); alt_ok = sum(1 for _, alt in p.images if alt and alt.strip())
    first_p_words = len(p.paragraphs[0].split()) if p.paragraphs else 0
    stats = len(re.findall(r"\b\d+(?:[.,]\d+)?\s*(?:%|percent|x\b|million|billion|users|customers|days|hours)", text, re.I))
    freshness = bool(re.search(r"\b(20\d{2})-(0[1-9]|1[0-2])-\d{2}\b", html) or
                     re.search(r"(updated|published|modified)", text, re.I))
    entity = any(t in types for t in ("Organization", "LocalBusiness", "Person", "WebSite", "Article", "BlogPosting", "Product", "Service"))
    faq = "FAQPage" in types or len(q_headings) >= 2
    about_links = [l for l in internal if re.search(r"/(about|contact|team|author)", l, re.I)]
    robots_known = robots_txt is not None
    ai_blocked = []
    if robots_known:
        low = robots_txt.lower()
        for bot in AI_BOTS:
            m = re.search(rf"user-agent:\s*{re.escape(bot)}\s*\n(?:[^\n]*\n)*?\s*disallow:\s*/\s*(?:\n|$)", low)
            if m: ai_blocked.append(bot)

    def band(v, lo, hi, pts):
        return pts if lo <= v <= hi else (pts // 2 if v else 0)

    seo = [
        check("Title present, 30-60 chars", band(len(title), 30, 60, 12), 12, f"{len(title)} chars: {title!r}"),
        check("Meta description, 120-160 chars", band(len(desc), 120, 160, 12), 12, f"{len(desc)} chars"),
        check("Exactly one H1", 12 if len(h1) == 1 else (6 if h1 else 0), 12, f"{len(h1)} H1(s)"),
        check("Heading structure (H2+ present)", 8 if any(l == 2 for l, _ in p.headings) else 0, 8,
              f"{len(p.headings)} headings total"),
        check("Word count (600+ full, 300+ partial)", 16 if words >= 600 else (8 if words >= 300 else 0), 16,
              f"{words} words" + (" — thin content" if words < 300 else "")),
        check("Internal links (3+)", 10 if len(internal) >= 3 else (5 if internal else 0), 10, f"{len(internal)} internal, {len(external)} external"),
        check("Image alt text coverage", 8 if imgs == 0 or alt_ok == imgs else round(8 * alt_ok / imgs), 8,
              f"{alt_ok}/{imgs} images have alt text" if imgs else "no images"),
        check("Canonical URL", 6 if p.canonical else 0, 6, p.canonical or "missing"),
        check("Viewport meta", 4 if p.meta.get("viewport") else 0, 4, p.meta.get("viewport", "missing")),
        check("html lang attribute", 4 if p.lang else 0, 4, p.lang or "missing"),
        check("Valid JSON-LD schema", 8 if valid_ld else 0, 8, f"{valid_ld} valid block(s), types: {', '.join(types) or 'none'}"),
        check("HTTPS", 0, 0, "skipped (local file)") if is_https is None else
        check("HTTPS", 8 if is_https else 0, 8, "https" if is_https else "not https"),
        check("robots.txt reachable", 0, 0, "skipped (not checked)") if not robots_known else
        check("robots.txt reachable", 6 if robots_txt else 0, 6, "found" if robots_txt else "not found"),
    ]
    aeo = [
        check("Question-style headings (2+)", 16 if len(q_headings) >= 2 else (8 if q_headings else 0), 16,
              f"{len(q_headings)}: {'; '.join(q_headings[:3]) or 'none'}"),
        check("FAQPage schema or FAQ section", 16 if faq else 0, 16, "FAQPage" if "FAQPage" in types else ("question headings" if faq else "none")),
        check("Direct-answer opening paragraph (30-80 words)", 14 if 30 <= first_p_words <= 80 else (7 if first_p_words else 0), 14,
              f"first paragraph {first_p_words} words"),
        check("Scannable lists/tables", 12 if (p.lists + p.tables) >= 2 else (6 if (p.lists + p.tables) else 0), 12,
              f"{p.lists} lists, {p.tables} tables"),
        check("Clear heading hierarchy", 12 if len(h1) == 1 and any(l == 2 for l, _ in p.headings) else (6 if p.headings else 0), 12,
              f"{len(p.headings)} headings"),
        check("Meta description answers intent", band(len(desc), 120, 160, 10), 10, f"{len(desc)} chars"),
        check("Structured data types", 10 if types else 0, 10, ", ".join(types) or "none"),
        check("llms.txt present", 0, 0, "skipped (not checked)") if llms_txt is None else
        check("llms.txt present", 10 if llms_txt else 0, 10, "found" if llms_txt else "not found"),
    ]
    geo = [
        check("Entity schema (Organization/Person/Product/...)", 18 if entity else (8 if types else 0), 18, ", ".join(types) or "none"),
        check("About/contact/author links", 12 if about_links else 0, 12, f"{len(about_links)} found"),
        check("External citations (2+)", 14 if len(external) >= 2 else (7 if external else 0), 14, f"{len(external)} external links"),
        check("Concrete statistics in text (2+)", 14 if stats >= 2 else (7 if stats else 0), 14, f"{stats} statistic-like mentions"),
        check("Freshness signal (date/updated)", 12 if freshness else 0, 12, "found" if freshness else "none found"),
        check("Open Graph tags", 10 if p.meta.get("og:title") and p.meta.get("og:description") else (5 if p.meta.get("og:title") else 0), 10,
              "og:title+og:description" if p.meta.get("og:description") else "incomplete/missing"),
        check("llms.txt present", 0, 0, "skipped (not checked)") if llms_txt is None else
        check("llms.txt present", 10 if llms_txt else 0, 10, "found" if llms_txt else "not found"),
        check("AI crawlers not blocked in robots.txt", 0, 0, "skipped (robots.txt not checked)") if not robots_known else
        check("AI crawlers not blocked in robots.txt", 0 if ai_blocked else 10, 10,
              f"blocked: {', '.join(ai_blocked)}" if ai_blocked else "no AI bot fully blocked"),
    ]
    result = {
        "source": source, "title": title, "meta_description": desc,
        "word_count": words, "thin_content": words < 300,
        "headings": [{"level": l, "text": t} for l, t in p.headings],
        "internal_links": len(internal), "external_links": len(external),
        "images": imgs, "images_with_alt": alt_ok,
        "schema_types": types, "valid_jsonld_blocks": valid_ld,
        "robots_txt": (("found" if robots_txt else "not found") if robots_known else "not checked"),
        "llms_txt": ("found" if llms_txt else ("not found" if llms_txt is not None else "not checked")),
        "scores": {"seo": score(seo), "aeo": score(aeo), "geo": score(geo)},
        "checks": {"seo": seo, "aeo": aeo, "geo": geo},
        "note": "Explainable heuristic audit only; not a ranking guarantee. Verify findings by hand before acting.",
    }
    result["scores"]["overall"] = round(sum(result["scores"].values()) / 3)
    return result


def to_markdown(r):
    lines = [f"# SEO / AEO / GEO Audit — {r['source']}", "",
             f"**Overall: {r['scores']['overall']}/100** · SEO {r['scores']['seo']} · AEO {r['scores']['aeo']} · GEO {r['scores']['geo']}", "",
             f"- Title: {r['title'] or '(missing)'}",
             f"- Meta description: {r['meta_description'] or '(missing)'}",
             f"- Words: {r['word_count']}" + (" (**thin content**)" if r["thin_content"] else ""),
             f"- Links: {r['internal_links']} internal, {r['external_links']} external",
             f"- Schema types: {', '.join(r['schema_types']) or 'none'} ({r['valid_jsonld_blocks']} valid JSON-LD block(s))",
             f"- robots.txt: {r['robots_txt']} · llms.txt: {r['llms_txt']}", ""]
    for area in ("seo", "aeo", "geo"):
        lines += [f"## {area.upper()} — {r['scores'][area]}/100", "",
                  "| Check | Points | Status | Detail |", "|---|---|---|---|"]
        for c in r["checks"][area]:
            detail = str(c["detail"]).replace("|", "\\|")
            lines.append(f"| {c['check']} | {c['earned']}/{c['possible']} | {c['status']} | {detail} |")
        lines.append("")
    fixes = [c for area in ("seo", "aeo", "geo") for c in r["checks"][area] if c["status"] in ("fail", "warn")]
    lines += ["## Fix first (human review required)", ""]
    lines += [f"- **{c['check']}** — {c['detail']}" for c in fixes] or ["- Nothing flagged. Still read the page as a human before publishing changes."]
    lines += ["", f"_{r['note']}_", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audit a URL or local HTML file for SEO/AEO/GEO readiness.")
    ap.add_argument("input", help="https:// URL or path to an .html file")
    ap.add_argument("--format", choices=("md", "json", "both"), default="md")
    ap.add_argument("--out-md"); ap.add_argument("--out-json")
    ap.add_argument("--robots", help="local robots.txt path (file mode)")
    ap.add_argument("--llms", help="local llms.txt path (file mode)")
    ap.add_argument("--no-site-files", action="store_true", help="URL mode: skip robots.txt/llms.txt checks")
    ap.add_argument("--timeout", type=int, default=15)
    args = ap.parse_args(argv)

    if re.match(r"^https?://", args.input):
        try:
            html, final_url, _ = fetch(args.input, args.timeout)
        except (URLError, OSError, ValueError) as e:
            print(f"error: could not fetch {args.input}: {e}", file=sys.stderr); return 2
        origin = f"{urlparse(final_url).scheme}://{urlparse(final_url).netloc}"
        robots = llms = None
        if not args.no_site_files:
            robots = fetch_text(origin + "/robots.txt", args.timeout) or ""
            llms = fetch_text(origin + "/llms.txt", args.timeout) or ""
            result = audit_html(html, final_url, base_url=final_url,
                                robots_txt=robots, llms_txt=llms,
                                is_https=final_url.startswith("https://"))
            return emit(result, args)
        result = audit_html(html, final_url, base_url=final_url, is_https=final_url.startswith("https://"))
    else:
        path = Path(args.input)
        if not path.is_file():
            print(f"error: file not found: {path}", file=sys.stderr); return 2
        robots = Path(args.robots).read_text(errors="replace") if args.robots else None
        llms = Path(args.llms).read_text(errors="replace") if args.llms else None
        result = audit_html(path.read_text(errors="replace"), str(path), robots_txt=robots, llms_txt=llms)
    return emit(result, args)


def emit(result, args):
    md, js = to_markdown(result), json.dumps(result, indent=2, ensure_ascii=False)
    if args.out_md: Path(args.out_md).write_text(md)
    if args.out_json: Path(args.out_json).write_text(js + "\n")
    if args.format in ("md", "both") and not args.out_md: print(md)
    if args.format in ("json", "both") and not args.out_json: print(js)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

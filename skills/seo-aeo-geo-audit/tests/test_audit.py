import json, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit

RICH = """<!doctype html><html lang="en"><head>
<title>AI Automation Services for Growing Companies Guide</title>
<meta name="description" content="Learn how AI automation services help growing companies save time, cut manual work, and respond to customers faster with practical, measurable workflows today.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta property="og:title" content="AI Automation"><meta property="og:description" content="Guide">
<link rel="canonical" href="https://example.com/services/">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Example"}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage"}</script>
</head><body><h1>AI Automation Services</h1>
<p>AI automation connects your existing tools so routine work moves without manual copying, chasing, or waiting, while your team keeps approval control over every customer facing decision and every important business action taken daily.</p>
<h2>What is AI automation?</h2><p>It saved 40% of admin time and 12 hours weekly. Updated 2026-01-15.</p>
<h2>How does it work?</h2><ul><li>Map</li><li>Automate</li></ul><ol><li>Review</li></ol>
<img src="/a.png" alt="Workflow diagram">
<a href="/about">About</a><a href="/contact">Contact</a><a href="/services">Services</a>
<a href="https://schema.org">Schema</a><a href="https://www.w3.org">W3C</a>
""" + "<p>" + " ".join(["workflow"] * 650) + "</p></body></html>"

THIN = "<html><head><title>Hi</title></head><body><p>Hello.</p></body></html>"


class AuditTests(unittest.TestCase):
    def test_rich_page_scores_high(self):
        r = audit.audit_html(RICH, "rich.html", base_url="https://example.com/services/",
                             robots_txt="User-agent: *\nAllow: /\n", llms_txt="# Example\n", is_https=True)
        self.assertGreaterEqual(r["scores"]["seo"], 85)
        self.assertGreaterEqual(r["scores"]["aeo"], 80)
        self.assertGreaterEqual(r["scores"]["geo"], 80)
        self.assertFalse(r["thin_content"])
        self.assertIn("Organization", r["schema_types"])
        self.assertIn("FAQPage", r["schema_types"])
        self.assertEqual(r["internal_links"], 3)
        self.assertEqual(r["external_links"], 2)

    def test_thin_page_flagged_and_low(self):
        r = audit.audit_html(THIN, "thin.html")
        self.assertTrue(r["thin_content"])
        self.assertLess(r["scores"]["overall"], 40)
        self.assertEqual(r["schema_types"], [])

    def test_invalid_jsonld_not_counted(self):
        html = '<html><head><script type="application/ld+json">{oops</script></head><body><h1>x</h1></body></html>'
        r = audit.audit_html(html, "x.html")
        self.assertEqual(r["valid_jsonld_blocks"], 0)

    def test_ai_bot_block_detected(self):
        r = audit.audit_html(RICH, "r", robots_txt="User-agent: GPTBot\nDisallow: /\n", llms_txt="")
        geo = {c["check"]: c for c in r["checks"]["geo"]}
        self.assertEqual(geo["AI crawlers not blocked in robots.txt"]["status"], "fail")
        self.assertIn("gptbot", geo["AI crawlers not blocked in robots.txt"]["detail"])

    def test_local_file_skips_https_not_fails(self):
        r = audit.audit_html(RICH, "rich.html")
        https = [c for c in r["checks"]["seo"] if c["check"] == "HTTPS"][0]
        self.assertEqual(https["status"], "skipped")

    def test_markdown_and_cli(self):
        with tempfile.TemporaryDirectory() as d:
            page = Path(d) / "page.html"; page.write_text(RICH)
            out_json = Path(d) / "r.json"; out_md = Path(d) / "r.md"
            script = Path(__file__).resolve().parents[1] / "scripts" / "audit.py"
            proc = subprocess.run([sys.executable, str(script), str(page),
                                   "--out-json", str(out_json), "--out-md", str(out_md)],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(out_json.read_text())
            self.assertIn("overall", data["scores"])
            md = out_md.read_text()
            self.assertIn("SEO / AEO / GEO Audit", md)
            self.assertIn("Fix first", md)

    def test_missing_file_errors(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "audit.py"
        proc = subprocess.run([sys.executable, str(script), "/no/such/file.html"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()

import csv, io, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qualify as q

LEADS = [
    {"company": "Acme Ltd", "website": "https://acme.example.com", "email": "sara.khan@acme.example.com",
     "role": "Founder", "country": "United Kingdom"},
    {"company": "Acme Ltd", "website": "https://acme.example.com", "email": "sara.khan@acme.example.com",
     "role": "Founder", "country": "United Kingdom"},  # duplicate
    {"company": "Beta Shop", "website": "beta.example.com", "email": "info@beta.example.com",
     "role": "", "country": "Pakistan"},
    {"company": "Gamma", "website": "", "email": "someone@gmail.com", "role": "Intern", "country": ""},
    {"company": "Opted Out Co", "website": "https://opted.example.com", "email": "boss@opted.example.com",
     "role": "CEO", "country": "United States"},
    {"company": "No Email Co", "website": "https://noemail.example.com", "email": "",
     "role": "Director", "country": "UAE"},
]


class QualifyTests(unittest.TestCase):
    def test_ranking_dedupe_and_exclusion(self):
        ranked, excluded, dupes = q.qualify(LEADS, ({"boss@opted.example.com"}, set()),
                                            ("United Kingdom", "UAE"))
        self.assertEqual(dupes, 1)
        self.assertEqual(len(excluded), 1)
        self.assertEqual(ranked[0]["company"], "Acme Ltd")
        self.assertEqual(ranked[0]["tier"], "A")
        self.assertNotIn("Opted Out Co", [r["company"] for r in ranked])
        scores = [r["score"] for r in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_domain_exclusion(self):
        ranked, excluded, _ = q.qualify(LEADS, (set(), {"beta.example.com"}))
        self.assertIn("Beta Shop", [e["company"] for e in excluded])

    def test_no_email_guessing(self):
        ranked, _, _ = q.qualify(LEADS)
        no_email = [r for r in ranked if r["company"] == "No Email Co"][0]
        self.assertEqual(no_email["email"], "")
        self.assertIn("do not guess", no_email["reasons"])

    def test_inbox_quality_ordering(self):
        base = {"company": "X", "website": "https://x.example.com", "role": "Manager", "country": "UK"}
        named, *_ = q.score_lead({**base, "email": "ali.raza@x.example.com"})
        role_inbox, *_ = q.score_lead({**base, "email": "info@x.example.com"})
        free, *_ = q.score_lead({**base, "email": "ali.raza@gmail.com"})
        disposable, *_ = q.score_lead({**base, "email": "ali@mailinator.com"})
        invalid, *_ = q.score_lead({**base, "email": "not-an-email"})
        self.assertGreater(named, role_inbox)
        self.assertGreater(role_inbox, free)
        self.assertGreater(free, disposable)
        self.assertEqual(disposable, invalid)

    def test_decision_maker_beats_junior(self):
        base = {"company": "X", "website": "x.example.com", "email": "a.b@x.example.com", "country": "UK"}
        self.assertGreater(q.score_lead({**base, "role": "CEO"})[0],
                           q.score_lead({**base, "role": "Intern"})[0])

    def test_flexible_headers_and_cli(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "leads.csv"
            src.write_text("Company Name,URL,Email Address,Job Title,Country\n"
                           "Acme,https://acme.example.com,sara@acme.example.com,Founder,United Kingdom\n"
                           "Beta,beta.example.com,info@beta.example.com,,Pakistan\n")
            excl = Path(d) / "optout.txt"; excl.write_text("# opted out\nbeta.example.com\n")
            out_csv, out_md = Path(d) / "out.csv", Path(d) / "out.md"
            script = Path(__file__).resolve().parents[1] / "scripts" / "qualify.py"
            proc = subprocess.run([sys.executable, str(script), str(src), "--exclude", str(excl),
                                   "--out-csv", str(out_csv), "--out-md", str(out_md)],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            rows = list(csv.DictReader(io.StringIO(out_csv.read_text())))
            self.assertEqual([r["company"] for r in rows], ["Acme"])
            md = out_md.read_text()
            self.assertIn("Excluded by opt-out list: 1", md)
            self.assertIn("No email addresses were guessed", md)


if __name__ == "__main__":
    unittest.main()

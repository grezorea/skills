import csv, io, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import keywords as kw


class KeywordTests(unittest.TestCase):
    def test_expansion_covers_modes_and_dedupes(self):
        rows = kw.research(["ai automation"])
        sources = {r["source"] for r in rows}
        self.assertTrue({"seed", "modifier", "question", "long-tail"} <= sources)
        names = [r["keyword"] for r in rows]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreater(len(rows), 40)

    def test_volume_never_invented(self):
        rows = kw.research(["seo audit"])
        self.assertTrue(all(r["search_volume"] == "not measured" for r in rows))
        self.assertNotRegex(kw.to_csv(rows), r"search_volume[^\n]*\d")
        self.assertIn("not measured", kw.to_markdown(rows, ["seo audit"]))

    def test_intent_classification(self):
        self.assertEqual(kw.intent("ai automation pricing"), "transactional")
        self.assertEqual(kw.intent("best ai automation agency"), "commercial")
        self.assertEqual(kw.intent("what is ai automation"), "informational")
        self.assertEqual(kw.intent("how to choose ai automation"), "informational")

    def test_difficulty_is_labelled_heuristic(self):
        label, pts = kw.difficulty("ai automation")
        self.assertIn("heuristic", label)
        long_label, long_pts = kw.difficulty("how to improve ai automation without hiring more staff")
        self.assertLess(long_pts, pts)

    def test_target_page_by_intent(self):
        self.assertIn("/blog/", kw.target_page("what is ai automation", "ai automation"))
        self.assertIn("/services/", kw.target_page("ai automation pricing", "ai automation"))

    def test_clusters_and_csv_roundtrip(self):
        rows = kw.research(["lead generation", "seo audit"])
        self.assertTrue(all(r["cluster"] for r in rows))
        parsed = list(csv.DictReader(io.StringIO(kw.to_csv(rows))))
        self.assertEqual(len(parsed), len(rows))
        self.assertEqual(parsed[0]["search_volume"], "not measured")

    def test_modes_filter_and_limit(self):
        rows = kw.research(["ai automation"], modes=("questions",), limit=5)
        self.assertLessEqual(len(rows), 5)
        self.assertTrue(all(r["source"] in ("seed", "question") for r in rows))

    def test_cli_writes_files_offline(self):
        with tempfile.TemporaryDirectory() as d:
            out_csv, out_md = Path(d) / "k.csv", Path(d) / "k.md"
            script = Path(__file__).resolve().parents[1] / "scripts" / "keywords.py"
            proc = subprocess.run([sys.executable, str(script), "ai automation",
                                   "--out-csv", str(out_csv), "--out-md", str(out_md)],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("not measured", out_csv.read_text())
            self.assertIn("Keyword Research", out_md.read_text())


if __name__ == "__main__":
    unittest.main()

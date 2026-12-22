import json, subprocess, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import tool

class TestSkill(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "examples/input.json").read_text())
    def test_run_shape(self):
        r = tool.run(self.data["records"], self.data.get("compare_records"))
        self.assertEqual(r["records_in"], len(self.data["records"]))
        self.assertIn("guardrails", r)
    def test_missing_never_invented(self):
        self.assertTrue(tool.missing({}))
    def test_cli_help_and_example(self):
        ok = subprocess.run([sys.executable, str(HERE / "scripts/tool.py"),
            str(HERE / "examples/input.json")], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("guardrails", ok.stdout)
if __name__ == "__main__":
    unittest.main()

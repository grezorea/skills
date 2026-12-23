"""Tests for Real-Estate Agency Calculator: normal, edge and invalid-input cases."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import domain, engine, tool  # noqa: E402


class TestRealEstateAgencyCalculator(unittest.TestCase):
    def setUp(self):
        self.normal = json.loads((HERE / "examples/input.json").read_text())
        self.edge = json.loads((HERE / "examples/edge.json").read_text())

    def test_normal_run_shape(self):
        result = tool.run(self.normal["records"],
                          self.normal.get("compare_records"))
        self.assertEqual(result["records_in"], len(self.normal["records"]))
        self.assertIn("guardrails", result)
        self.assertEqual(result["algorithm"], "calculate")

    def test_edge_records_never_crash_or_invent(self):
        result = tool.run(self.edge["records"], self.edge.get("compare_records"))
        self.assertEqual(result["records_in"], len(self.edge["records"]))
        self.assertTrue(tool.missing({}))
        self.assertEqual(domain.missing_fields("junk"),
                         domain.SPEC["required"])

    def test_domain_rule_fires(self):
        severities = [domain.assess(r)[0] for r in self.normal["records"]]
        self.assertIn(3, severities)  # worst sample record is blocked
        self.assertIn(0, severities)  # best sample record is clean

    def test_empty_input(self):
        result = tool.run([], [])
        self.assertEqual(result["records_in"], 0)

    def test_cli_example_and_edge(self):
        for name in ("input.json", "edge.json"):
            ok = subprocess.run(
                [sys.executable, str(HERE / "scripts/tool.py"),
                 str(HERE / "examples" / name)],
                capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("guardrails", ok.stdout)

    def test_cli_invalid_json_exits_2(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as handle:
            handle.write("{not json")
            path = handle.name
        bad = subprocess.run([sys.executable, str(HERE / "scripts/tool.py"),
                              path], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("error:", bad.stderr)

    def test_cli_wrong_shape_exits_2(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as handle:
            json.dump({"records": "not-a-list"}, handle)
            path = handle.name
        bad = subprocess.run([sys.executable, str(HERE / "scripts/tool.py"),
                              path], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()

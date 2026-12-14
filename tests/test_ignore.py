"""--ignore leaves rules out of the report and the exit code, in every format."""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from openapi_sentinel import cli  # noqa: E402

FIX = ROOT / "fixtures"
WEAK = str(FIX / "offer-api-weak.json")
V1, V2 = str(FIX / "offer-api-v1.json"), str(FIX / "offer-api-v2.json")


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), patch.object(cli, "_extra_rules", return_value=[]):
        try:
            code = cli.main(list(argv))
        except SystemExit as stop:  # argparse rejects bad values with exit 2
            code = stop.code
    return code, out.getvalue(), err.getvalue()


def rules(output):
    return {item["rule"] for item in json.loads(output)}


class IgnoreTests(unittest.TestCase):
    def test_lint_rules_are_left_out(self):
        _, out, _ = run("--format", "json", "--ignore", "S006,S008", "lint", WEAK)
        self.assertEqual(rules(out), {"S001", "S002", "S003", "S004", "S005", "S007"})

    def test_ignoring_the_only_error_rule_changes_the_exit_code(self):
        self.assertEqual(run("lint", WEAK)[0], 1)
        self.assertEqual(run("--ignore", "S001", "lint", WEAK)[0], 0)  # the other weak findings are warnings and infos
        self.assertEqual(run("--ignore", "S001", "lint", WEAK, "--fail-on", "warn")[0], 1)

    def test_diff_rules_are_left_out_and_exit_follows(self):
        _, out, _ = run("--format", "json", "--ignore", "D005", "--ignore", "D006", "diff", V1, V2)
        self.assertEqual(rules(out), {"D001", "D003", "D004"})
        self.assertEqual(run("--ignore", "D001,D003,D004,D005,D006", "diff", V1, V2)[:2], (0, "No breaking change found.\n"))

    def test_sarif_results_are_filtered(self):
        _, out, _ = run("--format", "sarif", "--ignore", "D005", "diff", V1, V2)
        self.assertNotIn("D005", {r["ruleId"] for r in json.loads(out)["runs"][0]["results"]})

    def test_lowercase_spaces_and_unknown_prefixes_are_accepted(self):
        self.assertEqual(run("--ignore", " s001 , x042", "lint", WEAK)[0], 0)

    def test_malformed_values_are_rejected(self):
        for value in ("", ",", "S-001", "all", "S001;D001"):
            with self.subTest(value=value):
                code, _, err = run("--ignore", value, "lint", WEAK)
                self.assertEqual(code, 2)
                self.assertIn("expected rule ids", err)


if __name__ == "__main__":
    unittest.main()

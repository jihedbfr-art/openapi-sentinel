"""The recorded TMF620 comparison stays consistent with the pages that quote it.

The replay itself needs the network (tools/replay_reference.py); this test does not.
"""
from collections import Counter
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = ROOT / "tools" / "reference" / "tmf620-4.0.0-4.1.0.json"


class ReferenceComparisonTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(EXPECTED.read_text(encoding="utf-8"))

    def test_counts_match_findings(self):
        counts = Counter(rule for rule, _, _ in self.data["findings"])
        self.assertEqual(dict(counts), self.data["counts"])
        self.assertEqual(len(self.data["findings"]), len({tuple(f) for f in self.data["findings"]}))

    def test_both_languages_quote_the_recorded_totals(self):
        total = len(self.data["findings"])
        operations = len({where for _, where, _ in self.data["findings"]})
        for name, pattern in (("conventions.md", r"reports (\d+) findings over (\d+) operations"),
                              ("conventions.fr.md", r"renvoie (\d+) constats sur (\d+) opérations")):
            with self.subTest(page=name):
                text = (ROOT / "docs" / name).read_text(encoding="utf-8")
                found = re.search(pattern, text)
                self.assertIsNotNone(found)
                self.assertEqual((int(found.group(1)), int(found.group(2))), (total, operations))
                for rule, count in self.data["counts"].items():
                    self.assertRegex(text, rf"\| {rule} \| {count} \|")


if __name__ == "__main__":
    unittest.main()

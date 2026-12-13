"""Every rule has an English and a French page, listed in the index, and their relative links resolve."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from openapi_sentinel.diff import BREAKING  # noqa: E402
from openapi_sentinel.rules import MESSAGES  # noqa: E402

PAGES = ROOT / "docs" / "rules"
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


class RulePagesTests(unittest.TestCase):
    def test_each_rule_has_two_pages_listed_in_both_indexes(self):
        english, french = (PAGES / "README.md").read_text(encoding="utf-8"), (PAGES / "README.fr.md").read_text(encoding="utf-8")
        for rule in sorted(MESSAGES) + sorted(BREAKING):
            with self.subTest(rule=rule):
                self.assertTrue((PAGES / f"{rule}.md").is_file())
                self.assertTrue((PAGES / f"{rule}.fr.md").is_file())
                self.assertIn(f"]({rule}.md)", english)
                self.assertIn(f"]({rule}.fr.md)", french)
                self.assertIn(f"--ignore {rule}", (PAGES / f"{rule}.md").read_text(encoding="utf-8"))

    def test_relative_links_resolve(self):
        for page in sorted(PAGES.glob("*.md")):
            for target in LINK.findall(page.read_text(encoding="utf-8")):
                if "://" in target:
                    continue
                with self.subTest(page=page.name, target=target):
                    self.assertTrue((page.parent / target).resolve().exists())


if __name__ == "__main__":
    unittest.main()

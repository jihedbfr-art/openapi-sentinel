"""Directory, glob and pre-commit inputs for lint."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openapi_sentinel.cli import main  # noqa: E402

WEAK = ROOT / "fixtures" / "offer-api-weak.json"


def run(*arguments):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(arguments))
    return code, out.getvalue(), err.getvalue()


class InputTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "sub").mkdir()
        shutil.copy(WEAK, self.root / "sub" / "b.json")
        shutil.copy(WEAK, self.root / "a.json")
        (self.root / "package.json").write_text('{"name": "x"}', encoding="utf-8")

    def test_directory_is_walked_in_order_and_other_files_are_skipped(self):
        code, out, err = run("--format", "json", "lint", str(self.root))
        files = [row["file"] for row in json.loads(out)]
        self.assertEqual(code, 1)
        self.assertEqual(files, sorted(files, key=lambda f: Path(f).as_posix()))
        self.assertEqual({Path(f).name for f in files}, {"a.json", "b.json"})
        self.assertIn("warning: skipped", err)

    def test_exclude_and_glob(self):
        for arguments in (["lint", str(self.root), "--exclude", "sub/*"], ["lint", str(self.root / "a*.json")]):
            _, out, _ = run("--format", "json", *arguments)
            self.assertEqual({Path(row["file"]).name for row in json.loads(out)}, {"a.json"}, arguments)

    def test_explicit_invalid_file_stays_an_error(self):
        self.assertEqual(run("lint", str(self.root / "a.json"), str(self.root / "package.json"))[0], 2)

    def test_nothing_to_check_is_an_error_not_a_pass(self):
        self.assertEqual(run("lint", str(self.root), "--exclude", "*")[0], 2)
        self.assertEqual(run("lint", str(self.root / "*.nothing"))[0], 2)

    def test_single_file_output_is_unchanged(self):
        _, out, _ = run("--format", "json", "lint", str(WEAK))
        self.assertNotIn("file", json.loads(out)[0])

    def test_sarif_keeps_one_location_per_file(self):
        _, out, _ = run("--format", "sarif", "lint", str(self.root))
        results = json.loads(out)["runs"][0]["results"]
        uris = {r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] for r in results}
        self.assertEqual({uri.rsplit("/", 1)[-1] for uri in uris}, {"a.json", "b.json"})

    def test_hook_definition(self):
        hooks = (ROOT / ".pre-commit-hooks.yaml").read_text(encoding="utf-8")
        self.assertIn("- id: openapi-sentinel-lint\n", hooks)
        self.assertIn("entry: openapi-sentinel lint\n", hooks)
        pattern = re.search(r"files: '(.*)'", hooks).group(1)
        self.assertTrue(re.search(pattern, "api/openapi.yaml"))
        self.assertFalse(re.search(pattern, "package.json"))


if __name__ == "__main__":
    unittest.main()

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openapi_sentinel import __version__  # noqa: E402


def run(*args):
    """Run the CLI as a child whose pipes default to cp1252, as redirected output does on Windows."""
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
    return subprocess.run([sys.executable, "-m", "openapi_sentinel", *args], env=env, capture_output=True)


class CliOutputTests(unittest.TestCase):
    def test_french_reports_are_utf8(self):
        for fmt in ("text", "json", "md", "sarif"):
            result = run("--lang", "fr", "--format", fmt, "lint", str(ROOT / "fixtures/offer-api-weak.json"))
            self.assertEqual(result.returncode, 1, fmt)
            self.assertIn("opération", result.stdout.decode("utf-8"), fmt)

    def test_path_outside_cp1252_is_reported(self):
        path = "/طلب"
        spec = {"openapi": "3.0.3", "info": {"title": "t", "version": "1"},
                "paths": {path: {"get": {"responses": {"200": {"description": "ok"}}}}}}
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "spec.json"
            file.write_text(json.dumps(spec), encoding="utf-8")
            result = run("lint", str(file))
        self.assertNotEqual(result.returncode, 2, result.stderr)
        self.assertIn(path, result.stdout.decode("utf-8"))

    def test_version(self):
        result = run("--version")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.decode("utf-8").strip(), f"openapi-sentinel {__version__}")

"""Replay the TMF620 4.0.0 -> 4.1.0 comparison quoted in docs/conventions.md.

Downloads the two public Swagger files at a pinned commit, checks their SHA-256,
runs `diff` and compares every finding with tools/reference/tmf620-4.0.0-4.1.0.json.
Nothing from the two files is stored in this repository; only the findings are.

    python tools/replay_reference.py              # download, compare, exit 1 on any difference
    python tools/replay_reference.py --dir DIR    # use files already saved in DIR
    python tools/replay_reference.py --write      # rewrite the expected file after a deliberate change
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from openapi_sentinel.core import load  # noqa: E402
from openapi_sentinel.diff import compare  # noqa: E402

COMMIT = "24e69f3026f2b514baa27d7206540fc7b55bcb45"
BASE = f"https://raw.githubusercontent.com/tmforum-apis/TMF620_ProductCatalog/{COMMIT}/"
FILES = {
    "old": ("TMF620-ProductCatalog-v4.0.0.swagger.json", "396dc8b9c9d6208851cda8fb5224dce5b10e65c293d19bc6bf84b1b7936fed84"),
    "new": ("TMF620-ProductCatalog-v4.1.0.swagger.json", "10db69222fcdbeb7e99b423af3e83953bcacc832278af944016cdc05a5ed60cc"),
}
EXPECTED = ROOT / "tools" / "reference" / "tmf620-4.0.0-4.1.0.json"


def fetch(directory):
    paths = {}
    for role, (name, digest) in FILES.items():
        path = directory / name
        if not path.exists():
            with urllib.request.urlopen(BASE + name, timeout=60) as response:
                path.write_bytes(response.read())
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            sys.exit(f"error: {name} has SHA-256 {actual}, expected {digest}; the pinned file changed or the download is incomplete")
        paths[role] = path
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, default=ROOT / "build" / "reference",
                        help="where the two files are saved (default: build/reference)")
    parser.add_argument("--write", action="store_true", help="rewrite the expected findings instead of comparing")
    args = parser.parse_args(argv)
    args.dir.mkdir(parents=True, exist_ok=True)
    paths = fetch(args.dir)
    changes = compare(load(paths["old"]), load(paths["new"]))
    got = [[c.rule, c.where, c.detail] for c in changes]
    counts = Counter(c.rule for c in changes)
    summary = f"{len(got)} findings over {len({c.where for c in changes})} operations: " + \
        ", ".join(f"{rule} {counts[rule]}" for rule in sorted(counts))
    if args.write:
        lines = ",\n".join("  " + json.dumps(f, ensure_ascii=False) for f in got)
        EXPECTED.write_text(f'{{"commit": "{COMMIT}",\n "counts": {json.dumps(dict(sorted(counts.items())))},\n'
                            f' "findings": [\n{lines}\n]}}\n', encoding="utf-8")
        print("written:", summary)
        return 0
    expected = json.loads(EXPECTED.read_text(encoding="utf-8"))["findings"]
    missing = [f for f in expected if f not in got]
    extra = [f for f in got if f not in expected]
    for label, items in (("missing", missing), ("unexpected", extra)):
        for rule, where, detail in items:
            print(f"{label}: {rule} {where} {detail}")
    print(summary)
    if missing or extra:
        print(f"error: {len(missing)} expected findings missing, {len(extra)} unexpected", file=sys.stderr)
        return 1
    print("reference comparison matches", EXPECTED.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())

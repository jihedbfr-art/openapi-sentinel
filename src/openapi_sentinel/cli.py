"""Command line: openapi-sentinel lint FILE | diff OLD NEW."""
import argparse
from functools import lru_cache
import json
import re
import sys
from importlib import metadata

from . import __version__
from .core import SentinelError, load
from .diff import compare
from .rules import ERROR, WARN, lint
from .sarif import report

PACK_GROUP = "openapi_sentinel.rule_packs"  # extension point: installed packs may add rule functions

LABELS = {
    "en": {"break": "BREAKING", "lint_head": "| Rule | Severity | Where | Message |", "diff_head": "| Rule | Where | Change |",
           "none_lint": "No findings.", "none_diff": "No breaking change found."},
    "fr": {"break": "RUPTURE", "lint_head": "| Règle | Gravité | Où | Message |", "diff_head": "| Règle | Où | Changement |",
           "none_lint": "Aucun constat.", "none_diff": "Aucune rupture détectée."},
}


def _extra_rules():
    rules = []
    for entry in metadata.entry_points(group=PACK_GROUP):
        try:
            rules.extend(entry.load())
        except Exception as error:  # a broken third-party pack must not hide the core result
            print(f"warning: rule pack {entry.name} ignored ({error})", file=sys.stderr)
    return rules


def _emit_lint(findings, args):
    if args.format == "sarif":
        print(json.dumps(report(findings, args.file, args.lang), ensure_ascii=False))
    elif args.format == "json":
        print(json.dumps([{"rule": f.rule, "severity": f.severity, "where": f.where,
                           "message": f.message(args.lang)} for f in findings], ensure_ascii=False, indent=2))
    elif args.format == "md":
        print(LABELS[args.lang]["lint_head"] + "\n|---|---|---|---|")
        for f in findings:
            print(f"| {f.rule} | {f.severity} | `{f.where}` | {f.message(args.lang)} |")
    else:
        for f in findings:
            print(f"{f.severity.upper():5} {f.rule} {f.where}: {f.message(args.lang)}")
        if not findings:
            print(LABELS[args.lang]["none_lint"])


def _emit_diff(changes, args):
    if args.format == "sarif":
        print(json.dumps(report(changes, args.new, args.lang, old=args.old), ensure_ascii=False))
    elif args.format == "json":
        print(json.dumps([{"rule": c.rule, "where": c.where, "detail": c.detail,
                           "message": c.message(args.lang)} for c in changes], ensure_ascii=False, indent=2))
    elif args.format == "md":
        print(LABELS[args.lang]["diff_head"] + "\n|---|---|---|")
        for c in changes:
            print(f"| {c.rule} | `{c.where}` | {c.message(args.lang)} |")
    else:
        for c in changes:
            print(f"{LABELS[args.lang]['break']} {c.rule} {c.where}: {c.message(args.lang)}")
        if not changes:
            print(LABELS[args.lang]["none_diff"])


def _rule_ids(text):
    """--ignore value: comma-separated rule ids such as S006,D007 (any prefix, so rule packs work too)."""
    ids = {part.strip().upper() for part in text.split(",") if part.strip()}
    bad = sorted(i for i in ids if not re.fullmatch(r"[A-Z]+[0-9]+", i))
    if not ids or bad:
        raise argparse.ArgumentTypeError(f"expected rule ids such as S006,D007, got {text!r}")
    return ids


@lru_cache(maxsize=1)
def _parser():
    parser = argparse.ArgumentParser(prog="openapi-sentinel", description="Lint and compare OpenAPI/Swagger descriptions. Offline, no network.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--lang", choices=("en", "fr"), default="en")
    parser.add_argument("--format", choices=("text", "json", "md", "sarif"), default="text")
    parser.add_argument("--ignore", type=_rule_ids, action="append", default=[], metavar="RULES",
                        help="comma-separated rule ids left out of the report and the exit code, e.g. S006,D007; repeatable")
    sub = parser.add_subparsers(dest="command", required=True)
    p_lint = sub.add_parser("lint", help="check conventions")
    p_lint.add_argument("file")
    p_lint.add_argument("--fail-on", choices=("error", "warn", "never"), default="error")
    p_diff = sub.add_parser("diff", help="list breaking changes between two versions")
    p_diff.add_argument("old")
    p_diff.add_argument("new")
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # redirected output defaults to the ANSI code page on Windows
        if hasattr(stream, "reconfigure"):  # a caller may have swapped in a StringIO
            stream.reconfigure(encoding="utf-8")
    parser = _parser()
    args = parser.parse_args(argv)
    ignored = set().union(*args.ignore)
    try:
        if args.command == "lint":
            findings = [f for f in lint(load(args.file), _extra_rules()) if f.rule not in ignored]
            _emit_lint(findings, args)
            bad = {"error": (ERROR,), "warn": (ERROR, WARN), "never": ()}[args.fail_on]
            return 1 if any(f.severity in bad for f in findings) else 0
        changes = [c for c in compare(load(args.old), load(args.new)) if c.rule not in ignored]
        _emit_diff(changes, args)
        return 1 if changes else 0
    except SentinelError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except (TypeError, AttributeError, KeyError, ValueError) as error:  # structure the checks cannot walk
        print(f"error: malformed description ({type(error).__name__}: {error})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

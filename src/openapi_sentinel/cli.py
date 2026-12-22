"""Command line: openapi-sentinel lint PATH [PATH ...] | diff OLD NEW."""
import argparse
from fnmatch import fnmatch
from functools import lru_cache
from glob import glob
import json
import re
import sys
from importlib import metadata
from pathlib import Path

from . import __version__
from .core import SentinelError, load
from .diff import compare
from .rules import ERROR, WARN, lint
from .sarif import report

PACK_GROUP = "openapi_sentinel.rule_packs"  # extension point: installed packs may add rule functions
SUFFIXES = (".json", ".yaml", ".yml")

LABELS = {
    "en": {"break": "BREAKING", "file": "File", "lint_head": "| Rule | Severity | Where | Message |", "diff_head": "| Rule | Where | Change |",
           "none_lint": "No findings.", "none_diff": "No breaking change found."},
    "fr": {"break": "RUPTURE", "file": "Fichier", "lint_head": "| Règle | Gravité | Où | Message |", "diff_head": "| Règle | Où | Changement |",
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


def _emit_lint(results, many, args):
    """`results` is [(file, findings)]. The file is shown only when the input is more than one plain file."""
    rows = [(name, f) for name, findings in results for f in findings]
    if args.format == "sarif":
        reports = [report(findings, name, args.lang) for name, findings in results]
        merged = reports[0]
        driver = merged["runs"][0]["tool"]["driver"]
        rules = {rule["id"]: rule for one in reports for rule in one["runs"][0]["tool"]["driver"]["rules"]}
        driver["rules"] = [rules[key] for key in sorted(rules)]
        merged["runs"][0]["results"] = [r for one in reports for r in one["runs"][0]["results"]]
        print(json.dumps(merged, ensure_ascii=False))
    elif args.format == "json":
        print(json.dumps([{**({"file": str(name)} if many else {}), "rule": f.rule, "severity": f.severity,
                           "where": f.where, "message": f.message(args.lang)} for name, f in rows],
                         ensure_ascii=False, indent=2))
    elif args.format == "md":
        head = LABELS[args.lang]["lint_head"]
        if many:
            head = f"| {LABELS[args.lang]['file']} {head}"
        print(head + "\n|---|---|---|---|" + ("---|" if many else ""))
        for name, f in rows:
            prefix = f"| {name} " if many else ""
            print(f"{prefix}| {f.rule} | {f.severity} | `{f.where}` | {f.message(args.lang)} |")
    else:
        for name, f in rows:
            prefix = f"{name} " if many else ""
            print(f"{f.severity.upper():5} {f.rule} {prefix}{f.where}: {f.message(args.lang)}")
        if not rows:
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


def _inputs(names, excluded):
    """Expand directories and glob patterns to (path, found) pairs, sorted and without duplicates.

    `found` is True for a file met while walking a directory: the caller may skip it with a warning.
    """
    out = {}
    for name in names:
        if Path(name).is_dir():
            matches = [(p, p.relative_to(name).as_posix(), True) for p in Path(name).rglob("*")
                       if p.is_file() and p.suffix.lower() in SUFFIXES]
        elif not Path(name).exists() and any(c in name for c in "*?["):
            matches = [(Path(p), Path(p).as_posix(), False) for p in glob(name, recursive=True) if Path(p).is_file()]
            if not matches:
                raise ValueError(f"no file matches {name}")
        else:
            out[Path(name)] = False  # named explicitly: never excluded, errors are not skipped
            continue
        for path, relative, found in matches:
            if not any(fnmatch(relative, pattern) or fnmatch(path.as_posix(), pattern) for pattern in excluded):
                out[path] = out.get(path, True) and found
    return sorted(out.items(), key=lambda item: item[0].as_posix())


def _lint_paths(args, ignored):
    results, extra = [], _extra_rules()
    for path, found in _inputs(args.paths, args.exclude):
        try:
            findings = lint(load(path), extra)
        except (SentinelError, TypeError, AttributeError, KeyError, ValueError) as error:
            if not found:
                raise
            print(f"warning: skipped {path}: {error}", file=sys.stderr)
            continue
        results.append((path, [f for f in findings if f.rule not in ignored]))
    if not results:
        raise SentinelError("no OpenAPI/Swagger description found in " + ", ".join(args.paths))
    return results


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
    p_lint.add_argument("paths", nargs="+", metavar="PATH", help="file, directory or glob pattern")
    p_lint.add_argument("--exclude", action="append", default=[], metavar="PATTERN",
                        help="glob pattern of files to leave out of directories and patterns; repeatable")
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
            results = _lint_paths(args, ignored)
            many = len(args.paths) > 1 or str(results[0][0]) != str(Path(args.paths[0]))
            _emit_lint(results, many, args)
            findings = [f for _, found in results for f in found]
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

# Changelog

## Unreleased

- `lint` accepts several files, directories and glob patterns, with `--exclude`. Output for a single file is unchanged. A run that checks nothing exits 2.
- `.pre-commit-hooks.yaml` defines the `openapi-sentinel-lint` hook. The hook was not run with pre-commit itself. 100 tests.

## 0.3.0

- Reports and error messages are written as UTF-8, also when redirected on Windows. Before, French reports came out in the system code page (invalid JSON and SARIF files), and a path with characters outside it stopped the run with exit 2.
- `--version` prints the installed version.
- The source distribution no longer ships `tests/`, which could not run without the fixtures and tools of the repository.
- `docs/comparison.md` (EN/FR): oasdiff 1.45.0 was run on the TMF620 pair and on the minimal Swagger 2.0 pair; both give the same result as 1.44.0. The page no longer says it was not run. The array, `$ref`, `produces` and charset variants were not repeated. Documentation only.
- Packaging: the licence is now the SPDX expression `Apache-2.0` with `license-files` for `LICENSE` and `NOTICE.md`, so the build no longer warns about the deprecated licence table. Needs `setuptools>=77`. The built metadata shows `License-Expression: Apache-2.0`; `twine check --strict` passes.
- Composite GitHub Action for lint/diff and SARIF reports, with an isolated Python environment and workspace path checks.
- Runner tests and Ubuntu/Windows integration workflow; EN/FR guide with commit-pinned examples.
- `tools/replay_reference.py` replays the TMF620 4.0.0 to 4.1.0 comparison against a recorded list of 108 findings; the conventions page now gives the exact split (32 D005, 76 D006, 44 of them in request bodies) instead of calling them all response fields. 55 tests.
- Three `diff` rules: request input removed (D007), response field no longer required (D008), enum values changed (D009: a request value no longer accepted or a new restriction; a response value that may now be returned or an enum dropped). A documented and tested position on `oneOf`/`anyOf`. The TMF620 replay now gives 174 findings (62 D007, 4 D008, D005 and D006 unchanged). The mutation corpus now ends with 2,370 exit-1 calls instead of 1,950. 80 tests.
- `--ignore RULES` (and the Action input `ignore`) leaves rules out of the report and the exit code, for `lint` and `diff`. 88 tests.
- One page per rule in `docs/rules/` (EN/FR) for S001–S008 and D001–D006, with an example output, known false positives and how to turn the rule off, plus an index. A test checks that every rule has both pages and that their links resolve. 90 tests.
- `docs/comparison.md` (EN/FR): a measured comparison with oasdiff 1.44.0 on TMF620 4.0.0 to 4.1.0. oasdiff reports 278 request-side changes and none on responses for these Swagger 2.0 files; Sentinel reports 174. Documentation only.

[Version française](CHANGELOG.fr.md)

## 0.2.1

Added a deterministic robustness check: 3,000 fixture mutations and 9,000 CLI calls across lint, diff in both directions, all four output formats and both languages. It covers key deletion, value replacement, list duplication, object clearing and JSON truncation, and requires readable errors without tracebacks. No unhandled exception was found in this corpus. See [mutation coverage](docs/mutations.md).

Reuse the CLI parser and per-report file URIs; emit SARIF without indentation while preserving its JSON structure.

## 0.2.0

Added SARIF 2.1.0 output for lint and diff, with translated result messages, English rule descriptions, file URIs and logical locations. Exit codes are unchanged. Both READMEs include a copyable upload example. 38 tests.

## 0.1.2

Fixes found by an independent review, each reproduced first: `diff` now compares scalar and array-element types, root response types, dictionary values (`additionalProperties`), every media type, OpenAPI 3 parameter schemas, `trace` operations, a request body turning required, and nested fields turning required; `allOf` branch order no longer changes which fields are required; count header names are matched case-insensitively (S003); malformed `parameters`/`responses` give a readable error (exit 2) instead of a traceback; `--lang fr` also translates report labels. 28 tests.

## 0.1.1

Fix: `diff` now compares nested object properties and the elements of array responses (0.1.0 only looked at top-level fields of single objects and missed changes inside collections). New required inputs are reported only for top-level body fields. 20 tests.

## 0.1.0

First public version: eight convention checks (`lint`), six breaking-change checks (`diff`), English and French messages, text/JSON/Markdown output, rule-pack entry point, 18 tests.

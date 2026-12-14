# Rules

[Version française](README.fr.md)

One page per rule: what it checks, why, an example with the real output, what it misses, and how to turn it off. Every id is stable: a rule that changes meaning gets a new id.

## `lint`: conventions

| Rule | Level | Checks |
|---|---|---|
| [S001](S001.md) | error / warn | `operationId` present and unique |
| [S002](S002.md) | warn | collection `GET` accepts `fields`, `offset`, `limit` |
| [S003](S003.md) | warn | collection `GET` 200 declares `X-Total-Count`, `X-Result-Count` |
| [S004](S004.md) | warn | schemas with `href` also have `id` and `@type` |
| [S005](S005.md) | warn | operations declare 400, 500, and 404 on identifier paths |
| [S006](S006.md) | info | a `POST /hub` registration endpoint exists |
| [S007](S007.md) | warn | `info.version` is set |
| [S008](S008.md) | info | operations have a summary or description |

The conventions come from five public files; [conventions.md](../conventions.md) says which, and where the rules are looser than the files.

## `diff`: breaking changes

Every `diff` finding makes the command exit 1.

| Rule | Reports |
|---|---|
| [D001](D001.md) | path removed |
| [D002](D002.md) | operation removed |
| [D003](D003.md) | new required input |
| [D004](D004.md) | 2xx response removed |
| [D005](D005.md) | response field removed |
| [D006](D006.md) | field type changed |
| [D007](D007.md) | request input removed |
| [D008](D008.md) | response field no longer required |
| [D009](D009.md) | enum values changed in the direction that hurts callers |

`oneOf` and `anyOf` are not compared: [what that produces](variants.md).

## Turning rules off

`--ignore S006,D007` on the command line, `ignore: S006,D007` in the GitHub Action. Details in the [README](../../README.md#turning-a-rule-off).

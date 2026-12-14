# oneOf and anyOf

[Version française](variants.fr.md)

`diff` does not compare `oneOf` or `anyOf` variants. This page says exactly what that means, because the result is silence in some cases and a finding in others. `allOf` is different: its branches are merged into one schema and compared like any other object.

## What happens today

| Change | Result | Why |
|---|---|---|
| A field changes type, is removed or gains a value inside a variant | nothing reported | fields under `oneOf`/`anyOf` are not read |
| A variant is removed or added | nothing reported | same |
| A field moves from the object itself into a variant | D005 (response) or D007 (request) | the field disappears from the part that is read |
| A schema becomes a `oneOf` with no `type` of its own | no D006 | its type is read as unknown (`?`), and D006 ignores unknown types |

Both rows that say "nothing reported" are pinned by tests in `tests/test_diff_rules.py` (class `VariantTests`): if variants are ever compared, those tests will fail and this page must change with them.

## Example

```yaml
# old: a plain object
schema:
  type: object
  properties:
    a: {type: string}
```

```yaml
# new: the same field, inside an anyOf
schema:
  anyOf:
    - type: object
      properties:
        a: {type: string}
```

```text
$ openapi-sentinel diff old.yaml new.yaml
BREAKING D005 POST /x: response field removed: 200 a
```

The field is still there for most callers; read the finding as "check this", not as a removal.

## Why not compare variants

Matching variants between two versions has no exact answer. Variants have no names, can be reordered, and a discriminator is optional. Any matching rule would guess, and a guess in a breaking-change check produces either noise or false comfort. Until there is a rule that can be explained in one sentence and tested both ways, the tool stays silent and says so here.

## What to do meanwhile

Review `oneOf`/`anyOf` changes by hand in the pull request: search the diff of the description for `oneOf`, `anyOf` and `discriminator`. Rule packs ([extending](../extending.md)) add checks to `lint` only, not to `diff`.

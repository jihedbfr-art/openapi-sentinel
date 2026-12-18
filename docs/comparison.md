# Sentinel and oasdiff on one real comparison

[Version française](comparison.fr.md)

This page reports one measurement: `openapi-sentinel` 0.2.1 and [oasdiff](https://github.com/oasdiff/oasdiff) 1.44.0 (Apache-2.0) run on the same pair of files, TMF620 Product Catalog 4.0.0 and 4.1.0, on 2026-12-15. It is not a ranking. Other tools in the same space (Spectral, Redocly CLI, vacuum, openapi-diff) were not run, so nothing is said about them.

## What was run

The two files are the Swagger 2.0 files of the pinned commit described in [conventions](conventions.md#replay-it); `tools/replay_reference.py` downloads them and checks their SHA-256. The oasdiff binary is the Windows release archive, checked against the `checksums.txt` of the release.

```bash
openapi-sentinel diff TMF620-ProductCatalog-v4.0.0.swagger.json TMF620-ProductCatalog-v4.1.0.swagger.json
oasdiff breaking      TMF620-ProductCatalog-v4.0.0.swagger.json TMF620-ProductCatalog-v4.1.0.swagger.json
```

Sentinel reports 174 findings (D005 32, D006 76, D007 62, D008 4). oasdiff reports 278 breaking changes, all of them on request bodies.

## Where the two lists meet

| Change | oasdiff | Sentinel |
|---|---|---|
| Request field removed | 62 (`request-parameter-property-removed`) | 62 (D007), on the same operations |
| Request field type narrowed | 44: 32 `string` to `integer`, 12 `number/float` to `integer` | 44 (D006 in request bodies), on the same operations |
| Request field `format` narrowed (`none` to `uri` 162, `none` to `base64` 10) | 172 | none: `format` is not compared |
| Response field removed | none | 32 (D005) |
| Response field type changed | none | 32 (D006) |
| Response field no longer required | none | 4 (D008) |

The match is by operation, counted one by one, not only by total. 62 + 44 + 172 = 278 for oasdiff; 62 + 44 + 32 + 32 + 4 = 174 for Sentinel.

## Why oasdiff reports nothing on responses here

On these two files, oasdiff reports no change on the response side at all. A smaller test shows where the gap comes from: the same edit, written once as Swagger 2.0 and once as OpenAPI 3.0.

```yaml
# sw_old.yaml (Swagger 2.0)
swagger: "2.0"
info: {title: Orders, version: "1.0"}
produces: [application/json]
paths:
  /order/{id}:
    get:
      parameters:
        - {name: id, in: path, required: true, type: string}
      responses:
        "200":
          description: OK
          schema:
            type: object
            properties:
              id: {type: string}
              total: {type: string}
              note: {type: string}
```

`sw_new.yaml` is the same file with `total: {type: integer}` and without the `note` line. The OpenAPI 3.0 pair (`oa_old.yaml`, `oa_new.yaml`) has the same content, written with `openapi: 3.0.3` and `content: application/json: schema:` under the response.

| Pair | `oasdiff breaking` | `openapi-sentinel diff` |
|---|---|---|
| Swagger 2.0 | No breaking changes to report | D005 `note` removed, D006 `total` string -> integer (exit 1) |
| OpenAPI 3.0 | `response-property-type-changed` for `total` | D005 `note` removed, D006 `total` string -> integer (exit 1) |

For the Swagger 2.0 pair, `oasdiff diff` does see the edit, but lists it under `responses > "200" > extensions > schema` instead of reading it as a schema. That is what the output shows; the reason inside oasdiff was not investigated. The same happened with arrays, `$ref`, a global or per-operation `produces`, and a `;charset=utf-8` media type: all in Swagger 2.0, all silent on responses. In OpenAPI 3.0 the type change was reported with a direct object, an array and a `$ref`. oasdiff 1.45.0 came out on 2026-12-14. Its release notes do not mention this case. It was run afterwards, with no date recorded, on two inputs: the TMF620 pair gives the same 278 (216 `request-parameter-property-type-specialized`, 62 `request-parameter-property-removed`, none on responses), and the minimal Swagger 2.0 pair above still gives "No breaking changes to report". The array, `$ref`, `produces` and charset variants were not run again with 1.45.0.

Two practical points seen on the way. Without `--fail-on`, oasdiff exits 0 even when it prints an error. And it reports request-side Swagger 2.0 changes correctly: that is where its 278 come from.

## A difference of policy, not of reading

In the OpenAPI 3.0 pair, `note` is an optional response field that disappears. oasdiff files it as `info` (`response-optional-property-removed`) and does not count it as breaking. Sentinel reports it as D005 and exits 1. Both are defensible: a client that ignores unknown or missing optional fields survives, a client with a generated model may not. If you want D005 off, use `--ignore D005` ([turning a rule off](../README.md#turning-a-rule-off)).

## What Sentinel does less

- It does not compare `format` (172 of oasdiff's 278), `nullable`, `pattern`, `const` or numeric bounds.
- It does not read `oneOf` and `anyOf` variants ([details](rules/variants.md)).
- It knows nothing of the other checks oasdiff lists in its release notes, for example objects closed with `additionalProperties: false` or webhooks. Those were not tested here either way.

## What this suggests, and what it does not

For Swagger 2.0 descriptions, Sentinel's response rules cover something oasdiff 1.44.0 and 1.45.0 did not report on these files. For request bodies, oasdiff covers more (`format`). The two can run side by side in a pipeline. Converting a Swagger 2.0 file to OpenAPI 3.0 before running oasdiff might close the response gap; that was not tested.

One pair of files, one version of each tool, one day. It does not say which tool is better on your API, and a newer oasdiff may behave differently.

## Repeat it

```bash
python tools/replay_reference.py        # downloads the two TMF620 files into build/reference/
oasdiff breaking build/reference/TMF620-ProductCatalog-v4.0.0.swagger.json build/reference/TMF620-ProductCatalog-v4.1.0.swagger.json -f json
```

The first command also confirms the 174 Sentinel findings. For oasdiff, count the entries by `id`: 216 `request-parameter-property-type-specialized` and 62 `request-parameter-property-removed`.

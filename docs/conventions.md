# Conventions behind the checks

[Version française](conventions.fr.md)

The rules in `openapi-sentinel` come from reading five public Open API descriptions, fixed to exact commits so anyone can repeat the observation. Read on 2026-10-16. These are habits seen in those files, not an official rule set, and nothing here reproduces a schema or an example payload.

## The five files

| API | File (pinned commit) | Licence of the repository |
|---|---|---|
| Product Catalog Management 4.1.0 | [TMF620](https://github.com/tmforum-apis/TMF620_ProductCatalog/blob/24e69f3026f2b514baa27d7206540fc7b55bcb45/TMF620-ProductCatalog-v4.1.0.swagger.json) | Apache-2.0, [LICENSE](https://github.com/tmforum-apis/TMF620_ProductCatalog/blob/24e69f3026f2b514baa27d7206540fc7b55bcb45/LICENSE) |
| Product Ordering 4.0.0 | [TMF622](https://github.com/tmforum-apis/TMF622_ProductOrder/blob/a3825f95248eb04fb1c7e2321305bc99631168a4/TMF622-ProductOrder-v4.0.0.swagger.json) | Apache-2.0, [LICENSE](https://github.com/tmforum-apis/TMF622_ProductOrder/blob/a3825f95248eb04fb1c7e2321305bc99631168a4/LICENSE) |
| Service Inventory Management 4.0.0 | [TMF638](https://github.com/tmforum-apis/TMF638_ServiceInventory/blob/50fc82942e423c81896362d1ab9847f7c918cf7f/TMF638-ServiceInventory-v4.0.0.swagger.json) | Apache-2.0, [LICENSE](https://github.com/tmforum-apis/TMF638_ServiceInventory/blob/50fc82942e423c81896362d1ab9847f7c918cf7f/LICENSE) |
| Product Inventory 4.0.0 | [TMF637](https://github.com/tmforum-apis/TMF637_ProductInventory/blob/f598b4a02186071f2794b8f9b4f6904ef0a8aa52/TMF637-ProductInventory-v4.0.0.swagger.json) | Apache-2.0, [LICENSE](https://github.com/tmforum-apis/TMF637_ProductInventory/blob/f598b4a02186071f2794b8f9b4f6904ef0a8aa52/LICENSE) |
| Resource Inventory Management 4.0.0 | [TMF639](https://github.com/tmforum-apis/TMF639_ResourceInventory/blob/2693a854940de3c6e15b1aade24f981d94b75d3a/TMF639-ResourceInventory-v4.0.0.swagger.json) | Apache-2.0, [LICENSE](https://github.com/tmforum-apis/TMF639_ResourceInventory/blob/2693a854940de3c6e15b1aade24f981d94b75d3a/LICENSE) |

All five are Swagger 2.0 files. The licence statement applies to those repositories only. This project copies none of their content; it reads their structure.

## What was observed, and the rule it became

| Observation (all five files) | Rule |
|---|---|
| Every operation has an `operationId` | S001 |
| Every collection `GET` has `fields`, `offset` and `limit` query parameters | S002 |
| Every collection `GET` 200 declares `X-Total-Count` and `X-Result-Count` | S003 |
| Entity schemas that carry an `href` also carry `id`, and nearly all carry `@type` | S004 |
| Operations declare 400, 401, 403, 404, 405, 409 and 500 responses; this tool asks only for 400 and 500 (404 on identifier paths) | S005 |
| A `/hub` path with a registration operation, plus `/listener/...` paths for events | S006 (the listener paths are not checked) |
| `info.version` is set | S007 |

Event payload schemas (names ending in `Event`) do not follow the entity pattern in these files, so S004 skips them. Running the tool on the five files returns five S004 warnings (`Addressable` in two files, `EntityValue`, `Place`, `Service`) and nothing else: the rules are as strict as the files themselves, no stricter.

## A real comparison

`diff` between [TMF620 4.0.0](https://github.com/tmforum-apis/TMF620_ProductCatalog/blob/24e69f3026f2b514baa27d7206540fc7b55bcb45/TMF620-ProductCatalog-v4.0.0.swagger.json) and 4.1.0 (same commit), first read 2026-10-16, reports 174 findings over 29 operations:

| Rule | Count | What changed |
|---|---|---|
| D005 | 32 | `@type`, `@baseType` and `@schemaLocation` or `targetServiceSchema` no longer appear inside some referenced objects of responses |
| D006 | 76 | 56 `string -> integer` and 20 `number -> integer`; 44 of the 76 sit in request bodies (`POST`/`PATCH`), the rest in responses |
| D007 | 62 | request inputs removed on 23 operations: `id` and `href` at the top of 13 `/listener/...` event bodies (26 findings), and `@baseType`, `@type` or `targetServiceSchema` in create, update and event bodies |
| D008 | 4 | `productOfferingPrice[].id` in four `/productOffering` responses: the referenced object went from `ProductOfferingPriceRef`, which requires `id`, to `ProductOfferingPriceRefOrValue`, which requires nothing |

D009 reports nothing on this pair. Before D007 and D008 existed, the same comparison gave 108 findings; the D005 and D006 lines have not changed. On a `/listener/...` path the API is the one sending the request, so a D007 there is a field your listener will stop receiving.

The `number -> integer` changes come from referenced objects that changed, for example `productOfferingTerm.duration.amount` because the object went from `Quantity` to `Duration`. The `string -> integer` changes are on fields such as `valueFrom` and `valueTo` of characteristic values. No path or operation was removed. The first release of this tool missed all of it because it only looked at top-level fields; a raw comparison of the two files is what exposed that, and nested fields are now covered by tests. Whether these changes matter depends on the consumer: this is a list to review, not a verdict.

### Replay it

```bash
python tools/replay_reference.py
```

The script downloads both files from `raw.githubusercontent.com` at the pinned commit into `build/reference/`, refuses them if their SHA-256 differs from the recorded one, runs `diff`, and compares every finding with [tools/reference/tmf620-4.0.0-4.1.0.json](../tools/reference/tmf620-4.0.0-4.1.0.json). It exits 1 and prints the missing and unexpected lines if anything differs. Only the findings are stored here, not the files. Offline, save the two files yourself and pass `--dir`. After a deliberate change to `diff`, run it with `--write`, review the change of the expected file in the pull request, and update the counts above in both languages: a test checks that this page and its French twin quote the totals of the expected file.

## What this does not establish

A rule that passes does not show conformance to any specification, and a rule that fails does not show an API is wrong. Newer versions of these APIs may differ. Check the official publication for what applies to your case.

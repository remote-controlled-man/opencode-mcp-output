# Does loading tool schemas on demand save tokens in OpenCode?

[简体中文](discovery.zh-CN.md) · [Tables](discovery-tables.md) · [Paired counts](../evidence/discovery.csv) · [Runner](../tests/longtext/discovery_run.py)

23 December 2026 · OpenCode CLI 2.6.6 Direct · Replyfold v0.15.0 runtime · Three rounds · No paid requests

**Keep the full catalog by default.** On this workload, indexing only two MCP servers saved **13.66%** after accounting for extra steps. A first visit to the short Chinese text cost **6.63% more**. An index that also hid most built-in function descriptions saved **60.58%**, but this experiment cannot tell whether a model would still choose the right tool.

This is an offline experiment under `tests/`. The installed plugin does not change its tool list or add a schema loader.

![Full catalog 766,900 estimated tokens, MCP only 662,170 and broader functions 302,350. Orange includes loader requests, replies and repeated history.](assets/discovery.svg)

## Accounting for each additional turn

| Scope | Base steps + loads | Ordinary steps including schemas | Loader requests | Loader outputs | Repeated history¹ | Net estimate | Saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full catalog | 42 + 0 | 766,900 | 0 | 0 | 0 | 766,900 | — |
| MCP only | 42 + 6 | 586,312 | 72,647 | 219 | 2,992 | 662,170 | 13.66% |
| Broader functions | 42 + 6 | 271,468 | 27,671 | 219 | 2,992 | 302,350 | 60.58% |

¹ The first request after a load includes its call and receipt. Subsequent requests retain both at the original position. The history column measures their incremental size in ordinary steps. Extra loader requests already include their own complete history.

The MCP index removed 180,588 tokens from the ordinary steps. Loading the right definitions added 75,858 tokens, consuming 42.01% of that reduction. Six more requests would also add latency on a live service. Neither elapsed time nor billing can be inferred from this table.

## Where the result reverses

| Matched slice | Full | MCP only | Change in tokens |
| --- | ---: | ---: | ---: |
| First PDF visit, including the missing page | 162,209 | 150,720 | −7.08% |
| First text visit, short answer path | 110,443 | 117,762 | +6.63% |
| All revisits in the switching sessions | 309,076 | 234,796 | −24.03% |
| All switching sessions | 581,728 | 503,278 | −13.49% |
| Same switching sessions, one wrong load before each first use | 581,728 | 588,171 | +1.11% |
| Pinned PDF with automatic refresh | 185,172 | 158,892 | −14.19% |

A first PDF visit saved enough across three steps to cover a lookup. The two-step text visit did not. A revisit could use an existing definition, even when the file needed fresh extraction. In the pinned workflow OpenCode had already executed the source locally, so both the source and reader were visible without a lookup.

The correction stress test loaded the matching metadata tool first (`reader_get_pdf_info` or `files_get_file_info`), then the requested extractor. It kept both schemas visible for the dialogue. The wrong tool was never executed. This added six more loads to the switching sessions. It is a deliberately constructed sensitivity test, with no measured model error rate.

## What ran locally

The [earlier catalog study](catalog.md) compared disabled tools under explicit answer restrictions. This experiment starts with the original unrestricted host requests. The two percentages should not be added.

1. Real PDF Reader and Filesystem servers processed synthetic inputs. In each round a four-question session alternated between files, reversing the starting source in round two. A separate two-question session pinned the PDF for local refresh. Each file was edited before the second visit and its original modification time restored.
2. OpenCode sent requests to a loopback endpoint. Before returning the scripted action, the endpoint checked the current catalog and restoration of exact definitions. OpenCode executed the real source and reader calls under its own permissions. The schema loader itself was simulated on request copies. No provider saw the index.
3. The [index](../tests/longtext/discovery.py) lists exact names and the first 72 whitespace-normalized characters of each description. A function with an enumerated name parameter returns an acknowledgement. Its next request exposes the complete definition in `tools`. The definition is counted there, without duplicating its JSON in the acknowledgement. The reader, custom tools and names referenced in the visible history remain available. Previously selected names use the current host definitions. Names never carry over to a different dialogue.
4. The MCP arm uses the two known fixture namespaces, `reader_` and `files_`. The broader arm also indexes other function tools, including shell and editing tools, but never calls those tools. These fixture prefixes are unsuitable for determining provenance or granting access in a general plugin. An explicit tool choice, opaque history, unsupported tool type, conflicting name or missing historical definition preserves the current host list.
5. For each matched step we count compact Unicode JSON for `[instructions, tools, input]` with sorted object keys and normalized fixture paths. We add the same scripted source calls, reader calls and short acknowledgements as outputs on both sides. A generated load call counts once as output and then as input each time it reappears. The local counter excludes transport framing and hidden provider tokens. Raw prompts, file paths and routing keys are excluded from the published CSV.

The primary tokenizer is `o200k_base`. Per-round savings were 13.53%, 13.90% and 13.54% for MCP only. A second tokenizer, `cl100k_base`, gave 14.07% for MCP only and 59.40% for the broader scope. The three rounds reuse the same two documents. Repeated trials do not establish general model accuracy.

## Functionality, permissions and freshness

| Check | Result |
| --- | --- |
| Required PDF reads | 12/12 previews exposed page 1 only. Each current reference returned the exact page 7 in one read. |
| Same-session switches | 9/9 succeeded. Both sources remained discoverable on all 12 open discovery requests. |
| Exact schema restoration | All hidden definitions were checked at each discovery step in both scopes. Names, argument schemas and full descriptions matched the current host. |
| Permission changes | On 24 request copies, removing the scheduled tool prevented its activation. In three separate real CLI probes, denying the pinned source after prior use produced no extraction receipt or answer request. |
| Session isolation | Three foreign references were rejected despite a shared initial routing key. The three current references then succeeded. |
| Changed content | 9/9 post-edit extractions matched independent controls. The PDF tag changed from 207 to 603. The Chinese duplicate count changed from seven to nine and archive number from 924 to 853. |

The denial and isolation probes are outside the token workload. We used the [existing five-second warm-up](../tests/longtext/warm.py). The PDF service logged warnings for `server/discover`, while standard tool listing and all measured extractions succeeded. A preliminary three-round capture was used to develop the replay. Only the final three rounds with inline catalog checks contribute to the tables.

## Reproduce without a model

From a checkout containing the study, run the offline checks with Python 3.12.

```sh
python3 -B -m unittest tests.longtext.test_catalog tests.longtext.test_discovery
python3 -B -m tests.longtext.discovery_table
```

For fresh CLI measurements, use the [disposable setup](catalog.md#reproduce-locally) through the call to `prepare()`. In that directory run the following command instead of the final catalog command.

```sh
python -B -m tests.longtext.discovery_run discovery.csv
```

The runner has no paid mode. Use a fresh CSV path. The output has 288 paired rows across scopes, correction cases and tokenizers. The same baselines appear in multiple rows. Compare each group separately. Session identifiers can shift exact totals between runs.

## Decision

Further work should keep frequently used tools visible, especially on short tasks. A default would require evidence on autonomous tool choice, missed or incorrect calls, permission changes during a load, cache behavior, latency and task quality. This study does not cover a production loader or Code Mode discovery.

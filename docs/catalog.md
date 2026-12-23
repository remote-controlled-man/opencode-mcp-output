# When can OpenCode omit MCP tool definitions?

[Replyfold](../README.md) · [Data](../evidence/catalog.csv) · [Offline runner](../tests/longtext/catalog_run.py) · [Request transform](../tests/longtext/catalog.py)

23 December 2026 · Plugin v0.15.0 · OpenCode CLI 2.6.6 Direct · Three local rounds · **No model requests**

**Keep the full catalog in ordinary sessions.** All 42 unmodified host requests retained their entire catalog under this rule. We measured **zero savings** when applying the rule to those unmodified requests. An application that already limits the answer step can omit disabled definitions. For that workload, estimated input fell **52.86%** after including tool discovery, history, required PDF reads and final responses.

The experiment lives under `tests/`. There is no plugin setting for trimming. The measurements below are local text counts. No model selected a tool, produced an answer or reported cache hits, latency or charges.

## What the user can still do

| Check | Observed result |
| --- | --- |
| Get a page absent from the preview | 12/12 PDF turns showed only page 1, then returned the entire current page 7 through one `mcp_output_read` at `/pages/6`. |
| Switch sources in the same session | 9/9 switches succeeded. All 12 discovery requests kept the current 62 definitions. The restricted steps retained 2 definitions at first and 3 after both sources had appeared. |
| Read after a change | 9/9 post-edit extractions matched the new reference, including all six PDF page reads. The PDF tag changed from 207 to 603. The Chinese duplicate count changed from seven to nine and the archive number from 924 to 853. Modification times were restored. |
| Revoke access to the pinned PDF | 3/3 denied turns exited without an extraction receipt or an answer request after a previously authorized turn. |
| Use a reference from a different session | 3/3 failed with `Unavailable result` even for the same document, workspace and initial routing key. In each case the current reference then returned the correct page. |

The three denial probes and three cross-session probes are additional checks outside the workload totals. On each invalid reference the next request used a host key outside the file scope. A valid read restored the original scoped key. The [continuation check](../reader.mjs) requires the current source reference. The experiment never rewrites a routing key. A cache key grants no tool access.

## How much input remains?

| Request stage | Requests | Full definitions | Restricted caller with trimming | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Discover or switch | 12 | 225,882 | 225,882 | 0% |
| Ask for a missing page | 12 | 205,641 | 47,683 | 76.81% |
| Answer with the evidence | 18 | 334,490 | 87,536 | 73.83% |
| **All stages** | **42** | **766,013** | **361,101** | **52.86%** |

The 30 restricted requests alone dropped from 540,131 to 135,219 tokens (74.97%). Counting only those steps would overstate the overall benefit. Here are two ways of splitting the same 42 requests.

| Workload | Requests | Full | Trimmed | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Both sources available, including discovery | 30 | 581,015 | 313,707 | 46.01% |
| Pinned PDF with local refresh | 12 | 184,998 | 47,394 | 74.38% |
| Round 1 | 14 | 255,795 | 120,771 | 52.79% |
| Round 2 | 14 | 254,394 | 119,530 | 53.01% |
| Round 3 | 14 | 255,824 | 120,800 | 52.78% |

The scenarios differ in tool count, discovery and history. Their difference does not estimate the effect of local refresh in isolation. The second tokenizer, `cl100k_base`, gave 770,969 → 367,642 (52.31%) across all stages.

### Startup and failure accounting

The table uses three complete rounds with the [existing five-second PDF server warm-up](../tests/longtext/warm.py) before each CLI launch. The wait is local setup time. This study does not measure completion time.

An earlier three-round run without prewarming measured 765,914 → 361,002 tokens (52.87%). A subsequent cold rerun stopped during tool discovery in round 2. Six isolated cold repeats passed. Delaying the PDF process by seven seconds reproduced an incomplete host catalog (50 definitions instead of 62). The candidate and host lists were identical in that probe. The failed rerun did not capture the missing name, so a startup race is plausible but unconfirmed. The runner now checks host availability separately from changes to the list. It never restores definitions missing from the host. The PDF server also logged validation warnings for the optional `server/discover` probe. Standard listing and the checked extractions succeeded in the measured runs. No partial or diagnostic run is included in the table.

## How the comparison works

1. OpenCode calls real PDF Reader and Filesystem MCP servers over stdio. A scripted local Responses endpoint chooses the source, requests a missing page and returns a fixed acknowledgement. It compares the actual server reply and visible evidence to [independent old and new fixtures](../evidence/version-sources.jsonl). The script never scores the acknowledgement as an answer.
2. Each round uses one four-question session alternating PDF and Chinese text, with the order reversed in round 2. The second visit to each source follows a file edit. A second session uses the plugin's [local refresh](guide.md#require-a-local-refresh-before-answering) on a pinned PDF before and after editing. The pinned workflow needs no model-based discovery step. The two documents are reused across rounds.
3. For every captured request we first verify that the untouched OpenCode request passes through unchanged. We also compare two copies under a separate, explicit question-answering protocol. Discovery stays open. Only the reader is allowed at the page-selection step. Calls are disabled at the answer step. **These restrictions come from the experimental caller.** The script checks that every required action still has its definition. OpenCode performs the actual calls and enforces permissions. The candidate definitions are checked locally at the endpoint, without a remote provider.
4. The [candidate](../tests/longtext/catalog.py) keeps the current allowlist, the reader and all tools referenced by visible calls in their original order. Each request starts with its own host-provided tools. A revoked definition can never be restored from an old list. Open selection, opaque history, unknown types, duplicate names or mismatches preserve the whole current list. For each pair we verify that only `tools` can differ.
5. Count `[instructions, tools, input]` with `o200k_base` on compact Unicode JSON with sorted object keys, preserving array order. Missing instructions become null. Fixture paths are normalized. Small variations across reruns are expected from session and call identifiers. The [CSV](../evidence/catalog.csv) contains counts only. Neither byte counts nor local token counts predict provider billing exactly.

## Reproduce locally

Use a fresh disposable directory on macOS with Node 24, Python 3.12 and STHeiti Medium. The [input generator](../tests/longtext/make_inputs.py) uses this font for a companion fixture. These commands download public dependencies and tokenizer data. The CLI talks to a loopback endpoint with a dummy credential. There is no paid mode.

```sh
# From the repository root
set -eu
umask 077
unset OPENAI_API_KEY OPENAI_BASE_URL
export PYTHONPATH="$PWD" PLUGIN_DIR="$PWD" OPENCODE_EXPECT_VERSION=2.6.6
python3 -B -m unittest tests.longtext.test_catalog
lab="$(mktemp -d /tmp/replyfold.XXXXXX)"
cd "$lab"
python3 -m venv venv
. venv/bin/activate
python -m pip install tiktoken==0.12.0 mcp==1.30.0 pymupdf==1.26.7 python-docx==1.2.0 reportlab==5.1.3 pillow==13.0.0 pypdfium2==5.15.2
git clone https://github.com/Xvvln/pdf-reader-mcp.git reader
git -C reader checkout --detach 88d42326c675c00fabfd30d7aedac2e528c6a6ac
npm install --prefix cli --no-save --no-package-lock --ignore-scripts @opencode/cli@2.6.6 @modelcontextprotocol/server-filesystem@2.5.0
node cli/node_modules/@opencode/cli/postinstall.mjs
export PATH="$lab/cli/node_modules/.bin:$PATH"
python -B -m tests.longtext.make_inputs
python -B -c 'from tests.longtext.stability_run import prepare; prepare()'
python -B -m tests.longtext.catalog_run counts.csv
```

The runner changes generated fixtures in place and restores their contents. Use only disposable input files. For the total, sum the `o200k_base_full` and `o200k_base_trim` columns separately, then divide their difference by the full sum.

## Decision

The [next experiment](discovery.md) keeps tools discoverable with a short index and counts the extra calls needed to load their definitions.

Keep unrestricted discovery intact. A scoped integration is worth testing where an existing caller already restricts actions after retrieval. Before considering a default, measure actual tool selection, missed reads, extra turns, cache usage and elapsed time across more sources and both OpenCode modes. Reducing the catalog cannot replace permission checks or file verification.

# OpenCode compatibility

The supported test matrix runs the real CLI with a local, scripted
Responses endpoint. Each supported version gets 75 trials using seven stdio tools.
The CLI starts in a fresh working directory with temporary config and
storage. No model credentials are needed.

| OpenCode CLI | Direct | Code Mode | Result on macOS arm64 |
| --- | --- | --- | --- |
| 2.4.6 | Pass | Missing captions and batch labels | 9/12 on plugin v0.1.0, unsupported |
| 2.5.0 | Pass | Pass | 75/75 |
| 2.5.1 | Pass | Pass | 75/75 |
| 2.6.0 | Pass | Pass | 75/75 |
| 2.6.6 | Pass | Pass | 75/75 |

[CI](../.github/workflows/ci.yml) tests the four passing versions on Linux
using a freshly unpacked npm package. The tests check that the intended
binary ran. We make no compatibility claim for untested releases.
The compatibility cases are separate from the
[real server trials](real-tools.md), which use 2.6.6.

## Four starter checks per version

In addition to the 75 trials, [`npm run demo`](guide.md#local-demo)
runs Direct and Code Mode with Replyfold off and on in a fresh temporary
project for each combination. It loads the MCP and plugin entries through
`opencode.jsonc`. The test harness supplies the loopback endpoint and
test permissions separately. The CLI sees a local package path, using
the unpacked archive in CI. It never needs to fetch the GitHub plugin.

The [demo](../tests/demo.py) replays the chart server’s stored reply.
It verifies the source invocation, original PNG data URL, standalone SVG
and complete JSON on enabled runs. The off rows show what the host sends
on its own. This does not measure model behavior or validate the remote
installation. Use the [real chart walkthrough](guide.md#try-it-with-an-actual-chart)
to test a live MCP server.

## What the tests catch

- Eight trials cover two tools, Direct and Code Mode, with each tool
  selected or unselected. They check exact captions, nested values, a
  formatted JSON mirror and PNG bytes.
- Four Code Mode trials cover returning only selected fields, repeated
  structured values, duplicate files, and concurrent calls whose results
  return in reverse order.
- Four trials compare default and deduplicated output on both routes.
  They require a unique warning, a nested source string and the same
  PNG, with the standalone source omitted only when enabled.
- Two trials combine a reversible OCR result with a warning and PNG,
  one on each route. Separate [real calls](internal.md) use 2.6.6.
- Two trials read just the second OCR line after a directory with a
  warning and an image. Two more reassemble a complete JSON object over
  16,000 UTF-8 bytes from multiple reads. Each requires one source call.
- Two trials preview an OCR field, issue a batched field and line read,
  then request the complete object. They check the unchanged reader
  definition on all four requests, the image, caption and source count.
- Four trials vary the expected read fraction on both routes. The high
  estimate keeps the document inline and hides the reader. The low
  estimate exposes the directory, then retrieves the entire document
  in a single reply under a larger byte limit.
- Six trials feed scripted provider usage through both routes. With
  identical results, the cold and slow cases stay inline. A fast step
  with 80% cached input offers a directory and allows a full read.
  [Study 8](feedback.md) separately uses measured usage on 2.6.6.
- Two trials select an OCR line in the source call with `firstRead`.
  The stdio fixture fails if the client-only option reaches the server.
  Direct and Code Mode check the preview, caption, image and later full
  read, with one source receipt. [Study 9](first.md) covers four real
  MCP servers on 2.6.6.
- Four trials cover [guarded selection](guarded.md) in Direct and Code
  Mode. Omitting the selector keeps the entire JSON. A last-line
  selection returns the resolved index and scan metadata. A mixed
  batch preserves both valid values and reports the missing field.
  Both paths check caption, PNG and a single source call.
- Four trials check [automatic previews](auto.md) on both routes. A
  single numbered page is shown with a total and a working full read.
  A request mentioning multiple page numbers stays inline. The initial
  catalog omits the reader and the source runs once in either case.
- Four more trials use [cache-aware previews](stability.md). The same
  result is previewed with zero cached input and kept inline at 90%.
  Both routes compare the complete tool list on every request and
  recover the document from the preview using the original reference.
- Six launches cover two three-question dialogues using
  [document reuse](history.md), one per route. After a page preview
  and a read of another page, both the next source and its repetition
  must reference the visible read. The latest reference retrieves
  the entire document. Each launch must produce a fresh source receipt.
- Six additional launches check [file versions](versions.md) on both
  routes with a local nine-page fixture. The caller requires a receipt
  for the first page, skips a call only when it gets the plugin hint
  and verifies that the second preview contains both requested pages.
  After a same-path edit the third question must produce a receipt
  and the changed text. The eight-page size fallback is checked in
  the reader unit tests.
- Six launches test [local refresh](native.md) on both routes. The
  scripted provider only answers. The first request it sees must
  already contain a pinned result. A verified repeat covers the
  requested page without listing the reader. Editing the file
  requires a second receipt and the new page. A seventh launch denies
  the Direct tool and checks that no answer request or receipt appears.
- Eight further launches run both routes with a cache scope. Each
  route opens, makes a scripted field read, appends a page through
  the reader, reuses that page
  and refreshes after an edit. Tests check ordered tool definitions,
  allowed tools, the cache key, prior input items and new file receipts.
- `npm test` separately checks the hook, decoder and package contents. No remote
  server or OpenCode installation is required for those tests.

On 2.4.6 the nested hook saved the caption, but the outer call's metadata
did not contain it. [The 2.4.6 implementation](https://github.com/anomalyco/opencode/blob/v2.4.6/packages/core/src/codemode/tool.ts#L770-L775)
collects files and returns the tool value. [Version 2.5.0](https://github.com/anomalyco/opencode/blob/v2.5.0/packages/core/src/codemode/tool.ts#L778-L794)
also copies metadata to each call row, subject to a size budget. A
cross-session lookup would risk matching unrelated calls. Use a tested
release for Code Mode. We did not rerun the expanded suite on 2.4.6.

## Run one version

Use Node 24, npm and Python 3.12 from the repository root on macOS or
Linux. The CLI install and the first tokenizer run need network access.
The test endpoint listens on loopback.

```sh
set -eu
npm test
python3 -B -m unittest tests.test_cost
export OPENCODE_EXPECT_VERSION=2.6.6
deps="$(mktemp -d)"
npm install --prefix "$deps" --no-save --no-package-lock --ignore-scripts --no-audit --no-fund "@opencode/cli@$OPENCODE_EXPECT_VERSION"
node "$deps/node_modules/@opencode/cli/postinstall.mjs"
export PATH="$deps/node_modules/.bin:$PATH"
npm run demo
npm run test:compat
```

Change the version before installation to repeat another row. The demo and suite
use the checkout by default. Set `PLUGIN_DIR` to the absolute path of
an unpacked plugin to test that copy. Nineteen test methods cover the 75
client trials. A missing call receipt, wrong program, missing output,
unexpected exit or timeout fails the test.

When reporting differences include your OS, CLI version, mode, a
synthetic reproduction and the changed blocks. Keep raw prompts, client
settings, paths and logs private.

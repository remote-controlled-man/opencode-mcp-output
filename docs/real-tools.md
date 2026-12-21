# Associating screenshots, document pages and charts in OpenCode

21 December 2026 UTC · OpenCode 2.6.6 · Default settings and optional deduplication

[Setup](../README.md) · [Study on a fixed fixture](https://github.com/remote-controlled-man/mcp-output-probe/blob/v0.2.0/examples/typed.md)

**We recovered independent text blocks, native PNGs and complete JSON in
both tested routes when the server provided all three.** In Code Mode,
unique whole return values and file data also identified the right
attachments when a program reordered several calls. No MCP server was
modified. The model provider was a local scripted Responses endpoint.

## What each server supplied

The default single-tool matrix covers 20 runs. Each row used Direct and Code Mode, each with
the plugin absent and then enabled. “Text” means an independent block.
“JSON” means the entire structured object serialized as text. For PNGs
we compared each outgoing data URL to the MIME type and base64 payload
in the original MCP image block.

| Server and tool | MCP reply | Direct, plugin off | Code Mode, plugin off | Plugin on, both routes | Records |
| --- | --- | --- | --- | --- | --- |
| [Chrome DevTools 1.17.0](https://github.com/ChromeDevTools/chrome-devtools-mcp) · `take_screenshot` | Text + PNG | Text + PNG | Text + PNG | Text + PNG | [Data](../evidence/real-tools.json#L1583) |
| Same tool with `--experimental-structured-content` | Text + PNG + JSON, no output schema | Text + PNG | PNG + JSON | Text + PNG + JSON | [Data](../evidence/real-tools.json#L1787) |
| [PDF Toolkit 0.3.1](https://github.com/AryanBV/pdf-toolkit-mcp) · `pdf_extract_text` | JSON-formatted text | Text | Equivalent JSON text | Equivalent JSON text | [Data](../evidence/real-tools.json#L491) |
| Same server · `pdf_render_pages` | Text + PNG | Text + PNG | Text + PNG | Text + PNG | [Data](../evidence/real-tools.json#L941) |
| [ECharts MCP 1.0.0](https://github.com/ryuk3nd0/echarts-mcp) · `render_echart` | SVG text + PNG + JSON with output schema | SVG text + PNG | PNG + JSON | SVG text + PNG + JSON | [Data](../evidence/real-tools.json#L3) |

ECharts was the only tested tool to advertise a nonempty `outputSchema`.
The Chrome flag added `structuredContent.message`. Both PDF operations
omitted `structuredContent`. OpenCode compacted the extracted JSON text
in Code Mode and retained the invoice text. The plugin added no schema or
structured data to those replies.

The chart object already contains the SVG string and Chrome's object
already contains the caption. Restoring separate blocks can repeat this
information and increase token use. In the sample chart, restoring the
standalone SVG added 3,326 characters. The [deduplication trials](token-cost.md)
compare the default with an explicit opt-in that retains the embedded
field and PNG and omits the standalone SVG.

## Matching more than one call

Six more Code Mode runs paired an unmodified client with a plugin-enabled
client for each program. Without the plugin the client sent the combined
value and native images. With it the client also sent labels and original
text blocks. The tests compared each value, text and image to its own
server reply, including repeated calls to the same tool.

| Calls | Program return | Observed mapping with the plugin | Records |
| --- | --- | --- | --- |
| Two different charts, sequential | `{second: b, first: a}` | second → file 2, first → file 1 | [Data](../evidence/real-tools.json#L1145) |
| Screenshot and chart, concurrent | `[chart, screenshot]` | index 0 → file 2, index 1 → file 1 | [Data](../evidence/real-tools.json#L635) |
| Screenshot, chart and PDF render, concurrent | `{page: pdf, graph: chart, shot: screenshot}` | page → file 3, graph → file 2, shot → file 1 | [Data](../evidence/real-tools.json#L2011) |

For example, after opening the sample page, the three-tool program has
this form. The test supplies concrete chart options and a temporary PDF path.

```js
const [a, b, c] = await Promise.all([
  tools.screen.take_screenshot({ format: "png" }),
  tools.chart.render_echart(chartOptions),
  tools.pdf.pdf_render_pages({ filePath: invoicePath, inline: true, dpi: 96 })
])
return { page: c, graph: b, shot: a }
```

The plugin attaches each caption and SHA-256 digests to that nested
call's metadata. It compares complete compact JSON values to the top-level
fields or elements returned by the program. It separately matches the
original data URIs to the outgoing file positions. The [OpenCode execution
code](https://github.com/anomalyco/opencode/blob/v2.6.6/packages/core/src/codemode/tool.ts#L884-L910)
collects files independently of the JavaScript return value. Neither
completion order nor the order of returned properties determines the labels.

If an image or value repeats, a row is missing, the program returns a
subset, or any match fails, the plugin leaves the batch alone. This avoids
guessing. Files already forwarded by OpenCode can still be present.
The experiment checks the next request. It does not establish that a model
uses the labels correctly or that other providers retain block order.

In the [three-tool run](../evidence/real-tools.json#L2178), the server replies arrived
in the order screenshot, PDF, chart. The output held a 7,271-byte
screenshot, a 3,706-byte chart and a 5,656-byte PDF rendering, in that
order. The program returned PDF, chart, screenshot. The labels identified
all three despite those different orders.

The [26 records](../evidence/real-tools.json) retain the matched call and output,
the corresponding MCP replies, declared output schemas and run status.
Each table link opens the first record for the case. A null schema means
the tool supplied none. The synthetic PDF path is represented by
`<sample>/invoice.pdf`. The local endpoint, setup navigation, unrelated
tools, conversation and generated item IDs are omitted. The model name
is a routing label for the scripted endpoint.

## Configuration

For tool names that match the experiment, merge this entry into an existing OpenCode configuration. The MCP servers
must already be configured with these names. The optional Chrome flag
belongs on the server command. No permissions are granted by this entry.

```json
{
  "plugins": [{
    "package": "/absolute/path/to/opencode-mcp-output",
    "options": {
      "tools": ["screen.take_screenshot", "chart.render_echart", "pdf.pdf_render_pages"],
      "allowMissingSchema": ["screen.take_screenshot", "pdf.pdf_render_pages"]
    }
  }]
}
```

Enable only tools whose text, files and structured data may be shared.
See [the metadata and privacy notes](../README.md#privacy-and-scope).

## Reproduction

Use a checkout containing `tests/real.py` and a local Chrome installation.
The installer package excludes tests. The measurements come from the
original plugin experiment and were checked again with the standalone
package. The compatibility suite uses lighter local fixtures.
The test host ran macOS 26.7.3 arm64, Chrome 159.0.8154.108, Node 24.21.0,
npm 11.19.0 and Python 3.12.14. ECharts 6.1.0 used
`@napi-rs/canvas` 0.1.100. From the source root, run

```sh
set -eu
deps="$(mktemp -d)"
npm install --prefix "$deps" --no-save --no-package-lock --ignore-scripts \
  @opencode/cli@2.6.6 \
  chrome-devtools-mcp@1.17.0 @aryanbv/pdf-toolkit-mcp@0.3.1 @ryuk3nd0/echarts-mcp@1.0.0
node "$deps/node_modules/@opencode/cli/postinstall.mjs"
export PATH="$deps/node_modules/.bin:$PATH"
OPENCODE_EXPECT_VERSION=2.6.6 python3 -B -m unittest -v tests.real
```

This runs 26 trials in two test methods. The harness launches the CLI with a
temporary working directory and settings for each run. A stdio relay
records tool discovery and replies while forwarding bytes unchanged.
It navigates a separate headless Chrome profile to a generated local
page in a separate setup call. It also creates a one-page PDF containing
“Probe invoice 713” and charts with fixed data. The provider sends
scripted calls, checks the returned call ID and captures the next request.
The harness verifies the scripted arguments or program and the received
content. No model inference, personal browsing session or private document
is involved. Font and browser differences can change PNG bytes across
machines, so each trial checks its own server response.

### Rerun the deduplication comparison

Keep the same PATH and tools. From the checkout, run the following to
compare the v0.1.0 plugin, current defaults and enabled deduplication.

```sh
git clone --depth 1 --branch v0.1.0 https://github.com/remote-controlled-man/opencode-mcp-output.git "$deps/baseline"
DEDUP_BASELINE_DIR="$deps/baseline" OPENCODE_EXPECT_VERSION=2.6.6 \
  python3 -B -m tests.dedup > "$deps/observed.json"
diff -u evidence/deduplication.json "$deps/observed.json"
```

The [harness](../tests/dedup.py) runs 13 cases three times and fails
if the old and current defaults differ, the invoked tools' schemas or
replies change, or any outgoing difference goes beyond removing the
expected standalone SVGs. Omit `DEDUP_BASELINE_DIR` for a two-way
comparison on the current checkout. The final diff checks against the
published host's fingerprints. Platform-specific image bytes can cause
this diff to change even when the within-host comparisons pass. See
[the counting method](token-cost.md#method) for offline verification.

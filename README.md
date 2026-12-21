# OpenCode MCP Output

[![CI](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml/badge.svg)](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Keep an MCP tool’s text, native images and structured result together in
the next OpenCode request. The plugin runs locally, acts only on tools you
select, and leaves the JavaScript return value and MCP server unchanged.

A chart illustrates why this matters. With the same ECharts tool reply,
OpenCode 2.6.6 sent these blocks to the local Responses endpoint.

| Route | Without the plugin | Default plugin | With `deduplicate` |
| --- | --- | --- | --- |
| Direct | SVG text and PNG | SVG text, PNG and JSON | JSON with SVG + native PNG |
| Code Mode returning the whole chart | JSON and PNG | SVG text, JSON and PNG | JSON with SVG + native PNG |

**New in v0.3.0.** For selected OCR and PDF tools, [send a reversible
view](#compact-repeated-full-text) when `full_text` repeats the lines
or pages. Code Mode still gets the original object. The next request
uses a different JSON shape. The 12 measured cases used **36.90% fewer
tool text tokens** than v0.2.0, or **32.60% fewer** against a control
that also removed formatting whitespace on eligible results.

**External duplicates.** Opt in per tool to omit long standalone copies of
strings already in its JSON. The sample chart went from 2,477 to **1,292
text tokens** on both routes, with the complete SVG still in `svg` and
the native PNG unchanged. Standalone screenshots and PDF calls saved
zero. These counts compare two plugin configurations using `o200k_base`.

[Charts](docs/token-cost.md) · [Long text across five servers](docs/nonchart.md) · [Reversible OCR and PDF results](docs/internal.md) · [Compatibility](docs/compatibility.md)

## Install

Tested with OpenCode CLI **2.5.0, 2.5.1, 2.6.0 and 2.6.6**. Use 2.6.6
to reproduce the experiments. Code Mode caption recovery fails on 2.4.6.

Clone the tagged directory beside your project's `opencode.jsonc`.

```sh
git clone --depth 1 --branch v0.3.0 https://github.com/remote-controlled-man/opencode-mcp-output.git
```

Merge the following entry into the existing `plugins` array. Use the
directory containing `index.js`. An absolute path also works. OpenCode
provides the plugin SDK. No build or separate package installation is required.

```json
{
  "plugins": [
    {
      "package": "./opencode-mcp-output",
      "options": {
        "tools": ["chart.render_echart"]
      }
    }
  ]
}
```

Restart OpenCode. Replace `chart.render_echart` with your exact
`server.tool` path from the Code Mode catalog. For example, use
`maps.read-legend` for `tools.maps["read-legend"]`. An empty list enables
nothing. Wildcards have no effect. This entry does not register a server
or grant permissions. Remove it and restart to disable the plugin.

The [OpenCode plugin guide](https://opencode.ai/docs/plugins/) also
supports Git packages. To install directly from GitHub on 2.6.6, use
`github:remote-controlled-man/opencode-mcp-output#v0.3.0` as the
`package` value in place of the directory. Keep the same options.
Allow the initial download to complete before testing. Use only one entry.

## Deduplicate long text

Existing configurations keep the same behavior. To enable deduplication
for a chart, set the plugin's `options` to the following.

```json
{
  "tools": ["chart.render_echart"],
  "deduplicate": ["chart.render_echart"]
}
```

Both lists require exact names. A plain text block must be at least
256 UTF-16 code units long and equal an entire string value in **that
call's** JSON, including whitespace. A short caption, a partial match,
a block with extra fields or text found only in another call stays.
The plugin keeps file labels even when it omits a chart's standalone SVG.
It never shortens a JSON field. No tokenizer runs in the plugin.

Use this option when consumers can read the field directly. Leave it off
if a separate block, its placement or its repetition matters. Remove
`deduplicate` and restart to restore the default.

## Compact repeated full text

This is an independent opt-in. To try it with the tested servers, use
these plugin options and substitute your own catalog names.

```json
{
  "tools": ["vision.ocr_image", "reader.read_pdf_as_text"],
  "compactFullText": ["vision.ocr_image", "reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"]
}
```

Only single whole results qualify. The hook keeps the original tool
value intact. Code Mode can read `r.full_text` before returning `r`.
In the **outgoing text block**, a tagged `full_text/v1` object holds the
original fields under `data`, with `data.full_text` set to null.
The view carries either a line separator or the literal gaps between
pages, plus a checksum. Keep the view intact, including key order.

To reconstruct a saved view locally, feed just its JSON to Node 24.21
from the plugin directory. This needs no model, session or second MCP call.

```sh
node restore.mjs < view.json > original.json
```

In JavaScript, use `import { restoreFullText } from "./opencode-mcp-output/restore.mjs"`
and pass the parsed view to `restoreFullText(view)`. Package consumers
can import from `opencode-mcp-output/restore`. The decoder throws on an
invalid rule or checksum mismatch. Ordinary results need no decoding.

Keep this option off when a consumer needs the original fields directly
in the next request. A later resend of every recovered object would
cost more text tokens overall. [See the measurements and limits](docs/internal.md).

## Try it with an actual chart

The [example configuration](examples/opencode.json) includes a pinned
ECharts MCP server and the local plugin with deduplication enabled.
It needs Node.js and npm. Review
it before merging it into a project. From the project directory, install
the example server once before starting OpenCode.

```sh
npm install --prefix .mcp/chart --no-save --no-package-lock --ignore-scripts @ryuk3nd0/echarts-mcp@1.0.0
```

The example uses the macOS or Linux executable path. Keep the generated
`.mcp/chart/node_modules` out of version control. In a new OpenCode
session, try this prompt.

> Use chart.render_echart once to draw a bar chart with A = 4 and B = 7.
> Request both SVG and PNG, and return the complete tool result in Code Mode.

For a deterministic test without a model, run the
[local compatibility checks](docs/compatibility.md#run-one-version).
A model can choose a different program or extract only selected fields.

### One result

```js
const chart = await tools.chart.render_echart({
  option: {
    xAxis: { type: "category", data: ["A", "B"] },
    yAxis: { type: "value" },
    series: [{ type: "bar", data: [4, 7] }]
  },
  formats: ["svg", "png"],
  width: 320, height: 200, devicePixelRatio: 1
})
return chart
```

In Direct mode, the plugin appends JSON text unless a text block already
encodes the same value. In Code Mode, returning the complete
object lets the plugin restore the remaining captions. Returning only
`chart.width` leaves that projection alone. Native files remain in place.

### Several results

```js
const [a, b] = await Promise.all([
  tools.chart.render_echart(firstOptions),
  tools.chart.render_echart(secondOptions)
])
return { second: b, first: a }
```

Use two distinct option objects. When both calls and files match uniquely,
the plugin adds a label before each tool's text, for example
`result["second"] · chart.render_echart · files 2`. Array indexes start at
zero and file numbers at one. It preserves the combined JSON and file order.
If calls are unselected, results or files repeat, or the program adds logs
or omits a value, the plugin skips the entire batch.
[How matching works](docs/design.md)

### Servers without an output schema

For a tool that omits `outputSchema`, list its name in **both** `tools`
and `allowMissingSchema` in the plugin options.

```json
{
  "tools": ["screen.take_screenshot", "pdf.pdf_render_pages"],
  "allowMissingSchema": ["screen.take_screenshot", "pdf.pdf_render_pages"]
}
```

OpenCode can infer an object from JSON-formatted text. The plugin cannot
distinguish that from server-provided structured data when the schema is
absent. A plain string matching the source text can participate in a
batch. A single plain string is left alone.

## Privacy and scope

Select only tools whose full output may be shared with your provider.
Text and digests are copied to nested call metadata that OpenCode may
retain even if the program returns selected fields. Names identify tools
in OpenCode's namespace. Avoid collisions with other tools or plugins.
The plugin makes no network requests and writes no files itself.

Measurements cover the next Responses request. Provider-side truncation,
model interpretation, other transports and desktop rendering are outside
these checks. The plugin cannot reconstruct a discarded image.

## Development

Use Node 24 and Python 3.12. `npm test` runs the hook and package tests.
`npm run test:compat` runs real OpenCode processes with local synthetic
servers. [CI and reproduction](docs/compatibility.md) explain prerequisites.
The [research project](https://github.com/remote-controlled-man/mcp-output-probe)
provides the original experimental method. This repository runs independently.

[MIT license](LICENSE)

[English](README.md) · [简体中文](README.zh-CN.md)　|　[Install](#install) · [Free demo](#try-it-without-a-model) · [Guide](docs/guide.md) · [Release scope](docs/release.md) · [Research](docs/research.md)

![Replyfold for OpenCode. One MCP result carries text, an image and JSON.](docs/assets/replyfold.svg)

# Replyfold for OpenCode

[![CI](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml/badge.svg)](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Tested OpenCode CLI](https://img.shields.io/badge/OpenCode_CLI-compatibility-6356bc)](docs/compatibility.md)

**Keep MCP text, images and JSON together in OpenCode.** Replyfold (`opencode-mcp-output`) restores missing output from selected tools in Direct and Code Mode. The MCP server and the JavaScript return value stay unchanged.

> **Try 1.0 RC1** · Do you use charts, screenshots, OCR or document tools? [Run the free trial](docs/try-rc.md), then [tell us what worked or where you got stuck](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=01-trial.yml). A successful run helps too. [Release notes](https://github.com/remote-controlled-man/opencode-mcp-output/releases/tag/v1.0.0-rc.1)

Start with one trusted tool. The plugin runs locally, but OpenCode can send the **full result** to your model provider and retain nested call metadata. [Privacy and scope](docs/guide.md#privacy-and-scope)

## What changes in a tool result?

One ECharts call returned SVG text, a PNG and `structuredContent`. In our OpenCode 2.6.6 capture, Direct omitted the JSON. In Code Mode, returning the full object omitted the standalone SVG. With Replyfold enabled, both requests carried all three.

![ECharts before and after. Direct gains JSON, Code Mode regains SVG text, and the PNG stays in both.](docs/assets/routes.svg)

[Inspect the captured results](docs/real-tools.md) · [How multiple calls are matched](docs/guide.md#several-results)

## Install

The steps here use **v0.15.0**. To test the candidate, use the [RC1 guide](docs/try-rc.md) instead. Keep one plugin entry.

**Already using an MCP server?** On OpenCode CLI 2.6.6, merge this entry into `plugins` in your project’s `opencode.jsonc` or `opencode.json`. Keep your existing settings. The first download needs network access.

```json
{
  "plugins": [
    {
      "package": "github:remote-controlled-man/opencode-mcp-output#v0.15.0",
      "options": { "tools": ["chart.render_echart"] }
    }
  ]
}
```

1. Replace `chart.render_echart` with the exact `server.tool` path of one trusted tool with an `outputSchema`. For `tools.maps["read-legend"]` use `maps.read-legend`. Empty lists select nothing. Wildcards do not match.
2. Restart OpenCode and open a new session. Request a whole result. If you already have the chart server, try the prompt below. A real model may incur charges.

> Use chart.render_echart to draw a bar chart with A = 4 and B = 7. Request SVG and PNG. In Code Mode, return the whole result.

**Check the next request.** With the configuration above and a whole chart result, expect SVG text, a native PNG and JSON containing `svg`. The chat UI may render less. A projection such as `return chart.width` stays a projection. Ambiguous batches pass through unchanged.

The plugin does not register servers or grant permissions. Remove the entry and restart to disable it. [Set up ECharts](docs/guide.md#try-it-with-an-actual-chart) · [Local install](docs/guide.md#local-install) · [Troubleshooting](docs/guide.md#troubleshooting)

## Try it without a model

No API key or MCP server needed. On macOS or Linux, use OpenCode CLI on `PATH`, Python 3.12 (`python3`) and Node 24 with npm. In a scratch directory, get the current source. If you already have the latest checkout, just run the last command there.

```sh
git clone --depth 1 https://github.com/remote-controlled-man/opencode-mcp-output.git &&
  cd opencode-mcp-output &&
  npm run demo
```

The demo runs the real CLI in temporary projects. It replays a recorded ECharts reply and checks the **next request** locally. On OpenCode 2.6.6 you should see both rows marked `on` carry all three parts.

```text
Direct      off  SVG  PNG  ---
Direct      on   SVG  PNG  JSON
Code Mode   off  ---  PNG  JSON
Code Mode   on   SVG  PNG  JSON
```

This checks the checkout. [Verify your own project](docs/guide.md#troubleshooting) separately.

## Which features should I use?

| Status | Use it for | Trade-off |
| --- | --- | --- |
| **Core** · `tools` | [One result or a matched batch](docs/guide.md#one-result) | Preserves the supplied blocks. Restoring missing data can increase input size. |
| **Optional** · [`deduplicate`](docs/guide.md#deduplicate-long-text) | A long text block already present verbatim in JSON | The field stays intact. The separate copy can disappear. |
| **Advanced** · [`compactFullText`](docs/guide.md#compact-repeated-full-text) | Repeated OCR lines or PDF pages inside one result | Changes the JSON view sent to the model. Keep the decoder and the entire view. |
| **Experimental** · [`onDemand` and related options](docs/guide.md#read-fields-or-pages-on-demand) | Field reads, previews, document reuse or local file refresh | Requires retained results. Extra calls, stale answers and transport limits matter. |

A tool without `outputSchema` needs an [explicit exception](docs/guide.md#servers-without-an-output-schema). The plugin cannot reconstruct a discarded image or text the host truncated.

**How much does deduplication save?** One [ECharts example](docs/token-cost.md) fell from **2,477 to 1,292 tool text tokens** per call. The SVG remained in JSON. Standalone screenshot and PDF calls saved zero. These counts exclude image tokens and the rest of the conversation.

**Does Replyfold compress chat history?** No general history compressor or schema loader ships in the plugin. The [history study](docs/research.md#history-compression) found that a shorter request could cost more and omit evidence the model needed. [What belongs in a stable release](docs/release.md)

## Verify and contribute

Run `npm test` from the source checkout with Node 24. The [local CLI suite](docs/compatibility.md) also uses Python 3.12 and a scripted endpoint. It covers OpenCode 2.5.0, 2.5.1, 2.6.0 and 2.6.6. For a [bug report](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=02-bug.yml), include the CLI version, mode, synthetic tool reply and missing block. Omit private prompts and credentials.

[Source and full docs](https://github.com/remote-controlled-man/opencode-mcp-output) · [Design](docs/design.md) · [Example configuration](examples/opencode.json) · [MIT](LICENSE)

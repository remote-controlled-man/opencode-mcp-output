[English](README.md) · [简体中文](README.zh-CN.md)　|　[Setup](#install) · [Guide](docs/guide.md) · [Evidence](docs/research.md)

![Replyfold for OpenCode. One MCP result carries text, an image and JSON.](docs/assets/replyfold.svg)

# Replyfold for OpenCode

[![CI](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml/badge.svg)](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Tested OpenCode CLI](https://img.shields.io/badge/OpenCode_CLI-compatibility-6356bc)](docs/compatibility.md)

**Replyfold** (`opencode-mcp-output`) is a local OpenCode plugin that keeps MCP text, native images and structured JSON together in the next model request. It works in Direct and Code Mode on tools you select. Your MCP server and the value returned to JavaScript stay unchanged.

## What changes in a tool result?

One ECharts call returned SVG text, a PNG and `structuredContent`. In our OpenCode 2.6.6 capture, Direct omitted the JSON. In Code Mode, returning the full object omitted the standalone SVG. With Replyfold enabled, both requests carried all three.

![ECharts before and after. Direct gains JSON, Code Mode regains SVG text, and the PNG stays in both.](docs/assets/routes.svg)

[Inspect the recorded requests](docs/real-tools.md) · [How multiple calls are matched](docs/guide.md#several-results)

## Install

Use an existing MCP tool with an `outputSchema`. For a working example from scratch, follow the [ECharts walkthrough](docs/guide.md#try-it-with-an-actual-chart).

**1.** Clone the tagged plugin beside your project's `opencode.jsonc`. No build step is required.

```sh
git clone --depth 1 --branch v0.15.0 https://github.com/remote-controlled-man/opencode-mcp-output.git
```

**2.** Merge this entry into `plugins`. Replace `chart.render_echart` with the exact `server.tool` name from OpenCode. Empty lists enable nothing. Wildcards do not match.

```json
{
  "plugins": [
    {
      "package": "./opencode-mcp-output",
      "options": { "tools": ["chart.render_echart"] }
    }
  ]
}
```

**3.** Restart OpenCode. For the chart example, try this prompt.

> Use chart.render_echart to draw a bar chart with A = 4 and B = 7. Request SVG and PNG. In Code Mode, return the whole result.

The plugin does not register servers or grant permissions. Remove the entry and restart to disable it. [Install from GitHub](docs/guide.md#install) · [Verify locally without a model](docs/compatibility.md#run-one-version)

## Choose what to send

| When you need… | Start with |
| --- | --- |
| A caption, the original image and the complete object | The `tools` list above. In Code Mode return the whole value. |
| One copy of a long string already present in JSON | [`deduplicate`](docs/guide.md#deduplicate-long-text) keeps the JSON field and native file. |
| A single PDF page or OCR field | [`onDemand`](docs/guide.md#read-fields-or-pages-on-demand) exposes `mcp_output_read` for the current session. |
| A new extraction when a local file changes | [`currentFile`](docs/guide.md#require-a-local-refresh-before-answering) is experimental and requires a trusted read-only tool and supported transport. |

**How many tokens does deduplication save?** In the [ECharts test](docs/token-cost.md), enabling `deduplicate` cut tool text from **2,477 to 1,292 tokens** per call. The full SVG remained in JSON. Standalone screenshots and PDFs saved zero in that test. These are local text counts. Image tokens, request history and model charges are separate.

## Common questions

**Does Replyfold hide tools to save tokens?** No. [On-demand schema discovery](docs/discovery.md) is a local experiment. A shorter tool list can cost more when a single lookup needs another model turn.

**Can I use a tool without an output schema?** Review [`allowMissingSchema`](docs/guide.md#servers-without-an-output-schema) first. OpenCode may infer an object from JSON text. The plugin cannot recover a file the server never returned.

**What if I return only one field?** A projection such as `return chart.width` stays a projection. Ambiguous batches are left alone. [Matching rules](docs/design.md)

**Does data leave my machine?** OpenCode can send restored content to your provider and retain nested call metadata. Enable only tools whose full results you can share. Replyfold makes no independent network requests. [Privacy and scope](docs/guide.md#privacy-and-scope)

## Verify and contribute

[Compatibility](docs/compatibility.md) covers CLI 2.5.0, 2.5.1, 2.6.0 and 2.6.6. Use Node 24 for `npm test`. The [local CLI suite](docs/compatibility.md#run-one-version) also uses Python 3.12. For a bug report, include the CLI version, mode, a synthetic tool reply and the missing block. Omit private prompts and credentials.

[Research index](docs/research.md) · [Offline catalog experiment](docs/catalog.md) · [Example configuration](examples/opencode.json) · [MIT](LICENSE)

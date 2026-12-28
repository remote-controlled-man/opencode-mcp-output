# Replyfold configuration guide

[简体中文](guide.zh-CN.md) · [Quick start](../README.md) · [Release scope](release.md) · [Design](design.md) · [Studies](research.md)

The plugin ID and package name are `opencode-mcp-output`. Start with one trusted tool whose **full result** may go to your provider. The install example is the core configuration. Deduplication and the reversible view are independent opt-ins. The reader and file workflows are experimental.

The install example is a project configuration. Later examples containing `tools` directly are the contents of the plugin’s `options` object.

| Goal | Options and examples |
| --- | --- |
| Set up a first tool | [Install](#install) · [Local demo](#local-demo) · [Chart walkthrough](#try-it-with-an-actual-chart) · [Missing schemas](#servers-without-an-output-schema) |
| Avoid duplicate text | [Deduplicate](#deduplicate-long-text) · [Compact full text](#compact-repeated-full-text) |
| Inspect fields or pages | [Read on demand](#read-fields-or-pages-on-demand) · [Select on the first call](#select-fields-in-the-source-call) · [Fallback](#keep-the-full-result-when-no-fields-are-selected) |
| Choose when to preview | [Automatic preview](#choose-a-preview-after-the-result-arrives) · [Size](#choose-by-size) · [Cache and latency](#use-cache-and-latency-feedback) |
| Ask follow-ups | [Batch reads](#reduce-follow-up-requests) · [Stable reader](#keep-the-reader-stable-and-use-source-cache-hits) · [Reuse](#reuse-a-document-across-questions) |
| Work with changing files | [Check versions](#check-a-local-file-before-a-follow-up) · [Local refresh](#require-a-local-refresh-before-answering) · [Stable requests](#keep-tools-and-prior-questions-stable) |
| Diagnose missing output | [Troubleshooting](#troubleshooting) |
| Review limits | [Privacy and scope](#privacy-and-scope) · [Development](#development) |

## Install

Tested with OpenCode CLI **2.5.0, 2.5.1, 2.6.0 and 2.6.6**. Use 2.6.6
to reproduce the experiments. Code Mode caption recovery fails on 2.4.6.

### Existing MCP server

In an existing project, merge **one** entry into `plugins` in `opencode.jsonc`
or `opencode.json`. Keep existing servers, plugins and permissions.
On 2.6.6 we tested this [GitHub package](https://opencode.ai/docs/plugins/)
from a clean project. Allow the first download to finish.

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

Replace `chart.render_echart` with an exact `server.tool` name from the
Code Mode catalog. Use `maps.read-legend` for `tools.maps["read-legend"]`.
An empty list enables nothing. Wildcards do not match. Restart OpenCode
and open a new session. This entry does not register a server or grant
permissions. To disable it, remove the entry and restart.

### Local install

To keep the runtime on disk, clone the tagged directory beside the project
config or in a separate location outside your version-controlled files.

```sh
git clone --depth 1 --branch v0.15.0 https://github.com/remote-controlled-man/opencode-mcp-output.git
```

Replace the `package` value above with `"./opencode-mcp-output"` for a
sibling directory, or the absolute path to the directory containing
`index.js`. Do not add a second entry. OpenCode supplies the plugin SDK.
No build or `npm install` in the plugin directory is needed. This tag
predates the source demo below.

### Local demo

Use a recent **main branch checkout** with Python 3.12, Node 24, npm and
the tested `opencode` CLI on `PATH`. The demo uses the Python standard
library on macOS and Linux. From a scratch directory run the following.

```sh
git clone --depth 1 https://github.com/remote-controlled-man/opencode-mcp-output.git &&
  cd opencode-mcp-output &&
  npm run demo
```

The demo creates fresh projects and loads a local plugin via `opencode.jsonc`.
It reads the starter options from [the chart example](../examples/opencode.json)
and substitutes a local MCP replay of a [recorded ECharts result](real-tools.md).
A scripted loopback provider requests one chart per run. It compares the
SVG, PNG data URL and full JSON with Replyfold off and on in each mode.
Look for `PASS` and all three blocks on both `on` rows. No account, API
key, ECharts download or model call is needed for the demo itself.

This verifies the checkout in isolation. It does not load your project's
servers or prove that a model will choose the right tool. Use the next
section to try an actual server.

## Try it with an actual chart

From the **current source checkout root**, review the [starter file](../examples/opencode.json).
It uses the pinned GitHub plugin and a local ECharts executable. It leaves
deduplication off to show all three blocks. Use a new directory for this
example. The command chain stops if that directory already exists.

```sh
mkdir replyfold-playground && cd replyfold-playground &&
  cp ../examples/opencode.json opencode.json &&
  npm install --prefix .mcp/chart --no-save --no-package-lock --ignore-scripts @ryuk3nd0/echarts-mcp@1.0.0
```

For an existing project, merge only the missing entries and run the
`npm install` line from its root. Use one plugin entry. Start OpenCode
from the directory containing the config and `.mcp`. The example uses the
macOS or Linux executable path. Keep the generated
`.mcp/chart/node_modules` out of version control. In a new OpenCode
session, try this prompt. A real model may incur charges.

> Use chart.render_echart once to draw a bar chart with A = 4 and B = 7.
> Request both SVG and PNG, and return the complete tool result in Code Mode.

For a deterministic test without a model, run the
[local compatibility checks](compatibility.md#run-one-version).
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
[How matching works](design.md)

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

**Advanced opt-in.** This changes the outgoing JSON shape for a single result. To try it with the tested servers, use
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
cost more text tokens overall. [See the measurements and limits](internal.md).

## Read fields or pages on demand

**Experimental.** This entire section, including previews, reuse and local
refresh, is optional. Keep the reader off for routine use. When a target
is known in Code Mode, a projection can avoid an extra model turn.
See [the trade-offs](release.md#what-to-keep-experimental).

Use this when only some results need inspection. Add exact names to
`onDemand` and `tools`. It is off by default. These options reproduce the
study, including the previous two optimizations. Only the tested PDF
server needs `allowMissingSchema`.

```json
{
  "tools": ["vision.ocr_image", "reader.read_pdf_as_text"],
  "deduplicate": ["vision.ocr_image", "reader.read_pdf_as_text"],
  "compactFullText": ["vision.ocr_image", "reader.read_pdf_as_text"],
  "onDemand": ["vision.ocr_image", "reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"]
}
```

For an eligible single result, the model sees a JSON directory with
`$mcpOutput` set to `mcp_output_read`, a `ref`, and `fields`. Numbers in
`fields` are array lengths. Other entries describe value types. A top-level
`warning`, separate captions and native files remain visible. For example,
ask OpenCode to extract a PDF, inspect the directory and read the second
returned page only if there are at least two. The reader is a separate
OpenCode tool on both routes. Substitute the returned reference below.

| Task | Arguments to `mcp_output_read` |
| --- | --- |
| Text of the second returned page | `{"ref":"<ref>","path":"/pages/1/text"}` |
| First two page records | `{"ref":"<ref>","path":"/pages","start":0,"count":2}` |
| Next three OCR lines after the first three | `{"ref":"<ref>","path":"/lines","start":3,"count":3}` |
| Complete original JSON | `{"ref":"<ref>","path":""}` |

Paths address the original JSON. As of v0.14.0 a verified compact
`full_text/v1` result also accepts the displayed `/data` prefix,
including `/data/lines`, slices and batches. Reading `/data` returns
the restored object. An original field named `data` or an equivalent
guarded spelling takes precedence. Use `""` for the root in all modes.

Paths are JSON Pointers. Use `~1` for a slash and `~0` for a tilde.
Array offsets start at zero and refer to returned order. For a large
read tagged `"$mcpOutput":"chunk"`, repeat the same request with
`chunk` set to `next` until it is null. Concatenate the decoded `json`
strings in order and parse once. See [limits and examples](on-demand.md).

The original result remains in the active OpenCode session as JSON or
the reversible full-text view. The reader needs that same session,
agent, enabled tool and intact history. Compaction or removal can make
the reference unavailable. Keep the option off if you need a permanent
archive or always need the entire result. If OpenCode hides the reader,
ordinary reads keep the usual result. A required [local refresh](#require-a-local-refresh-before-answering)
stops the turn when the reader is unavailable. This option is unsuitable for redaction.

When you know the target before calling the tool, Code Mode can do the
selection immediately. This example returns a projection without a
reference. The original object is available to the running program.

```js
const r = await tools.reader.read_pdf_as_text({ file_path: "/path/to/file.pdf" })
return { value: r.pages.slice(0, 1), warning: r.warning }
```

### Select fields in the source call

Use `firstRead` when the caller already knows the result shape and
the desired fields vary by task. List the same exact tool under
`tools`, `onDemand` and `firstRead`. This example assumes a server
named `docs` with an `extract` tool that declares an output schema.

```json
{
  "tools": ["docs.extract"],
  "onDemand": ["docs.extract"],
  "firstRead": ["docs.extract"]
}
```

For example, to read the total and the fifth page, supply these
arguments in Direct mode. Replace `file` with your server's real input.

```json
{
  "file": "dispatch.pdf",
  "_mcpOutput": [
    { "path": "/total_pages" },
    { "path": "/pages/4/text" }
  ]
}
```

In Code Mode return the whole result of one call. The program can
still use the original object. This example requests pages 5 and 6.

```js
return await tools.docs.extract({
  file: "dispatch.pdf",
  _mcpOutput: [
    { path: "/total_pages" },
    { path: "/pages", start: 4, count: 2 }
  ]
})
```

The plugin removes `_mcpOutput` before calling the server. It puts
the selections and their values in `preview` on the first directory.
Keep the `ref` for a later read if the question changes. The normal
[retention and reader limits](on-demand.md) apply. This saves a
model turn when the preview suffices. It still transfers the entire
source result to OpenCode.

- Select 1–16 JSON Pointers. For arrays, `start` and `count` go
  together. Use zero-based indices. A missing field keeps the usual
  inline result. Invalid argument shapes can fail client validation.
- A supplied selection overrides `previewReads` and `autoRead` for
  that call. The directory still needs to save 512 UTF-16 code units.
  A nearly complete selection stays inline. Omit the parameter to use
  the existing policy.
- Enable this only for object inputs with a properties map and a free
  `_mcpOutput` name. The plugin skips a declared name collision or a
  separate Code Mode input schema. For servers without an output
  schema, the usual `allowMissingSchema` opt-in is also required.
  Use this argument only when it appears in the installed tool schema.
- For fixed targets across all calls, [configure previews](#reduce-follow-up-requests)
  to avoid repeating the paths. For a single large string, selecting
  its whole field rarely helps. Compare the [scripted paths](first.md)
  with [model-selected fields](picks.md). When the argument is
  omitted, `onDemand` can still deliver a directory. Do not assume
  the model will read missing fields before answering.

### Keep the full result when no fields are selected

With **v0.9.0**, use `guardedFirstRead` in place of `firstRead` to
change the fallback for specific tools. For a schema-declaring
`docs.extract` tool, set the plugin's `options` as follows.

```json
{
  "tools": ["docs.extract"],
  "onDemand": ["docs.extract"],
  "guardedFirstRead": ["docs.extract"],
  "batchRead": true
}
```

Use the same Direct or Code Mode arguments as above. This mode wins
if a tool appears in both lists. Remove the option to restore the
previous policy.

- **Omission.** Without `_mcpOutput` the entire retained result stays
  inline even with `autoRead` or `previewReads`. Existing reversible
  compression, host truncation and context limits still apply.
- **Metadata.** A preview keeps the warning and shows available numeric
  or boolean metadata such as `total_pages`, `height`, `line_count`
  and `truncated` unless already selected. Check `metadata.total_pages`
  for the document total. `fields.pages` counts returned pages.
- **Corrections.** Exact keys win. A unique match ignoring ASCII case,
  hyphens and underscores can resolve `/totalPages` to `/total_pages`.
  On a nonempty array `/pages/-1/text` selects the last page's text.
  Check the preview's `resolvedPath` for corrections. An ambiguous
  or missing field keeps the initial result inline. A valid but
  irrelevant page still needs a follow-up.
- **Follow-ups.** With `batchRead`, a field or range error returns
  `{"$mcpOutput":"partial","items":[{"value":3},{"error":"JSON Pointer not found"}]}`
  for a batch such as `[{"path":"/total_pages"},{"path":"/absent"}]`
  on a PDF with `total_pages: 3`. Corrected items also report
  `resolvedPath`. Check each item. Successful batches still give
  an array of values. Read `path: ""` with the same `ref` to recover the
  original JSON while it remains available.

See the [exact matching rules](design.md#handling-omitted-and-imperfect-selections)
and the [four-server study](guarded.md) before enabling this
for a tool. It is off by default.

### Choose a preview after the result arrives

Use `autoPreview` when a tool sometimes returns a long document and
a question usually names a single page. The plugin looks at the
retained size, result structure and actual preview size. The source
gets no new arguments. A reader is offered only when a preview is
shown, unless `stableReader`, `reuseDocuments` or `cacheAwarePreview`
keeps it visible or another result already needs it.

For the PDF Reader server in [Study 12](auto.md), use these
plugin options. This server needs the explicit schema exception.

```json
{
  "tools": ["reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"],
  "onDemand": ["reader.read_pdf_as_text"],
  "compactFullText": ["reader.read_pdf_as_text"],
  "deduplicate": ["reader.read_pdf_as_text"],
  "autoPreview": ["reader.read_pdf_as_text"]
}
```

Ask “What is the dispatch number on page 47?” or “第 47 页的发货编号是多少？”
For a qualifying PDF the next request contains the page record,
total pages and a reference. Use `mcp_output_read` with that `ref` and
`path: ""` to recover the full JSON while retained. Check the
[host limits](#choose-by-size) before testing large documents.

- The retained JSON block must be at least 16 KiB and the **entire**
  directory with preview and metadata must fit within 25% of its
  UTF-8 size. These are conservative heuristics.
- Page matching requires a single numeric page reference in the
  immediately preceding user message, complete ordered
  `pages` with `page_number` and `text`, and a matching `total_pages`.
  Additional numbers, a warning or multiple tool calls in that
  assistant message keep the ordinary inline result.
- For other structures, explicitly name a field, for example
  “Read JSON Pointer `/summary/title`.” Fixed
  [`previewReads`](#reduce-follow-up-requests) take precedence over
  text matching. A missing target keeps the data inline.
- Use this mode on its own. A configured `firstRead` or
  `guardedFirstRead` wins for that tool. An `autoRead` forecast
  can veto an otherwise eligible automatic preview.

A page reference can be incidental. For questions about a whole
document, leave this option off or request the original. See
[matching rules and limits](design.md#automatic-previews).

### Keep the reader stable and use source cache hits

To keep the same reader on the source and answer requests, combine
`autoPreview` with `"stableReader": true`. This also sends the
reader definition on ordinary requests. A shared prefix may help
prompt caching, but cache reuse depends on the provider.

To additionally use the source request's **observed cached input**
when choosing a preview, use these options for PDF Reader.

```json
{
  "tools": ["reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"],
  "deduplicate": ["reader.read_pdf_as_text"],
  "compactFullText": ["reader.read_pdf_as_text"],
  "onDemand": ["reader.read_pdf_as_text"],
  "cacheAwarePreview": ["reader.read_pdf_as_text"]
}
```

This includes the automatic preview checks above. A high source hit
rate raises the minimum saving required for a preview. Missing
usage gives the ordinary automatic decision. A large enough saving
can still qualify at full cache reuse. See the [exact calculation](design.md#cache-aware-previews).

**Scope matters.** Enabling this option on even one eligible tool
keeps the shared reader visible across the plugin, including on
unrelated turns. `firstRead` and `guardedFirstRead` take precedence.
To restore dynamic visibility, use `autoPreview` alone and remove
any `stableReader`, `cacheAwarePreview` and `reuseDocuments` settings.
These options are off by default.

### Reuse a document across questions

Try `reuseDocuments` when a workflow reopens the same document.
The plugin still runs the MCP tool on each invocation. It compares
the complete JSON with results in the current request and replaces
a repeated block only if the earlier content is still visible.
This includes automatic previews and a stable reader.

For PDF Reader, these options enable the feature for one tool.

```json
{
  "tools": ["reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"],
  "deduplicate": ["reader.read_pdf_as_text"],
  "compactFullText": ["reader.read_pdf_as_text"],
  "onDemand": ["reader.read_pdf_as_text"],
  "reuseDocuments": ["reader.read_pdf_as_text"]
}
```

Ask about page 7, then page 11, then a different detail on page 7.
If the tool returns the same eligible document each time, page 11
gets a new preview. The last result can point to the first page 7
preview using `sameAsCall`. The new result has its own `ref`.
Use `mcp_output_read` with that `ref` and `path: ""` for the complete
JSON. Paths refer to the original, so read `/lines` for OCR even
when the compact representation shows `data.lines`.

- Match the exact name in all three lists. An active tool keeps the
  reader visible across the plugin. `firstRead`, `guardedFirstRead`
  and `cacheAwarePreview` take precedence for the same tool.
- Changed metadata, reordered arrays and partial documents cannot
  establish a match to an earlier complete result. A repeated
  preview must be covered by the earlier visible data. Captions and
  images stay in place. Nothing is written to a separate cache.
- To use an unchanged snapshot, explicitly ask the model to work
  from the existing result and use the reader for missing fields.
  Reopen the source when freshness matters. The plugin never skips
  execution or assumes a path is immutable.

See [the matching rules](design.md#document-reuse) and
[three-question dialogues](history.md). Remove `reuseDocuments`
and select `autoPreview` with `stableReader` to restore the stable
preview control. Leaving only `onDemand` enables ordinary directories.

### Check a local file before a follow-up

Use `currentFile` for one trusted, read-only extractor on a fixed
local document. Configure this in a trusted project only. This
authorizes the plugin itself to read the named file to compute a
version digest. Use its canonical absolute path. Match the exact
arguments used by the tool, including optional arguments.

```json
{
  "tools": ["reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"],
  "deduplicate": ["reader.read_pdf_as_text"],
  "compactFullText": ["reader.read_pdf_as_text"],
  "onDemand": ["reader.read_pdf_as_text"],
  "reuseDocuments": ["reader.read_pdf_as_text"],
  "currentFile": {
    "tool": "reader.read_pdf_as_text",
    "argument": "file_path",
    "args": {"file_path": "/work/reports/depot.pdf"},
    "revision": "pdf-reader-1",
    "fill": true
  }
}
```

Replace the path and use your own revision label. Start with a
normal call that returns the whole document. In the same session
use the literal prefix `Current file: ` followed by one question.

> Use reader.read_pdf_as_text on /work/reports/depot.pdf and give the lot on page 7.
>
> Current file: give the lot on page 11.
>
> Current file: give the sensor tag on page 7.

With an unchanged file the plugin tells the model it can use the
latest result. If the original preview did not show the requested
page, the plugin can include it in that tool result for this request.
A literal field request such as ``Current file: give JSON Pointer `/pages/10` ``
also works. The reader can still return the full JSON using the same
reference. A changed file, unknown version or unsuitable preview
calls for reopening. **The model decides whether to follow the hint.**
The plugin executes any actual source invocation normally. The
[experiment](versions.md) used a controlled caller to enforce
the choice. In [the follow-up with model decisions](decisions.md)
GPT-5.5 sometimes ignored the instruction to reopen a changed file.
If freshness matters, require a fresh source receipt after an edit
before accepting the answer. [Study 17](hybrid.md) shows how a
[controlled caller](../tests/longtext/hybrid_run.py) can enforce this rule.
By default, the plugin leaves tool choice to the model.

- Keep `fill` enabled (the default inside this opt-in). Setting it to
  `false` delegates missing fields to the model. This produced stale
  or missing PDF answers in the experiment.
- Use only regular, stable local files up to 64 MiB. Symlinks,
  remote URLs, dynamic tools, changing permissions and concurrent
  writers are outside the intended workflow. For a file URI, set
  `argument` to the tool's URI field and use its canonical `file://` URI.
- Change `revision` when the server, extractor, configuration or access
  policy changes. Remove `currentFile` to stop file reads by the plugin.
  See [the checks and limits](design.md#file-version-checks).

### Require a local refresh before answering

**Experimental in v0.14.0.** Use a trusted read-only local tool and the
configuration above. Add `"refresh": "openai-http"` inside `currentFile`.
Merge these provider settings into your existing OpenCode configuration.

```json
{
  "providers": {
    "openai": {
      "settings": { "transport": "http", "encoding": "none" }
    }
  }
}
```

Keep `transport` explicit for this feature. In the [2.6.6 loopback test](session-state.md),
both automatic selection and explicit WebSocket stopped with
`Local refresh requires HTTP`. Ordinary on-demand reads without forced
refresh could use the socket.

Restart OpenCode, select a streaming OpenAI Responses model and ask in a single
session. The first question can already use the literal prefix.

> Current file: give the lot on page 7.
>
> Current file: give the lot on page 11.

After saving an edit, ask another `Current file: ` question. The plugin
checks the version and schedules the configured call locally when a
new extraction is needed. OpenCode still checks permissions. The
provider receives the tool result before it can answer. A rejected or
unverifiable refresh stops the turn. A complete page on a verified
repeat can hide the reader for that request. To request another field,
ask a separate question with an explicit JSON Pointer.

This option authorizes the plugin to initiate the exact configured
operation. Its arguments, including the path, and result can appear
in history and be sent to the model. Use plain text questions with one
active turn, one fixed file and stable access. WebSockets, compressed
requests, other providers and concurrent edits are unsupported. Remove
`refresh` to return to hints. See the [mechanism](design.md#local-refresh-through-opencode)
and [measurements](native.md).

### Keep tools and prior questions stable

**Opt-in in v0.15.0.** Start with [local refresh](#require-a-local-refresh-before-answering)
and add `cacheScope` inside `currentFile`. Use a per-user random label
in a private local config. Generate one once with
`node -p 'require("crypto").randomBytes(16).toString("hex")'` and reuse
it in this workspace. Replace the example label and path.

```json
{
  "currentFile": {
    "tool": "reader.read_pdf_as_text",
    "argument": "file_path",
    "args": {"file_path": "/work/reports/depot.pdf"},
    "revision": "pdf-reader-1",
    "refresh": "openai-http",
    "cacheScope": "replace-with-your-own-label"
  }
}
```

The label accepts 16–64 ASCII letters, digits, underscores or hyphens.
Keep the other tool options from [the example](#check-a-local-file-before-a-follow-up).
Use distinct labels for different accounts. Never put credentials in
this setting. Remove it and restart to restore v0.14.0 behavior.

Try the page 7 and page 11 questions above, then ask about page 11
again. A missing page now produces a local `mcp_output_read` step in
history. The original result stays unchanged. An already covered
page can be used directly. On a verified page question the plugin
keeps the reader definition and limits selection through
`allowed_tools` where supported. This also applies when a JSON Pointer
appends a whole page. Other explicit pointer questions keep reader
access. A changed file still requires extraction.

This option replaces the outgoing `prompt_cache_key` on matching
primary requests. It shares a routing key across sessions for the
same configured scope, local user, directory, workspace, file binding,
agent, model and tool definitions. A new session still opens the file.
The plugin never imports history from another session. A shared key
does not guarantee a cache hit. See [Study 19](prefix.md) for
results and limits.

### Choose by size

Use `autoRead` when a tool returns documents of very different sizes.
For example, suppose you normally read a tenth of the result and your
host already retains 128 KiB per tool. Use the following plugin
`options`. With a short directory, 40 KiB stays inline and 100 KiB
gets a directory. Substitute your own tool name in all three places.
The server must provide an output schema or have the same explicit
exception as in the example above.

```json
{
  "tools": ["docs.extract"],
  "onDemand": ["docs.extract"],
  "autoRead": { "docs.extract": { "expectedFraction": 0.1 } }
}
```

For each eligible result, the plugin estimates the cost of showing a
directory twice and fetching one slice. It keeps the usual inline result
if the expected slice would require chunks or the savings do not clear
`overheadBytes` (default 49,152). Use `{}` for a tool to assume 50%.
Omit that tool from `autoRead` to keep the previous `onDemand` behavior.
This is a per-tool forecast. It cannot see future questions or cache hits.
On the [GPT-5.5 grid](live.md#how-the-existing-plugin-policy-would-have-performed),
reusing the measured sessions selected by this rule saved 31.51% in
estimated charges and increased total time by 23.78% versus inline.

**Check the host limits first.** On OpenCode 2.6.6 the default 51,200-byte
tool output limit is too small for this example to select a directory
on compact JSON. For larger documents,
check that the host can retain the entire result and that the provider
can accept the prompt. The study raised the top-level OpenCode setting
`tool_output.max_bytes` to 1,048,576 and the plugin option `readLimitBytes`
to 524,288. These settings can increase memory use and provider charges.
The plugin never changes the host configuration. See [deployment limits
and calibration](scale.md#deployment-limits) before raising either.

### Use cache and latency feedback

For tools that usually need only a small slice, add a positive integer
`maxStepMs` to that tool's `autoRead` entry. This example accepts an
extra read when the source step took at most four seconds and the
expected byte savings clear a cache-adjusted threshold.

```json
{
  "tools": ["docs.extract"],
  "onDemand": ["docs.extract"],
  "autoRead": {
    "docs.extract": { "expectedFraction": 0.1, "maxStepMs": 4000 }
  }
}
```

The plugin reads OpenCode's existing source message. It makes no
calibration request. At a 75% input cache hit rate the default overhead
allowance drops from 49,152 to about 19,661 bytes. A slower source step
keeps the usual inline view. The ceiling applies to that step only.
It does not impose a deadline or predict the next hit. Without useful
timing the size rule applies. With missing usage a slow step still
keeps the result inline. Invalid ceilings keep it inline too.

Use the [same host limits](#choose-by-size) as for the size rule.
Keep `expectedFraction` realistic for your tasks. Omit `maxStepMs`
to return to size-only decisions. See the [measured trade-offs](feedback.md)
before enabling this for a latency-sensitive workflow.

### Reduce follow-up requests

Choose an option according to when you know the target. The example
enables all three to show how they fit together. The [experiments](cache.md)
tested previews and batches separately. All require an enabled
`onDemand` tool.

```json
{
  "tools": ["reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"],
  "onDemand": ["reader.read_pdf_as_text"],
  "compactFullText": ["reader.read_pdf_as_text"],
  "deduplicate": ["reader.read_pdf_as_text"],
  "previewReads": {
    "reader.read_pdf_as_text": [
      {"path": "/total_pages"},
      {"path": "/pages", "start": 0, "count": 1}
    ]
  },
  "batchRead": true,
  "stableReader": true
}
```

- **Known in advance** · `previewReads` includes each selection and its
  `value` in the directory's `preview` array. Use these values immediately.
  A missing field, invalid selection or net saving below 512 UTF-16 code
  units leaves the usual result in place, without a reference.
- **Known after inspection** · `batchRead` accepts an array of 1–16
  selections for one reference. For example, read the list of extracted
  page numbers and the second returned page together. Values come back in
  order. Invalid selections normally fail the entire call.
  [Guarded tools](#keep-the-full-result-when-no-fields-are-selected)
  can return partial results. Put ranges inside the selections.
  Chunking applies to the whole response.
- **Long repeated prompts** · `stableReader` keeps the same tool visible
  from the first request when OpenCode makes it available. It adds input
  even when no read follows. It cannot force a cache hit or grant access
  to hidden tools.

Example reader arguments for a PDF with at least two returned pages.
Use the reference from that document.

```json
{
  "ref": "<ref>",
  "path": [{"path": "/extracted_pages"}, {"path": "/pages", "start": 1, "count": 1}]
}
```

## Troubleshooting

| Symptom | Check first |
| --- | --- |
| Cannot run the demo | Run the demo from a current main branch checkout. The v0.15.0 tag and the unpacked plugin lack the demo script. Check `opencode --version`, `python3 --version` and local loopback access. |
| Cannot find a project tool | Run `opencode debug config --standalone` from the project root. Inspect the config sources privately. Check the exact name and executable path. |
| No change in Direct | Verify the exact catalog name and a nonempty output schema. JSON already present as equivalent text needs no extra copy. |
| Missing text in Code Mode | Return the whole object on a [tested version](compatibility.md). Remove logs, extra fields and duplicate results. Try one call first. |
| SVG appears only in JSON | Look for `deduplicate` in the active plugin options. Older copies of the chart example enabled it. Remove it and restart if block placement matters. |
| A read fails or returns a chunk | Use the current session, agent and returned `ref`. Follow `next`. If history is gone, obtain a fresh authorized result. It may differ from the lost one. |
| A document changed | Reopen the source and verify the new call. A reference addresses a prior result. A hint alone cannot enforce a refresh. |

In our clean 2.6.6 project, `opencode mcp list --standalone` and
`opencode plugin list --standalone` showed empty lists even though
the chart ran and the next request contained all three blocks. Treat the
lists as a clue. Check an actual invocation before changing permissions.
Never post raw configuration output, tokens or local paths in a bug report.

To isolate the problem, return to the [install configuration](#install) with a schema-declaring server and start a new session. Use [local captures](compatibility.md#run-one-version) to distinguish the next request from what a UI displays.

## Privacy and scope

Select only tools whose full output may be shared with your provider.
Text and digests are copied to nested call metadata that OpenCode may
retain even if the program returns selected fields. Names identify tools
in OpenCode's namespace. Avoid collisions with other tools or plugins.
The plugin writes no files and makes no independent network requests.
The optional [local refresh](#require-a-local-refresh-before-answering)
can inspect a matching request body and initiate a configured MCP call
through OpenCode. Select only a local, read-only extractor.
Only the optional [local version check](#check-a-local-file-before-a-follow-up)
reads a configured file on disk. Its digest can persist in host metadata.

See the [research index](research.md) for measurements and limitations.
Provider-side truncation, other transports and desktop
rendering are outside these checks. The plugin cannot reconstruct a
discarded image.

## Development

Use Node 24 and Python 3.12. `npm test` runs the hook and package tests.
`npm run test:compat` runs real OpenCode processes with local synthetic
servers. [CI and reproduction](compatibility.md) explain prerequisites.
The [research project](https://github.com/remote-controlled-man/mcp-output-probe)
provides the original experimental method. This repository runs independently.

[MIT license](../LICENSE)

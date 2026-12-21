# When does removing a standalone text block help?

[Measurements](longtext-tables.md) · [96 records](../evidence/nonchart.jsonl) · [Reproduce](longtext-methods.md) · [Follow-up on duplicates inside JSON](internal.md)

**The reply shape predicted the outcome across five MCP servers.** MarkItDown,
Filesystem and Vision's plain OCR tool sent a standalone string and an
identical value inside structured output. Across those 18 cases, the
plugin's `deduplicate` option reduced 15,166 tool text tokens to 7,772
(48.75%). The other 10 cases saved zero. Three of six distinct tool
functions benefited on these inputs.

## Study 1 · External duplicates

We paired the same inputs across Direct and whole-result Code Mode in
OpenCode 2.6.6, testing no plugin, v0.2.0 configured for the tool, and the
same plugin with `deduplicate` enabled. The model endpoint was scripted.
These are `o200k_base` counts of tool text in the immediate next request.

| Route | No plugin | Default | Deduplicated | Saved vs default | Extra vs no plugin |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct | 10,563 | 14,449 | 10,752 | 3,697 | 189 |
| Code Mode | 9,517 | 13,214 | 9,517 | 3,697 | 0 |
| Total | 20,080 | 27,663 | 20,269 | **7,394 (26.73%)** | **189** |

The unmodified client already sent the structured value for these Code
Mode calls. In Direct, preserving the JSON added 9–50 tokens over plain
text per affected case. Escaping and field names account for the extra
text. No savings over the stock client were observed here. Using
`cl100k_base` gave 30,228 → 21,886, a reduction of 8,342 (27.60%) vs
the default plugin.

## Same material, different outputs

Each row sums both routes. HTML, DOCX, PNG and TXT use English and
Chinese samples. The PDF is English. The same article was intentionally
reused across formats. These cases are paired comparisons, not independent
samples of user traffic.

| Server and tool | Input | Cases | Default | Deduplicated | Reduction |
| --- | --- | ---: | ---: | ---: | ---: |
| [Fetch 2026.12.18](https://pypi.org/project/mcp-server-fetch/) · `fetch` | HTML | 4 | 1,684 | 1,684 | 0% |
| [MarkItDown MCP 0.0.1a9](https://github.com/microsoft/markitdown/tree/main/packages/markitdown-mcp) · `convert_to_markdown` | HTML | 4 | 3,244 | 1,660 | 48.83% |
| Same tool | DOCX | 4 | 3,244 | 1,660 | 48.83% |
| Same tool | PDF | 2 | 2,080 | 1,090 | 47.60% |
| [PDF Toolkit 0.3.1](https://github.com/AryanBV/pdf-toolkit-mcp) · `pdf_extract_text` | PDF | 2 | 1,079 | 1,079 | 0% |
| [Vision OCR](https://github.com/blueglasses1995/vision-framework-ocr-mcp/tree/2628dcc00fdf8df4305a34dd6cb40d8d1286dcbf) · `ocr_text` | PNG | 4 | 3,354 | 1,702 | 49.25% |
| Same server · `ocr_image` | PNG | 4 | 9,734 | 9,734 | 0% |
| [Filesystem 2.5.0](https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem) · `read_text_file` | TXT | 4 | 3,244 | 1,660 | 48.83% |

- Fetch supplied one block including the URL. PDF Toolkit sent only
  JSON-formatted text. Neither supplied an extra structured value.
- MarkItDown and `ocr_text` repeated the text in `result`. Filesystem
  used `content`. For each match the same serialized JSON survived.
- Vision's `ocr_image` mirrored the whole object as text. The default
  plugin already avoided a second complete mirror. The remaining overlap
  was between `full_text` and `lines[].text` inside one object.

The mix matters. Excluding the supplemental TXT cases leaves 24,419 →
18,609 (23.79%). Excluding only structured OCR leaves 17,929 → 10,535
(41.24%). Neither estimate predicts the savings in a typical session.

## Controls and failed starts

The 28 groups account for 84 successful live invocations. In an initial
three-worker pass 20 of 84 attempts had no tool receipt. Running all
seven affected inputs serially still missed eight of 42 attempts.
Catalog preloading failed to get a receipt on six more Chinese web
attempts. Prestarting the original MarkItDown process and forwarding
stdio over local pipes completed the remaining two six-run groups
(Chinese HTML and DOCX). Each retained group has all configurations
on both routes. Missing calls were excluded. This experiment does not
estimate startup reliability.

For structured OCR, Swift varied the order of JSON keys. The parsed
objects matched across settings, including line order, boxes and
confidence. Replaying the same default reply three ways for each of four
cases added 12 observations. All 12 matched the corresponding default
output exactly. The uncontrolled difference across the full study would
have been 7,409 tokens. We exclude 15 tokens of ordering noise.

Only tool text was counted. OCR images were inputs. This study produced
no native output images and evaluated neither OCR accuracy nor model
quality. [Methods and limitations](longtext-methods.md) describe the
fixtures, replay control and offline checks.

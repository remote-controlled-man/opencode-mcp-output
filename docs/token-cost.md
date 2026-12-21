# How many tokens does deduplication save?

**The sample chart saved 1,185 text tokens per call.** Direct and Code
Mode each went from 2,477 to 1,292. The full chart JSON still contained
the SVG, and the original PNG still traveled as a separate image.
A screenshot or PDF tool used alone saved zero tokens in these tests.

[Full tables](token-tables.md) · [MCP replies and original outputs](../evidence/real-tools.json) · [Paired measurements](../evidence/deduplication.json) · [Counter](../tests/cost.py)

## Observations

OpenCode 2.6.6 sent these tool outputs to a local Responses endpoint.
Counts use `o200k_base`. Both columns have the plugin enabled. The only
option that changes is `deduplicate`, enabled for every tested tool in
the second column.

| Case | Route | Default | Deduplicated | Saved | Reduction |
| --- | --- | ---: | ---: | ---: | ---: |
| One chart | Direct or Code Mode, each | 2,477 | 1,292 | 1,185 | 47.8% |
| Screenshot and chart | Code Mode | 2,529 | 1,344 | 1,185 | 46.9% |
| Two charts in reverse order | Code Mode | 4,608 | 2,423 | 2,185 | 47.4% |
| Screenshot, chart and PDF page | Code Mode | 2,577 | 1,392 | 1,185 | 46.0% |
| Screenshots and PDFs without charts | Eight single-tool cases combined | 176 | 176 | 0 | 0.0% |
| All 13 cases | One of each | 14,844 | 7,919 | 6,925 | 46.7% |

With `cl100k_base`, the same outputs went from 14,803 to 7,890 tokens,
saving 6,913 (46.7%). All savings came from six standalone SVG blocks
across five cases. The median case saved zero. Long charts dominate the
sum, so the percentage depends heavily on the mix of tools and the size
of their replies. The 256-unit cutoff is a conservative heuristic. This
experiment does not establish an optimal threshold.

### What stays in the request?

In the [three-tool case](../evidence/real-tools.json#L2011), 1,210 tokens
of standalone text also appeared inside the combined JSON. We kept the
11-token screenshot caption and the 14-token page caption. The latter
was the page tool's plain string return. We also kept all three labels
(39 tokens), the complete combined value and all three native images.
Only the 1,185-token SVG was omitted as a standalone block.

The reference point matters. **With the plugin disabled**, Direct sent
the chart SVG and PNG for 1,185 text tokens and omitted the structured
object. The deduplicated result costs 107 more text tokens and includes
the whole object. Code Mode already sent the object and PNG for 1,292
tokens without the plugin. In that single case deduplication matches
the unmodified client's text cost. See the two comparisons under each
encoding in the [generated tables](token-tables.md).

## Method

1. Run [the real server suite](real-tools.md#reproduction) with and
   without the plugin. For each pair, verify the client, model label,
   tool invocation, replies, output schemas and outgoing images. The
   tables' **Off** and **On** columns use these original observations.
   **Repeated** measures the increase in standalone text also present
   as an exact decoded string anywhere inside an output object or array.
   A match counts once per block. This describes overlap, including
   short captions and plain strings, beyond what the plugin removes.
2. Run [the paired harness](../tests/dedup.py) with v0.1.0, v0.2.0
   defaults and v0.2.0 with deduplication. The 39 runs use fresh CLI
   processes. Check identical server results and advertised schemas for
   the invoked tools, ignoring arrival order. Require default outputs
   to match the previous version. Independently require the new output
   to equal the default output with **only** the exact standalone SVG
   from each chart reply removed. Check every remaining block in order,
   including the serialized JSON, other text, labels and image data URLs.
3. Store [zero-based removed block indexes and SHA-256 digests](../evidence/deduplication.json)
   to avoid republishing the images. Hash UTF-8 JSON with sorted object
   keys, no added spaces and unescaped Unicode. Sort replies by their
   individual digests. The counter reconstructs the expected outputs
   from the original enabled records and checks all three hashes and
   the removal indexes against the live observations before counting.
4. Use [OpenAI tiktoken](https://github.com/openai/tiktoken) 0.12.0
   `encode_ordinary` on each `input_text` separately. Count a string
   output as one block. Sum within each case, then subtract the
   deduplicated total from the default total. Divide by the default
   total for the percentage. Repeat for both reference encodings.

These counts cover tool text in the immediate next request. They exclude
images, block framing, tool definitions, prompts, history, caching and
model output. The local endpoint performs no inference. Its simulated
usage fields and model label cannot establish billed tokens, model
accuracy or the cost of a complete conversation.

## Reproduce

To rerun the MCP tools, use the [real tool instructions](real-tools.md#reproduction).
To verify the saved observations and regenerate the tables, run the
following in the repository root with Python 3.12 on macOS or Linux.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install tiktoken==0.12.0
.venv/bin/python -m unittest tests.test_cost
table="$(mktemp)"
.venv/bin/python -m tests.cost > "$table"
diff -u docs/token-tables.md "$table"
```

The first run downloads tokenizer data. No inference API key or model is needed.

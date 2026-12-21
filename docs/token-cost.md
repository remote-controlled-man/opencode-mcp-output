# How much does repeated text cost?

**One standalone SVG cost 1,185 extra tokens in Code Mode.** A Chrome
screenshot caption cost 11. Without structured output, the screenshot
and both PDF examples added zero. These measurements describe one
response per case on OpenCode 2.6.6. They are sensitive to tool data,
especially the number of points, paths and labels in an SVG.

[All 13 pairs with two encodings](token-tables.md) · [Recorded outputs](../evidence/real-tools.json) · [Counter](../tests/cost.py)

## Selected results

Values use `o200k_base`. “Repeated” counts standalone blocks whose exact
text also appears as a decoded JSON string value. It is a separate
measurement of overlap and should never be added to the increase.

| Output | Route | Off | On | Increase | Repeated |
| --- | --- | ---: | ---: | ---: | ---: |
| [One chart](../evidence/real-tools.json#L3) | Code Mode | 1,292 | 2,477 | 1,185 | 1,185 |
| [One chart](../evidence/real-tools.json#L247) | Direct | 1,185 | 2,477 | 1,292 | 1,185 |
| [Screenshot with structured result](../evidence/real-tools.json#L1787) | Code Mode | 15 | 26 | 11 | 11 |
| [Screenshot with structured result](../evidence/real-tools.json#L1899) | Direct | 11 | 26 | 15 | 11 |
| [Two charts](../evidence/real-tools.json#L1145) | Code Mode | 2,397 | 4,608 | 2,211 | 2,185 |
| [Screenshot, chart and page](../evidence/real-tools.json#L2011) | Code Mode | 1,328 | 2,577 | 1,249 | 1,210 |

In Direct mode the chart already has a standalone SVG. Adding the full
JSON costs 1,292 tokens, including metadata and the escaped SVG. Removing
the independent SVG from that combined payload would save 1,185 tokens
but would also change the tool's block contract. The plugin preserves it.

In the three-tool case, the 1,210 repeated tokens comprise the 1,185-token
SVG, an 11-token screenshot caption and a 14-token page caption. The
other 39 tokens are three association labels. At the same size, 100
independent chart results in Code Mode would add 118,500 text tokens
across their immediate next requests. Conversation history and caching
can change the cost of subsequent requests.

**Choose per tool.** Enable tools when a standalone block is useful,
especially if it carries a caption absent from the object. For long SVG
or HTML already present in the JSON, start with the plugin disabled.
If you only need a PNG, a server option that omits SVG may save more
than downstream filtering.

## Measurement

1. Pair the [26 observations](real-tools.md) by case and route, one off
   and one on. Require the same client, model label, invocation, MCP
   replies including schemas, and outgoing images. Ignore reply arrival
   order. Reject duplicate or incomplete pairs.
2. Encode each `input_text` block independently using
   [OpenAI tiktoken](https://github.com/openai/tiktoken) 0.12.0 and
   `encode_ordinary`. A string output counts as one block. Sum the
   counts and subtract the disabled total from the enabled total.
3. Parse whole JSON objects and arrays and collect string leaves. Count
   exact standalone matches once per block, then subtract matches present
   in the control. Keys, substrings and semantic paraphrases do not count.
   A string repeated in multiple JSON fields earns no extra credit.
4. Repeat with `cl100k_base`. Both are [reference encodings](https://cookbook.openai.com/examples/how_to_count_tokens_with_tiktoken).
   The local endpoint does no inference. Its model name and simulated
   usage fields provide no billing data. Image tokens, block separators,
   transport escaping, hidden instructions and output tokens are excluded.

## Reproduce

From the repository root, using Python 3.12 on macOS or Linux, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install tiktoken==0.12.0
.venv/bin/python -m unittest tests.test_cost
table="$(mktemp)"
.venv/bin/python -m tests.cost > "$table"
diff -u docs/token-tables.md "$table"
```

The first run downloads tokenizer data. No inference API key or model is needed.

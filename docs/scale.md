# Study 6 · When does one page-range read pay for itself?

For this OpenCode 2.6.6 Direct catalog, a second tool call needed to
avoid roughly **10,600 input tokens** to reduce the estimated cold
charge. The first sampled win was 11K for 1% of the pages, 12K for
10%, and 22K for half. Reading 90% still cost more at 100K.
A per-tool size policy saved 11.76% in estimated cold charges over
sending everything inline. It took 0.288 seconds longer over 55 local
runs. The policy therefore targets prompt cost. It cannot promise the
fastest answer.

[All 55 pairs and the four strategies](scale-tables.md) ·
[220 observations](../evidence/scale.jsonl) ·
[Runner](../tests/longtext/scale_run.py) · [Scoring](../tests/longtext/scale.py)

## What was measured

We ran real OpenCode processes, a synthetic stdio MCP server and a
scripted loopback Responses endpoint. **No model inference or provider
charge occurred in this experiment.** A deterministic parser checks
the task against the bytes delivered to the endpoint. This isolates
delivery accuracy and the cost of a specified range. Model answer
accuracy, actual cache hits, estimated charges and end-to-end model latency
are available for a [30-pair subset in Study 7](live.md), which reports
usage-based prices and measured model time. [Study 5](choice.md) measured autonomous
GPT-5.5 decisions on other inputs with a smaller prompt. Its results
cannot supply the missing observations here.

The grid has 11 document sizes and five fractions. The nominal sizes
are 1K, 2K, 5K, 10K, 11K, 12K, 20K, 22K, 30K, 50K and 100K, where
K means 1,000 tokens. We added sizes near the crossings after a pilot.
Every document contains 100 equal-token page strings in a single
`pages` array, with a zero-based page label, filler words and a unique
three-digit tag at a varied position. The compact JSON adds four
tokens to the nominal size. The fraction is the share of pages,
not the exact fraction of serialized bytes. A deterministic seed
selects the words, tags and contiguous range separately for each
size and fraction. The four arms share the same document and target.
This design controls length and avoids shortcuts such as reading only
the first and last page. It does not simulate the semantics of a PDF.

| Arm | Decision before the next request |
| --- | --- |
| eager | Send the whole JSON inline. |
| range | Show a directory and make one exact range read. |
| auto | Assume a 50% read for every tool result. The plugin sees no requested range. |
| hint | Configure the true page share as the expected byte fraction before each run. This is an informed comparison. |

We shuffled the pairs with seed 17 and rotated the four arms. Each trial
used a fresh home, process and session. The actual source call, directory,
selector and delivery were checked. Every retained document or returned
range had to match the exact expected serialization. The public evidence
stores its SHA-256 digest and the call sequence. Other context is recorded
as token lengths with repeated slots for identical items. The endpoint
selects the requested pages from the inline result or consumes the
returned slice, extracts the tags in order and streams its JSON answer
to OpenCode. Offline scoring checks the payload digest, then compares
the recorded answer with the generator's answer key. Exact requires
every integer in the right position and no extra fields.

## Results and interpretation

| Strategy | Exact extraction | Reader calls | Total tokens | Cold USD | Local total | Median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| eager | 55/55 | 0 | 2,425,120 | 12.271900 | 25.712 s | 484 ms |
| range | 55/55 | 55 | 2,346,210 | 11.921725 | 25.947 s | 451 ms |
| auto | 55/55 | 15 | 2,134,038 | 10.828565 | 26.000 s | 485 ms |
| hint | 55/55 | 14 | 2,050,214 | 10.408545 | 25.911 s | 486 ms |

The cost advantage depends on the number of tokens skipped. For
example, a 100K document with a 10% read needed 40,572 tokens instead
of 120,106. The cold estimate fell from $0.601180 to $0.204310.
At 90%, the same size needed **462 extra tokens** and $0.003110 more.

| Requested pages | Last tested cold loss | First tested cold win | First win with matched prefixes cached |
| ---: | ---: | ---: | ---: |
| 1% | 10K | 11K | 10K |
| 10% | 11K | 12K | 10K |
| 50% | 20K | 22K | 12K |
| 90% | 100K | None through 100K | 100K |
| 100% | 100K | None through 100K | None through 100K |

These are brackets on a discrete grid. A useful approximation for
this one-read setup is `size × (1 − fraction) > overhead`. For each pair
we added the nominal skipped tokens back to the observed range-minus-eager
difference. The median residual was 10,472 tokens (10,452–10,486).
Converting the cold charge difference into units of $5 per million input
tokens gives a median overhead of 10,635 because generated arguments
cost more per token. With the matched-prefix discount it falls to 5,930.
A larger catalog, repeated images, extra calls and previous conversation
can all move the crossover.

Only 17 of 55 pairs favored a range at cold prices. Always using a
directory saved 3.25% of tokens in aggregate because a few large,
sparse reads outweighed many small losses. Auto saved 12.00% of
tokens and matched the cheaper arm in 41/55 cases. It missed eight
sparse opportunities and overused the reader for six near-full reads.
Hint saved 15.46% of tokens and 15.18% in cold charges. Its three
misses were conservative inline choices at 11K/1%, 12K/10% and
22K/50%. The cutoff was calibrated on similar pilot data. This is an
in-sample comparison with one observation per cell, without independent
validation, confidence intervals or a representative traffic mix.

## Accounting

The endpoint receives the same task prompt in each arm of a pair,
including the page count and starting page. The local driver supplies
the task-specific call arguments. We sum
`o200k_base` counts for each serialized tool definition and input item
in every OpenCode request, including the initial source step, repeated
history, directory and reader result. We add the generated tool names
and arguments once per action and the compact JSON answer sent by
the endpoint. Transport framing and hidden model tokens are outside
this estimate. The [Study 4 counter](../tests/longtext/cache_cost.py)
uses the same units for the call sequence.

We apply the [GPT-5.5 text prices](https://developers.openai.com/api/docs/models/gpt-5.5)
of $5 per million uncached input tokens, $0.50 for cached input and $30
for generated output. The cold case assumes zero hits. The prefix
scenario discounts every contiguous matching tool or input item in the
same position from the preceding request until the first change.
It ignores routing, eviction, provider serialization and cache block
rounding. [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching/)
requires an exact prefix. Neither scenario is a provider usage receipt.

Wall time runs from immediately before the driver starts until it
returns. It includes CLI and source startup, the scripted source call,
plugin, local follow-up, answer extraction, CLI exit and local server
shutdown. It excludes fixture generation, offline analysis, remote
calls and model generation. Process polling and shutdown can introduce
tens of milliseconds of noise. This matters for the range arm, which
had a lower median and a higher aggregate time than eager. The extra
range turn alone took a median 11 ms locally. Even a cheaper prompt can take longer
when it adds a network round trip. Small timing differences here are
descriptive only.

## Deployment limits

The [OpenCode configuration schema](https://opencode.ai/config.json)
sets a default 51,200-byte tool output limit. With unmodified limits on
2.6.6, Direct and Code Mode both returned a verified 1% range at 10K.
Both truncated the source at 12K and 100K. No reader was exposed
for those incomplete results. A small truncated prompt is not a saving.
The plugin cannot restore content lost upstream.

For the controlled grid we raised **both** limits in temporary sessions.
The following example shows where the settings go. Retain your existing
server configuration and any other plugins. Check the provider window,
memory budget, line limit and maximum source size before changing them.

```json
{
  "tool_output": { "max_bytes": 1048576 },
  "plugins": [
    {
      "package": "./opencode-mcp-output",
      "options": {
        "tools": ["docs.extract"],
        "onDemand": ["docs.extract"],
        "readLimitBytes": 524288,
        "autoRead": { "docs.extract": {} }
      }
    }
  ]
}
```

- `readLimitBytes` is a global plugin threshold for one serialized reader
  reply. It accepts integers from 16,000 to 1,048,576. Out-of-range
  values revert to 16,000. Keep it within your host budget. Larger
  values can sharply increase context size. Explicit chunk requests and
  collisions with the chunk marker still use the existing protocol.
  At the default threshold a 100K/10% read would take **22** calls of
  up to 2,048 code points each if the host retained the source. The
  grid uses one. The chunk column is a calculation, not a timed replay.
- `autoRead` applies to exact names already in `tools` and `onDemand`.
  Omitted tools retain the earlier behavior. A policy object accepts
  `expectedFraction` from 0 to 1 (default 0.5) and `overheadBytes` as a
  nonnegative safe integer (default 49,152). Invalid values keep the
  result inline. The fraction estimates the next read as a share of
  the UTF-8 size of the restored, compact JSON. It grants no access.
- The normal integrity and length checks still run. Let B be retained
  block bytes, D be directory bytes including preview and warnings,
  and R be the rounded-up expected read size. Choose a directory only
  when R fits one reply and `B − 2D − R > overheadBytes`. A mistaken
  forecast never caps an actual read. A reference remains subject to
  the same active-session and configuration limits as before.
- The default overhead rounds up the cold estimate for these synthetic
  documents at roughly 4.5 bytes per token. For your own data, measure
  an additional turn, multiply its token cost by the observed bytes per
  token and round conservatively. Chinese text, OCR, formatted JSON,
  repeated previews or multiple reads can change the result. If the
  exact target is known at the source, [project it directly](../README.md#read-fields-or-pages-on-demand).

## Reproduce

Use Python 3.12, Node 24 and OpenCode 2.6.6 on the path as in
[compatibility](compatibility.md#run-one-version). The capture ran on
macOS arm64. The table rebuild needs only Python, the pinned tokenizer
and its encoding data. Initial downloads may require network access.

```sh
python3 -m pip install tiktoken==0.12.0
python3 -B -m unittest tests.longtext.test_scale
work="$(mktemp -d)"
python3 -B -m tests.longtext.scale > "$work/scale-rebuilt.md"
diff -u docs/scale-tables.md "$work/scale-rebuilt.md"
```

To run fresh local processes from the repository root, use the following.
The endpoint listens on loopback. The generated fixtures contain no
user documents. Timing, temporary context lengths and references vary.

```sh
export OPENCODE_EXPECT_VERSION=2.6.6
python3 -B -m tests.longtext.scale_run --defaults
work="$(mktemp -d)"
python3 -B -m tests.longtext.scale_run "$work/scale.jsonl"
python3 -B -m tests.longtext.scale --source "$work/scale.jsonl" > "$work/table.md"
```

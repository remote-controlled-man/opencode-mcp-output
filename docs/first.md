# Study 9 · Selecting MCP fields in the source call

[Configuration and examples](../README.md#select-fields-in-the-source-call) ·
[Results](first-tables.md) · [Captures](../evidence/first.jsonl) ·
[Runner](../tests/longtext/first_run.py) · [Offline checks](../tests/longtext/first.py)

## Question and limits

When a caller knows which fields it needs, can it avoid an extra
reader turn without losing access to the full JSON? We tested the
same [eight questions from Study 8](feedback.md#protocol) on four
real local MCP servers using OpenCode 2.6.6. A scripted Responses
endpoint chose the calls and produced the answers. This measures
delivery, request counts, local time and estimated text tokens. It
cannot establish how reliably a model chooses the fields, its actual
cache hits, its completion time or billed cost. No paid API was used.

## Main results

Across 16 trials per arm on 2026-12-22 UTC, all selected field values
matched their original JSON and the scripted answers matched all 16
keys per arm. The main benefit was avoiding the reader turn on seven
of eight tasks. Six tasks produced a preview. DOCX fell back to inline
because its only target was the entire result string, avoiding the
deferred read. The short Chinese text stayed inline in every arm.

| Delivery | Turns | Text tokens | USD without cache | USD with matched prefixes | Local seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inline | 32 | 419,766 | 2.114930 | 1.376966 | 12.639 |
| Deferred batch | 46 | 483,440 | 2.446450 | 1.497544 | 12.468 |
| First call | 32 | 341,895 | 1.733825 | 1.368830 | 12.400 |
| First call with stable reader | 32 | 344,285 | 1.745775 | 0.994617 | 10.307 |

**Compared with deferred reads**, first-call selection saved 14 turns,
29.28% of text tokens and 29.13% of the cold cost estimate. At full
matched-prefix credit that cost advantage shrank to 8.60%. Local
times differed by only 68 ms over 16 trials. With an illustrative
three seconds added per request, the totals would be 108.400 versus
150.468 seconds. A missing field or a poor choice could erase a win.

**Compared with inline**, the first-call arm used 18.55% fewer tokens
and the same number of turns. The cold cost estimate fell 18.02%,
while full prefix credit left a 0.59% saving. Local time improved by
0.239 seconds in total. The comparison does not establish faster
model completion. The two large PDF tasks accounted for **92.27%**
of the net token reduction. For just the original six tasks the
reduction was 2.52%. The DOCX and short Chinese text cost more tokens
when the first-call argument was added.

**Keeping the reader visible** added 2,390 tokens over first-call
selection but increased the matched prefix from 81,110 to 166,924
tokens. With all those matches discounted, the estimate was 27.77%
below inline and 33.58% below deferred. If the same fraction of
matched tokens gets a cache discount in both first-call arms, the
stable reader pays for itself at about 3.1% of the matched prefix
on this sample. That crossing is $0.011950 divided by the value of
85,814 extra matched tokens at $4.50 per million. This fraction is
distinct from the provider's overall hit rate. The stable arm ran
separately and its lower local time cannot be attributed to caching.

**Deployment advice.** Use per-call selectors when a request identifies
specific pages or fields on a large structured result. Keep inline
delivery for single-string documents. For repeated fixed selections
use a configured preview. Try the stable reader only after checking
real cached input and the permission to expose a reader before a
result exists. [Study 10](picks.md) tests model-selected fields with live usage
and end-to-end timing. It found two missed answers on the directory
path and recommends keeping the feature opt-in.

## Conditions

Each session made exactly one call to the source. Every arm used the
same question, deduplication, reversible full-text settings and server
arguments. When applicable the source had the same missing-schema
exception as in Study 8. OpenCode's `tool_output.max_bytes` was
1,048,576 and the reader limit was 524,288 bytes. The experiment needs
these raised limits for large results. Check [host limits](scale.md#deployment-limits)
before trying these settings.

| Arm | Action |
| --- | --- |
| Eager | Send the ordinary inline view, including reversible compression where eligible. |
| Deferred | Send the directory and retrieve every target in **one batch** when eligible. |
| First | Include `_mcpOutput` in the original arguments. Use the preview or fall back to inline. |
| Stable | Repeat first with `stableReader: true`, keeping the reader definition visible from the start. |

The main comparison rotates the first three arms through all six
orders on the original tasks. It uses opposite orders for the two
larger PDFs. We then reversed the whole sequence. After seeing that
changing the catalog could shorten a reusable prefix, we added the
stable condition in forward and reverse task order. This exploratory
condition ran later. Its timings are especially sensitive to machine
load. The 16 observations in an arm are eight tasks repeated twice.

| Task | Source and OpenCode mode | Selection known to the caller |
| --- | --- | --- |
| ocr-en | Apple Vision · Code Mode | Width and the first line's text |
| pdf-three | PDF Reader · Direct | Page count and text of pages 2 and 3 |
| word-en | MarkItDown · Code Mode | The entire `result` string |
| ocr-zh | Apple Vision · Direct | Height, line count and full text to locate the last line |
| pdf-limited | PDF Reader · Code Mode | Page count, extracted page IDs and truncation warning |
| read-zh | Filesystem · Direct | The entire `content` string |
| pdf-open | PDF Reader · Direct | Page count and page 1 text out of 18 |
| pdf-late | PDF Reader · Direct | Page count and page 47 text out of 48 |

The benchmark supplies the paths up front in the first and stable
arms. The deferred arm supplies identical paths in the follow-up.
Knowing the schema and the first English OCR line's relevance is an
advantage. The field choices were specified using these public tasks.
There is no routing classifier or general document parser in the
plugin. A question that needs an unexpected field may still require
a read. Selecting `/result` or `/content` cannot shorten a document
stored as a single string. A partial projection in Code Mode can be
cheaper when the caller does not need a reference to the full result.

## Verification

The driver checks the source arguments and receipt, including the
Code Mode program. For the main and supplemental measurements we
compare each normalized source digest against its
[previous full result](../evidence/feedback.jsonl). The offline checks
compare the exact returned values to JSON Pointer selections on those
originals. This catches a changed page even if it has the same answer.
They also check directory fields, references, reader arguments, call
pairing, turn counts, original warning and reversible full text.
The [compatibility suite](compatibility.md) separately verifies later
full reads, image and caption retention, and rejection of any forwarded
client-only selector by the test server.

An independent fixture parser takes only the selected values and
extracts the answer with string matching, arithmetic and array lengths.
It does not see the answer key. Exact scoring compares its JSON to
the fixed keys, including types. This score measures whether the
required evidence survived delivery. The parser would not generalize
to arbitrary prose.

A preliminary sequence stopped at the first DOCX trial after six
successful sessions. Its initial result was not valid JSON. All three
standalone DOCX diagnostics succeeded, so the cause remains uncertain.
We restarted the entire comparison and kept the preliminary and
diagnostic runs outside the totals. They produced no provider charges.
The timings do not characterize cold-start reliability.

After the timed runs, review found that a pre-existing array under the
same metadata key could look like a selection. The final plugin stores
the tool name with the picks and skips mismatched metadata. We reran
all eight first-call tasks on this revision. They retained the same
answers, six preview routes, two inline fallbacks and two turns each.
These additional checks are outside the timing and token totals.

## Accounting

The [same item-counting method as Study 4](cache.md) uses
`o200k_base`. Input includes every observed tool definition, message,
call and reply, including repetitions. Output includes generated tool
names, arguments or Code Mode programs, and the scripted final answer.
This charges the additional schema and selection bytes even if an
inline fallback makes them unnecessary. Transport framing, hidden
provider prompts and reasoning are outside this local count.

We price the counts at [GPT-5.5 standard text rates](https://developers.openai.com/api/docs/models/gpt-5.5)
of $5 per million uncached input tokens, $0.50 per million cached and
$30 per million generated. The cold case assumes no reuse. The prefix
case credits all unchanged whole items from the beginning of the
preceding request within a session. Both use the same request stream.
This scenario ignores routing, minimum lengths, rounding and eviction.
[Provider caching](https://developers.openai.com/api/docs/guides/prompt-caching/)
can differ. The captures use local slot numbers and token lengths
for repeated catalog entries and messages. The runner normalizes
fixture paths and strips client item IDs. It uses a placeholder key
for the accounting frames. Captures contain no API credentials.

Local elapsed time starts at client launch after Python server prestart
and ends when the scripted endpoint constructs its answer. This includes
source execution, serialization, plugin work and local HTTP. It excludes
the five-second Python prestart, cleanup and token counting. For one
illustrative scenario we add three seconds per request, including the
source and answer turns. The previous 53 API requests had a median
client wait of 2.563 seconds. Real latency varies with input size,
generated tokens, load and caching. The fixed delay is a sensitivity
check only.

## Reproduce

From the repository root with Python 3.12, rebuild the tables and
check the evidence. The first tokenizer download can require network
access.

```sh
set -eu
umask 077
lab="$(mktemp -d /tmp/mcp-first.XXXXXX)"
repo="$(pwd)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
python -B -m unittest tests.longtext.test_first
python -B -m tests.longtext.first > "$lab/first.md"
diff -u docs/first-tables.md "$lab/first.md"
```

For fresh local calls, continue with [the pinned server setup](choice.md#fresh-live-sources)
on macOS through `tests.longtext.make_inputs`. From the lab directory
run the following commands with the same environment. The runner
uses the checkout and an isolated local endpoint. No API key is needed.
Different OCR, client or tokenizer versions can change source digests
or counts. Timing and reference strings vary between runs.

```sh
python -B -m tests.longtext.first_run measured.jsonl
python -B -m tests.longtext.first measured.jsonl
```

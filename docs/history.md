# Study 14 · Can visible document history make follow-up questions cheaper and faster?

[Configuration](../README.md#reuse-a-document-across-questions) ·
[Measured tables](history-tables.md) · [Public records](../evidence/history.jsonl) ·
[Reproduction](#reproduce)

[Study 15](versions.md) tests skipping source calls after checking
local file versions, including edits between questions.

## Decision

**Keep `reuseDocuments` opt-in.** Checking the complete document
after every source call and reusing visible material preserved all
36 answers in this sample. Compared with the stable previews from
[Study 13](stability.md), it reduced tokens by **5.27%**, estimated
cost at observed cache rates by **8.24%**, and total question time
by **2.62%**. Including setup and teardown, time fell **2.05%**.
Only **4 of 12** matched dialogues improved on all three measures.

The fastest policy kept a fixed snapshot. It missed two answers
on a new PDF page even though the document had never changed.
Use an explicitly selected snapshot only when its age is acceptable
and the needed fields are available or will be fetched. Keep the
normal refresh path when a change would affect the answer.

## Results

We ran the four policies with `gpt-5.5-2026-04-23` on the default
tier on 2026-12-22 UTC. Each row covers the same 12 questions
in three rounds. Tokens include output. Time sums all 36 question
latencies, including reads. See [per-question data](history-tables.md#questions-in-measured-order).

| Policy | Exact | MCP calls | Reads | Model calls | Tokens | Cached input | USD | Time s | Median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Inline | 36/36 | 36 | 0 | 72 | 953,138 | 80.20% | 1.353499 | 216.401 | 5.6500 |
| Stable preview | 36/36 | 36 | 0 | 72 | 768,081 | 84.25% | 0.956406 | 214.258 | 5.6495 |
| Refresh and reuse | 36/36 | 36 | 2 | 74 | 727,632 | 85.23% | 0.877622 | 208.638 | 5.6120 |
| First snapshot | 34/36 | 12 | 1 | 49 | 470,868 | 84.66% | 0.579680 | 147.610 | 3.4725 |

Relative to inline delivery, refresh and reuse saved 23.66% of
tokens, 35.16% of cost and 3.59% of time. Much of the token saving
already came from previews. Against stable previews alone, reuse
saved 40,449 tokens, $0.078784 and 5.620 s. Seven dialogues were
cheaper, eight were faster and five achieved both on the same pair.
Median question time differed by just 37.5 ms. Reuse reduced tokens
in every round, but took 4.25% longer in round one and cost 3.77%
more in round three.

### Where the savings came from

The first question has nothing to reuse. On questions two and
three the plugin replaced **15 of 24** fresh results with references.
Six were OCR results, six were DOCX results and three were revisits
to page 7 of the PDF. Three new pages and six short text results
kept their normal delivery. The 24 follow-ups used 7.37% fewer
tokens, cost 24.41% less and took 2.64% less total time than stable
previews. Their median rose from 5.6025 to 5.7185 s.

Cache hits on those follow-ups were 92.56% for reuse and 88.01%
for stable previews. The gap already ran in the opposite direction
on the first questions (68.25% and 74.85%). Removing the discount
on the same measured tokens reduces the overall cost advantage
from 8.24% to 5.18%. This calculation cannot simulate new generations
under different cache conditions.

| Refresh and reuse vs stable | Δ tokens | Δ USD | Δ time | All three improved |
| --- | ---: | ---: | ---: | ---: |
| OCR | −6.28% | −24.67% | −5.56% | 3/3 |
| PDF | −0.89% | +3.52% | −5.40% | 0/3 |
| DOCX | −16.20% | +8.22% | −9.16% | 1/3 |
| Short text | 0.00% | −13.52% | +11.74% | 0/3 |

The largest token reduction against stable previews was on the
DOCX. Its hit fraction dropped from 81.76% to 73.11%, more than
offsetting the smaller input. In the short Filesystem control the stable and reuse arms supplied
the same number of tokens. Cost and latency still varied. Combined
with the variation between rounds, this cautions against treating
small time differences as repeatable speedups.

### A correct answer can hide a failed read

In the first two OCR dialogues with reuse, the model attempted
`/data/lines` and `/data` on the second question. These paths follow
the layout of the compact view. The reader addresses the original
document, where the array lives at `/lines`. Both attempts returned
a pointer error. The initial result remained visible and both final
answers were correct. The first request also supplied a count without
a start. The path error occurred first.

The two dialogues used 57,300 and 57,074 tokens. In round three the
model answered from history without reading again and used 48,360.
The same instruction and reader configuration allowed both behaviors.
The comparison includes the failed reads and their answer requests.

### A snapshot can omit the next answer

The first PDF preview exposed page 7. When the next question asked
for page 11, the model had a valid reference in every round. It
answered `{"lot":null}` with no read in rounds one and three. In
round two it read `/pages/10` and returned the correct lot, 1357.
The last question pointed back to page 7 and asked for a previously
unreported sensor tag. The snapshot answered that question correctly
in all three rounds. The failure was specific to a detail outside the
initial view. It happened even with **no document changes**.

## Design

### Questions and documents

We chose one public synthetic document for each of the four MCP
servers in [Study 13](stability.md). Three questions about the
same document share one real OpenCode session. Each question has a
separate answer key. The [questions, keys and schedule](../tests/longtext/history.py)
were fixed before sending any model request.

| Source and route | First question | Second | Third |
| --- | --- | --- | --- |
| Apple Vision OCR, Code Mode | Notes 713 and width 1786 | Desk counts 184 and 137 | Archive 924 and sum 321 |
| PDF Reader, Direct | Page 7 lot 1329, total 12 | Page 11 lot 1357 | Return to page 7 for sensor 207 |
| MarkItDown DOCX, Code Mode | Accepted cedar 438 | Pine 271 and total 709 | Current manifest 5621 and old code 7943 |
| Filesystem text in Chinese, Direct | Record 713 and 12 mornings | Seven duplicates and two rainy days | Archive 924 and sign moved one metre |

The PDF separates a new page from a repeat of an earlier page. The
third question needs a detail absent from the first answer. The DOCX
contains a superseded value. The short Chinese result is a negative
control. Its serialized JSON occupies 447 UTF-16 code units, below
the existing 512-unit marking threshold. A plugin change cannot
claim savings from a document match there.

### Four policies

| Arm | Reader | Source calls per dialogue | How later questions work |
| --- | --- | ---: | --- |
| `eager` | Absent | 3 | Send the complete retained JSON after each call |
| `stable` | Stable | 3 | Existing automatic previews with `stableReader` |
| `reuse` | Stable | 3 | Refresh, then check the document fingerprint and earlier visible values |
| `snapshot` | Stable | 1 | Keep the first result and let the model decide whether to read more |

All four use the same plugin build, deduplication, reversible
compression and source arguments. PDF Reader requires the explicit
missing-schema exception. Reader arms support batches. As in the
previous study we raised the host cap to 1,048,576 bytes and the
reader limit to 524,288 bytes. No answer key or page list appears
in the tool configuration.

The primary comparison is **reuse against stable**. Both refresh
the document on every question. Comparing against eager also
includes the effects of automatic previews and the reader definition.
Snapshot uses the same plugin settings as reuse. The test caller
explicitly declines to reopen the source on questions two and three.
This arm measures the value and risk of skipping fresh work on a
known unchanged input. It has no way to notice an edit to the file.

### What constitutes a hit

The [plugin](../reader.mjs) fingerprints the restored JSON and exact
tool identity with SHA-256. Sorting object keys allows harmless
serialization changes. Array order and all field values remain
significant. On each outgoing request the plugin checks the earlier
visible whole results, individual previews and verified single-path
reader replies. A repeat gets a compact notice with `sameAsCall` and
its own `ref`. A changed document or a previously unseen page still
gets the normal delivery. The full original remains available while
the host retains it. See the [precise rules](design.md#document-reuse).

This local match is distinct from [provider prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching/).
The latter depends on matching prefixes and service conditions.
Prompt cache hits can discount re-sent input, including long tool
outputs. A local match can remove input but still lead to another
model response if the model asks to read again. We count both.

### Execution

We ran three rounds of four documents by four arms, 48 dialogues
and 144 answers on macOS arm64 with OpenCode 2.6.6. Each document
and arm gets a fresh home per round. The [driver](../tests/driver.py)
starts `opencode run --standalone` and uses `--continue` for the
next two questions. Each dialogue has a fresh prompt cache key
shared across its requests. The arm order is balanced across
positions within a round. Each document sees its arms in three
different positions over the three rounds. Document order also
rotates. We ran one dialogue at a time.

The [adapter](../tests/longtext/history_run.py) forwards isolated
OpenCode inputs and tool definitions to the Responses API. It
checks that earlier calls, outputs and assistant answers are present
before continuing. The first request of each fresh read forces
`open_source` on a fixed input. The adapter maps that choice to a
fixed Direct call or a fixed Code Mode program. No generated program
runs. For a visible reference the model may answer or ask for one
read of the latest result, including a batch. It must then answer.
On later snapshot questions it starts with the prior context and
no forced source step. Source receipts are required on refresh and
forbidden on snapshot follow-ups. This tests delivery and recovery
with a controlled workflow. It does not test autonomous decisions
about when to reopen the file.

We requested `gpt-5.5` with reasoning effort `none`, at most 512
output tokens per response, no parallel calls and storage disabled.
The same instructions explain the meaning of `sameAsCall` in all
arms. The local macOS sender uses the project Keychain entry and
sorts JSON object keys. This private integration is excluded from
the distribution. Different serialization can change cache behavior.

## Same-path controls

After the paid run we used a [local scripted responder](../tests/longtext/history_change.py)
with the four servers. Each sequence opened the same path three times.
It checked the initial value, a repeat notice and a fresh delivery
after an edit. All four passed. For every notice or page preview the
reader also had to return the complete current JSON matching the
source receipt. These 12 local calls are excluded from the model
results.

| Input | Change before question three | Expected result |
| --- | --- | --- |
| Text | Double the initial fixture to reach the marking floor, then change 713 to 714 | New text |
| PDF | Add text to page 11 while asking again about page 7 | New preview and updated full read |
| OCR | Add an eight-pixel white border | New image dimensions in the extracted data |
| DOCX | Append an amendment | Updated Markdown |

The local checker initially unpacked a single read as a batch.
The regression test now distinguishes the object from a one-item
array. The corrected run above used the original plugin build.

A separate local PDF check requested the full result on the second
question and reused that read on the third. A continued CLI launch
skips the first launch's title request. The offline checker now
expects the corresponding reader call ID on each turn. The paid run
had no successful read followed by a fresh matching source, so this
fix left its measurements unchanged.

## Accounting

Each question scores one point only for a completed answer matching
the entire typed JSON key. A missing field, duplicate key, wrong
type, extra value or incorrect answer loses that point. We include
misses and failed reads in every total. We compare dialogues by
document and round. A joint win requires strict reductions on the
same three-question dialogue. The three-way count compares tokens,
cost and time. Accuracy is shown separately.

Tokens sum the API's actual input and output across all steps,
including retransmitted history, requests that decided to read,
and answers after reads. The input hit fraction is total cached
input divided by total input. USD uses [GPT-5.5 standard rates](https://developers.openai.com/api/docs/models/gpt-5.5)
per million tokens, $5 for uncached input, $0.50 for cached input
and $30 for output. Cold USD reprices those tokens without a cache
discount. We did not access an account invoice.

**Question time** runs from just before the CLI launch until the
adapter obtains the answer. This includes the local client, any
source or reader execution, network, metering and model time.
**Elapsed time** additionally includes preparing three server
targets concurrently, waiting for imports, client shutdown and
teardown. For the first three servers the driver prestarts a
process per question, even in the snapshot arm, so all three CLI
launches have a comparable catalog. Filesystem starts with the
client. Only a fresh source step invokes an MCP tool. Neither
measure includes installation or initial fixture creation.

The [recovery table](history-tables.md#input-and-recovery)
reports gross tokens and cost of the final request after each
read decision. Its timing starts with that decision and includes
local read execution. Those numbers are already in the totals.
They cannot estimate exactly what a direct answer would have cost.

### Request reconciliation

The local ledger and provider usage agreed on **267 of 432** allowed
attempts. All returned usage. There were no retries or outstanding
reservations. The run used **2,919,719 tokens** and **$3.767207 of $20**
at the rates above. The sum of question times was 786.907 s and
the sum of elapsed dialogue times was 985.348 s. The local sender
recorded usage separately and classified a transport failure or
HTTP 502, 503 or 504 as eligible for one metered retry.

The snapshot read and answer took two requests on that question.
They have no preceding source request. The tail calculation therefore
locates the answer by looking for the read action. Its answer
accounted for 12,236 tokens and $0.011894. The answers after the two
unsuccessful OCR reads totaled 17,157 tokens and $0.015111.

## Limits

Four deliberately selected documents give only four independent
content examples. Repeating a fixed question three times probes
variation on that question. Results do not establish equivalence
in accuracy for arbitrary documents. Only one case requires a
different page and only one returns a short Chinese result. A
correct final answer can coexist with an unnecessary or failed read.

The test includes one model snapshot, one paid client version and
one machine. Network waits, local load, model behavior and provider
cache state vary together. Equal tool definitions and a shared key
cannot guarantee reuse of the whole request. The ordering does not
exhaust all permutations. Avoid assigning differences on unchanged
deliveries to fingerprinting. A session with many documents will
also incur extra local processing to rebuild the history index.
No images were sent to the model. The OCR server ran locally.

The study keeps the same prompt template and tool permissions across
questions. Its raised output limits, bounded reads and synthetic
questions may affect the benefit. It does not measure unattended
freshness detection, persistence across sessions or cache eviction
in a long coding conversation.

## Reproduce

From the checkout root, use Python 3.12 and Node 24. The first
tokenizer load can require a download. These checks use no API key.

```sh
set -eu
umask 077
repo="$(pwd)"
lab="$(mktemp -d /tmp/mcp-history.XXXXXX)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
npm test
python -B -m unittest tests.longtext.test_history
python -B -m tests.longtext.history > "$lab/tables.md"
diff -u docs/history-tables.md "$lab/tables.md"
```

The [records](../evidence/history.jsonl) contain pairs of dialogue ID
and record, in measured order. A `sameAs` value in `initial` shares
an earlier byte-identical normalized text block, indexed from question
one. This file encoding is separate from the plugin's `sameAsCall`.
The [checker](../tests/longtext/history.py) expands all blocks,
verifies the schedule and accounting and matches tool catalogs,
source fingerprints and document values to [Study 13](stability.md).
The checker also validates the visible page, repeat reference and
recovery result. Private paths are normalized. OCR checksums include
the original path and are checked for format in the public scorer.
Digests and prior call counts are adapter observations. Reconstructing
an exact provider request also requires private runtime identifiers.

### Live MCP servers without a paid model

Continue on macOS arm64 with the [pinned setup](choice.md#fresh-live-sources)
from `cd "$lab"` through `tests.longtext.make_inputs`, including the
exports. Keep the working directory isolated. The following commands
use real servers and a local scripted responder.

```sh
python -B -m tests.longtext.history_change
python -B -m tests.longtext.history_run local.jsonl
```

The first command checks document changes at the same path. The
second runs the entire schedule with scripted full reads when
available. The paid scorer rejects these runs. To reproduce the
CLI matrix separately, see [compatibility](compatibility.md).

### Optional paid comparison

**The next run costs money.** Review the generated inputs, requests,
model, pricing and budget before enabling it. Use the project's
usual method for supplying `OPENAI_API_KEY` only to the sender or
add `--keychain` for the [macOS option](cache.md#optional-paid-replay).

```sh
python -B -m tests.longtext.history_run live.jsonl --send
python -B -m tests.longtext.history live.jsonl --pack > checked.jsonl
python -B -m tests.longtext.history checked.jsonl
```

A new run requires unused output and ledger paths. The local cap
is 432 attempts and USD 20 per ledger. Each attempt reserves twice
the serialized input estimate plus 2,048 input tokens and the output
cap. A supported interruption permits one additional metered attempt.
The local estimate cannot enforce an account billing limit. After
an interruption inspect the existing records and ledger before
appending `--resume` to the same sending command. The incomplete
dialogue restarts with its earlier spending and reservations retained.
Keep logs private. CI runs offline checks only.

# Study 10 · Can GPT-5.5 choose useful fields on the first MCP call?

[Plugin configuration](../README.md#select-fields-in-the-source-call) ·
[Runner](../tests/longtext/picks_run.py) · [Offline checks](../tests/longtext/picks.py)

[Study 11](guarded.md) repeats the inline and first-call arms and adds
a policy for missing selectors, metadata and recoverable field errors.

## Decision

**Keep `firstRead` opt-in.** GPT-5.5 chose fields up front on three
of eight tasks. All three choices worked. On two other tasks it
selected nothing, received a directory and answered without reading
the missing facts. Inline delivery solved both. Cost per correct
answer was nearly identical for first-call and inline delivery.

[Measured tables](picks-tables.md) · [Sanitized evidence](../evidence/picks.jsonl) ·
[Reproduction](#reproduce)

On 2026-12-22 UTC we ran 24 sessions with `gpt-5.5-2026-04-23`.
All 56 requests completed at the default tier. They consumed
535,655 input tokens (283,648 cached) and 1,241 output tokens.
The standard-rate total was **$1.439089**. The private ledger
matched the published usage for all 56 requests. No paid retries or
discarded paid trials were needed.

| Delivery | Exact | Requests | Total tokens | Cached input fraction | USD | Wall seconds | USD per correct answer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Inline | 8/8 | 16 | 180,449 | 41.49% | 0.572986 | 49.651 | 0.07162 |
| Deferred batch | 6/8 | 22 | 198,010 | 63.91% | 0.435739 | 59.247 | 0.07262 |
| Autonomous first call | 6/8 | 18 | 158,437 | 52.33% | 0.430364 | 54.418 | 0.07173 |

Relative to inline, first-call selection used **12.20% fewer tokens**
and cost **24.89% less**, but took **9.60% longer** and missed two
answers. Dividing each arm's entire cost by its correct answers
includes the cost of failures. We did not retry failures until correct.

Relative to deferred reads, the first-call arm saved four requests,
19.99% of tokens and 8.15% of wall time at the same score.
The cost difference was just $0.005375 (1.23%). Deferred reads had
43,520 more cached input tokens. Pricing the *same* requests with
zero cache credit would give $1.003675 for deferred and $0.802460
for first-call selection. Those are counterfactual prices. Some
source decisions already received cached input, so the observed
rates also reflect reuse outside a given trial.

### What changed by document

- On the 18- and 48-page PDFs, first-call selection solved both and
  used 42.52% fewer tokens than inline. It cost 60.80% less but took
  29.31% longer. Deferred reads were slightly cheaper than first-call
  selection here ($0.112559 versus $0.118891), with a higher cache
  fraction.
- On the other six tasks the first-call arm used 11.08% **more**
  tokens and cost 15.50% more than inline. It solved four of six.
  Even when it selected the right pages on the three-page PDF, it
  requested two full page objects and used 86 more tokens than inline.
- As an exploratory check, restrict the comparison to the six tasks
  all arms solved, including the large PDFs. First-call selection cost
  29.61% less than inline but took 14.56% longer. This subset conditions
  on success and cannot replace the full comparison.

### Where the answers failed

| Task | Inline | Deferred | First-call option |
| --- | --- | --- | --- |
| Chinese OCR | Height 1,500, 12 lines and exact last line | Used `/lines/-1/text`. The invalid negative index failed the entire batch. Height and last line were null. | No selection or read. Reported height 371 with no supporting value and left the last line null. |
| Truncated PDF | Three total pages, two returned, 3,200-character cap and truncation | Answered two total pages from a directory showing two returned records. | Left total page count null without reading `/total_pages`. |

In the first-call arm the three explicit previews were the three
untruncated PDFs. Of the five omissions, short Chinese text stayed
inline, English OCR and DOCX triggered reads, and the two failures
above had no reads. The failures occurred in the directory path
shared with deferred delivery. This comparison does not attribute
them to the selector itself. It does show why enabling both
`onDemand` and `firstRead` everywhere would be risky.

### How much did follow-ups cost?

The first-call arm made two follow-up reads after **omissions**.
The requests after those decisions used 13,302 tokens, of which
11,776 were cached input. They cost $0.014543 and took 4.015 seconds
including retrieval. Deferred delivery had six reads with 56,963
subsequent tokens, $0.068560 and 14.871 seconds. That includes
$0.009468 and 3.214 seconds after the failed OCR batch.
All figures are already included in the totals above.

**No paid trial selected a wrong page and then corrected it.**
We cannot infer the real charge of that event from an omission or
an unanswered question. To isolate the effect, we ran a separate
[local control](../tests/longtext/miss.py) on the real 48-page PDF.
The scripted caller always requested total pages and the text of
one page. The question required page 47.

| Scripted selection | Result | Requests | Input | Generated | Text tokens |
| --- | --- | ---: | ---: | ---: | ---: |
| Page 47 | Sufficient preview | 2 | 27,485 | 51 | 27,536 |
| Page 1 | Read page 47 after the wrong preview | 3 | 42,195 | 78 | 42,273 |
| Page 49 | Missing pointer triggered inline delivery | 2 | 54,396 | 51 | 54,447 |

Choosing a valid but irrelevant page added **14,737 local tokens
(+53.52%)** and one request. Choosing a nonexistent page added
26,911 tokens (+97.73%) without a third turn. All three scripted
answers matched the key. These are OpenCode item counts using the
[Study 9 method](first.md#accounting), without the paid adapter's
extra function. They measure neither provider usage nor model
recovery behavior. No simulated result enters the paid tables.

### Recommendation and limits

Use inline delivery for ordinary documents. Consider first-call
selection when the caller can identify a small page range on a large
result and cost matters more than latency. Test a fallback to inline
on omitted selectors before widening the default. That policy was
not tested here. For frequently requested metadata, a small fixed
preview is another option.

These are eight synthetic questions, one model snapshot and a
single run per condition. The adapter allows one follow-up, so it
cannot measure a second repair attempt. Real cache routing, server
load and network waits varied. Part of a separate local dry run
overlapped the first few paid sessions. The clock includes local
work. Small time differences do not establish a reproducible speedup.

An initial local preflight stopped on a non-JSON DOCX result. Four
isolated DOCX checks, a fresh eight-task preflight and the full
24-session dry run then passed. The cause remains unknown. This was
outside the paid run and is not a model error.

## Question

[Study 9](first.md) supplied the exact fields up front. Here the
caller knows the task and tool but must decide whether to request
specific fields before seeing the result. Does this reduce total
cost and elapsed time while preserving exact answers? What happens
if the chosen fields turn out to be insufficient?

We compare all eight [public questions and sources](feedback.md#protocol)
and separately inspect the original six tasks. Two large PDFs drove
most of the previous token reduction. We would keep the feature
opt-in if accuracy fell, if fewer tokens failed to translate to lower
cost and time, or if the gains depended on a narrow class of inputs.
One observation per task and arm cannot establish general reliability.

## Protocol

The sources are Apple Vision OCR, PDF Reader, MarkItDown and
Filesystem. OpenCode 2.6.6 uses Code Mode for English OCR, DOCX and
the truncated PDF. It uses Direct for Chinese OCR, Chinese text and
the other three PDFs. The [schedule](../tests/longtext/first.py)
rotates through the six orders on the first six tasks and uses
opposite orders on the 18- and 48-page PDFs. Each trial runs in a
fresh OpenCode session on the same synthetic inputs. Each source
is executed once per trial. A normalized digest binds every source
to the corresponding [published original](../evidence/feedback.jsonl).

| Arm | Initial delivery | Further access |
| --- | --- | --- |
| `eager` | Inline result with reversible full-text compression where eligible | No read needed |
| `deferred` | Directory when large enough | Up to one read, including a batch or the entire JSON |
| `first` | GPT-5.5 can specify `_mcpOutput` or leave it out | Same as deferred |

Both reader arms enable `stableReader` and `batchRead`, with a
524,288-byte read limit. All arms use the same deduplication and
reversible compression settings, PDF output-schema exception and
1,048,576-byte OpenCode tool-output limit. No preset preview, size
forecast, cache-based routing or answer key is supplied. These limits
are higher than the [normal deployment limits](scale.md#deployment-limits).

### What the model controls

Each session starts with a paid source decision. An isolated Responses
adapter sends the task, OpenCode catalog and a constrained
`open_source` function. It binds the document, tool name and native
arguments in the harness. The first arm offers the selector as an
optional argument using the reader's array schema. The two controls
call the same function with an empty object. No separate planning
request is made. The adapter serializes only the validated selection
into the original Direct call or a fixed Code Mode program.
No model-written program runs. Subsequent requests contain the
actual normalized OpenCode call and result, including the selected
paths. The wrapper remains in the catalog. This setup measures
selection on a designated tool. It does not test discovery of the
option in an unrestricted agent or the cost of generating native
file arguments or JavaScript.

On a directory, GPT-5.5 may answer immediately or use one
`mcp_output_read` on the current reference. A final request after a
read cannot call tools. One read can select several fields or take
the root. An invalid read can exhaust the opportunity to recover.
The provider's [tool choice controls](https://developers.openai.com/api/docs/guides/function-calling#tool-choice)
restrict the actions. The harness also checks the reference and
argument keys locally. Requests use `store: false`, reasoning effort
`none`, no parallel calls, 512 output tokens maximum and a fresh
cache key per trial, reused within that trial. A distinct key does
not guarantee a cold cache.

### How to interpret a miss

- **Preview** means every selected value was delivered alongside the
  directory. A follow-up here may indicate incomplete selection or a
  decision to double-check. A read alone cannot distinguish them.
- **Directory** means the model did not supply a selection. A subsequent
  read is deferred access. It is counted separately from a preview miss.
- **Invalid** means at least one JSON Pointer or range failed to resolve.
  The existing plugin falls back to inline delivery. That can add input
  tokens without adding an extra turn.
- **Inline** also covers valid selections that save fewer than 512
  UTF-16 code units. A broad selection may cost more than eager delivery.

The scorer checks the model's JSON object against the fixed answer
key including types. It keeps wrong answers in every cost and timing
denominator. It verifies directory fields, previews, read arguments
and results against the source. It checks inline fallbacks against
the [prior inline captures](../evidence/first.jsonl). OCR paths are
normalized to `/tmp/bench/fixtures` before sending. The compact
checksum was created before that substitution. Offline comparisons
check its format and compare every other field with the earlier
capture. We also verified the original checksums locally using the
actual fixture paths with the plugin's decoder.
A simulated run cannot enter the live tables.

## Accounting

Every request counts, including the source decision, the read decision,
repeated tool definitions, tool replies and final answer. Total tokens
are input plus output. The cache fraction is the sum of
[`cached_tokens`](https://developers.openai.com/api/docs/guides/prompt-caching/)
divided by the sum of input tokens. Cached input is already included
in input. We price actual usage at the
[GPT-5.5 standard rates](https://developers.openai.com/api/docs/models/gpt-5.5).
The formula in USD is
`(5 × (input − cached) + 0.50 × cached + 30 × output) / 1,000,000`.
This is a usage-based cost estimate, before credits or taxes. No
billing export is used.

API time covers the client wait for each request, including local
budget bookkeeping and network time. Wall time runs from OpenCode
launch to receipt of the final answer by the adapter. It includes
source execution and any read. It excludes the five-second Python
server prestart, setup and teardown. The reported tail after a read
counts the **entire third request**, including final answer tokens.
Its wall time starts after the model chooses the read. These amounts
are part of the totals. They cannot tell us exactly what the model
would have spent to answer without reading. The paired comparisons
include the full expense on both sides.

## Reproduce

Run the offline tests with Python 3.12 from the repository root.
The first tokenizer download needs network access.

```sh
set -eu
umask 077
lab="$(mktemp -d /tmp/mcp-picks.XXXXXX)"
repo="$(pwd)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
python -B -m unittest tests.longtext.test_picks
python -B -m tests.longtext.picks > "$lab/tables.md"
diff -u docs/picks-tables.md "$lab/tables.md"
```

For a fresh experiment use the [pinned macOS setup](choice.md#fresh-live-sources)
through `tests.longtext.make_inputs`, including the environment exports.
Continue from the lab directory. This first command uses real sources
and simulated decisions, including a missing field, with no provider
requests.

```sh
python -B -m tests.longtext.picks_run dry.jsonl
python -B -m tests.longtext.miss
```

The second command prints the three local controls in the order shown
above. Random result references can change their token counts slightly.

**The next command spends money.** Supply `OPENAI_API_KEY` to that
process only or append `--keychain` for the [project's macOS entry](cache.md#optional-paid-replay).
Only use generated public inputs in an isolated directory. Check
current pricing before running.

```sh
python -B -m tests.longtext.picks_run live.jsonl --send
python -B -m tests.longtext.picks live.jsonl
```

The local guard reserves twice the serialized token estimate plus
2,048 extra input tokens and the maximum output for each request.
It stops before the next reservation could cross USD 8 or 72
attempts. Each run needs new paths. A transport failure leaves the
reservation outstanding in the private ledger. Inspect it before
considering another run. This is a per-run guard, not an account
spend limit. Review local files before sharing. Publish neither
credentials nor private logs.

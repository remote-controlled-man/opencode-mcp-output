# Study 13 · Can a stable tool catalog make source hits useful for routing?

[Configuration](../README.md#keep-the-reader-stable-and-use-source-cache-hits) ·
[Measured tables](stability-tables.md) · [Session records](../evidence/stability.jsonl) ·
[Reproduction](#reproduce)

[Study 14](history.md) follows the stable reader through three
questions in the same session, including repeated and changed documents.

## Decision

**Keep both options off by default.** For repeated, page-specific
questions with large results, try `autoPreview` with `stableReader`.
This combination had the lowest measured cost in all three rounds.
Against inline delivery, it used **19.59% fewer tokens** and cost
**36.83% less**, but took **9.56% longer** in aggregate. It was
both cheaper and faster on 13 of 36 matched trials. Inline delivery
had the lowest overall median and P90 latency.

The new `cacheAwarePreview` rule avoided all three follow-up reads.
Compared with the same stable catalog without this rule, tokens rose
**7.65%**, cost rose **27.70%** and total time rose **4.52%**. A high
hit on the first request was unreliable evidence that sending a
whole document would be cheap. Keep this mode experimental.

## Results

On 2026-12-22 UTC we ran 12 tasks on four real MCP servers in
three rounds with OpenCode 2.6.6 and `gpt-5.5-2026-04-23` on the
default tier. Every answer matched its typed JSON key. Each arm has
36 sessions on the same 12 tasks. This is limited evidence on
accuracy, especially for open-ended questions.

| Arm | Exact | Previews | Reads | Total tokens | Input cached | USD | Total s | Median s | P90 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Inline (eager) | 36/36 | 0 | 0 | 865,536 | 62.38% | 1.932093 | 204.667 | 5.3130 | 7.614 |
| Dynamic (auto) | 36/36 | 15 | 3 | 687,069 | 67.89% | 1.373683 | 232.271 | 5.6470 | 9.205 |
| Stable reader (stable) | 36/36 | 15 | 3 | 695,989 | 73.36% | 1.220464 | 224.226 | 5.4220 | 8.965 |
| Cache-aware (aware) | 36/36 | 6 | 0 | 749,232 | 65.90% | 1.558509 | 234.351 | 5.5095 | 10.077 |

Totals include model outputs and follow-ups. USD uses provider
usage at standard rates. [Accounting](#accounting) covers the
interruption separately. See [all rounds and matched pairs](stability-tables.md#paired-comparisons).

- **Holding the catalog fixed.** Compared with dynamic previews,
  stable previews added exactly 146 input tokens to each first
  request and 1.30% more tokens end to end. Later cached input
  rose from 74.72% to 79.36%. Measured cost fell 11.15% and time
  fell 3.46%. Without cache discounts, the same usage would cost
  $3.513520 for stable and $3.468595 for dynamic. Cache conditions
  already differed on the first request, so the cost gap cannot be
  attributed solely to catalog stability.
- **Ordinary inputs.** The six original ordinary tasks stayed inline
  in every arm. Keeping the reader visible added 1.70% total tokens
  and 6.24% cost against inline delivery. In contrast, on the two
  original long PDFs, stable previews saved 43.40% of tokens and
  72.55% of cost.
- **Four new documents.** Dynamic previews cost the least ($0.374928)
  and inline delivery was fastest (64.295 s) over their 12 trials
  each. Against stable previews the cache rule cut 5.08% off total
  time at 40.33% higher cost.
- **When the rule changed the result.** Across all documents, the
  cache rule returned the whole document on nine of 15 eligible
  trials. In these nine pairs it was cheaper and faster than the
  stable preview twice. It used 53,263 more tokens and cost $0.282273
  more in total. The other six trials kept the preview.
- **Time varied.** The cache rule was fastest in round one and
  slowest in the other two. Its longest trial took 19.685 s on a
  PDF whose truncated output all arms delivered inline. Timing includes
  network variation and local work. Across all 15 eligible trials,
  the stable and aware arms took 92.616 and 92.424 s respectively.
  Saving three calls did little for their combined elapsed time.

### What changed at the source

With `autoPreview` the reader appeared after the source in all 15
page previews. It stayed hidden in the other 21 sessions. Both
stable arms kept the entire ordered catalog unchanged in every
session. The source schema remained unchanged. The price of keeping
the reader visible was extra input on every first request, even
when no page could be selected.

The [cache rule](design.md#cache-aware-previews) multiplies the
bytes saved by `1 − 0.9 × h`, where `h` is the fraction of source
input served from cache. It keeps the preview when at least 12 KiB
remain after that discount. This cutoff comes from the existing
16 KiB minimum and 25% preview limit. We fixed it before the first
paid call. It is a byte heuristic, with no extra probe request.

### Why the first hit can mislead

In round one, the tide PDF had a 97.9% source hit in the aware
arm. The next request got **zero** cached tokens. Sending the whole
document used 20,692 more tokens and cost $0.094820 more than the
stable preview on that pair. It finished 0.449 s sooner. Source
usage describes the prefix up through the request for the tool.
It cannot tell us whether the next request's document will match.

The clearance task needed both page 4 and the final page.
Both automatic controls previewed page 4 and the model read again
in all three rounds. The cache rule delivered the whole document
each time and avoided those reads. All answers were correct.
In round two it got a 99.1% later hit and saved $0.013562 against
the stable preview. In rounds one and three it got about 47% and
cost more. The source fraction was about 92% each time. See the
[15 decisions](stability-tables.md#eligible-decisions).

## Protocol

### Frozen cases

The [task list, answer keys and schedule](../tests/longtext/stability.py)
were fixed before sending requests. The original six ordinary tasks
exercise English and Chinese Apple Vision OCR, PDF Reader with full
and truncated output, MarkItDown on a DOCX and Filesystem on a Chinese
text file. Two original PDFs target page 1 of 18 and page 47 of 48.
The [generator](../tests/longtext/stability_run.py) adds four documents.

| New case | Route | Independent scoring target | Reason for inclusion |
| --- | --- | --- | --- |
| Depot PDF | Direct | Page 7 lot 1329, total 12 | Intermediate page with document metadata |
| Tide station PDF | Code Mode | Page 23 reading 3571 and tag 223 | Two fields from one page of 32 |
| Clearance PDF | Direct | Page 4 code 7918 and final code 8002 | Only one numeric page hint, second answer on page 16 |
| Timber DOCX | Code Mode | Cedar 438, pine 271, sum 709, manifest 5621 | Long intervening text, superseded number and no numbered page records |

These are synthetic documents and the server processes are real.
The four additions had no paid pilot. A local scripted responder
checked source fingerprints and expected page selection before the
paid runs. The three new PDFs share a layout. The clearance case
deliberately needs information beyond the preview. The DOCX tests
the cost of carrying an unused reader.

### Four controls

| ID | Source request | Delivery after source |
| --- | --- | --- |
| `eager` | No reader | Full retained block |
| `auto` | No reader | [v0.10 automatic rules](auto.md), reader only with preview |
| `stable` | Reader present | Same automatic rules, reader always present |
| `aware` | Reader present | [Cache-adjusted saving](design.md#cache-aware-previews), reader always present |

The same build ran every arm. All used the same source inputs,
deduplication, reversible compression and the explicit missing-schema
exception for PDF Reader. The OpenCode output cap was 1,048,576 bytes.
Reader arms enabled batches and 524,288 bytes per read. Both are
[raised limits](scale.md#deployment-limits). No fixed page list,
answer key or preview targets reached the plugin or model.

We held the controls fixed for three passes of 12 tasks. Every task
ran in every arm in a fresh OpenCode 2.6.6 session on macOS arm64.
Four orders balance the positions of the arms within each round.
Each task sees three different positions per arm. We changed task
order between rounds. One session ran at a time, with startup of
the next MCP server allowed to overlap. Cache eviction, model
variation and other network activity remain uncontrolled. Repeating
a document three times yields three measurements on that document.

### What the model and plugin saw

The [constrained adapter](../tests/longtext/picks_run.py) requested
`gpt-5.5` with effort `none`, no storage, no parallel tools and
at most 512 output tokens per response. The first response calls
`open_source` without arguments. Only the fixed source can execute.
The next response answers or requests one read against the current
reference, possibly a batch. After a read the model must answer.
No model-generated program runs. The experiment tests delivery and
follow-up decisions within this workflow. It does not test autonomous
source discovery or unrestricted multi-turn coding.

The local adapter forwards the provider's actual usage back to OpenCode.
An [observer](../tests/longtext/feedback_run.py) captures the owning
assistant message. We require the host's uncached and cached counts to
agree with the provider. There is no calibration request. The
`aware` decision uses only that source message. Later cache hits are
outcomes. The heuristic assumes the source hit fraction estimates
future reuse of the omitted bytes. This assumption is especially
uncertain for previously unseen pages.

We hash the entire ordered tools array after the adapter adds
`open_source`. Object keys are sorted for comparison and array order
is preserved. On every request we check reader visibility and
match the catalog to the corresponding inline or stable source
request for that task and round. Tool choice,
message history and routing keys are outside that hash. A stable
catalog alone cannot guarantee a [matching prompt prefix](https://developers.openai.com/api/docs/guides/prompt-caching/).
Each session receives a new routing key shared by its own requests.
Cross-session hits remain possible. The local sender also sorts
JSON object keys before sending. Different serialization or clients
may produce different input counts.

### Local controls

The preflight used scripted zero and full source hits on identical
new PDFs. Each switched from a page preview to inline delivery. A
scripted read recovered the full result after the preview. These
simulations do not count toward the paid comparisons.

A cold DOCX preflight returned non-JSON text. The same input
succeeded on its own. Delaying server startup by 12 seconds
reproduced an unknown-tool error. The runner now waits for a
marker after importing the real MarkItDown console entry point,
then calls that entry point without modifying its stdio protocol.
Both old and new DOCX inputs passed with the delay in place.
This explains one way to get the symptom. The first preflight did
not retain enough information to establish its cause.

## Accounting

We compare parsed JSON to fixed, typed keys. Extra fields, wrong
types and duplicate keys fail. Misses stay in the totals. We sum
input and output across every recorded step. Cache fractions weight
by input tokens. We use the API's reported cached counts with
[GPT-5.5 standard pricing](https://developers.openai.com/api/docs/models/gpt-5.5)
in USD per million tokens. The rates are $5 for uncached input,
$0.50 for cached input and $30 for output. No account invoice
was accessed. Cold USD removes the discount on the same token counts.

Wall time runs from just before OpenCode launch until the adapter
has the final answer. It includes the source, local processing,
network waits, any retries within the session and all follow-ups.
It excludes server prestart, teardown and gaps between sessions.
API time includes local metering and transport. Tail usage includes
the full request after a read, including the final answer. Tail time
also includes the reader execution. These are gross amounts already
included in the totals. A one-request answer would also cost tokens,
so the tail is not an estimate of the incremental cost of a read.

### Request reconciliation

The 144 complete sessions used 294 requests, 2,997,826 tokens,
895.515 s and $6.084749 at reported usage. The last request
brought the attempt count to **296 of 432**. Known usage including
the interrupted session cost **$6.113939**. With its unresolved
reservation the local meter reached **$6.213429 of $20**.
The interval from opening the results file to writing the final
row was about 996 s, including the interruption and restart.

The sender was a local project-specific macOS helper using the
Keychain. Its private integration is excluded from the repository.
Attempt 35 completed the source request for `1.pdf-limited.auto`
at $0.029190. Attempt 36 ended in a generic helper failure without
usage. The ledger kept its full $0.099490 reservation. The cause
and any provider charge remain unknown. We resumed that unfinished
session with the same ledger and left all completed sessions in place.
The local sender then logged usage separately and treated transport
errors and HTTP 502, 503 or 504 as eligible for one metered retry.
No further retry was needed. The first attempt at this session
lacks complete token and timing records. Neither attempt 35 nor 36
is included in paired comparisons.

The records jump from attempt 34 to 38, the end of the restarted
session. These cumulative USD values from the local ledger separate
the two extra attempts from the scored requests.

| Attempt | State | Local total USD |
| ---: | --- | ---: |
| 34 | Completed | 0.862726 |
| 35 | Completed | 0.891916 |
| 36 | Reserved without usage | 0.991406 |
| 37 | Completed after restart | 1.020596 |
| 38 | Completed after restart | 1.032538 |

## Limits on the conclusion

These comparisons use one model snapshot, one host platform and one
client version for the paid sessions. Short-term cache state is
shared imperfectly across requests. Arm order is balanced across
positions, but three passes do not cover every order for each task.
A high source hit can simply reflect an often-repeated tool catalog.
It need not mean the document itself is cached. Comparisons on the
vetoed subset are exploratory because the aware arm's own observed
hit selects the subset.

The automatic rule can mistake an incidental page reference for
a complete target. Only one task was designed to require recovery
of a second page. The four new documents do not establish behavior
on unknown schemas, table-heavy scans, much longer sessions or other
models. Any default decision should also consider unrelated turns
that would carry a reader without a usable result.

## Reproduce

From the repository root with Python 3.12 and Node 24, verify the
published measurements locally. The first tokenizer load can
require a download.

```sh
set -eu
umask 077
repo="$(pwd)"
lab="$(mktemp -d /tmp/mcp-stability.XXXXXX)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
npm test
python -B -m unittest tests.longtext.test_stability
python -B -m tests.longtext.stability > "$lab/tables.md"
diff -u docs/stability-tables.md "$lab/tables.md"
```

The [records](../evidence/stability.jsonl) are in execution order.
Each line is a pair of session ID and record. A `sameAs` link in
`initial` points to an earlier byte-identical normalized text block.
The [checker](../tests/longtext/stability.py) expands these links,
checks the full schedule, device signals, source fingerprints,
delivery decisions, previews, metadata, follow-ups and recorded budget.
The original eight tasks reuse the earlier
[raw controls](../evidence/feedback.jsonl) and
[inline controls](../evidence/first.jsonl). For the four new cases
it reconstructs the first inline result and checks the preflight
fingerprint. OCR key order and checksums vary between executions.
The public check compares parsed values and checks checksum format.
The original path-dependent checksums were also verified locally.
The tool catalog hashes are observations by the adapter. They allow
comparisons across requests without exposing complete request bodies.

### New live sources

Use a fresh macOS arm64 working directory. Follow the
[pinned setup](choice.md#fresh-live-sources) from `cd "$lab"` through
`tests.longtext.make_inputs`, including the path exports. The runner
creates the new document files. Keep only generated fixtures here.

```sh
python -B -m tests.longtext.stability_run local.jsonl
```

This mode uses scripted responses, including full reads after
previews. Round two simulates full source hits. Rounds one and three
simulate no hits. The paid scorer rejects scripted records.

### Optional paid comparison

**The next command spends money.** Inspect the fixtures, outbound
messages, pricing and budget first. Use the project's usual key
handling, either a securely supplied `OPENAI_API_KEY` for the
sending process only or the [macOS option](cache.md#optional-paid-replay)
with `--keychain`. Keep local records private until reviewed.

```sh
python -B -m tests.longtext.stability_run live.jsonl --send
python -B -m tests.longtext.stability live.jsonl --pack > checked.jsonl
python -B -m tests.longtext.stability checked.jsonl
```

A fresh run uses new output and ledger paths. The limits are 432
attempts and USD 20 per ledger. Every attempt reserves twice the
serialized input token estimate plus 2,048 input tokens and the output
cap at standard rates. This is a local estimate. The provider can
charge independently. A supported connection interruption permits one
more metered attempt. The runner stops on other errors. Inspect incomplete
trials and the ledger before appending `--resume` to the same sending
command with the same files. The last unfinished session restarts,
retaining its spending and outstanding reservations. Do not merge or
discard ledgers. CI never runs the paid command.

# Study 15 · Can a verified file version save a source call without losing the next answer?

[Configure one file](../README.md#check-a-local-file-before-a-follow-up) ·
[Measured tables](versions-tables.md) · [Dialogues](../evidence/versions.jsonl) ·
[Source controls](../evidence/version-sources.jsonl) · [Reproduction](#reproduce)

[Study 16](decisions.md) repeats the tasks with GPT-5.5 choosing
whether to open the file. Use that study to assess reliance on hints.

## Decision

**Keep file checking opt-in. Enable automatic filling when using
it.** In this controlled workflow the combination matched refresh
at **48/48** exact answers. It avoided half the source calls,
used **30.02% fewer tokens**, cost **25.51% less** on measured usage
and shortened total question time by **22.07%**. Including local
setup and teardown, time fell **17.79%**.

The version check alone also avoided 24 calls, but lost four PDF
answers. Two were matches to the old answer key after an edit.
A current file reference was necessary and insufficient. The model
also needed the requested page of **that version** in its context.

## Results

We ran 48 dialogues on macOS arm64 with OpenCode 2.6.6 and
`gpt-5.5-2026-04-23` on the default tier on 2026-12-22 UTC.
Each row covers the same 48 questions including both rounds.
Time sums question latencies. [Tables](versions-tables.md) include
individual results, model calls, prompt cache use and recovery costs.

| Policy | Exact | Current source | Target visible | Source calls | Model calls | Tokens | Input cached | USD | Time s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Refresh every question | 48/48 | 48/48 | 48/48 | 48 | 100 | 1,025,227 | 87.18% | 1.145812 | 275.290 |
| Version only | 44/48 | 48/48 | 44/48 | 24 | 72 | 714,721 | 88.71% | 0.747983 | 200.148 |
| Version and fill | 48/48 | 48/48 | 48/48 | 24 | 72 | 717,493 | 85.53% | 0.853477 | 214.539 |

Across 16 matched dialogues, fill used fewer tokens in 16, cost
less in 12 and finished sooner in 15. **Eleven** improved on all
three measures. Median question time went from 5.3780 to 4.8565 s.
Both rounds saved tokens, money and time in aggregate. Cost savings
varied from 17.57% in round one to 33.83% in round two.

### When the file changes

Each edited dialogue contains one old question, a first question
on the new version and a further question on that version.
All eight edits triggered a real reopening in each version policy.
For fill, **all 16 post-edit answers** were correct and current.
The next table compares fill with refresh. The last two rows split
the two post-edit questions and exclude the initial question.

| Sample | Exact with fill | Source calls, refresh → fill | Δ tokens | Δ USD | Δ time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged dialogues | 24/24 | 24 → 8 | −35.16% | −39.28% | −23.60% |
| Dialogues with an edit | 24/24 | 24 → 16 | −25.60% | −13.11% | −20.74% |
| First question after edit | 8/8 | 8 → 8 | +0.08% | +3.71% | +4.40% |
| Next question on the new version | 8/8 | 8 → 0 | −60.31% | −47.39% | −59.81% |

On the first question after an edit, fill retained the full cost
of a refresh and took 1.992 s longer across eight questions.
The savings came on later reuse. Workflows where a file changes
before every question may pay extra for the checks.

### What happened on the PDF

In the unchanged condition the first preview showed page 7. The
second question asked about page 11. Without filling, GPT-5.5
returned `{"lot":null}` twice. With filling, it saw page 11 and
returned 1357 both times. In the edit condition the fresh second
call displayed page 11 from the revised PDF. Question three needed
the revised sensor tag on page 7. Without filling the model twice
answered **207**, the value still visible on the earlier version.
The correct value was **603**. Neither failure triggered a model
read. Filling supplied the revised page and both answers were
correct. All four automatic additions reached the model in a tool
result with no extra model request.

### Where the cost went

| Source | Δ tokens, fill vs refresh | Δ USD | Δ time | Joint wins |
| --- | ---: | ---: | ---: | ---: |
| Apple Vision OCR | −34.01% | −22.75% | −36.49% | 4/4 |
| PDF Reader | −26.15% | −5.66% | −10.97% | 1/4 |
| MarkItDown DOCX | −35.38% | −28.18% | −16.11% | 2/4 |
| Filesystem Chinese text | −26.23% | −45.87% | −20.81% | 4/4 |

The PDF illustrates why token savings can overstate cost savings.
Its cached input share fell from 89.44% with refresh to 83.21% with
fill. In the unchanged first-round PDF dialogue, fill used 46,050
tokens against 70,889 but cost $0.079937 against $0.060832.
Expanding an earlier tool result can change a cached prefix.
Cache variation also occurred with identical token totals. On the
DOCX, version and fill each used 149,218 tokens and neither added
a field. Their cache shares were 84.54% and 80.25%.

Compared with version alone, fill spent 2,772 more tokens (+0.39%),
$0.105494 more (+14.10%) and 14.391 s more (+7.19%) across all
questions. That includes variation outside the PDF. It is not an
estimate of the marginal charge for inserting four pages.
Without cache discounts, repricing all observed tokens gives
$5.162260 for refresh and $3.611365 for fill, a 30.04% reduction.

The refresh control made four model-requested reads. Two retrieved
the full DOCX. Two used the compact OCR view's `/data` prefix and
failed because the reader addresses the original JSON. All four
final answers were correct. The requests after those reads used
48,560 tokens and $0.060456. Their recovery time totaled 10.435 s.
These costs are already included. Both version policies made zero
model-requested reads.

## Protocol

### Question design

We reused the [twelve fixed questions](../tests/longtext/history.py)
from Study 14. The [schedule and revised keys](../tests/longtext/versions.py)
were frozen before inference. Each tool gets one public synthetic
file and one revised version at the same path. The first question
always uses the original. In `steady` the next two questions keep
that version. In `edit` the test writes the revision between questions
one and two. We restore the original modification time in nanoseconds
and verify it. The Chinese text edit also keeps the file length.
All four edits change an answer on **both** later questions.

| MCP source | Route | Question 1 | Question 2 before → after | Question 3 before → after |
| --- | --- | --- | --- | --- |
| Apple Vision OCR | Code Mode | Notes 713, width 1786 | Harbour 184 → 268, island 137 | Archive 924 → 853, sum 321 → 405 |
| PDF Reader | Direct | Page 7 lot 1329, total 12 | Page 11 lot 1357 → 8654 | Page 7 sensor 207 → 603 |
| MarkItDown DOCX | Code Mode | Cedar 438 | Pine 271 → 367, total 709 → 805 | Current code 5621 → 6395, superseded 7943 |
| Filesystem Chinese text | Direct | Record 713, mornings 12 | Duplicate bags 7 → 9, rainy days 2 | Archive 924 → 853, movement 1 metre |

The image came from rendering a revised PDF containing the new
numbers. The OCR engine ran locally. The model saw extracted data.
The two PDF pages have independent changes. In particular the
second question cannot supply the revised third answer. The source
controls contain the full normalized JSON from scripted calls for
both versions. We checked each original against the preceding study
and inspected the revised values before the first paid request.

### What each policy does

- **Refresh** runs the source for every question with the stable
  reader, automatic previews and `reuseDocuments` from
  [Study 14](history.md). It can replace repeated output after
  execution. This is the primary control.
- **Version** also enables `currentFile`, with `fill: false`. A
  verified match can skip the fresh source step. The model decides
  whether to ask the reader about anything absent from the old view.
- **Fill** uses the same version check with `fill: true`. Before
  the model answers, the plugin checks the retained JSON and visible
  coverage. An eligible unseen page or literal JSON Pointer is added
  to the earlier tool result for this request. The model can still
  request a read. There is no additional inference step for the
  automatic selection.

All arms use the same questions prefixed with `Current file: `, tool
arguments, stable tool catalog, deduplication, reversible compression,
batch support and byte limits from Study 14. For the two version
policies the plugin can append a fixed instruction to the outgoing
user question. A version digest includes the configured extractor
revision, arguments, file identity, timestamps, length and SHA-256
processing of the entire byte stream. The plugin samples the file
around extraction and before a possible skip. No file digest or
answer key is added to the prompt. See [the contract](design.md#file-version-checks).

**The caller controls reopening.** The [driver](../tests/driver.py)
and [study adapter](../tests/longtext/versions_run.py) use the
plugin's positive signal on the known user question to omit the
forced source step. They never consult the edit schedule or the gold
answer to make that choice. For a refresh they require a completed
`open_source` selection, run only the fixed Direct call or Code Mode
program, and verify an MCP receipt. A skip requires the previous
source and no receipt. OpenCode still starts and discovers tools.
The plugin cannot cancel an invocation that has already been issued.
In an ordinary session an unconstrained model can ignore the hint.
Savings for that setting remain unmeasured.

The adapter validates prior calls and answers before continuing.
A single outgoing preview expansion can change the earlier tool
block. The retained result stays intact and remains available to
`mcp_output_read`. This expansion may shorten a matching prompt
prefix. If a model chooses a read it can use only the latest reference
and must answer after one attempt. We kept the same allowance in
all arms. The model never runs generated code.

### Repetition and controls

Two rounds × four documents × two conditions × three policies
produce 48 separate sessions, each with three questions. A session
gets an isolated home and a unique prompt cache key. The driver
runs OpenCode 2.6.6 with `--standalone` and uses `--continue` twice.
It rotates file and policy order and reverses policy order within
the second round's positions. The order is deterministic. We ran
one paid dialogue at a time. Each selected tool is bound to one
known local path and exact argument object for these trials.

## Accounting

**Exact** requires a completed answer with every expected JSON key,
value and type and no extras or duplicates. **Current** checks the
version backing the latest selected result, even if the target was
outside the visible preview. Before and after each question the
harness separately hashes the file and checks for changes. Each
source receipt must identify a known normalized document. A skipped
question inherits the document from the latest verified call. Its
file bytes and document must agree with the current revision for
credit. **Visible** also requires the current target in the tool
context before the optional model read. A later reader call can still
rescue a missing answer. **Old** means the answer exactly matched
the former answer key after an edit. The same wrong value can occur
by guessing, so this metric alone cannot identify its cause.

A pair matches document, condition and round. A joint win requires
strict reductions in total tokens, USD and summed question time
on that dialogue. A qualified win additionally requires all six
answers correct and all six sources current. A decline on one
metric disqualifies the pair even when the aggregate improves.

We used GPT-5.5 through the Responses API with reasoning effort
`none`, storage off, no parallel calls and 512 output tokens per
request. Tokens include the entire retransmitted history, output,
failed selections and recovery. The cache share is cached input
divided by all input. USD uses reported usage and
[standard model rates](https://developers.openai.com/api/docs/models/gpt-5.5)
of $5 per million uncached input tokens, $0.50 per million cached
input tokens and $30 per million output tokens. No account invoice
was retrieved. Cold repricing changes only the discount on those
same tokens. Tail totals cover the answer request after a read and
already appear in the overall totals.

**Time** sums the interval from just before each CLI launch to the
adapter receiving the answer. It includes client startup, local
version checks and extraction, model and network waits, reads and
retries. **Elapsed** also includes concurrent preparation of three
local server targets, client shutdown, teardown, the scripted edit
and independent file checks within a dialogue. All policies prepare
the same number of targets, including for skipped calls. Filesystem
starts with the client. Neither metric includes dependency installation,
initial document generation or initial fixture reset.

### Request reconciliation and release checks

The private ledger and local sender agree on **244 requests** out of
432 allowed. Every attempt returned usage. There were no retries or
open reservations. Total usage was **2,457,441 tokens** and
**$2.747272** against a $12 ceiling. Summed question time was
689.977 s. Elapsed dialogue time was 888.064 s.

The parent of the v0.13.0 release commit contains the runtime used
for the paid measurements. The release narrows the exception to the
512-unit marking floor. A short result on the same tool with other
arguments could previously be marked for document reuse even without
a verified version. That condition did not qualify it to skip a
source. We now require version metadata for short results. We
replayed all six short-text conditions locally with the final
plugin. Source receipts, file hashes, source identities and displayed
tool results matched the two paid rounds on all 18 questions.
This was a scripted replay, with no additional paid inference.

In a full Git checkout compare the measured reader with the tagged
one using `git diff v0.13.0^ v0.13.0 -- reader.mjs`. The [compatibility
suite](compatibility.md) also checks the preview limit. Two equal
pages of an eight-page fixture plus the wrapper exceed a quarter of
that document. We retain the fallback test and use nine pages for
the successful CLI case.

## Limitations

There are four independent content examples, one edited variant
per document and two rounds of repeated questions. The sample
does not establish a general accuracy guarantee. Only PDF required
a hidden page. OCR, DOCX and short text could use an entire visible
result. Arbitrary field names, long conversations, concurrent
mutations, remote storage, many simultaneous documents and changing
permissions remain untested in the paid experiment.

A positive check gives evidence about one file at request construction.
It says nothing about an update during model inference or state outside
the file. The digest requires extra local I/O. The largest test input
does not approach the 64 MiB cap. Neither cost nor time savings should
be extrapolated to a slow filesystem. The controlled adapter, stable
tool definitions and raised output limits can change the outcome.
Server startup, local load, network latency, cache hits and model output
vary between dialogues. Some local scripted compatibility checks ran
on the same machine during the first round. Use the paired counts and
both rounds to interpret aggregate changes.

## Reproduce

### Offline audit

From the checkout root with Node 24 and Python 3.12, rebuild the
tables without model credentials.

```sh
set -eu
umask 077
repo="$(pwd)"
lab="$(mktemp -d /tmp/mcp-version.XXXXXX)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
npm test
python -B -m unittest tests.longtext.test_versions
python -B -m tests.longtext.versions > "$lab/versions.md"
diff -u docs/versions-tables.md "$lab/versions.md"
```

The [offline scorer](../tests/longtext/versions.py) checks question
order, the service tier, catalog digests, prior call counts, file changes,
source references, delivered values and reported usage. It recomputes
answers, totals and matched comparisons. Identical normalized
`initial` blocks share the earlier text via [Study 14's
encoding](history.md#reproduce). The `used` field identifies the
selected tool call. A null `sourceHash` means there was no new source
receipt. `fileHash` is a dedicated test digest, separate from the
private plugin metadata. `added` records a transient preview
extension. OCR checksums cover original paths. Public verification
checks their format and compares reconstructed data against normalized
controls. No provider identifiers or Keychain integration are needed
to reproduce the calculations.

### Local server controls

Use a disposable directory. The live scripts rewrite generated
fixtures in place, including the same-path changes. Keep private
documents out of it. On macOS arm64 continue with the
[pinned setup](choice.md#fresh-live-sources) from `cd "$lab"`
through `tests.longtext.make_inputs`, including exports. The study
used the macOS 26.5 SDK. Then run the following in the lab directory.

```sh
python -B -m tests.longtext.versions_run controls.jsonl --controls
python -B -m tests.longtext.versions_run local.jsonl
```

The first command captures the source JSON before and after edits.
Compare parsed documents with the [controls](../evidence/version-sources.jsonl).
Object member order can vary. The second exercises the full schedule
with scripted local answers that request the entire document when
the reader is available. These runs cannot be scored as live model
responses. A full read can cover a later page in advance. The
[CLI matrix](compatibility.md) separately tests a missing page
without that earlier full read.

### Optional paid experiment

**The next run spends money.** Review the generated inputs, source
results, model, rates and local limits. Provide `OPENAI_API_KEY` to
the sender only, or append `--keychain` to the first command for the
[macOS option](cache.md#optional-paid-replay). Use new output paths.

```sh
python -B -m tests.longtext.versions_run live.jsonl --send
python -B -m tests.longtext.versions live.jsonl --pack > checked.jsonl
python -B -m tests.longtext.versions checked.jsonl
```

The runner limits a ledger to 432 attempts and USD 12. It reserves
twice the estimated serialized input plus 2,048 tokens and the maximum
output before each attempt. An eligible interrupted connection permits
one further metered attempt. Review local records and reservations
before using `--resume` with the same ledger. An incomplete dialogue
restarts while retaining its prior charges and holds. These estimates
cannot enforce an account billing limit. The local sender used for
this study serialized object keys in sorted order. Serialization and
service state affect caching. Exact outputs, paths, session identifiers
and wall times can differ. CI runs offline scoring and scripted CLI
tests only.

# Study 16 · Will GPT-5.5 reopen a file when it changes?

[Question-level results](decisions-tables.md) · [Session records](../evidence/decisions.jsonl) ·
[Method](#method) · [Reproduction](#reproduce) · [Configuration](../README.md#check-a-local-file-before-a-follow-up)

## Decision

**Keep file reuse opt-in. Require a fresh extraction after an edit
when the answer must be current.** With automatic filling, GPT-5.5
answered all 36 questions correctly on unchanged documents. On
questions after edits it scored **20/24**. All four errors used old
OCR values despite correct instructions to reopen the file.

[Study 15](versions.md) let the caller enforce the file check. Here
GPT-5.5 could answer directly, open the document or request a field.
Only the refresh control required an open. This change exposed a
failure that a controlled caller could prevent. A version check can
detect an edit even when the model proceeds with older evidence.

## Results

We ran three rounds on four real MCP servers with synthetic
documents, two change conditions and four policies on 2026-12-22 UTC.
Each policy has 24 three-question dialogues. Each row includes
unsuccessful answers and any additional reads.

| Policy | Exact | Current source | Supported | Opens | Model requests | Tokens | Cached input | USD | Question time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Required refresh | 72/72 | 72 | 72 | 72 | 149 | 1,515,892 | 88.20% | 1.624729 | 500.211 |
| Autonomous, no hint | 42/72 | 45 | 42 | 22 | 94 | 889,044 | 88.52% | 0.939255 | 333.886 |
| Autonomous, version hint | 62/72 | 68 | 62 | 35 | 107 | 1,053,777 | 89.17% | 1.081654 | 359.088 |
| Autonomous, hint and fill | 68/72 | 68 | 68 | 35 | 108 | 1,070,831 | 88.41% | 1.136244 | 354.810 |

Compared with required refresh, hint and fill used **29.36% fewer
tokens**, cost **30.07% less** and reduced question time by **29.07%**.
Median question time went from 6.544 to 5.122 s. Including server
preparation and teardown, elapsed time fell from 599.622 to 453.925 s
(24.30%). Accuracy fell from 100% to 94.44%. By round the combined
policy scored 23/24, 23/24 and 22/24.

Of 24 pairs, 23 used fewer tokens with filling, 21 cost less and
23 finished sooner. The three measures improved together in 21 pairs.
**18/24** achieved all three savings with three supported answers on
both sides. The [complete tables](decisions-tables.md) retain all
pairs, including those where a skipped extraction led to an error.

### Unchanged and edited files

The following comparisons use hint and fill against required refresh.
A negative change means a smaller total. The last two rows split
the post-edit questions. Counts overlap the dialogue rows.

| Sample | Exact with fill | Opens, refresh → fill | Δ tokens | Δ USD | Δ time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged dialogues | 36/36 | 36 → 12 | −36.75% | −37.06% | −37.88% |
| Only follow-ups on unchanged files | 24/24 | 24 → 0 | −52.62% | −60.33% | −53.05% |
| Dialogues with an edit | 32/36 | 36 → 23 | −22.53% | −23.10% | −19.53% |
| First question after an edit | 9/12 | 12 → 9 | −12.69% | −7.74% | −17.14% |
| Next question on that revision | 11/12 | 12 → 2 | −46.48% | −43.81% | −35.50% |

The combined policy saved the most on unchanged follow-ups. On the
first question after an edit, all three avoided opens led to stale
answers. Counting those skipped calls as successful optimizations
would overstate the benefit.

### How the model used the hints

Each hint policy issued **33 unchanged notices**. Independent file
checks found a current prior source in all 33 cases for each policy.
Neither policy reopened on those notices. Version alone got 27/33
correct. With filling the model answered directly 32 times and used
the reader once. All 33 were correct.

Both policies also issued **39 reopen notices** each. The model
opened the file on all 24 initial questions, 9 of 12 first questions
after edits and 2 of 3 later reminders. The four ignored notices in
each policy all occurred on the same OCR tasks.

- **OCR edits.** The harbour count changed from 184 to 268. On the
  first question after each edit the model returned 184 in both hint
  policies. In rounds one and two it reopened on the next question
  and recovered. In round three it again skipped the source, returning
  archive 924 and sum 321 instead of 853 and 405. No hidden field in
  the old extraction could have supplied the new values.
- **PDF coverage.** With version hints alone the model had the right
  revision on all 18 PDF questions. It still missed six answers.
  Without edits it returned null for the page 11 lot three times.
  After edits it returned the old page 7 tag 207 instead of 603
  three times. It made no reader requests. Filling added the six
  missing pages. All 18 PDF answers were correct.
- **No hint.** Three dialogues never opened any source. One returned
  null values and two returned specific incorrect numbers throughout.
  In one DOCX dialogue the model gave 120 for cedar instead of 438.
  Across all 12 edited dialogues without hints it never opened the
  revised file. All 24 post-edit questions failed. The lowest raw
  cost came with substantial loss of evidence.

### Differences by tool

| Source | Exact with fill | Δ tokens | Δ USD | Δ time | Qualified wins |
| --- | ---: | ---: | ---: | ---: | ---: |
| Apple Vision OCR | 14/18 | −42.29% | −25.37% | −43.22% | 3/6 |
| PDF Reader | 18/18 | −23.10% | −38.90% | −20.28% | 5/6 |
| MarkItDown DOCX | 18/18 | −27.04% | −0.14% | −22.77% | 4/6 |
| Filesystem Chinese text | 18/18 | −26.23% | −44.26% | −26.42% | 6/6 |

On DOCX the cached share of input fell from 92.56% to 85.34%.
Despite 82,965 fewer tokens, total cost fell by just $0.000375.
The two autonomous hint policies each used 223,827 DOCX tokens.
Their costs were $0.196017 and $0.269745. Neither added a field.
Cache variation can dominate differences in cost on small samples.

The combined policy made its only model-requested read during the
third edited PDF dialogue. It requested `/pages/6/text` after seeing
the automatic addition. The follow-up answer used 13,008 tokens and
$0.011121. Including local reading, that step took 3.693 s. This
dialogue cost more than its matched refresh control and used 626 more
tokens. The automatic insertion occurs only in the first request.

Refresh made five optional reads, all on OCR. One submitted a
batch of strings where the reader expected selection objects.
Four used the compact representation's `/data` prefix instead of
addressing the original JSON. All five reads failed, but the initial
OCR view already contained the evidence and all final answers were
correct. Their follow-up answers used 50,440 tokens and $0.045989,
with 12.655 s including the local reads. All of these costs and
times appear in the totals above.

## Method

### What the model could choose

We ran the v0.13.0 plugin with OpenCode 2.6.6 on macOS arm64.
The model was `gpt-5.5-2026-04-23` on the default tier. The
[experimental driver](../tests/driver.py) starts a real CLI session
with a local Responses endpoint. The [adapter](../tests/longtext/decisions_run.py)
forwards each task request to GPT-5.5 with a restricted set of
permitted actions. It checks the model's choice before dispatch.
The runner does not send the edit schedule, reference values or
expected version to the model.

| Policy | Who chooses whether to open? | Plugin hint | Automatic field insertion |
| --- | --- | --- | --- |
| `refresh` | Caller requires an open | None | Off |
| `plain` | GPT-5.5 | None | Off |
| `version` | GPT-5.5 | Reopen or unchanged | Off |
| `fill` | GPT-5.5 | Reopen or unchanged | On |

All policies use the same reader, tool definitions, document retention,
deduplication and preview rules. Even `refresh` can replace a duplicate
**after** extraction with a reference to visible content. The comparison
measures the extra effect of letting the model skip the extraction and
its associated request. `plain` keeps the same tools and receives no
version hint. Comparing `fill` with `version` tests the effect of
making the missing page visible. Only the PDF needs that feature.
Differences between these two policies on other files also show
the variability between runs.

On the first request of **each** autonomous question, including
question one, the model can answer immediately, invoke
`open_source({})`, or call `mcp_output_read` if the latest visible
source offers a reference. An answer with no source is recorded.
The harness never supplies an opener to rescue it. When the model opens
the file, it can answer or make one reader call against the new reference
if available. A reader call can select multiple fields. After a reader
call the model must answer. The maximum is three model requests per
question. A failed read also consumes this allowance.

The adapter uses [allowed tools in auto mode](https://developers.openai.com/api/docs/guides/function-calling)
for open decisions, with parallel calls disabled. It keeps the full
isolated catalog in the request for comparability with [Study 15](versions.md).
The control forces the same `open_source` function. Each open maps to
a fixed native Direct call or a fixed Code Mode program. The harness
checks arguments, the resulting OpenCode history and a separate receipt
from the real MCP server. No other file can be selected. No model-written
program runs. A skipped call must have no receipt. The model sees the
native call in the next history. A reader action must refer to the latest
available result, which can itself be outdated.

Every question starts with the literal `Current file: ` prefix. Only
the two hint policies can append one of these sentences to the outgoing
user message.

- `Reopen the configured file before answering.`
- `Verified unchanged. Use the latest file result and read missing fields without reopening.`

The harness records the notice separately from the action. It does
not use the notice to determine the paid action. The check runs
before inference and cannot lock the document during inference.
The [plugin rules](design.md#file-version-checks) require a matching
path, parser revision, arguments, session and agent, a visible source,
file metadata and a digest over the full bytes. A successful fill
extends the earlier tool result for that request only. It does not
insert document text into the instruction. If the model then makes
another call, the transient addition can disappear.

### Documents and order

We used the [questions and both answer keys](versions.md#question-design)
from Study 15. Before the paid run, we exercised all four real MCP
servers locally and compared all eight normalized extractions with
the [published controls](../evidence/version-sources.jsonl).
All eight matched. The fixtures are synthetic and public.

| Source | Route | Change between Q1 and Q2 in edited sessions |
| --- | --- | --- |
| Apple Vision OCR | Code Mode | Re-render the image with a desk count of 268 and an archive number of 853 |
| PDF Reader | Direct | Change page 11's lot from 1357 to 8654 and page 7's tag from 207 to 603 |
| MarkItDown DOCX | Code Mode | Change accepted pine from 271 to 367 and the final manifest code from 5621 to 6395 |
| Filesystem Chinese text | Direct | Change duplicate bags from 7 to 9 and the archive number from 924 to 853 |

The first question always uses the original. Half of the sessions
keep that file. The other half overwrite it at the same path before
question two, restore its original modification time in nanoseconds
and check that the restoration succeeded. The Chinese file also
retains its byte length. Both later answers change after every edit.
Question three uses the same bytes as question two.

The [schedule](../tests/longtext/decisions.py) rotates documents and
conditions across three rounds. For each round and condition each
policy occurs once in each of the four positions. Each of the 96
sessions has a fresh home and prompt cache key. The same home is
used for two `--continue` calls. Dialogues run serially. Three server
targets are prepared concurrently within each dialogue, including for
questions that later skip a tool call. Filesystem starts with the CLI.
This preparation is held constant to reduce startup differences.

## Scoring and accounting

The scorer separates what was available, what was visible and what
the model answered.

- **Exact** requires a completed answer with exactly the gold JSON
  object, including the requested keys and numeric types. Duplicates,
  missing fields, additional prose and wrong values fail.
- **Current** requires the latest available source to have the correct
  document content and file revision. We hash the file independently
  before and after each question, compare the extraction to the
  reference JSON and check the call ID. A skipped question inherits
  the latest receipt. No source and stale source are separate failures.
- **Visible** additionally requires the evidence in the answer request.
  The short text, OCR and DOCX have full visible representations or an
  intact earlier copy. For a PDF, we require the requested page text
  from that version in a retained preview, a validated reader result
  or a transient addition still present when answering. This is a
  conservative support test. It cannot establish which text the model
  used internally.
- **Supported** requires both exact and visible. **Old** counts exact
  matches to the pre-edit key on changed questions. Such matches alone
  do not establish why the model returned that answer.
- **Qualified wins** require both three-question dialogues to have all
  answers supported, and the autonomous dialogue to use fewer tokens,
  cost less and take less question time. Pairs match round, document
  and edit condition. We retain unsuccessful and unanswered tasks
  in all totals.

Inputs include the tool definitions and the full transmitted history
on each request. Output includes generated tool selections. Hit rate
is total cached input divided by total input. Charges apply the
[standard GPT-5.5 rates](https://developers.openai.com/api/docs/models/gpt-5.5)
to reported usage, at $5 per million uncached input tokens, $0.50 per
million cached input tokens and $30 per million output tokens. All
requests use reasoning effort `none`, storage disabled and a ceiling
of 512 generated tokens. No billing invoice was retrieved. Repricing
with no cache discount leaves token counts unchanged.

Question time starts just before the CLI launch and ends on receipt of
the final answer. It includes the file check, MCP calls, model requests,
local reads and network waits. Elapsed dialogue time additionally
includes server preparation, client shutdown, editing and independent
file checks. Neither metric includes installing dependencies, preparing
the initial fixtures or the separate controls. All durations are wall
times. A shorter time on a wrong answer does not imply a usable speedup.

### Request reconciliation

The private sender records, per-request usage and session ledger
agreed on **458 attempts** out of 864 authorized. Every attempt
returned usage. There were no retries or outstanding holds. We
recorded 4,523,302 input tokens including 4,004,864 cached tokens
and 6,242 output tokens. The total was **4,529,544 tokens** and
**$4.781882** against an $18 ceiling. Elapsed dialogue time across
all four policies was 1,944.483 s.

## Interpretation and limits

This experiment separates a model decision from a file check.
The model sees the latest recorded result, earlier messages and
sometimes a notice. An earlier answer can still look useful after an
edit. A reader call can retrieve data from the latest retained result,
but it cannot make that result current if the extractor has not run
on the changed file.

We tested four independent content examples, each with one controlled
edit. Repeating a question estimates variation on that question.
It does not create new independent documents. A single task, parser,
prompt wording or model version can materially change these rates.
Only the PDF exercises hidden-page insertion. This study cannot
establish general accuracy on arbitrary JSON paths, remote resources,
concurrent writes, long sessions or unrelated tools.

These are real model selections in an isolated OpenCode harness.
The request includes a fixed opener and limits the model to that
opener and the local reader. The instructions specify JSON answers,
permit nulls and limit the number of reads. A stock unrestricted
OpenCode session has different instructions, tools and permissions.
The observed numbers therefore apply to this protocol. Future work
should test a caller that requires a current receipt when the file
changes and leaves read selection to the model for verified repeats.
This study does not measure such a hybrid policy.

## Reproduce

### Offline audit

Use the study checkout with Node 24 and Python 3.12. The package
version remains v0.13.0. This study adds experiments and documentation.
The earlier package tag predates these scripts.

```sh
set -eu
umask 077
git clone --depth 1 --branch study-16 https://github.com/remote-controlled-man/opencode-mcp-output.git
cd opencode-mcp-output
repo="$(pwd)"
lab="$(mktemp -d /tmp/mcp-decisions.XXXXXX)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
npm test
python -B -m unittest tests.longtext.test_decisions tests.longtext.test_versions
python -B -m tests.longtext.decisions > "$lab/results.md"
diff -u docs/decisions-tables.md "$lab/results.md"
```

The first tokenizer load can download public encoding files.
No API key or paid inference is needed for the audit. CI runs
these checks and the local CLI compatibility matrix.

The [public records](../evidence/decisions.jsonl) contain one session per
line, in run order. `initial` is the selected source view in the last
request and can be null when the model answered before opening.
Identical initial blocks use [lossless sharing](../tests/longtext/history.py).
`added` records a page offered in the first request, even if a later
action changes that view. `used` gives the latest source call ID.
`sourceHash` is null if the caller received no new extraction receipt.
`fileHash` is the independent file checksum. `hint` records the
outgoing notice. `steps` preserves decisions, model usage, timings,
reader arguments and results. We publish the normalized synthetic
results and exclude private paths, provider identifiers, account
configuration and the sender's local logs.

### Repeat real extractions locally

Use only disposable, generated fixtures. The scripts overwrite them in
place. Continue from the preceding shell on macOS arm64 using the
[pinned setup](choice.md#fresh-live-sources) from `cd "$lab"` through
`python -B -m tests.longtext.make_inputs`, including the exports. We
used the macOS 26.5 SDK. Run the following from the lab directory.

```sh
python -B -m tests.longtext.decisions_run controls.jsonl --controls
python -B - <<'PY'
from tests.longtext.versions import controls, read_records
assert read_records("", path="controls.jsonl") == controls()
PY
python -B -m tests.longtext.decisions_run local.jsonl
```

The control command uses the scripted Study 15 caller to obtain both
extractions. The second run uses a simulated responder for all four
policies. This responder deliberately follows the notices and never
asks for extra fields. It exercises dispatch, CLI history and source
receipts. The tests also cover ignoring both notices, using the reader
and answering without any source. The scorer rejects scripted records.

### Optional paid run

**The following experiment spends money.** Verify prices, permissions,
inputs, service versions and the destination paths first. Expose
`OPENAI_API_KEY` only to the sender or use the
[macOS option](cache.md#optional-paid-replay) by adding `--keychain`
to the first command. Keep all outputs private until reviewed.

```sh
python -B -m tests.longtext.decisions_run live.jsonl --send
python -B -m tests.longtext.decisions live.jsonl --pack > checked.jsonl
python -B -m tests.longtext.decisions checked.jsonl
```

Each new run uses a separate ledger. The sender reserves twice the
serialized input estimate plus 2,048 tokens and the full output limit.
It stops before a reservation would exceed 864 attempts or USD 18.
A transport interruption can trigger one additional metered attempt
while retaining the earlier hold. Inspect all prior reservations and
charges before using `--resume` with the same ledger. An incomplete
dialogue starts again. The local estimate cannot impose an account
billing limit. Our local sender serialized object keys in sorted order.
Serialization, provider routing, service load, CLI startup and caching
can all affect observed costs and times. A repeat can generate different
answers and actions.

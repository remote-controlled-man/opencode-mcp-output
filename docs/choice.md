# Can the model decide how much to read?

[Results by task](choice-tables.md) · [Evidence](../evidence/choice.jsonl) · [Evaluation code](../tests/longtext/choice.py) · [Previous study](cache.md) · [Reproduce](#reproduce)

## Study 5 · Reading decisions

**Sending the reversible result up front was the best overall choice
for these six tasks.** GPT-5.5 answered all six correctly with both
eager delivery and the preview plus batch configuration. Eager delivery
cost 26.11% less and took 31.92% less time in aggregate than the latter.
Only English OCR was cheaper with a preview than with eager delivery.
Keep previews selective, especially when the source already fits easily
in context.

| Configuration | Exact | API requests | Input + output | USD | Six sessions | Median session |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Eager reversible result | 6/6 | 6 | 7,699 | 0.042120 | 20.527 s | 2.988 s |
| Single selection per read | 5/6 | 10 | 11,965 | 0.066850 | 30.527 s | 4.893 s |
| Adaptive with fixed previews and batch support | 6/6 | 10 | 9,701 | 0.057005 | 30.153 s | 5.019 s |

The model returned 17 exact answers in 18 sessions. The 26 requests
used 28,599 input and 766 output tokens on `gpt-5.5-2026-04-23`.
**All reported zero cached input.** The combined usage-based charge
was **$0.165975**. The 81.207 seconds of measured session time included
68.043 seconds waiting for model requests. We tested the decision
after the source tool returned, using a small task-specific prompt.
The previous study's larger replay and observed cache discount do
not transfer to these requests.

### What the model chose

- **English OCR** needed just the preview. The adaptive plan cost
  $0.003790 versus $0.013195 for eager delivery, a 71.28% saving.
  The single plan fetched the entire object. A cheap answer still took
  6.612 seconds with the preview, compared with 5.963 seconds for eager.
- **Three-page PDF** required information beyond the preview. The model
  requested `/pages` with `start: 1` and `count: 2` under adaptive,
  and the whole object under single. The slice saved money relative to
  the full read. Eager still cost less than either because it avoided the
  additional model request.
- **DOCX** exposed one large `result` string. Both reader plans requested
  the whole object. The reader can select fields and array slices, but
  it cannot isolate a paragraph inside one string.
- **Chinese OCR** triggered the only batch. OpenCode rejected two bare
  string pointers in an array that required objects. The model fixed
  the call on its own and read height, line count and the last line.
  Both attempts, the validation message and the final answer count.
  Across tasks, the first attempted read succeeded in 4/4 single and
  2/3 adaptive sessions that used the reader. Seven of eight total read
  attempts succeeded. The intermediate rejection did not cost a point
  on final-answer accuracy.
- **Truncated PDF** exposed a warning and two returned records. The
  single plan answered with `total: null` without opening `/total_pages`.
  The original contained three pages. The adaptive preview included
  this field. Both eager and adaptive answered all four parts correctly.
- **Short Chinese TXT** went through unchanged. Adaptive still sent
  the stable reader definition. Input rose from 447 to 687 tokens
  without any reader call or improvement in accuracy.

Against single, adaptive used 18.92% fewer tokens and cost 14.73% less.
Total time fell only 1.23% and median time increased. **This aggregate
depends on one case.** Removing English OCR leaves $0.053215 adaptive
versus $0.047185 single, a 12.78% increase. This diagnostic retains all
observations in the main table. The single plan also got one answer
wrong. Dividing each plan's full cost by its exact answers gives
$0.007020 eager, $0.013370 single and $0.009501 adaptive. Those values
include the failed task and give no estimate of the cost to retry it.

## Tasks and scoring

We reused the [synthetic library article](../tests/longtext/make_inputs.py)
in English and Chinese. A single source tool ran in each fresh OpenCode
2.6.6 session. The task and expected answer were fixed before the paid
run. Each row has three observations, one for each configuration.

| Task | Live source and route | Required answer |
| --- | --- | --- |
| ocr-en | Vision OCR · Code Mode | Width 1786, notes 713, opening month January |
| pdf-three | PDF Reader · Direct | Three pages, dispatch numbers 5826 and 4079 on pages two and three |
| word-en | MarkItDown DOCX · Code Mode | Harbour 184, island 137, total 321, archive 924 |
| ocr-zh | Vision OCR · Direct | Height 1500, 12 detected lines and exact final line including punctuation |
| pdf-limited | PDF Reader · Code Mode | Three pages, two records returned, 3200-character limit and true truncation flag |
| read-zh | Filesystem · Direct | Record 713, seven duplicate bags and archive 924 |

The PDF generator copies the same article three times and stamps
different dispatch numbers at the foot of each page. This makes a
cross-page answer depend on records beyond the first-page preview.
The second PDF task deliberately cuts off text during page two.
The short Chinese TXT fits below the directory threshold and tests
ordinary delivery. We asked about the OCR output as returned. The
test covers extraction from an existing recognition result, without
measuring OCR quality against images.

A pass requires a completed model response and a single JSON object
matching the answer key in [TASKS](../tests/longtext/choice.py).
Object key order and insignificant whitespace around JSON values do
not matter. Extra or duplicate keys, stringified numbers, missing
values and changes inside quoted text fail. No partial credit or
second model grades the output. Incorrect answers still count toward
time and cost.

## Controls

| Plan | Initial result | Available follow-up |
| --- | --- | --- |
| `eager` | Deduplicated, with reversible full text when eligible | None |
| `single` | Directory when eligible | One JSON Pointer, slice or entire result per invocation |
| `adaptive` | Directory plus fixed per-tool preview when eligible | The same choices plus 1–16 selections per invocation |

All three run the same plugin code. The second adds `onDemand`. The
third also enables `stableReader`, `batchRead` and the previous study's
previews. Both OCR tasks preview width and the first three line records.
Both PDF tasks preview page count and the first page record. The other
tools have no configured preview. The PDF server uses the existing
`allowMissingSchema` opt-in. The experiment compares complete
configurations, so it cannot isolate the effect of any one option.

We used all six permutations of the three plans, once each, across
the six tasks in the order above. This balances run positions. The
model saw no configuration name, answer key or instructions about
which field or page to select. With only one observation per task
and plan, a single error changes the score by 16.7 percentage points.
These related inputs do not represent independent production traffic.

## What the model controlled

During local preflight, Code Mode intermittently reported an unknown
MarkItDown tool before a source receipt existed. The runner checks
the expected source field before sending and requires a successful
receipt. All 18 paid trials had one source receipt each. None was
discarded or rerun. Startup reliability remains outside the score.

The [runner](../tests/longtext/choice_run.py) uses the same OpenCode
[local driver](../tests/driver.py) and [stdio relay](../tests/real.py)
as earlier work. The driver initiates exactly one known source call.
In Code Mode it returns the complete result from a fixed program.
After that point GPT-5.5 decides whether to answer immediately, read
selected fields, page through an array, batch selections when allowed,
or request the original JSON. OpenCode executes each authorized
`mcp_output_read` against the current result. The next step includes
the actual call and its result. The final answer comes from the API.
The local driver closes the CLI with a scripted acknowledgment.

Only the question, fixed instructions, model-facing result, the available
reader definition and subsequent read history enter the provider request.
The rest of the OpenCode catalog, original system messages, source
selection and local acknowledgment are outside the paid loop. This
design prevents model-generated shell commands, arbitrary file selection,
other MCP actions and generated Code Mode programs. It also means
these numbers cannot be interpreted as full OpenCode usage or directly
compared with [the larger prompt replay](cache.md).

We used the [Responses function-calling interface](https://developers.openai.com/api/docs/guides/function-calling/)
with storage off, reasoning effort `none`, a fresh cache routing key per
trial and a 512-token output limit per request. One invocation per
response was allowed, including a multi-selection batch. At most three
reader calls and four model requests were allowed in each trial.
The fourth request requires a final answer. We counted every input,
cached input, and output reported by the service, including model-generated
read arguments and repeated history.

### Time and money

The session clock starts just before launching the local driver and
stops at receipt of the final answer. It includes OpenCode startup,
source invocation, plugin processing, reader round trips, HTTPS and
generation. For Python servers, the [prestart helper](../tests/longtext/warm.py)
starts a process and waits five seconds before that clock. Filesystem
starts with the client. Model wait is the subset spent inside the
metered calls including client bookkeeping. The two times overlap.
We exclude fixture preparation, keychain authorization, server
preparation and shutdown. A new HTTPS connection is used per request.
Run-to-run network and service variation can affect all latency comparisons.

Using [GPT-5.5 standard prices](https://developers.openai.com/api/docs/models/gpt-5.5),
USD equals `(5 × (input − cached) + 0.50 × cached + 30 × output) / 1,000,000`.
The [cache count](https://developers.openai.com/api/docs/guides/prompt-caching/)
is already part of input. These are request-level usage charges at list
price. We did not obtain an account invoice. The separate
[organization costs endpoint](https://developers.openai.com/api/reference/resources/admin/subresources/organization/subresources/usage/methods/costs)
reports aggregated costs.
Credits, contract rates, taxes and local machine costs are outside scope.
No fixed estimate for generated tool calls replaces the API counts.

## Reproduce

Check the published answers, tool outputs, elapsed-time arithmetic and
usage totals offline with Python 3.12. The first tokenizer download can
require network access. No credentials are needed.

```sh
set -eu
umask 077
lab="$(mktemp -d /tmp/mcp-choice.XXXXXX)"
repo="$(pwd)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
python -B -m unittest tests.longtext.test_choice
python -B -m tests.longtext.choice > "$lab/choice.md"
diff -u docs/choice-tables.md "$lab/choice.md"
```

### Fresh live sources

Continue from the same checkout and shell on macOS arm64 with Node
24, Swift, Apple Vision and STHeiti Medium. The study used the same
[server revisions](longtext-methods.md) as the earlier document tests.
Use the explicit temporary path above. The macOS default temporary
directory can embed a user-specific identifier that the sender rejects.
Keep only generated inputs in the fixtures directory. The scripts expect
the specified directory names.

```sh
cd "$lab"
git clone https://github.com/blueglasses1995/vision-framework-ocr-mcp.git vision
git -C vision checkout --detach 2628dcc00fdf8df4305a34dd6cb40d8d1286dcbf
git clone https://github.com/Xvvln/pdf-reader-mcp.git reader
git -C reader checkout --detach 88d42326c675c00fabfd30d7aedac2e528c6a6ac
mkdir -p vision/.build
xcrun swiftc -sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk -O vision/vision_ocr.swift -o vision/.build/vision_ocr
npm install --prefix cli --no-save --no-package-lock --ignore-scripts @opencode/cli@2.6.6 @modelcontextprotocol/server-filesystem@2.5.0
node cli/node_modules/@opencode/cli/postinstall.mjs
python -m pip install mcp==1.30.0 pymupdf==1.26.7 python-docx==1.2.0 reportlab==5.1.3 pillow==13.0.0 pypdfium2==5.15.2
python -m venv web-env
web-env/bin/python -m pip install mcp==2.4.0 markitdown-mcp==0.0.1a9 markitdown==0.1.10
export PATH="$lab/cli/node_modules/.bin:$PATH"
export PYTHONPATH="$repo" PLUGIN_DIR="$repo" OPENCODE_EXPECT_VERSION=2.6.6
python -B -m tests.longtext.make_inputs
python -B -m tests.longtext.choice_run dry.jsonl
```

Use an SDK compatible with your Swift compiler if the path differs.
The default run uses a simulated model to exercise the real sources
and request complete results where available. The scorer rejects
simulated records. Verify the inputs and private working paths before
sending any data.

### Optional paid run

The following command **spends money**. Review pricing and use a
separate budget. Supply `OPENAI_API_KEY` for the send command only,
or append `--keychain` for the [macOS benchmark entry](cache.md#optional-paid-replay).
The local guard reserves twice the serialized token estimate plus
2,048 input tokens and the maximum output before each request.
It stops at 72 attempts or an estimated $5 per run. It cannot enforce
billing limits across runs. Inspect the private ledger if interrupted.
Each invocation requires new output paths. CI never runs paid trials.

```sh
python -B -m tests.longtext.choice_run measured.jsonl --send
python -B -m tests.longtext.choice measured.jsonl
```

Review new records before sharing. The published observations contain
synthetic document and OCR output, temporary fixture paths, model
answers and local reader references. Account credentials, HTTP headers,
provider request IDs and routing keys are excluded. A fresh run can
differ in tool behavior, exact output, chosen reads, cache hits, time or cost.
The offline checks target these fixtures and the observed batch validation
error. They stop on unrecognized error shapes or mismatched source data.
Inspect those records before drawing comparisons.

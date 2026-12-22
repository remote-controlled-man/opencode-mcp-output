# Study 18 · Can OpenCode refresh a changed file before inference?

[Results and individual questions](native-tables.md) · [Session records](../evidence/native.jsonl) ·
[Configuration](../README.md#require-a-local-refresh-before-answering) · [Reproduce](#reproduce)

## Decision

**Keep local refresh off by default.** In v0.14.0, a plugin running in
OpenCode can initiate a fixed MCP call before sending a question to
an OpenAI Responses provider over HTTP. It can also stop a turn when
the result cannot be verified. No external decision service is needed.

GPT-5.5 answered **48/48** questions correctly with current, visible
evidence, including all **16** questions after edits. Compared with
the previous hybrid policy, the new run used **31.37% fewer tokens**
and took **28.54% less question time**. Cost calculated from reported
usage **rose 56.15%**. Cached input fell from 91.05% to 64.23%.
The comparison reuses historical data. Routing, run order and service
conditions can change both cost and time.

## Results

On 2026-12-22 UTC we ran only the new policy. We matched every
document, edit condition and round with the first two rounds of
[Study 17](hybrid.md). Each row covers 16 three-question dialogues.
The costs and times here cover completed dialogues. We account for
an additional interruption [below](#experiment-spend).

| Policy | Supported | Current | Opens | Reader calls | Model requests | Tokens | Cached input | USD | Question time (s) | Elapsed (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Open every time, historical | 47/48 | 48/48 | 48 | 5 | 101 | 1,029,780 | 91.03% | 0.974112 | 327.078 | 392.823 |
| Hybrid, historical | 48/48 | 48/48 | 24 | 1 | 73 | 730,334 | 91.05% | 0.688207 | 242.835 | 308.507 |
| Local refresh | 48/48 | 48/48 | 24 | 0 | 48 | 501,213 | 64.23% | 1.074653 | 173.527 | 238.571 |

Local refresh opened 16 initial files and 8 changed files. It reused
24 verified results. Every scored answer took one model response.
Median question time was 3.367 s, down from 5.3185 s for hybrid.
In 16 matched pairs with hybrid it used fewer tokens 16 times,
finished sooner 15 times and cost less twice. Only two pairs won on
all three measures. Against opening every time, pooled tokens fell
51.33%, time fell 46.95% and cost rose 10.32%.

| Real MCP tool | Route | Supported | Current after edit | Tokens | USD | Question time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `vision.ocr_image` | Code Mode | 12/12 | 4/4 | 110,552 | 0.235552 | 47.811 |
| `reader.read_pdf_as_text` | Direct | 12/12 | 4/4 | 143,061 | 0.370701 | 46.858 |
| `mark.convert_to_markdown` | Code Mode | 12/12 | 4/4 | 108,834 | 0.240386 | 36.214 |
| `files.read_text_file` | Direct | 12/12 | 4/4 | 138,766 | 0.228014 | 42.644 |

### Why fewer tokens still cost more

The new run used 500,593 input tokens, of which 321,536 were cached,
and 620 output tokens. That leaves **179,057 uncached inputs**, up
from **65,277** with hybrid. At [GPT-5.5 standard rates](https://developers.openai.com/api/docs/models/gpt-5.5)
we multiply uncached input, cached input and output by $5, $0.50 and
$30 per million respectively. We count repeated context and tool
traffic. The estimate excludes taxes, account adjustments and local
compute.

- The first 16 questions consumed $0.587035 with 29.24% cached input.
  The other 32 consumed $0.487618 with 80.31% cached input. Hybrid
  cost $0.319279 and $0.368928 on the same splits.
- The first question after each edit benefited most. Across eight such
  questions, tokens fell 46.64%, cost fell 24.83% and time fell 51.59%
  against hybrid. On the next eight questions, cost rose 120.80% and
  time rose 0.98%. The PDF reader definition changes on repeat pages.
  We cannot isolate its effect from other cache variation.
- Holding token counts fixed, matching hybrid's cost requires **81.39%**
  cached input. Matching the open-every-time cost requires **68.69%**.
  At hybrid's historical hit rate the new run would cost $0.470513.
  This is a sensitivity calculation. It makes no prediction about the
  next run. The two new rounds hit 57.79% and 70.68% respectively.

For cost-sensitive deployments, measure the actual cache fraction and
uncached tokens before enabling local refresh. A useful next check is
a free replay comparing the shared request prefix with and without the
reader definition. A stable prefix alone cannot prove a provider hit.

### Experiment spend

We made **51 attempts** under a 144-attempt, $1.50 local budget.
Reusing historical controls incurred no new charges. This is the cost
of collecting the new evidence, separate from per-policy comparisons.

| Portion | Attempts | Input | Cached | Output | USD from usage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Completed dialogues | 48 | 500,593 | 321,536 | 620 | 1.074653 |
| Interrupted PDF, attempt 28 | 1 | 11,467 | 0 | 14 | 0.057755 |
| Interrupted PDF, attempt 29 | 1 | 12,273 | 11,008 | 10 | 0.012129 |
| Attempt 30 | 1 | unknown | unknown | unknown | unknown |
| All returned receipts | 50 | 524,333 | 332,544 | 644 | 1.144537 |

In the second edited PDF dialogue the local sender exited with code
65 on question three. No usage was returned. The cause and any charge
for that request remain unknown. We retained the entire $0.182910
reservation and restarted just that dialogue on the same ledger.
The ledger ended at **$1.327447 including the hold**. Reservations
are local estimates. Only the provider can confirm the final bill.
The interrupted dialogue has no complete timer or score. Its first
two answers are counted only in the spend audit. Published records
show the attempt and budget jump from 27 to 33. All 48 scored
responses were checked against the local usage records.

## What changed in the plugin

1. **Required open.** The user explicitly binds one local file,
   read-only tool, argument set and revision. For plain `Current file: `
   questions the plugin checks host history and a version digest.
   When an open is needed, a [local HTTP hook](../refresh.mjs) supplies
   a zero-usage streaming tool step. OpenCode checks permission and
   executes it. The next request must contain the completed result
   with the issued ID and current file stamp. A missing or stale
   receipt stops the turn. See the [dispatch rules](design.md#local-refresh-through-opencode).
2. **OCR paths.** A reversible `full_text/v1` display wraps the
   original object under `data`. The [reader](../reader.mjs) now accepts
   `/data` and `/data/lines` as aliases for the root and `/lines`
   after restoration when there is no conflicting original field.
   In a [separate local regression](../tests/longtext/native_ocr.py)
   both formerly failing paths returned the exact normalized Vision
   values. The paid OCR questions used the inline compact view.
   They provide no measurement of model behavior when an alias is needed.
3. **Repeat pages.** Only for a verified repeat with automatic filling
   and an unambiguous numbered page in a preview, the plugin can omit
   `mcp_output_read` when the requested page is already visible or can
   be added. This happened on eight PDF follow-ups. Four needed an
   addition, twice for page 11 and twice for page 7. None triggered a
   second read. An explicit JSON Pointer keeps the reader available.
   A different tool or a later turn can still reopen the source.

### Method and limits

We used OpenCode 2.6.6 on macOS arm64, the v0.14.0 plugin and
`gpt-5.5-2026-04-23` on the default tier, reasoning effort none,
512 maximum output tokens. Each round crossed four public synthetic
documents with unchanged and edited conditions. We reused the
[questions and keys](versions.md#question-design), including a Chinese
text edit of identical byte length. The runner overwrites the file in
place before question two in edited sessions and restores its original
modification time. Question three uses that revision. All eight real
normalized extractions matched the [reference data](../evidence/version-sources.jsonl).

Each dialogue starts with a fresh home and prompt cache key and
continues twice. Two scripted rehearsals each checked 48 turns, 24
source receipts and four added pages. The local provider never plans
a source call for this policy. [Compatibility tests](compatibility.md)
also exercise an ordinary CLI session with a responder that would
answer directly and a denied source. We tested the command-line
client with a local HTTP endpoint. Desktop and unrestricted live
provider sessions remain unmeasured.

For paid measurement, the [isolated sender](../tests/longtext/native_run.py)
forwards normalized requests and allows an answer or one read of
the visible current reference when available. After a read only an
answer is allowed. Model-supplied code and arbitrary source calls
are disabled. Study 17 also allowed or required a model-generated
open. This changes the tool list and the available actions. Recorded
differences combine these effects with run-to-run variation. Two
repetitions of four documents cannot establish a population error rate.

The [scorer](../tests/longtext/native.py) checks exact JSON values,
independent file hashes, normalized extraction receipts, call IDs and
the answer basis visible at the final request. Supported requires all
of these. Visibility cannot establish which evidence the model used.
Question time runs from launching each CLI turn to receiving the
answer. Elapsed time includes dialogue setup and teardown. The runner
prepares server targets even for skipped opens. All time comparisons
use sums over the same question sets.

Use one active turn, a trusted local file and a stable parser and
permissions. The check does not lock the file throughout inference.
Other transports, simultaneous edits, hidden external inputs and
conflicting plugins fall outside this experiment. A current result
cannot guarantee a correct answer.

## Reproduce

### Offline audit

Use Node 24 and Python 3.12.

```sh
set -eu
umask 077
git clone --depth 1 --branch v0.14.0 https://github.com/remote-controlled-man/opencode-mcp-output.git
cd opencode-mcp-output
repo="$(pwd)"
lab="$(mktemp -d /tmp/mcp-native.XXXXXX)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
npm test
python -B -m unittest tests.longtext.test_native tests.longtext.test_hybrid tests.longtext.test_decisions tests.longtext.test_versions
python -B -m tests.longtext.native > "$lab/results.md"
diff -u docs/native-tables.md "$lab/results.md"
```

The first tokenizer load can download public encoding files.
No API key or paid inference is needed for the audit. CI runs
these checks and the local CLI compatibility matrix.

The [public records](../evidence/native.jsonl) contain one session per
line, in run order. `initial` is the selected source view in the last
request before the answer.
Identical initial blocks use [lossless sharing](../tests/longtext/history.py).
`added` records a page offered in the first request, even if a later
action changes that view. `used` gives the latest source call ID.
`sourceHash` is null if the caller received no new extraction receipt.
`fileHash` is the independent file checksum. `hint` records the
outgoing notice. `reader` records whether the reader was listed. `steps` preserves actions, model usage, timings,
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
python -B -m tests.longtext.native_run controls.jsonl --controls
python -B - <<'PY'
from tests.longtext.versions import controls, read_records
assert read_records("", path="controls.jsonl") == controls()
PY
python -B -m tests.longtext.native_ocr
python -B -m tests.longtext.native_run local.jsonl
```

The control command uses the scripted Study 15 caller for both
revisions. The OCR test separately requests the two aliases in
on-demand mode. The last command runs two rounds with a scripted
responder. It exercises dispatch, history and extraction receipts.
The scorer rejects scripted answers as paid records.

### Optional paid run

**The following experiment spends money.** Verify prices, permissions,
inputs, service versions and the destination paths first. Expose
`OPENAI_API_KEY` only to the sender or use the
[macOS option](cache.md#optional-paid-replay) by adding `--keychain`
to the first command. Keep all outputs private until reviewed.

```sh
python -B -m tests.longtext.native_run live.jsonl --send
python -B -m tests.longtext.native live.jsonl --pack > checked.jsonl
python -B -m tests.longtext.native checked.jsonl
```

Each new run uses a separate ledger. The sender reserves twice the
serialized input estimate plus 2,048 tokens and the full output limit.
It stops before a reservation would exceed 144 attempts or USD 1.50.
A transport interruption can trigger one additional metered attempt
while retaining the earlier hold. Inspect all prior reservations and
charges before using `--resume` with the same ledger. An incomplete
dialogue starts again. The local estimate cannot impose an account
billing limit. Our local sender serialized object keys in sorted order.
Serialization, provider routing, service load, CLI startup and caching
can all affect observed costs and times. A repeat can generate different
answers and actions.

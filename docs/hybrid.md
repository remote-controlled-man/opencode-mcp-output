# Study 17 · Can enforced refresh preserve the savings from autonomous reuse?

[All 216 question results](hybrid-tables.md) · [Session records](../evidence/hybrid.jsonl) ·
[Method](#method) · [Reproduction](#reproduce) · [Plugin configuration](../README.md#check-a-local-file-before-a-follow-up)

## Decision

**Keep file reuse opt-in.** In a controlled workflow, require a fresh
extraction on the first question, after an edit and whenever the
version is uncertain. Give the model a choice on verified repeats
and include missing preview content when possible.

This hybrid policy answered **72/72** questions correctly with
current, visible evidence. Against opening on every question, it
saved **29.78% of tokens, 27.72% of usage-based cost and 25.29% of
question time**. Including setup and teardown, elapsed time fell
**20.97%**. Splitting by edit condition, only unchanged dialogues
cleared all three 30% thresholds. The mixed workload fell short, especially on time.

The caller enforces this policy. The v0.13.0 plugin supplies a file
check and automatic filling. Its defaults are unchanged. These results
cover four public synthetic documents, real MCP tools and a restricted
model interface. Three repetitions of the same questions cannot
establish a general accuracy guarantee.

## Results

On 2026-12-22 UTC we ran three rounds, each with four documents, two
change conditions and three policies. Each policy has 24 independent
session histories of three questions each. All results below include
errors, extra model turns and failed reads.

| Policy | Exact | Current | Supported | MCP opens | Reader calls | API requests | Tokens | Cached input | USD | Question time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Open every time | 71/72 | 72 | 71 | 72 | 8 | 152 | 1,550,974 | 91.20% | 1.455135 | 478.432 |
| Advisory with fill | 62/72 | 62 | 62 | 32 | 2 | 106 | 1,044,114 | 89.47% | 1.058957 | 355.387 |
| Hybrid | 72/72 | 72 | 72 | 36 | 1 | 109 | 1,089,110 | 90.52% | 1.051733 | 357.439 |

**What changed?** The advisory policy ignored ten reopen notices.
Enforcement prevented those routes. It required exactly 24 initial
opens and 12 first opens after edits. For all 36 verified repeats,
the model chose to keep the current extraction. It answered directly
35 times and read a field once. The plugin filled six missing PDF
pages. No stale or absent source was observed under enforcement.

The median question took 5.319 s with the hybrid policy and 6.096 s
with required refresh. Total elapsed dialogue time was 455.905 s
and 576.874 s respectively. The full experiment used **367 requests**
with **3,679,019 input tokens** (3,329,920 cached) and **5,179 output
tokens**. We reconciled action restrictions, responses and measured
usage with the local ledger. No retries or outstanding reservations
remained. Total estimated API cost was **$3.565825** at standard
rates. The estimate comes from usage records and may differ from billing.

### Where the savings came from

Each percentage below compares the hybrid policy with required refresh.
Positive numbers mean savings. The first two rows split the full
sample. The remaining rows isolate specific questions and overlap
the dialogue rows.

| Sample | Questions per policy | Hybrid opens | Tokens saved | USD saved | Time saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged dialogues | 36 | 12 | 37.47% | 35.39% | 33.00% |
| Dialogues with an edit | 36 | 24 | 22.82% | 21.01% | 17.73% |
| First question | 24 | 24 | −0.06% | −2.42% | −7.92% |
| Follow-ups in unchanged dialogues | 24 | 0 | 53.40% | 53.45% | 52.96% |
| First question after an edit | 12 | 12 | −0.02% | −2.70% | −0.68% |
| Next question on that revision | 12 | 0 | 54.92% | 59.53% | 52.40% |

The hybrid policy answered all 24 post-edit questions correctly.
The first question on a revision still pays for a fresh extraction.
Savings come from later questions that reuse that revision. Initial
latency differences also include service and startup variability.
These observations do not isolate the cost of hashing.

### Are the gains consistent?

| Round | Supported, refresh | Supported, advisory | Supported, hybrid | Hybrid token savings | USD savings | Time savings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 24/24 | 23/24 | 24/24 | 29.43% | 27.53% | 23.65% |
| 2 | 23/24 | 19/24 | 24/24 | 28.74% | 31.10% | 27.84% |
| 3 | 24/24 | 20/24 | 24/24 | 31.16% | 24.43% | 24.28% |

Across 24 matched pairs, hybrid saved tokens in 23, cost less in
22 and finished sooner in 22. It improved all three measures in 20.
**19/24** also had all six answers supported. With a 30% threshold
on each measure, **5/24** qualified, all on unchanged files. Across
tools, question-time savings ranged from 14.59% for PDF to 34.51%
for OCR. See [per-tool and per-round results](hybrid-tables.md).

As a sensitivity check we pooled only pairs with six supported
answers. Hybrid saved 29.62% of tokens, 27.73% of USD and 24.60% of
question time on its 23 such pairs. The advisory policy saved 27.73%,
24.00% and 21.44% on its 19 pairs. Each comparison uses a different
subset of the refresh control. The full-sample comparison above
remains primary.

### Failures and extra reads

- **Advisory.** In all three edited OCR sessions the model used 184
  after the harbour count changed to 268. In round two it reused the
  old archive number and sum on the next question too. It also
  returned nulls throughout two DOCX dialogues without ever opening
  either document. Four stale answers and six without a source
  account for all ten misses.
- **Required refresh.** Six OCR reads used `/data` or `/data/lines`
  from the compact display. The reader addresses the original JSON.
  All six paths failed. In the second edited OCR session the model
  returned nulls for the archive and sum despite a current extraction.
  The other five answers succeeded using available evidence. Two
  DOCX reads returned the full result. Across the eight reads, the
  following answers used 85,282 tokens and $0.095756, with 22.978 s
  including local reads.
- **Hybrid.** In the second edited PDF session the plugin supplied
  page 7, then the model requested `/pages/6/text` anyway. It got
  the right tag, 603. The follow-up used 13,006 tokens and $0.011111,
  taking 2.263 s including the read. That dialogue used 606 more
  tokens and cost 4.73% more than refresh. It still finished 9.52%
  sooner. The advisory policy made two PDF reads. Its follow-up
  answers used 25,252 tokens, $0.022454 and 5.472 s including reads.

These read totals are already included in the results. A current
source cannot guarantee a correct answer, and filling a page cannot
prevent a redundant request.

### Cache effects

The third unchanged OCR pair shows why tokens alone can mislead.
Hybrid used 31,338 tokens against 57,155 with refresh. Its cached
share of input was 68.33% against 91.35%, leaving 9,906 uncached
input tokens against 4,930. Cost **rose 13.43%** even as token use
fell 45.17%. Across the full sample, removing the cache discount at
fixed usage gives $5.482325 for hybrid and $7.811295 for refresh.
Provider caching depends on routing and load, so a repeat can cost
a different amount.

## Method

### Who chooses the first action?

We used the v0.13.0 plugin with OpenCode 2.6.6 on macOS arm64 and
`gpt-5.5-2026-04-23` on the default tier. A [local endpoint](../tests/driver.py)
receives real OpenCode requests. A [controlled caller](../tests/longtext/hybrid_run.py)
restricts the first response on each question. The model never sees the
experiment schedule, file hashes, scorer or expected values.

| Policy | No verified prior result | Verified unchanged | Automatic filling |
| --- | --- | --- | --- |
| `refresh` | Require open | Require open without a version check | Off |
| `fill` | Model decides after a reopen hint | Model decides | On |
| `hybrid` | Require open | Model decides | On |

A required open uses [forced function calling](https://developers.openai.com/api/docs/guides/function-calling)
for `open_source({})`. The caller checks for one completed call with
empty arguments. It dispatches a fixed read-only extraction through
OpenCode and requires an independent MCP receipt before accepting
the answer. A missing open, malformed action or unexpected history
stops the run. In automatic mode the model may answer, open or use
`mcp_output_read` on the latest visible reference when available.
After opening, it may answer or read that new result. A read may
batch fields, consumes the single reader allowance and requires
an answer next, even on failure. Parallel actions are disabled.
Each question takes one to three model requests.

All arms retain the same isolated tool definitions per document.
The model can neither specify a different path nor supply executable
code. Even `refresh` benefits from deduplication **after** extraction.
This comparison measures the additional effect of skipping the open
and its associated model turn. The advisory arm repeats the combined
policy from [Study 16](decisions.md) in this run.

### Trust boundary

The caller owns each original question and compares it with the exact
outgoing user message. Only the configured plugin can add the fixed
notice in this isolated environment. The hybrid caller permits a choice
only with the unchanged notice and a prior source. The [history check](../tests/longtext/versions_run.py)
requires that result to remain visible. A missing notice requires opening.
An unknown suffix or inconsistent history aborts the dialogue. Neither
an edit label nor the scorer's independent checksum selects the action.

The [file rule](design.md#file-version-checks) binds a local file to
one extractor, argument set, parser revision, session and agent. It
checks file metadata and a digest of the bytes. On a verified repeat,
the plugin can add a missing page to the earlier preview for **one
outgoing request**. This needs no extra model turn. A subsequent
reader request can lose that transient addition, so we separately
check what was visible at answer time.

Do not rely on an unchanged sentence in arbitrary chat or document
text. A production caller needs a trusted version signal, matching
history and the ability to enforce dispatch. The plugin alone cannot
force a model to call a tool. These checks do not lock the file,
capture external parser dependencies or cover concurrent changes
during inference.

### Documents and order

We reused the [fixed questions and answer keys](versions.md#question-design).
Before paid inference we ran all four real servers locally. Both
normalized extractions for each public synthetic document matched
the [eight reference records](../evidence/version-sources.jsonl).

| Tool | Route | Edited between questions one and two |
| --- | --- | --- |
| `vision.ocr_image` | Code Mode | Re-render desk count 184 → 268 and archive 924 → 853 |
| `reader.read_pdf_as_text` | Direct | Change page 11 lot 1357 → 8654 and page 7 tag 207 → 603 |
| `mark.convert_to_markdown` | Code Mode | Change DOCX pine 271 → 367 and final code 5621 → 6395 |
| `files.read_text_file` | Direct | Change Chinese duplicate count 7 → 9 and archive 924 → 853 |

Each round crosses every file with two conditions and three policies.
In steady sessions the original file stays unchanged. In edit sessions
the runner overwrites it at the same path before question two and
restores its original modification time to the nanosecond. The Chinese
file also keeps its byte length. Both follow-up answer keys change.
Question three always uses question two's revision.

The [schedule](../tests/longtext/hybrid.py) rotates the order so each
policy runs first, second and third once per file and condition over
three rounds. Each dialogue gets a fresh home and prompt cache key
and continues twice with the same history. Dialogues run serially.
Within each, the runner prepares three server targets concurrently,
even for questions that later skip opening. Filesystem starts with
the CLI.

### Measurement

- **Exact** requires a completed answer whose JSON matches every key,
  numeric type and value. **Current** requires the latest extraction
  to match the current file version, normalized control and call ID.
  The runner hashes the file before and after each question. A skipped
  call inherits the previous extraction. We retain wrong answers,
  guesses and stale sources in the totals.
- **Supported** requires an exact answer and current evidence in the
  final model request. For PDF we check the requested page text of that
  revision, including reader results and any surviving addition. This
  tests availability. It cannot show which evidence the model used.
- Each **pair** shares a document, condition and round. A qualified
  win requires six supported answers and strictly smaller totals on
  all three measures. The 30% reference applies separately to pooled
  tokens, USD and question time. We report each reduction as one
  minus the ratio of totals to the matching refresh control.
- Tokens include all input, cached or uncached, and generated output,
  including tool selections, repeated history and recovery calls.
  Hit rate is cached input divided by total input. We use reported
  usage at [GPT-5.5 standard rates](https://developers.openai.com/api/docs/models/gpt-5.5)
  of $5 per million uncached input tokens, $0.50 per million cached
  input tokens and $30 per million output tokens. USD estimates exclude
  account adjustments, local compute and taxes. The cold comparison
  removes the discount while holding token counts fixed.
- Question time starts before launching each CLI turn and ends when
  the caller receives the answer. It includes file checks, server
  interaction, model latency and follow-up calls. Elapsed dialogue
  time also includes preparation, continuation overhead and teardown.
  Both are wall-clock measurements. No speedup is assumed for a
  skipped tool call.

## Reproduce

### Offline audit

Use the study checkout with Node 24 and Python 3.12. The package
version remains v0.13.0. This study adds experiments and documentation.
The earlier package tag predates these scripts.

```sh
set -eu
umask 077
git clone --depth 1 --branch study-17 https://github.com/remote-controlled-man/opencode-mcp-output.git
cd opencode-mcp-output
repo="$(pwd)"
lab="$(mktemp -d /tmp/mcp-hybrid.XXXXXX)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
npm test
python -B -m unittest tests.longtext.test_hybrid tests.longtext.test_decisions tests.longtext.test_versions
python -B -m tests.longtext.hybrid > "$lab/results.md"
diff -u docs/hybrid-tables.md "$lab/results.md"
```

To reproduce the sensitivity check, keep a matched pair only when
all six answers were supported. The following uses the public records.

```sh
python -B - <<'PY'
from tests.longtext.hybrid import blocks, read_records, verified
from tests.longtext.versions import subset, stats

data = verified(blocks(read_records("hybrid")))
control = subset(data, "refresh")
for arm in ("fill", "hybrid"):
    keep = {key for key, row in subset(data, arm).items()
            if all(t["supported"] for t in row["turns"] + control[key]["turns"])}
    pairs = {key: row for key, row in data.items() if key.rsplit(".", 1)[0] in keep}
    x, y = stats(pairs, "refresh"), stats(pairs, arm)
    print(arm, len(keep), *(f"{1-y[k]/x[k]:.2%}" for k in ("tokens","usd","wall")))
PY
```

The first tokenizer load can download public encoding files.
No API key or paid inference is needed for the audit. CI runs
these checks and the local CLI compatibility matrix.

The [public records](../evidence/hybrid.jsonl) contain one session per
line, in run order. `initial` is the selected source view in the last
request and can be null when the model answered before opening.
Identical initial blocks use [lossless sharing](../tests/longtext/history.py).
`added` records a page offered in the first request, even if a later
action changes that view. `used` gives the latest source call ID.
`sourceHash` is null if the caller received no new extraction receipt.
`fileHash` is the independent file checksum. `hint` records the
outgoing notice. `forced` records whether the caller required an open
on the first response. `steps` preserves actions, model usage, timings,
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
python -B -m tests.longtext.hybrid_run controls.jsonl --controls
python -B - <<'PY'
from tests.longtext.versions import controls, read_records
assert read_records("", path="controls.jsonl") == controls()
PY
python -B -m tests.longtext.hybrid_run local.jsonl
```

The control command uses the scripted Study 15 caller to obtain both
extractions. The second run uses a simulated responder for all three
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
python -B -m tests.longtext.hybrid_run live.jsonl --send
python -B -m tests.longtext.hybrid live.jsonl --pack > checked.jsonl
python -B -m tests.longtext.hybrid checked.jsonl
```

Each new run uses a separate ledger. The sender reserves twice the
serialized input estimate plus 2,048 tokens and the full output limit.
It stops before a reservation would exceed 648 attempts or USD 15.
A transport interruption can trigger one additional metered attempt
while retaining the earlier hold. Inspect all prior reservations and
charges before using `--resume` with the same ledger. An incomplete
dialogue starts again. The local estimate cannot impose an account
billing limit. Serialization, provider routing, service load, CLI startup and caching
can all affect observed costs and times. A repeat can generate different
answers and actions.

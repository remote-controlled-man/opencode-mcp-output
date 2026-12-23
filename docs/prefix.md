# Study 19 · Can stable tools and history recover cache hits?

[Results by question and tool](prefix-tables.md) · [Pilot data](../evidence/prefix.jsonl) ·
[Scripted checks](../evidence/prefix-local.jsonl) · [Configuration](../README.md#keep-tools-and-prior-questions-stable) · [Reproduce](#reproduce)

## Decision

**Keep `currentFile.cacheScope` off by default.** The scoped plugin
delivered current evidence on all 15 questions. It improved the hit
rate on follow-ups, especially when a missing PDF page was needed.
One response failed the JSON contract. Tokens increased slightly,
and the cost advantage depended heavily on the comparison round.
The pilot does not establish a simultaneous improvement in accuracy,
tokens, cost and time.

| Same 15 questions | Correct with current evidence | Current | Total tokens | Cached input | Usage USD | Question time (s) | Elapsed (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v0.14.0, historical round 1 | 15/15 | 15/15 | 156,119 | 52.70% | 0.415628 | 52.809 | 74.404 |
| v0.14.0, historical round 2 | 15/15 | 15/15 | 156,125 | 69.45% | 0.298154 | 55.931 | 77.571 |
| v0.15.0, scoped pilot | 14/15 | 15/15 | 156,278 | 70.53% | 0.290905 | 44.941 | 66.590 |

All three sets used nine extractions and 15 model requests each.
The pilot also made one local page read and reused visible evidence
directly five times. No model requested a further read. All **8/8**
answers after edits were exact and supported. On the first question
of the unchanged DOCX session the model returned
`{"accepted_cedar_quantity":438}` instead of `{"cedar":438}`.
The value was right. We kept the failure without a retry or key repair.

Compared with rounds 1 and 2 respectively, the cached share rose
17.82 and 1.08 percentage points, cost fell 30.01% and 2.43%, and
question time fell 14.90% and 19.65%. Total tokens rose by 159
and 153. Deltas use unrounded totals. A cached token still counts
toward input. The pilot's 15 model steps took 35.370 s in aggregate.
Median question time was 2.923 s.

## Where the savings came from

| Tool and route | Correct | Cached input | Tokens | Usage USD | Question time (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `reader.read_pdf_as_text` · Direct | 3/3 | 62.74% | 36,757 | 0.080930 | 10.562 |
| `files.read_text_file` · Direct | 3/3 | 62.89% | 35,049 | 0.077223 | 9.163 |
| `vision.ocr_image` · Code Mode | 3/3 | 60.48% | 30,094 | 0.069728 | 8.470 |
| `mark.convert_to_markdown` · Code Mode | 5/6 | 86.28% | 54,378 | 0.063024 | 16.746 |

- **Follow-ups.** Ten questions reached 89.57% cached input, against
  74.22% and 78.94%. They cost $0.109031, down 40.65% and 32.15%.
  After editing the PDF, the third question needed page 7 after page
  11. Keeping the reader in the catalog and appending the page yielded
  12,032 cached inputs against 1,792 in each control. This single
  question cost $0.011066 versus $0.056321 and $0.056301. Its saving
  exceeded the entire net saving against round 2.
- **First questions.** Five opens consumed $0.181874 with 27.15%
  cached input, between the controls' 3.76% and 47.85%. The first PDF,
  Chinese text and OCR requests each had zero cached tokens. Chinese
  text cost more than in either control. OCR cost more than in round 2.
- **Repeated DOCX.** Two consecutive sessions shared one routing key
  and started with the same question and original document. They
  received 4,736 and 8,192 cached inputs out of 8,220 each. The JSON
  failure occurred on the second opening. One pair cannot establish
  the effect of key reuse on cache routing or answer quality.

The earlier [hybrid caller](hybrid.md) had an extra model planning step.
Its matched subsets used 235,873 and 248,877 tokens and took 84.180
and 79.109 s. They remained cheaper at $0.224268 and $0.220517 with
over 90% cached input. The [full comparison](prefix-tables.md) keeps
both historical rounds separate.

## What changed

[Study 18](native.md) sometimes removed the reader definition,
rewrote an earlier preview to supply a missing page and added a
temporary note to the user message. The benchmark also chose a new
key per dialogue. OpenAI documents [exact prefix matching and routing](https://developers.openai.com/api/docs/guides/prompt-caching/)
and [restricting selectable tools](https://developers.openai.com/api/docs/guides/function-calling/).
We tested the following changes together.

1. Keep the ordered tool definitions on verified page questions.
   Restrict selection via `allowed_tools` when compatible with the
   caller's policy. Preserve required choices and host permissions.
2. Derive `prompt_cache_key` from a private per-user scope, local
   user ID where available, directory, workspace, pinned tool, file
   arguments, parser revision, agent, model and ordered catalog.
   Matching requests replace any existing key. The key can persist
   through edits. Each session opens its own file and checks freshness
   independently. The plugin never transfers results between sessions.
3. Leave the question and earlier visible results intact. If one
   selection is missing, let OpenCode execute a local
   `mcp_output_read` and append its result. Check the source, value
   and current version before inference. On an edit, require a new
   extraction through the [local refresh hook](design.md#scoped-cache-reuse).

Use a trusted deterministic extractor, one active turn, stable permissions
and one pinned local file. This feature targets streaming OpenAI Responses
over HTTP. It cannot lock the file during inference. Compaction, concurrent
edits, other transports, dynamic tool lists and conflicting request hooks
can invalidate these assumptions. Remove `cacheScope` and restart to
return to the earlier local refresh behavior.

## Method and controls

**Local gate.** We used OpenCode 2.6.6 with the four real MCP tools
above and generated documents. For each tool we asked three consecutive
[questions](../tests/longtext/history.py) about an unchanged file and
a file modified before question two. We restored the modification time
after each edit. Two scripted rounds covered 16 sessions, 48 questions,
24 opens and four appended pages. All 32 transitions preserved the full
previous normalized input as a prefix. Tool catalogs stayed fixed.
Each file binding kept one scope hash across sessions, with four distinct
hashes overall. All 48 questions had current visible evidence. We
repeated the two rounds after aligning the sender's key prefix and
publish this second pass. Scripted responses only test the mechanics.

**Paid sample.** We used one fixed sequence of five fresh sessions,
first the four edit cases in table order and then unchanged DOCX.
Each dialogue ran in a fresh OpenCode home with a common workspace.
This gives one cross-session comparison for a repeated first open.
DOCX contributes six of the 15 observations. We did
not rerun old policies. We selected the identical questions, cases
and extractor results from each of the first two rounds of
[Study 18](native.md) and [Study 17](hybrid.md). The scorer verifies
the model snapshot, schedule and [source controls](../evidence/version-sources.jsonl).
File checksums track edits within each run. Generated PDF and DOCX
bytes differed across studies. Normalized source hashes agreed for
all matched extractions.

**What reached the model.** The [runner](../tests/longtext/prefix_run.py)
checks the normalized input sequence, tool catalog and plugin routing key
before sending. It uses the same restricted question-answering harness
as Study 18. It removes host item IDs and normalizes local paths.
The sender replaces the plugin's `mcp-output-` label with `mcp-picks-`,
preserving all 32 hex digits and all grouping decisions. The local
sender reserves the former label for fixed replay. The model sees
the catalog but can only answer or, when a reference is available
and permitted, read the latest result once. Further tool calls are
disabled after a read. An ordinary session can select other permitted
tools, including reopening the source. Its behavior and cache rate
may differ.

**Post-pilot check.** The pilot contained no model-initiated field
reads. A subsequent scripted test exposed a fallback to the host
session key after such a read in both Direct and Code Mode. We
fixed that continuation and tested it locally with a forced read
of `/total_pages`. The fix checks the visible source and version
before reusing the key. Paid measurements precede this change.
They provide no estimate for this extra model step. We repeated
the 48-question local check on the final code and observed the same
24 opens, four appends, four scope hashes and full evidence coverage.

**Scoring.** The model was `gpt-5.5-2026-04-23`, standard tier,
`store: false`, reasoning effort `none`, maximum 512 output tokens.
We require exact parsed JSON including keys and integer values,
the latest file revision and visible evidence for the requested answer.
Each question counts once. Follow-ups share context. Question time
sums CLI durations including local work and inference. Elapsed time
sums complete dialogues including server setup and teardown. The
scripts can overlap server startup. Hit rate is the sum of cached
input tokens divided by all input tokens. Tokens include repeated
input, output and any additional model calls. The per-question and
per-tool subsets overlap.

**Limits.** This is a small, fixed-order pilot against historical
controls. Cache state, serving load, route selection, serialization,
local startup and timing vary. We changed all three mechanisms
together. The observations cannot identify their separate effects
or establish a reliable gain for new sessions. Before considering a
default, test more independent first opens and repeated sessions in
interleaved order with identical answer contracts and a concurrent
control. Keep exact correctness and freshness as acceptance criteria.

### Experiment spend

We reconciled **15 requests and 15 usage receipts**. There were no
network retries. An initial local validation rejected the replay
namespace before any network send. Its provisional reservation was
not charged. After offline validation the highest running estimate
including the next reservation was $0.412868. No additional inference
was needed for the controls, audit or CI.

| Item | Tokens | USD per million | USD |
| --- | ---: | ---: | ---: |
| Uncached input | 46,003 | 5 | 0.230015 |
| Cached input | 110,080 | 0.50 | 0.055040 |
| Output | 195 | 30 | 0.005850 |
| Total | 156,278 | | 0.290905 |

We applied [GPT-5.5 standard rates](https://developers.openai.com/api/docs/models/gpt-5.5)
to returned usage. Actual invoices can reflect taxes, credits and
account terms. Local compute is excluded. The local $0.50 guard
cannot enforce an account billing limit.

## Reproduce

### Offline audit

Use Node 24 and Python 3.12. No model credentials are needed.
Installing dependencies and fetching tokenizer files can use the network.

```sh
set -eu
umask 077
git clone --depth 1 --branch v0.15.0 https://github.com/remote-controlled-man/opencode-mcp-output.git
cd opencode-mcp-output
repo="$(pwd)"
lab="$(mktemp -d /tmp/mcp-prefix.XXXXXX)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
npm test
python -B -m unittest tests.longtext.test_prefix tests.longtext.test_native tests.longtext.test_decisions tests.longtext.test_versions
python -B -m tests.longtext.prefix --local
python -B -m tests.longtext.prefix > "$lab/results.md"
diff -u docs/prefix-tables.md "$lab/results.md"
```

The [scorer](../tests/longtext/prefix.py) expands identical blocks
and checks the normalized public session records. `scope` contains
a digest of the plugin key. `reader` records selection availability.
`initial` preserves the source view and `added` stores the appended
page. `fileHash`, `sourceHash` and `used` track the file, result and
call. `steps` records the tool catalog digest, actions, usage and times.
The public records omit raw requests, private paths, routing keys and
account details. Repeating the local run exercises the full input
prefix check that happens before each send.

### Local real extractions

Use a disposable directory. The experiment overwrites generated
fixtures in place. On macOS arm64 continue with the
[pinned setup](choice.md#fresh-live-sources) from `cd "$lab"` through
`python -B -m tests.longtext.make_inputs` including the exports.
We used the macOS 26.5 SDK. From the lab directory run

```sh
python -B -m tests.longtext.prefix_run local.jsonl
python -B -m tests.longtext.prefix local.jsonl --local
```

The expected counts are 48 questions, 24 opens, four appended pages
and four scope hashes. Scripted runs produce no provider cache data.

### Optional paid pilot

**These commands spend money.** Check prices, permissions and the
generated inputs first. Use a dedicated credential via `OPENAI_API_KEY`
or add `--keychain` to the first command for the
[macOS option](cache.md#optional-paid-replay). Keep outputs private
until reviewed. The public sender calls OpenAI directly. Our run
used a local credential helper with the same request grouping.

```sh
python -B -m tests.longtext.prefix_run pilot.jsonl --send
python -B -m tests.longtext.prefix pilot.jsonl --pack > checked.jsonl
python -B -m tests.longtext.prefix checked.jsonl
```

Each invocation requires new output and ledger paths and has its own
limit of 20 requests and USD 0.50. The sender reserves twice the
serialized input estimate plus 2,048 tokens and the full output limit
before each request. It stops if the reservation would exceed the
limit. There is no automatic retry or resume. Inspect any outstanding
reservation before considering another run. Answers, model snapshots
and timings can change. The comparison intentionally rejects a
different model snapshot.

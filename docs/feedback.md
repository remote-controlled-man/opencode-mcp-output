# Study 8 · Can cache and latency feedback improve MCP result delivery?

The opt-in rule answered **8/8** tasks correctly, as did inline delivery.
It reduced usage-based charges by **11.52%** and tokens by **12.49%**
versus inline. It took **10.53% longer** overall. Only one decision
differed from the existing size rule. These results support an experiment
with latency-tolerant readers. They give little reason to change defaults.

[Measured sessions and replays](feedback-tables.md) ·
[Evidence](../evidence/feedback.jsonl) ·
[Plugin](../reader.mjs) · [Runner](../tests/longtext/feedback_run.py) ·
[Scoring](../tests/longtext/feedback.py)

## Measured results

On 2026-12-22 UTC, OpenCode 2.6.6 ran 24 isolated sessions with four
real MCP servers and `gpt-5.5-2026-04-23`. Every session included a
paid source-step calibration. The plugin itself needs no extra request.

| Delivery | Exact | Requests | Reads | Total tokens | USD | Total s | Median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Inline | 8/8 | 16 | 0 | 179,886 | 0.444126 | 52.907 | 5.9275 |
| Directory when eligible | 6/8 | 20 | 4 | 185,810 | 0.575943 | 58.807 | 7.3975 |
| Feedback | 8/8 | 17 | 1 | 157,416 | 0.392981 | 58.480 | 5.9655 |

Feedback cost 31.77% less than the fixed directory arm and saved
0.327 seconds in aggregate. A single trial per cell cannot establish
a speed advantage that small. Against inline it was cheaper on three
tasks, faster on five and both cheaper and faster on just one.
All six original tasks stayed inline under feedback. Differences for
those tasks reflect run variation, including cache hits and model wait.

### Two PDFs explain the trade-off

- **18 pages, first page requested.** A 46,395-byte reversible view
  left 31,733 estimated bytes to save. The size rule alone would keep
  it inline. The source step took 2,158 ms with 94.5% cached input,
  so feedback exposed the directory. The preview contained Dispatch
  3969 and the page count. The answer needed no read. Feedback took
  5.763 s and cost $0.057188, versus 9.431 s and $0.110767 inline.
  The inline calibration alone took over six seconds. The observed
  time difference includes that imbalance.
- **48 pages, page 47 requested.** Both rules favored the directory.
  Feedback read `/pages/46` and returned Dispatch 7002. It cost
  $0.065067 versus $0.146809 inline but took **14.154 s versus 6.221 s**.
  This one task added 7.933 seconds, more than the net increase of
  5.573 seconds. A fast preceding step did not guarantee a fast read.

### Failures count

The fixed directory arm returned `OK` for the DOCX without requesting
the body. The shared instructions ask for OK before a result exists.
The model may have treated a directory without a preview as no result.
On the 48-page PDF it asked for a slice at the root object instead of
`/pages`. The reader rejected the range and the answer contained
`null`. The task allowed one read, so there was no repair turn.
We retained both failures and all charges. The successful feedback
read on the same PDF used the same directory design. One successful
selection does not show that the policy prevents malformed calls.

## Decision rule

For a tool already listed in `tools` and `onDemand`, add
[`maxStepMs` in `autoRead`](../README.md#use-cache-and-latency-feedback).
The plugin reads the assistant message containing the matching source
call. It uses no per-user profile and writes no telemetry. A later
assistant message cannot retroactively change the signal. The reference
still depends on the original result remaining in active context.

1. Apply the existing retention, schema, preview and size checks.
   Let B be the retained inline block's UTF-8 length, D the actual
   directory including previews and R the restored JSON length.
   Estimate a single read as `ceil(R × expectedFraction)`. Keep
   inline if that exceeds `readLimitBytes`. Estimate the saving as
   `B − 2D − ceil(R × expectedFraction)`.
2. With a valid ceiling, keep inline when `time.streamed − time.created`
   exceeds it. This measures a previous generation step including
   host overhead. It is neither a timeout nor a forecast of network
   round-trip time.
3. For a measured fast step use `h = cache.read / (input + cache.read + cache.write)`.
   OpenCode separates uncached input. In all primary sessions the
   reconstructed total and cached count matched the provider's usage.
   A directory requires savings strictly above
   `overheadBytes × (1 − 0.8h)`. With the default 49,152-byte allowance
   the floor is 9,830.4 bytes. The 20% reserve accounts heuristically
   for work caching cannot eliminate. It was chosen before this run
   and is not fitted to provider prices.
4. If time is missing or unusable, use the size rule. Missing counts
   or a zero denominator give no cache discount. A measured slow step
   still takes priority. Omitting the ceiling preserves the size rule.
   An invalid ceiling keeps the result inline.

This is a policy for choosing an initial view. It cannot score an
answer in production. The full JSON stays accessible subject to the
[normal reader limits](on-demand.md). A large expected read, a
latency-sensitive task or an unknown access pattern favors inline.
For repeated questions about known fields, try [previews](cache.md)
before relying on a predicted hit.

## Protocol

The [original six questions and exact keys](choice.md#tasks-and-scoring)
cover Apple Vision OCR in English and Chinese, a three-page PDF and
a capped extraction of that PDF, MarkItDown DOCX and Filesystem text.
The first six use all permutations of the three arms once. Two more
Direct PDF trials reuse the English page with distinct seeded Dispatch
numbers. The model must give the page count and the requested number
as integers. We asked for page 1 of 18 and page 47 of 48. Paired arms
must have matching normalized source digests. These are related
synthetic documents, with no customer traffic.

All arms enable deduplication and reversible full text for the source.
The directory and feedback arms preview the first three OCR lines
and width, or the first PDF page and total count. They use no DOCX
or text preview. The Chinese text is below the existing length gate.
We set OpenCode `tool_output.max_bytes` to 1,048,576 and
`readLimitBytes` to 524,288. These exceed the defaults. Feedback uses
the same 10% expected fraction, 49,152-byte overhead and 4,000 ms
ceiling for all tasks. The questions and answer keys do not enter the
routing rule.

### How the signal was measured

The local driver forwards an isolated OpenCode catalog and messages
to the Responses API with a fresh routing key per session, `store: false`,
reasoning effort `none` and a 512-token output cap. It removes client
IDs and normalizes temporary paths. The first request allows no tools.
Its measured usage is returned to OpenCode with a scripted source
call after waiting for the API response. The generated calibration
text is discarded. This is a proxy for a real source-selection step.
It measures a no-action request plus bridge overhead and does not
test whether a model chooses the correct MCP source. A test-only
observer records the source message's elapsed time and input counters.

After the source, the model sees the actual initial view. If a reader
is available, [allowed tools](https://developers.openai.com/api/docs/guides/function-calling/)
restrict the action to one optional local read on the current reference.
The driver also checks the name, arguments and reference. No other
generated actions execute. The final call allows no tools. Strict JSON
scoring rejects extra keys, duplicate keys, missing values and wrong
types. A successful task requires a completed answer and all keys exact.

Source hit rates are weak predictors. On the 18-page task, 94.5% fell
to 15.9% on the answer step. On English OCR, 0% became 59.1%.
[Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching/)
depends on matching prefixes. A reader can change the tool catalog.
Fresh session keys do not enforce a cold cache. We did not control
server load, routing, network jitter or cross-session reuse.

### Accounting and reproducibility

The primary experiment completed 53 API requests, with 522,022 input
tokens including 273,280 cached, plus 1,090 output tokens. Charges
total **$1.413050** using [standard GPT-5.5 text prices](https://developers.openai.com/api/docs/models/gpt-5.5)
of $5 per million uncached inputs, $0.50 per million cached inputs
and $30 per million outputs. This is usage-based pricing before any
account adjustments. The cold column prices the same tokens without
a cache discount. Wall time starts before OpenCode launch and ends
at the final model response. It includes the bridge, source, reads and
model waits. It excludes the five-second Python server prestart,
fixture preparation and process teardown. A local DOCX preflight
returned non-JSON once before succeeding. No paid primary session
was retried.

The raw entries store the provider counters, timing, first view,
answer and every read. The inline arm also stores the shared source.
The scorer verifies content, reconstructed text, previews, successful
reads and the observed invalid range. OCR paths are normalized after
the plugin has made its decision. The recorded byte lengths and
embedded OCR checksums refer to the original local blocks. Use
`sourceHash` for comparisons of normalized records. The scorer
reconstructs the text independently. Headers, personal paths,
credentials and provider response IDs are excluded.

## What the rule itself contributed

The live arms differed in timing, cache state and model choices.
To isolate which routes changed, the [matched replay](feedback-tables.md#matched-route-replay)
selects one complete control session per task, preserving even its
errors. Size alone picked a directory only on the 48-page PDF.
Feedback also picked it on the 18-page PDF. This substitution lowered
the replay cost from $0.326205 to $0.309490 and time from 55.976 to
53.095 seconds. Both replays scored 7/8 because the shared 48-page
control made the invalid range call. The replay shows the consequence
of that one substitution in this sample. It cannot estimate a causal
effect on model accuracy.

As a separate stress test, we applied each of 24 observed source
signals to all [30 earlier page-range pairs](live.md). Each scenario
uses the known read fraction and selects one entire previously
measured arm per pair. We average the 24 grid totals. The earlier
trials forced a particular range and excluded source calibration.
The scenarios reuse the same observations, so they are neither new
inferences nor an independent validation set.

At four seconds the mean grid cost **rose** from $3.953191 for size
alone to $4.020636, and time rose from 158.507 to 175.312 seconds.
At two seconds mean time fell to 144.490 seconds but cost rose to
$5.593958. At six seconds cost fell to $3.762151 but time rose to
180.203 seconds. These comparisons show why the ceiling remains
optional. Tune with repeated representative tasks and a stated latency
budget. Keep the size rule if you have no evidence of a benefit.

## Reproduce

Run offline from the repository root with Python 3.12. The first
tokenizer download can require network access. No credentials are
needed to audit the committed rows and rebuild all tables.

```sh
set -eu
umask 077
lab="$(mktemp -d /tmp/mcp-feedback.XXXXXX)"
repo="$(pwd)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
python -B -m unittest tests.longtext.test_feedback
python -B -m tests.longtext.feedback > "$lab/feedback.md"
diff -u docs/feedback-tables.md "$lab/feedback.md"
```

For a fresh run follow [the same pinned server setup](choice.md#fresh-live-sources)
on macOS through `tests.longtext.make_inputs`. Keep only the generated
fixtures. In the same shell, from the lab directory, first check local
delivery with a simulated provider. The scorer rejects simulated data.

```sh
python -B -m tests.longtext.feedback_run dry-feedback.jsonl
```

The following commands **spend money** when a key is supplied.
Inspect the public fixtures, isolated catalog and instructions first.
Provide `OPENAI_API_KEY` for the send command only, or append
`--keychain` for the [macOS benchmark entry](cache.md#optional-paid-replay).
The runner reserves twice the serialized token estimate plus 2,048
input tokens and the maximum output for each request. It stops before
a reservation would exceed 72 attempts or $8 in one ledger. An
interruption can leave outstanding reservations. These controls cannot
enforce a billing cap across independent runs. CI uses offline scoring.

```sh
python -B -m tests.longtext.feedback_run measured.jsonl --send
python -B -m tests.longtext.feedback measured.jsonl
```

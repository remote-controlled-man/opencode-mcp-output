# Study 11 · Should guarded first reads be the default?

[Configuration](../README.md#keep-the-full-result-when-no-fields-are-selected) ·
[Measured tables](guarded-tables.md) · [Public records](../evidence/guarded.jsonl) ·
[Offline checks](../tests/longtext/picks.py) · [Reproduction](#reproduce)

[Study 12](auto.md) tests whether choosing a preview after the source
returns can avoid the added schema cost on ordinary documents.

## Decision

**Keep `guardedFirstRead` opt-in.** On eight tasks, it matched inline
delivery's 8/8 score while using **17.05% fewer tokens**, costing
**25.12% less** at measured cache rates and taking **25.90% less
wall time** in aggregate. Only one task improved all three measures
individually, finding a number on page 47 of a 48-page PDF.

Use it for tools that frequently return large, addressable documents
when the question identifies a few pages. Keep inline delivery for
short documents and tasks that usually need the entire text. The
[original selector](picks.md) and default behavior are unchanged.

| Arm | Exact | Responses | Reads | Tokens | Cached input fraction | USD | Wall s | Median s | USD per correct |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Inline | 8/8 | 16 | 0 | 180,458 | 42.98% | 0.560935 | 75.592 | 6.726 | 0.07012 |
| Original first read | 7/8 | 19 | 3 | 165,378 | 57.36% | 0.412751 | 88.874 | 8.476 | 0.05896 |
| Guarded first read | 8/8 | 16 | 0 | 149,687 | 50.33% | 0.420048 | 56.010 | 5.782 | 0.05251 |

The table covers 24 completed sessions with `gpt-5.5-2026-04-23`.
All 51 recorded responses completed at the default tier. Their
494,388 input tokens (247,168 cached) and 1,135 output tokens cost
**$1.393734** at standard rates. Seven more attempts returned no
usage records. Their charges are unknown. [Interruptions](#interrupted-requests)
also affect the time comparison. The table cannot establish an
invoice total or a repeatable speedup.

Compared with the original selector, the guarded arm solved one
more task, used 9.49% fewer tokens and finished 36.98% sooner.
It cost **$0.007297 more** (+1.77%). The original arm received
19,456 more cached tokens. With no cache discount the same responses
would cost $0.838415 for the original and $0.758160 for guarded.
Dividing each arm's entire reported cost by the number of correct
answers favors guarded by 10.95%. We did not rerun wrong answers.

## What actually helped?

| Sample | Guarded vs inline tokens | USD | Wall time | Exact, guarded and inline |
| --- | ---: | ---: | ---: | ---: |
| Original six tasks | +2.51% | +4.79% | −29.31% | 6/6 each |
| 18- and 48-page PDFs | −42.54% | −64.45% | −8.29% | 2/2 each |

The two large PDFs saved 33,333 tokens. The other six tasks used
2,562 more. On the 18-page PDF, the guarded answer arrived 1.301 s
later than inline. On the 48-page PDF it arrived 2.318 s earlier.
The original and guarded selectors used almost identical token
counts across both PDFs (45,039 and 45,023). A large share of their
price difference comes from cache reuse. On page 1 of the 18-page
document, the guarded session had 8,192 more cached input tokens
despite using seven more tokens overall.

### Decisions and recovery

- **Four omissions.** English OCR, DOCX, Chinese text and the
  truncated PDF went straight to inline delivery with the guarded
  option. For the truncated PDF, GPT-5.5 correctly distinguished
  three original pages from two returned pages and reported the
  3,200-character cap. The original arm also got this right after a
  read. Chinese text was already inline under the original policy.
- **One invalid selection.** For Chinese OCR the guarded model tried
  `/metadata/pixelHeight`, `/lines` and `/lines/-`. The plugin left
  the complete result inline. The answer contained height 1,500,
  12 lines and the exact last line. The original arm chose no fields,
  made no read and reported height 1,298 and a null last line. This
  failure resembles [Study 10](picks.md#where-the-answers-failed).
  Invalid initial paths already fell back to inline in the original
  implementation. The model made different choices, so this pair
  cannot isolate a causal effect of the new omission rule.
- **Three successful previews.** On all untruncated PDFs the guarded
  model explicitly chose `/total_pages` and the target pages. All
  answers were correct without further reads. On the three-page
  PDF the preview still cost 61 more tokens than inline.

No live guarded preview needed an extra metadata field or a repaired
path. No guarded model call requested a mixed batch. The
[local checks](#local-checks) exercised these paths. Their independent
effect on model accuracy or cost remains unknown. The plugin cannot
recognize a valid but irrelevant page. The earlier
[wrong-page control](picks.md#how-much-did-follow-ups-cost) illustrates
that risk.

The original selector made all three reads, after omissions on English
OCR, DOCX and the truncated PDF. The requests after those decisions
used 20,215 tokens, including 17,664 cached input, cost $0.023187 and
took 16.050 s including retrieval. These are gross tail totals. No
live trial required a read to repair a valid but incomplete preview.

### Interrupted requests

The private ledger counted **58 attempts** against a limit of 72.
Each of the 51 reported usage records reconciled to the ledger in
order. The remaining seven attempts retained **$0.950760** in local
reservations. Together with the reported cost this used **$2.344494**
of the $8 local budget. Reservations are estimates for enforcing the
limit. They are neither confirmed charges nor evidence of free calls.

| Attempt | Session | Outcome | Reserved USD | Failed wait inside measured session |
| ---: | --- | --- | ---: | ---: |
| 12 | pdf-three.first | Original error obscured | 0.162400 | Outside |
| 15 | word-en.first | TLS connection closed | 0.092800 | Outside |
| 31 | pdf-limited.eager | TLS connection closed | 0.090110 | 1.729 s |
| 36 | pdf-limited.first | TLS connection closed | 0.103050 | 1.164 s |
| 38 | read-zh.guarded | TLS connection closed | 0.166040 | 0.802 s |
| 40 | read-zh.guarded | TLS connection closed | 0.170060 | 4.024 s |
| 45 | read-zh.eager | TLS connection closed | 0.166300 | 1.755 s |

The first two failures happened at the source decision. We resumed
with the same ledger and schedule at the first unfinished session.
The duration of those abandoned attempts was unavailable. The first
exception was overwritten by a repeated local callback. The published
driver now preserves the first exception and stops invoking the
callback after an error. The successful path is unchanged. After the
second stop we used
a local wrapper that retried only transport errors, with a one-second
pause and at most two retries per step. Each retry went through the
same meter. The last five waits and pauses are included in the
respective API and wall times. The published runner stops for manual
inspection instead of automatically spending on retries.

As a sensitivity check, remove every task with an interruption in
**any** arm. Across both OCR tasks and both large PDFs, guarded took
23.062 s and inline took 27.506 s (−16.16%), both scoring 4/4.
The original arm took 26.619 s and scored 3/4. These four tasks
overrepresent large PDFs. Network delays unrelated to retries remain
in the measurements. The estimated costs for this subset were
$0.341870 inline, $0.186003 original and $0.194606 guarded.

### Limits on the decision

There is one observation per task and arm, one model snapshot and
a single allowed follow-up. Real servers processed synthetic inputs.
The same fixtures were used to design and evaluate the fallback.
We cannot establish accuracy on unseen documents or separate the
three changes statistically. A broader default would need repeated
runs across diverse tools, especially tasks where the model selects
an incomplete preview and must use the extra metadata or repair a
field. Performance also depends on server load and cache routing.

## Protocol

We reran the inline and original first-read arms from
[Study 10](picks.md#protocol) alongside the new arm on 2026-12-22 UTC. The endpoint was GPT-5.5 via the Responses API. Every
completed session had a paid source decision and a paid final answer.
One optional intervening read could fetch a field, a batch or the
entire result. No task supplied an answer path. Each answer was scored
against the [fixed keys](../tests/longtext/choice.py), including types,
with [two extra PDFs](../tests/longtext/feedback.py). A wrong or
incomplete answer stays in the totals.

| Arm | If no selector is supplied | If fields are selected |
| --- | --- | --- |
| `eager` | Complete inline result | No selector in the schema |
| `first` | Directory if eligible | Strict pointers and ordinary previews |
| `guarded` | Complete inline result | Add metadata, resolve limited spelling and index differences, preserve successful members of mixed follow-up batches |

The two selector arms used `stableReader` and `batchRead`. Their
`open_source` descriptions differed in the stated result of omission.
Both used the installed reader's array schema. OpenCode retained
up to 1,048,576 bytes per tool result. The reader allowed 524,288
bytes per reply. These are [raised limits](scale.md#deployment-limits).
All arms enabled the same text deduplication and reversible full-text
compression, with an explicit schema exception for PDF Reader. No
preset previews or routing forecasts were enabled. The plugin does
not make provider requests itself.

We used OpenCode 2.6.6 in fresh sessions with four live MCP servers.
Apple Vision OCR in English, MarkItDown on DOCX and the character-limited
PDF ran in Code Mode. Chinese OCR, Filesystem on Chinese text and
the other PDFs used Direct. The first six tasks use all six arm orders.
The 18- and 48-page tasks use opposite orders. Each completed trial
executed the designated source once. Its normalized digest must match
the corresponding [source](../evidence/feedback.jsonl). The offline
checker compares inline results with [earlier captures](../evidence/first.jsonl),
and checks preview values, metadata and reads against the original.
OCR checksums depend on paths before normalization. The public check
compares their format and all other fields. We also decoded the
original compact records locally before removing the lab.

The [adapter](../tests/longtext/picks_run.py) binds the file, tool and
native arguments to the public fixture. The model supplies only
optional JSON selections, then can read only the current reference.
No model-generated program runs. This measures decisions on a designated
tool. Discovery in an unrestricted agent remains untested. The API
received the normalized task, isolated tool definitions and history
with `store: false`, reasoning effort `none`, no parallel calls, and
a 512-token output limit. A fresh prompt cache key was reused within
each trial. Some source calls still reported cached inputs. On the
18-page PDF the entire 8,192-token difference in cache hits between
the two selector arms came from the source decision, before the tool
returned any data.

### Accounting

Count the entire recorded conversation, including the repeated catalog,
source decision, any read and final answer. Tokens are input plus output.
The [cache fraction](https://developers.openai.com/api/docs/guides/prompt-caching/)
is total cached input divided by total input. Cached tokens already
count toward input. In USD, apply the
[standard GPT-5.5 rates](https://developers.openai.com/api/docs/models/gpt-5.5)
as `(5 × (input − cached) + 0.50 × cached + 30 × output) / 1,000,000`.
These estimates use reported usage. No invoice or billing export
was available. Amounts exclude credits and taxes.

Wall time runs from OpenCode launch to receipt of the final answer
and includes local work and provider waits. It excludes fixture setup,
a five-second Python server prestart, teardown and gaps between sessions.
API time is the adapter's wait, including network and local accounting.
The tail after a read counts the whole third request, including the
answer. Tail time starts when the read decision is available. These
amounts are already included. The counterfactual cost of answering
immediately is unknown.

### Local checks

We used a [scripted probe](../tests/longtext/guard_checks.py) with
the same real servers and no model. All ten checks passed. Omission
kept the inline result on both prior failure cases, DOCX and Chinese
text. The other six exercised OCR and PDF selections, document totals,
truncation, corrected paths and recovery of the full JSON. One Chinese
OCR follow-up combined `/height`, `/lineCount`, `/lines/-1/text` and
`/missing`. Three values survived alongside one explicit error. These
controls verify behavior independently of which paths the model chose.
They contribute no usage or accuracy observations to the paid study.

The first local preflight received a non-JSON DOCX result. Three
isolated checks and the repeated preflight passed. The cause is
unknown. The same symptom occurred in [Study 10](picks.md). No
paid answer was replaced on that basis.

## Reproduce

From the repository root with Python 3.12, regenerate the tables
without a model credential. The tokenizer may need a first download.

```sh
set -eu
umask 077
lab="$(mktemp -d /tmp/mcp-guard.XXXXXX)"
repo="$(pwd)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
python -B -m unittest tests.longtext.test_picks tests.longtext.test_guarded
python -B -m tests.longtext.picks --guarded > "$lab/tables.md"
diff -u docs/guarded-tables.md "$lab/tables.md"
```

For new source calls, follow the [pinned macOS setup](choice.md#fresh-live-sources)
through `tests.longtext.make_inputs`, including the environment
exports. Continue in the lab. The local checks use simulated choices
and contact no model provider.

```sh
python -B -m tests.longtext.guard_checks
```

**The next run spends money.** Review pricing and supply
`OPENAI_API_KEY` only to the sending process, or append `--keychain`
for the [macOS entry](cache.md#optional-paid-replay). Use only isolated
public fixtures. Keep logs and the ledger private.

```sh
python -B -m tests.longtext.picks_run live.jsonl --guarded --send
python -B -m tests.longtext.picks --guarded live.jsonl
```

Each run requires new output and ledger paths. The local meter checks
a maximum of 72 attempts and USD 8. It reserves twice the serialized
token estimate plus 2,048 input tokens and the full output allowance
before sending. A transport error leaves that reservation outstanding.
The standard runner stops on failure. Check the existing ledger
before any further spending. A fresh command starts a new budget.

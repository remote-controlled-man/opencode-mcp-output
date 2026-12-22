# Study 12 · Can local previews avoid the cost of selecting fields up front?

[Configure the plugin](../README.md#choose-a-preview-after-the-result-arrives) ·
[Measured tables](auto-tables.md) · [Public records](../evidence/auto.jsonl) ·
[Reproduction](#reproduce)

[Study 13](stability.md) repeats the comparison with four new
documents, stable reader definitions and a source-cache policy.

## Decision

**Keep `autoPreview` opt-in.** The new policy removed the initial
selector cost on every tested request and preserved the large PDF
token savings. All three arms answered all eight questions correctly.
Relative to inline delivery, automatic previews used **19.03% fewer
tokens** and cost **7.73% less** at the observed cache rates. They
took **14.38% more total time**, despite a lower median. The larger
of the two PDFs cost more to answer with a preview.

Use this mode when the caller usually names a page, the server returns
complete numbered records, and context space is valuable. It is a poor
default for broad questions, unfamiliar schemas and workflows requiring
predictable latency. Existing configurations keep their behavior.

| Arm | Exact | Responses | Reads | Tokens | Cached input fraction | USD | Wall s | Median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Inline | 8/8 | 16 | 0 | 180,476 | 71.68% | 0.328321 | 47.248 | 5.770 |
| Guarded | 8/8 | 16 | 0 | 149,671 | 66.79% | 0.309351 | 48.750 | 5.890 |
| Automatic | 8/8 | 16 | 0 | 146,139 | 66.26% | 0.302940 | 54.040 | 5.117 |

Compared with the guarded policy from v0.9.0, automatic delivery saved
2.36% of tokens and 2.07% of estimated cost. Total time rose 10.85%.
All arms made two paid requests per task. No model requested a
follow-up, so measured recovery costs were zero. This run gives no
estimate of how often a bad preview would require a read in production.

## Ordinary documents

The first six tasks cover English and Chinese OCR, a three-page PDF,
a truncated PDF, DOCX and Chinese text. All three arms scored 6/6.

| Arm | Source input | Later input | Output | Total tokens | USD | Wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Inline | 47,382 | 54,509 | 229 | 102,120 | 0.233509 | 36.100 |
| Guarded | 48,879 | 55,492 | 280 | 104,651 | 0.241679 | 36.982 |
| Automatic | 47,382 | 54,472 | 229 | 102,083 | 0.225260 | 30.297 |

The [paired differences](auto-tables.md#automatic-minus-inline)
show **zero extra input tokens on each source decision**. Guarded
selection had added 1,497 at that step alone. The automatic policy
kept all six results inline without adding a reader to these fresh
sessions. Four tasks tied inline on every token count except cache.
English and Chinese OCR differed by 29 and eight input tokens on
the second request. Their data matched after accounting for JSON
key order and the compact checksum. We treat the 37-token difference
as serialization variation. This is evidence of no added prompt
overhead for these cases. The plugin still performs local work.

The observed ordinary-task savings of $0.008249 came almost entirely
from 1,792 more cached input tokens. With the cache discount removed
the difference would be $0.000185. In particular the DOCX task used
12,040 tokens in both arms and cost $0.039237 inline versus $0.008133
automatic. Identical token volume need not yield identical prices.

## Large documents

Both policies with previews included exactly the requested pages.
The guarded model requested the page count explicitly. Automatic
delivery supplied it as metadata. Both large questions scored 2/2
in all arms.

| Arm | Tokens | Cached input | USD | USD without cache | Wall s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inline | 78,356 | 66,304 | 0.094812 | 0.393180 | 11.148 |
| Guarded | 45,020 | 35,584 | 0.067672 | 0.227800 | 11.768 |
| Automatic | 44,056 | 32,000 | 0.077680 | 0.221680 | 23.743 |

Automatic previews used **43.77% fewer tokens and cost 18.07% less**
than inline across both documents. Compared with guarded selection,
they used 2.14% fewer tokens but cost 14.79% more. The source schema
and reader visibility change together. Their separate contribution
to cache hits cannot be estimated from these pairs.

| Target | Retained bytes | Preview bytes | Automatic minus inline tokens | USD difference | Wall difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Page 1 of 18 | 46,395 | 2,752 | −9,053 | −0.029137 | +12.224 s |
| Page 47 of 48 | 123,465 | 2,754 | −25,247 | +0.012005 | +0.371 s |

The 48-page answer illustrates the limit of a byte-based rule.
The inline answer request reused **36,608 of 36,640 input tokens**.
The preview answer reused 5,888 of 11,393. Saving 25,247 input
tokens would have reduced the undiscounted cost by $0.126235.
Losing 30,720 cached tokens reduced the discount by $0.138240.
The net price went up. The plugin has no reliable way to know the
next request's cache hit count when making the decision.

### Why the total and median disagree

For page 1 of 18, the automatic session lasted 17.774 s, including
8.199 s waiting on the source decision and 9.038 s on the answer.
Inline took 5.550 s, with waits of 2.113 s and 2.913 s. The source
decision came before the document was available. The local preview
cannot explain that first wait. Neither completed trial retried.

We retained both observations in the headline numbers. As a post hoc
sensitivity check, dropping that task from **every** arm changes
the totals to 41.698 s inline, 42.958 s guarded and 36.266 s automatic.
This reverses the direction of the time comparison. Neither estimate
establishes a stable latency advantage. The same documents informed
the policy and the evaluation. Repeated, unseen tasks with ambiguous
page mentions, different server layouts and matched cache conditions
are needed before changing defaults.

## How the plugin decides

The reader can inspect the result locally before OpenCode sends
the next request. At that point it knows the real retained size and
structure. It is too late to remove a selector schema already sent
to the model. The [automatic option](../reader.mjs) keeps the original
source schema and normally hides the reader until a preview exists.

1. Measure the retained result in UTF-8 bytes after any reversible
   compression. Leave blocks below **16 KiB** inline. Check for one
   tool call, a complete retained result and no warning or active
   truncation or continuation flag.
2. Use fixed `previewReads` if configured. Otherwise look for an explicit
   JSON Pointer or a single numbered page in the preceding user
   message. A numbered page requires ordered records with consecutive
   one-based page numbers, string text and a matching total. There
   is no inference step and no file access outside the MCP result.
3. Construct the preview with the existing field directory, reference
   and important metadata. Use it only when it occupies **at most 25%**
   of the retained bytes and saves at least 512 UTF-16 code units.
   A failed or ambiguous selection keeps inline delivery. The model
   can use the reader to recover the full original while retained.

These are conservative engineering choices, selected before the
new provider calls with prior knowledge of the fixtures. They are
not fitted break-even estimates. The size floor avoids small results
and the share limit leaves room for the reader definition and
potential follow-up. Bytes are a proxy for token cost. A single
large string with no clear target stays inline. See the
[full rules](design.md#automatic-previews) and the earlier
[deferred-read study](scale.md) for a different cost model.

## Protocol

On 2026-12-22 UTC we used OpenCode 2.6.6 on macOS with Apple Vision
OCR, PDF Reader, MarkItDown and Filesystem. The [six original
questions](../tests/longtext/choice.py) and [two large PDFs](../tests/longtext/feedback.py)
use public synthetic data. English OCR, DOCX and the truncated PDF
ran in Code Mode. The other tasks ran in Direct. Every arm ran again
in a new session for each task. We used all six arm orders in the
first six tasks and opposite orders for the two large PDFs.

| Arm | Source decision | Result delivery |
| --- | --- | --- |
| `eager` | No selector or reader | Entire inline block |
| `guarded` | Optional `_mcpOutput`, stable reader | [v0.9.0 policy](guarded.md), including the fallback on omission |
| `auto` | Same source schema as inline | Local target and size checks, reader exposed on preview |

All arms used deduplication and reversible compression, the schema
exception for PDF Reader and a host output limit of 1,048,576 bytes.
Both reader arms allowed batches and 524,288 bytes per reply. These
are [raised limits](scale.md#deployment-limits). No fixed preview,
size forecast, answer key or target path was passed to the plugin
for the live comparison. The questions explicitly identify pages
1 and 47 of the large PDFs. This tests recognizing an instruction
in a known structure. It does not test finding relevant pages by topic.

The [runner](../tests/longtext/picks_run.py) uses the same constrained
[Responses adapter](picks.md#what-the-model-controls) as Study 10.
The first paid request calls `open_source` on a fixed fixture. Only
validated JSON arguments reach the fixed tool call. The second
request answers or uses one read on the same reference. The final
request after a read must answer. No model-generated program runs.
Requests use `store: false`, effort `none`, no parallel calls and a
512-token output cap. This setup excludes native program generation
and discovery of the source in an unrestricted agent.

### Local controls

Before paid trials, a [paired probe](../tests/longtext/auto_checks.py)
ran all eight sources in inline and automatic mode with a scripted
responder. It compared normalized request objects, excluding only
the randomized prompt cache key at the top level. All eight source
decisions matched. On four ordinary tasks the second requests also
matched exactly. The two OCR results had the same parsed data with
different field order and compact checksums. The original strict
comparison caught the difference. We retained both live token counts.
The comparison still checks the whole catalog and history and
rejects changed OCR values. The large previews returned the expected
page and total, followed by a scripted full read of the original JSON.
None of these scripted reads enter the live results.

An initial DOCX preflight returned a non-JSON result. The repeated
paired check passed. A similar cold-start symptom occurred in
[Study 11](guarded.md#local-checks). The cause is unconfirmed.

The [reader tests](../tests/reader.test.mjs) also use fixed selections
on previously captured PDF Reader data. With the same document, a
four-page slice of 18 pages yielded a preview and a five-page slice
stayed inline. On 48 pages the corresponding probes used 11 and 13
pages. This tests the size fraction independently of prompt matching.
It does not measure paid multi-page answer quality.

### Accounting

We score typed JSON against the fixed keys. Incorrect answers stay
in every total. The [offline checker](../tests/longtext/picks.py)
verifies order, source hashes, expected page records, metadata,
reader arguments and returned content. It compares inline delivery
to [reference captures](../evidence/first.jsonl). OCR checksums
depend on pre-normalization paths. The public check validates their
format and compares the other fields. We also decoded the compact
records locally using the original paths.

Tokens include input and output across all recorded steps, including
repeated catalogs and follow-ups. The [cache fraction](https://developers.openai.com/api/docs/guides/prompt-caching/)
is total cached input divided by total input. A fresh key per trial
is reused within the trial. Cross-trial cache hits can still occur.
We apply [GPT-5.5 standard pricing](https://developers.openai.com/api/docs/models/gpt-5.5)
to reported usage, in USD per million tokens,
`5 × uncached input + 0.50 × cached input + 30 × output`.
We did not access a billing statement. A zero-cache calculation prices
the same token counts with no discount. It cannot predict latency.

Wall time covers OpenCode launch through receipt of the answer by
the adapter. It includes source execution, network waits and any
reader call. API time measures the adapter's wait including local
accounting. Setup, Python server prestart, teardown and gaps between
trials are excluded. Tail amounts count the entire request after a
read decision and are already included. Each task has one observation
per arm. Network load, warm prefixes and model variation limit the
interpretation of small differences.

### Request ledger

The [records](../evidence/auto.jsonl) contain 24 complete sessions,
all using `gpt-5.5-2026-04-23` at the default tier. The 48 completed
responses used 475,328 input tokens (325,504 cached) and 958 output
tokens. Repricing the recorded usage gives **$0.940612**. All
48 charges reconcile to the same private ledger in order.

The initial launch stopped before the first source decision. Two
TLS handshakes failed before HTTP transmission, including one
reconnect. Neither yielded a response or usage. We retained both
$0.090760 reservations and resumed the unfinished schedule from
the first trial using the same meter state. No completed session
was rerun. The final count was **50 of 72 attempts** and **$1.122132
of $8** including those reservations. The reservations are local
budget holds. Failed startup time and the gap before resumption
are outside the completed session times. All completed sessions
finished without transport retries.

## Reproduce

From the repository root with Python 3.12 and Node 24, regenerate
the published tables without a model call. The first tokenizer
download needs network access.

```sh
set -eu
umask 077
lab="$(mktemp -d /tmp/mcp-auto.XXXXXX)"
repo="$(pwd)"
python3 -m venv "$lab/venv"
. "$lab/venv/bin/activate"
python -m pip install tiktoken==0.12.0
npm test
python -B -m unittest tests.longtext.test_auto
python -B -m tests.longtext.picks --auto > "$lab/tables.md"
diff -u docs/auto-tables.md "$lab/tables.md"
```

For new tool results, follow the [pinned macOS setup](choice.md#fresh-live-sources)
through `tests.longtext.make_inputs`, including the environment
exports. From the lab directory, run the local paired controls first.

```sh
python -B -m tests.longtext.auto_checks
```

**The next run spends money.** Check pricing. Supply `OPENAI_API_KEY`
to the sending process only, or append `--keychain` for the
[macOS entry](cache.md#optional-paid-replay). Only use the generated
public fixtures. Keep logs and the ledger private.

```sh
python -B -m tests.longtext.picks_run live.jsonl --auto --send --retry-transport
python -B -m tests.longtext.picks --auto live.jsonl
```

The optional retry flag allows one more metered attempt per step on
a dropped connection. Every attempt checks the same 72-request and
USD 8 limits. The meter reserves twice the serialized token estimate
plus 2,048 input tokens and the maximum output. Interrupted attempts
retain their reservations. A new invocation requires fresh paths and
starts a separate budget. Inspect the private ledger before any
further spending.

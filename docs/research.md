# Replyfold research index

[简体中文](research.zh-CN.md) · [Release scope](release.md) · [Configuration](guide.md) · [Tested versions](compatibility.md) · [Original probe](https://github.com/remote-controlled-man/mcp-output-probe)

**Ship output recovery as the core. Keep history compression closed.** The strongest evidence concerns the blocks in OpenCode’s next request. A smaller tool response alone cannot predict a lower bill or a correct answer.

## What the measurements support

| Decision | Observation | Measurement |
| --- | --- | --- |
| Preserve complete returns | A chart needed JSON in Direct and SVG text in Code Mode. With the plugin both routes also carried the original PNG. | [Real MCP servers, scripted provider](real-tools.md) |
| Opt into exact deduplication | 18 non-chart cases saved 48.75% in aggregate. Ten more saved zero. | [Immediate tool text](nonchart.md) |
| Keep the decoder available | Ten objects were restored. Two short results passed through. Savings were 32.60% against a control that also removed formatting whitespace on eligible results. | [OCR and PDF text counts](internal.md) |
| Keep field reads experimental | Stopping at the directory saved 5.69%. One field read per eligible result raised the estimate by 34.68%. | [Uncached request sequence](on-demand.md) |
| Keep visible-document reuse experimental | 36/36 answers matched. Only 4 of 12 dialogues improved on tokens, estimated cost and time together. | [Observed usage and timings](history.md) |
| Keep ordinary tool definitions | Without host restrictions, the restricted-catalog rule saved zero. Loading schemas on demand added calls. | [Local catalog](catalog.md) · [Discovery](discovery.md) · [中文](discovery.zh-CN.md) · [Counts](discovery-tables.md) |

Each row has a different baseline. A tool-text count omits history and images. A scripted request tests what the client sent. Usage-based cost applies a study’s rates to reported tokens. Simulated cache credit is a separate estimate. Do not add percentages across rows.

## History compression

**Closed for this release.** No general history compressor runs in the plugin. [`reuseDocuments`](guide.md#reuse-a-document-across-questions) handles a repeated result that can be checked against visible content. The studies below instead tried to omit earlier evidence before a question.

| Evidence | Finding | Limit |
| --- | --- | --- |
| [Archived GPT-5.5 comparison](live-prefill.md) | Full 11/12 correct, selective 10/12. Selection used 12.24% fewer total tokens and cost 71.04% more at observed cache rates. | Includes two control pairs. On four ordinary questions with missing originals, the model requested none and silently chose a wrong edition once. |
| [Guarded local replay](guarded-prefill.md) | Keeping uncertain references in full covered the required records in the fixture. | Coverage does not show whether a model will answer correctly. |
| [Calibrated simulation](calibrated-prefill.md) | Across 52 synthetic windows the adaptive rule sent all 1,442 requests in full. Net saving was 0%. With perfect hindsight, choosing between these two formats saved 0.203%. | Both document sizes used the same discount sequence. The hindsight bound assumes no unexpected repairs and applies only to this replay. |
| [Local preparation](calibrated-prefill.md#3-can-local-preparation-get-cheaper) | Reuse reduced mean preparation from 25.16 to 1.77 ms across 360 byte-identical pairs in the archived run. | One fixed archive per planner. Timings exclude the network and model. |

Retain the [local planner](../tests/longtext/prefill_fast.py) and [regression checks](../tests/longtext/test_prefill_calibration.py) for reproducibility. Do not schedule another paid pilot on this evidence. See the [reopening criteria](release.md#release-checks).

**Reproduce without a model.** Start with the [recorded long-text samples](longtext-methods.md#check-published-observations) or [replay the cache calculations](calibrated-prefill.md#reproduce-without-a-model) with Python 3.12. Some individual reports also document paid runners. Those are unnecessary for these checks.

## Find an experiment

### Output and opt-in workflows

| Question | Evidence |
| --- | --- |
| Which blocks reach OpenCode's next request? | [Screenshots, PDFs and charts](real-tools.md) · [Matching rules](design.md) |
| How much repeated text can be removed? | [Charts](token-cost.md) · [Non-chart tools](nonchart.md) · [Reversible OCR and PDF fields](internal.md) |
| When does reading less help? | [On demand](on-demand.md) · [Batching](cache.md) · [Autonomous reads](choice.md) · [Page ranges](scale.md) · [Live comparisons](live.md) |
| Can the first call supply the right fields? | [Feedback](feedback.md) · [Projection](first.md) · [Model selection](picks.md) · [Fallback](guarded.md) · [Auto preview](auto.md) |
| Can a later question safely reuse data? | [Cache hits](stability.md) · [History](history.md) · [Versions](versions.md) · [Decisions](decisions.md) · [Hybrid](hybrid.md) |
| Can the client enforce freshness or reduce request overhead? | [Refresh](native.md) · [Stable prefixes](prefix.md) |

### Research-only experiments

| Question | Evidence |
| --- | --- |
| Can the host limit or load tools on demand? | [Restricted catalogs](catalog.md) · [On-demand schemas](discovery.md) |
| Can sharing resume when output fields are cleared? | [Revocable field lists and retry budgets · EN / 中文](recovery.md) |
| Does clearing fields remove the need for old evidence? | [Task declarations and silent revocation · EN / 中文](independent.md) |
| Can we limit the loss from a false declaration? | [First attempts and authority at send time · EN / 中文](ceiling.md) |
| Can declarations stay out of model history? | [Local declarations on longer documents · EN / 中文](local-history.md) |
| Can the host repair a miss without resending the whole history? | [Single-result repair and changing OCR rows · EN / 中文](inline.md) |
| Does one batch prevent losses from repeated repairs? | [Worst-case batch costs and split requests · EN / 中文](batch-restore.md) |
| Can visible task constraints identify all historical inputs? | [Pre-send dependency checks and late misses · EN / 中文](dependencies.md) |
| Can consecutive reads transfer only new originals? | [Incremental delivery, prefix costs and state loss · EN / 中文](continuation.md) |
| Can measured cache discounts support a 10% saving? | [Calibration, cheaper preparation and the hindsight bound · EN / 中文](calibrated-prefill.md) |
| When should a long archive stay in full? | [Relative references, prefix discounts and fallback costs · EN / 中文](guarded-prefill.md) |
| Does GPT-5.5 ask for omitted originals before answering? | [Paid paired check, accuracy and actual cache usage · EN / 中文](live-prefill.md) |
| Can prefill keep unexpected reads below 3.61% on new named-source tasks? | [Held-out questions, overreading and cost · EN / 中文](named-prefill.md) |
| Do fixed tools, stable history and one batch beat full input at equal cache coverage? | [Prefill, late reads and recovery · EN / 中文](stable-batch.md) |
| Can OpenCode reuse a response without paying for history again? | [Native WebSocket, recovery and cache sensitivity · EN / 中文](session-state.md) |

## Release notes and study summaries

<details>
<summary>Earlier releases and individual results, newest first</summary>

**[Study 19 · Can stable tools and history recover cache hits?](prefix.md)**

[Scoped caching](guide.md#keep-tools-and-prior-questions-stable) in v0.15.0
keeps the reader definition, groups requests by file and workspace,
and appends a missing page without rewriting earlier results.
Two local rounds checked **48 questions** with four real MCP tools.

In a 15-question GPT-5.5 pilot, **14/15** answers matched the required
JSON with current evidence. All **8/8** answers after edits passed.
One DOCX response used the wrong field name. Cached input reached
**70.53%** versus 52.70% and 69.45% on the same questions in two
earlier rounds. Usage cost **$0.290905**, down 30.01% and 2.43%.
Question time fell 14.90% and 19.65%. Total tokens **rose 0.10%**.
**Keep this opt-in.** See the [individual results](prefix-tables.md)
for the first questions, follow-ups and cost breakdown.

**[Study 18 · Refresh a changed file before the model answers](native.md)**

[Local refresh](guide.md#require-a-local-refresh-before-answering) in v0.14.0
can open a pinned file through OpenCode without a paid planning step.
In two rounds with four MCP tools, GPT-5.5 answered **48/48** correctly
with current evidence, including **16/16** after edits. The plugin
supplied four missing PDF pages. No extra reader calls were made.

Compared with the first two rounds of the previous hybrid experiment,
this used **31.37% fewer tokens** and **28.54% less question time**.
Usage-based cost **rose 56.15%** as cached input fell from 91.05% to
64.23%. The controls are historical. **Keep this opt-in** for trusted
local extractors on OpenAI Responses over HTTP. See the
[matched results](native-tables.md) and
[interrupted run accounting](native.md#experiment-spend).

**[Study 17 · Require a fresh read after edits](hybrid.md)**

A controlled caller required an open on the first question and after
a file change. On verified repeats, GPT-5.5 could reuse the result,
read a field or reopen. With automatic page filling, **72/72** answers
were correct and supported by current data. Against opening every
time, this saved **29.78% of tokens**, **27.72% of usage-based cost**
and **25.29% of question time**. Of 24 matched pairs, five reached
30% on all three measures with six supported answers per pair.
[See all 216 question results](hybrid-tables.md).

**Keep file reuse opt-in.** The [study caller](../tests/longtext/hybrid_run.py)
enforces the open. The v0.13.0 plugin supplies the version hint and
missing preview content. Its defaults are unchanged.

**[Study 16 · When GPT-5.5 chooses whether to reopen a file](decisions.md)**

Across 96 three-question dialogues, version hints with automatic
filling scored **68/72** against **72/72** with a required refresh.
The model answered **36/36** on unchanged files, but ignored four
refresh instructions after OCR edits. It used 29.36% fewer tokens,
cost 30.07% less on measured usage and took 29.07% less question
time overall. **Keep file reuse opt-in.** Require a new source
receipt after edits when freshness matters. See the
[per-question results](decisions-tables.md).
This study uses the unchanged v0.13.0 plugin.

**Available since v0.13.0** · [Check a local file before a follow-up](guide.md#check-a-local-file-before-a-follow-up).
In [48 three-question dialogues](versions.md) a controlled caller
used the plugin's file check to skip 24 of 48 source calls. Including
missing pages preserved **48/48** answers and used **30.02% fewer
tokens**, **25.51% less usage-based cost** and **22.07% less time**
than refreshing on every question. Checking versions alone scored
**44/48**, including two answers from the old PDF. Keep this opt-in
for pinned, read-only local files. An ordinary model may ignore the
hint. See the [full tables](versions-tables.md).

**Available since v0.12.0** · [Reuse a document across questions](guide.md#reuse-a-document-across-questions).
In [48 three-question dialogues on four MCP servers](history.md),
refreshing the source and reusing visible content matched stable previews
at **36/36**. It used **5.27% fewer tokens**, cost **8.24% less** on
reported usage and took **2.62% less time** in aggregate. Only four
of twelve paired dialogues improved on all three. Using only the first
snapshot was faster but missed two PDF answers.
Keep reuse opt-in. See [the measured comparisons](history-tables.md).

**Available since v0.11.0** · [Keep the reader stable and use source cache hits](guide.md#keep-the-reader-stable-and-use-source-cache-hits).
In [three GPT-5.5 rounds on four MCP servers](stability.md),
all four strategies scored **36/36**. Keeping the reader visible
with `autoPreview` and `stableReader` cost the least in every round.
Against inline delivery it used **19.59% fewer tokens** and cost
**36.83% less** on reported usage, with **9.56% longer** total
time. Adding `cacheAwarePreview` avoided three reads but cost
**27.70% more** than the stable preview. Both options remain
opt-in. See the [full results](stability-tables.md).

**Available since v0.10.0** · [Choose a preview after the result arrives](guide.md#choose-a-preview-after-the-result-arrives).
In [eight GPT-5.5 tasks on four MCP servers](auto.md), automatic
previews matched inline delivery's **8/8** score and added **zero
source input tokens** on every task. Ordinary results stayed inline.
The two large PDFs used **43.77% fewer tokens** together. Across all
eight tasks the measured cost fell **7.73%** and total wall time
rose **14.38%**. On the 48-page PDF a near-complete cache hit made
inline delivery cheaper. Keep this option off by default. See the
[paired differences](auto-tables.md#automatic-minus-inline).

**Available since v0.9.0** · [Keep the full result when no fields are selected](guide.md#keep-the-full-result-when-no-fields-are-selected).
In [eight tasks with GPT-5.5](guarded.md), `guardedFirstRead` and
inline delivery both scored **8/8**. The guarded option used **17.05%
fewer tokens**, cost **25.12% less** on reported usage and finished
**25.90% sooner** in aggregate. Only the 48-page PDF improved on all
three measures individually. Without the two large PDFs, tokens and
cost rose. Seven interrupted attempts lack usage and timing varied.
Keep the option off by default. See the [measurements](guarded-tables.md)
and [interruption log](guarded.md#interrupted-requests).

The original `firstRead` scored 7/8 in this run, after
[6/8 in Study 10](picks.md). It was slightly cheaper overall
than the guarded option this time, with more cached input and one
wrong answer.

**Available since v0.8.0.** [Select fields in the source call](guide.md#select-fields-in-the-source-call)
with an optional `_mcpOutput` argument. With paths supplied by a
script, [64 local trials](first.md) on the same four servers
showed a 29.28% token reduction versus one deferred batch. Those
trials measure delivery when the caller already knows the targets.

**Available since v0.7.0.** [Use source-step cache and latency feedback](guide.md#use-cache-and-latency-feedback)
to decide whether to show a directory. In [eight tasks with four real
MCP servers](feedback.md), feedback and inline delivery each scored
8/8. Feedback used 12.49% fewer tokens and cost 11.52% less, but took
10.53% longer overall. It changed one decision versus the size rule.
The experiment includes a paid calibration step in every arm. The plugin
uses existing usage data and sends no probes. This option defaults to off.

**What a second round trip costs.** Across [30 paired GPT-5.5
tasks](live.md), reading one requested range saved **19.91% of
tokens** and **37.46% in usage-based cost** but took **53.31% longer**
than sending the full document. The range scored 30/30 and full delivery
29/30. Both used raised OpenCode output limits. The model received an
explicit range, and the measured cache hit rate may differ on other
workloads. The [tables](live-tables.md) separate these paid trials
from retrospective estimates for the plugin's automatic policy.

**Available since v0.6.0.** [Choose inline or on-demand delivery by size](guide.md#choose-by-size).
Across [55 paired page ranges](scale.md) the automatic policy used
12.00% fewer tokens than inline delivery with an assumed 50% read.
With the requested fraction supplied in advance, it saved 15.46%.
These are local OpenCode counts with raised output limits, at most
one range read and scripted answers. A second request can increase completion
time even when it reduces token cost. The new settings are opt-in.

**When the model chooses.** In [six tasks with four live MCP servers](choice.md),
GPT-5.5 answered **6/6** correctly with both eager reversible output
and the preview plus batch configuration. Eager used 7,699 tokens and
cost $0.042120 over 20.527 seconds. The preview plus batch plan used
9,701 tokens and cost $0.057005 over 30.153 seconds. Single-selection
reads scored 5/6. Only English OCR was cheaper with a preview than with
eager delivery. The 26 model requests included all follow-up reads
and one rejected batch. None reported cached input. These estimates
cover the reading and answering steps after a fixed source call.

**Available since v0.5.0.** [Preview known fields or batch later reads](guide.md#reduce-follow-up-requests)
while keeping the entire JSON available in the active session. In a
[two-case GPT-5.5 replay](cache.md), keeping the reader visible and
previewing both targets cut total tokens **49.56%** and estimated cost
**28.94%** versus two separate reads. Against sending the reversible
result up front, the same savings were **9.11%** and **13.91%**.
Batching alone used fewer tokens but cost 2.79% more in this run.
These are scripted requests with observed cache hits and short replies.
All three options default to off.

**On-demand access in v0.4.0.** [Read fields or pages on demand](guide.md#read-fields-or-pages-on-demand)
with a session-scoped tool. In [12 paired cases](on-demand.md) the
first output used 93.56% fewer text tokens. Including repeated history and
tool definitions, the uncached estimate fell 5.69% when no read was needed
and **rose 34.68%** with one field read per eligible result. For a known
target in Code Mode, pick it inside the first program.

**Reversible full text.** For selected OCR and PDF tools, [send a reversible
view](guide.md#compact-repeated-full-text) when `full_text` repeats the lines
or pages. Code Mode still gets the original object. The next request
uses a different JSON shape. The 12 measured cases used **36.90% fewer
tool text tokens** than v0.2.0, or **32.60% fewer** against a control
that also removed formatting whitespace on eligible results.

**External duplicates.** Opt in per tool to omit long standalone copies of
strings already in its JSON. The sample chart went from 2,477 to **1,292
text tokens** on both routes, with the complete SVG still in `svg` and
the native PNG unchanged. Standalone screenshots and PDF calls saved
zero. These counts compare two plugin configurations using `o200k_base`.

</details>

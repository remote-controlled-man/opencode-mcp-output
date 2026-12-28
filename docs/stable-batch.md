# Can a stable tool list and one batch pay for historical reads?

[中文结论](#中文结论) · [Research index](research.md) · [Previous transport study](session-state.md)

**Keep sharing off by default. Defer a general paid trial.** On these
changing documents, batching cut logical tokens by **62.42% against
serial repairs**. Under the same stress it still spent **25.83% more
than sending full history once**. The best candidate for a later small
trial is a named source with known fields and rare late requests.

All measurements are local. No generative model or paid endpoint ran.
There are two experiments with different denominators.

## 1. What works in the installed plugin?

The [native probe](../tests/longtext/stable_native.py) ran OpenCode
Direct 2.6.6 against a scripted HTTP endpoint. Each of three rounds
used a fresh home per route. The eight-page volume fixture was the
same. All four routes exposed the first six pages exactly and in order.
The probe checked that the tools and prior input stayed unchanged
throughout each run. The three reader routes used `stableReader` and
`batchRead` with a 64,000-byte limit. The prefill route also supplied
the six paths via `previewReads`.

| Route | Primary calls per run | Three-run logical tokens | Upload + download bytes | Modeled cost vs full at 90% prefix coverage |
| --- | ---: | ---: | ---: | ---: |
| Full result | 2 | 82,831 | 350,400 | baseline |
| Prefill six known paths | 2 | 78,976 | 340,446 | 7.39% less |
| One late batch | 3 | 110,304 | 484,236 | 5.83% more |
| Six late reads | 8 | 308,679 | 1,323,600 | 76.30% more |

The [57 observed requests](stable-batch/native-batch.csv) include
12 auxiliary titles. HTTP bodies and SSE replies exclude headers,
connection setup and compression. The single batch cut tokens by
64.27% versus serial reads. Prefill was the only route to beat full
delivery here. This is a single-document plugin check. The next
experiment adds a separate host for historical originals.

## 2. What happens over 28 questions?

Three local rounds used **18 sessions, 504 real tool calls and 1,008
before/after stages**. Each round paired a named source and an unnamed
one with MCP Fetch on changing loopback HTML and Vision OCR on two
moving page layouts. The base and listed series use the same captures.
The latter adds explicit historical lists, including their later
appearance in the transcript, an oversized list and an ambiguous request.
The model's actions and final answers are scripted. These fixtures
measure data delivery. Answer accuracy remains unknown.

### What stays fixed

The [host](../tests/longtext/stable_batch.py) freezes each authorized
request. The captured frames have no separate instructions. The host experiment
uses the same ordered catalog, batch reader and
instructions from the first request. Completed turns enter an archive
with reversible deltas. Before each normal write, the host checks
the entire previously archived prefix and the catalog byte for byte.
Each tool's latest output remains intact while it is current. It can
be encoded once when it becomes history. The active tail therefore
changes even when the completed prefix stays identical.

```text
fixed reader + guide │ unchanged completed turns │ current user + live output
                                               └─ host batch of known originals
                                                  └─ one late batch if needed
```

The [dependency planner](dependencies.md) identifies visible
requirements before the late workload is selected. The host appends
originals as ordered tool data at the tail, keeping the original user
text unchanged. An uncertain source, unclear task or oversized
requirement gets all missing originals in a local supplement. The
host can supply more than six in this case. A late request can ask
for at most six distinct remaining historical IDs, once. A simulated wrong
selection pays for the batch, a failure reply and one
freshly authorized full restart.

The host discards its supplemental pairs after each stage. Only the
canonical completed turns carry forward. Persisting every repair in
the visible transcript would add further input on later turns, as
illustrated in [the previous study](session-state.md). The historical
reader is a local fixture with reserved delta shapes. The experiment
does not install it or change plugin defaults.

### Controls and cache effects

Positive savings mean lower cost than full history. The table uses
the base tasks with no **unexpected** reads. Known requirements and
conservative fallback remain charged.

| Policy | Logical tokens saved | Adjacent matching input | Cost saved at 50% | Cost saved at 90% |
| --- | ---: | ---: | ---: | ---: |
| Full history | — | 53.55M | — | — |
| Reader added only when needed, restore in place | 34.52% | 10.49M | −0.84% | −129.91% |
| Fixed reader and guide, restore in place | 34.42% | 18.50M | 10.46% | −76.89% |
| Fixed reader and guide, unchanged archive, tail batch | 28.42% | 25.77M | 10.29% | −55.78% |

Fixing the catalog and guide recovered **8.01M** matching tokens while
adding 53,640 initial input tokens. Freezing the archive recovered
another **7.26M** but the tail duplicated 3,816 originals for cautious
fallback. That cost 3.32M more input tokens than restoring in place.
At 50% coverage these two effects almost cancel.

The `switch` control retains the fixed reader, using full originals
in place whenever no delta remains available for a later repair.
It matches the fixed in-place control on base tasks. On listed tasks
without unexpected reads it saves 26.01% of logical tokens and 0.66%
of modeled cost at 50% coverage. Keeping every historical prefix
unchanged in that group saves 17.86% of tokens and **costs 8.29% more**.

### All eligible stages need late data

The [replay](../tests/longtext/stable_frames.py) selects up to six
originals in descending replacement-cost order. Base stress covers
all 648 stages with remaining deltas. Listed stress covers the 180
eligible stages on list turns only. The series have different exposure.
This study includes small eligible stages as well as large ones.
The prior study used a six-read admission reserve, so its totals
cannot serve as the paired baseline here.

| Stable archive scenario | Base extra requests | Base token saving | Base cost saving at 50% | Listed token saving |
| --- | ---: | ---: | ---: | ---: |
| No late reads | 0 | 28.42% | 10.29% | 17.86% |
| One late original | 648 | −9.93% | −30.19% | 3.59% |
| All late originals in one batch | 648 | −25.83% | −58.53% | −0.91% |
| Same originals one at a time | 3,528 | −234.84% | −262.90% | −76.05% |
| Batch then full restart | 1,296 | −95.19% | −179.86% | −22.39% |

Base full delivery cost 55,369,081 logical tokens. The batch route used
69,595,748 input and 72,528 output tokens. All 18 sessions lost tokens
in that stress test. It uploaded 238,603,234 bytes, including 26,471,232
bytes of repeated repair catalogs, plus 1,553,944 bytes of additional
scripted replies. Aggregate serial uploads were 629,917,562 bytes.
The batch saves a great deal of serial work while still requiring
a second generation.

### Sparse late requests and the paid-test decision

[The sensitivity table](stable-batch/sensitivity.csv) mixes observed
costs with explicit assumptions. Late demand is measured among eligible
stages only. At 10% late demand and a 10% failure
rate within those batches, the weights are 90% normal, 9% successful
batch and 1% batch with restart. These are hypothetical frequencies,
independent of document size. The host never sees them at admission.

| Base workload with those weights | Token saving | Cost saving at 50% | Cost saving at 90% |
| --- | ---: | ---: | ---: |
| Both source styles | 22.30% | 2.20% | −71.03% |
| Named source only | 34.42% | 24.26% | −12.42% |
| Unnamed source only | 10.19% | −19.86% | −129.62% |

With no unexpected reads and 90% prefix coverage, the nine named-source
sessions saved 7.02% of modeled cost in aggregate. The nine unnamed-source
sessions cost 118.57% more. Full fallback at the tail keeps both the
delta and the original in the input.

At 50% coverage with 10% of late batches failing, the base workload
breaks even around **12.71% late demand**. With named sources alone
the threshold is 33.58%. At 90% coverage, named sources only have
room for **3.61%** late demand. Even without late reads the combined
base workload becomes more expensive above 62.93% coverage.

Before spending money, validate the rate of unanticipated reads on
new named-source tasks and measure whether the trusted host can keep
supplements out of subsequent history. A narrowly scoped paid comparison
of prefill and full delivery could then check real cached inputs,
accuracy, latency and cost. The present results do not support a
general paid serial-versus-batch trial.

## What the counters mean

- Logical tokens use `o200k_base` on the local serialization of instructions,
  tools and input. Add the scripted tool arguments and replies, including
  the ordinary final answer, extra calls and failure text. A host-created
  pair is input only. Every HTTP body repeats its catalog, history,
  IDs and current tail. No WebSocket or stored response discount is applied.
- For each pair of adjacent requests in the same stream,
  [match](../tests/longtext/session_frames.py) requires identical model,
  cache key, instructions and tools. It counts the shared leading complete
  items with their setup, less two closing tokens. A restart also changes
  the next comparison. We do not round to provider blocks, assume reuse
  across sessions or infer an actual hit from a shared prefix.
- Both paths receive the same fraction of their **own matching prefix**
  at the discounted price. At coverage `h` between 0 and 1, the fixed
  [prior study](session-state.md) assumptions give
  `(5 × input − 4.5 × h × matching + 30 × output) / 1,000,000` USD.
  This is a sensitivity calculation. No provider reported usage or cost.
- A stricter second control sets the **cached fraction of all input**
  equal within each session pair, capped at the smallest of 90% and
  the two available prefix shares. Under this convention, stable
  history saves **24.22%** of cost on base tasks and **16.33%** on
  listed tasks without late reads. With one late batch wherever
  eligible, it costs **26.60%** and **1.85%** more, respectively.
  [Totals](stable-batch/summary.csv) report this as `equal_saving`.
- Base uploads fall 32.69% without late reads. Long-session `down`
  counts only incremental scripted SSE bodies. Common responses
  cancel. Blocked auxiliary requests did not reach a model. Charging
  the extra 495,600 title tokens to the candidate alone reduces
  normal token savings to 27.53% on base tasks and 16.97% on listed tasks.
- Across both replays, local analysis exchanged 1,759,636,054 bytes
  with helper processes including alternative plans. The largest
  serialized archive was 143,116 bytes. Median dependency planning
  took 2.723 ms. The additional host construction and checks to first
  write took 9.942 ms at the median. The enclosing offline measurement
  including alternatives took 76.016 ms at the median. These timers
  overlap. They exclude real model inference, reasoning tokens,
  network latency, service retries and production storage.

## Recovery and access boundaries

The 2,016 measured stages include 25,272 reversible historical changes,
9,549 originals supplied in advance and 6,651 ordered late originals
checked against their source strings. This includes checks beyond the
listed stress schedule. The in-place controls performed another 43,497
decodes. [Current results](stable-batch/documents.csv) always came from
a fresh tool call. Exact recovery means recovering the **tool output**.
Only 52 of 336 OCR pages matched the normalized source page exactly,
and the first fact matched in 334. A file changing again after the
last read is outside this test.

The [batch probe](stable-batch/batch-grants.csv) delivered all nine valid
batches. It rejected 63 invalid attempts covering foreign tickets,
current or repeated IDs, local and silent issuer revocation, replacement
and disconnection. It also blocked all 36 stale restarts. In
[12 additional dispatch checks](stable-batch/dispatch.csv) no send
completed after revocation. The trusted sender checks the live grant
and writes under the same lock. A deliberately detached authority still
sent **9 of 9** after the real issuer revoked access. Keep sharing
disabled without that live binding. Already delivered data cannot be
withdrawn. The local host makes no claim about a provider's retention,
concurrent external file edits or a native permission hook.

## Reproduce offline

[Ledger](stable-batch/ledger.csv) cells for each policy contain input
tokens, matching tokens, upload bytes and matching tokens if the prior
stage restarted. Extra-step cells contain input, matching, output,
upload and incremental download. Serial cells sum all steps. The
[session rows](stable-batch/trials.csv), [costs](stable-batch/prices.csv)
and [mixtures](stable-batch/sensitivity.csv) can be regenerated without
a key, tokenizer or network from the repository root.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/stable-batch/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.stable_table)
for table in trials summary prices sensitivity; do
  cmp "$work/$table.csv" "docs/stable-batch/$table.csv"
done
```

For fresh data use the [previous capture setup](session-state.md#reproduce-locally)
with OpenCode 2.6.6. Run `tests.longtext.stable_native` from a temporary
directory with the checkout on `PYTHONPATH`. For long sessions, after the
same Fetch and macOS Vision capture and `inline_capture audit`, run
`python3.12 -B -m tests.longtext.stable_frames CASE` once for each of
`web_long`, `json_long` and `json_spaced`, then `tests.longtext.stable_probe`
from the capture root. Concatenate the three `audit/CASE.csv` files in
that order, selecting the published ledger columns. Do not publish raw
traces. IDs, timing and OCR may vary across captures.

## 中文结论

**保留默认关闭，先不花钱做通用验证。** 本地三轮实测，现有插件提前
拿到六页时，比全文省 4.65% 的 token。等到需要时再批量取六页，
比逐页读省 64.27%，但比直接给全文多用 33.17%。

长会话回放把固定工具目录、已完成历史前缀和一次性补齐放在一起。
普通任务没有意外补读时，逻辑 token 省 28.42%。若双方各有一半
可匹配前缀命中，估算费用省 10.29%。若各有九成命中，全文能复用的
内容更多，组合方案反而贵 55.78%。若强制让双方所有输入的缓存占比
相同，无意外补读时省 24.22%，每个可补读阶段都批量补读时贵 26.60%。

最有希望的是来源明确、能提前确定字段、很少追加请求的任务。在九成
前缀命中、补读中一成需要重来的假设下，这组任务在可补读阶段的补读率需低于约
3.61% 才划算。下一步先免费用独立任务测这个比例和权限绑定。实验只验证
工具原文恢复和本地发送边界，未测模型准确率、真实缓存、账单或端到端耗时。

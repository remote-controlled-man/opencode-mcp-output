# Can the host repair a missing original before dispatch?

[Research index](research.md) · [Previous study](local-history.md) · [中文结论](#中文结论)

**Keep sharing off by default.** With one late request for a historical
result per stage, reserving the most expensive possible repair saved
**15.99%** on ordinary sessions. All 36 scenario replays finished at or
above break-even. A second distinct request broke that assumption and
15 sessions lost tokens. If an authorized consumer names the right call
before dispatch, the host can fill that slot in the first packet. The
experiment supplies this signal for an upper bound. OpenCode did not
predict it.

## What ran

Three rounds used OpenCode Direct 2.6.6, Fetch on changing loopback HTML,
and Vision OCR on two layouts of each synthetic document. The topics
were museum loans, swimming lessons and rail work. The 18 separate
CLI sessions covered explicit and implicit sources, with 28 questions
per session and a request before and after tool use. Each question ran
the tool. The output-field contract changed six times. The legacy
controller ran on loopback. There was no model or provider cache.

For each of the nine named-source sessions we also replayed hidden
historical demand before and after tool execution as two separate
scenarios. Those 18 replays reuse the same inputs and declarations.
All new policies ran on the **captured frames**, not in the installed
plugin. Each of the 36 scenarios has equal weight. None of these
frequencies estimates customer traffic. The assistant and reader are
scripted. The study cannot measure answer quality, billed usage or
model completion time.

## How to read the comparison

The [host fixture](../tests/longtext/inline.mjs) retains a guarded full
view for this frame. Its repair method accepts a call ID, never replacement
text. Only an earlier changed, trusted, granted call may be expanded.
The live result is never replaced. A local lookup adds the original to the
outgoing packet. A late lookup pays again for the entire repaired packet,
including all other history. The tool is not rerun to recover an old value.

The [replay](../tests/longtext/inline_table.py) checks source, arguments,
field state, confidence and the local declaration **before** reading the
demand schedule. Most policies use the previous 5× initial allowance,
capped at 54,613, then rely on earned savings after a paid miss.
The reserve policy never borrows. For eligible stages it requires

```text
earned balance + full input − compact input ≥ largest one-slot repair + 33
```

Each repair price is capped at the full input by allowing full fallback.
The margin covers a selector of at most 32 tokens and a one-token reply.
A zero starting balance therefore remains nonnegative under this
**one-selector contract**, even if one stage spends prior savings.
An unbounded reader has no such guarantee.

| Policy | Normal net | Net over 36 | Losing sessions | Worst session |
|---|---:|---:|---:|---:|
| Previous local 5× | 1,188,047 | 1,340,204 | 4 | −44,473 |
| Mixed OCR, full resend | 9,620,890 | 11,110,466 | 9 | −50,325 |
| Correct ID known locally | 9,620,890 | 22,784,993 | 0 | 0 |
| Always fill first changed slot, right ID | 9,104,955 | 21,792,985 | 0 | 0 |
| Same guess, different ID needed | 9,104,955 | 10,432,371 | 10 | −54,076 |
| Late one-slot resend, 5× | 9,620,890 | 14,625,932 | 4 | −6,344 |
| **Late one-slot resend, reserve** | **8,857,902** | **17,477,622** | **0** | **0** |
| Second distinct demand, 5× | 9,620,890 | 10,225,775 | 15 | −104,401 |
| Second distinct demand, reserve | 8,857,902 | 9,166,854 | 15 | −104,401 |

A correct early signal expanded 103 inputs by 223,602 tokens without
another send. Always including the first changed result spent 1,145,664
tokens across 543 expansions. That guess matches the original scripted
selector by construction. The wrong-ID control instead requires the second
changed result and falls back to full. Two late demands pay for the compact
request, one repair, then full fallback with both selectors and replies.

### Accounting and local work

- The normal baseline cost 55,396,789 token equivalents. Mixed OCR with
  5× saved 17.37%. The reserve retained 92.07% of that reduction.
  Web savings fell from 14.52% to 6.16%. The two OCR layouts changed
  from 17.40% to 18.46% and from 18.48% to 16.49% respectively.
- Across all scenarios the reserve saved 21,024,626 gross. Its 82 retries
  cost 3,547,004 including 820 selector tokens and 82 replies. The final
  total was 93,317,843 versus 110,795,465 (15.77%). Four individual stages
  lost tokens. Charging all rejected local title inputs solely to the reserve
  subtracts another 992,544, leaving 14.88% overall and three losing
  sessions. Those requests were never sent to a model.
- [Pricing](../tests/longtext/inline_capture.py) uses o200k_base on sorted
  JSON containing instructions, tools and input, plus scripted outputs.
  It counts repeated prompts, patches, ordering, checksums and decoding
  instructions. Across 324 marked frames all 6,372 single-slot quotes
  matched whole-packet counts before capping. This shortcut assumes an
  unchanged guide and a fixed result shape. For other shapes use full
  pricing, including when the final delta guide disappears. The benchmark
  keeps the whole-frame check enabled and times both methods separately.
  In the paired run median enumeration time was 189.81 ms with
  whole frames versus 23.36 ms with just the changed items. Separate
  medians for folding, pricing the first compact frame and copying one
  slot were 6.31, 10.79 and 0.004 ms. These are local component timings
  under concurrent load. File I/O, IPC and the MCP process are outside
  those timers. No monetary value is assigned to local CPU.
- Two additional OCR attempts stopped when the Vision tool catalog was
  absent at questions 11 and 3. Their recorded inputs and scripted
  outputs account for 863,877 token equivalents, plus 11,784 known
  title inputs. Both terminal calls are estimated from the fixture.
  Missing title records are unknown. The complete replacement session
  ran at lower concurrency. [Partial runs](inline/extras.csv) and independent permission
  probes are kept outside both arms.

## Integrity, freshness and access

The [encoder](../tests/longtext/fold.mjs) can name exact earlier OCR rows
by index and emit new text literally. It rebuilds line count, joined
text, coordinates and key order. A candidate must reconstruct the exact
serialized result with its digest. Unsupported changes stay full.
The [independent decoder](../tests/longtext/delta_check.py) verified
12,636 patches and another 11,700 surviving patches after one-slot
restoration. These count occurrences in repeated histories.
Of 8,424 OCR patches, 8,336 included a row map as well as coordinates.

The [live version checks](inline/decode.csv) covered 168 changing web results and 336 OCR
results on shifted pages with fixed printed edition 713. All current
outputs stayed intact. The field checks covered 306 requirements.
Only 52/336 [OCR transcriptions](inline/documents.csv) matched the printed page after whitespace
normalization, though 334/336 matched the first fact. Lossless transport
preserves OCR errors too.

An independent loopback receiver tested 18 compact or repaired inputs.
With the same authority held through the write, 18/18 clean packets
arrived and 0/90 arrived under silent revocation, missing or mismatched
authority, disconnection or replacement. **A detached stale authority
still delivered 18/18.** Separate file tests covered 27 questions and
12 blocked restores. Another 12 live dispatch probes delivered nothing
after revocation. These controls use a test authority. Production requires
a trusted binding to the actual permission source, a stable frame and
an unambiguous host-owned marker. Without those, disable sharing.

## Recompute offline

From the repository root, use Python 3.12 and the standard library.
The [ledger](inline/ledger.csv) contains the original 1,008 stage rows.
The [summary](inline/summary.csv) and [trials](inline/trials.csv)
include all nine policies. The [receiver results](inline/delivery.csv)
require new loopback captures to regenerate.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/inline/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.inline_table)
for table in summary trials; do
  cmp "$work/$table.csv" "docs/inline/$table.csv"
done
```

## 中文结论

**保持默认关闭。** 发送前若有可信的原文请求，宿主能直接补齐指定记录。
这个条件由脚本提供。发送后再发现缺失，仍须重发整包。按单条最坏成本预留时，
正常组净省 15.99%，保留了 5 倍额度方案正常净收益的 92.07%。
36 个情景会话均未亏损，但仍有 4 个阶段动用了先前的节省。
若继续要求第二条原文，15 个会话亏损。提前猜错目标也会让 10 个会话亏损。

OCR 文字和坐标同时变化时，未变行按索引复用，变化行保存新原文。
补齐前后共 24,336 次差异解码均与工具返回值逐字节一致。
这不能修复 OCR 自身的识别错误。绑定同一权威权限源的撤权测试通过，
误绑旧权限副本时 18 次仍全部误送。本轮只做本机采集和回放，
未测付费模型的答案准确率、缓存、账单或实际完成时间。

# Can the host send just the next missing original?

[Research index](research.md) · [Dependency study](dependencies.md) · [中文结论](#中文结论)

**Keep this off by default.** A receiver that retains one stage and only
charges for additions can make six sequential repairs without a losing
stage in these fixtures. If it processes the full prefix every time,
the same bytes cost far more tokens. A local copy alone cannot establish
how the receiver will account for history.

## What changed

The [local host](../tests/longtext/continuation.py) freezes the authorized
input for a single before-tool or after-tool request. It opens a fresh
window with the [previous planner's](dependencies.md) reversible packet,
including any known dependencies. The receiver keeps that packet. If
it later needs a historical original, the host sends one call ID and
its original text, bound to this window and step. The receiver verifies
the digest in the original delta. It retains the added text beside the
packet and never treats a historical answer as the current result.

```text
Host holding authorized originals                 Scripted receiver
    ───── first packet + window ID ──────────────► retain this stage
    ◄──── acknowledgement, then request B ───────
    ───── B only ────────────────────────────────► verify B, acknowledge
    ◄──── request C ─────────────────────────────
    ───── C only ────────────────────────────────► verify C, acknowledge
    ───── close before the next stage ────────────
```

The ID correlates requests. The trusted grant owner controls access and
holds the binding through each write. Only remaining historical deltas
are eligible. A stale ID, wrong step, duplicate, untrusted binding or
revocation cannot request an original. An interrupted write stops further
additions. Only the host can authorize a single full restart of the same
frozen stage. The experiment uses the reserved delta format of these
fixtures. It adds no production plugin option or provider integration.

## Three local rounds

OpenCode Direct 2.6.6 ran Fetch on changing HTML and Vision OCR on two
shifted page layouts. Three topics × three layouts × two source styles
gave 18 sessions of 28 questions. Each of the 504 real tool calls produced
a before and after frame. The [driver](../tests/longtext/continuation_frames.py)
paired every frame with a second series containing explicit historical
lists, including their repeated cost in later prompts. Both series use
the same captures and scripted tool calls and answers.

Each column below covers 18 sessions. Base stress asks for extra originals
at **every** shared stage. Listed stress asks only on the explicit list
turns, simulating an incomplete choice. The stress columns therefore have
different exposure. Positive numbers mean fewer estimated tokens than
sending the authorized full input once per stage.

| Policy or repair depth | Base | With explicit lists |
| --- | ---: | ---: |
| Old resend control, no misses | 20.89% | 13.98% |
| New policy, no misses | **31.25%** | **23.28%** |
| Two sequential additions | 26.07% | 21.88% |
| Three | 23.49% | 21.18% |
| Four | 20.90% | 20.49% |
| Five | 18.31% | 19.79% |
| Six | **15.73%** | **19.09%** |
| Old control under six-record demand | −3.18% | −2.24% |

The new policy uses no credit from other stages. At six, base sessions
spent 46,662,564 versus 55,372,537. Savings by round were 15.06%, 15.83%
and 16.21%. Fetch saved 15.04%, narrow OCR 15.96% and wide OCR 15.68%.
With lists, 44,830,390 of 55,409,269 were used. Each series had zero
losing stages or sessions through six. The old control lost in 16 and 13
sessions respectively. It sends a cumulative repair after the first and
second notices, then the full input on the third. That ends demand.

### How much is smaller transport worth?

Holding the **same old admission decisions** fixed under six-record
stress isolates the protocol change. The old control spent its credit
quickly, so the comparison covers just 16 and 24 stages needing repairs.
It establishes the transport effect separately from wider admission.

| Repair traffic only | Base | Lists |
| --- | ---: | ---: |
| Cumulative resends, bytes | 8,317,428 | 16,816,676 |
| Incremental exchanges, bytes | 1,115,515 | 1,949,440 |
| Reduction | 86.59% | 88.41% |
| Net session savings with matched admission | 0.56% | 5.70% |

Counting first requests and allowing the new policy to choose stages,
total request and repair traffic fell 20.94% and 21.87% versus the old
control under that stress. These are serialized UTF-8 payload estimates
in both directions. They exclude common scripted outputs, socket framing
and transport headers. A separate [socket probe](continuation/channel.csv)
records actual outbound bytes with newline framing.

### Where the gain disappears

| Stress variant | Base | Lists |
| --- | ---: | ---: |
| Reprocess each retained prefix in full | −189.84% | −47.70% |
| Reserve and charge 10% of each prefix | 1.13% | 2.19% |
| Always lose state before the second repair | −30.42% | 5.24% |
| Need a seventh original | −43.35% | 1.76% |
| Require a full fallback reserve from the start | 0% | 0% |

Reprocessing leaves the wire bytes unchanged. Under full reprocessing
all 18 sessions in each series lost tokens. The 10% sensitivity is a
hypothetical unit cost, rounded up per replayed prefix. The guard admits
only 125 base stages and 25 listed stages, none of the latter on a list
turn. Without misses, this guard saves 12.08% and 2.19%. Reserving full
prefix reprocessing blocks every stage.

A seventh request causes a full restart. All 18 base sessions and six
listed sessions lost tokens despite the positive listed aggregate.
An additional hidden-demand comparison reuses the nine named sessions
twice, placing omissions before or after tool execution. Six incremental
repairs at each omission saved 36.79% and 27.41%. Reprocessing the same
prefixes changed those results to −13.70% and −7.56%.

## Cost and verification

The [offline replay](../tests/longtext/continuation_table.py) uses
`o200k_base`. Each stage compares the entire first input plus the six
costliest distinct additional exchanges still possible with the full
input. If fewer remain it reserves all of them. The descending order
also maximizes repeated prefix cost. Demand is revealed only after
admission. The stress order follows the previous study's largest
replacement costs for a matched comparison.

- The first input counts repeated history, tools, instructions, known
  originals, a 29-token guide and 36 tokens for the opening envelope
  and acknowledgement. The envelope conservatively counts a null placeholder.
  Scripted tool calls and final output count on both sides.
- Each exchange counts the complete serialized record including its ID,
  sequence and text, plus 46 tokens for the request, acknowledgement
  and one-token reply. A restart adds a failed notice, restart control,
  reply and the entire authorized input. A rejected stage costs full input.
- In base stress, 464 stages took 2,784 additions costing 8,591,498,
  including 128,064 control and reply tokens. The first inputs already
  include 30,160 guide and opening tokens. In listed stress, 125 stages
  took 750 additions costing 2,319,170. Across the listed sessions,
  375 early originals added 810,464 tokens to initial requests.
- In the full replay sensitivity, the retained prefix includes earlier
  replies and controls. Base stress would add 113,827,737 tokens.
  Charging every locally blocked title attempt only to the new strategy
  adds 495,600 per series, leaving 14.83% and 18.20% at six.
- The ledger records local timing and audit traffic separately.
  Median planning took 2.66 ms. On frames with deltas the median
  continuation audit took 25.09 ms, including quotes, verification
  and an additional test restart. The planner harness exchanged
  963,878,099 local bytes including alternatives. These audit costs
  are separate from application payloads.
  No generative model ran. Scripted continuation cannot measure actual
  billing, cache hits, generation latency or answer accuracy.

The independent decoder checked 43,365 delta occurrences in candidate
and cumulative control packets. The continuation reader verified 6,645
originals, including candidates skipped by admission. The latest outputs
were unchanged and 306 field requirements passed. Only 52/336 OCR
results matched the printed page after whitespace normalization.
Lossless transport preserves recognition errors. Freshness here concerns
the last executed tool call. It cannot detect an edit after the call.

The [stream probe](../tests/longtext/continuation_probe.py) used nine
post-tool frames on local socket pairs. Clean peers verified all 54
additions. Nine lost peers recovered the exact full input. A foreign
notice, grant replacement, disconnection or revocation after the first
addition stopped all 36 second writes. A deliberately detached authority
still allowed **45 stale additions**. The real permission source must
remain bound throughout each write, including any restart.

## Recompute from the published ledger

[Prices](continuation/ledger.csv) · [Session results](continuation/trials.csv) · [Summary](continuation/summary.csv) · [Source documents](continuation/documents.csv) · [Capture checks](continuation/decode.csv) · [Stream checks](continuation/channel.csv)

From the repository root with Python 3.12, use the standard library.
This recomputes the arithmetic. Raw prompts, window IDs and tickets
are excluded from the release.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/continuation/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.continuation_table)
for name in trials summary; do
  cmp "$work/$name.csv" "docs/continuation/$name.csv"
done
```

The main policy is `stage`. Compare `resend` with `matched` to hold
admission fixed, or `stage` with `stage_reread` to hold transport fixed.
`append` may spend earlier savings. It lost on 27 individual listed
stages under six-record stress. `stage` removed those losses.

## 中文结论

**接收端能保留上下文、只计新增内容且每阶段最多补六条时，可以消除本组
连续补读的负收益。暂不建议默认开启。** 宿主使用当次已经获准的原文，
每次只传新增记录。每个请求单独预留最贵六条的成本，不能动用此前的节省。

三轮实采共 504 次工具调用。无需补读时普通组净省 31.25%，点名历史组
净省 23.28%。普通组所有共享请求都补六条时仍省 15.73%。点名组只在指定
历史的任务上追加六条，省 19.09%。两组都没有单次或整会话亏损。控制准入
决策不变，单看补读流量，两组减少 86.59% 和 88.41%。

若每次都重新计算完整前缀，同样的传输量下，普通压力组多耗 189.84%。
第二次补读前总是丢失状态，多耗 30.42%。要求第七条触发全文回退，多耗
43.35%。一开始就为全文重发预留，收益归零。原文恢复和当前工具结果校验
通过，外部撤权后仍用旧权限副本会泄露数据。以上是本地协议实验，未验证
真实模型计费、答案质量或服务端的上下文复用能力，插件默认行为保持不变。

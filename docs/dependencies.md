# Can the host collect historical dependencies before sending?

[Research index](research.md) · [Batch study](batch-restore.md) · [中文结论](#中文结论)

**Keep this experimental and off by default.** On the same 18 ordinary
sessions the host saved **21.23%**. With frequent explicit record lists
it saved **14.38%**. One complete late request for at most two more
records per stage kept every session balance nonnegative. Split requests
still increased token use in some sessions. Requiring enough credit
for an additional full resend prevented any sharing.

## What the host can know

The [planner](../tests/longtext/dependency.mjs) sees ordered user turns,
a host-scoped trust set and one authorized tool binding. It accepts a
limited set of English and Chinese current-field and formatting requests.
A named source must agree with the grant and calls. Without a name, the
host waits for the current call and checks its exact tool and arguments,
including the URL or OCR path and language. Every completed turn in this
fixture has one result. Record numbers start at one and exclude the live result.

For example, after 11 completed turns, `Include records 2, 11 and the previous 2.`
adds records 2, 10 and 11 once. The corresponding Chinese suffix is
`另附第2、11条和最近2条原文。` An active site or units rule also requires
record 1, which is already plain. Versioned `fields@N` changes take effect
in the current post-tool packet after validation. Cancellation removes
only the field rule. The host merges the selected slots into one packet,
retains every other reversible delta and leaves the current output intact.

Unknown tasks, ambiguous sources, missing turns, unsupported aliases and
more than six substitutions keep the authorized full input. A denied
tool, wrong binding or untrusted result blocks delivery. No task text
grants access. The caller must still check the actual authority at write
time. This is a test harness. There is no new plugin setting.

## Local evaluation

Three rounds of OpenCode Direct 2.6.6 called Fetch on changing loopback
HTML and Vision OCR on two layouts of shifted synthetic pages. Each
round used one topic, two source styles and three document layouts.
18 sessions × 28 turns yielded 504 live results and 1,008 before/after
frames. The [driver](../tests/longtext/dependency_frames.py) replayed
each frame twice. The second series rewrites the current **and earlier**
user prompts, keeping tool calls and scripted answers fixed. It requests
overlapping records on turns 8, 12, one and two after cancellation, 21,
24 and 26, then seven substitutions and an ambiguous reference. Duplicate
turn numbers count once. This adds 36,732 tokens to its full baseline.

Each series also pairs the nine named sessions with hidden needs before
or after the call. The resulting 36 scenarios reuse the same 18 captures.
Only the auditor sees the hidden schedule. It requests the most expensive
remaining slots after admission. This deliberately stresses the bound.
The planner never receives a history-demand label. No model or billing
service ran. Answer quality, natural-language coverage, provider cache hits,
real latency and fees remain unmeasured.

| Ordinary sessions | Base | With explicit lists |
| --- | ---: | ---: |
| Full input plus scripted output | 55,372,375 | 55,409,107 |
| Old declaration windows, same capture | 14.47% | — |
| Keep full input whenever a slot must be expanded | 21.23% | 8.56% |
| Merge dependencies, hold all current field edits | 17.96% | 10.89% |
| **Merge and validate current edits** | **21.23%** | **14.38%** |
| Tokens used | 43,615,800 | 47,443,121 |
| Net saved | 11,756,575 | 7,965,986 |
| Sessions positive / even / losing | 16 / 2 / 0 | 14 / 4 / 0 |
| Web / OCR narrow / OCR wide | 6.55% / 25.06% / 21.78% | 2.72% / 17.50% / 14.69% |
| By round | 18.40% / 20.73% / 24.11% | 12.96% / 12.50% / 17.32% |

The old windows restrict admission to the fixture's prior local declaration.
The base tasks require only the plain first record when fields are active.
Their improvement comes from more eligible stages. On the listed series,
prefilling contributed 5.82 percentage points over keeping those frames
full. The host resolved 180 candidate lists. Its budget admitted 64 of
them, restoring 192 slots for 525,990 tokens already included in the
total. All 36 ambiguous final frames and 36 over-limit frames stayed full.
The post-tool field check was added after seeing the first comparison.
These are paired development results on templates, with no held-out users.

## What happens after a mistake?

| Late demand | Base, net and losing sessions | Lists, net and losing sessions |
| --- | ---: | ---: |
| One list of two | 21.90% · 0/36 | 15.26% · 0/36 |
| First one, then the other | 16.72% · 5/36 | 12.13% · 4/36 |
| Both, then a third with full fallback | 13.45% · 9/36 | 11.16% · 5/36 |
| Reserve for an extra full fallback | 0% · 0/36 | 0% · 0/36 |

The one-list result protects cumulative balances. It still lost tokens on
5 individual stages in the base series and 21 with lists. In the latter,
first-packet savings of 18,679,545 paid for 33 resends costing 1,773,411
including 594 control tokens and 33 replies. A third ID triggered 22 full
fallbacks in the overflow comparison.

Two additional stresses use the original 18 sessions each. When every
admitted explicit list omits other required originals, one late pair costs
3,786,304 tokens across 64 resends, leaving **7.54%**. Splitting it leaves
0.89% with six losses. A further record gives **−0.89%** and 14 losses.
When every shared base frame is wrong, the same three patterns yield
2.52%, −1.02% and −2.09%. The worst session lost 111,844 tokens.
Matching visible constraints cannot certify that future demand is complete.

## Accounting and safety

The [replay](../tests/longtext/dependency_table.py) starts each session
with zero credit. For a smaller first packet, it requires earned credit
plus this reduction to cover the larger of the possible one- or two-slot
retries, plus 64 control tokens and one reply. The two-slot price is
capped by full input. A separate insured policy adds full input plus 33.
The driver retokenizes the actual largest one- and two-slot packets,
including prior prefills. Exhausting the links drops both guides. Per-slot
increases are positive in these fixtures. A split sends the cumulative
repair. Rejected stages cost the entire authorized input.

The o200k_base estimate counts instructions, tool definitions, repeated
input, calls and scripted output. Each compact request includes a 25-token
batch instruction. Controls cost 11 or 18 tokens and each retry adds one
reply token. There are no remote title requests. Charging all blocked
title attempts only to the new strategy would add 495,600 per ordinary
series, reducing savings to 20.34% and 13.48%. The simulated notices stay
local to the stage. A provider that persists retries could cost more.

The independent decoder verified 43,497 delta occurrences across candidate
and retry packets byte for byte. Live outputs stayed unchanged. Capture
checks covered 306 field requirements. Only 52/336 OCR outputs matched
the printed page after whitespace normalization. The study preserves
recognition errors too. It makes no claim of OCR accuracy. The audit exchanged 962,806,418 local bytes, including timers and
unselected packets. Median planning took 2.48 ms per frame. The median
initial pricing and slot ranking time was 27.02 ms on frames with links.
These timers exclude I/O, tool execution and whole-packet retry checks.
A second run reproduced every cost and all 1,296 trial rows. Local timing
values and their serialized sizes varied.

Nine post-tool prefill candidates were also tested against a loopback
receiver. All nine clean sends arrived. Missing, mismatched, replaced,
disconnected or silently revoked authority delivered 0/45. When the
issuer was deliberately detached from the actual permission source,
**9/9 stale sends arrived**. The binding in this fixture cannot prove
that a production host owns the real grant source. Separate file probes
covered 27 questions and 12 denied restores. Twelve dispatch probes
delivered nothing after revocation.

## Recompute offline

[Ledger](dependencies/ledger.csv) · [Trials](dependencies/trials.csv) · [Summary](dependencies/summary.csv) · [Capture checks](dependencies/decode.csv) · [Documents](dependencies/documents.csv) · [Delivery](dependencies/delivery.csv) · [Dispatch](dependencies/dispatch.csv) · [Races](dependencies/races.csv)

Run from the repository root with Python 3.12 and its standard library.
This checks retry ceilings and arithmetic from published token counts. Raw captures are
excluded. Fresh collection requires the macOS tool fixtures and a local endpoint.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/dependencies/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.dependency_table)
for name in trials summary; do
  cmp "$work/$name.csv" "docs/dependencies/$name.csv"
done
```

## 中文结论

**继续默认关闭。** 三轮实采覆盖 18 个会话、504 次真实工具调用。
按同一批输入比较，旧版声明窗口净省 14.47%，从任务和工具实参自动汇集依赖后
普通组净省 **21.23%**。频繁指定历史记录的回放组净省 **14.38%**，
其中网页只省 2.72%，两组 OCR 分别省 17.50% 和 14.69%。如果每次点名历史都直接
回退全文，只能省 8.56%。当前轮字段指令在工具返回后校验版本，取消字段约定
不会取消另外点名的原文。指代不清、来源不明、超出上限都保留获准的全文。

普通组和点名组各增加 18 个隐藏需求情景。每阶段最多一次报齐两条遗漏时，
两组各 36 个情景都没有会话净亏损。分两次补读仍有 5 和 4 个情景亏损。
补完两条再要第三条，分别有 9 和 5 个亏损。每份已补齐的清单都另有遗漏且
追加第三条时，点名组总体多耗 0.89%。从第一包就为再次回退全文预留，节省归零。

所有数字都已计入实际选中包的说明、历史、补齐、控制消息、重发和回退。
若只向新方案额外计入被本地拦截的标题请求，点名组还省 13.48%。
原文逐字节恢复通过，当前工具结果未被历史替代。绑定测试权限源时应拦截的
45 次发送均被拦截。故意脱离真实权限源时，撤权后 9 次仍全部送达。
这是本地脚本回放，未测模型答案准确率、真实账单或服务端缓存，未修改插件默认行为。

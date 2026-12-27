# Can we bound the cost of trusting a wrong declaration?

[Research index](research.md) · [Earlier study](independent.md) · [中文结论](#中文结论)

**Keep sharing off by default.** A smaller allowance cut the worst session
loss from 111,061 to 27,761 token equivalents. It also doubled the number
of losing sessions and gave up most of the normal savings. An external
permission change invisible to the sender still allowed a stale write.

## What changed

Only the disposable OpenCode harness changes. As in the earlier study,
clearing output fields does not remove a need for evidence. A declaration
applies to one question. In this experiment we used sparse declarations,
only after clearing fields and before reinstating them.

- [Admission](../tests/longtext/split.mjs) fixes B at the first unmarked
  full input plus 33, per authorized history. The allowance is the smaller
  of 3B and 32,768. A stage must cover the marked full input plus 33
  (at most 32 for a restore instruction and one for its reply), minus
  immediate savings, plus the repeated marker cost of the primary input.
- The second stage cannot borrow if the first shared. After any paid
  restore, further risks require earned savings. Earlier deficits reduce
  the allowance. An unearned first attempt cannot put the balance below
  the negative allowance at settlement. This does **not** cap subsequent
  marker costs or the size of restores funded by earlier savings.
- [Dispatch](../tests/longtext/delivery.py) pins the issuer before issuing
  a lease. The sender checks the binding, live grant, ticket and exact
  tool/argument pairs under locks held through the socket write. A missing,
  replaced, busy or revoked source stops delivery, including full text and
  retries. The host must supply the genuine authority. The sender cannot
  identify a plausible stale copy on its own.

## Same requests, different budgets

Three rounds covered synthetic HTML via Fetch and shifted images via Vision
OCR, with OpenCode Direct 2.6.6 and loopback responses. Each scenario has
six 28-question sessions. Both wrong-declaration groups use the same visible
tasks as the named group. The script reveals demand only after the choice.
The first clear is on question 13, 16 or 19. Fields return on 23 and clear
again on 25. Early hidden demand runs after the first clear through 20,
late demand for 1, 2 or 3 questions after that clear. Both recur on 26–28.

| Net saving / 净节省率 | Previous replay / 旧版回放 | 3B measured / 实测 | 5B replay / 回放 |
| --- | ---: | ---: | ---: |
| Named / 点名 | 20.32% | 8.05% | 19.66% |
| Unnamed / 未点名 | 10.12% | 4.18% | 10.12% |
| Unmarked, needs history / 未声明且有依赖 | 0.00% | 0.00% | 0.00% |
| Unmarked, no need / 未声明且无依赖 | 0.00% | 0.00% | 0.00% |
| Wrong, before tool / 错误声明，调用前依赖 | −2.77% | −0.54% | −1.11% |
| Wrong, after tool / 错误声明，执行后依赖 | 4.94% | 4.03% | 7.15% |
| **Normal / 正常两组** | 15.22% | 6.11% | 14.89% |
| **All 1,008 questions / 全部** | 5.43% | 2.62% | 5.97% |
| **Losing sessions / 亏损会话** | 6/36 | 12/36 | 6/36 |
| **Worst net tokens / 最差净额** | −111,061 | −27,761 | −43,517 |

Previous uses the [earlier controller](../tests/longtext/independent_table.py)
on these same sparse prompts. The 5B replay raises both the multiplier and
the ceiling (to 54,613). It retained 97.81% of previous normal net savings,
versus 40.17% for 3B. Normal web savings fell from 9.97% to 9.43% at 3B.
Normal OCR savings fell from 16.86% to 5.08%. In rounds 2 and 3, too little
allowance prevented even a first OCR attempt. Four normal sessions paid
only for markers and lost 504 or 240 tokens each.

We priced complete requests and scripted outputs with `o200k_base`.
The baseline sends every authorized original without the new markers.
The measured policy used 77,565,960 against 79,653,185 token equivalents.
Gross reductions of 2,638,817 paid for 12,672 primary marker tokens and
14 restores costing 538,920, including repeated text, controls and replies.
All fallbacks are already in those totals. No model ran. These totals
cannot measure answer quality, provider caching, billing or model latency.

The worst unfunded first miss cost 26,925. One first miss funded by savings cost 45,015
but left a positive balance of 451,721. In 864 overlapping stress cases
adding early, late or both needs to marked normal tasks, losing sessions
rose from 177 to 430 while the worst loss fell from 90,442 to 30,450.
These are recomputed whole sessions, not independent samples. With no
allowance but the markers still present, 24/36 measured traces would lose
tokens. Sending unmarked authorized originals is the break-even control.

## Checks and limits

- 3,349 changed outputs decoded byte for byte across the main run and 27
  separate file-permission questions. Checks covered page updates, 84
  distinct OCR layouts across rounds, 612 field requirements and 12
  blocked restores. A script checked availability, not model answers.
- [Delivery probes](ceiling/delivery.csv) repeated 18 recorded bodies
  (4 shared, 10 full, 4 restored) over fresh local sockets. All 18 clean
  writes arrived. Missing, mismatched, disconnected, replaced or silently
  revoked authority delivered 0/90. **All 18 arrived** when a separate
  external grant changed while the trusted binding stayed stale.
- [Live probes](ceiling/dispatch.csv) stopped 12/12 primary or retry writes
  after revocation. Already started writes cannot be recalled. Permission
  probes and 2,016 rejected auxiliary requests are outside the main totals.
  Assigning their 992,992 title input tokens to this policy alone as a
  sensitivity check would leave 1.37% net savings.

## Recompute offline

Run at the repository root with Python 3.12. The [ledger](ceiling/ledger.csv)
and [exporter](../tests/longtext/ceiling_table.py) reproduce accounting
without network access. The ledger includes 27 separate authorization rows.
Its `full` includes markers. Subtract `bare1` and `bare2` to obtain the
baseline used in the summary. Replaying the ledger does not repeat live
writes or decode raw requests.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/ceiling/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.ceiling_table)
cat "$work/summary.csv"
```

## 中文结论

**继续默认关闭。** 本地 1,008 问净省 2.62%，正常组净省 6.11%。
限额缩小了最坏亏损，但错误声明让工具调用前就需要原文的 6 个会话全部亏损。
放宽到 5 倍的回放能保留正常组原有净收益的 97.81%，最差仍多耗 43,517 token。
只要声明还留在历史里，回退全文也会产生额外开销。

实验发送方在同一把授权锁内检查并写出，来源无法核验时连全文也不发送。
若宿主误把脱离真实权限的副本当作权威，18 次外部静默撤权全部失效。
研究代码只在隔离测试环境中启用，未修改安装版插件，未调用付费模型。

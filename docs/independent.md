# Does clearing output fields make a task independent of history?

[Research index](research.md) · [Earlier trial](recovery.md) · [中文结论](#中文结论)

**Keep this off by default.** Declaring that an answer no longer needs a
column says little about which evidence the task still needs. The distinction
prevented unwanted restores when the user said nothing. A mistaken declaration
still cost an entire session more than sending authorized full text.

## Two decisions

In the [local harness](../tests/longtext/fields.mjs), `fields@2 = -` clears
revision 1 from the next question onward. A separate line at the start of
the current user message can declare `history=none` or `history=required`.
It expires after that question. Omitting it keeps full authorized text.
These controls exist only in the experiment.

```mermaid
flowchart TD
  A{Active fields or uncertain history?} -->|Yes| F[Full authorized text]
  A -->|No| B{Current question explicitly independent?}
  B -->|Missing or no| F
  B -->|Yes| C{Source, task and budget checks pass?}
  C -->|No| F
  C -->|Yes| D[Reversible sharing]
  F --> E{Live permission at write}
  D --> E
  E -->|Granted| S[Send]
  E -->|Denied or unavailable| X[Abort]
```

A declaration has to match the host and request. Earlier instructions, tool
arguments and the named-source gate for early sharing remain in force.
Restoring full text requires a new permission check. The flow assumes the
sender can observe the authoritative grant.

## Results

Three rounds of OpenCode Direct 2.6.6 used local synthetic pages and images
with Fetch and Vision OCR. Each cell covers six 28-question sessions.
The main run used a per-question declaration except on field changes and
in the two unmarked groups after clearing. A replay removed all task
declarations for the previous policy. A second replay kept only declarations
after a clear, until the list changed again. Both recomputed budgets in order.

| Scenario / 场景 | Previous / 旧策略 | Per question / 逐问实测 | After clear / 精简回放 |
| --- | ---: | ---: | ---: |
| Named source / 点名 | 19.38% | 19.26% | 19.23% |
| Unnamed source / 未点名 | 10.09% | 9.97% | 10.00% |
| Unmarked, hidden need / 未声明且有依赖 | 5.00% | 0.03% | 0.00% |
| Unmarked, no need / 未声明且无依赖 | 20.39% | 0.03% | 0.00% |
| Incorrect declaration / 声明错误 | 4.97% | 4.85% | 4.91% |
| **All 840 questions / 全部** | **11.96%** | **6.83%** | **6.83%** |
| **Losing sessions / 亏损会话** | **2/30** | **7/30** | **1/30** |

Net savings are weighted by the cost of sending every authorized original
without the new markers. We re-tokenized each representation using
`o200k_base`. The main run used 61,842,536 versus 66,374,331 token equivalents,
including 69,744 marker tokens on primary requests and 543,531 tokens for 11
restores including their own markers, controls and replies. History, field
changes, tools, fallbacks and scripted output count. Blocked title traffic
and permission probes are separate. No paid models ran. A script determined
when to request restoration. This cannot establish answer accuracy or bills.

The two normal groups recovered immediately after 24/24 clears. Limited
declarations kept 99.23% of their previous net savings. Without declarations,
a task that could have shared may miss all its savings. False declarations
can be worse. In 864 overlapping stress windows with hidden needs added to
marked tasks, the limited policy lost on 179 windows, at worst 99,266 tokens.
These scenarios are challenge cases with no assumed production frequency.

### Additional observations

- [Six new third-round sessions](independent/spot-ledger.csv) tested limited
  declarations directly. Both unmarked sessions with hidden needs broke even.
  The incorrectly marked web session lost 9,350 tokens. The corresponding OCR
  session saved 13,220. Document paths and OCR captures vary across runs.
- Across both sets and 27 file permission questions, 4,754 deltas recovered
  byte for byte. Checks covered page versions, OCR markers and coordinates,
  630 field requirements and 12 denied restoration attempts.
- [After-clear checks](independent/after-clear.csv) replayed 18 real request
  bodies from synthetic documents against new loopback sockets. Revocation
  through the shared authority stopped 18/18 before writing. With an
  independent external authority invisible to the sender, all 18 arrived.
  [Live write probes](independent/dispatch.csv) also covered initial sends
  and retries. Writes that have started cannot be recalled.

## Reproduce the accounting

Run from the repository root with Git and Python 3.12. No network or external
packages are required. The [ledger](independent/ledger.csv) includes the 27
permission questions. The [exporter](../tests/longtext/independent_table.py)
separates them from the main totals. The saved data can reproduce accounting,
not reconstruct private audit frames or repeat live permission checks.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
mkdir "$work/spot"
cp docs/independent/ledger.csv "$work/"
cp docs/independent/spot-ledger.csv "$work/spot/ledger.csv"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.independent_table)
(cd "$work/spot" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.independent_table --spot)
cat "$work/summary.csv" "$work/spot/trials.csv"
```

## 中文结论

**保持默认关闭。** 清空字段只解除输出约定。本问明确声明无需历史，且来源、任务、预算和权限检查通过，才允许共享。声明不会延续到下一问。

正常两组共 336 问，逐问声明净省 14.62%。精简声明回放保留了旧策略正常组净收益的 99.23%。
未声明时可以避免误补读，也会错过本来可以节省的 token。只有在清空后且本问确定无需历史时才加声明，能将亏损会话从 7 个减少到 1 个。
追加的 6 个实测会话中，错误声明的网页会话仍多耗 9,350 token。发送方不可见的外部撤权仍会失效。
本轮只做本地回环，不能推断模型回答准确率、实际费用或生产环境安全性。

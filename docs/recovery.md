# Can sharing resume after a user clears required fields?

[Research index](research.md) · [中文结论](#中文结论) · [Synthetic question ledger](recovery/ledger.csv)

**Keep this experiment off by default.** With explicit field lists and no hidden
history dependency, sharing resumed on the next question after all 24 clears.
One session with a hidden dependency cost 8,070 more tokens than full delivery.
The experiment lives in `tests/longtext`. It adds no commands to the plugin.

## What changed

Each line below represents a separate user turn in the local harness.
An ordered revision replaces the list for subsequent questions. A dash clears it.

```text
fields@1 = site
fields@2 = site,units
fields@3 = units
fields@4 = -
```

[Field tracking](../tests/longtext/fields.mjs) checks the user history against the
host copy. An active list, ambiguous revision, marked compaction or mismatch
keeps the authorized text intact. Clearing this list grants no permissions
and leaves independent language constraints in place.

[Budgeting](../tests/longtext/split.mjs) starts with B equal to the full input
at first sharing plus 33 tokens. Before the first miss, an explicit clear can
use up to 2B of retry capacity if gross savings reach one eighth of input and
the other checks pass. A loss beyond B reduces retry capacity. Clearing the
list again never resets the budget. A named source is required to share before
tool execution.

## Results

OpenCode Direct 2.6.6 ran three rounds of Fetch and Vision OCR against local
synthetic inputs. Each tool ran four scripted 28-question sessions per round.
Only the dynamic policy ran live against the loopback endpoint. The fixed
comparison replays identical frames with the same field checks and no borrowing.

| Scenario / 场景 | Fixed / 固定 | Dynamic / 动态 | Resends / 补发 | Losing sessions / 亏损会话 |
| --- | ---: | ---: | ---: | ---: |
| Named source / 点名来源 | 0.12% | 20.18% | 0 | 0/6 |
| Unnamed source / 未点名 | 0.06% | 10.25% | 0 | 0/6 |
| Hidden dependency / 隐藏依赖 | 0.12% | 5.00% | 11 | 1/6 |
| Natural language / 自然语言 | 0.12% | 0.12% | 0 | 0/6 |
| **Overall / 总计** | **0.11%** | **8.89%** | **11** | **1/24** |

The authorized full-text baseline costs 53,129,208 local token equivalents.
The dynamic policy costs 48,407,311 including 542,974 for 11 resends. Counts use
`o200k_base`, including repeated history, tools, directives, fallbacks, recovery
control and scripted output. Separate title traffic and 27 permission questions
are outside this comparison. Scripts determine when the original is needed.
No model was called. These counts cannot establish answer quality or API bills.

### Recompute from the repository root

Use Python 3.12 and the standard library. This regenerates the five tables
from the saved ledger without network access. It cannot repeat live
authorization checks or decode bytes from the original captures.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/recovery/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.recovery_table)
cat "$work/summary.csv"
```

[Cases](../tests/longtext/recovery_cases.py) include two clears per session.
In `trials.csv`, zero means success on the next question, and −1 means no
success before the next change or session end. A resend does not count as
success. [Replay](../tests/longtext/recovery_table.py) also tests 288 overlapping
hidden-dependency windows per policy. The dynamic policy loses on 89 windows.
This stress test cannot estimate production incidence.

## 中文结论

正常组指表中前两行。两轮清空后共有 108 问，净省 35.22%。按 12 个完整会话计算，
固定额度省 0.09%，动态额度省 15.22%。纯自然语言取消没有获得额外额度。
隐藏依赖组和点名组使用相同指令，清空输出字段后仍可能需要历史原文。
合计 672 问，计入误判、补发、回退后节省 4,721,897 个等价 token。
没有调用付费模型，不能据此推断真实准确率或费用。

**暂不默认启用。** 另有 27 问权限测试。主实验和权限组共验证 4,121 处差异逐字节还原。
网页核对版本，OCR 核对文字标记和版面。独立撤权测试中，共用授权状态的 12 次写入前撤权均被拦住。
只在发送方不可见的外部系统中撤权时，3 次仍全部送达。以上结果仅适用于受控实验。

The harness restored 4,121 deltas byte for byte. It checked page revisions
and OCR markers and layout. A shared authority blocked 12 pre-write revocations.
All three revocations visible only to an independent external authority went
undetected by the sender. The experiment cannot protect that boundary.

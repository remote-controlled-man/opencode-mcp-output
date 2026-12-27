# Can local declarations eliminate losses from sharing history?

[Research index](research.md) · [Prior study](ceiling.md) · [中文结论](#中文结论)

**Keep this off by default.** Moving the one-question declaration out of
the transcript saved 12,904 token equivalents in 1,008 questions. All
remaining losing sessions involved incorrect declarations. Raising the
initial allowance from 3× to 5× made no difference on the main sample.
A separate OCR layout test lost 24,830 tokens at 5× and broke even at 3×.

## Design

Only the local OpenCode Direct 2.6.6 harness changes. A fresh CLI process
continues the session for each turn. The [driver](../tests/longtext/native_share.py)
puts the task, turn and declared history requirement into local plugin options
before submitting the plain task. The [hook](../tests/longtext/phase_host.mjs)
matches the prompt event, session, message, user turn and text for both
stages. Ambiguity blocks sharing. Literal user text is preserved. A declaration
does not grant permission. The script selects when to demand a restore
only after the choice. It never includes the true need in the local options.

The measured 5× ceiling is the smaller of 54,613 and five times the first
unmarked full input plus its 33-token reserve, i.e. 5 × (input + 33).
One stage per question may borrow. After the first paid restore only earned
savings can fund further risks. The 3× replay uses 32,768 as the absolute cap.

Three new topics covered museum loans, swimming lessons and rail repairs.
Each round used Fetch on local changing HTML and Vision OCR on shifted
synthetic pages. There were six scenarios per tool, 28 questions per
session. Normal tasks either named the source or left it implicit.
Two unmarked groups had or lacked hidden dependencies. Two groups gave
the same declarations and instructions as the normal named group but
needed history before or after tool use. The [schedule](../tests/longtext/recovery_cases.py)
retained both field changes and repeated cancellations.

## Results

Savings are relative to sending the authorized full history with no
added declarations. Only the last row ran live on loopback. Replays
recompute decisions and balances on the same captured inputs.

| Policy / 策略 | Normal net / 正常净省 | Overall net / 总净省 | Losing sessions / 亏损 | Worst net / 最差 |
|---|---:|---:|---:|---:|
| Earlier controller on plain tasks | 1,224,689 | 1,095,762 | 5/36 | −115,941 |
| No borrowing, local | 0 | 0 | 0/36 | 0 |
| In transcript, 3× or 5× | 1,148,795 | 1,319,028 | 15/36 | −15,113 |
| Local, 3× | 1,155,131 | 1,331,932 | 3/36 | −14,869 |
| **Local, 5× measured** | **1,155,131** | **1,331,932** | **3/36** | **−14,869** |

The [accounting code](../tests/longtext/host_local.py) reinserted declarations
into copies of the full and compact views and re-tokenized each. All 1,008
stage pairs agreed across local 3× and 5× and in-transcript 5×. Eliminated
charges were 12,672 on primary requests and 232 on restores. Plugin options
added 106,560 local bytes while CLI arguments shrank by 2,808 bytes.

- **Main ledger.** Gross reductions of 1,720,337 paid for 12 restores
  costing 388,405 including 120 control tokens and 12 replies. With
  tools, instructions, history, all full fallbacks and scripted outputs,
  the total was 105,682,702 versus 107,014,634 using o200k_base (1.24%).
  Assigning 992,992 estimated input tokens from 2,016 locally rejected
  title requests solely to this policy leaves 0.32% net savings.
- **Normal tasks.** Net savings were 3.24%, retaining 94.32% of the
  earlier controller's normal net. Web tasks saved 14.52%. OCR saved
  zero. Among 108 marked normal OCR stages, 84 had no smaller candidate,
  18 exceeded the budget and 6 missed eligibility requirements.
- **Wrong declarations.** Early hidden demand lost 42,543 tokens on
  three web sessions. Late hidden demand saved 219,344 across six sessions.
  Unmarked tasks broke even. Among 864 overlapping hidden-demand replays
  of marked tasks, losses fell from 560 with in-transcript 5× to 128 with
  local 5×. The worst local outcome lost 15,838. These are stress scenarios
  with no estimated production frequencies.

## Data quality and access

All 2,351 changed outputs decoded exactly across the main sample and
27 separate permission questions. Checks included 612 field requirements,
84 distinct OCR layouts, page updates and 12 blocked restores. We replaced
12 provisional OCR sessions after detecting right-edge clipping. Every
retained final input page matched a fresh render. The OCR tool itself
returned only 4/84 entire pages matching the source after whitespace
normalization in the named normal group. The first fact matched on 83/84.

A follow-up used identical text on wider pages. Two sessions lost the
version heading at question 20 and stopped. The [provisional ledger](local-history/extras.csv)
includes these attempts and the earlier canvas runs. We then separated
the heading and footer with blank lines and collected six fresh sessions,
three normal named and three with wrong pre-tool declarations. All version
checks passed. In this exploratory group normal tasks saved 19,644
while one wrong declaration cost 44,474. The 3× replay shared nothing.
The [follow-up ledger](local-history/wide-ledger.csv) stays separate.

[Receiver tests](local-history/delivery.csv) used 18 recorded bodies
and seven authority states. All clean writes arrived. A missing,
mismatched, disconnected, replaced or silently revoked authority sent
0/90. The deliberately stale authority still sent **18/18** after external
revocation. [Live probes](local-history/dispatch.csv) also stopped all
12 attempted writes following revocation. A host must bind the actual
authority. No plugin default changed. No provider ran, so the experiment
cannot establish model accuracy, billed usage, caching or completion time.

## Recompute offline

From the repository root, Python 3.12 needs only the standard library.
The [ledger](local-history/ledger.csv) includes the separate permission rows.
The exporter reproduces the cost tables. Live permission and decoding tests
require new loopback captures.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
for study in local wide;do
  prefix=""
  if test "$study" = wide;then prefix=wide-;fi
  mkdir "$work/$study"
  cp "docs/local-history/${prefix}ledger.csv" "$work/$study/ledger.csv"
  (cd "$work/$study" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.ceiling_table --study "$study")
  cat "$work/$study/summary.csv"
done
```

## 中文结论

**保持默认关闭。** 宿主只在本地保存本问声明，避免了主请求和补发反复发送的
12,904 个 token。主实验正常组净省 3.24%，全部净省 1.24%。3 倍和 5 倍额度
的逐问选择相同，调用前错报仍使 3 个网页会话亏损。宽版 OCR 补充实验中，
5 倍额度净亏 24,830，3 倍持平。原文恢复通过不代表 OCR 正确。
同一权限源能拦住静默撤权，错误绑定过期副本时 18 次仍全部误送。
仅研究框架改动，未使用付费模型。

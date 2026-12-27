# Can one batch pay for every missing historical result?

[Research index](research.md) · [Single-result study](inline.md) · [中文结论](#中文结论)

**Keep this off by default.** When a reader can identify up to two records
in **one** request per stage, reserving for the most expensive pair kept
all 36 scenario balances nonnegative. Ordinary sessions saved 14.51%.
Splitting the same two IDs across two requests left seven losing sessions.
The host can merge known IDs. It cannot know that a later request will
never arrive.

## What ran

Three local rounds used OpenCode Direct 2.6.6, Fetch on changing HTML,
and Vision OCR on narrow and wide versions of the same synthetic pages.
Each round used a different topic. Named and implicit sources gave
18 sessions × 28 questions × 2 stages, before and after tool use.
The harness executed the tool on every question. The old controller ran
on loopback. The new [batch host](../tests/longtext/inline.mjs) rebuilt
packets from those frames. The [reader and simulator](../tests/longtext/batch_restore.py)
are scripted. Production behavior is unchanged.

The nine named sessions each supplied two more paired replays with hidden
historical needs before or after the tool call. The 36 scenarios reuse 18
sessions. The task, declaration and field contract stayed fixed. Demand
was revealed after admission. No model ran. These results cannot measure
answer accuracy, provider cache hits, billed usage or end-to-end time.

## Results by maximum batch size

The serial control allowed a one-slot repair, then sent full history on
the next miss. It saved 8,857,997 tokens on ordinary sessions (15.99%).
With hidden demands it lost in 15/36 sessions, up to 104,430 tokens per
session. Each batch trial uses the same documents and a seeded shuffle
of the changed IDs. A positive result means fewer tokens than authorized
full history.

| Batch limit | Ordinary net | Serial savings kept | All scenarios net | Positive / even / losing | Worst batch requested every time |
|---|---:|---:|---:|---:|---:|
| 2 | 8,037,864 (14.51%) | 90.74% | 15,828,065 (14.29%) | 32 / 4 / 0 | 2.26% |
| 4 | 5,703,227 (10.29%) | 64.39% | 10,937,238 (9.87%) | 31 / 5 / 0 | 1.00% |
| 6 | 3,285,531 (5.93%) | 37.09% | 5,835,475 (5.27%) | 26 / 10 / 0 | 0.28% |

At two IDs, normal web sessions saved 5.08%. The two OCR layouts saved
17.11% and 14.66%. At six IDs, the corresponding savings fell to 1.12%,
7.16% and 6.14%. A larger possible batch blocks more early opportunities
to earn a positive balance. The single-batch rule protects cumulative
balances under its assumptions. Individual stages still lost tokens
5, 5 and 7 times respectively.

### What breaks the guarantee?

| Demand pattern | Losing sessions at 2 / 4 / 6 | Interpretation |
|---|---:|---|
| One complete list with 5× initial borrowing | 6 / 7 / 9 | The first miss can spend unearned savings |
| One complete list with batch reserve | 0 / 0 / 0 | One resend only |
| Two notices within the limit | 7 / 6 / 7 | Splits of 1+1, 2+2 or 4+2 resend the cumulative repair |
| Another ID after a full batch | 14 / 13 / 14 | The additional request triggers full fallback |
| Reserve for both notices or a further full fallback | 0 / 0 / 0 | Both policies sent full history throughout, saving zero |

The within-limit split was an additional stress test. At two IDs the
worst session lost 44,303 on a split or 108,188 after another ID.
If the host already knows the complete list **before** sending, it
can instead fill those slots in the first packet. This conditional control
uses the previous 5× gate. It saved 20.30%, 19.80% and 19.31% overall,
including 450,859, 900,658 and 1,350,495 extra input tokens from 103
local expansions per size. The fixture supplies those IDs.

## Accounting and checks

The [capture driver](../tests/longtext/batch_frames.py) checks each call's
fixture tool, arguments, position and ID. The host validates the entire
list before copying any output. Unknown, current, repeated, untrusted or
ungranted targets fail the batch. Only historical slots change. The final
delta guide disappears when no delta remains.

For these 324 declared stages, at least one delta remains after six repairs.
All individual increases were positive. With the same guide and fixed
result shape, the estimated largest packet adds the largest K marginal
increases to the compact input. The driver re-tokenized the actual
random and maximum packets for each K. The ledger includes per-slot
costs and zero-based positions so the maximum can be recomputed offline.
Other formats or shorter histories need separate full-packet checks.

```text
available = earned balance + full input − compact input including guide
required = min(full input, largest K-slot input including guide) + 32 × K + 1
```

Only eligible requests with enough balance share data. The reserve is
a ceiling. Actual selectors cost 18, 32 and 46 tokens. Each extra reply
costs one. Full inputs include the tool catalog, instructions and repeated
history under o200k_base. We also count scripted tool calls and replies.
The 25-token batch instructions recur on each compact send and repair.

At two IDs, the initial reductions of 19,304,096 already include the first
guides. The 73 resends cost 3,476,031 including 1,314 selector tokens and
73 replies. All guides together cost 10,550, already included. Final cost
was 94,968,183 versus 110,796,248. Charging every locally rejected title
request only to this strategy adds 992,544, leaving 13.39% net with
four losing sessions. No title went to a provider.

The local audit moved 448,442,903 bytes between test processes, including
alternative packets never selected. Median folding took 7.38 ms, computing
the slot prices and candidate lists took 24.10 ms, and copying two results
took 0.007 ms. Timers exclude I/O, full-frame validation, tool execution
and model time. These values are separate from the token calculation.

- The independent decoder checked 42,876 remaining delta occurrences.
  Every restored slot also matched its original output. The checks cover
  168 dynamic web results, 336 shifted OCR results and 306 field requirements.
  OCR kept printed edition 713 and varied layout. Only 52/336 recognized
  pages matched the printed text after whitespace normalization. Exact
  transport retains recognition errors.
- A [loopback receiver](batch-restore/delivery.csv) tested 27 repaired
  packets. Clean writes arrived 27/27. Silent revocation, missing or
  mismatched authority, disconnect and replacement delivered 0/135.
  A deliberately detached issuer still delivered **27/27** after external
  revocation. This is a test authority. Production requires the actual
  permission source held through the write. Separate file controls covered
  27 questions and 12 blocked restores. The [12 dispatch probes](batch-restore/dispatch.csv)
  delivered nothing after revocation.

## Recompute offline

[Ledger](batch-restore/ledger.csv) · [Trials](batch-restore/trials.csv) · [Summary](batch-restore/summary.csv) · [Capture checks](batch-restore/decode.csv) · [Documents](batch-restore/documents.csv)

From the repository root with Python 3.12 and its standard library, run the following commands.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/batch-restore/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.batch_restore)
for name in trials summary; do
  cmp "$work/$name.csv" "docs/batch-restore/$name.csv"
done
```

## 中文结论

**继续默认关闭。** 每阶段能一次报齐至多两条历史原文时，按最贵一批预留，
正常组净省 14.51%，保留单条策略正常收益的 90.74%。36 个情景中 32 个净省 token，4 个持平。上限放宽到四条或六条，正常净省降到 10.29% 和 5.93%。

总量仍是两条但分两次才报齐，7 个情景亏损。提前为两次重发都预留，所有
会话退回全文。绑定真实权限源也是必要条件。故意使用过期权限副本时，
撤权后 27 个测试包仍全部送达。新逻辑只在真实工具采集后的本地回放中测试，
没有调用付费模型，也没有改动插件默认值。

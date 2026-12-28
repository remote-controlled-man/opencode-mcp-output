# Does cache calibration leave room for a 10% saving?

[中文结论](#中文结论) · [Forecast errors](calibrated-prefill/forecast.csv) · [Cost replay](calibrated-prefill/replay.csv) · [Local timings](calibrated-prefill/timing.csv) · [Prior study](guarded-prefill.md)

**No repeatable 10% saving. Keep full history by default and defer another
paid run.** With the historical discounts transferred to the two longer
Fetch fixtures, the adaptive policy kept all 1,442 requests in full. Even
choosing the cheapest path after seeing every discount saved only 0.20%
in this replay. Faster local preparation is useful independently.

No model was called. Spend was **$0**. The archived usage and the new
preparation timings are measurements. The Fetch cache credits, answer costs
and strategy comparisons below are simulations.

## 1. What can the archived usage predict?

The [calibration](../tests/longtext/prefill_calibration.py) uses completed
default-tier `gpt-5.5-2026-04-23` steps in the checked-in public records.
The first request of each dialogue has no predecessor. Four transitions
changed tool catalogs and were excluded. We fit on 415 adjacent pairs from
[history](../evidence/history.jsonl) and [versions](../evidence/versions.jsonl)
and scored 695 later pairs from four separate studies. The studies reuse
document families. This split tests later runs, not unseen populations.

| Later study | Pairs | Previous block rule | Fixed calibration | Online estimate |
|---|---:|---:|---:|---:|
| [Decisions](../evidence/decisions.jsonl) | 362 | 937.72 | 647.78 | 681.70 |
| [Hybrid](../evidence/hybrid.jsonl) | 295 | 826.58 | 545.65 | 551.21 |
| [Native](../evidence/native.jsonl) | 28 | 694.86 | 461.33 | 458.27 |
| [Prefix](../evidence/prefix.jsonl) | 10 | 652.80 | 275.59 | 263.11 |
| **Mean absolute error in cached tokens per request** | **695** | **876.66** | **591.56** | **611.29** |

The fixed estimate cut error by **32.52%**. Updating the estimate on every
observation increased error compared with the fixed fit.

- The logs report cached tokens C but omit the precise matched prefix.
  Use the previous request's input N as a proxy. Compare predictions to
  the actual, uncapped C. The old benchmark is the prior block rule
  applied to N at full coverage.
- For fitting and transfer, bound the reusable fraction to min(C,N)/N.
  C exceeded N in 24 fitting and 66 scoring pairs. Other cached content
  can contribute. This ratio cannot be interpreted as a provider hit rate.
- The input-weighted training fraction was 93.08%. Total absolute error on bounded counts
  divided by total proxy tokens was 4.72%. Each held-out dialogue starts
  with that same fit. After scoring each observation, both the mean and
  the absolute error relative to the **previous** estimate update with
  weight 0.2. This is a heuristic, not a confidence interval.
- The adaptive gate uses mean plus error, capped at 1. A larger error
  raises the cost hurdle. The online comparison omits the margin. Both
  use the [prior switch reserve](guarded-prefill.md). Only consecutive
  full requests update the full-history forecast in the routing replay.
  A compact result never reveals the counterfactual full discount.

## 2. Can better routing save enough?

The [backtest](../tests/longtext/prefill_backtest.py) reuses the exact
[request counts](guarded-prefill/ledger.csv) from the three synthetic
MCP Fetch rounds. It keeps the earlier rule that unresolved language gets
the whole archive. Requests with full prefixes outside the training range
of 5,710–26,641 tokens stay full. Later scoring pairs only reached 12,988
proxy tokens. The 19,656–20,501-token prefixes of the roughly 4k-token
documents are inside the fit range, above the later scoring range.
The 362-token control and the 9.5k–10k-token documents are outside the fit.

For each round, preserve study and log order, split the held-out fractions
into groups of up to 29 and prepend one cold question per group. Reuse
the corresponding round's question order for each new group. Each document
size thus has 26 windows and 721 requests. These windows are synthetic.
They do not reconstruct the source dialogues. Both alternatives face the
same external sequence of fractions, applied to their own adjacent common
prefix. A switch costs a cold send. Compact prefixes below 2,048 tokens
receive no credit. Decisions precede the current observation.

| Both long sizes, 52 windows | Full cost | Adaptive saving | Cheapest path with hindsight |
|---|---:|---:|---:|
| Transfer against local prefix lengths | $98.5424 | 0% | $98.3427 (0.203% saved) |
| Same fractions after the earlier block rounding | $106.0424 | 0% | $105.8422 (0.189% saved) |

The hindsight calculation retains the cheapest cumulative path ending
in each representation. It pays the switch cost, requires full history
for unresolved questions and can use compact requests even outside the
training range. It assumes no unexpected repairs. This upper bound applies
only to those two representations and this price model. The two sizes
share the same discount sequence. They are not independent replications.

### What happens when the cache changes?

The following synthetic controls cover the **4k-token documents only**.
Each row uses three windows of 30 questions. The larger documents always
fell back to full. Positive values indicate savings against full history.

| Follow-up discount fraction | Compressed | Tokens saved | Cost saved | With 10% repair stress | Losing windows |
|---|---:|---:|---:|---:|---:|
| Always 0% | 30/90 | 15.08% | 15.01% | 9.24% | 0/3 |
| Always 25% | 19/90 | 10.56% | 8.37% | 3.91% | 0/3 |
| 16 cold, then 13 fully discounted | 22/90 | 11.38% | −1.35% | −8.00% | 2/3 |
| 16 fully discounted, then 13 cold | 5/90 | 2.82% | 4.67% | 3.10% | 0/3 |

The three cold rounds saved 19.18%, 20.76% and 4.75%. Across both long
sizes, the cold saving fell to 4.34% before stress. The margin itself
did not always help. During the sudden rise the online estimate without
a margin saved 4.44% in aggregate and lost one window. With a margin it
entered later, just before the discount improved, and lost two windows.
A margin based on past errors cannot guarantee a profitable first probe.

The previous [cost accountant](../tests/longtext/prefill_guard_table.py)
includes prompt, tools, prefilled text, output and transitions. Rates are
the prior study's $5, $0.50 and $30 per million uncached input, cached
input and output tokens. The stress column holds the route fixed and
charges 10% of repairable compact requests for a cold extra read, a failed
answer, a cold full restart and the next lost compact prefix credit.
The ordinary path has no missing required originals on the frozen ledger.
No additional model accuracy or latency claim follows from these counts.

## 3. Can local preparation get cheaper?

The [planner](../tests/longtext/prefill_fast.py) binds one immutable archive
to one trusted owner. Only the latest question may change. A changed
archive requires a fresh planner. Each dispatch rechecks authority. The
compact path opens a new authorized stage and checks the deltas. Reuse
covers a local edit plan and token counts per requested subset. The
question's token contribution cancels in the paired comparison. A warm
full request can skip even constructing the compact candidate if a
zero-token candidate would still lose.

| [Paired local check](../tests/longtext/prefill_timing.py) | Rebuild each time | Reuse |
|---|---:|---:|
| Whole-packet cost measurements | 492 | 39 |
| Node edit-plan builds | 132 | 5 |
| Local bridge bytes | 22,047,112 | 843,421 |
| Mean preparation, all 360 pairs | 25.16 ms | 1.77 ms |
| Mean preparation, 90 cold 4k pairs | 34.79 ms | 3.05 ms |

Each trial times the first transferred window and the cold control for both
long sizes. The two paths alternate order by round and clear tokenizer
memoization before each path. The reference rebuilds each eligible
candidate. Both paths use the same policy. All 360 serialized requests
matched byte for byte, including 30 compact sends. Selected input sizes,
prefixes and bytes also matched the previous ledger. Timers cover local
checks, candidate construction, process launch, counting, selection and
dispatch to memory. Fixture generation, post-run comparisons, previous
Fetch calls, network and model work are excluded. The 92.97% reduction
is specific to this repeated archive and its subprocess overhead.

## Reproduce without a model

Python 3.12 and the repository alone suffice to regenerate the forecast
and replay tables. No credentials, API or model runner are needed.

```sh
repo="$PWD"
work=$(mktemp -d)
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.prefill_backtest)
cmp "$work/forecast.csv" docs/calibrated-prefill/forecast.csv
cmp "$work/replay.csv" docs/calibrated-prefill/replay.csv
```

For new timings use the prior study's Python test environment with cached
tiktoken 0.12.0 encodings and Node 24. Timing and IPC counts can vary.

```sh
python3.12 -B -m unittest tests.longtext.test_prefill_calibration
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -m tests.longtext.prefill_timing)
```

## 中文结论

**暂不建议再付费验证，保持默认关闭。** 使用历史 GPT-5.5 用量中的 415 对连续
请求校准，另取 695 对验证。固定预测的缓存 token 平均绝对误差从 876.66
降到 591.56，逐次更新后为 611.29。日志缺少服务端真实匹配前缀，因此采用
上次输入长度作近似。回放费用均为推算，本轮没有调用模型，支出为零。

按历史折扣比例回放，两档长文档的 52 个窗口都保留全文，没有费用亏损，
也没有收益。即使提前知道每次折扣，在本次两种请求格式之间最优切换，
最多也只省约 0.20%。换用上轮分块估计约为 0.19%。

约 4,000 token 的文档在连续冷缓存下平均省 15.01%，三轮中最低只省
4.75%。加入一成补读重启压力后平均只省 9.24%。缓存突然变好时三轮有
两轮亏损。约 10,000 token 的文档前缀超出校准范围，直接保留全文。

本地优化可以单独保留。360 对发送内容逐字节一致，平均准备时间由约
25.16 毫秒降至 1.77 毫秒。实验只覆盖合成网页和隔离测试宿主。
若后续有低缓存、长文档且真实前缀长度可核验的使用记录，再评估付费验证。

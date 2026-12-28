# When should a long archive stay in full?

[中文结论](#中文结论) · [Previous paid comparison](live-prefill.md) · [Questions](../tests/longtext/prefill_guard_cases.py) · [Decision ledger](guarded-prefill/ledger.csv) · [Cost grid](guarded-prefill/summary.csv)

**Keep the default unchanged.** The new selector covered every requested
record in this fixture. Its cost advantage depended on how much of the full
archive would have earned a cache discount. Underestimating that discount
could turn a 17.53% saving into a 38.80% loss.

This is a local replay with zero model calls and **$0 spent**. The unit of
success is having the exact required records in the first request. No new
model accuracy, cache hits, bills or end-to-end latency were measured.

## What changed after the wrong answer?

The [previous run](live-prefill.md) asked for a file one step older than
record 5. The old selector supplied 5 and GPT-5.5 returned 5 without
requesting 4. The [new selector](../tests/longtext/prefill_guard.py)
resolves the predecessor to 4, checks bounds and keeps its entire text.
It can also resolve a pair of neighbors, a distance from the current turn
and a unique edition number. It accepts a small grammar of complete English
and Chinese seal queries from the authorized source. An unrecognized clause,
ambiguous edition or out-of-range reference keeps the whole authorized
history. An unverified source is rejected.

| Long-document attempts | Old first requests missing originals | New first requests missing originals | Full due to unresolved language |
|---|---:|---:|---:|
| 10 earlier prompts × 6 archives | 24/60 | 0/60 | 0/60 |
| 20 additional prompts × 6 archives | 54/120 | 0/120 | 48/120 |
| Total | 78/180 | 0/180 | 48/180 |

The additional prompts were written after the grammar, by the same author.
Eight of the 20 triggered a full fallback, including nested references,
double negation and selection by parity. These 180 attempts reuse 30 prompts.
They cannot establish a general error rate. The old policy sometimes
answered correctly from edits even without the complete text.

A separate [regression test](../tests/longtext/test_prefill_guard.py)
checked the saved ordinals of 20 earlier non-control model answers against
the new prompt interpretation. It flagged the wrong predecessor and both
answers that included five unwanted records. The other 17 passed. This
check was designed with knowledge of those failures. It does not generate
a replacement answer or validate free-form output. For unknown requests it
abstains. Earlier correct answers were never inserted into new model input.

## Long-document results

Let **p** be the assumed fraction of eligible common-prefix tokens that
receive the discount. It is a scenario input, distinct from the fraction
of all input tokens cached. Positive numbers are savings versus full history.
Both arms use the same p here. The final column additionally charges for
unnecessary reads and restarts.

| Forecast and realized p | Compressed / 180 | Total tokens | Token saving | Cost saving | Cost saving under stress |
|---|---:|---:|---:|---:|---:|
| 0% | 132 | 5,327,703 | 29.16% | 29.08% | 16.08% |
| 25% | 100 | 5,588,758 | 25.69% | 17.53% | 6.56% |
| 40% | 48 | 6,485,948 | 13.76% | 7.41% | 1.67% |
| 50%, 75%, 90%, 100% | 0 | 7,520,766 | 0% | 0% | 0% |

These are discrete tests. The 50% row does not establish a universal
threshold. The conservative switch budget can give up savings. At 50%
the selector without a cost check still saved 1.75% before stress, then
lost 16.09% under stress. At 90% it lost 56.81% even without stress.

### What each change bought at p = 25%

| Policy | Requests | First gaps | Tokens | Modeled USD | Saving | Saving under stress |
|---|---:|---:|---:|---:|---:|---:|
| Full | 180 | 0 | 7,520,766 | 31.1467 | — | — |
| Previous selective | 258 | 78 | 6,826,236 | 30.4858 | 2.12% | −14.42% |
| Retain required text, full on uncertainty | 180 | 0 | 5,327,703 | 25.4489 | 18.29% | 3.38% |
| Retain plus cost check | 180 | 0 | 5,588,758 | 25.6874 | 17.53% | 6.56% |

The cost check kept another 32 requests in full. Cached input fell from a
modeled 19.41% of all input for full history to 9.41% with the check.
Savings by round were 23.04%, 24.12% and 4.99%. Round three also changed a
row one third into each document, enlarging the character edit. Language,
edit location and task order vary together, so no single effect is isolated.

At this operating point, the stress event can occur on roughly **6.86%**
of compressed questions before the modeled saving falls below 10%, with
other assumptions fixed. At 10% it adds 20 expected calls and leaves a
16.15% token saving. For the short controls, 25% coverage saved just 3.69%
and **lost 2.12%** under stress.

### Forecast errors

Holding the 25% decisions fixed gives 5.12% savings at 50% realized
coverage, a 38.80% loss at 90% and a 62.37% loss at 100%. No provider
feedback is available in this experiment. Unknown coverage should keep the
full archive. Do not assume a cold cache merely because the client has no
telemetry.

## How the replay works

1. Three rounds each use one short control and two longer sizes. Each
   archive contains five completed returns and one current return. The
   [54 loopback MCP Fetch calls](guarded-prefill/fetch.csv) served editions
   401–406. Each raw reply had to match the expected string before URL
   normalization. The 362-token control repeats the earlier short page.
   Long versions contained 3,810–3,979 and 9,540–10,028 local tokens each.
   English paragraphs, Chinese paragraphs and mixed-language rows cover
   two edit patterns. All pages are synthetic.
2. The [replay](../tests/longtext/prefill_guard_replay.py) builds full,
   old and guarded requests in local sinks. Every question starts from
   the same six returns within its archive. The host checks the live
   authority, tool and exact arguments. It validates reversible edits
   against original bytes and keeps the current sixth return intact.
   A different owner or a changed prefix cannot reuse the same experiment
   state. Revocation blocks sends. The host checks are specific to this
   harness and do not certify native OpenCode behavior.
3. Each rate makes its decision before the scoring callback supplies target
   ordinals. The historical prefix ends before the latest user item. The
   local serialization counts instructions, schemas and inputs with
   `o200k_base`. The prefix count excludes two closing tokens. The estimate
   for eligible tokens is `max(0, 2048 × floor(prefix / 2048) − 256)`.
   This heuristic fits the earlier 1,792-token hit for the short full
   prefix. It is unverified for longer prefixes. Only adjacent matching
   archives receive credit. Changing representation starts cold.
4. For full/compact eligible counts F/C, a first compact request must save
   more than `0.9 × p × F` input tokens to reserve one cold return to full.
   Entering from warm full doubles that hurdle. Staying compact requires
   savings above `0.9 × p × (F − C)`. The reserve affects the decision only.
   The ledger prices actual transitions once. The [cost grid](guarded-prefill/summary.csv)
   uses hypothetical rates of $5, $0.50 and $30 per million uncached input,
   cached input and output tokens, consistent with the prior experiment.
5. The [accounting](../tests/longtext/prefill_guard_table.py) includes edits,
   the reader, excess originals, a fixed correct JSON answer and one batch
   repair for every missing set. The scorer requests the exact missing IDs
   after the first send. That assumption measures the cost of restoring
   evidence, regardless of whether a model would ask. Stress gives 10% of
   repairable compact requests one repair and a cold full restart, charging
   the generated tool call, repeated input, an answer-sized failed output
   and the final answer. The restart also cancels the next compact prefix discount.
   With complete evidence the extra read requests the first omitted original.
   No speculative calls enter the ordinary total.
6. At p = 25%, serialized request and reply bodies fell from 25.61 to 18.72
   MB. The local Node bridge moved another 50.59 MB. Mean measured preparation
   including tokenization, local checks and process startup rose from 11.1
   to 50.3 ms per question. The harness constructs both candidates even
   when full wins. Local transport and CPU are reported separately from
   model charges. Shared Fetch calls took 1.190 s once. Environment setup,
   transport headers, service framing, network delay and generation time are
   outside these measurements.

## Reproduce locally

From the repository root, rebuild the summary with the Python standard library.

```sh
repo="$PWD"
work=$(mktemp -d)
cp docs/guarded-prefill/{fetch,ledger}.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.prefill_guard_table)
cmp "$work/summary.csv" docs/guarded-prefill/summary.csv
```

For a fresh capture use the project's Python 3.12 test environment, Node 24,
tiktoken 0.12.0 with cached encodings, mcp 2.4.0 and mcp-server-fetch
2026.12.18. Permit loopback only. The following uses a new directory and
never calls the model. Timings and bridge bytes can vary.

```sh
repo="$PWD"
python3.12 -B -m unittest tests.longtext.test_prefill_guard
work=$(mktemp -d)
(
  cd "$work"
  export PYTHONPATH="$repo"
  python3.12 -B -m tests.longtext.prefill_guard_cases
  python3.12 -B -S -m tests.longtext.prefill_guard_table
)
```

## 中文结论

**继续默认关闭，暂缓扩大付费验证。** 本地用真实 Fetch 读取合成网页，
三轮共 54 次取样，回放 90 个短文档问题和 180 个长文档问题。没有请求模型，
实际支出为零。长文档每版约 3,800 至 10,000 token。

长文档首包漏掉目标原文的次数由 78 降至 0。其中 48 次因为指代或条件无法
可靠解析，直接保留了全文。对上轮 20 份常规回答做事后核验，可以标出全部
3 份错答。范围只覆盖这套封签查询，不能证明模型不再静默答错。

假设可复用前缀的 25% 享受缓存价，长文档少用 25.69% 的 token，估算省
17.53% 的模型费用。若一成可补读的精简请求又读一份并回退全文，估算只省
6.56%。本地准备平均还要多花约 39 毫秒。按 25% 预测但实际能兑现 90% 时，
费用反而增加 38.80%。在预测和实际一致的 50% 及以上测试点，策略全部保留全文。

下一步优先用已有的真实长会话用量记录校准缓存折扣。只有在可确定目标、
缓存复用较少且额外重读风险较低时，才值得小额验证模型是否仍会答错。

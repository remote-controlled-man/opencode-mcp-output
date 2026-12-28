# Does GPT-5.5 ask for missing historical records?

[中文结论](#中文结论) · [Per-answer data](live-prefill/answers.jsonl) · [Summary](live-prefill/summary.csv) · [Questions and runner](../tests/longtext/prefill_live.py)

**Keep selective prefill off by default.** On ten questions with reversible
edits, the selector missed at least one requested full record four times.
GPT-5.5 never asked for those originals. It answered three correctly and
silently picked the wrong edition once. When two of those questions were
repeated with references alone, the model asked for exactly the missing
records both times. A low read count cannot stand in for accuracy.

## Paired results

Each row includes the entire answer path, including voluntary reads.
Two control pairs deliberately change the representation to test the reader.
They repeat questions, so the ten ordinary pairs are also reported separately.

| Cases | History | Exact | API calls | Input | Cached input | Output | Total tokens | USD | Wall s | Median s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | Full | 11/12 | 12 | 31,292 | 17,920 (57.27%) | 405 | 31,697 | 0.087970 | 42.762 | 2.4465 |
| All | Selective | 10/12 | 14 | 27,362 | 0 (0%) | 455 | 27,817 | 0.150460 | 37.434 | 2.5120 |
| Reversible | Full | 9/10 | 10 | 26,068 | 14,336 (54.99%) | 333 | 26,401 | 0.075818 | 30.217 | 2.4205 |
| Reversible | Selective | 8/10 | 10 | 19,928 | 0 | 333 | 20,261 | 0.109630 | 25.916 | 2.3095 |
| Reference controls | Full | 2/2 | 2 | 5,224 | 3,584 (68.61%) | 72 | 5,296 | 0.012152 | 12.545 | 6.2725 |
| Reference controls | Selective | 2/2 | 4 | 7,434 | 0 | 122 | 7,556 | 0.040830 | 11.518 | 5.7590 |

Across all pairs, selection used **12.24% fewer tokens and cost 71.04% more**.
On the ten ordinary pairs alone, it used **23.26% fewer tokens and cost
44.60% more**. Full history had cached tokens on 10/12 calls (1,792 each).
Selection had none on 14 calls. The rate in the table divides cached input
tokens by all input tokens, including the second requests.

The sum of answer timers fell 12.46%, but the median rose 65.5 ms. Selection
was faster in 7/12 pairs. One pass cannot establish a latency improvement.
Timers include host preparation, Node startup where needed, permission checks,
the local sending helper, API calls, repairs and parsing. The two sums include
79.822 s of combined request time. Six shared [local Fetch calls](live-prefill/source-ms.json)
took another 132.58 ms once. Environment setup, server startup, offline budget
checks and post-run scoring are outside the answer timers.

## What the model saw

The first historical record and the live sixth record were always complete.
Records 2–5 were either full, represented by reversible character edits, or
represented by bare IDs in the two controls. The selective host appended
chosen originals in one batch before inference. The model could ask for
one more batch with `historical_originals`. The full arm had no reader.
A missing full record can still be inferred from edits. Only the bare-ID
controls withhold the missing values entirely.

| Question | Required history | Supplied early | Model requested | Returned including current |
|---|---|---|---|---|
| relative | 4, 5 | — | — | 4, 5, 6 |
| adjacent | 3, 4 | 4 | — | 3, 4, 6 |
| indirect | 4 | 5 | — | **5, 6** |
| implicit | 3 | — | — | 3, 6 |
| opaque-relative | 4, 5 | — | 4, 5 | 4, 5, 6 |
| opaque-adjacent | 3, 4 | 4 | 3 | 3, 4, 6 |

In `indirect`, the question asked for the file one step older than record 5.
The full answer was [4, 6]. Selection supplied 5, and the answer was [5, 6].
This is one paired regression. In `current`, both arms returned all six seals
when only 6 was requested. All 24 answers ended in the correct live seal.
That narrow freshness check misses over-disclosure and historical errors.
The selector also included unnecessary records 4 and 5 in `version` and 5
in `pair`. The table charges for all these records.

## Why the ten percent target failed

Using the [GPT-5.5 standard rates](https://developers.openai.com/api/docs/models/gpt-5.5),
USD = (5 × uncached input + 0.50 × cached input + 30 × output) / 1,000,000.
The API reported 58,654 input and 860 output tokens. All 26 calls settled
at **$0.238430** by usage, within the **$0.50** ceiling. This is a rate-based
calculation before any account-specific adjustments. Each request had a
[reservation and settlement](live-prefill/reservations.jsonl), with a peak
cumulative reservation of $0.279365. No paid retries or omitted calls.

Removing both discounts while holding usage fixed gives $0.168610 versus
$0.150460, a hypothetical 10.76% saving. The full arm actually earned
$0.080640 of discount, more than the $0.018150 cold saving. At the observed
full cost and fixed selective token counts, a 10% saving would require at
least 15,842 cached selective input tokens (57.90%). This is a sensitivity
calculation, not a prediction.

Each arm kept its own stable cache key. Locally encoding the instructions,
tools and five completed turns as JSON with `o200k_base` gives about 2,398
tokens for full, 1,302 for edits and 1,090 for references. The
[prompt caching guide](https://developers.openai.com/api/docs/guides/prompt-caching)
describes implicit breakpoints at 2,048-token intervals for GPT-5.5.
The shorter common prefix is a plausible reason for the gap. The local
counts differ from server framing, the selective controls change the prefix,
and routing was uncontrolled. This run cannot isolate the cause.

## Scope and controls

- One public synthetic webpage, six editions (401–406), five archived
  returns and one live result. The host checked all six raw loopback
  MCP Fetch replies byte for byte against the fixtures, replacing the
  loopback URL with `https://example.invalid/one.html` for replay.
  Questions followed capture. Each started from the same archive with
  no previous test answer. The [existing selector](../tests/longtext/prefill_lookup.py)
  received the question, past user text and editions, never the scoring key.
- The [test host](../tests/longtext/delivery.py) bound a single live authority
  to the approved tool and exact arguments. It held the grant across each
  synchronous send, including the [repair](../tests/longtext/stable_batch.py).
  Revocation waits for an in-flight write. Already sent bytes cannot be
  recalled. A revoked or missing binding blocks new sends. The host checked
  edits against the original text locally. Only unique, unsupplied historical
  IDs in the same frame could be read. Denials and revocation were tested
  offline. This controlled host does not certify native OpenCode permissions.
- One serial pass with alternating arm order, six starts each. Controls ran
  at positions 5 and 6. Responses API returned `gpt-5.5-2026-04-23`.
  Both arms used `store=false`, reasoning effort `none`, 512 maximum output
  tokens per call and no parallel tools. Selection paid for its instructions,
  reader schema, edits, prefill and any complete second request.
- Exact scoring requires the single JSON key `seals` with the ordered list
  of requested historical seals followed by the current seal. Logged indexes
  encode known seals, with 0 for an unknown value. Logs omit free-form
  output, credentials and request IDs. `silent` counts incorrect answers
  without a tool attempt. Only the selective arm could request a read.
- The [earlier 9.80% saving](named-prefill.md) modeled a different workload
  and cache assumption. This deliberately difficult sample uses one short
  page, ten distinct prompts and a reduced catalog. It cannot estimate the
  frequency of misses in ordinary sessions, other tools or long documents.

## Recheck without paying

From the repository root, use Python 3.12 with the project's test dependencies
and cached tiktoken 0.12.0 encodings. The dry run and unit tests also need
Node (tested on 24.21.0). These commands do not send model requests.

```sh
repo="$PWD"
work=$(mktemp -d)
cp docs/live-prefill/answers.jsonl docs/live-prefill/reservations.jsonl "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -m tests.longtext.prefill_live_table)
cmp "$work/summary.csv" docs/live-prefill/summary.csv
python3.12 -B -m unittest tests.longtext.test_prefill_live
python3.12 -B -m tests.longtext.prefill_live
```

The [audit](../tests/longtext/prefill_live_table.py) checks pairing, usage,
reservations and recorded scores. Repeating the paid run requires explicit
`--send` with a new journal path, a configured credential and loopback MCP
Fetch (tested with mcp 2.4.0 and mcp-server-fetch 2026.12.18). The optional
`--keychain` requires a separate local MCPBenchmark bridge used for this run.
Each new run has its own budget. Replaying the logs is sufficient to verify
the arithmetic.

## 中文结论

**建议继续默认关闭。** 10 对常规题中有 4 题没有预先给全所需历史原文，
但仍保留可逆差异。模型 4 次都没有主动补读，答对 3 次。有一题要找
第 5 份的上一份，宿主却提前给了第 5 份，模型直接答成了第 5 份。
全文组答对了这题。另有一题只要当前封签，两组都多给了全部历史封签。
24 份回答的最后一项都符合当前版本，不能据此认定整份回答正确。

把其中两题改成只保留引用后，模型两次都主动补读且答对了，但这两题的
总 token 从 5,296 增至 7,556。补读能力存在，不能指望它兜住所有漏判。

共 12 对、26 次请求，按实际用量与公开标准价合计 **0.23843 美元**。
全文与选择性补齐分别答对 11/12 和 10/12。选择性补齐少用 12.24% 的
token，但缓存输入占比从 57.27% 降至 0，费用反而增加 71.04%。
去掉两对压力题仍贵 44.60%。仅在假设双方都没有缓存折扣时，账面才会
节省 10.76%。累计耗时从 42.762 秒降到 37.434 秒，单题中位数却从
2.4465 秒升到 2.512 秒。一次配对不足以证明稳定提速。

本轮只测了可信测试宿主和一份合成网页的六个版本。下一步先离线验证
相对位置存在歧义时能否保留全文，并按可复用前缀长度评估缓存损失。
在解决这次静默错答之前，不建议扩大付费实验。

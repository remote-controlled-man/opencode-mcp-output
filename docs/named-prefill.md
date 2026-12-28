# Can named sources keep unexpected reads below 3.61%?

[中文结论](#中文结论) · [Research index](research.md) · [Previous cache study](stable-batch.md)

**The final policy passed on the pooled sample by one question. It
missed the target in round three.** Keep the plugin unchanged. There
is a case for a small, paired provider check of the selective policy
if the host can enforce live permissions. A broad rollout or a large
paid trial would be premature.

OpenCode Direct 2.6.6 ran locally. No generative model, paid request,
keychain access or provider cache was used. Historical selection and
the sender are research fixtures. The results measure whether the
requested **complete tool outputs** reach the first packet. A scripted
auditor asks for missing ones. A real model might ask for more, decode
a delta without asking, or silently answer with missing evidence.

## Final test

The full-history baseline and the four alternatives share the same
nine sessions, inputs, tool calls and scripted responses. Positive
values mean savings versus full history. Prices assume 10% of late
batches require one full restart.

| Bank C policy | Unexpected reads / eligible first packets | Unneeded originals sent early | Logical tokens saved | Cost saved at 50% | Cost saved at 90% |
| --- | ---: | ---: | ---: | ---: | ---: |
| Version and checkpoint lookup | 52/231 (22.51%) | 28 | 37.60% | 30.22% | 3.70% |
| Broad backup | 4/209 (1.91%) | 463 | 33.77% | 19.77% | −31.14% |
| **Selective backup** | **8/227 (3.52%)** | **52** | **42.65%** | **35.51%** | **9.80%** |
| Exact IDs supplied by auditor | 0/228 | 0 | 44.60% | 38.42% | 16.21% |

The broad policy prefills up to two recent records and the pinned
checkpoint on many historical cues. The selective policy distinguishes
a field position from a record number, resolves adjacent records and
adds recent originals for narrower relative or unresolved wording.
The last row is a diagnostic control unavailable to a predictor.
The three measured policies made zero full fallbacks in C.

### How close was the result?

| Round, three documents each | First-packet misses | Rate | Tokens saved | Cost saved at 90% |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1/75 | 1.33% | 41.83% | 12.35% |
| 2 | 2/76 | 2.63% | 42.88% | 9.49% |
| 3 | 5/76 | 6.58% | 43.13% | 7.92% |

- **First packets.** Of 252 turns, 18 set up the sessions. Seven
  further turns had no remaining delta after prefill. That leaves
  227 chances to request missing data. One more miss gives 9/227
  (3.96%). Leaving out one session at a time gives 2.99–3.98%.
- **Both stages.** The [earlier 3.61%](stable-batch.md) was a modeled
  break-even rate per eligible stage under one workload. Here 226
  post-tool packets still have an available delta. The host carries
  corrections forward, so the combined rate is 8/453 (1.77%).
  These stages are dependent. The first-packet figure is stricter.
- **Harder subset.** Among the 161 eligible questions actually needing
  a historical delta in full, the rate is 8/161 (4.97%). English
  accounted for 5/117 eligible first packets and Chinese for 3/110.
  Only 182 of the 234 scored turns selected the exact set with neither
  omissions nor surplus. Low late demand alone does not imply precision.
- **Failure examples.** Five misses came from “the newer two of the
  completed files” (template 34). Three came from “它前面紧邻的那一份”
  (41). These are eight occurrences of two patterns. Sessions share
  wording and document structure, so a population rate below 3.61%
  has not been established.

## What was held out

[New documents](../tests/longtext/prefill_capture.py) cover nine topics.
Each round used one changing loopback page via MCP Fetch and two
changing images via Vision OCR, with different widths and spacing.
There were **252 real tool executions** (9 × 28) in fresh OpenCode
sessions. Every edition changed, including both the text and coordinates
on OCR pages. The original CLI harness captured tool calls, transport
and outputs. The [replay](../tests/longtext/prefill_replay.py)
substitutes each bank's questions throughout that bank's history
while holding the source call and scripted final reply fixed.

Each bank has two setup turns per session and 234 scored turns split
among current-only requests, explicit IDs, relative positions and
mixed references. Every task explicitly names the same authorized
source within its session. One record is one completed tool result.
Turn two designates an inspection checkpoint. The latest result is
always read fresh and excluded from historical numbering.

1. [Bank A](../tests/longtext/prefill_cases.py) tested a frozen
   [ordinal parser](../tests/longtext/prefill.py) on 64 new templates.
   It missed 79/230. Cautious retention reduced that to 29/128 but
   fell back 112 times and cost 95.96% more at 90% coverage.
2. [Bank B](../tests/longtext/prefill_holdout.py) tested the new
   [metadata lookup](../tests/longtext/prefill_lookup.py) on 48
   disjoint templates. It missed 12/220 (5.45%) on the first packet,
   or 12/438 (2.74%) across stages. Broad backup got to 2/205
   (0.98%) while costing 33.53% more at 90% coverage.
3. Bank C tested the selective change on another 48 disjoint
   templates, 135 distinct rendered prompts. No C-specific changes
   followed scoring. Both new banks reuse the captures and task
   families. These are authored synthetic challenges with deterministic
   shuffles, not a random sample of production work or an external
   blind evaluation. Comparing the same policy across B and C shows
   how strongly paraphrases affect it.

The predictor sees the named question, completed turn count and,
for metadata policies, previous user statements and edition numbers
observed in authorized tool outputs. It has no access to the current
return, answer key, template ID or future demand. The harness supplies
the per-task historical IDs to the scoring function **after** the
sender freezes the first packet. A changed record still represented
by a delta counts as missing if full text was required. Originals
already in the prefix do not need to be transmitted twice.

## Costs and limits

The [stable batch host](../tests/longtext/stable_batch.py) checks
completed history and the ordered catalog before sending. It appends
the predicted originals in one local tool pair, allows one later
batch of up to six missing IDs and attaches the corrected set to the
post-tool input. Local supplements expire after the task. Persisting
them into future turns would raise costs.

| Final selective replay | Full history | Selective |
| --- | ---: | ---: |
| Logical tokens including expected restarts | 28,020,713 | 16,071,094 |
| Matching input tokens | 27,100,301 | 13,092,552 |
| HTTP bodies and scripted event bytes | 101,919,042 | 55,763,973 |
| Estimated USD at 50% coverage | 79.48 | 51.26 |
| Estimated USD at 90% coverage | 30.70 | 27.69 |
| Estimated USD at 100% coverage | 18.51 | 21.80 |

The virtual dollar totals apply to the entire bank. Actual model
spend was **$0**. Local `o200k_base` counts include the guide, tools,
both inputs, identifiers, repeated history, tool arguments, replies,
late data and fallback. Of 243 required delta occurrences, 231 were
prefilled. The first packet supplied 283 originals including 52 extras.
The eight late batches supplied 12 missing originals and added 223,391
input and 324 output tokens. The failure branch adds a short rejection
and fresh full request and changes the next prefix comparison. We
weight this branch at 10% per missed packet, the [prior assumption](stable-batch.md).
With no restarts, savings at 90% coverage were 10.28%. Forcing a
restart on every miss still saved 5.44%.

Both sides get the same fraction `h` of their own matching adjacent
prefixes at the cached rate. The fixed sensitivity formula in USD is
`(5 × input − 4.5 × h × matching + 30 × output) / 1,000,000`.
The estimated advantage disappears above **94.77%** coverage.
All nine final sessions saved cost at 90% (7.43–14.91%).
If instead each paired session gets the same cached share of *all*
input, capped at the lower available share and 90%, savings are 42.52%.
This artificial control removes the advantage of longer full prefixes.

Blocked title traffic was never forwarded. Charging its entire
248,472-token capture proxy as extra uncached candidate input alone
would leave 41.76% token and 5.75% cost savings at 90% coverage.
The capture proxy uses original title prompts. Wire totals include
request bodies and scripted SSE events, excluding headers and connections.
The separate local replay exchanged 198,846,312 bytes with the helper
for C, shared among policies. Median selective lookup took 17 µs.
Preparing two frames took 10.406 ms at the median. Local verification
and repricing took another 13.900 ms at the median, including alternatives.
No model reasoning, real cache hits, answer quality, billing, network
retries or end-to-end completion times were observed.

## Integrity, access and decision

The capture compared each live output against the actual MCP result.
All 252 edition numbers and every prior output matched. Each C path
had 3,143 reversible changes per stage, or 6,286 across both stages.
The [decoder](../tests/longtext/delta_check.py) checks restored bytes,
and every delivered supplement is checked in order against its local
original. This verifies tool-result fidelity. OCR can misread the page.
An edit after the last tool call is outside the freshness guarantee.

The [grant tests](named-prefill/batch-grants.csv) sent nine valid
batches, denied 63 invalid attempts and prevented 36 stale restarts.
The same trusted sender must check the live issuer and write under
its lock. A deliberately detached permission copy still delivered
9/9 times after revocation. A separate test revoked access before
first prefill and verified zero writes. This is a local authorization
fixture. Never infer a grant from a prompt, source name or edition.
Keep sharing off if the live binding is absent.

**Decision.** A limited paired check could measure actual cache use,
miss detection, incorrect silent answers and latency on the difficult
cases. Include normal questions and full-history controls. First verify
the trusted sending path for that trial. The pooled result alone does
not justify enabling the feature. No plugin behavior changed.

## Reproduction

[Ledger](named-prefill/ledger.csv) · [Nine-session breakdown](named-prefill/sessions.csv)
· [All restart scenarios](named-prefill/summary.csv) · [Tests](../tests/longtext/test_prefill.py)

Python 3.12 can regenerate the two result tables offline from the
published ledger. Each row is a paired question and policy. Count
shared preparation and baseline columns once per question within a
bank. `front` and `back` are the two primary inputs, `extra_*` the
observed scripted correction and `reset_*` the full restart branch.
`wrong` is a percentage conditional on a late read.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/named-prefill/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.prefill_table)
for table in sessions summary; do
  cmp "$work/$table.csv" "docs/named-prefill/$table.csv"
done
```

For new local captures, use the [prior macOS setup](session-state.md#reproduce-locally)
and the same isolated Fetch and Vision fixtures. Run in a temporary
capture root with the checkout on `PYTHONPATH`, `PLUGIN_DIR` pointing at
the checkout and the bundled `local.mjs` present. Use an empty home and
no credentials. Set `LAB_INDEPENDENT=1 LAB_CAPPED=1 LAB_LOCAL_HISTORY=1`
and `OPENCODE_EXPECT_VERSION=2.6.6`. The following makes new tables
in that temporary root. IDs, paths, helper timings and OCR may vary.

```sh
set -eu
for case_name in web_long json_long json_spaced; do
  for trial in 1 2 3; do
    python3.12 -B -m tests.longtext.prefill_capture "$case_name" "$trial"
  done
done
python3.12 -B -m tests.longtext.stable_probe
for bank in A B C; do
  for case_name in web_long json_long json_spaced; do
    python3.12 -B -m tests.longtext.prefill_replay "$case_name" "$bank"
  done
done
awk 'FNR>1 || NR==1' {A,B,C}-{web_long,json_long,json_spaced}.csv > ledger.csv
python3.12 -B -S -m tests.longtext.prefill_table
```

## 中文结论

**最终检验集首次漏判 8/227，约 3.52%，刚好低于目标。** 前后两阶段合并为
8/453，约 1.77%。单看确实需要补齐历史原文的可补读问题，漏判率为
8/161，约 4.97%。第三轮为 5/76，约 6.58%。样本复用了相同题型和文档，
目前没有证据表明长期都能低于 3.61%。

按补读中一成需要重来的情景计，选择性补齐节省 42.65% 的逻辑 token
和 45.29% 的请求及响应正文流量。九成可匹配前缀命中时估算费用省 9.80%，
全部命中时反而贵 17.81%。多带备用记录能把首次漏判降到 1.91%，
但九成命中时会贵 31.14%。

本地 252 次真实工具调用均核对了当次版本。可逆恢复以工具实际返回值
为准。实时授权失效时阻止发送，只持有独立权限副本时仍会漏掉撤权。
保留默认关闭。若能在可信宿主内运行，值得小规模配对验证真实缓存、
漏答和耗时。本次未调用付费模型，实际模型支出为零。

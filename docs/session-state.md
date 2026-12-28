# What does an OpenCode continuation actually save?

[中文结论](#中文结论) · [Research index](research.md) · [Previous delivery experiment](continuation.md)

**Keep the current defaults and skip a paid six-read trial.** OpenCode
2.6.6 already saved 44.82% of upload bytes on the tested OpenAI route.
The reconstructed token totals differed by less than 0.1%. When the
task requires six additional model turns to recover omitted originals,
even an optimistic cache discount did not pay for those turns in the
broad stress test. No model ran and no API charges were incurred.

## What the endpoint can reuse

| Mechanism | What survives | What still matters |
| --- | --- | --- |
| [OpenCode session](https://opencode.ai/docs/cli/) and [provider transport](https://opencode.ai/docs/providers/) | Local history and, on supported routes, a socket across steps | A resumed local dialogue can still send full requests. Test the chosen transport and hooks. |
| [Responses chaining](https://developers.openai.com/api/docs/guides/conversation-state) | A response ID points to prior context | Earlier inputs still count toward input billing. Sending fewer bytes alone establishes no discount. |
| [Responses WebSocket](https://developers.openai.com/api/docs/guides/websocket-mode) | A live connection can retain recent responses even with `store:false` | An unavailable parent may require replay. Keep recovery material locally. |
| [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) | A matching prefix can reuse computation | HTTP can also benefit. Measure `usage.input_tokens_details.cached_tokens` independently of response IDs. |
| [Conversations](https://developers.openai.com/api/docs/guides/your-data/) and [compaction](https://developers.openai.com/api/docs/guides/compaction) | Conversations may retain data until deletion. Compaction carries selected state into fewer tokens. | Persistent state changes retention. An opaque compacted item offers no byte-for-byte restore guarantee. Neither is needed here. |

## Native transport, three rounds per route

The [loopback probe](../tests/longtext/session_probe.py) ran unmodified
OpenCode Direct with Replyfold, a local eight-page MCP fixture and
scripted Responses events. Each successful run extracted once and used
the plugin's real `mcp_output_read` six times. The receiver compared
every page and all earlier tool outputs and call IDs, including after
recovery. The first extraction expanded the tool catalog from 12 to 13
entries. The six subsequent requests each carried just one input item
and the full tool list on the normal socket.

[Measured bodies](session-state/native.csv) include title calls,
failed attempts and replies. The unit is uncompressed application bytes,
excluding HTTP headers, framing, TLS, compression and handshakes.
Tokens include scripted outputs. They are local serialization estimates.

| Route without forced refresh | Upload | Download | Upload saved vs HTTP | Logical tokens |
| --- | ---: | ---: | ---: | ---: |
| Explicit HTTP | 860,169 | 48,282 | — | 218,094 |
| Transport omitted | 474,675 | 42,333 | 44.82% | 218,050 |
| Explicit WebSocket | 474,675 | 42,333 | 44.82% | 217,954 |
| Close after first page | 526,053 | 42,333 | 38.84% | 218,114 |
| Return `previous_response_not_found` on second page | 576,309 | 42,777 | 33.00% | 218,118 |

Including replies, the normal socket saved **43.09%**. Tool definitions
alone still took 328,953 upload bytes. All 18 ordinary socket page
results referenced their predecessor. After a disconnect or failed
lookup the next successful step sent eight items, then returned to
one-item updates. Independent temporary paths and references vary, so
the small token differences cannot establish a compute saving.

**Forced refresh needs its own control.** With `currentFile.refresh`
set to `openai-http`, all three explicit HTTP trials completed, uploading
838,251 bytes. Both automatic transport and explicit WebSocket stopped
in [the existing guard](../refresh.mjs) on all six attempts. Only the
auxiliary title requests reached the mock. The plugin's session hook
cannot enforce refresh on that route. Keep [explicit HTTP](guide.md#require-a-local-refresh-before-answering).
This result applies to the pinned CLI, local base URL, dummy API-key
authentication and these hooks. Other providers and sign-in methods
can choose different routes.

## What if sharing creates extra reads?

The native comparison kept the work fixed. This second comparison asks
whether omitting historical originals pays for extra work. Eighteen
HTTP capture sessions used three topics, two source styles, Fetch on
changing HTML and Vision OCR on two shifting layouts. Each session
had 28 questions, giving 504 tool executions and 1,008 before/after
stages. The listed variant adds explicit historical requests to these same
captures. Both variants form a paired replay.

The [replay](../tests/longtext/session_frames.py) starts a fresh
Responses-shaped lane per eligible stage. It uses the existing reversible
planner, includes known originals up front, and adds a strict historical
reader. Admission reserves the six largest marginal call/result pairs
and call outputs, before seeing late demand. That reserve deliberately
leaves prefix reprocessing to the measurement. A rejected stage sends
full input. For late demand the costliest original replacements go first.
The peer rebuilds every resulting context from the parent and new item.
There is no production WebSocket adapter in this experiment.

**Savings relative to one complete request per stage** are positive
when the candidate spends less. Base stress applies to every admitted
stage. Listed stress applies only on the specified list turns.

| Late reads | Base token saving | Losing base sessions | Base upload saving | Listed token saving |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 31.21% | 0/18 | 33.23% | 23.11% |
| 1 | 1.02% | 7/18 | 21.36% | 13.24% |
| 2 | −31.71% | 18/18 | 9.49% | 2.69% |
| 3 | −67.01% | 18/18 | −2.38% | −8.53% |
| 6 | −188.23% | 18/18 | −37.99% | −46.24% |

At six, the socket saved **48.46%** of uploads against repeating the
*same six-step workflow* in full. That workflow still uploaded
278,952,324 bytes against 202,158,084 for full history with no repairs.
Repeated tool lists accounted for 113,102,928 repair bytes. Additional
scripted server events added 4,662,152 download bytes. Losing the parent
on the second read pushed uploads to 339,298,836 bytes and added 462
failed exchanges. We include the failed delta, the measured 148-byte
error and a cold full replay. We assume no generation or billable input
on the rejected attempt. A new connection can have further costs.

## Cache and price sensitivity

The [meter](../tests/longtext/session_table.py) uses `o200k_base` on
the complete serialized instructions, tools and reconstructed input.
Each chained input includes earlier calls and results. Each new function
call also costs output tokens when generated. The base full-history
run counts 55,339,514 input and 28,392 scripted output tokens. The
candidate starts at 38,061,957 input. Six reads at 462 stages add
121,397,219 input and 97,020 output tokens across 2,772 extra generations.
The 112,904,636 repeated input tokens are part of that input total.
The long replay counts extra server events. Common final events cancel
between arms. Config fields and IDs are included in upload bytes. The
token proxy counts model-visible history, tool definitions, instructions
and scripted call content. It excludes transport headers and response
metadata.
Title attempts were blocked at the local relay in these long sessions.
Even charging all 495,600 title proxy tokens to sharing alone would
leave 30.31% at zero reads and 0.13% at one.

[GPT-5.5 standard rates](https://developers.openai.com/api/docs/models/gpt-5.5)
used here are $5 per million input tokens, $0.50 cached and $30 output.
These are hypothetical prices for the whole corpus. The experiment
spent **$0**. It cannot observe cache hits, reasoning tokens, exact
provider serialization, answer quality, generation time or GPU work.

| Base assumptions | Full history | Sharing | Saving |
| --- | ---: | ---: | ---: |
| No reads, cold | $277.55 | $191.16 | 31.13% |
| No reads, half of adjacent matching prefixes cached on both sides | $157.06 | $152.58 | 2.86% |
| Six reads, cold | $277.55 | $801.06 | −188.62% |
| Six reads, every previous input cached on repairs only | $277.55 | $292.99 | −5.56% |
| Six reads, same optimistic discount but second read loses state | $277.55 | $368.11 | −32.63% |

Two cache scenarios explain the range.

1. **Repair discount alone** (`warm=0`). Only the immediately preceding
   input of a repair can receive the modeled discount. At two base reads
   it needs 61.58% coverage to break even. At six it needs 103.04%.
   Listed stress only hits 123 stages. It can save 12.22% at six if all
   repair prefixes hit and primary requests are cold.
2. **Both policies can reuse earlier requests** (`warm=1`). We credit
   matching whole leading items on adjacent stages only when the model,
   tools, instructions and cache key match. We subtract two tokens for
   closing syntax. The proxy finds 53.55M potentially reusable tokens
   for the full base path and 17.15M for sharing. Changing the reader
   catalog or rewriting history can destroy that advantage. Even with
   zero repairs the price advantage disappears when 52.74% of these
   modeled matches hit on both sides. This is a sensitivity threshold.
   Actual cache boundaries, routing, partial matches, older prefixes and
   the cost of cache writes can differ.

**What if the host also keeps repairs in later turns?** The main replay
isolates late reads to one stage. As a stress bound, retain every repair
pair without compaction. Within each session, start a counter at zero.
For each stage, charge that counter on the initial input and each
successful repair, then increase it by the last repaired input size
minus the stage's initial size, or zero without repairs. Holding the
schedule fixed adds 43,455,519 logical input tokens for one base read
per admitted stage and 824,056,218 for six. This additive proxy ignores
token boundaries and context limits. A real host may compact or stop
earlier. Keeping a recoverable local copy outside visible history is
important even on a live socket.

**Decision.** Skip a paid experiment on serial recovery. First keep the
tool catalog and past items stable, then compare a single batch against
the full-history control under the same permissions. A small paid test
would be informative once recovery works with forced refresh and the
paired cache sensitivity still shows a margin. Measure both paths'
cached inputs, outputs, errors, task accuracy and elapsed time together.

## Integrity and security limits

- The [decoder](session-state/decode.csv) and [ledger](session-state/ledger.csv)
  cover byte equality, 43,497 delta occurrences in candidate and control
  checks, 5,040 independently verified late originals across both variants,
  and 306 field checks in the capture audit including permission fixtures.
  The latest result remained the current tool's output. Only 52 of 336
  [OCR results](session-state/documents.csv) matched their printed page
  after whitespace normalization. Lossless transport preserves OCR errors.
  Edits after tool execution remain outside the freshness guarantee.
- Each lane binds a live grant to the frozen stage, checks the parent,
  limits requests to outstanding historical IDs, verifies the digest and
  holds authorization through dispatch, including restart. A changed
  document requires a new authorized stage. A response ID grants no
  access. A new context cannot retract data already delivered.
- All 12 [dispatch probes](session-state/dispatch.csv) stopped further
  sends after revocation. Nine [fixture groups](session-state/delivery.csv)
  blocked all 45 missing, mismatched, replaced, disconnected or silently
  revoked bindings. Deliberately consulting an isolated old grant leaked
  all nine test packets. These controls exercise a local authority.
  Native OpenCode has not demonstrated this guarantee over WebSocket.
- Local analysis exchanged 962,935,657 bytes between test processes
  including alternative packets. Median planning took 2.57 ms. Auditing
  an admitted stage took 111 ms at the median including six expansions,
  tokenization and verification. These are offline costs, separate from
  application uploads and model latency.

## Reproduce locally

The [native requests](session-state/native.csv) and [numeric ledger](session-state/ledger.csv)
exclude original text, IDs, paths and tickets. Each space-separated
`reads` entry contains cumulative input tokens, new tool-call output
tokens, incremental upload bytes, equivalent full upload bytes and
scripted event bytes. [Trials](session-state/trials.csv),
[totals](session-state/summary.csv) and [price scenarios](session-state/prices.csv)
are reproducible offline from the ledger with Python 3.12.

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
cp docs/session-state/ledger.csv "$work/"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -S -m tests.longtext.session_table)
for table in trials summary prices; do
  cmp "$work/$table.csv" "docs/session-state/$table.csv"
done
```

For a new native capture, use a clean checkout with Node 24,
`@opencode/cli@2.6.6` on PATH, `@opencode/plugin@2.6.6` available
to the checkout, Python 3.12, `aiohttp==3.13.3` and `tiktoken==0.12.0`
with the two local encoding tables. Run from the repository root.
The fixture binds only to loopback. Repeated runs vary in paths and IDs.

```sh
export OPENCODE_EXPECT_VERSION=2.6.6
work=$(mktemp -d)
repo="$PWD"
(cd "$work" && PYTHONPATH="$repo" python3.12 -B -m tests.longtext.session_probe)
head "$work/native.csv"
```

To recapture the long fixtures, run the [OpenCode capture](../tests/longtext/native_share.py)
with `LAB_INDEPENDENT=1 LAB_CAPPED=1 LAB_LOCAL_HISTORY=1`.
Use both `source_clear` and `source_anon` for 28 questions on each
of `web_long`, `json_long` and `json_spaced` in trials 1–3. Include
the nine-turn `auth`/`source_access` controls, `signal_primary` and
`owner_probe --source-web`. After `inline_capture audit`, run
`tests.longtext.session_frames` once per case, then
`tests.longtext.dependency_frames delivery`. These captures require
the local Fetch and macOS Vision fixtures. The arithmetic above
does not need those tools or raw prompts.

## 中文结论

**先不付费验证连续补读，插件默认行为保持不变。** OpenCode 2.6.6
在本地 OpenAI 路由上已经能用 WebSocket 续接。三轮每轮补六页，
上传少 44.82%，连响应一起算少 43.09%。断线后上传仍少 38.84%，
响应 ID 失效后少 33.00%。重建上下文后，逻辑 token 总量相差不到
0.1%。启用强制刷新时须明确选择 HTTP。省略传输设置或指定
WebSocket 都会触发插件保护，不能据此认定原生路径具备撤权保障。

三轮 Fetch 和 Vision OCR 共执行 504 次。普通组无需补读时节省
31.21% 的逻辑 token。每个共享阶段补一次仅省 1.02%，18 个会话中
7 个亏损。补两次多用 31.71%，补六次多用 188.23%。只在点名历史
的任务上补读时，补两次仍省 2.69%，补三次多用 8.53%。

即使只给补读方历史输入全额缓存折扣，普通组六次补读仍贵 5.56%。
同时考虑全文对照也能复用前缀时，无补读的费用优势也会缩小。
两边各有一半相邻可匹配前缀命中时，普通组只省 2.86%。
这些都是本地情景测算，实际模型支出为零。下一步优先验证稳定工具
目录和一次批量补齐，并保留发送前权限校验。

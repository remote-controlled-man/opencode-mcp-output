# Study 7 · Where a page range saves money on GPT-5.5

In 30 paired tasks, asking for one exact page range used **19.91% fewer
tokens** and cost **37.46% less** at observed cache rates than supplying
the full document. It also took **53.31% longer** in aggregate. The
range arm was faster only twice. Use a range when skipping a large
amount of text matters more than a second round trip.

[All 30 pairs](live-tables.md) · [Public evidence](../evidence/live.jsonl) ·
[Runner](../tests/longtext/live_run.py) · [Offline scoring](../tests/longtext/live.py)

## Direct measurements

On 2026-12-22 UTC we completed 90 Responses requests in 60 sessions
using `gpt-5.5-2026-04-23`. The API reported 2,302,100 input tokens
including 523,264 cached, plus 7,014 output tokens. Applying the
[standard text rates](https://developers.openai.com/api/docs/models/gpt-5.5)
gives **$9.366232** across both arms. Total measured session time
was 357.904 seconds. The cap was 90 attempts and $15. Every request
completed, including the one that returned a wrong answer.

| Delivery | Exact tasks | Tags in position | Requests | Tokens | Cached input | USD | Total s | Median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full document | 29/30 | 1,325/1,326 | 30 | 1,282,202 | 160,000 | 5.762560 | 141.290 | 4.8160 |
| One range | 30/30 | 1,326/1,326 | 60 | 1,026,912 | 363,264 | 3.603672 | 216.614 | 6.8645 |

On the 50K/90% task the full-document answer gave 420 instead of 603
at position 88 of 90. The source digest matched and the other 89 tags
were in the right positions. The range answer was exact. A single
disagreement cannot establish that one route is more accurate.

Among the 29 pairs where both answers were exact, a range saved tokens
in 17, cost less in 23 and finished sooner in two. The median paired
time penalty was **2.480 seconds** across all 30 pairs. At 100K/10%
the range reduced cost from $0.505488 to $0.072708 and increased time
from 4.800 to 5.900 seconds. At 100K/100% it cost $0.008139 more and
added 2.729 seconds.

## What changed the crossing?

These are the **first tested wins** with both answers exact. They
bracket the crossing only on this grid. A win at 5K leaves the lower
boundary unknown. The complete table includes every win and loss.

| Requested pages | Fewer tokens | Lower cost without cache discounts | Lower cost with reported hits |
| ---: | ---: | ---: | ---: |
| 1% | 10K | 10K | 5K |
| 10% | 10K | 10K | 5K |
| 50% | 20K | 20K | 10K |
| 90% | 100K | 100K | 22K |
| 100% | None | None | None |

With no cache discounts, a useful approximation in this catalog is
`document tokens × (1 − read fraction) > 8,646`. For each pair we
added the nominal skipped tokens back to the range-minus-full cost
difference expressed in $5-per-million input-token units. The median
residual was 8,646 (8,628–8,673). Counting tokens without price weights
gave 8,431 (8,423–8,443). The [earlier local estimate](scale.md)
was 10,635 input-token equivalents. That study counted serialized
JSON items locally and included a scripted initial source-selection
turn. Here the common initial turn runs locally and we use provider
usage for subsequent calls. For example, the 30K/1% full request
reported 38,078 input tokens, about 8K above the document itself.

At the reported cache rates, seven pairs switched from a higher to
a lower price for the range. For example, at 5K/10% the range used
3,943 extra tokens. It received 13,696 cached input tokens across two
calls versus 5,888 for the full document. The price fell from $0.039704
to $0.025433. Without discounts the same usage would cost $0.066200
and $0.087065, respectively. The range took 10.725 seconds versus
3.043 seconds for the full document.

Across the whole grid, 83 of 90 calls reported cache hits, including
53 of the 60 first paid calls. Repricing all tokens without discounts
narrows the savings from 37.46% to 19.19%. The observed hits are
specific to this run. A different catalog, prompt prefix, workload or
provider can move the price boundary substantially.

## How the existing plugin policy would have performed

We used the [recorded v0.6.0 decisions](../evidence/scale.jsonl) for the
same documents to select one **whole** measured session per pair. We
kept its answer, cache hits, cost and elapsed time, even when it lost.
These are retrospective estimates. They add no paid requests and do
not predict how a different request order would affect the cache.

| Policy | Reads | Exact | Tokens | USD | Total s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Auto, always forecast a 50% read | 14 | 30/30 | 1,001,532 | 3.946843 | 174.882 |
| Hint, supply the true page share | 9 | 29/30 | 965,505 | 3.953191 | 158.507 |

Auto saved 21.89% of tokens and 31.51% in estimated cost versus full
delivery while taking 23.78% longer. Hint used the fewest tokens but
selected the failed full answer at 50K/90%. Both policies spent more
than always using one range with this cache history. Auto matched the
lower-priced arm in only 14 of 30 pairs, even though it captured large
savings on the biggest sparse reads.

The current per-tool allowance of 49,152 bytes is conservative for
these synthetic documents at about 4.5 bytes per token. The measured
cold overhead suggests about 39,000 bytes **for this catalog and this
text density**. We kept the plugin defaults unchanged. A fresh
workload with independent cache routing, natural documents, repeated
trials and autonomous read choices is needed before changing them.
For a latency-sensitive workflow, prefer inline delivery when it fits
or select a known target at the source.

## Protocol

We used the [Study 6 generator and delivery checks](scale.md) unchanged.
Each public synthetic JSON document contains 100 equal-token page strings.
Each page carries a label and one distinct three-digit tag amid unrelated
words. For each size and share, the generator fixes the document, answer
key and contiguous range before the model sees the prompt. K denotes
1,000 nominal tokens. The compact document adds four tokens under
`o200k_base`. A 10% task requires all ten requested tags in order.

The [prespecified grid](../tests/longtext/live.py) contains 30 of the 55
local pairs. It includes both sides of the three earlier cold-cost
crossings, larger documents through 100K and near-full reads. Each
fraction has a different set of tested sizes. We shuffled pairs with
seed 29, kept each pair adjacent and alternated which arm ran first.
There was one trial per arm and cell, without answer retries.

1. Start OpenCode 2.6.6 Direct on macOS arm64 with an isolated home and a
   local stdio source. The source call is scripted in both arms. The
   model receives the actual resulting OpenCode messages and tool catalog
   after local path normalization and removal of item IDs. The common
   source-selection turn is timed locally and **has no paid request**.
2. **Eager** supplies the entire document. One Responses API request
   asks for the answer with tool use disabled.
3. **Range** starts with the plugin directory. The first request
   [forces the reader function](https://developers.openai.com/api/docs/guides/function-calling/)
   and specifies the exact page range. The harness accepts only the
   matching ref, path, offset and count. No other model action runs.
   OpenCode executes that read. The next request includes the history
   and verified range output with tool use disabled. Both requests
   count toward cost and time.
4. The endpoint streams the model answer back into OpenCode. Score
   against the generator key after checking the serialized document
   or slice digest, reader arguments, call IDs and turn counts.
   **Exact** requires a completed response with just the requested JSON
   object, integer types and every tag in order. **Tags** counts
   correct positions separately. Extra fields or trailing values can
   fail exact match even when all target positions are correct.

The [live runner](../tests/longtext/live_run.py) uses `gpt-5.5`, default
service tier, reasoning effort `none`, `store: false`, a fresh routing key
per session and a 512-token output cap per request. Tool definitions
remain in the prompt even when execution is disabled. The source and
reader limits were raised to 1,048,576 and 524,288 bytes respectively
in the test configuration only. The [default host limits](scale.md#deployment-limits)
can truncate results before the plugin gets them. The experiment
requires one complete read. It does not include chunk chains.

The study controls read share. The model produces the reader call and
answer, while the protocol fixes the range. [Study 5](choice.md)
covers autonomous selection on other data and a smaller catalog.

## Accounting and timing

We sum every request's reported input and output tokens, counting
cached input once. At the published [GPT-5.5 standard text prices](https://developers.openai.com/api/docs/models/gpt-5.5)
the estimate in US dollars is

```text
(5 × (input − cached) + 0.50 × cached + 30 × output) / 1,000,000
```

The runner stops on a non-default tier or separate cache-write charge.
Cold USD recomputes that expression with cached set to zero, holding
outputs fixed. It is a sensitivity calculation. There was no second
cold run. Measured cache hits can also occur on the first call of a
fresh session. A [prompt cache key](https://developers.openai.com/api/docs/guides/prompt-caching/)
helps routing and cannot guarantee a particular hit rate. Shared catalog
prefixes and serial order can affect realized discounts. The estimate
uses API usage, without account credits, contract rates, taxes or
invoice reconciliation.

Wall time starts at driver entry and ends after CLI exit and local
server shutdown. It includes the source, plugin, follow-up, API calls
and local processing. API step time covers the metered request, including
the budget guard, transport and response handling. Credential access,
fixture generation, offline scoring and publication are excluded. No
parallel trials were used. One time observation per cell cannot establish
a latency distribution for that task.

## Reproduce

Build the tables without OpenCode or a key using Python 3.12. The first
tokenizer setup may need a network connection.

```sh
python3 -m pip install tiktoken==0.12.0
python3 -B -m unittest tests.longtext.test_live
work="$(mktemp -d)"
python3 -B -m tests.longtext.live > "$work/live.md"
diff -u docs/live-tables.md "$work/live.md"
```

For a fresh run install the [pinned OpenCode CLI](compatibility.md#run-one-version)
and keep the default plugin checkout. Run from the repository root
with the same Python environment. The local simulation exercises the
request path with placeholder answers. The scorer rejects these rows.

```sh
export OPENCODE_EXPECT_VERSION=2.6.6
work="$(mktemp -d)"
python3 -B -m tests.longtext.live_run "$work/simulation.jsonl"
```

**Optional paid reproduction.** The next commands submit the synthetic
tasks and isolated OpenCode messages and tool definitions to OpenAI.
Set `OPENAI_API_KEY` securely in the launching environment, or use
`--keychain` with the existing macOS benchmark entry. The local CLI
receives only a fixture key. Each invocation has its own ceiling of
90 attempts and $15 at the listed rates. The meter reserves
`2 × serialized request tokens + 2,048` uncached input tokens and the
maximum output before each call, then replaces that reserve with
usage-based cost after success. It leaves an outstanding reservation
on interruption. The guard is a client-side estimate. A new invocation
starts a new budget. Check any private ledger before retrying.

```sh
python3 -B -m tests.longtext.live_run "$work/paid.jsonl" --send
python3 -B -m tests.longtext.live "$work/paid.jsonl" > "$work/paid.md"
```

The evidence stores answers, timing, usage, synthetic tool calls,
catalog token lengths and payload digests. It omits keys, headers,
complete developer prompts and provider identifiers. CI only checks
the committed observations and offline tests. New model runs may
differ in accuracy, model snapshot, cache behavior and latency.

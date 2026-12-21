# What does a follow-up read cost after prompt caching?

[Configure the reader](../README.md#reduce-follow-up-requests) · [Previous study](on-demand.md) · [API usage](usage-tables.md) · [Local counts](cache-tables.md) · [Reproduce](#reproduce)

## Study 4 · Two targets in one result

**Follow-up.** [Study 5](choice.md) lets the model select reads and
answer questions. Eager delivery cost less overall on those six tasks.
The two studies use different prompts, tasks and decision rules.

**When the target is predictable, put it in the first result.** On two
GPT-5.5 replays, previewing a field and a slice with a stable reader
definition saved 49.56% of total tokens and 28.94% of the estimated charge
against two separate reads. Against simply sending the reversible result,
the savings were 9.11% and 13.91%. A preview keeps the reference for
later reads. Its cost recurs even if the model ignores those fields.

**When the targets emerge later, request them together.** Keeping the
reader visible and batching both selections saved 24.07% of tokens and
14.73% of the charge versus separate reads. It still cost 3.30% more than
sending the reversible result. Batching alone removed a request in both
cases, but cache hits were uneven. None of these settings is a universal
default.

## Measurements from OpenAI

Two representative inputs cover different catalogs and routes. English
Vision OCR in Code Mode needs the image width and the first three lines.
PDF Reader in Direct mode needs the total page count and the first page
record of a three-page document. Both targets come from one source call.
The first field is outside the slice, so inspecting the slice alone does
not supply both values. Directories retain access to the entire original
JSON as long as the session record remains intact.

| Strategy | Requests | Input + output | Cached input | Replay USD | Change vs serial | With scripted calls¹ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Send reversible result (`eager`) | 4 | 31,105 | 12,032 | 0.101881 | −17.46% | 0.104131 |
| Separate reads (`serial`) | 8 | 56,050 | 35,072 | 0.123426 | baseline | 0.128406 |
| One reader call (`batch`) | 6 | 42,274 | 18,944 | 0.126872 | +2.79% | 0.131372 |
| Stable reader + batch | 6 | 42,557 | 24,064 | 0.105247 | −14.73% | 0.109657 |
| Preview in directory | 4 | 28,094 | 1,408 | 0.134634 | +9.08% | 0.136884 |
| Stable reader + preview | 4 | 28,270 | 12,032 | 0.087706 | −28.94% | 0.089956 |

¹ The API replay uses short acknowledgments. For the last column, retain
the observed inputs, cache hits and final reply of each session. Replace
each intermediate acknowledgment with the `o200k_base` estimate of the
scripted tool name plus arguments or program, charged at the output rate.
Under that assumption, serial uses 56,216 tokens, stable batch 42,704
and stable preview 28,345. Estimated savings against serial are 14.60%
and 29.94% in dollars. The input already includes all prior calls and
results. A real agent could use different arguments, reasoning or more
rounds. This adjustment is a sensitivity check.

### Accounting and uncertainty

The 32 successful requests returned 228,190 input tokens, including
103,552 cached (45.38%), and 160 output tokens. At standard
[GPT-5.5 text prices](https://developers.openai.com/api/docs/models/gpt-5.5)
in USD per million tokens, the calculation is

```text
USD = (5 × (input − cached) + 0.50 × cached + 30 × output) / 1,000,000
```

The combined estimate is **$0.679766**. Pricing the same requests with
zero cache hits gives $1.145750. The difference is $0.465984 (40.67%).
Cache discounts change dollars without removing any input tokens. These
are usage-based estimates. They exclude account-specific rates, taxes
and non-model costs. No invoice was available. No request reached the
long-context threshold. Two authentication failures before collection
returned no usage and are excluded from these totals.

The [per-request records](usage-tables.md) expose a confound. Despite a
fresh routing key per case and strategy, the very first OCR batch request
reported 4,480 cached tokens and the first serial PDF request reported
7,552. If we charge every first request at full price and leave later
hits unchanged, serial becomes $0.157410 and batch $0.147032. That
reverses the observed 2.79% increase into a 6.59% reduction. This is a
repricing exercise. It cannot predict what would happen in a cold run.
Even stable batch cost slightly more than serial on the PDF alone
($0.057457 vs $0.056882).

[Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching/)
depends on a matching prefix and routing. A stable tool definition removes
one possible source of change. The plugin leaves cache keys and retention
to the client and provider. A routing key does not establish isolation.
There was one run per pair, in table order within each case, with no
randomization or repeated sampling. We cannot attribute a particular
cache hit to this plugin, predict a production hit rate, or infer
answer quality or latency.

### What the API received

We captured new OpenCode 2.6.6 request sequences with the same local
driver used below, then replayed the isolated tool catalogs and input
histories through the Responses API. The returned snapshot was
`gpt-5.5-2026-04-23`. The replay stripped item IDs, normalized macOS
temporary working paths, set a new `prompt_cache_key` per sequence,
and supplied a fixed request for an OK response. Each step used
`store: false`, `tool_choice: "none"`, reasoning effort `none` and
a 32-token output cap. No model-suggested tools ran. Subsequent requests
use scripted history from the real CLI, independent of each API reply.
This measures provider accounting on controlled histories. It does not
test autonomous tool choice.

[Public usage records](../evidence/usage.jsonl) retain the model, status,
`usage.input_tokens`, `usage.input_tokens_details.cached_tokens`,
`usage.output_tokens` and the next scripted call where applicable.
Raw prompts, routing keys, response IDs, headers and credentials are
excluded. The read references in the scripts identify synthetic,
temporary test records.

## Local comparison across 12 cases

We replayed the [recorded replies](../evidence/internal.jsonl) from
[Study 2](internal.md) through stdio. These are two OCR languages and
four PDF variants, each in Direct and Code Mode. The recorded values
and key order stay fixed. No new OCR or document extraction ran.
The tool calls, schemas, warnings and returned values are checked
against the recorded cases. The local scripted endpoint captured
**96 sessions, 272 main-loop requests and 80 reader calls**. Each
session made exactly one source call.

| Plan | Requests | Estimated total tokens | Change vs serial | USD with no hits | USD with 50% of matched prefix cached |
| --- | ---: | ---: | ---: | ---: | ---: |
| eager | 24 | 210,977 | −43.62% | 1.068010 | 0.848482 |
| serial | 44 | 374,183 | baseline | 1.897840 | 1.420511 |
| stable-serial | 44 | 375,885 | +0.45% | 1.906600 | 1.303825 |
| batch | 34 | 290,220 | −22.44% | 1.474550 | 1.186298 |
| stable-batch | 34 | 293,070 | −21.68% | 1.489050 | 1.073180 |
| preview | 24 | 203,300 | −45.67% | 1.029625 | 0.907929 |
| stable-preview | 24 | 205,213 | −45.16% | 1.039190 | 0.816494 |
| stable-batch-full | 44 | 404,760 | +8.17% | 2.053175 | 1.434540 |

- `eager` uses v0.3.0 with deduplication and reversible full text.
  `serial` uses v0.4.0 with on-demand reads for the same tools. The
  remaining plans use v0.5.0. `stable-` retains the reader definition
  from the first request. `batch` sends both selectors in one reader
  call. `preview` sends them with the directory and needs no reader
  call. The two short PDF cases never need reads. In both one-page PDF
  previews, the preview left too little net space saving and the normal
  result passed through. Eight of twelve cases emitted a preview.
- `stable-batch-full` also asks for the complete JSON after each eligible
  batch and verifies it against the original. It needs 91.85% more tokens
  than eager. If full recovery is routine, send the result up front.
  Large chunked reads can cost additional rounds. These samples fit in
  a single full read.
- [Study 3](on-demand.md) used a field inside the requested slice.
  The new task selects two distinct targets. Compare plans within each
  study. Case totals can vary with reference text, order and CLI context.

### How the local estimate works

Count each observed tool definition and input item as compact JSON with
`o200k_base` on every request, including previous calls and outputs.
Add the scripted names and argument strings or programs once as generated
text. Exclude final acknowledgments, API framing, hidden reasoning,
unrelated title generation and any work outside the main loop. Simply
reusing the same local session does not remove repeated prompt tokens.

For each request after the first, compare tools in observed order,
then input items, with the immediately preceding request. Stop at the
first unequal serialized item. The [local records](../evidence/cache.jsonl)
store per-session slot IDs and lengths for identical context items,
plus the reader definition and scripted history. This avoids publishing
full prompts. Treat 0%, 50% or 100% of that matched prefix as discounted
in [the scenario table](cache-tables.md). These scenarios omit partial
item matches, provider-specific ordering, cache granularity and routing.
The matched length estimates repeated text locally. The live and local tables cover different runs and scopes.
Do not add them.

## Reproduce

From the v0.5.0 checkout, use Python 3.12 and Node 24. The published
tables need no model key. The first tokenizer download may use the network.

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -m venv "$work/venv"
. "$work/venv/bin/activate"
python -m pip install tiktoken==0.12.0
python -B -m unittest tests.longtext.test_cache
python -B -m tests.longtext.cache_cost > "$work/local.md"
diff -u docs/cache-tables.md "$work/local.md"
python -B -m tests.longtext.usage_table > "$work/usage.md"
diff -u docs/usage-tables.md "$work/usage.md"
```

To collect new local trials, first follow [the CLI setup](compatibility.md#run-one-version)
for 2.6.6. Continue in the same shell and keep the virtual environment
active. These commands use a loopback endpoint.

```sh
export OPENCODE_EXPECT_VERSION=2.6.6
export EAGER_DIR="$work/eager" SERIAL_DIR="$work/serial"
url=https://github.com/remote-controlled-man/opencode-mcp-output.git
git clone --depth 1 --branch v0.3.0 "$url" "$EAGER_DIR"
git clone --depth 1 --branch v0.4.0 "$url" "$SERIAL_DIR"
python -B -m tests.longtext.cache_run "$work/trials"
python -B -m tests.longtext.records "$work/trials" > "$work/cache.jsonl"
python -B -m tests.longtext.cache_cost "$work/cache.jsonl"
```

### Optional paid replay

Prepare the 32 requests locally first. Keep the file private and review
all prompts, paths and tool definitions before sending. The local-data
checks are limited. Never substitute a real project session.

```sh
python -B -m tests.longtext.usage "$work/requests.jsonl"
```

The next block **spends money**. Confirm current prices and supply
`OPENAI_API_KEY` through a trusted secret manager only for the send step.
On macOS, you can instead append `--keychain` to the command with
`--send` to read a preconfigured generic password under service
`opencode-mcp-output.openai` and account `benchmark`. The plugin and
offline checks never request this credential.

The [runner](../tests/longtext/usage.py) requires a new log, sends one
request at a time, and stops on an error. Its local guard allows at most
35 attempts and $3 in estimated charges per run. It reserves twice the
serialized token estimate plus 2,048 input tokens and 32 output tokens
before each call. It cannot enforce account billing limits or track
other runs. Check previous usage before retrying. CI never sends requests.

```sh
python -B -m tests.longtext.usage "$work/requests.jsonl" --send "$work/meter.log"
python -B -m tests.longtext.usage_table --export "$work/requests.jsonl" "$work/meter.log" > "$work/usage.jsonl"
python -B -m tests.longtext.usage_table --records "$work/usage.jsonl"
```

New captures can have different prompt sizes, snapshot names, cache hits
and charges. Review the exported rows before sharing. Do not publish
temporary request files or logs.

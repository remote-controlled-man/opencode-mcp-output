# When does reading only part of a result save tokens?

[Use the reader](../README.md#read-fields-or-pages-on-demand) · [Study 2](internal.md) · [Counts by case](demand-tables.md) · [Observed calls](../evidence/demand.jsonl) · [Reproduce](#reproduce)

**One extra model round outweighed the smaller output in every eligible
case we measured.** With OpenCode 2.6.6 and the full uncached request
history, stopping at the directory saved 5.69%. Following each eligible
directory with one field read increased the estimate by 34.68%. For a
known target, selecting the field inside the original Code Mode program
saved 9.52% on the five eligible Code Mode cases.

## Study 3 · Access patterns

The question is whether a smaller first response pays for the reads it
causes. All comparisons use the reversible v0.3.0 configuration as the
baseline. The v0.4.0 arm adds `onDemand` on the same tool. Both use
`deduplicate`, `compactFullText` and the same schema policy. The new
option defaults to off.

We replayed the **same 12 real server replies** from [Study 2](internal.md)
over stdio through the real CLI. These cover English and Chinese Vision
OCR, and PDF Reader with one page, three repeated pages, a 3,200-character
limit and a 120-character limit. Each input has Direct and Code Mode
observations. Replay fixes ordering and upstream output while letting us
exercise multiple requests. The CLI used an isolated, local scripted
Responses endpoint. No paid model ran. We did not perform fresh OCR or
test whether a model would choose the right read.

| Access pattern | Returned text once | Calls and reader¹ | Including other context² | Change vs baseline² |
| --- | ---: | ---: | ---: | ---: |
| v0.3.0, reversible result | 13,488 | 15,841 | 210,949 | — |
| Directory, stop | 868 | 3,853 | 198,941 | −5.69% |
| Read one field | 884 | 7,734 | 284,109 | +34.68% |
| Read one slice | 4,943 | 12,054 | 288,423 | +36.73% |
| Field, then slice | 4,961 | 16,749 | 374,403 | +77.49% |
| Retrieve the original object | 20,609 | 28,265 | 304,616 | +44.40% |

¹ Each column expands the scope. Do not add the columns. Calls and reader
include the repeated serialized calls and results, the reader definition
on each applicable request, and the generated tool names and arguments.
The returned text is already inside those results.

² The broadest estimate includes the rest of each observed request's
input items and tools, with no caching discount. It counts serialized
text with `o200k_base`. It cannot predict provider billing, actual model
reasoning or answer quality. The [second tokenizer](demand-tables.md#cl100k_base)
gave the same direction for every comparison. With `cl100k_base`, a field
read increased the total by 34.48% and one slice increased it by 36.54%.

### Where the savings go

- The first outputs alone shrink from 13,488 to 868 tokens (93.56%).
  Only ten cases emit a directory. The two short PDF results pass
  through unchanged and never advertise the reader.
- Ten field values add just 16 tokens. The reader definition costs
  119 tokens per appearance. It appears ten times before the reads and
  ten more times afterward. The field path still saves 51.18% on the
  narrower calls-and-reader measure. A slice saves 23.91% there.
- A field read adds ten model requests across the study. Other context
  rises from 195,088 to 276,375 tokens relative to stopping after the
  directory. OpenCode sends the rest of the catalog and instructions
  again. These requests dominate the overall cost.
- A full read returns the original object, including duplicate text
  already removed from the reversible baseline. Repeated reads also
  carry previous outputs forward. Chunking a larger object can add
  more requests than the single full read measured here.

For an equal probability of reading each of the ten eligible directories,
the one-field break-even estimate is (210,949 − 198,941) /
(284,109 − 198,941) = **14.10%**. For the slice it is **13.42%**.
This sensitivity calculation assumes every read adds its own round
and that the remaining cases stop at the directory. Different tools,
document lengths, shared turns, cache pricing or a different need for
follow-up change the answer. The directory alone cannot answer a question
that requires the missing text.

### If the target is already known

Five eligible Code Mode cases support the same selection without waiting
for another model request. The control program returns a `value` and any
top-level warning. The original remains available inside that program.
A projection produces no reference for later reads.

| Code Mode, five cases | Estimated total | Change vs returning the reversible result |
| --- | ---: | ---: |
| Return the reversible result | 70,491 | — |
| Pick the field in the first program | 63,782 | −9.52% |
| Pick the slice in the first program | 65,938 | −6.46% |
| Read the field in a later round | 97,880 | +38.85% |
| Read the slice in a later round | 100,035 | +41.91% |

Use the directory for triage when the list of fields, array lengths and
warning often suffice. Prefer the original program for known targets.
Keep the reversible result for workflows that usually need the body.

## What remains readable

The [reader](../reader.mjs) uses OpenCode's active session context as the
source of truth. The stored text holds the original JSON or a reversible
`full_text/v1` view. A small metadata record identifies the matching
block. The plugin substitutes a directory only in the outgoing request
and leaves the typed return, output schema, captions and native files
alone. No second database, server call or model-based summary is needed.

A directory requires a matching whole single result and a net reduction
of at least 512 UTF-16 code units over its stored text. This is a size
heuristic. The reader shows top-level names and types, array lengths and
the original `warning` field when present. Other fields require a read.
Keep important independent instructions in captions. Results with a
reserved top-level `$mcpOutput`, ambiguous or missing records, a host
truncation flag, projections and batches keep the earlier behavior.

- Use `path: ""` to obtain the complete object. A JSON Pointer such as
  `/pages/1/text` returns a JSON string. A missing path fails explicitly.
  Array ranges require both a nonnegative `start` and a positive `count`.
  A range beyond the last element returns an empty array.
- Above 16,000 UTF-8 bytes of compact JSON by default (see the
  [optional limit](scale.md#deployment-limits)), the reader returns a
  `chunk` envelope. It also does this for an explicit chunk index or a
  selected object with the same marker. Pieces contain up to 2,048
  Unicode code points. Append each decoded `json` string and request
  the zero-based index in `next` until it is null. Parse once at the end.
- A reference is scoped to the same session, agent, call, selected tool
  and retained text. It expires when that context is no longer available.
  A missing or changed record fails the read. Re-enable normal delivery
  by removing `onDemand` and restarting. The plugin cannot recover data
  an upstream tool withheld, a message the host removed, or precision
  lost parsing JavaScript numbers. It provides no privacy filter.

All ten eligible full reads matched the original parsed objects, including
the PDF limit warning. Both short texts matched the control byte for byte.
Every source receipt occurred exactly once per run. Separate
[compatibility tests](compatibility.md) exercise a PNG and a caption
alongside OCR lines, and a large multilingual object over multiple chunks.
The timing and request totals for those synthetic checks are excluded.

## Method and checks

The [collector](../tests/longtext/demand.py) ran 64 isolated CLI sessions
and observed 178 main-loop requests including 50 follow-up reads.

1. Use a fresh v0.3.0 session for each of the 12 cases. Compare the first
   result verbatim with the published reversible text.
2. For each of the ten eligible cases, use four fresh sessions. Read
   `/lines/0/confidence` or `/pages/0/char_count`, take the first three
   OCR lines or the first PDF page record, do both sequentially, or read
   the root. For the directory-only estimate use the field run through
   its second request, before generating the reader call.
3. Reuse the two observed short pass-through runs in each aggregate.
   Additionally run two known-target projections on each of the five
   eligible Code Mode cases. These have their own denominator.
4. Validate the exact follow-up arguments, retained history prefix,
   exposed reader, source receipt and number of frames. Compare the
   decoded selections with independent lookups in the source replies.
   The article and some pages repeat. Cases are paired controls, not a
   sample of typical user traffic.

The [counter](../tests/longtext/account.py) uses tiktoken 0.12.0
`encode_ordinary` per compact JSON item, with Unicode left unescaped.
History sums the observed call and result items on every request.
Generated counts each scripted tool name and argument string or program
once at emission. Reader counts the definition each time it was visible.
Other sums all remaining `input` and `tools` items, including their
repetitions. The total adds these four terms. Output text is also counted
separately before JSON framing for comparability with Study 2.

The [evidence](../evidence/demand.jsonl) stores calls, outputs, the reader
definition and per-request counts of other context. It excludes raw
instructions, unrelated tool definitions, headers, client logs, auxiliary
title requests, HTTP framing, synthetic usage numbers and the final
constant answer. Offline verification uses the recorded other-context
counts. Rerun the CLI to measure those counts independently. Fresh
references and temporary paths can change tokenization slightly.
A second run of all 64 paths with an unpacked npm archive gave −5.68%
for stopping at the directory, +34.70% for a field and +36.73% for a
slice. The tables retain the first run.

## Reproduce

For offline verification use a checkout of v0.4.0, Node 24, Python 3.12
and tiktoken 0.12.0. Initial tokenizer setup downloads its encodings.

```sh
set -eu
python3 -m venv .venv
.venv/bin/python -m pip install tiktoken==0.12.0
.venv/bin/python -B -m unittest tests.longtext.test_demand
.venv/bin/python -B -m tests.longtext.account > .venv/demand.md
diff -u docs/demand-tables.md .venv/demand.md
```

To repeat the CLI observations, continue in that checkout on macOS or
Linux with npm available. These commands write new evidence to a fresh
temporary directory and leave published records intact.

```sh
set -eu
lab="$(mktemp -d)"
git clone --depth 1 --branch v0.3.0 https://github.com/remote-controlled-man/opencode-mcp-output.git "$lab/old"
export BASELINE_DIR="$lab/old" OPENCODE_EXPECT_VERSION=2.6.6
npm install --prefix "$lab/cli" --no-save --ignore-scripts --no-audit --no-fund @opencode/cli@2.6.6
node "$lab/cli/node_modules/@opencode/cli/postinstall.mjs"
export PATH="$lab/cli/node_modules/.bin:$PATH"
.venv/bin/python -B -m tests.longtext.demand "$lab/results"
.venv/bin/python -B -m tests.longtext.records "$lab/results" > "$lab/demand.jsonl"
.venv/bin/python -B -m tests.longtext.account "$lab/demand.jsonl"
```

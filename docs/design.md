# How the plugin matches results

[Configuration](guide.md) · [Release scope](release.md) · [Research](research.md)

One execution hook handles both Direct and Code Mode. The design assumes one
OpenCode process owns execution. There is no service, persistent plugin
database or background worker. The design is worth recording because a
return-shape change would affect existing programs and retained metadata.

## Runtime map

| Module | Responsibility | When it runs |
| --- | --- | --- |
| [index.js](../index.js) | Declare `opencode-mcp-output` and bind setup | Plugin load |
| [reader.mjs](../reader.mjs) | Register the output hook. Optionally register `mcp_output_read` and transform session context | Setup is shared. Reader workflows require `tools` ∩ `onDemand` |
| [adapter.mjs](../adapter.mjs) | Select successful calls, associate captions and files, serialize JSON and optionally deduplicate | Both routes |
| [restore.mjs](../restore.mjs) | Build and verify a reversible view, or decode one independently | `compactFullText`, a reader restoring that view, or the standalone decoder |
| [file.mjs](../file.mjs) | Bind one configured local file and check its version | Experimental `currentFile` workflow |
| [refresh.mjs](../refresh.mjs) | Schedule a configured extraction through OpenCode and optionally stabilize requests | Experimental `currentFile.refresh` workflow |

With only `tools` configured, setup registers `execute.after` and returns.
No reader, file binding or transport interception is activated. R1–R3
below describe the core. R4 is optional. R5–R8 cover experimental paths.
The [history experiments](research.md#history-compression) run separately
under `tests/longtext` and are absent from the [package](../package.json).

## Required behavior

| Requirement | Check |
| --- | --- |
| R1. Change only named successful tools and preserve typed returns. | Test unselected names, missing schemas, errors and object identity in the [hook tests](../tests/adapter.test.mjs). |
| R2. By default, deliver separate text, files and JSON where the server supplied them. | Compare matched client requests with [real tool replies](real-tools.md) and verify PNG bytes. |
| R3. Avoid guessing across calls and leave projections intact. | Exercise reversed order, repeated values, duplicate images, missing rows and partial returns in [compatibility tests](../tests/compat.py). |
| R4. When enabled, omit only exact long standalone copies within a single result. | Test the length boundary, whitespace, annotations, unrelated calls, and [observed output changes](token-cost.md). |
| R5. Expose selected fields without losing the original in an intact session. | [Reader tests](../tests/reader.test.mjs) cover scope, paging and invalid requests. Both CLI routes retrieve the original after previews and a batch. |
| R6. Keep the reader definition stable with cache-aware previews. | [Direct and Code Mode](../tests/compat.py) vary the source hit fraction, compare the catalog on each request and recover the original after a preview. |
| R7. Reuse only visible content of a matching document. | [Reader tests](../tests/reader.test.mjs) invalidate changed or missing copies. [Same-path controls](../tests/longtext/history_change.py) change each fixture in place. |
| R8. Suggest skipping only a verified local repeat and fill a missing small target. | [Reader tests](../tests/reader.test.mjs) cover scope, replacement and size limits. [CLI trials](../tests/compat.py) verify actual source receipts. |

## Contract

[OpenCode's MCP adapter](https://github.com/anomalyco/opencode/blob/v2.6.6/packages/core/src/tool/mcp.ts#L137-L149)
turns the server reply into a JavaScript value and text or file blocks.
[The entry point](../index.js) delegates to [setup](../reader.mjs), which registers `execute.after`.
[The adapter](../adapter.mjs) checks the exact configured name, completion
state, result shape and schema. Without a schema, the name needs a second
explicit opt-in. It never reads or changes server permissions.

- **Direct** preserves content by default and appends serialized JSON unless a
  complete text block already parses to the same value. Key order and
  formatting do not affect this mirror check.
- **Nested Code Mode** keeps non-mirror captions, the tool name, a flag
  for plain text, and SHA-256 digests of the serialized value and file URIs
  on the call's own `mcpOutputProbe` metadata. An existing field is left
  alone. No image bytes are copied to that field.
- **Outer Code Mode** restores standalone captions for a single matching
  object. For multiple calls, it matches every element or field of a
  top-level array or object to exactly one call. It also matches every
  outgoing file URI to one source file. Only a complete one-to-one match
  adds text labels and captions. The combined JSON and file positions stay
  intact. A plain string can participate only in a batch.

The batch check compares the exact compact JSON that OpenCode returns.
Formatting, key reordering inside a result, truncation and logs can
prevent a match. Equal bytes do not prove which program produced them.
Only ordinary JSON values representable in JavaScript are in scope.

## Optional deduplication

`deduplicate` names a subset of selected tools. The existing schema
checks still apply. For each eligible structured call the hook collects
text blocks at least 256 UTF-16 code units long (`String.length`). A
`JSON.stringify` replacer records which candidates occur as complete
string values, including inside arrays. It returns every value unchanged.
No comparison crosses call boundaries. Keys, trimmed text, substrings
and visually similar strings cannot trigger a match.

Direct omits the matching plain text blocks and keeps a complete JSON
representation. Code Mode skips copying those captions to metadata.
It leaves the nested result alone. Call and file digests still travel
with each row, so a chart with no remaining caption gets its batch
label. A text block with extra enumerable fields is ineligible for
this filter. In Code Mode the existing caption mechanism only restores
text, without recreating source annotations. Plain string returns skip
deduplication even if a batch later serializes them.

This rule avoids guessing semantic equivalence and requires no runtime
tokenizer. It cannot tell whether a repeated warning needs emphasis or
whether a consumer depends on a block's position. Keep such tools out
of `deduplicate`. The cutoff protects short captions and makes no promise
about token length. See [measurements and limitations](token-cost.md).

## Reversible full text

`compactFullText` changes the model-facing representation of an eligible
single result. It runs after filtering independent captions. The Direct
hook can replace a single plain JSON mirror or append a view where it
would otherwise append JSON. Multiple or annotated mirrors stay intact.
The outer Code Mode hook considers only a matching single-call digest.
The nested program, batch matching, original output schema, files and
server reply keep their existing contracts.

The [codec](../restore.mjs) requires an exact ordered copy in the
original. It serializes a candidate, decodes it, verifies its checksum
and compares the recovered object to the input before using the view.
It saves no original in a side cache. The length gate measures net UTF-16
units saved against compact JSON. It cannot guarantee token savings.
See [the format, controls and recovery costs](internal.md).

## On-demand reads

The [reader](../reader.mjs) reuses the validated single-result index.
The execution hook marks that block in call metadata with a tool name,
position, codec flag and a short digest binding the session, agent,
call ID, tool and exact text. It stores no second copy. The session
context hook checks the retained message and current request before
substituting a directory. Reference checks are for correlation. The host
supplies the session and agent for every read. Model arguments cannot
choose those values. The reader searches only the active context and
checks the current opt-in again. It never reruns the source tool.

The tool transform skips occupied names. Only a request that exposes the
reader and has an eligible block gets the substitution. Missing tools,
lookup failures, ambiguous call IDs, changed blocks and truncated rows
leave ordinary delivery in place. Disabling the option restores the
previous request shape without migrating session data. Context scans
and restoration take time proportional to the history and data inspected.
The [study](on-demand.md) covers the added requests and retention limits.

### Selecting fields with the source

The opt-in [first-call selector](first.md) uses OpenCode's tool editor.
The plugin extends the local object input of an eligible MCP tool with
an optional `_mcpOutput` array. Eligibility requires the configured
name in `tools`, `onDemand` and either `firstRead` or `guardedFirstRead`,
plus the usual output schema checks. The wrapper forwards the remaining
arguments and original execution scope exactly once. It keeps the typed return value and
stores the selections on the call's own `mcpOutputFirst` metadata.
No other call shares this selection. Paths may be retained in history.

For a single matching Code Mode return, the outer call reads the
nested tool's metadata. Existing caption and file matching checks
remain in effect. A projection or an ambiguous batch does not acquire
a new reader reference. At context time the reader uses the requested
selections in place of a fixed preview. An explicit choice bypasses
the per-tool forecast, with the same length and reference checks as
a configured preview. A failed pointer resolves to ordinary delivery.
The reader continues to address the entire original result.

### Handling omitted and imperfect selections

[`guardedFirstRead`](guarded.md) takes precedence for a tool listed in
both modes. Without a per-call selector the complete retained block
stays inline, even with a forecast or a configured preview. If there
is a selection, the directory includes known numeric and boolean
metadata that the preview does not already show. A returned array's
length never substitutes for a document's total page count. The
existing warning stays visible. Eligible top-level names are
`width`, `height`, `line_count`, `total_pages`, `page_count`, `max_chars`,
`truncated`, `is_truncated`, `has_more` and their lower camel case forms.
The 512 UTF-16 code unit savings test includes the metadata and any
corrected paths.

Exact keys take priority at each level. For a missing object key the
reader compares names matching `[A-Za-z][A-Za-z0-9_-]*` after removing
underscores and hyphens and folding case. Only a single match is
accepted. On a nonempty array only `-1` has a special meaning, the last
element. A preview records the requested `path` and a `resolvedPath`
when they differ. There is no semantic matching. An unresolved initial
selection keeps the whole block inline. A bad single read still fails.

For a well-formed follow-up batch, a pointer or range error changes the
response to `{"$mcpOutput":"partial","items":[...]}`. Each item carries
either `value` and an optional `resolvedPath`, or `error`, in input order.
Malformed batches still fail. Successful batches retain the ordinary
array format. Both forms use the same byte limit and chunk protocol.
These corrections and partial batches apply to both `guardedFirstRead`
and active automatic preview tools. Other tools retain strict pointer
semantics.

### Automatic previews

[`autoPreview`](auto.md) applies after an eligible single call. The
local source input stays unchanged. The reader follows the normal
visibility rules. A dynamic reader can shorten the initial request,
but changes the tool catalog when a preview appears. That change can
reduce prompt cache reuse. The shared reader stays visible with
`stableReader`, active `cacheAwarePreview` or active `reuseDocuments`.

1. Intersect exact tool names with `tools` and `onDemand`. Existing
   first-call selectors take precedence. Require an intact matching
   block of at least 16,384 UTF-8 bytes, measured **after** any
   reversible compression. The host must have retained that block.
2. Reject multiple tool parts in the assistant message and truthy
   `warning`, `truncated`, `is_truncated`, `isTruncated`, `has_more`
   or `hasMore` on the original. If `previewReads` is configured,
   use those targets. Otherwise inspect only the user text immediately
   preceding the assistant message that owns the call. Later questions
   cannot redirect an old reference. No user text is stored by the plugin.
3. With backticks present, look for one backtick pair containing a
   slash-prefixed path after “JSON Pointer”. Otherwise look for
   “page N” or “第 N 页”, with a positive decimal integer without
   leading zeros and no other numeric characters. Check that
   `total_pages` equals the length of `pages`, each `page_number` is
   the expected one-based integer, each record has string `text` and
   the requested page exists. Select the whole record. A mention is
   only a hint. The plugin cannot infer whether related pages are needed.
4. Build the guarded directory with the original reference, field
   types, array lengths, scalar metadata and selected values. Keep it
   only if it occupies at most one quarter of the retained bytes and
   passes the existing 512 UTF-16 code unit savings check. A configured
   `autoRead` policy remains an additional condition. No eligible
   target means inline delivery, never an empty directory.
5. Reuse the same resolution logic for future reads. The original
   session and agent, the retained result and the current configuration
   still have to match. If the original question leaves the active
   context, the inferred preview may no longer be available.

### Cache-aware previews

`cacheAwarePreview` opts named tools into the automatic rules above.
If both automatic lists name the same tool, the cache-aware rule
wins. Explicit first-call selectors retain priority. At least one
cache-aware name remaining in the intersection with `tools` and
`onDemand` implies `stableReader` for the plugin, even on requests
for other tools. The reader definition is shared. The plugin cannot
force the host to supply it or keep unrelated tool definitions fixed.
The result reference and full-read checks remain scoped to the same
session, agent and retained source.

For an eligible automatic preview, let `D` be the retained UTF-8 size
minus the complete preview size. Use the assistant message containing
that source call. OpenCode supplies uncached input, cache reads and
cache writes as disjoint counts. The observed read fraction `h` is
cache reads divided by their sum. Invalid, missing or zero totals
use zero. Later reads cannot change this signal.

Require `D × (1 − 0.9 × h) ≥ 12,288`. At zero hits, the existing
16 KiB floor and 25% maximum preview share guarantee that saving.
A 32 KiB saving qualifies at 50% hits and fails at 90%. A very large
saving can qualify even with a hot prefix. The factor of 0.9 is the
input discount on [the model tested](stability.md#accounting).
The comparison uses bytes as a heuristic. In particular a cache hit
on the tool definitions need not extend into a newly returned document.

This rule needs no extra requests or stored history. A configured
`autoRead` remains an independent veto. That older rule estimates
the cost of a subsequent read and treats hits as reducing the repeat
overhead. Here the preview already contains a candidate answer and
the discount reduces its estimated value. See [Study 13](stability.md)
for the independent controls.

### Document reuse

`reuseDocuments` uses the same exact-name intersection and source
association checks. First-call selectors and cache-aware previews win
on overlapping names. An active reuse rule implies the shared stable
reader and automatic previews. The plugin never intercepts a source
invocation to serve old data. This distinction matters for mutable
files and tools with side effects.

The [context hook](../reader.mjs) builds a fresh index for each
outgoing request. It checks the retained session, agent, call ID and
text before considering a candidate. The ordinary 512 UTF-16 code
unit minimum for marking a result has one exception for a verified
[current file](#file-version-checks). Multiple tool parts
in the source message, truncation and the automatic warning flags
exclude the result. After restoring compact text the plugin computes
SHA-256 over the exact tool name and complete parsed JSON with object
keys sorted recursively. Array order, strings and metadata matter.
The fingerprint stays local. It identifies equal results within this
request, without asserting that two files have the same identity.

1. Make the ordinary inline or automatic preview decision. The 16 KiB
   floor and one-quarter limit apply to selecting a preview. A smaller
   intact result can still match an earlier whole result.
2. Walk the outgoing tool results in order. Index only exact text blocks
   present in the request. Record a whole result or one unsliced preview
   by its resolved pointer. A previous page never stands in for an unseen
   page. Multi-selection and sliced previews keep their normal view.
3. A completed `mcp_output_read` from a visible candidate can establish
   coverage too. Require only `ref` and a string `path` in its input and
   a single intact text block equal to the serialized original selection.
   Batch, range and chunk reads cannot establish coverage.
4. When a whole result or the required path is covered, use the earlier
   call ID in `sameAsCall` if that saves at least 256 UTF-16 code units.
   A repeated preview keeps field types, metadata and `paths` in place
   of the values. A whole-result notice carries the marker and fresh
   `ref` alongside the earlier ID. A notice cannot itself serve as a
   copy of the data. Files and other text blocks remain untouched.

No fingerprint, answer or read log is written to another store.
Losing the earlier visible block removes that opportunity to reuse it.
The active session must still retain the current result for a full
read. Host storage and provider prompt caching remain independent.
Fingerprinting and restoring large results require local CPU and
memory on every reconstruction. See [Study 14](history.md).

### File version checks

The optional [file observer](../file.mjs) handles one operator-selected
binding. Its tool must already be eligible for document reuse. The
configuration names the exact tool, argument containing the path,
full input object and a nonempty revision label for the extractor
and its environment. Paths are restricted to absolute local paths
and canonical file URLs. A model argument cannot select a path for
the observer. The configured path, before and after resolving links,
must match exactly.

```mermaid
flowchart TD
    A[Explicit file question] --> B{Matching visible source?}
    B -->|No| R[Request a fresh call]
    B -->|Yes| C{Version still matches?}
    C -->|No| R
    C -->|Yes| D{Whole result, covered target or fill disabled?}
    D -->|Yes| H[Suggest reuse]
    D -->|No| E{One valid target within both limits?}
    E -->|No| R
    E -->|Yes| F[Add value to outgoing tool preview]
    F --> H
    R --> G[Caller decides whether to invoke the source]
    H --> G
```

1. The tool transform wraps a single matching source. For matching
   arguments only, it checks the configured file immediately before and
   after the original execution. The original invocation always runs.
   The observer compares device, inode, size, nanosecond change and
   modification times. It hashes the binding, these fields and all
   bytes using SHA-256. Reads use a descriptor opened with
   `O_NOFOLLOW` and `O_NONBLOCK`, with path and descriptor checks
   repeated around the read. An unsupported check, a non-regular
   file, a file above 64 MiB or an I/O failure yields no version.
2. When both digests agree, retain the version in the source's
   `mcpOutputVersion` metadata. Direct uses the source record. Code
   Mode uses the single nested record already linked to the outer
   JSON. Keep small verified results eligible for marking. This
   permits a short result to avoid an expensive repeated extraction.
3. On a user turn starting with the literal `Current file: `, consider
   the latest non-reader tool. Require its intact result in the active
   session, agent and outgoing request, the tool entry (outer
   `execute` for Code Mode) and the reader. An existing notice is
   insufficient. Recompute the version at request construction.
4. A complete inline view covers all paths. For a preview with
   `fill` enabled, resolve a single numbered page or explicit JSON
   Pointer using the automatic preview rules. Count earlier visible
   whole results and complete single-path reads. If the selection
   is new, extend the tool preview for this request only. Both
   previews and their wrapper together must fit the reader limit
   and one quarter of the retained text in UTF-8 bytes. No model
   request or tool execution is needed to select the value.
5. Only a successful check adds the fixed unchanged-file instruction
   to the outgoing user prompt. Otherwise the active rule requests
   a fresh call. A disabled rule or unavailable hook can simply leave
   the request alone. A caller should require a fresh result in the
   absence of a positive signal. No document text is promoted into
   user instructions. The retained result, reader and tool schemas
   stay intact.

The [study caller](../tests/longtext/versions_run.py) compares the
exact fixed question and plugin suffix and requires the earlier
source in its input. It schedules the source only when needed.
This comparison works with controlled prompts. Never treat arbitrary
user text as authorization to skip a source. Ordinary OpenCode models
can reopen a file even with the hint or ignore a refresh request.
[Study 16](decisions.md) measures both decisions with a restricted
model tool list. The source receipt establishes whether a call happened.
A hint alone cannot establish a fresh answer.

[Study 17](hybrid.md) adds a [caller constraint](../tests/longtext/hybrid_run.py)
before the first model response of each question. It allows a choice only
when the exact question gained the unchanged notice and the latest source
is still in the verified dialogue. Otherwise it requires `open_source({})`
and checks for a real extraction receipt before accepting the answer.
Unexpected question text or lost history stops the dialogue. Enforce this
in a caller that owns the question and dispatch. With the default
configuration, tool selection stays with the model.

### Local refresh through OpenCode

[Study 18](native.md) moves the first step into the plugin under
`currentFile.refresh: "openai-http"`. This is an explicit authorization
to initiate the configured read-only operation. Never bind a mutating
tool. The [implementation](../refresh.mjs) uses the following sequence.

1. The tool transform resolves one configured tool. Direct uses its
   effective ID. Code Mode uses a single fixed return statement from
   the configured identifiers and serialized arguments. Only plain
   ASCII identifier pairs are supported for Code Mode. Prompt text
   and document values never supply the tool arguments or program.
2. On an explicit `Current file: ` question, the context hook first
   tries verified reuse. For a complete single numbered page, it can
   omit the reader from this request. This changes the catalog and
   may reduce cache hits. An explicit pointer keeps the reader.
3. When a source is needed, the hook records a pending request for
   that session and agent. It checks the pinned file and original
   question. The OpenAI primary HTTP hook matches the final prompt,
   endpoint and tool on the outgoing streaming Responses request and
   supplies a local SSE response with one `call_mcp_refresh_` tool call
   and zero provider tokens. No opening request reaches the provider.
   This is a plugin-generated tool step in the transcript.
4. OpenCode dispatches that call with its own permissions and history.
   The next context must include the issued ID, matching visible result
   and a version still valid on disk. Otherwise processing stops before
   sending an answer request. The experiment separately checks a receipt
   logged by the actual MCP relay. The plugin itself relies on OpenCode's
   completed tool record and version metadata.
5. A provider can still answer incorrectly, request another tool or
   refuse. This mechanism cannot guarantee the answer uses current
   evidence. Use standard HTTP, uncompressed requests and one active
   turn per session. The WebSocket hook rejects pending local opens.
   Other providers and transports are outside the supported scope.

#### Scoped cache reuse

[Study 19](prefix.md) adds an explicit `currentFile.cacheScope` to
the HTTP path. The operator supplies a stable, private, per-user
label. For matching primary requests the hook replaces
`prompt_cache_key` with an opaque hash over this label, OS user ID
where available, OpenCode directory and workspace ID, the pinned
file identity, agent, model and ordered tools. The file identity
includes the tool, argument name and values, and revision. Content
changes still trigger the full version check. The key carries no
authority to read data. Only the local session can supply a result.

A verified follow-up keeps the original question. When a selection
would enlarge the old preview, the plugin dispatches a single
`mcp_output_read` step with a fresh `call_mcp_append_` ID, using the
original reference and resolved pointer. The reader follows normal
host permissions. Before the next inference the plugin matches the
completed record, visible source, exact field value and current file
version. The appended call stays in host history. A rejected or
changed result stops the turn. Context compaction can still remove
prior evidence and force another open. On a model-initiated read
from the latest pinned source during a current-file turn, the hook
checks the visible source and file version again before applying the
same key to the continuation.

For an already visible numbered page or a newly appended page,
the outgoing catalog remains intact. With an automatic choice among
named functions and custom tools, the HTTP hook excludes the reader
from `allowed_tools`. An existing allowlist can only shrink. When no
automatic option remains it selects `none`. Explicit requirements,
unsupported tool types and forced choices take precedence. Other
permitted tools can still reopen the source. Neither routing nor
reader selection guarantees a correct or inexpensive answer.

**Trust and time limits.** Configuring a path explicitly allows local
file reads, including before the parser runs. Use trusted directories,
stable access rights and a deterministic read-only parser. A digest
cannot capture dependencies on a network, another file, dynamic
configuration or credentials. Update the revision label when any
relevant external state changes. The checks do not lock a file,
authenticate the host or guarantee freshness after the verification
instant. A concurrent writer including a swap during extraction is
outside the contract. Use fresh reads with a consistent snapshot for
that workload. See [Study 15](versions.md) for the measured scope.

### Choosing a directory

The optional [size policy](scale.md) runs after reconstructing the
original and building the directory. It compares UTF-8 bytes of the
retained block with two copies of the directory, an expected fraction
of the original serialized JSON and a per-tool overhead allowance.
This keeps preview text and compact mirrors in the comparison. A read
expected to exceed the configured single-reply limit favors inline
delivery. The estimate does not restrict the actual selections. The
plugin stores no usage profile, sends no probe and changes no host limit.
Because references are resolved against the current settings, changing
the policy may retire a prior reference. The retained result is unchanged.

A per-tool `maxStepMs` opts into [source-step feedback](feedback.md).
The context hook and reader use the same assistant message that owns
the matched call. The elapsed time is `streamed - created` in milliseconds.
A slow step keeps inline delivery. For a fast step the host reports
uncached input separately from cache reads and writes. The threshold
multiplier is `1 - 0.8 × read / (input + read + write)`. Treat a zero
denominator as a cold cache. Missing time or unusable counts retain
the size comparison, with a measured slow step taking priority.
These heuristics change only the choice of view. Later assistant
messages do not supply measurements for earlier references.

### Reusing a result

A preview and a batch use the same pointer and range evaluator on the
recovered original. One preview travels with the directory every time it
is shown. The net length gate includes the preview. A batch uses one
reader call on one reference. On success it returns an ordered array, with the
existing chunk protocol applied after serialization. The 16-selection
limit bounds the number of selections. Repeated or overlapping paths
can still multiply the size of the result.

The reader normally disappears on requests without a directory.
`stableReader` retains its definition when the host supplies it and
context lookup succeeds. This can preserve a longer identical prefix.
It changes neither the session routing key nor the provider cache policy.
There is no new storage layer. Both this switch and the larger batch
schema cost prompt space. [Study 4](cache.md) measures these trade-offs.

## Why use call metadata?

- Leaving output unchanged has zero added cost and works well for tools
  whose embedded fields suffice. It does not recover missing blocks (R2).
- Wrapping every result with captions and image references would convey
  identity explicitly but would break existing property access (R1).
- Matching complete values and files inside the current execution keeps
  programs unchanged and rejects ambiguity (R1–R3). This is the chosen
  approach. Prefer native client associations if they become available.

The three-tool example processes three values and three PNGs totaling
16,633 bytes. The plugin processes serialized data in proportion to its
size and builds lookup tables per execution. There is no fixed hosting
cost. Provider costs depend on [added input tokens](token-cost.md).
Long captions can exhaust the client's metadata budget before matching.

## Limits and recovery

Missing captions can signal a changed hook or omitted metadata. Missing
labels can mean that a file repeated or the program transformed a value.
Excess context can come from a long string already present in a JSON field.
The plugin cannot undo files forwarded by the client or recover discarded
blocks. Start with one non-sensitive call. On the first unexpected
association or disclosure, remove the entry and restart OpenCode.
This stops further changes. It cannot retract a request already sent or
remove saved session metadata. No data migration is required.

Whether other providers preserve block ordering and whether models use
these labels correctly remain open questions.

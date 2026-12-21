# How much repeated text is inside one JSON result?

[Setup and recovery](../README.md#compact-repeated-full-text) · [All counts](longtext-tables.md) · [Paired evidence](../evidence/internal.jsonl) · [Reproduce](longtext-methods.md)

**In 12 cases, v0.3.0 with `compactFullText` used 13,488 tool text tokens
versus 21,374 with v0.2.0.** Of the 7,886 saved, 1,361 came from formatting
and 6,525 from representing repeated text once, including the cost of
the recovery rule and checksum. Ten objects were reconstructed and
checked against the original. Two short outputs passed through unchanged.

## Study 2 · Reversible full text

The [first study](nonchart.md) found no further savings for structured
OCR with standalone text filtering. Here we tested two tools that place
the same text in an aggregate and in a collection of records.

- [Vision OCR](https://github.com/blueglasses1995/vision-framework-ocr-mcp/tree/2628dcc00fdf8df4305a34dd6cb40d8d1286dcbf)
  supplied `structuredContent`, an output schema and a JSON text mirror.
  It returned each line with bounding box and confidence, plus `full_text`.
- [PDF Reader](https://github.com/Xvvln/pdf-reader-mcp/blob/88d42326c675c00fabfd30d7aedac2e528c6a6ac/src/pdf_reader_mcp/server.py#L272-L383)
  returned JSON-formatted text without a declared output schema. OpenCode
  inferred an object. Both versions explicitly allowed that one tool via
  `allowMissingSchema`. Page numbers, text, character counts, headings
  and truncation warnings all matter.

We used two OCR inputs and four PDF inputs, each in Direct and Code Mode.
Each case has a live server call and two OpenCode replays of that exact
reply. This controls for variable key order. The v0.3.0 replay must
match the live output verbatim. The v0.2.0 replay establishes the
baseline. Both versions enable `deduplicate`. Only v0.3.0 also enables
`compactFullText`. No other study's savings are added here.

### Results with o200k_base

| Input, both routes combined | Before | Minify only | View | Saved vs before | Reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| English and Chinese OCR | 9,697 | 8,471 | 7,002 | 2,695 | 27.79% |
| One-page PDF | 2,145 | 2,116 | 1,210 | 935 | 43.59% |
| Three-page PDF | 6,343 | 6,284 | 3,352 | 2,991 | 47.15% |
| PDF limited to 3,200 characters | 2,911 | 2,864 | 1,646 | 1,265 | 43.46% |
| PDF limited to 120 characters | 278 | 278 | 278 | 0 | 0% |
| All 12 cases | 21,374 | 20,013 | 13,488 | 7,886 | **36.90%** |

The PDF cases together saved **44.45%**. Compared with the minification
control alone, OCR saved **17.34%**, PDF **43.81%**, and the whole set
**32.60%**. The control reserializes the original via
`JSON.stringify(JSON.parse(text))` wherever a view was emitted, and
leaves the same short results untouched. Direct often starts with
pretty-printed JSON. Code Mode already emits compact JSON. That accounts
for much of the difference between Direct (40.61%) and Code Mode (32.66%).
With `cl100k_base`, 21,820 → 13,731 saved 8,089 tokens (37.07%).

The three-page input repeats one authored page three times. The algorithm
keeps **all three page records**, including their identical body text.
It only replaces the aggregate. The 3,200- and 120-character limits
are imposed by the upstream tool. Restoration recovers its exact returned
value, including warnings. It cannot retrieve content the tool withheld.

## What changes and what remains accessible

The opt-in changes the JSON text **seen by the model**. It does not
modify the MCP reply, declared schema or the value returned to the Code
Mode program. The live program checks that `r.full_text` is a nonempty
string before returning the full object. No additional tool or permanent
storage is involved.

The `full_text/v1` view stores the original fields in `data`, using
`null` in the original position of `full_text`. The following two rules
can reconstruct that field.

1. **Lines** require an exact match to `lines.map(row => row.text).join("\n")`.
   The view stores `from: "lines"` and the newline in `join`.
2. **Pages** require each `pages[i].text` to appear verbatim, in order,
   without overlap. The view stores `from: "pages"` and the literal
   `gaps` before, between and after the page bodies. Headers, blank lines,
   and trailing notes survive even when they vary from page to page.

The hook restores the proposed view and checks deep equality before
using it. It requires a net reduction of at least 256 UTF-16 code units
compared with compact serialization. This is a length heuristic. It
does not run a tokenizer or promise positive savings for every input.
Short, unmatched and reserved-marker results stay in their usual form.
Transformed Code Mode values and multi-call batches keep the existing
behavior. Independent captions and files remain separate.

For a saved view, run `node restore.mjs < view.json > original.json`
with Node 24.21. The checksum covers the UTF-8 bytes of the original
JavaScript `JSON.stringify` result using SHA-256 encoded as base64url.
Preserve property order. A checksum mismatch throws. The checksum detects
accidental changes and supplies no proof of authorship. The guarantee
covers the JSON value available to OpenCode, including every returned
field, with JavaScript number semantics. Source whitespace, duplicate
object keys and precision already lost during parsing are outside it.

## When recovery costs more

Local reconstruction consumes **zero additional model tokens**. Sending
that reconstructed JSON to a model is a separate cost. If every changed
result were sent again in full, minified form, the 12 cases would use
**33,223** tool text tokens, 11,849 more than the baseline. This is a
calculation from the observed texts, not a measured second model turn.
For equal resend probability across the ten changed cases, the break-even
point is 7,886 / 19,735 ≈ **40%**. Larger documents being requested more
often would change that threshold.

Keep the option off if the next consumer requires the original top-level
fields directly. These measurements cover two server implementations,
one CLI version and local scripted calls. They do not measure inference
quality, billing, history, downstream truncation or provider support for
the view. [The full method](longtext-methods.md) includes exact versions
and checks.

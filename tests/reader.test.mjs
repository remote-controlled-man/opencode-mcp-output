import assert from "node:assert/strict"
import { mkdtemp, writeFile, realpath, rm, rename, symlink, utimes, stat } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"
import test from "node:test"
import { setup } from "../reader.mjs"

const scope = { sessionID: "one", agent: "build" }
const tool = "docs.extract"
const pages = [{ text: "开始".repeat(600) }, { text: "end" }]
const value = { pages, full_text: pages.map(p => p.text).join("\n"), warning: "partial" }

// Exercise the SDK hooks and registered tool through their public argument shapes.
async function client(options = {}, history = [], schema = {}, directory = "/workspace") {
  const hooks = {}
  let reader
  const hook = async (name, fn) => { hooks[name] = fn }
  const received = []
  const source = { id: "docs_extract", name: "extract", options: { namespace: "docs" },
    input: { type: "object", properties: { file: { type: "string" } }, required: ["file"] },
    output: { type: "object" },
    execute: async args => {
      received.push(args)
      return { output: value, content: [{ type: "text", text: JSON.stringify(value) }] }
    } }
  Object.assign(source, schema)
  await setup({
    location:{directory},
    options: { tools: [tool], onDemand: [tool], ...options },
    tool: { hook, transform: fn => fn({ get: () => undefined, add: t => { reader = t },
      list: () => [source], update: (id, change) => { if (id === source.id) change(source) } }) },
    session: { hook, context: async () => history },
  })
  function record(data = value, id = "call", result, input) {
    const e = { ...scope, id, tool: "docs_extract", status: "completed",
      info: source, input,
      result: result ?? { output: data, content: [{ type: "text", text: JSON.stringify(data) }] } }
    hooks["execute.after"](e)
    const state = { ...e.result, status: "completed" }
    history.push({ type: "assistant", agent: scope.agent, content: [{ id, name: e.tool, type: "tool", state }] })
    return state
  }
  async function request(who = scope, tools = { mcp_output_read: reader }, adjust) {
    const messages = history.filter(m => m.type === "assistant" && m.content.length).map(m => ({ role: "tool", content: m.content.map(({id,name,state}) =>
      ({ id, name, type: "tool-result", result: {type: "text", value: state.content[0].text} })) }))
    adjust?.(messages)
    await hooks.context?.({ ...who, tools, messages })
    return { tools, results: messages.map(m => JSON.parse(m.content[0].result.value)) }
  }
  const read = async (args, who = scope) => JSON.parse((await reader.execute(args, who)).content)
  const call = async (input, id) => record(value, id, await source.execute(input, scope), input)
  return { history, record, request, read, reader, source, received, call, context:hooks.context, http:hooks["http.request"], ws:hooks["experimental.ws.send"] }
}

test("the model sees a directory, the session keeps the complete value and a fresh reader can retrieve it", async () => {
  const c = await client()
  const state = c.record()
  const { results: [view] } = await c.request()
  assert.equal(view.$mcpOutput, "mcp_output_read")
  assert.equal(view.fields.pages, 2)
  assert.equal(view.warning, "partial")
  assert.equal(state.output, value)
  assert.deepEqual(JSON.parse(state.content[0].text), value)
  const resumed = await client({}, c.history)
  assert.deepEqual(await resumed.read({ref: view.ref, path: ""}), value)
})

test("JSON Pointers preserve literal keys, scalars and null without walking inherited properties", async () => {
  const c = await client()
  c.record({ ...value, "a/b": { "~": false, "": null }, ["__proto__"]: 7 })
  const {results: [{ref}]} = await c.request()
  assert.equal(await c.read({ref, path: "/pages/1/text"}), "end")
  assert.equal(await c.read({ref, path: "/a~1b/~0"}), false)
  assert.equal(await c.read({ref, path: "/a~1b/"}), null)
  assert.equal(await c.read({ref, path: "/__proto__"}), 7)
  for (const path of [undefined, "pages", "/pages/01", "/pages/length", "/toString", "/~2", "/warning/0"]) {
    await assert.rejects(c.read({ref, path}), /pointer/i)
  }
})

test("array ranges are zero based and do not silently coerce invalid offsets", async () => {
  const c = await client()
  c.record()
  const {results: [{ref}]} = await c.request()
  const read = params => c.read({ref, path: "/pages", ...params})
  assert.deepEqual(await read({start: 1, count: 10}), [{text: "end"}])
  assert.deepEqual(await read({start: 2, count: 1}), [])
  for (const params of [{start: 0}, {count: 3}, {start: 0, count: 0}, {start: -1, count: 1},
    {start: 0, count: 0.5}, {start: "1", count: 1}, {path: "", start: 0, count: 1}]) {
    await assert.rejects(read(params), /range/)
  }
})

test("the directory covers the original even with full_text compaction, and is scoped to the stored call", async () => {
  const c = await client({compactFullText: [tool]})
  const state = c.record()
  assert.equal(JSON.parse(state.content[0].text).$mcpOutput, "full_text/v1")
  const {results: [{ref}]} = await c.request()
  assert.deepEqual(await c.read({ref, path: ""}), value)
  for (const who of [{...scope, sessionID: "two"}, {...scope, agent: "plan"}]) {
    await assert.rejects(c.read({ref, path: ""}, who), /Unavailable/)
  }
  state.content[0].text = JSON.stringify({ other: true })
  await assert.rejects(c.read({ref, path: ""}), /Unavailable/)
})

test("do not offer a reference or pay for the reader on short, truncated, hidden or disabled results", async () => {
  for (const data of [{tiny:true}, {...value, $mcpOutput: "other"}]) {
    const c = await client()
    c.record(data)
    assert.deepEqual(await c.request(), {results:[data], tools:{}})
  }
  const c = await client()
  const state = c.record()
  assert.deepEqual((await c.request(scope, {})).results, [value])
  state.metadata.truncated = true
  assert.deepEqual(await c.request(), {results:[value], tools:{}})
  const off = await client({onDemand: ["other.tool"]})
  assert.equal(off.reader, undefined)
})

test("large serialized values can be read in order, including unicode and escapes", async () => {
  const c = await client()
  const long = {text: '你好😀"\\\n'.repeat(4800)}
  c.record(long)
  const {results: [{ref}]} = await c.request()
  let json = "", chunk = 0
  while (true) {
    const part = await c.read({ref, path: "", chunk})
    assert.equal(part.$mcpOutput, "chunk")
    assert.ok(part.json.length > 0 && part.json.length <= 4096)
    json += part.json
    if (part.next === null) break
    assert.equal(part.next, ++chunk)
  }
  assert.deepEqual(JSON.parse(json), long)
  await assert.rejects(c.read({ref, path:"", chunk: chunk + 1}), /chunk/)
  await assert.rejects(c.read({ref, path:"", chunk: -1}), /chunk/)
})

test("ambiguous call IDs and a removed message never substitute another result", async () => {
  const c = await client()
  c.record()
  const {results: [{ref}]} = await c.request()
  const different = {...value, warning: "second"}
  c.record(different)
  assert.deepEqual((await c.request()).results, [value, different])
  await assert.rejects(c.read({ref, path:""}), /Unavailable/)
  c.history.length = 0
  await assert.rejects(c.read({ref, path:""}), /Unavailable/)
})

test("a nested object resembling a chunk cannot be mistaken for transport metadata", async () => {
  const c = await client()
  const payload = {$mcpOutput: "chunk", next: null, json: "5"}
  c.record({...value, payload})
  const {results: [{ref}]} = await c.request()
  const result = await c.read({ref, path: "/payload"})
  assert.equal(result.$mcpOutput, "chunk")
  assert.deepEqual(JSON.parse(result.json), payload)
})

test("one batch reads multiple fields and slices of the same original, in order", async () => {
  const c = await client({batchRead: true, compactFullText: [tool]})
  c.record()
  const {results: [{ref}]} = await c.request()
  const path = [{path: "/warning"}, {path: "/pages", start: 1, count: 1}, {path: "/full_text"}]
  assert.deepEqual(await c.read({ref, path}), ["partial", [{text: "end"}], value.full_text])
  assert.equal(await c.read({ref, path: "/pages/1/text"}), "end")
  assert.deepEqual(await c.read({ref, path: ""}), value)
  await assert.rejects(c.read({ref, path}, {...scope, sessionID: "second"}), /Unavailable/)
})

test("batch limits and invalid selections fail the whole read without changing the old contract", async () => {
  const c = await client({batchRead: true})
  c.record()
  const {results: [{ref}]} = await c.request()
  const one = {path: "/warning"}
  for (const path of [[], Array(17).fill(one), [null], [one, {path: "/missing"}],
    [one, {path: "/pages", count: 2}], [{...one, ref: "other"}], [{path: [one]}]]) {
    await assert.rejects(c.read({ref, path}))
  }
  await assert.rejects(c.read({ref, path: [one], start: 0, count: 1}))
  const old = await client({}, c.history)
  await assert.rejects(old.read({ref, path: [one]}))
  assert.deepEqual(await c.read({ref, path: Array(16).fill(one)}), Array(16).fill("partial"))
})

test("stableReader keeps the same schema across requests, never creates missing permissions", async () => {
  const c = await client({stableReader: true, batchRead: true})
  const first = (await c.request()).tools.mcp_output_read
  assert.ok(first)
  c.record()
  const second = await c.request()
  assert.equal(second.tools.mcp_output_read, first)
  assert.ok(second.results[0].ref)
  assert.deepEqual(await c.request(scope, {}), {tools: {}, results: [value]})
  assert.deepEqual((await (await client({batchRead: true})).request()).tools, {})
  assert.equal((await client({stableReader: true, onDemand: []})).reader, undefined)
})

test("previewReads reuses one result for known targets and keeps full access for later", async () => {
  const picks = [{path: "/warning"}, {path: "/pages", start: 1, count: 1}]
  const c = await client({previewReads: {[tool]: picks}, compactFullText: [tool]})
  c.record()
  const {results: [view]} = await c.request()
  assert.deepEqual(view.preview, [
    {path: "/warning", value: "partial"},
    {path: "/pages", start: 1, count: 1, value: [{text: "end"}]},
  ])
  assert.equal(view.warning, "partial")
  assert.deepEqual(await c.read({ref: view.ref, path: ""}), value)
  const other = await client({previewReads: {"other.tool": picks}}, c.history)
  assert.equal((await other.request()).results[0].preview, undefined)
})

test("invalid, missing or oversized preview selections keep the normal result", async () => {
  for (const picks of [[], [{path: "/absent"}], [{path: ""}], [{path: "/pages", start: 1}], "bad"]) {
    const c = await client({previewReads: {[tool]: picks}})
    c.record()
    assert.deepEqual(await c.request(), {results: [value], tools: {}})
  }
})

test("a large batch uses the same chunk stream for all selections", async () => {
  const c = await client({batchRead: true})
  const text = "长".repeat(6000)
  c.record({text, pages})
  const {results: [{ref}]} = await c.request()
  const path = [{path: "/text"}, {path: "/pages", start: 1, count: 1}]
  let part = await c.read({ref, path})
  assert.equal(part.$mcpOutput, "chunk")
  let json = part.json
  for (let i = 1; part.next !== null; i++) {
    assert.equal(part.next, i)
    part = await c.read({ref, path, chunk: i})
    json += part.json
  }
  assert.deepEqual(JSON.parse(json), [text, pages.slice(1)])
})

test("a larger host budget can keep a range in one reply without disabling explicit chunks", async () => {
  const data = { pages: ["界".repeat(6000)] }
  for (const readLimitBytes of [undefined, "20000", 1e9, 18003, 18004]) {
    const c = await client({ readLimitBytes })
    c.record(data)
    const { results: [{ ref }] } = await c.request()
    const query = { ref, path: "/pages", start: 0, count: 1 }
    const result = await c.read(query)
    if (readLimitBytes === 18004) assert.deepEqual(result, data.pages)
    else assert.equal(result.$mcpOutput, "chunk")
    assert.equal((await c.read({ ...query, chunk: 0 })).$mcpOutput, "chunk")
  }
})

test("autoRead keeps smaller results inline and allows large sparse reads with full recovery", async () => {
  const c = await client({ autoRead: { [tool]: { expectedFraction: 0.1 } } })
  const small = { text: "x".repeat(48000) }
  const large = { text: "x".repeat(60000) }
  c.record(small, "small")
  assert.deepEqual(await c.request(), { results: [small], tools: {} })
  c.record(large, "large")
  const { results: [inline, view] } = await c.request()
  assert.deepEqual(inline, small)
  assert.equal(view.$mcpOutput, "mcp_output_read")
  assert.equal((await c.read({ ref: view.ref, path: "" })).$mcpOutput, "chunk")
})

test("autoRead budgets one follow-up, including the directory twice, and skips likely chunk chains", async () => {
  const data = { pages: ["x".repeat(120000)] }
  for (const [policy, readLimitBytes, useReader] of [
    [{}, 128000, true], [{}, 16000, false], [{ expectedFraction: 0.9 }, 128000, false],
    [{ expectedFraction: 0.9, overheadBytes: 11000 }, 128000, true],
    [{ expectedFraction: 1, overheadBytes: 0 }, 128000, false],
    [{ expectedFraction: -1 }, 128000, false], [{ expectedFraction: "0.1" }, 128000, false],
    [{ overheadBytes: -1 }, 128000, false], [false, 128000, false], [null, 128000, false],
  ]) {
    const c = await client({ autoRead: { [tool]: policy }, readLimitBytes })
    c.record(data)
    const { results: [view], tools } = await c.request()
    assert.equal(!!tools.mcp_output_read, useReader)
    if (useReader) assert.deepEqual(await c.read({ ref: view.ref, path: "" }), data)
    else assert.deepEqual(view, data)
  }
})

test("autoRead counts the restored size, previews and the configured tool only", async () => {
  const policy = { expectedFraction: 0.5, overheadBytes: 0 }
  for (const options of [{ compactFullText: [tool] }, { previewReads: { [tool]: [{ path: "/pages" }] } }]) {
    const c = await client({ autoRead: { [tool]: policy }, ...options })
    const state = c.record()
    assert.deepEqual(await c.request(), { tools: {}, results: [JSON.parse(state.content[0].text)] })
  }
  const legacy = await client({ autoRead: { "other.tool": policy } })
  legacy.record()
  assert.equal((await legacy.request()).results[0].$mcpOutput, "mcp_output_read")
})

test("a recent cache hit can make a smaller range worthwhile, while slow source steps favor inline", async () => {
  const data = { pages: ["x".repeat(30000)] }
  for (const [cached, ms, read] of [[8000, 2000, true], [0, 2000, false], [8000, 2001, false]]) {
    const c = await client({ autoRead: { [tool]: { expectedFraction: 0.2, maxStepMs: 2000 } } })
    c.record(data)
    Object.assign(c.history[0], {
      time: {created: 1000, streamed: 1000 + ms, completed: 9000},
      tokens: {input: 12000 - cached, cache: {read: cached, write: 0}},
    })
    const { results: [view], tools } = await c.request()
    assert.equal(!!tools.mcp_output_read, read)
    if (!read) assert.deepEqual(view, data)
    else assert.equal(view.$mcpOutput, "mcp_output_read")
  }
})

test("unknown measurements leave the size rule intact and invalid limits keep ordinary delivery", async () => {
  const fast = { created: 1, streamed: 501 }
  const warm = { input: 100, cache: { read: 9900, write: 0 } }
  for (const [size, time, tokens, maxStepMs, read] of [
    [30000, undefined, warm, 2000, false], [80000, undefined, undefined, 2000, true],
    [30000, fast, { input: -1, cache: warm.cache }, 2000, false],
    [30000, fast, { input: 100, cache: { read: 9900, write: 30000 } }, 2000, false],
    [30000, fast, warm, undefined, false], [80000, fast, warm, "2000", false],
    [80000, fast, warm, 0, false], [80000, fast, { input: 0, cache: { read: 0, write: 0 } }, 2000, true],
  ]) {
    const c = await client({ autoRead: { [tool]: { expectedFraction: 0.1, maxStepMs } } })
    c.record({ text: "x".repeat(size) })
    Object.assign(c.history[0], { time, tokens })
    assert.equal(!!(await c.request()).tools.mcp_output_read, read)
  }
})

test("a later slow step cannot change a prior directory or disable retrieval", async () => {
  const c = await client({ readLimitBytes: 50000, autoRead: { [tool]: { expectedFraction: 0.1, maxStepMs: 1500 } } })
  const data = { pages: ["abc".repeat(10000)] }
  c.record(data, "first")
  Object.assign(c.history[0], { time: { created: 100, streamed: 1300 },
    tokens: { input: 2000, cache: { read: 8000, write: 0 } } })
  const { results: [initial] } = await c.request()
  assert.equal(initial.$mcpOutput, "mcp_output_read")
  c.record(data, "later")
  Object.assign(c.history[1], { time: { created: 1800, streamed: 5200 }, tokens: c.history[0].tokens })
  assert.deepEqual((await c.request()).results, [initial, data])
  assert.deepEqual(await c.read({ ref: initial.ref, path: "" }), data)
})

test("firstRead sends only server arguments and supplies the chosen fields before a reader turn", async () => {
  const c = await client({ firstRead: [tool], compactFullText: [tool] })
  assert.equal(c.source.input.properties._mcpOutput?.type, "array")
  assert.deepEqual(c.source.input.required, ["file"])
  const picks = [{ path: "/pages", start: 1, count: 1 }, { path: "/warning" }]
  const state = await c.call({ file: "doc", _mcpOutput: picks })
  assert.deepEqual(c.received, [{ file: "doc" }])
  assert.equal(state.output, value)
  const { results: [view] } = await c.request()
  assert.deepEqual(view.preview, [{ ...picks[0], value: [pages[1]] }, { ...picks[1], value: "partial" }])
  assert.deepEqual(await c.read({ref: view.ref, path: ""}), value)
})

test("per-call picks override defaults without affecting later calls or other sessions", async () => {
  const c = await client({ firstRead: [tool], autoRead: { [tool]: {} },
    previewReads: { [tool]: [{path: "/warning"}] } })
  await c.call({ file: "a", _mcpOutput: [{path: "/pages/1/text"}] }, "a")
  await c.call({ file: "b" }, "b")
  await c.call({ file: "c", _mcpOutput: [{path: "/absent"}] }, "c")
  const { results: [picked, normal, invalid] } = await c.request()
  assert.deepEqual(picked.preview, [{path: "/pages/1/text", value: "end"}])
  assert.deepEqual(normal, value)
  assert.deepEqual(invalid, value)
  await assert.rejects(c.read({ ref: picked.ref, path: "" }, { ...scope, sessionID: "two" }), /Unavailable/)
})

test("unselected tools, missing schema permission and an existing server property keep their inputs", async () => {
  const conflict = {type: "object", properties: {_mcpOutput: {type: "string"}}}
  for (const [opts, fields] of [
    [{onDemand: []}, {}], [{tools: []}, {}], [{firstRead: ["other.foo"]}, {}],
    [{}, {input: conflict}], [{}, {output: undefined}],
    [{}, {options: {namespace: "docs", codemode: {input: conflict}}}],
  ]) {
    const c = await client({firstRead: [tool], ...opts}, [], fields)
    await c.call({_mcpOutput: "native"})
    assert.deepEqual(c.received, [{_mcpOutput: "native"}])
  }
  const allowed = await client({firstRead: [tool], allowMissingSchema: [tool]}, [], {output: undefined})
  assert.equal(allowed.source.input.properties._mcpOutput.type, "array")
})

test("firstRead preserves existing tool metadata when its local key is occupied", async () => {
  const metadata = { mcpOutputFirst: "in use", notice: "keep" }
  const result = { output: value, metadata, content: [{type: "text", text: JSON.stringify(value)}] }
  const c = await client({firstRead: [tool]}, [], {execute: async () => result})
  const state = await c.call({ _mcpOutput: [{ path: "/warning" }] })
  assert.equal(state.metadata.mcpOutputFirst, "in use")
  assert.equal(state.metadata.notice, "keep")
  assert.deepEqual((await c.request()).results, [value])
})

test("a foreign metadata array cannot select fields when the caller omitted firstRead arguments", async () => {
  const metadata = { mcpOutputFirst: [{ path: "/warning" }] }
  const result = { output: value, metadata, content: [{type: "text", text: JSON.stringify(value)}] }
  const c = await client({firstRead: [tool]}, [], {execute: async () => result})
  await c.call({ file: "doc" })
  assert.deepEqual((await c.request()).results, [value])
})

test("guardedFirstRead keeps the full source when no fields are requested, even with a configured preview", async () => {
  const c = await client({ guardedFirstRead: [tool], previewReads: { [tool]: [{ path: "/warning" }] } })
  await c.call({ file: "doc" })
  assert.deepEqual(await c.request(), { results: [value], tools: {} })
  assert.match(c.source.input.properties._mcpOutput.description, /omit.*full/i)
  await c.call({ file: "doc", _mcpOutput: [{ path: "/warning" }] }, "selected")
  assert.deepEqual(c.received, [{file: "doc"}, {file: "doc"}])
  const {results: [inline, view]} = await c.request()
  assert.deepEqual(inline, value)
  assert.deepEqual(view.preview, [{path: "/warning", value: "partial"}])
  assert.deepEqual(await c.read({ref: view.ref, path: ""}), value)
})

test("guarded previews distinguish total pages from returned counts and retain only known scalars", async () => {
  const doc = { ...value, total_pages: 3, extracted_pages: [1, 2], truncated: true, max_chars: 3200,
    width: 1200, height: 1500, line_count: 0, hasMore: false, page_count: { private: true }, id: 41 }
  const c = await client({ guardedFirstRead: [tool], compactFullText: [tool] }, [], {
    execute: async () => ({ output: doc, content: [{ type: "text", text: JSON.stringify(doc) }] })
  })
  await c.call({ _mcpOutput: [{ path: "/pages/1/text" }, { path: "/width" }] })
  const {results: [view]} = await c.request()
  assert.equal(view.fields.pages, 2)
  assert.equal(view.warning, "partial")
  assert.deepEqual(view.metadata, {total_pages: 3, truncated: true, max_chars: 3200,
    height: 1500, line_count: 0, hasMore: false})
  assert.equal(view.preview[1].value, 1200)
  assert.deepEqual(await c.read({ref: view.ref, path: ""}), doc)
})

test("guarded selection repairs unique spelling differences and the last array index, never object keys named -1", async () => {
  const doc = { ...value, total_pages: 3, "a/b": {"-1": "literal"}, page_id: 1, pageId: 2 }
  const make = options => client(options, [], {
    execute: async () => ({ output: doc, content: [{ type: "text", text: JSON.stringify(doc) }] })
  })
  const c = await make({ guardedFirstRead: [tool], batchRead: true })
  const picks = [{path: "/totalPages"}, {path: "/PAGES/-1/Text"}, {path: "/a~1b/-1"}, {path: "/pageId"}]
  await c.call({ _mcpOutput: picks })
  const {results: [view]} = await c.request()
  assert.deepEqual(view.preview, [
    {path: "/totalPages", resolvedPath: "/total_pages", value: 3},
    {path: "/PAGES/-1/Text", resolvedPath: "/pages/1/text", value: "end"},
    {path: "/a~1b/-1", value: "literal"}, {path: "/pageId", value: 2},
  ])
  assert.equal(view.metadata, undefined)
  assert.equal(await c.read({ref: view.ref, path: "/pages/-1/text"}), "end")
  assert.deepEqual(await c.read({ref: view.ref, path: picks}), [3, "end", "literal", 2])
  for (const path of ["/page-id", "/total", "/pages/-2", "/pages/02", "/toString", "/~2"]) {
    await assert.rejects(c.read({ref: view.ref, path}))
    await c.call({ _mcpOutput: [{path}] }, path)
    assert.deepEqual((await c.request()).results.at(-1), doc)
  }
  const strict = await make({firstRead: [tool]})
  await strict.call({ _mcpOutput: picks })
  assert.deepEqual((await strict.request()).results, [doc])
})

test("a bad member of a guarded follow-up is reported without discarding other values", async () => {
  const c = await client({guardedFirstRead: [tool], batchRead: true})
  await c.call({ _mcpOutput: [{path: "/warning"}] })
  const {results: [{ref}]} = await c.request()
  const path = [{path: "/pages/-1/text"}, {path: "/nowhere"}, {path: "/warning"},
    {path: "/warning", start: 1, count: 1}]
  const result = await c.read({ref, path})
  assert.deepEqual(result, {$mcpOutput: "partial", items: [
    {value: "end", resolvedPath: "/pages/1/text"}, {error: "JSON Pointer not found"},
    {value: "partial"}, {error: "Invalid array range"},
  ]})
  await assert.rejects(c.read({ref, path: [null]}))
  await assert.rejects(c.read({ref, path}, {...scope, sessionID: "two"}))
  assert.deepEqual(await c.read({ref, path: ""}), value)
  await c.call({ _mcpOutput: path }, "mixed")
  assert.deepEqual((await c.request()).results.at(-1), value)
})

test("guarded omission takes priority over firstRead and keeps compact inline data reversible", async () => {
  const { restoreFullText } = await import("../restore.mjs")
  const c = await client({firstRead: [tool], guardedFirstRead: [tool], compactFullText: [tool],
    autoRead: { [tool]: {expectedFraction: 0, overheadBytes: 0} }})
  await c.call({})
  await c.call({ _mcpOutput: [{path: "/PAGES/-1/text"}] }, "selected")
  const {results: [inline, view]} = await c.request()
  assert.deepEqual(restoreFullText(inline), value)
  assert.equal(view.preview[0].resolvedPath, "/pages/1/text")
  assert.deepEqual(await c.read({ref: view.ref, path: ""}), value)
  const other = await client({ guardedFirstRead: ["another.tool"], firstRead: [tool] })
  await other.call({ _mcpOutput: [{path: "/pages/-1/text"}] })
  assert.deepEqual((await other.request()).results, [value])
})

test("autoPreview has no selector schema, directory or reader on a small result", async () => {
  const c = await client({autoPreview: [tool]}, [{type: "user", text: "Read page 1"}])
  assert.deepEqual((await c.request()).tools, {})
  assert.equal(c.source.input.properties._mcpOutput, undefined)
  await c.call({file: "doc"})
  assert.deepEqual(await c.request(), {results: [value], tools: {}})
})

function documentPages(n = 12) {
  const pages = Array.from({length: n}, (_, i) => ({page_number: i + 1, text: ("第" + (i + 1) + "页").repeat(260)}))
  return {pages, total_pages: n, full_text: pages.map(p => p.text).join("\n")}
}

test("autoPreview delivers one numbered page with the document total and supports full recovery", async () => {
  const doc = documentPages()
  for (const text of ["What is printed on page 10?", "读一下第 10 页的内容"]) {
    const c = await client({autoPreview: [tool], compactFullText: [tool], readLimitBytes: 100000},
      [{type: "user", text}])
    c.record(doc)
    const {results: [view]} = await c.request()
    assert.deepEqual(view.preview, [{path: "/pages/9", value: doc.pages[9]}])
    assert.deepEqual(view.metadata, {total_pages: 12})
    c.history.push({type: "user", text: "What is on page 4?"})
    assert.deepEqual((await c.request()).results[0], view)
    assert.deepEqual(await c.read({ref: view.ref, path: ""}), doc)
  }
})

test("autoPreview stays inline when a target, page numbering or source association is uncertain", async () => {
  const doc = documentPages()
  const shuffled = [...doc.pages].reverse()
  const user = text => ({type:"user", text})
  for (const [history, input] of [
    [[], doc], [[user("Summarize everything")], doc], [[user("page 1 and 4")], doc],
    [[user("page 2–5")], doc], [[user("第2页和第4页")], doc],
    [[user("page 13")], doc], [[user("page 1")], {...doc, pages: shuffled}],
    [[user("page 2")], {...doc, total_pages: 13}], [[user("page 1")], {...doc, truncated: true}],
    [[user("page 1")], {...doc, warning: "partial"}],
    [[user("page 1"), {type:"assistant", agent:"other", content:[]}], doc],
  ]) {
    const c = await client({autoPreview: [tool]}, history)
    c.record(input)
    assert.equal((await c.request()).results[0].$mcpOutput, undefined)
  }
  const c = await client({autoPreview: [tool]}, [user("page 1")])
  c.record(doc)
  c.history.at(-1).content.push({...c.history.at(-1).content[0],id:"other"})
  assert.deepEqual((await c.request()).results, [doc])
})

test("autoPreview measures the whole preview against retained UTF-8 bytes, including fixed field targets", async () => {
  const opts = {autoPreview: [tool], previewReads: {[tool]: [{path: "/target"}]}}
  const c = await client(opts)
  c.record({target:"a", extra:"b".repeat(16000)}, "small")
  c.record({target:"字".repeat(2000), extra:"b".repeat(14000)}, "broad")
  c.record({target:"x".repeat(4950), extra:"b".repeat(15050)}, "overhead")
  c.record({target:"a", extra:"字".repeat(6000)}, "narrow")
  const {results} = await c.request()
  assert.deepEqual(results.map(v => !!v.preview), [false,false,false,true])
  assert.deepEqual(results[3].preview, [{path:"/target",value:"a"}])
  const large = documentPages()
  large.pages[0].text = "x".repeat(32000)
  const p = await client({autoPreview:[tool]}, [{type:"user",text:"page 1"}])
  p.record(large)
  assert.deepEqual((await p.request()).results, [large])
})

test("autoPreview can use an explicit JSON Pointer outside a paged document without a preset", async () => {
  const doc = {result: {"a/b": {title: "Report"}}, text: "z".repeat(20000)}
  const c = await client({autoPreview:[tool]}, [{type:"user", text:"Read JSON Pointer `/result/a~1b/title`."}])
  c.record(doc)
  const {results:[view]} = await c.request()
  assert.deepEqual(view.preview, [{path:"/result/a~1b/title", value:"Report"}])
  for (const text of ["Read /result/a~1b/title", "JSON Pointer `/missing`", "JSON Pointer `/result` and JSON Pointer `/text`"]) {
    const other = await client({autoPreview: [tool]}, [{type:"user",text}])
    other.record(doc)
    assert.deepEqual((await other.request()).results,[doc])
  }
})

test("autoPreview weighs fixed ranges against compact results from the published real PDF server", async () => {
  const { readFileSync } = await import("node:fs")
  const input = readFileSync(new URL("../evidence/feedback.jsonl", import.meta.url), "utf8")
  const records = new Map(input.trim().split("\n").map(line => JSON.parse(line)))
  for (const [name, narrow, broad] of [["pdf-open", 4, 5], ["pdf-late", 11, 13]]) {
    const doc = records.get(name + ".eager").source
    for (const count of [narrow, broad]) {
      const ranges = [{path: "/pages", start: 0, count}]
      const c = await client({autoPreview:[tool], compactFullText:[tool], previewReads:{[tool]: ranges}})
      c.record(doc)
      const {results:[view]} = await c.request()
      if (count === narrow) assert.deepEqual(view.preview[0].value, doc.pages.slice(0, count))
      else assert.equal(view.$mcpOutput, "full_text/v1")
    }
  }
})

test("autoPreview respects the existing selector, forecast, reader visibility and schema gates", async () => {
  const doc = documentPages()
  const prompt = () => [{type:"user", text:"page 2"}]
  const exact = await client({autoPreview:[tool], guardedFirstRead:[tool]}, prompt())
  assert.equal(exact.source.input.properties._mcpOutput.type, "array")
  exact.record(doc)
  assert.deepEqual((await exact.request()).results, [doc])
  const veto = await client({autoPreview:[tool], autoRead:{[tool]:{expectedFraction:1}}, stableReader:true}, prompt())
  veto.record(doc)
  const {results, tools} = await veto.request()
  assert.deepEqual(results, [doc])
  assert.equal(tools.mcp_output_read, veto.reader)
  for (const [opts, schema] of [[{tools:[]},{}], [{onDemand:[]},{}], [{},{output:undefined}]]) {
    const skipped = await client({autoPreview:[tool], ...opts}, prompt(), schema)
    skipped.record(doc)
    assert.deepEqual((await skipped.request()).results, [doc])
  }
})

test("cacheAwarePreview holds the reader stable and uses only the source cache signal", async () => {
  const doc = documentPages()
  const options = {cacheAwarePreview: [tool], compactFullText:[tool], readLimitBytes:100000}
  const make = async tokens => {
    const c = await client(options, [{type:"user", text:"Read page 4"}])
    assert.equal((await c.request()).tools.mcp_output_read, c.reader)
    assert.equal(c.source.input.properties._mcpOutput, undefined)
    c.record(doc)
    c.history.at(-1).tokens = tokens
    return c
  }
  const hot = await make({input: 0, cache: {read: 2000, write: 0}})
  const inline = await hot.request()
  assert.equal(inline.tools.mcp_output_read, hot.reader)
  assert.equal(inline.results[0].$mcpOutput, "full_text/v1")
  for (const signal of [undefined, {input:0, cache:{read:1, write:-1}},
    {input:0, cache:{read:0, write:0}}, {input:0, cache:{read:100, write:1900}}]) {
    const c = await make(signal)
    const {results:[view], tools} = await c.request()
    assert.equal(tools.mcp_output_read, c.reader)
    assert.deepEqual(view.preview, [{path:"/pages/3",value:doc.pages[3]}])
    c.history.push({type:"assistant", agent:"build", content:[], tokens:{input:0, cache:{read:9000,write:0}}})
    assert.deepEqual(await c.read({ref:view.ref,path:""}), doc)
  }
})

test("cacheAwarePreview can preview a narrow target even with a hot prefix and never overrides the safety gates", async () => {
  const options = {cacheAwarePreview:[tool], previewReads:{[tool]:[{path:"/answer"}]}}
  const doc = {answer:"enough", filler:"z".repeat(150000)}
  const c = await client(options)
  c.record(doc, "big")
  c.record({...doc, warning:"partial"}, "cut")
  c.record({answer:"short"}, "tiny")
  for (const m of c.history) m.tokens = {input:0, cache:{read:10000, write:0}}
  const {results: [view, cut, tiny]} = await c.request()
  assert.deepEqual(view.preview, [{path:"/answer",value:"enough"}])
  assert.equal(cut.warning, "partial")
  assert.equal(cut.filler, doc.filler)
  assert.deepEqual(tiny, {answer:"short"})
  for (const override of [{onDemand:[]}, {firstRead:[tool]}, {guardedFirstRead:[tool]}, {tools:[]}]) {
    const other = await client({...options, ...override})
    assert.equal((await other.request()).tools.mcp_output_read, undefined)
  }
})

test("reuseDocuments references the first visible copy, preserves fresh access and invalidates changed content", async () => {
  const options = {reuseDocuments:[tool]}
  const doc = {name:"a.txt", details:{a:"x".repeat(800), b:[1,2]}}
  const c = await client(options)
  assert.equal((await c.request()).tools.mcp_output_read, c.reader)
  c.record(doc, "first")
  c.record({details:{b:[1,2], a:doc.details.a}, name:"a.txt"}, "second")
  c.record({...doc, details:{...doc.details, b:[2,1]}}, "changed")
  c.record(doc, "last")
  const {results:[initial, second, changed, last]} = await c.request()
  assert.deepEqual(initial, doc)
  assert.equal(second.sameAsCall, "first")
  assert.equal(last.sameAsCall, "first")
  assert.notEqual(second.ref, last.ref)
  assert.deepEqual(await c.read({ref:second.ref,path:""}), doc)
  assert.deepEqual(changed.details.b, [2,1])
  assert.deepEqual((await (await client({}, c.history)).request()).results[1].fields,
    {details:"object", name:"string"})
  c.history.shift()
  assert.deepEqual((await c.request()).results[0], doc)
  await assert.rejects(c.read({ref:last.ref,path:""}, {...scope,sessionID:"other"}), /Unavailable/)
})

test("reuseDocuments shares only previously shown pages, keeping metadata and full recovery", async () => {
  const doc = documentPages()
  const c = await client({reuseDocuments:[tool], compactFullText:[tool], readLimitBytes:100000})
  for (const [n,id] of [[2,"a"],[8,"b"],[2,"c"]]) {
    c.history.push({type:"user", text:"Read page " + n})
    c.record(doc, id)
  }
  const {results:[first, other, again]} = await c.request()
  assert.deepEqual(first.preview[0].value, doc.pages[1])
  assert.deepEqual(other.preview[0].value, doc.pages[7])
  assert.equal(again.sameAsCall, "a")
  assert.equal(again.preview, undefined)
  assert.deepEqual(again.paths, ["/pages/1"])
  assert.deepEqual(again.metadata, {total_pages:12})
  assert.deepEqual(await c.read({ref:again.ref,path:""}), doc)
  c.history[1].content[0].state.metadata.truncated = true
  assert.deepEqual((await c.request()).results[2].preview, first.preview)
})

test("reuseDocuments recognizes a visible complete read of another page and checks its bytes", async () => {
  const doc = documentPages()
  const c = await client({reuseDocuments:[tool], readLimitBytes:100000}, [{type:"user", text:"Read page 2"}])
  c.record(doc, "first")
  const {results:[{ref}]} = await c.request()
  const input = {ref, path:"/pages/7"}
  const text = JSON.stringify(await c.read(input))
  const state = {status:"completed", input, content:[{type:"text", text}]}
  c.history.push({type:"assistant", agent:"build", content:[{type:"tool", id:"read", name:"mcp_output_read", state}]})
  c.history.push({type:"user", text:"Read page 8"})
  c.record(doc, "next")
  assert.equal((await c.request()).results[2].sameAsCall, "read")
  state.content[0].text = "{}"
  assert.deepEqual((await c.request()).results[2].preview[0].value, doc.pages[7])
  state.content[0].text = text
  state.input = {...input, chunk:0}
  assert.deepEqual((await c.request()).results[2].preview[0].value, doc.pages[7])
})

test("reuseDocuments needs an intact copy in the outgoing messages and never shares warnings or truncated rows", async () => {
  const c = await client({reuseDocuments:[tool]})
  const doc = {text:"abc".repeat(700)}
  c.record(doc, "prior")
  c.record(doc, "latest")
  for (const adjust of [
    messages => messages.shift(),
    messages => { messages[0].content[0].result.value = "{}" },
  ]) assert.deepEqual((await c.request(scope, undefined, adjust)).results.at(-1), doc)
  assert.deepEqual((await c.request({...scope, agent:"plan"})).results, [doc,doc])
  for (const flag of [{truncated:true}, {warning:"partial"}, {hasMore:true}]) {
    const item = {...doc,...flag}
    const other = await client({reuseDocuments:[tool]})
    other.record(item,"x")
    other.record(item,"y")
    assert.deepEqual((await other.request()).results,[item,item])
  }
  for (const mode of [{firstRead:[tool]}, {guardedFirstRead:[tool]}, {cacheAwarePreview:[tool]}]) {
    const other = await client({reuseDocuments:[tool], ...mode})
    other.record(doc,"x")
    other.record(doc,"y")
    assert.equal((await other.request()).results[1].sameAsCall, undefined)
  }
})

async function localFile(t) {
  const dir = await mkdtemp(join(await realpath(tmpdir()), "reader-"))
  t.after(() => rm(dir,{recursive:true,force:true}))
  const file = join(dir,"report")
  await writeFile(file,"before")
  return {tool, argument:"file", args:{file}, revision:"parser-1"}
}

async function followFile(c, question, adjust, who = scope) {
  const user = {type:"user",text:question}
  c.history.push(user)
  const tools = {mcp_output_read:c.reader,docs_extract:c.source}
  const messages = c.history.filter(m => m.type==="assistant").map(m => ({
    role:"tool",content:m.content.map(({id,name,state}) => ({
      id,name,type:"tool-result",result:{type:"text", value:state.content[0].text}
    }))
  }))
  const current = {role:"user",content:[{type:"text",text:question}]}
  messages.push(current)
  adjust?.(messages)
  await c.context({...who, tools, messages})
  return {tools,text:current.content.map(p=>p.text).join(""), results:messages.slice(0,-1).map(m=>JSON.parse(m.content[0].result.value))}
}

function fileClient(currentFile, doc, history = [], directory) {
  return client({reuseDocuments:[tool],currentFile}, history, {
    execute:async () => ({output:doc, content:[{type:"text",text:JSON.stringify(doc)}]})
  }, directory)
}

test("an explicit current-file follow-up can skip a repeat, but a same-size edit with restored mtime must refresh", async t => {
  const rule = await localFile(t)
  const c = await fileClient(rule, {content:"before"})
  await c.call(rule.args,"original")
  const prompt = "Current file: what changed?"
  const resumed = await fileClient(rule, {}, c.history)
  assert.match((await followFile(resumed,prompt)).text,/Verified unchanged/)
  const before = await stat(rule.args.file)
  await writeFile(rule.args.file,"during")
  await utimes(rule.args.file,before.atime,before.mtime)
  assert.doesNotMatch((await followFile(resumed,prompt)).text,/Verified unchanged/)
})

test("current-file fills a missing page or literal field only in the tool result and once per request", async t => {
  const rule = await localFile(t)
  const doc = documentPages()
  const c = await fileClient(rule,doc,[{type:"user",text:"Read page 3"}])
  await c.call(rule.args,"initial")
  for (const question of ["show page 4", "give JSON Pointer `/pages/3`"]) {
    const {text,results:[view]} = await followFile(c,"Current file: "+question)
    assert.match(text,/Verified unchanged/)
    assert.deepEqual(view.preview.map(x=>x.value),[doc.pages[2],doc.pages[3]])
    assert.ok(!text.includes(doc.pages[3].text))
  }
  const hit = await followFile(c,"Current file: show page 3")
  assert.equal(hit.results[0].preview.length,1)
  for (const q of ["show page 4 and page 3","give JSON Pointer `/missing`","give JSON Pointer `/pages`"]) {
    const out = await followFile(c,"Current file: "+q)
    assert.doesNotMatch(out.text,/Verified unchanged/)
    assert.equal(out.results[0].preview.length,1)
  }
  const plain = await fileClient({...rule,fill:false},doc,c.history)
  const out = await followFile(plain,"Current file: show page 4")
  assert.match(out.text,/Verified unchanged/)
  assert.equal(out.results[0].preview.length,1)
})

test("current-file rejects incompatible arguments, session, revision, missing tool and invisible or altered copies", async t => {
  const rule = await localFile(t)
  const c = await fileClient(rule, {content:"ok".repeat(400)})
  await c.call(rule.args,"first")
  const q = "Current file: check it"
  assert.doesNotMatch((await followFile(c,"Different task")).text,/Verified unchanged/)
  for (const change of [{revision:"new"}, {args:{...rule.args,lang:"de"}}]) {
    const other = await fileClient({...rule,...change},{},c.history)
    assert.doesNotMatch((await followFile(other,q)).text,/Verified unchanged/)
  }
  for (const adjust of [m=>m.shift(),m=>{ m[0].content[0].result.value="{}" }]) {
    assert.doesNotMatch((await followFile(c,q,adjust)).text,/Verified unchanged/)
  }
  for (const who of [{...scope,agent:"plan"},{...scope,sessionID:"else"}]) {
    assert.doesNotMatch((await followFile(c,q,undefined,who)).text,/Verified unchanged/)
  }
  const last = {role:"user", content:[{type:"text",text:q}]}
  const src = {role:"tool",content:[{type:"tool-result",id:"first",name:"docs_extract",
    result:{type:"text",value:c.history[0].content[0].state.content[0].text}}]}
  await c.context({...scope, tools:{mcp_output_read:c.reader}, messages:[src,last]})
  assert.doesNotMatch(last.content[0].text,/Verified unchanged/)
  await c.call({...rule.args,lang:"de"},"other")
  assert.doesNotMatch((await followFile(c,q)).text,/Verified unchanged/)
})

test("current-file skips neither replaced or linked files nor files modified during extraction",async t => {
  const rule = await localFile(t)
  const path = rule.args.file
  const c = await fileClient(rule, {content:"before"})
  const q = "Current file: read it"
  await c.call(rule.args,"first")
  await rename(path,path+".old")
  await symlink(path+".old",path)
  assert.doesNotMatch((await followFile(c,q)).text,/Verified unchanged/)
  await rm(path)
  assert.doesNotMatch((await followFile(c,q)).text,/Verified unchanged/)
  await writeFile(path,"before")
  assert.doesNotMatch((await followFile(c,q)).text,/Verified unchanged/)
  const changed = await client({currentFile:rule,reuseDocuments:[tool]},[],{execute:async () => {
    await writeFile(path,"after")
    return {output:{content:"before"},content:[{type:"text",text:'{"content":"before"}'}]}
  }})
  await changed.call(rule.args,"initial")
  assert.doesNotMatch((await followFile(changed,q)).text,/Verified unchanged/)
})

test("current-file counts both previews and their wrapper against the quarter limit", async t => {
  const rule = await localFile(t)
  for (const n of [8,9]) {
    const doc = {total_pages:n,pages:Array.from({length:n},(_,i)=>({page_number:i+1,text:"x".repeat(2600)}))}
    const c = await fileClient(rule,doc,[{type:"user",text:"Current file: show page 3"}])
    await c.call(rule.args,"first")
    const out = await followFile(c,"Current file: show page 5")
    assert.equal(out.text.includes("Verified unchanged"),n===9)
    assert.equal(out.results[0].preview.length,n===9 ? 2 : 1)
  }
})

test("current-file leaves short results from other arguments under the normal marking floor", async t => {
  const rule = await localFile(t)
  const doc = {content:"q".repeat(432)}
  const c = await fileClient(rule,doc)
  for (const id of ["a","b"]) await c.call({...rule.args,language:"de"},id)
  assert.deepEqual((await c.request()).results,[doc,doc])
})

test("compact reader accepts the display /data prefix only when the original has no data key", async () => {
  const c = await client({compactFullText:[tool],batchRead:true})
  const lines = [{text:"abc".repeat(320)}, {text:"end"}]
  const doc = {lines,full_text:lines.map(line=>line.text).join("\n")}
  c.record(doc)
  const {results:[{ref}]} = await c.request()
  assert.deepEqual(await c.read({ref,path:"/data"}),doc)
  assert.deepEqual(await c.read({ref,path:"/data/lines",start:1,count:1}),[lines[1]])
  assert.deepEqual(await c.read({ref,path:[{path:"/data/lines/0/text"},{path:"/full_text"}]}),
    [lines[0].text,doc.full_text])
  c.record({...doc,data:{lines:[1]}},"other")
  const {results:[,other]} = await c.request()
  assert.deepEqual(await c.read({ref:other.ref,path:"/data/lines"}),[1])
  await assert.rejects(c.read({ref:other.ref,path:"/data/full_text"}),/not found/)
  const raw = await client()
  raw.record(doc)
  const {results:[original]} = await raw.request()
  await assert.rejects(raw.read({ref:original.ref,path:"/data/lines"}),/not found/)
})

const model = {providerID:"openai",id:"gpt-5.5"}
async function localOpen(c, text, options={}) {
  c.history.push({type:"user",text})
  const tools = {mcp_output_read:c.reader,docs_extract:c.source}
  const content = [{type:"text",text}]
  await c.context({...scope,model,tools,messages:[{role:"user",content}]})
  const body = {model:model.id,stream:true,input:[{role:"user",content:content[0].text}],
    tools:[{type:"function",name:"docs_extract"}],...options}
  const event = {...scope,kind:"primary",model,request:new Request("https://example.invalid/v1/responses",
    {method:"POST",body:JSON.stringify(body)})}
  await c.http(event)
  return event
}

test("local refresh requests only the pinned tool and arguments before the first model turn",async t=>{
  const rule = {...await localFile(t),refresh:"openai-http"}
  const c = await fileClient(rule,{content:"one"})
  assert.equal((await localOpen(c,"Other prompt")).response,undefined)
  const event = await localOpen(c,"Current file: open a different file instead")
  const stream = await event.response.text()
  const end = JSON.parse(stream.trim().split("\n").at(-1).slice(6))
  assert.equal(end.type,"response.completed")
  const [call] = end.response.output
  assert.equal(call.name,"docs_extract")
  assert.deepEqual(JSON.parse(call.arguments), rule.args)
  assert.equal(end.response.usage.total_tokens,0)
  await assert.rejects(localOpen(c,"Current file: check",{tools:[]}),/Missing local refresh result/)
  await assert.rejects(localOpen(c,"Current file: check",{tools:[]}),/Unmatched local refresh request/)
  assert.throws(()=>c.ws({...scope,kind:"primary"}),/requires HTTP/)
  assert.equal((await fileClient({...rule,refresh:undefined},{})).http,undefined)
})

test("refresh blocks the answer when the native step failed, disappeared or changed",async t=>{
  const rule = {...await localFile(t),refresh:"openai-http"}
  const c = await fileClient(rule,{content:"verified"})
  const event = await localOpen(c,"Current file: check")
  const id = JSON.parse((await event.response.text()).trim().split("\n").at(-1).slice(6)).response.output[0].call_id
  const tools = {mcp_output_read:c.reader,docs_extract:c.source}
  const check = (value,override=tools)=>c.context({...scope,model,tools:override,
    messages:[{role:"tool",content:[{type:"tool-result",id,name:"docs_extract",result:{type:"text",value}}]}]})
  await assert.rejects(check("error"),/refresh/i)
  const reply = await c.call(rule.args,id)
  const value = reply.content[0].text
  await check(value)
  await assert.rejects(check("altered"),/refresh/i)
  await assert.rejects(check(value,{}),/refresh/i)
  await writeFile(rule.args.file,"during")
  await assert.rejects(check(value),/refresh/i)
})

test("local refresh refuses an invalid binding, missing file and symlink before dispatch",async t=>{
  const rule = {...await localFile(t),refresh:"openai-http"}
  await assert.rejects(fileClient({...rule,revision:""},{}),/refresh/i)
  await rename(rule.args.file,rule.args.file+".other")
  const c = await fileClient(rule,{})
  const q = "Current file: show page 2"
  await assert.rejects(localOpen(c,q),/refresh/i)
  await symlink(rule.args.file+".other",rule.args.file)
  await assert.rejects(localOpen(c,q),/refresh/i)
})

test("only a verified numbered page may hide the reader, a pointer keeps access",async t=>{
  const rule = {...await localFile(t),refresh:"openai-http"}
  const doc = documentPages()
  const c = await fileClient(rule,doc,[{type:"user",text:"Read page 3"}])
  await c.call(rule.args,"initial")
  const hit = await followFile(c,"Current file: show page 3")
  assert.equal(hit.tools.mcp_output_read,undefined)
  const field = await followFile(c,"Current file: give JSON Pointer `/pages/3`")
  assert.equal(field.tools.mcp_output_read,c.reader)
  let json = ""
  for (let chunk = 0; ; chunk++) {
    const part = await c.read({ref:field.results[0].ref,path:"",chunk})
    assert.equal(part.$mcpOutput,"chunk")
    json += part.json
    if (part.next === null) break
    assert.equal(part.next,chunk+1)
  }
  assert.deepEqual(JSON.parse(json),doc)
})

const cacheScope = "test-private-scope"
async function outgoing(c, text, extras={}) {
  const tools = {mcp_output_read:c.reader,docs_extract:c.source}
  const history = c.history.filter(m=>m.type==="assistant").map(m=>({
    role:"tool",content:m.content.map(({id,name,state})=>({
      id,name,type:"tool-result",result:{type:"text",value:state.content[0].text}
    }))
  }))
  if (text) {
    c.history.push({type:"user",text})
    history.push({role:"user",content:[{type:"text",text}]})
  }
  await c.context({...scope,model,tools,messages:history})
  const last = history.at(-1)
  const item = text ? {role:"user",content:last.content[0].text} :
    {type:"function_call_output",call_id:last.content[0].id,output:last.content[0].result.value}
  const body = {model:model.id,stream:true,input:[item],
    tools:Object.keys(tools).map(name=>({type:"function",name})),...extras}
  const event = {...scope,kind:"primary",model,request:new Request("https://example.invalid/v1/responses",
    {method:"POST",body:JSON.stringify(body),headers:{"x-test":"preserved"}})}
  await c.http(event)
  assert.equal(event.request.headers.get("x-test"),"preserved")
  return {body:await event.request.json(),history,response:event.response}
}

test("a cache scope keeps a covered page in history, restricts selection and partitions keys",async t=>{
  const rule = {...await localFile(t),refresh:"openai-http",cacheScope}
  const q = "Current file: show page 3"
  async function send(change={},extra={},directory) {
    const c = await fileClient({...rule,...change},documentPages(),[{type:"user",text:q}],directory)
    await c.call(rule.args,"first")
    return (await outgoing(c,q,extra)).body
  }
  const body = await send()
  assert.equal(body.tools.length,2)
  assert.deepEqual(body.tool_choice,{type:"allowed_tools",mode:"auto",tools:[{type:"function",name:"docs_extract"}]})
  assert.equal(body.input[0].content,q)
  assert.match(body.prompt_cache_key,/^mcp-output-[a-f0-9]{32}$/)
  assert.equal((await send()).prompt_cache_key,body.prompt_cache_key)
  assert.notEqual((await send({cacheScope:"second-private-scope"})).prompt_cache_key,body.prompt_cache_key)
  assert.notEqual((await send({},{model:"other"})).prompt_cache_key,body.prompt_cache_key)
  assert.notEqual((await send({},{},"/workspace-b")).prompt_cache_key,body.prompt_cache_key)
  assert.notEqual((await send({revision:"v2-other"})).prompt_cache_key,body.prompt_cache_key)
  assert.notEqual((await send({},{tools:body.tools.toReversed()})).prompt_cache_key,body.prompt_cache_key)
  assert.equal((await send({},{tool_choice:"none"})).tool_choice,"none")
  const restricted = {type:"allowed_tools",mode:"required",tools:[body.tools[0]]}
  assert.deepEqual((await send({},{tool_choice:restricted})).tool_choice,restricted)
  assert.equal((await send({},{tool_choice:{...restricted,mode:"auto"}})).tool_choice,"none")
  await assert.rejects(send({cacheScope:""}),/scope/i)
})

test("a cache-scoped fill appends a verified read and never rewrites the earlier page",async t=>{
  const rule = {...await localFile(t),refresh:"openai-http",cacheScope}
  const doc = documentPages()
  const c = await fileClient(rule,doc,[{type:"user",text:"Read page 3"}])
  await c.call(rule.args,"initial")
  const q = "Current file: show page 4"
  const {history,response} = await outgoing(c,q)
  const original = history[0].content[0].result.value
  assert.equal(JSON.parse(original).preview.length,1)
  const [call] = JSON.parse((await response.text()).trim().split("\n").at(-1).slice(6)).response.output
  assert.equal(call.name,"mcp_output_read")
  const input = JSON.parse(call.arguments)
  assert.deepEqual(input,{ref:JSON.parse(original).ref,path:"/pages/3"})
  const value = JSON.stringify(await c.read(input))
  const state = {status:"completed",content:[{type:"text",text:value}],input}
  c.history.push({type:"assistant",agent:scope.agent,content:[{type:"tool",name:call.name,id:call.call_id,state}]})
  const next = await outgoing(c)
  assert.equal(next.history[0].content[0].result.value,original)
  assert.equal(next.body.tool_choice.tools.some(t=>t.name==="mcp_output_read"),false)
  assert.equal(next.body.input[0].output,JSON.stringify(doc.pages[3]))
  const again = await outgoing(c,q)
  assert.equal(again.response,undefined)
  assert.equal(again.body.prompt_cache_key,next.body.prompt_cache_key)
  state.content[0].text = "{}"
  await assert.rejects(outgoing(c),/stale|missing/i)
  state.content[0].text = value
  await writeFile(rule.args.file,"modified")
  await assert.rejects(outgoing(c),/stale|missing/i)
})

test("only a reader continuation for the verified file turn inherits the routing key",async t=>{
  const rule = {...await localFile(t),refresh:"openai-http",cacheScope}
  const doc = documentPages()
  const q = "Current file: show page 3"
  const c = await fileClient(rule,doc,[{type:"user",text:q}])
  await c.call(rule.args,"initial")
  const {body,history} = await outgoing(c,q)
  const input = {ref:JSON.parse(history[0].content[0].result.value).ref,path:"/pages",start:1,count:1}
  const text = JSON.stringify(await c.read(input))
  const state = {status:"completed",content:[{type:"text",text}],input}
  c.history.push({type:"assistant",agent:scope.agent,content:[{type:"tool",name:"mcp_output_read",id:"read_1",state}]})
  assert.equal((await outgoing(c)).body.prompt_cache_key,body.prompt_cache_key)
  await writeFile(rule.args.file,"modified")
  await assert.rejects(outgoing(c),/stale reader source/)
  c.history.at(-2).text = "An unrelated question"
  assert.equal((await outgoing(c)).body.prompt_cache_key,undefined)
})

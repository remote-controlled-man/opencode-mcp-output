import assert from "node:assert/strict"
import test from "node:test"
import { createHook } from "../adapter.mjs"

const text = (value) => ({ type: "text", text: value })
const image = { type: "file", mime: "image/png", uri: "data:image/png;base64,AAAA" }
const data = { count: 2, records: [{ id: 1 }, { id: 2 }], more: false }

function call(server, name, content, output = data) {
  const id = server + "_" + name.replace(/[^a-zA-Z0-9_-]/g, "_")
  return {
    tool: id, status: "completed", codemode: false,
    info: { id, name, options: { namespace: server }, output: { type: "object" } },
    result: { output, content, metadata: { other: "keep" } },
  }
}

test("direct calls keep all original blocks and append one copy of a typed result", () => {
  const after = createHook({ tools: ["catalog.find_item"] })
  const parts = [image, text("目录"), image, text("two matches")]
  const e = call("catalog", "find_item", parts)
  after(e)
  assert.deepEqual(e.result.content, [...parts, text(JSON.stringify(data))])
  assert.equal(e.result.output, data)
  assert.deepEqual(e.result.metadata, { other: "keep" })
  after(e)
  assert.equal(e.result.content.length, 5)
})

test("requires an exact opt-in, a declared schema, typed JSON and supported content", () => {
  const good = call("catalog", "find_item", [text("matches")])
  for (const options of [{}, { tools: "*" }, { tools: ["catalog.*"] }, { tools: ["another.find_item"] }]) {
    const e = structuredClone(good)
    createHook(options)(e)
    assert.deepEqual(e, good)
  }
  for (const change of [
    (e) => { e.status = "error" }, (e) => { e.info.output = {} },
    (e) => { e.result.output = null }, (e) => { e.result.output = "plain text" },
    (e) => { e.result.content = undefined }, (e) => { e.info = undefined },
    (e) => { e.result.content = [] }, (e) => { e.result.content = [text("a"), { type: "resource" }] },
  ]) {
    const e = structuredClone(good)
    change(e)
    const original = structuredClone(e)
    createHook({ tools: ["catalog.find_item"] })(e)
    assert.deepEqual(e, original)
  }
})

test("JSON mirrors are compared by value, including arrays, types and key order", () => {
  const after = createHook({ tools: ["archives.scan"] })
  const fallback = text(JSON.stringify({ more: false, records: data.records, count: 2 }, null, 2))
  const e = call("archives", "scan", [fallback, image, text("End")])
  after(e)
  assert.deepEqual(e.result.content, [fallback, image, text("End")])
  const other = call("archives", "scan", [text('[true]')], [1])
  other.info.output = { type: "array" }
  after(other)
  assert.deepEqual(other.result.content, [text("[true]"), text("[1]")])
})

test("leave another hook's metadata and non-JSON output alone", () => {
  const after = createHook({ tools: ["catalog.find_item"] })
  const conflict = call("catalog", "find_item", [text("note")])
  conflict.codemode = true
  conflict.result.metadata.mcpOutputProbe = { owner: "other" }
  const invalid = call("catalog", "find_item", [text("note")], { id: 7n })
  for (const e of [conflict, invalid]) {
    const original = structuredClone(e)
    after(e)
    assert.deepEqual(e, original)
  }
})

function nested(after, caption, server = "catalog", name = "find_item") {
  const e = call(server, name, [image, text(caption), text(JSON.stringify(data)), text("尾注"), image])
  e.codemode = true
  after(e)
  assert.equal(e.result.output, data)
  assert.equal(e.result.metadata.other, "keep")
  return { tool: server + "." + name, status: "completed", metadata: e.result.metadata }
}

function execute(row, value = data) {
  return {
    tool: "execute", status: "completed", codemode: false,
    input: { code: "const result = await tools.catalog.find_item({ query: 'α' }); return result" },
    result: {
      content: [text(JSON.stringify(value)), image, image],
      metadata: { toolCalls: [row] },
    },
  }
}

test("Code Mode restores only the right captions, keeping the object and both files", () => {
  const after = createHook({ tools: ["catalog.find_item", "maps.legend"] })
  const a = nested(after, "A")
  const b = nested(after, "B", "maps", "legend")
  for (const [row, caption] of [[b, "B"], [a, "A"]]) {
    const e = execute(row)
    if (row === b) e.input.code = "return await tools.maps.legend({})"
    after(e)
    assert.deepEqual(e.result.content, [text(caption), text("尾注"), text(JSON.stringify(data)), image, image])
  }
})

test("skip projections, extra text, unknown rows, failures and ambiguous results", () => {
  const after = createHook({ tools: ["catalog.find_item"] })
  const row = nested(after, "not for partial output")
  for (const change of [
    (e) => { e.result.content[0] = text('{"count":2}') },
    (e) => { e.result.content.push(text("summary")) },
    (e) => { e.result.metadata.error = true },
    (e) => { e.result.metadata.toolCalls.push(row) },
    (e) => { e.result.metadata.toolCalls = [] },
    (e) => { e.result.metadata.toolCalls = [null] },
    (e) => { e.result.metadata.toolCalls[0].tool = "other.read" },
    (e) => { e.result.metadata.toolCalls[0].status = "error" },
    (e) => { e.result.metadata.toolCalls[0].metadata = {} },
    (e) => { e.result.metadata.toolCalls[0].metadata.mcpOutputProbe.texts = null },
  ]) {
    const e = execute(structuredClone(row))
    change(e)
    const original = structuredClone(e)
    after(e)
    assert.deepEqual(e, original)
  }
})

test("only explicitly selected tools may use an object without an output schema", () => {
  const run = (options) => {
    const e = call("screen", "take_screenshot", [text("taken"), image], { message: "taken" })
    e.info.output = {}
    createHook(options)(e)
    return e.result.content
  }
  const tools = ["screen.take_screenshot"]
  assert.deepEqual(run({ tools, allowMissingSchema: ["other.tool"] }), [text("taken"), image])
  assert.deepEqual(run({ allowMissingSchema: tools }), [text("taken"), image])
  assert.deepEqual(run({ tools, allowMissingSchema: tools }),
    [text("taken"), image, text('{"message":"taken"}')])
})

test("match each whole value to its caption and file even when all orders differ", () => {
  const after = createHook({ tools: ["chart.draw", "screen.snap"] })
  const blue = { ...image, uri: "data:image/png;base64,BBBB" }
  const a = call("chart", "draw", [text("Chart"), image], { total: 42 })
  const b = call("screen", "snap", [blue, text("Screen")], { width: 10 })
  function finish(e, name) {
    e.codemode = true
    after(e)
    return { tool: name, status: "completed", metadata: e.result.metadata }
  }
  const first = finish(a, "chart.draw")
  const second = finish(b, "screen.snap")
  const values = [b.result.output, a.result.output]
  const e = execute(first, values)
  e.result.metadata.toolCalls.push(second)
  e.result.content = [text(JSON.stringify(values)), image, blue]
  after(e)
  assert.deepEqual(e.result.content, [
    text("result[0] · screen.snap · files 2"), text("Screen"),
    text("result[1] · chart.draw · files 1"), text("Chart"),
    text(JSON.stringify(values)), image, blue,
  ])
})

test("an opted-in plain-text page render can share a batch with a structured tool", () => {
  const tools = ["pdf.render", "catalog.find_item"]
  const after = createHook({ tools, allowMissingSchema: ["pdf.render"] })
  const pdf = call("pdf", "render", [text("Page 1"), image], "Page 1")
  pdf.info.output = {}
  pdf.codemode = true
  after(pdf)
  const catalog = call("catalog", "find_item", [text("Found")])
  catalog.codemode = true
  after(catalog)
  const e = execute({ tool: "pdf.render", status: "completed", metadata: pdf.result.metadata },
    { page: "Page 1", item: data })
  e.result.metadata.toolCalls.push({ tool: "catalog.find_item", status: "completed", metadata: catalog.result.metadata })
  e.result.content.pop()
  const original = e.result.content.slice()
  after(e)
  assert.deepEqual(e.result.content, [
    text('result["page"] · pdf.render · files 1'), text("Page 1"),
    text('result["item"] · catalog.find_item'), text("Found"), ...original,
  ])
})

test("no partial labels for an ambiguous value, missing row or changed image", () => {
  const after = createHook({ tools: ["charts.draw"] })
  const make = (id, uri) => {
    const e = call("charts", "draw", [text("plot " + id), { ...image, uri }], { id })
    e.codemode = true
    after(e)
    return { tool: "charts.draw", status: "completed", metadata: e.result.metadata }
  }
  const blue = { ...image, uri: "data:image/png;base64,BBBB" }
  for (const change of [
    (e) => { e.result.content[0] = text('[{"id":1},{"id":1}]') },
    (e) => { e.result.content[0] = text('[{"id":1},{"id":2}]\nLogs: extra') },
    (e) => { e.result.content[0] = text('[{"id":1},2]') },
    (e) => { e.result.content.pop() },
    (e) => { e.result.content.push(image) },
    (e) => { e.result.content[2] = { ...image, uri: "data:image/png;base64,CCCC" } },
    (e) => { e.result.metadata.toolCalls[1].metadata = {} },
    (e) => { e.result.metadata.toolCalls[1].status = "error" },
    (e) => { e.result.metadata.toolCalls[1].tool = "unlisted.read" },
    (e) => {
      e.result.metadata.toolCalls[1] = make(1, blue.uri)
      e.result.content[0] = text('[{"id":1},{"id":1}]')
    },
    (e) => {
      e.result.metadata.toolCalls[1] = make(2, image.uri)
      e.result.content[2] = image
    },
  ]) {
    const e = execute(make(1, image.uri), [{ id: 1 }, { id: 2 }])
    e.result.content[2] = blue
    e.result.metadata.toolCalls.push(make(2, blue.uri))
    change(e)
    const original = structuredClone(e)
    after(e)
    assert.deepEqual(e, original)
  }
})

test("a program quoting a single plain string does not opt into extra text", () => {
  const tools = ["pdf.render"]
  const after = createHook({ tools, allowMissingSchema: tools })
  const e = call("pdf", "render", [text("Page 1"), image], "Page 1")
  e.info.output = {}
  e.codemode = true
  after(e)
  const outer = execute({ tool: "pdf.render", status: "completed", metadata: e.result.metadata }, "Page 1")
  outer.result.content.pop()
  const original = structuredClone(outer)
  after(outer)
  assert.deepEqual(outer, original)
})

test("direct deduplication is per tool and keeps the only complete copy inside JSON", () => {
  const long = "文".repeat(256)
  const short = "s".repeat(255)
  const fields = { pages: [{ svg: long, caption: short }], [long + " key"]: 1 }
  const parts = [text(long), image, text(short), text(long + " key"), text(long + " "), text("Read me")]
  const tools = ["chart.render"]
  const unselected = call("chart", "render", parts, fields)
  createHook({ deduplicate: tools })(unselected)
  assert.equal(unselected.result.content, parts)
  for (const deduplicate of [undefined, true, ["chart.*"], ["other.render"]]) {
    const e = call("chart", "render", parts, fields)
    createHook({ tools, deduplicate })(e)
    assert.deepEqual(e.result.content, [...parts, text(JSON.stringify(fields))])
  }
  const after = createHook({ tools, deduplicate: tools })
  const e = call("chart", "render", parts, fields)
  after(e)
  assert.equal(e.result.output, fields)
  assert.deepEqual(e.result.content, [...parts.slice(1), text(JSON.stringify(fields))])
  after(e)
  assert.deepEqual(e.result.content, [...parts.slice(1), text(JSON.stringify(fields))])
  const mirror = text(JSON.stringify(fields, null, 2))
  const mirrored = call("chart", "render", [mirror, text(long), image], fields)
  after(mirrored)
  assert.deepEqual(mirrored.result.content, [mirror, image])
})

test("Code Mode compares inside one call and keeps labels for captionless files", () => {
  const tools = ["graph.plot", "docs.page"]
  const after = createHook({ tools, deduplicate: tools })
  const svg = '<svg title="图表">\n'.repeat(32)
  const blue = { ...image, uri: "data:image/png;base64,BBBB" }
  const graph = call("graph", "plot", [text(svg), image], { formats: [{ svg }] })
  const docs = call("docs", "page", [text(svg), text("Note"), blue], { notice: "Note" })
  function finish(e, tool) {
    e.codemode = true
    const original = structuredClone(e.result)
    after(e)
    assert.deepEqual(e.result.content, original.content)
    assert.deepEqual(e.result.output, original.output)
    return { tool, status: "completed", metadata: e.result.metadata }
  }
  const first = finish(graph, tools[0])
  const second = finish(docs, tools[1])
  const single = execute(first, graph.result.output)
  single.result.content.pop()
  after(single)
  assert.deepEqual(single.result.content, [text(JSON.stringify(graph.result.output)), image])
  const values = [docs.result.output, graph.result.output]
  const batch = execute(first, values)
  batch.result.metadata.toolCalls.push(second)
  batch.result.content[2] = blue
  after(batch)
  assert.deepEqual(batch.result.content, [
    text("result[0] · docs.page · files 2"), text(svg), text("Note"),
    text("result[1] · graph.plot · files 1"), text(JSON.stringify(values)), image, blue,
  ])
})

test("retain annotations and non-identical text even when a plain copy can be removed", () => {
  const tools = ["notes.read"]
  const long = "keep context ".repeat(24)
  const tagged = { ...text(long), annotations: { audience: ["user"] } }
  const parts = [tagged, text(long.slice(0, -1)), text(long), image]
  const value = { body: long }
  const after = createHook({ tools, deduplicate: tools })
  const direct = call("notes", "read", parts, value)
  after(direct)
  assert.deepEqual(direct.result.content, [tagged, parts[1], image, text(JSON.stringify(value))])
  const nested = call("notes", "read", parts, value)
  nested.codemode = true
  after(nested)
  assert.deepEqual(nested.result.metadata.mcpOutputProbe.texts, [long, parts[1].text])
})

const lines = [{ text: "Library 713. ".repeat(40), bbox: [1, 2] }, { text: "终点 924", confidence: 1 }]
const scan = { lines, full_text: lines.map(row => row.text).join("\n"), count: 2 }
const selected = ["vision.read"]

test("Direct replaces one plain mirror with a reversible view, leaving the typed value and files intact", async () => {
  const mirror = text(JSON.stringify(scan, null, 2))
  const e = call("vision", "read", [text("Warning"), mirror, image], scan)
  const after = createHook({ tools: selected, compactFullText: selected })
  after(e)
  assert.equal(e.result.output, scan)
  assert.equal(e.result.content.length, 3)
  const view = JSON.parse(e.result.content[1].text)
  assert.equal(view.$mcpOutput, "full_text/v1")
  assert.equal(view.from, "lines")
  assert.equal(view.join, "\n")
  assert.deepEqual(view.data, { ...scan, full_text: null })
  assert.deepEqual(e.result.content[0], text("Warning"))
  assert.equal(e.result.content[2], image)
  const { restoreFullText } = await import("opencode-mcp-output/restore")
  assert.deepEqual(restoreFullText(view), scan)
  assert.equal(view.data.full_text, null)
  const once = structuredClone(e)
  after(e)
  assert.deepEqual(e, once)
})

test("Code Mode keeps the original pages for the program and restores exact headers, gaps and warnings", async () => {
  const pages = [{ text: "alpha \n".repeat(80), page_number: 1 }, { text: "末页📚", page_number: 3 }]
  const gaps = ["--- 第 1 页 ---\n", "\r\n\r\n--- 第 3 页 ---\n", "\tEnd"]
  const full_text = gaps[0] + pages[0].text + gaps[1] + pages[1].text + gaps[2]
  const pdf = { pages, full_text, warning: "Only selected pages" }
  const after = createHook({ tools: selected, compactFullText: selected })
  const e = call("vision", "read", [text(JSON.stringify(pdf)), image, text("Only selected pages")], pdf)
  e.codemode = true
  after(e)
  assert.equal(e.result.output, pdf)
  const row = { tool: selected[0], status: "completed", metadata: e.result.metadata }
  const outer = execute(row, e.result.output)
  outer.result.content.pop()
  after(outer)
  const [notice, payload, file] = outer.result.content
  assert.deepEqual(notice, text(pdf.warning))
  assert.equal(file, image)
  const view = JSON.parse(payload.text)
  assert.deepEqual(view.gaps, gaps)
  const { restoreFullText } = await import("opencode-mcp-output/restore")
  assert.deepEqual(restoreFullText(view), pdf)
  assert.throws(() => restoreFullText({ ...view, gaps: [] }))
  view.data.pages[0].text = "changed"
  assert.throws(() => restoreFullText(view), /checksum/)
  const projection = execute(row, pages)
  const original = structuredClone(projection)
  after(projection)
  assert.deepEqual(projection, original)
})

test("skip small, ambiguous or unsafe views, including annotated Code Mode output", () => {
  const config = { tools: selected, compactFullText: selected }
  for (const opts of [{tools: selected}, { compactFullText: selected }, {tools: selected, compactFullText: ["vision.*"]}]) {
    const e = call("vision", "read", [text(JSON.stringify(scan))], scan)
    const prior = structuredClone(e)
    createHook(opts)(e)
    assert.deepEqual(e, prior)
  }
  const after = createHook(config)
  for (const value of [
    { ...scan, full_text: scan.full_text + " correction" },
    { full_text: "x".repeat(260), lines: [{text:"x".repeat(260)}] },
    { ...scan, lines: [null] },
    { ...scan, $mcpOutput: "reserved" },
    { full_text: scan.full_text, pages: [{text: "missing"}] },
  ]) {
    const e = call("vision", "read", [text(JSON.stringify(value))], value)
    const prior = structuredClone(e)
    after(e)
    assert.deepEqual(e, prior)
  }
  const mirror = text(JSON.stringify(scan))
  for (const parts of [[{...mirror, extra:true}], [mirror,mirror]]) {
    const e = call("vision", "read", parts, scan)
    after(e)
    assert.equal(e.result.content, parts)
  }
  const e = call("vision", "read", [mirror], scan)
  e.codemode = true
  after(e)
  const envelope = execute({ tool:selected[0], status:"completed", metadata:e.result.metadata }, scan)
  envelope.result.content = [{ ...mirror, extra:true }]
  after(envelope)
  assert.deepEqual(envelope.result.content, [{ ...mirror, extra:true }])
})


test("unmirrored Direct results can compact while batches keep their full values and labels", async () => {
  const { restoreFullText } = await import("opencode-mcp-output/restore")
  const tools = [...selected, "docs.read"]
  const after = createHook({ tools, compactFullText: tools })
  const direct = call("vision", "read", [text("Scan"), image], scan)
  after(direct)
  assert.deepEqual(restoreFullText(JSON.parse(direct.result.content.at(-1).text)), scan)
  assert.deepEqual(direct.result.content.slice(0, 2), [text("Scan"), image])
  const a = call("vision", "read", [text("Scan"), image], scan)
  const b = call("docs", "read", [text("Pages")], { ...scan, count: 3 })
  const rows = [a, b].map((e, index) => {
    e.codemode = true
    after(e)
    return { tool: tools[index], status: "completed", metadata: e.result.metadata }
  })
  const items = [b.result.output, a.result.output]
  const outer = execute(rows[0], items)
  outer.result.metadata.toolCalls = rows
  outer.result.content.pop()
  after(outer)
  assert.deepEqual(outer.result.content, [
    text("result[0] · docs.read"), text("Pages"),
    text("result[1] · vision.read · files 1"), text("Scan"),
    text(JSON.stringify(items)), image,
  ])
})

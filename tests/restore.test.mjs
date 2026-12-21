import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import test from "node:test"
import { restoreFullText } from "opencode-mcp-output/restore"
import { createHook } from "../adapter.mjs"

test("the shipped decoder recovers the real OCR and PDF replies from the actual next requests", () => {
  const records = readFileSync(new URL("../evidence/internal.jsonl", import.meta.url), "utf8")
  const seen = new Set()
  for (const row of records.trim().split("\n")) {
    const [file, item] = JSON.parse(row)
    const { tool, reply, schema, mode, live, compact, baseline } = item
    const [namespace, name] = tool.split(".")
    assert.equal(file, item.case + "." + mode + ".json")
    assert.equal(seen.has(file), false)
    seen.add(file)
    assert.equal(live, compact)
    assert.ok(!reply.isError)
    const original = JSON.parse(reply.content[0].text)
    const ocr = namespace === "vision"
    assert.equal(Boolean(schema), ocr)
    if (ocr) assert.deepEqual(original, reply.structuredContent)
    assert.deepEqual(JSON.parse(baseline), original)
    if (item.case === "pdf-short") {
      assert.equal(compact, baseline)
    } else {
      const restored = restoreFullText(JSON.parse(live))
      assert.deepEqual(restored, original)
      assert.equal(JSON.stringify(restored), JSON.stringify(JSON.parse(baseline)))
    }

    // Re-run the current hook, so old captures cannot hide a change to the encoder.
    const tools = [tool]
    const hook = createHook({ tools, deduplicate: tools, compactFullText: tools, allowMissingSchema: ocr ? [] : tools })
    const id = namespace + "_" + name
    const call = { tool: id, status: "completed", codemode: mode === "code",
      info: { id, name, options: { namespace }, output: schema },
      result: { output: original, content: reply.content } }
    hook(call)
    assert.equal(call.result.output, original)
    if (call.codemode) {
      const row = { tool, status: "completed", metadata: call.result.metadata }
      const outer = { tool: "execute", status: "completed", result: {
        metadata: { toolCalls: [row] }, content: [{type:"text", text: baseline}],
      } }
      hook(outer)
      assert.deepEqual(outer.result.content, [{ type:"text", text: live }])
    } else {
      assert.deepEqual(call.result.content, [{ type:"text", text: live }])
    }
  }
  assert.equal(seen.size, 12)
})

test("a user can restore a saved view with the standalone Node command", async () => {
  const { execFileSync } = await import("node:child_process")
  const { fileURLToPath } = await import("node:url")
  const raw = readFileSync(new URL("../evidence/internal.jsonl", import.meta.url), "utf8")
  const [, row] = JSON.parse(raw.split("\n")[0])
  const command = fileURLToPath(new URL("../restore.mjs", import.meta.url))
  const output = execFileSync(process.execPath, [command], { input: row.live, encoding: "utf8" })
  assert.deepEqual(JSON.parse(output), JSON.parse(row.baseline))
})

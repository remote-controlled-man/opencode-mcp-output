import { createHash } from "node:crypto"
import { isDeepStrictEqual } from "node:util"
import { compactFullText } from "./restore.mjs"

const fingerprint = (json) => createHash("sha256").update(json).digest("hex")
const MIN_REPEAT_LENGTH = 256
const plainBlock = part => Object.keys(part).every(key => key === "type" || key === "text")

function isMirror(value, output) {
  try {
    return isDeepStrictEqual(JSON.parse(value), output)
  } catch {
    return false
  }
}

// Keep the program's JSON and OpenCode's files intact. Return no labels if even
// one value or file cannot be assigned to exactly one complete call.
function groupedCaptions(json, files, records) {
  let value
  try {
    value = JSON.parse(json)
    if (!value || typeof value !== "object" || JSON.stringify(value) !== json) return
  } catch {
    return
  }
  const entries = Object.entries(value)
  if (entries.length !== records.length) return
  const byValue = new Map(records.map(record => [record.digest, record]))
  if (byValue.size !== records.length) return
  const positions = new Map()
  for (const [index, file] of files.entries()) {
    if (typeof file.uri !== "string") return
    positions.set(fingerprint(file.uri), index + 1)
  }
  if (positions.size !== files.length) return
  const texts = []
  for (const [key, item] of entries) {
    const digest = fingerprint(JSON.stringify(item))
    const record = byValue.get(digest)
    if (!record || !Array.isArray(record.files)) return
    byValue.delete(digest)
    const numbers = []
    for (const file of record.files) {
      if (!positions.has(file)) return
      numbers.push(positions.get(file))
      positions.delete(file)
    }
    const path = Array.isArray(value) ? key : JSON.stringify(key)
    const suffix = numbers.length ? " · files " + numbers.join(", ") : ""
    texts.push("result[" + path + "] · " + record.tool + suffix)
    for (const text of record.texts) texts.push(text)
  }
  if (!positions.size) return texts
}

function restoreText(event, tools, compact, mark) {
  const { content, metadata } = event.result
  const calls = metadata?.toolCalls
  if (metadata?.error || !Array.isArray(calls) || !calls.length) return
  if (!Array.isArray(content) || content[0]?.type !== "text" || typeof content[0].text !== "string") return
  if (content.slice(1).some((part) => part?.type !== "file")) return
  const records = []
  for (const row of calls) {
    if (row?.status !== "completed" || !tools.has(row.tool)) return
    const saved = row.metadata?.mcpOutputProbe
    if (saved?.tool !== row.tool || !Array.isArray(saved.texts) || !saved.texts.every(t => typeof t === "string")) return
    records.push(saved)
  }
  const json = content[0].text
  if (records.length === 1 && (records[0].plain || records[0].digest !== fingerprint(json))) return
  const texts = records.length === 1 ? records[0].texts : groupedCaptions(json, content.slice(1), records)
  let view
  if (records.length === 1 && compact.has(records[0].tool) && plainBlock(content[0])) {
    try {
      view = compactFullText(JSON.parse(json), json)
    } catch {
      return
    }
  }
  if (!texts?.length && !view && !mark) return
  if (!texts) return
  const captions = texts.map((text) => ({ type: "text", text }))
  const parts = view ? [{ ...content[0], text: view }, ...content.slice(1)] : content
  event.result = { ...event.result, content: [...captions, ...parts] }
  if (records.length === 1 && plainBlock(content[0])) mark?.(event, records[0].tool, captions.length, !!view)
}

export function selectedTool(info, tools, allowMissingSchema) {
  const server = info?.options?.namespace
  if (!server || typeof info.name !== "string") return
  const tool = server + "." + info.name.replace(/[^a-zA-Z0-9_-]/g, "_")
  if (tools.has(tool) && (Object.keys(info.output ?? {}).length || allowMissingSchema.has(tool))) return tool
}

export function createHook(options = {}, mark) {
  const tools = new Set(Array.isArray(options?.tools) ? options.tools.filter(t => typeof t === "string") : [])
  const allowMissingSchema = new Set(Array.isArray(options?.allowMissingSchema) ? options.allowMissingSchema : [])
  const deduplicate = new Set(Array.isArray(options?.deduplicate) ? options.deduplicate : [])
  const compact = new Set(Array.isArray(options?.compactFullText) ? options.compactFullText : [])
  return (event) => {
    if (event.status !== "completed" || !event.result) return
    if (event.tool === "execute" && !event.codemode) return restoreText(event, tools, compact, mark)
    const { info, result } = event
    const tool = selectedTool(info, tools, allowMissingSchema)
    if (!tool || event.tool !== info.id) return
    const hasSchema = info.output && Object.keys(info.output).length > 0
    const plain = !hasSchema && event.codemode && typeof result.output === "string"
    if (!plain && (!result.output || typeof result.output !== "object")) return
    if (!Array.isArray(result.content) || !result.content.length) return
    if (result.content.some((part) => part?.type !== "text" && part?.type !== "file")) return
    const blocks = result.content.filter(part => part.type === "text")
    const texts = blocks.map(part => part.text)
    if (!texts.every(t => typeof t === "string")) return
    if (plain && texts.join("\n") !== result.output) return
    // Match values in this call's serialization only. Keys and substrings never match.
    const candidates = new Set(!plain && deduplicate.has(tool)
      ? texts.filter(text => text.length >= MIN_REPEAT_LENGTH) : [])
    const embedded = new Set()
    let json
    try {
      json = JSON.stringify(result.output, candidates.size ? (_, value) => {
        if (candidates.has(value)) embedded.add(value)
        return value
      } : undefined)
    } catch {
      // Other hooks can supply values that are not MCP JSON.
      return
    }
    if (typeof json !== "string") return
    // A block with annotations can carry information absent from the string.
    const keep = part => part.type !== "text" || !embedded.has(part.text) || !plainBlock(part)
    if (event.codemode) {
      if (result.metadata?.mcpOutputProbe !== undefined) return
      // Keep the object available to the program. Correlate via its own row, never a global cache.
      const files = result.content.filter(part => part.type === "file")
      if (!files.every(file => typeof file.uri === "string")) return
      const captions = plain ? texts : blocks.filter(keep).map(part => part.text)
        .filter(text => !isMirror(text, result.output))
      const saved = {
        tool, plain, texts: captions, digest: fingerprint(json),
        files: files.map(file => fingerprint(file.uri)),
      }
      event.result = { ...result, metadata: { ...result.metadata, mcpOutputProbe: saved } }
      return
    }
    const content = result.content.filter(keep)
    const mirrors = blocks.filter(block => isMirror(block.text, result.output))
    const view = compact.has(tool) && compactFullText(result.output, json)
    let index
    if (!mirrors.length) {
      if (view && texts.includes(view)) return
      index = content.length
      content.push({ type: "text", text: view || json })
    } else if (mirrors.length === 1 && plainBlock(mirrors[0])) {
      index = content.indexOf(mirrors[0])
      if (view) content[index] = { type: "text", text: view }
    }
    if (!mirrors.length || content.length !== result.content.length || (view && index !== undefined)) {
      event.result = { ...result, content }
    }
    if (index !== undefined) mark?.(event, tool, index, !!view)
  }
}

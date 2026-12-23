import { createHash } from "node:crypto"
import { binding, observeFile, version } from "./file.mjs"
import { localPrefix, pagePrefix, localRefresh, refreshTarget } from "./refresh.mjs"
import { restoreFullText } from "./restore.mjs"
import { createHook, selectedTool } from "./adapter.mjs"

const NAME = "mcp_output_read"
const singleDescription = 'Read JSON Pointer ("" for all). For an array slice give zero-based start and count together. For chunk replies concatenate json in order, passing next as chunk until null.'
const singleInput = {
  type: "object", required: ["ref", "path"], additionalProperties: false,
  properties: {
    ref: { type: "string" }, path: { type: "string" },
    chunk: { type: "integer", minimum: 0 },
    start: { type: "integer", minimum: 0 }, count: { type: "integer", minimum: 1 },
  },
}

const { path, start, count } = singleInput.properties
const selection = {
  type: "object", required: ["path"], additionalProperties: false,
  properties: { path, start, count },
}
const maxSelections = 16
const selections = { type: "array", items: selection, minItems: 1, maxItems: maxSelections }
const batchInput = {
  ...singleInput,
  properties: {
    ...singleInput.properties,
    path: { anyOf: [path, selections] },
  },
}

const firstInput = {
  ...selections,
  description: "Optional result preview. Select JSON Pointers, e.g. /pages/4, or /pages with zero-based start and count. Omit for the usual result.",
}

const guardedInput = {
  ...selections,
  description: "Optional JSON Pointer selections. Use start and count together for array slices. Omit for the full result.",
}

function enableFirstRead(editor, enabled, exceptions, guarded) {
  const allowed = new Set(Array.isArray(exceptions) ? exceptions : [])
  for (const info of editor.list()) {
    const name = selectedTool(info, enabled, allowed)
    if (!name || info.options.codemode?.input) continue
    editor.update(info.id, tool => {
      const { input, execute } = tool
      if (input?.type !== "object" || !input.properties || Object.hasOwn(input.properties, "_mcpOutput")) return
      tool.input = { ...input, properties: { ...input.properties, _mcpOutput: guarded.has(name) ? guardedInput : firstInput } }
      tool.execute = async (args, scope) => {
        if (!Object.hasOwn(args, "_mcpOutput")) return execute(args, scope)
        const { _mcpOutput, ...original } = args
        const result = await execute(original, scope)
        if (result.metadata?.mcpOutputFirst !== undefined) return result
        const mcpOutputFirst = { tool: name, picks: _mcpOutput }
        return { ...result, metadata: { ...result.metadata, mcpOutputFirst } }
      }
    })
  }
}

function reference({ sessionID, agent }, id, tool, text) {
  return createHash("sha256").update(JSON.stringify([sessionID, agent, id, tool, text])).digest("base64url").slice(0, 16)
}

// Compare the restored document, including metadata. Object key order can vary
// across OCR runs. Array order and the tool identity are significant.
function documentKey(tool, data) {
  const json = JSON.stringify([tool, data], (_, x) => x && typeof x === "object" && !Array.isArray(x)
    ? Object.fromEntries(Object.keys(x).sort().map(k => [k, x[k]])) : x)
  return createHash("sha256").update(json).digest("hex")
}

function delivery(history, id, row) {
  if (row.read) {
    const {ref, path} = row.read
    const source = history.get(ref)
    if (source) {
      try {
        const original = originalPath(source,path)
        const item = pointer(source.data, original, true)
        const key = source.key + (item.resolvedPath ?? original)
        if (!history.has(key) && JSON.stringify(item.value) === row.text) history.set(key, id)
      } catch {
        // A failed or stale read cannot establish coverage.
      }
    }
    return row.text
  }
  if (!row.key) return row.view
  history.set(row.ref, row)
  const key = row.key + row.path
  const earlier = history.get(row.key) ?? history.get(key)
  if (!earlier) {
    history.set(key, id)
    return row.view
  }
  const fields = row.path ? { ...JSON.parse(row.view), preview: undefined, paths: [row.path] }
    : { $mcpOutput: NAME, ref: row.ref }
  const notice = JSON.stringify({ ...fields, sameAsCall: earlier })
  return row.view.length - notice.length >= 256 ? notice : row.view
}

class SelectionError extends Error {}

function spelling(key) {
  if (/^[A-Za-z][A-Za-z0-9_-]*$/.test(key)) return key.replaceAll(/[-_]/g, "").toLowerCase()
}

function pointer(value, path, guarded) {
  if (path === "") return { value }
  if (typeof path !== "string" || !path.startsWith("/") || /~(?![01])/.test(path)) {
    throw new SelectionError("Invalid JSON Pointer")
  }
  const tokens = path.slice(1).split("/")
  for (const [i, token] of tokens.entries()) {
    if (!value || typeof value !== "object") throw new SelectionError("JSON Pointer not found")
    let key = token.replaceAll("~1", "/").replaceAll("~0", "~")
    if (guarded && !Object.hasOwn(value, key)) {
      if (Array.isArray(value)) {
        if (key === "-1" && value.length) tokens[i] = key = String(value.length - 1)
      } else {
        const target = spelling(key)
        const matches = target && Object.keys(value).filter(k => spelling(k) === target)
        if (matches?.length === 1) tokens[i] = key = matches[0]
      }
    }
    if (!Object.hasOwn(value, key) ||
        (Array.isArray(value) && !/^(0|[1-9][0-9]*)$/.test(key))) {
      throw new SelectionError("JSON Pointer not found")
    }
    value = value[key]
  }
  const resolvedPath = "/" + tokens.join("/")
  return resolvedPath === path ? { value } : { value, resolvedPath }
}

function select(data, {path, start, count}, guarded) {
  const item = pointer(data, path, guarded)
  if (start === undefined && count === undefined) return item
  const { value } = item
  if (!Array.isArray(value) || !Number.isSafeInteger(start) || start < 0 ||
      !Number.isSafeInteger(count) || count < 1) throw new SelectionError("Invalid array range")
  return { ...item, value: value.slice(start, start + count) }
}

function selectBatch(data, { path, start, count }, guarded, allowPartial = false) {
  if (path.length < 1 || path.length > maxSelections || start !== undefined || count !== undefined) {
    throw new Error("Expected 1–16 selections with ranges inside each selection")
  }
  return path.map(item => {
    if (typeof item?.path !== "string" || Object.keys(item).some(k => !Object.hasOwn(selection.properties, k))) {
      throw new Error("Invalid batch selection")
    }
    try {
      return select(data, item, guarded)
    } catch (error) {
      if (!guarded || !allowPartial || !(error instanceof SelectionError)) throw error
      return { error: error.message }
    }
  })
}

// The compact display adds a /data wrapper. A real data key always wins.
function originalPath(row, path) {
  if (row.compact && typeof path === "string" && /^\/data(?:\/|$)/.test(path) &&
      !Object.keys(row.data).some(key => spelling(key) === "data")) return path.slice(5)
  return path
}

function read(row, args, batch, guarded) {
  const { data } = row
  if (row.compact) {
    const path = batch && Array.isArray(args.path)
      ? args.path.map(item => item && typeof item.path === "string" ? {...item,path:originalPath(row,item.path)} : item)
      : originalPath(row,args.path)
    args = {...args,path}
  }
  if (!batch || !Array.isArray(args.path)) return select(data, args, guarded).value
  const items = selectBatch(data, args, guarded, true)
  if (items.some(item => item.error)) return { $mcpOutput: "partial", items }
  return items.map(item => item.value)
}

function encode(value, chunk, limit) {
  const text = JSON.stringify(value)
  if (chunk === undefined && value?.$mcpOutput !== "chunk" && Buffer.byteLength(text) <= limit) return text
  if (chunk === undefined) chunk = 0
  const parts = text.match(/.{1,2048}/gsu)
  if (!Number.isSafeInteger(chunk) || chunk < 0 || chunk >= parts.length) throw new Error("Invalid chunk")
  const json = parts[chunk]
  const next = chunk + 1 < parts.length ? chunk + 1 : null
  return JSON.stringify({ $mcpOutput: "chunk", json, next })
}

const metadataKeys = [
  "width", "height", "line_count", "lineCount", "total_pages", "totalPages", "page_count", "pageCount",
  "max_chars", "maxChars", "truncated", "is_truncated", "isTruncated", "has_more", "hasMore",
]

function directory(ref, data, picks, guarded) {
  const fields = Object.fromEntries(Object.entries(data).map(([k, v]) =>
    [k, Array.isArray(v) ? v.length : v === null ? "null" : typeof v]))
  const preview = picks === undefined ? undefined : selectBatch(data, {path: picks}, guarded)
    .map((item, i) => ({ ...picks[i], ...item }))
  const metadata = {}
  if (guarded) {
    for (const key of metadataKeys) {
      if (!Object.hasOwn(data, key) || preview.some(q => (q.resolvedPath ?? q.path) === "/" + key)) continue
      if (typeof data[key] === "boolean" || Number.isFinite(data[key])) metadata[key] = data[key]
    }
  }
  return JSON.stringify({ $mcpOutput: NAME, ref, fields, warning: data.warning,
    metadata: Object.keys(metadata).length ? metadata : undefined, preview })
}

function promptTarget(text, data) {
  if (typeof text !== "string") return
  if (text.includes("`")) {
    const literal = /\bJSON Pointer\s+`(\/[^\r\n`]*)`/i.exec(text)
    if (literal && text.split("`").length === 3) return [{path: literal[1]}]
    return
  }
  if (!Array.isArray(data.pages)) return
  const match = /\bpage\s+([1-9][0-9]*)\b|第\s*([1-9][0-9]*)\s*页/i.exec(text)
  if (!match || /\p{N}/u.test(text.slice(0, match.index) + text.slice(match.index + match[0].length))) return
  if (data.total_pages !== data.pages.length ||
      !data.pages.every((page, i) => page?.page_number === i + 1 && typeof page.text === "string")) return
  const index = Number(match[1] ?? match[2]) - 1
  if (index < data.pages.length) return [{path: "/pages/" + index}]
}

// Expand only the outgoing source view. Never move document text into a user instruction.
function fillView(row, history, limit) {
  if (!row.path) return row.view
  const picks = promptTarget(row.follow, row.data)
  if (!picks) return
  try {
    const {path} = picks[0]
    const item = pointer(row.data, path, true)
    if (history.has(row.key) || history.has(row.key + (item.resolvedPath ?? path))) return row.view
    const view = JSON.parse(row.view)
    view.preview.push({path,...item})
    const expanded = JSON.stringify(view)
    if (Buffer.byteLength(expanded) <= Math.min(limit, Buffer.byteLength(row.text)/4)) return expanded
  } catch {
    // An unavailable field requires a fresh request.
  }
}

// OpenCode reports uncached input separately. Use only the turn owning the call.
function sourceHit(message) {
  const { input, cache } = message.tokens ?? {}
  if (![input, cache?.read, cache?.write].every(n => Number.isSafeInteger(n) && n >= 0)) return 0
  const total = input + cache.read + cache.write
  return Number.isSafeInteger(total) && total > 0 ? cache.read / total : 0
}

function useDirectory(policy, text, data, view, limit, message) {
  if (policy === undefined) return true
  if (!policy || typeof policy !== "object" || Array.isArray(policy)) return false
  const { expectedFraction = 0.5, overheadBytes = 49152 } = policy
  if (!Number.isFinite(expectedFraction) || expectedFraction < 0 || expectedFraction > 1 ||
      !Number.isSafeInteger(overheadBytes) || overheadBytes < 0) return false
  // A read can expand a compact result. The directory is sent again with that read.
  const read = Math.ceil(Buffer.byteLength(JSON.stringify(data)) * expectedFraction)
  const saving = Buffer.byteLength(text) - 2 * Buffer.byteLength(view) - read
  if (read > limit) return false
  if (policy.maxStepMs === undefined) return saving > overheadBytes
  if (!Number.isSafeInteger(policy.maxStepMs) || policy.maxStepMs <= 0) return false
  // Use the step that produced this call. Later reads must not change the original route.
  const { created, streamed } = message.time ?? {}
  if (!Number.isFinite(created) || !Number.isFinite(streamed) || streamed <= created) return saving > overheadBytes
  if (streamed - created > policy.maxStepMs) return false
  return saving > overheadBytes * (1 - 0.8 * sourceHit(message))
}

export async function setup(ctx) {
  const { tools, onDemand } = ctx.options ?? {}
  const bytes = ctx.options?.readLimitBytes
  const limit = Number.isSafeInteger(bytes) && bytes >= 16000 && bytes <= 1048576 ? bytes : 16000
  const batch = ctx.options?.batchRead === true
  const input = batch ? batchInput : singleInput
  const description = batch
    ? singleDescription + " Batch by passing an array of selections as path. Returns values in order."
    : singleDescription
  const selected = new Set(Array.isArray(onDemand) && Array.isArray(tools)
    ? onDemand.filter(t => typeof t === "string" && tools.includes(t)) : [])
  const enforce = ctx.options?.currentFile?.refresh === "openai-http"
  if (!selected.size) {
    if (enforce) throw new Error("Local refresh requires onDemand")
    await ctx.tool.hook("execute.after", createHook(ctx.options))
    return
  }
  const configured = names => Array.isArray(names) ? names.filter(t => selected.has(t)) : []
  const guarded = new Set(configured(ctx.options.guardedFirstRead))
  const first = new Set([...configured(ctx.options.firstRead), ...guarded])
  const aware = new Set(configured(ctx.options.cacheAwarePreview).filter(t => !first.has(t)))
  const reuse = new Set(configured(ctx.options.reuseDocuments).filter(t => !first.has(t) && !aware.has(t)))
  const automatic = new Set([...configured(ctx.options.autoPreview), ...aware, ...reuse].filter(t => !first.has(t)))
  const stable = ctx.options.stableReader === true || aware.size > 0 || reuse.size > 0
  const file = binding(ctx.options.currentFile,reuse,documentKey)
  if (enforce && !file) throw new Error("Invalid local refresh binding")
  const refresh = enforce && await localRefresh(ctx,file)
  let target
  function mark(event, tool, index, compact) {
    const { result } = event
    if (!selected.has(tool) || result.metadata?.mcpOutputRead !== undefined) return
    const text = result.content[index].text
    if (!event.sessionID || !event.agent || !event.id) return
    if (text.length < 512) {
      const meta = event.tool === "execute" ? result.metadata?.toolCalls?.[0]?.metadata : result.metadata
      if (file?.tool !== tool || !meta?.mcpOutputVersion) return
    }
    const ref = reference(event, event.id, tool, text)
    event.result = { ...result, metadata: { ...result.metadata, mcpOutputRead: { tool, index, ref, compact } } }
  }
  await ctx.tool.hook("execute.after", createHook(ctx.options, mark))

  async function records(scope) {
    const rows = new Map()
    const seen = new Set()
    let previous, latest, active, continuation
    for (const message of await ctx.session.context({sessionID: scope.sessionID})) {
      if (refresh.stable && message.type === "user") active = message.text?.startsWith("Current file: ")
      const prompt = previous?.type === "user" ? previous.text : undefined
      previous = message
      if (message.type !== "assistant") continue
      for (const part of message.content) {
        if (file && part.type === "tool" && part.name !== NAME) latest = part.id
        if (message.agent !== scope.agent) continue
        if (part.type !== "tool" || part.state.status !== "completed") continue
        if (seen.has(part.id)) {
          rows.delete(part.id)
          continue
        }
        seen.add(part.id)
        const { metadata, content, input } = part.state
        if (active && part.name === NAME && input?.ref && rows.get(latest)?.ref === input.ref) {
          continuation = {id:part.id,source:rows.get(latest)}
        }
        if (reuse.size && part.name === NAME && !metadata?.truncated && typeof input?.ref === "string" &&
            typeof input.path === "string" && Object.keys(input).length === 2 &&
            content?.length === 1 && content[0].type === "text") {
          rows.set(part.id, {read: input, index: 0, text: content[0].text})
          continue
        }
        const mark = metadata?.mcpOutputRead
        if (!mark || metadata.truncated || !selected.has(mark.tool) || !Array.isArray(content)) continue
        const text = content[mark.index]?.text
        if (!text || (text.length < 512 && file?.tool !== mark.tool) ||
            reference(scope, part.id, mark.tool, text) !== mark.ref) continue
        const auto = automatic.has(mark.tool)
        const retainedBytes = auto ? Buffer.byteLength(text) : 0
        const remember = reuse.has(mark.tool)
        if (auto && !remember && retainedBytes < 16 * 1024) continue
        try {
          const saved = JSON.parse(text)
          const data = mark.compact ? restoreFullText(saved) : saved
          if (!data || typeof data !== "object" || Object.hasOwn(data, "$mcpOutput")) continue
          const source = part.name === "execute" ? metadata.toolCalls?.[0]?.metadata : metadata
          const chosen = first.has(mark.tool) ? source?.mcpOutputFirst : undefined
          if (chosen !== undefined && (chosen?.tool !== mark.tool || !Array.isArray(chosen.picks))) continue
          const picks = chosen?.picks
          const protect = guarded.has(mark.tool)
          if (protect && !picks) continue
          if (auto && (data.warning || data.truncated || data.is_truncated || data.isTruncated ||
              data.hasMore || data.has_more || message.content.filter(p => p.type === "tool").length !== 1)) continue
          if (remember) {
            const key = documentKey(mark.tool, data)
            rows.set(part.id, { ...mark, text, data, view: text, key, path: "", version:source?.mcpOutputVersion })
            if (retainedBytes < 16 * 1024) continue
          }
          const targets = picks ?? ctx.options.previewReads?.[mark.tool] ?? (auto ? promptTarget(prompt, data) : undefined)
          if (auto && !targets) continue
          const view = directory(mark.ref, data, targets, protect || auto)
          if (auto) {
            const bytes = Buffer.byteLength(view)
            if (bytes * 4 > retainedBytes) continue
            // At zero hits the size/share gates already save 12 KiB. Discount that
            // saving using the observed read fraction as a proxy for future reuse.
            if (aware.has(mark.tool) && (retainedBytes - bytes) * (1 - 0.9 * sourceHit(message)) < 12 * 1024) continue
          }
          if (text.length - view.length < 512) continue
          if (picks === undefined && !useDirectory(ctx.options.autoRead?.[mark.tool], text, data, view, limit, message)) continue
          const row = { ...mark, text, data, view }
          if (remember) {
            const { preview } = JSON.parse(view)
            if (preview.length === 1 && preview[0].start === undefined) {
              row.version = rows.get(part.id).version
              row.key = rows.get(part.id).key
              row.path = preview[0].resolvedPath ?? preview[0].path
            }
          }
          rows.set(part.id, row)
        } catch {
          // Unknown or damaged records must not prevent a normal request.
        }
      }
    }
    if (file && previous?.type === "user" && previous.text?.startsWith("Current file: ")) {
      const row = rows.get(latest)
      if (row?.tool === file.tool && typeof row.version === "string" && row.version) row.follow = previous.text
    }
    return {rows,continuation,question:previous?.type === "user" ? previous.text : undefined}
  }
  await ctx.tool.transform(editor => {
    if (editor.get(NAME)) return
    if (file) {
      const source = observeFile(editor,file,ctx.options.allowMissingSchema)
      if (refresh) target = source && refreshTarget(source,ctx.options.currentFile)
    }
    if (first.size) enableFirstRead(editor, first, ctx.options.allowMissingSchema, guarded)
    editor.add({ name: NAME, options: { codemode: false }, input, description,
      async execute(args, scope) {
        for (const row of (await records(scope)).rows.values()) {
          if (row.read || row.ref !== args.ref) continue
          const result = read(row, args, batch, guarded.has(row.tool) || automatic.has(row.tool))
          return { content: encode(result, args.chunk, limit) }
        }
        throw new Error("Unavailable result")
      },
    })
  })
  await ctx.session.hook("context", async request => {
    const last = request.messages.at(-1)
    const prompt = file && last?.role === "user" && Array.isArray(last.content) &&
      last.content.find(p => p.type === "text" && p.text.startsWith("Current file: "))
    const issued = refresh && refresh.expected(request)
    const local = refresh && last?.role === "tool" &&
      last.content.find(p => p.type === "tool-result" && (p.id?.startsWith(localPrefix) || (refresh.stable && p.id?.startsWith(pagePrefix))))
    if (issued && issued!==local?.id) throw new Error("Missing local refresh result")
    const required = refresh && (local || prompt)
    if (request.tools[NAME]?.description !== description) {
      if (required) throw new Error("Reader unavailable for local refresh")
      return
    }
    let rows, question, continuation
    try {
      const recorded = await records(request)
      rows = recorded.rows
      question = recorded.question
      continuation = recorded.continuation
    } catch {
      if (required) throw new Error("History unavailable for local refresh")
      delete request.tools[NAME]
      return
    }
    const history = new Map()
    let shown = false, current, receipt
    for (const message of request.messages) {
      if (message.role !== "tool") continue
      for (const part of message.content) {
        const row = rows.get(part.id)
        if (!row || part.type !== "tool-result") continue
        if (part.result.type === "text" && part.result.value === row.text) {
          if (part===local) receipt = row
          part.result = { ...part.result, value: delivery(history, part.id, row) }
          if (row.follow && request.tools[part.name] && part.result.value === row.view) current = {row,block:part.result,key:"value"}
          shown = true
        } else if (part.result.type === "content") {
          const value = part.result.value.slice()
          const block = value[row.index]
          if (block?.type !== "text" || block.text !== row.text) continue
          if (part===local) receipt = row
          value[row.index] = { ...block, text: delivery(history, part.id, row) }
          part.result = { ...part.result, value }
          if (row.follow && request.tools[part.name] && value[row.index].text === row.view) current = {row,block:value[row.index],key:"text"}
          shown = true
        }
      }
    }
    if (local) {
      const appended = local.id.startsWith(pagePrefix)
      const source = appended ? history.get(receipt?.read?.ref) : receipt
      if (source?.tool!==file.tool || !source.version || await version(file)!==source.version ||
          (appended && history.get(source.key + receipt.read.path)!==local.id)) {
        throw new Error("Missing or stale local refresh result")
      }
      if (refresh.stable) refresh.answer(request,{id:local.id,covered:appended && /^\/pages\/\d+$/.test(receipt.read.path)})
    } else if (continuation && last?.role==="tool" && last.content.at(-1)?.id===continuation.id) {
      // Keep the same partition after a model-initiated read of the current file.
      const {source,id} = continuation
      if (source.tool===file.tool && source.version) {
        if (history.get(source.ref)!==source || await version(file)!==source.version) {
          throw new Error("Missing or stale reader source")
        }
        refresh.answer(request,{id})
      }
    }
    if (prompt) {
      const view = current && (file.fill ? fillView(current.row, history, limit) : current.row.view)
      const stamp = (view || refresh) && await version(file)
      if (view && prompt.text === current.row.follow && stamp === current.row.version) {
        if (refresh.stable) {
          if (view===current.row.view) {
            refresh.answer(request,{question,covered:file.fill && current.row.path && !question.includes("`")})
          } else {
            // Append through the host reader so later turns retain the exact
            // earlier transcript, including the authorized result.
            const added = JSON.parse(view).preview.at(-1)
            const input = JSON.stringify({ref:current.row.ref,path:added.resolvedPath ?? added.path})
            refresh.open(request,question,{name:NAME,input,code:false})
          }
          return
        }
        current.block[current.key] = view
        // Only a verified, single numbered page can make the reader redundant.
        // Leave explicit pointers, partial views and other turns untouched.
        if (refresh && file.fill && current.row.path && !prompt.text.includes("`")) delete request.tools[NAME]
        prompt.text += "\nVerified unchanged. Use the latest file result and read missing fields without reopening."
      } else if (refresh) {
        if (!stamp || question!==prompt.text) throw new Error("Unverified local refresh request")
        refresh.open(request,question,target)
      } else {
        prompt.text += "\nReopen the configured file before answering."
      }
    }
    if (!shown && !stable) delete request.tools[NAME]
  })
}

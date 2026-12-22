import { createHash } from "node:crypto"
import { constants } from "node:fs"
import { lstat, open, realpath } from "node:fs/promises"
import { isAbsolute } from "node:path"
import { fileURLToPath, pathToFileURL } from "node:url"
import { selectedTool } from "./adapter.mjs"

// Only an operator-pinned local file. Never resolve a path supplied by the model.
export function binding(rule, reuse, key) {
  if (!reuse.has(rule?.tool) || !rule?.args || typeof rule.revision !== "string" ||
      !rule.revision.trim() || !Object.hasOwn(rule.args, rule.argument)) return
  const input = rule.args[rule.argument]
  if (typeof input !== "string" || typeof constants.O_NOFOLLOW !== "number") return
  try {
    const path = isAbsolute(input) ? input : fileURLToPath(input)
    if (input !== path && input !== pathToFileURL(path).href) return
    return { path, tool:rule.tool, identity:key(rule.tool,[rule.revision,rule.argument,rule.args]),
      matches: args => key(rule.tool,args) === key(rule.tool,rule.args), fill:rule.fill !== false }
  } catch {
    return
  }
}

function stamp(info) {
  if (!info.isFile() || info.size > 67108864n) return
  const parts = [info.dev, info.ino, info.size, info.mtimeNs, info.ctimeNs]
  if (parts.every(v => typeof v === "bigint")) return parts.join("/")
}

export async function version(file) {
  try {
    if (await realpath(file.path) !== file.path) return
    const original = stamp(await lstat(file.path,{bigint:true}))
    if (!original) return
    const fd = await open(file.path,constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK)
    try {
      const info = await fd.stat({bigint:true})
      if (stamp(info) !== original) return
      const hash = createHash("sha256").update(file.identity).update(original).update("\0")
      const block = Buffer.alloc(65536)
      let size = 0
      while (size < Number(info.size)) {
        const {bytesRead} = await fd.read(block,0,Math.min(block.length,Number(info.size)-size),size)
        if (!bytesRead) return
        hash.update(block.subarray(0,bytesRead))
        size += bytesRead
      }
      if (stamp(await fd.stat({bigint:true})) === original &&
          await realpath(file.path) === file.path &&
          stamp(await lstat(file.path,{bigint:true})) === original) return hash.digest("hex")
    } finally {
      await fd.close()
    }
  } catch {
    // Missing files, inaccessible paths and unsupported filesystems require a fresh source.
  }
}

export function observeFile(editor, file, exceptions) {
  const names = new Set([file.tool])
  const allowed = new Set(Array.isArray(exceptions) ? exceptions : [])
  const matches = editor.list().filter(t => selectedTool(t,names,allowed))
  if (matches.length !== 1) return
  editor.update(matches[0].id, tool => {
    const execute = tool.execute
    tool.execute = async (args,scope) => {
      if (!file.matches(args)) return execute(args,scope)
      const before = await version(file)
      const result = await execute(args,scope)
      if (!before || result.metadata?.mcpOutputVersion !== undefined || result.metadata?.error ||
          result.metadata?.truncated || result.isError || await version(file) !== before) return result
      return {...result,metadata:{...result.metadata,mcpOutputVersion:before}}
    }
  })
  return matches[0]
}

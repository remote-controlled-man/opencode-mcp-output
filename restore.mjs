import { createHash } from "node:crypto"
import { readFileSync } from "node:fs"
import { isDeepStrictEqual } from "node:util"

const FORMAT = "full_text/v1"
const checksum = json => createHash("sha256").update(json).digest("base64url")

function validRows(rows) {
  return Array.isArray(rows) && rows.length > 0 && rows.every(row => typeof row?.text === "string")
}

export function restoreFullText(view) {
  if (view?.$mcpOutput !== FORMAT || view.data?.full_text !== null ||
      !["lines", "pages"].includes(view.from) || !validRows(view.data[view.from])) {
    throw new TypeError("Expected a full_text/v1 view")
  }
  const rows = view.data[view.from]
  let full_text
  if (view.from === "lines" && view.join === "\n" && !Object.hasOwn(view, "gaps")) {
    full_text = rows.map(row => row.text).join(view.join)
  } else if (view.from === "pages" && !Object.hasOwn(view, "join") && Array.isArray(view.gaps) &&
             view.gaps.length === rows.length + 1 && view.gaps.every(gap => typeof gap === "string")) {
    full_text = rows.map((row, i) => view.gaps[i] + row.text).join("") + view.gaps.at(-1)
  } else {
    throw new TypeError("Invalid full_text reconstruction rule")
  }
  const result = { ...view.data, full_text }
  if (checksum(JSON.stringify(result)) !== view.sha256) throw new Error("Restored JSON checksum mismatch")
  return result
}

function rule(value) {
  if (validRows(value.lines) && value.lines.map(row => row.text).join("\n") === value.full_text) {
    return { from: "lines", join: "\n" }
  }
  if (!validRows(value.pages)) return
  // Retain page headers, whitespace and any trailing notes verbatim.
  const gaps = []
  let offset = 0
  for (const { text } of value.pages) {
    const index = value.full_text.indexOf(text, offset)
    if (index === -1) return
    gaps.push(value.full_text.slice(offset, index))
    offset = index + text.length
  }
  gaps.push(value.full_text.slice(offset))
  return { from: "pages", gaps }
}

export function compactFullText(value, json) {
  try {
    if (typeof value?.full_text !== "string" || value.full_text.length < 256 || Object.hasOwn(value, "$mcpOutput")) return
    const recipe = rule(value)
    if (!recipe) return
    const view = { $mcpOutput: FORMAT, ...recipe, data: { ...value, full_text: null }, sha256: checksum(json) }
    const encoded = JSON.stringify(view)
    if (json.length - encoded.length < 256) return
    if (isDeepStrictEqual(restoreFullText(JSON.parse(encoded)), value)) return encoded
  } catch {
    // If the input cannot round-trip as ordinary JSON, leave the original alone.
    return
  }
}

if (import.meta.main) {
  const view = JSON.parse(readFileSync(0, "utf8"))
  console.log(JSON.stringify(restoreFullText(view)))
}

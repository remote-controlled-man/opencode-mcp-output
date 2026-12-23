import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import test from "node:test"

test("the package exposes the server and ships no test captures", () => {
  const [pkg] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"], {encoding: "utf8"}))
  assert.deepEqual(pkg.files.map(f => f.path).sort(),
    ["LICENSE", "README.md", "README.zh-CN.md", "adapter.mjs", "docs/assets/replyfold.svg",
     "docs/assets/routes.svg", "file.mjs", "index.js", "package.json", "reader.mjs", "refresh.mjs", "restore.mjs"])
  assert.equal(pkg.name, "opencode-mcp-output")
  assert.equal(import.meta.resolve("opencode-mcp-output"), new URL("../index.js", import.meta.url).href)
})

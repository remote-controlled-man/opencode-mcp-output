import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import test from "node:test"
import { readFileSync } from "node:fs"

test("the package exposes the server and ships no test captures", () => {
  const [pkg] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"], {encoding: "utf8"}))
  assert.deepEqual(pkg.files.map(f => f.path).sort(),
    ["LICENSE", "README.md", "README.zh-CN.md", "adapter.mjs", "docs/assets/replyfold.svg",
     "docs/assets/routes.svg", "file.mjs", "index.js", "package.json", "reader.mjs", "refresh.mjs", "restore.mjs"])
  assert.equal(pkg.name, "opencode-mcp-output")
  assert.equal(import.meta.resolve("opencode-mcp-output"), new URL("../index.js", import.meta.url).href)
})

test("the chart example and both quick starts select only the chart with default output", () => {
  const read = path => readFileSync(new URL("../" + path, import.meta.url), "utf8")
  const example = JSON.parse(read("examples/opencode.json"))
  const version = JSON.parse(read("package.json")).version
  const plugin = {
    package: "github:remote-controlled-man/opencode-mcp-output#v" + version,
    options: { tools: ["chart.render_echart"] },
  }
  assert.deepEqual(example.plugins, [plugin])
  assert.equal(example.mcp.servers.chart.type, "local")
  for (const file of ["README.md", "README.zh-CN.md"]) {
    const snippet = read(file).match(/```json\n([\s\S]*?)\n```/)
    assert.ok(snippet, file)
    assert.deepEqual(JSON.parse(snippet[1]), { plugins: [plugin] }, file)
  }
})

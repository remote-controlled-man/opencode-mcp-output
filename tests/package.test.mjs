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

const read = path => readFileSync(new URL("../" + path, import.meta.url), "utf8")
const version = JSON.parse(read("package.json")).version
const source = "github:remote-controlled-man/opencode-mcp-output#v"

function checkSnippet(file, plugin) {
  const snippet = read(file).match(/```json\n([\s\S]*?)\n```/)
  assert.ok(snippet, file)
  assert.deepEqual(JSON.parse(snippet[1]), { plugins: [plugin] }, file)
}

test("both quick starts use the regular release with only the chart selected", () => {
  const example = JSON.parse(read("examples/opencode.json"))
  const plugin = {
    package: source + (version.includes("-") ? "0.15.0" : version),
    options: { tools: ["chart.render_echart"] },
  }
  assert.deepEqual(example.plugins, [plugin])
  assert.equal(example.mcp.servers.chart.type, "local")
  for (const file of ["README.md", "README.zh-CN.md"]) checkSnippet(file, plugin)
})

test("the trial uses the candidate and changes only the package pin", () => {
  const example = JSON.parse(read("examples/opencode.json"))
  const trial = JSON.parse(read("examples/opencode-rc.json"))
  const pin = trial.plugins[0].package
  assert.match(pin.slice(source.length), /^\d+\.\d+\.\d+-rc\.\d+$/)
  assert.ok(pin.startsWith(source))
  if (version.includes("-")) assert.equal(pin, source + version)
  example.plugins[0].package = pin
  assert.deepEqual(trial, example)
  for (const file of ["docs/try-rc.md", "docs/try-rc.zh-CN.md"]) checkSnippet(file, trial.plugins[0])
})

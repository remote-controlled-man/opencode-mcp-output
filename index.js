import { Plugin } from "@opencode/plugin"
import { createHook } from "./adapter.mjs"

export default Plugin.define({
  id: "opencode-mcp-output",
  async setup(ctx) {
    await ctx.tool.hook("execute.after", createHook(ctx.options))
  },
})

# Try Replyfold 1.0 RC1

[简体中文](try-rc.zh-CN.md) · [Release notes](releases/v1.0.0-rc.1.md) · [Share a result](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=01-trial.yml) · [Report a bug](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=02-bug.yml)

**Have you ever received a chart without its data, or an image without its caption?** Try a single tool in OpenCode and tell us what arrived. A successful run, an installation snag and an unexpected result are all useful. You can stop after the free demo.

## 1. See the difference without an API key

On macOS or Linux, start in an empty directory. You need Git, Node 24 with npm, Python 3.12 (`python3`) and `opencode` on your PATH. [Tested CLI versions](compatibility.md) are 2.5.0, 2.5.1, 2.6.0 and 2.6.6. Use 2.6.6 to match these examples.

```sh
git clone --depth 1 --branch v1.0.0-rc.1 https://github.com/remote-controlled-man/opencode-mcp-output.git replyfold-rc1 &&
  cd replyfold-rc1 &&
  npm run demo
```

A detached HEAD is normal for this tag. The command runs four temporary projects with a local scripted provider and a recorded ECharts MCP reply. It checks the next request, including the original PNG bytes and the complete JSON. You do not need an ECharts installation, a model account or a paid call. Use the source checkout for this command. The small runtime archive omits the test files.

```text
Direct      off  SVG  PNG  ---
Direct      on   SVG  PNG  JSON
Code Mode   off  ---  PNG  JSON
Code Mode   on   SVG  PNG  JSON
```

Look for **PASS** and all three entries on both `on` rows. A dash means a separate block was absent. The demo checks the CLI and plugin in isolation. It does not examine your existing project or score model answers.

**Stuck?** Check `opencode --version`, `node --version`, `python3 --version` and local loopback access. If the directory already exists, choose a new name or check the tag before reusing it. [Send a short setup report](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=01-trial.yml) even if you never reached PASS.

## 2. Optional · try one real tool

Use a disposable project, a trusted server and synthetic input. Save your old configuration first. A real session may incur model charges. OpenCode may keep metadata and send full results to your provider. This plugin grants no permissions.

Merge **one** entry into `plugins` in `opencode.jsonc` or `opencode.json`. If you already use Replyfold, replace the existing package reference. Keep only the tool you want to test. Restart OpenCode and open a new session.

```json
{
  "plugins": [
    {
      "package": "github:remote-controlled-man/opencode-mcp-output#v1.0.0-rc.1",
      "options": { "tools": ["chart.render_echart"] }
    }
  ]
}
```

Choose a tool that declares `outputSchema`. Replace `chart.render_echart` with its exact `server.tool` name. Leave output optimizations off for the comparison.

| Trial | What to look for |
| --- | --- |
| ECharts | Request both SVG and PNG for a bar chart with A = 4 and B = 7. Look for independent SVG text, the native PNG and JSON containing `svg`. |
| Screenshot or document tool | Check only what the server actually supplied. A PNG-only reply has no JSON to restore. Compare a synthetic caption, page number or field. |
| Code Mode | Return one whole object. A deliberate projection such as `return chart.width` should still return only the width. |

Need a server? In the RC checkout, inspect [the RC chart configuration](../examples/opencode-rc.json). On macOS or Linux run these commands from the checkout root. The chain stops if the example directory already exists.

```sh
mkdir replyfold-playground && cd replyfold-playground &&
  cp ../examples/opencode-rc.json opencode.json &&
  npm install --prefix .mcp/chart --no-save --no-package-lock --ignore-scripts @ryuk3nd0/echarts-mcp@1.0.0
```

Open OpenCode in that directory. Follow the [chart prompt and program](guide.md#one-result) using the RC configuration above. No need to repeat the regular installation. A chat view may hide blocks. If you only saw the UI, say so in the report. Do not post a request dump.

## 3. Revert and share

Remove the trial entry or restore your saved one. The previous package is `github:remote-controlled-man/opencode-mcp-output#v0.15.0`. Restart and open a new session. Remove the example server entry too if you added it to an existing project. Removing the plugin does not erase retained history.

- [Share a result or a blocker](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=01-trial.yml) · Give the CLI version, trial path and one observation. Mention a tool you wish worked better.
- [Report a reproducible bug](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=02-bug.yml) · Include the mode, synthetic steps and expected vs observed output. Say whether the behavior changed after removing the plugin.

Issues are public. Never include credentials, private prompts, real documents, screenshots of customer data, local paths or raw logs. Leave out sensitive security details. No automatic feedback is sent.

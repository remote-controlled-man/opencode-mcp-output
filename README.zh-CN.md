[English](README.md) · [简体中文](README.zh-CN.md)　|　[快速安装](#快速安装) · [配置手册](docs/guide.md) · [实验索引](docs/research.md)

![Replyfold 将 MCP 返回的文字、图片和 JSON 放进同一次 OpenCode 请求。](docs/assets/replyfold.svg)

# Replyfold · OpenCode 的 MCP 输出插件

[![持续集成](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml/badge.svg)](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml)
[![MIT 许可](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![OpenCode CLI 兼容性](https://img.shields.io/badge/OpenCode_CLI-compatibility-6356bc)](docs/compatibility.md)

**Replyfold**（`opencode-mcp-output`）让 OpenCode 在下一次模型请求中同时保留 MCP 工具返回的文字、原生图片和结构化 JSON。插件在本地运行，支持 Direct 和 Code Mode，只处理你指定的工具。无需修改 MCP 服务，也不会改变 JavaScript 程序拿到的返回值。

## 为什么有时能看到图，却拿不到 JSON？

同一次 ECharts 调用返回了 SVG 文本、PNG 图片和 `structuredContent`。在 OpenCode 2.6.6 中，Direct 发给模型的请求缺少 JSON，Code Mode 返回完整对象时又丢了独立的 SVG 文本。启用 Replyfold 后，两种模式的请求都包含这三部分。

![同一份图表结果。Direct 补齐 JSON，Code Mode 补回 SVG 文本，两种模式都保留原始 PNG。](docs/assets/routes.svg)

[查看实测请求](docs/real-tools.md) · [多个工具同时返回时如何匹配](docs/guide.md#several-results)

## 快速安装

准备一个已有 `outputSchema` 的 MCP 工具。如果还没有，可以先看 [ECharts 示例](docs/guide.md#try-it-with-an-actual-chart)。

**1.** 在项目的 `opencode.jsonc` 所在目录下载指定版本，无需编译。

```sh
git clone --depth 1 --branch v0.15.0 https://github.com/remote-controlled-man/opencode-mcp-output.git
```

**2.** 把下面的插件条目合并到现有 `plugins` 数组。将 `chart.render_echart` 替换成 OpenCode 中准确的 `服务名.工具名`。空列表不会启用任何工具，也不支持通配符。

```json
{
  "plugins": [
    {
      "package": "./opencode-mcp-output",
      "options": { "tools": ["chart.render_echart"] }
    }
  ]
}
```

**3.** 重启 OpenCode。如果使用图表示例，可以这样提问。

> 请调用 chart.render_echart 画一张柱状图，A 为 4，B 为 7。同时请求 SVG 和 PNG。如果使用 Code Mode，请返回完整的工具结果。

插件不会注册 MCP 服务或授予工具权限。移除配置并重启即可停用。[直接从 GitHub 安装](docs/guide.md#install) · [无需模型的本地验证](docs/compatibility.md#run-one-version)

## 按使用场景选择配置

| 你想要的结果 | 推荐起点 |
| --- | --- |
| 同时拿到说明文字、原图和完整对象 | 只配置上面的 `tools`。Code Mode 中返回完整对象。 |
| JSON 里已有大段文字，只想保留一份 | [`deduplicate`](docs/guide.md#deduplicate-long-text) 保留 JSON 字段和原生文件。 |
| 只想读某一页 PDF 或某个 OCR 字段 | [`onDemand`](docs/guide.md#read-fields-or-pages-on-demand) 提供当前会话内可用的 `mcp_output_read`。 |
| 本地文件改动后需要重新提取 | [`currentFile`](docs/guide.md#require-a-local-refresh-before-answering) 属于实验功能，需要可信的只读工具和受支持的传输方式。 |

**去重能省多少 token？** 在 [ECharts 对照实验](docs/token-cost.md)中，开启 `deduplicate` 后，每次调用的工具文本从 **2,477 降到 1,292 个 token**，JSON 仍含完整 SVG。单独测试截图和 PDF 时节省为零。这里统计本地工具文本，图片、请求历史和模型计费另算。

## 常见问题

**插件会为了省 token 隐藏工具吗？** 不会。[按需加载工具 Schema](docs/discovery.zh-CN.md) 仍处于本地实验阶段。一次查询如果需要增加模型往返，即使工具列表更短，整体消耗也可能上升。

**工具没有输出 Schema 怎么办？** 先了解 [`allowMissingSchema`](docs/guide.md#servers-without-an-output-schema)。OpenCode 可能从 JSON 文本推断对象。服务未返回的文件无法补回。

**程序主动只返回一个字段呢？** `return chart.width` 仍然只返回宽度。批量调用时，如果无法唯一匹配结果和文件，插件会保留原输出。[匹配规则](docs/design.md)

**数据会发到哪里？** OpenCode 可能把补齐后的内容发送给模型服务商，并保存嵌套调用的元数据。请只选择允许分享完整结果的工具。插件不会单独发起网络请求。[隐私与适用范围](docs/guide.md#privacy-and-scope)

## 验证与贡献

[兼容性记录](docs/compatibility.md)覆盖 OpenCode CLI 2.5.0、2.5.1、2.6.0 和 2.6.6。使用 Node 24 运行 `npm test`。[本地 CLI 测试](docs/compatibility.md#run-one-version)还需要 Python 3.12。反馈问题时请附 CLI 版本、模式、合成工具结果和缺失的内容，去掉私人提示词和凭据。

[实验索引](docs/research.md) · [工具目录精简实验](docs/catalog.md) · [示例配置](examples/opencode.json) · [MIT 许可](LICENSE)

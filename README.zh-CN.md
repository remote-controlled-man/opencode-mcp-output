[English](README.md) · [简体中文](README.zh-CN.md)　|　[快速安装](#快速安装) · [免费演示](#免费演示) · [配置手册](docs/guide.zh-CN.md) · [正式版范围](docs/release.zh-CN.md) · [研究结论](docs/research.zh-CN.md)

![Replyfold 将 MCP 返回的文字、图片和 JSON 放进同一次 OpenCode 请求。](docs/assets/replyfold.svg)

# Replyfold · OpenCode 的 MCP 输出插件

[![持续集成](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml/badge.svg)](https://github.com/remote-controlled-man/opencode-mcp-output/actions/workflows/ci.yml)
[![MIT 许可](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![OpenCode CLI 兼容性](https://img.shields.io/badge/OpenCode_CLI-compatibility-6356bc)](docs/compatibility.md)

**让 OpenCode 在同一次模型请求里保留 MCP 工具返回的文字、图片和 JSON。** Replyfold（`opencode-mcp-output`）支持 Direct 和 Code Mode，只处理你指定的工具。无需修改 MCP 服务，JavaScript 拿到的返回值也保持不变。

> **邀请试用 1.0 RC1** · 常用图表、截图、OCR 或文档工具？欢迎[免费试跑](docs/try-rc.zh-CN.md)，[告诉我们哪里好用、哪里卡住了](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=01-trial.yml)。成功的结果也有帮助。[发布说明](https://github.com/remote-controlled-man/opencode-mcp-output/releases/tag/v1.0.0-rc.1)

从一个可信工具开始。插件在本地运行，OpenCode 仍可能把**完整结果**发给模型服务商，并保存嵌套调用的元数据。[隐私与适用范围](docs/guide.zh-CN.md#隐私与适用范围)

## 为什么有时能看到图，却拿不到 JSON？

同一次 ECharts 调用返回了 SVG 文本、PNG 图片和 `structuredContent`。在 OpenCode 2.6.6 中，Direct 发给模型的请求缺少 JSON，Code Mode 返回完整对象时又丢了独立的 SVG 文本。启用 Replyfold 后，两种模式的请求都包含这三部分。

![同一份图表结果。Direct 补齐 JSON，Code Mode 补回 SVG 文本，两种模式都保留原始 PNG。](docs/assets/routes.svg)

[查看实测结果](docs/real-tools.md) · [多个结果如何匹配](docs/guide.zh-CN.md#多个结果)

## 快速安装

以下步骤使用 **v0.15.0**。要试用候选版，请直接按 [RC1 试用指南](docs/try-rc.zh-CN.md)操作。两种方式只保留一份插件条目。

**已经在用 MCP 服务？** 在 OpenCode CLI 2.6.6 中，把下面这一项合并到项目 `opencode.jsonc` 或 `opencode.json` 的 `plugins` 数组中，保留已有配置。首次下载需要联网。

```json
{
  "plugins": [
    {
      "package": "github:remote-controlled-man/opencode-mcp-output#v0.15.0",
      "options": { "tools": ["chart.render_echart"] }
    }
  ]
}
```

1. 将 `chart.render_echart` 换成一个可信且声明了 `outputSchema` 的工具名，格式为 `服务名.工具名`。例如 `tools.maps["read-legend"]` 对应 `maps.read-legend`。空列表不会启用任何工具，不支持通配符。
2. 重启 OpenCode，新建会话并要求返回完整结果。已有图表服务时可以这样提问，使用真实模型可能产生费用。

> 请调用 chart.render_echart 画一张柱状图，A 为 4，B 为 7。同时请求 SVG 和 PNG。如果使用 Code Mode，请返回完整的工具结果。

**检查下一次请求。** 按上述配置返回整份图表结果时，请求中应有 SVG 文本、原生 PNG 和包含 `svg` 字段的 JSON。聊天界面可能只展示其中一部分。程序主动执行 `return chart.width` 时仍只返回宽度。批量结果无法唯一匹配时保留原输出。

插件不会注册 MCP 服务或授予权限。移除插件条目并重启即可停用。[从零接入 ECharts](docs/guide.zh-CN.md#图表示例) · [本地安装](docs/guide.zh-CN.md#本地安装) · [排查问题](docs/guide.zh-CN.md#排查问题)

## 免费演示

无需 API 密钥，也不用提前安装 MCP 服务。请在 macOS 或 Linux 上准备好命令行能找到的 OpenCode CLI、Python 3.12（`python3`）和带 npm 的 Node 24。在临时目录获取当前源码。已有最新源码时只需在仓库根目录运行最后一条命令。

```sh
git clone --depth 1 https://github.com/remote-controlled-man/opencode-mcp-output.git &&
  cd opencode-mcp-output &&
  npm run demo
```

演示在临时项目中启动真实 CLI，回放一份已记录的 ECharts 返回值，在本机检查**下一次请求**。以下是 OpenCode 2.6.6 的输出，两行 `on` 都应包含三部分。

```text
Direct      off  SVG  PNG  ---
Direct      on   SVG  PNG  JSON
Code Mode   off  ---  PNG  JSON
Code Mode   on   SVG  PNG  JSON
```

这项检查验证源码目录中的插件。自己的项目是否正确加载，请另看[排查问题](docs/guide.zh-CN.md#排查问题)。

## 应该开启哪些功能？

| 成熟度 | 适合的任务 | 使用代价与限制 |
| --- | --- | --- |
| **核心** · `tools` | [单次返回或可唯一匹配的批量结果](docs/guide.zh-CN.md#图表示例) | 保留服务提供的内容。补齐缺失部分可能增加输入量。 |
| **可选** · [`deduplicate`](docs/guide.zh-CN.md#去除独立重复文本) | JSON 中已有一整段相同的长文本 | 字段完整保留，独立文本块可能消失。 |
| **进阶** · [`compactFullText`](docs/guide.zh-CN.md#可逆全文视图) | 同一次 OCR 或 PDF 返回中，全文与行或页重复 | 发给模型的 JSON 结构会变。还原时需要解码器和完整视图。 |
| **实验** · [`onDemand` 及相关选项](docs/guide.zh-CN.md#按需读取) | 读取字段、预览、复用文档或刷新本地文件 | 依赖宿主保留结果，需考虑补读开销、过期答案和传输限制。 |

没有 `outputSchema` 的工具需要[显式配置例外](docs/guide.zh-CN.md#没有输出-schema-怎么办)。插件无法找回已丢弃的图片或宿主截掉的文字。

**去重能省多少？** [ECharts 实测](docs/token-cost.md)中，单次调用的工具文本从 **2,477 降到 1,292 个 token**，JSON 仍保留完整 SVG。单独测试截图和 PDF 时节省为零。这里没有计入图片和其余对话。

**会压缩聊天历史吗？** 插件不做通用历史压缩，也不按需加载其他工具的 Schema。[历史压缩研究](docs/research.zh-CN.md#历史压缩)发现，请求变短后可能更贵，还可能漏掉模型答题所需的证据。[正式版取舍](docs/release.zh-CN.md)

## 验证与贡献

在源码目录使用 Node 24 运行 `npm test`。[本地 CLI 测试](docs/compatibility.md)还需要 Python 3.12，使用脚本端点，覆盖 OpenCode 2.5.0、2.5.1、2.6.0 和 2.6.6。[反馈问题](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=02-bug.yml)时请附 CLI 版本、模式、合成工具结果和缺失的内容，去掉私人提示词和凭据。

[源码与完整文档](https://github.com/remote-controlled-man/opencode-mcp-output) · [设计说明](docs/design.md) · [示例配置](examples/opencode.json) · [MIT 许可](LICENSE)

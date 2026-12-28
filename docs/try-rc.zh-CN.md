# 试用 Replyfold 1.0 RC1

[English](try-rc.md) · [发布说明](releases/v1.0.0-rc.1.zh-CN.md) · [分享试用结果](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=01-trial.yml) · [报告故障](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=02-bug.yml)

**你有没有拿到图表却找不到数据，或者收到图片却丢了说明？** 选一个 OpenCode 工具试一下，告诉我们你收到了什么。成功、安装卡住和输出异常都值得反馈。只做第一步也有帮助。

## 1. 免费看效果

在 macOS 或 Linux 的空目录中开始。准备 Git、带 npm 的 Node 24、Python 3.12（`python3`），并确认命令行能找到 `opencode`。[已测 CLI 版本](compatibility.md)为 2.5.0、2.5.1、2.6.0 和 2.6.6。推荐使用 2.6.6 复现示例。

```sh
git clone --depth 1 --branch v1.0.0-rc.1 https://github.com/remote-controlled-man/opencode-mcp-output.git replyfold-rc1 &&
  cd replyfold-rc1 &&
  npm run demo
```

按标签克隆后出现 `detached HEAD` 属于正常现象。演示在四个临时项目中启动本地脚本端点，回放一份真实 ECharts MCP 返回值。它检查下一次请求里的独立文字、PNG 原始字节和完整 JSON。无需安装 ECharts、配置密钥或调用付费模型。请用源码运行演示，精简运行包不含测试文件。

```text
Direct      off  SVG  PNG  ---
Direct      on   SVG  PNG  JSON
Code Mode   off  ---  PNG  JSON
Code Mode   on   SVG  PNG  JSON
```

两行 `on` 都应包含三项，最后显示 **PASS**。短横线代表缺少相应的独立内容块。演示只能检查隔离环境里的 CLI 和插件，不会检查原项目或给模型回答评分。

**中途卡住也可以反馈。** 先检查 `opencode --version`、`node --version`、`python3 --version` 和本机回环端口权限。如果已有同名目录，请换个目录，或先核对原目录的版本标签。[告诉我们卡在哪一步](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=01-trial.yml)。

## 2. 可选 · 试一个真实工具

使用临时项目、可信服务和合成数据。先备份原配置。真实会话可能产生模型费用。OpenCode 可能保存元数据、把完整结果交给模型服务商。插件不会授予工具权限。

把下面这一项合并到项目 `opencode.jsonc` 或 `opencode.json` 的 `plugins` 中。已有 Replyfold 时替换原包地址，只保留一份插件条目和这次要测的工具。重启 OpenCode 并新建会话。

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

选一个声明了 `outputSchema` 的工具。把 `chart.render_echart` 换成它在 OpenCode 目录里的精确名称，格式为 `服务名.工具名`。第一次对照先关闭其他输出优化。

| 试用场景 | 重点观察 |
| --- | --- |
| ECharts 图表 | 画 A 为 4、B 为 7 的柱状图，同时请求 SVG 和 PNG。检查独立 SVG 文本、原生 PNG 以及包含 `svg` 的 JSON。 |
| 截图或文档工具 | 只核对服务实际返回的内容。只有 PNG 时没有 JSON 可补。可用合成的说明文字、页码或字段做对照。 |
| Code Mode | 先返回一个完整对象。主动写 `return chart.width` 时应该仍然只得到宽度。 |

还没有服务时，可在 RC 源码目录先查看[候选版图表示例](../examples/opencode-rc.json)。在 macOS 或 Linux 上从仓库根目录运行以下命令。若示例目录已存在，命令会停止。

```sh
mkdir replyfold-playground && cd replyfold-playground &&
  cp ../examples/opencode-rc.json opencode.json &&
  npm install --prefix .mcp/chart --no-save --no-package-lock --ignore-scripts @ryuk3nd0/echarts-mcp@1.0.0
```

从该目录启动 OpenCode，用上面的 RC 配置试跑[图表提示和程序](guide.zh-CN.md#图表示例)，跳过常规安装步骤。聊天界面可能只展示部分内容。若只能看到界面，请在反馈里注明，勿粘贴原始请求。

## 3. 回退并分享

移除试用条目，或恢复备份的配置。上一版包地址为 `github:remote-controlled-man/opencode-mcp-output#v0.15.0`。重启并新建会话。若曾把图表服务加入现有项目，也请移除该示例服务。停用插件不会清空已保留的历史。

- [分享结果或卡点](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=01-trial.yml) · 说明 CLI 版本、试用路径和一个观察结果。也可以告诉我们最想改善哪个工具。
- [报告可复现故障](https://github.com/remote-controlled-man/opencode-mcp-output/issues/new?template=02-bug.yml) · 说明模式、合成复现步骤、预期与实际结果，以及停用插件后有何变化。

Issue 对所有人公开。请勿提交凭据、私人提示、真实文档、含客户数据的截图、本地路径或原始日志。涉及敏感安全细节时请勿公开描述。插件不会自动发送反馈。

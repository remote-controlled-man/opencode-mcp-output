# Replyfold 正式版范围

[English](release.md) · [快速安装](../README.zh-CN.md) · [配置手册](guide.zh-CN.md) · [研究结论](research.zh-CN.md)

**正式版建议围绕一个承诺。** 对用户选中且执行成功的 MCP 工具，只要能够唯一匹配结果，就让 OpenCode 在下一次请求中同时带上服务提供的文字、原生文件和结构化 JSON。程序拿到的返回值保持不变。匹配不确定时保留原输出。

以下是针对 v0.15.0 运行代码的维护建议。本次没有发布新版本、添加选项或迁移配置。只安装插件不会选中任何工具。稳妥的起点是只配置 `tools`，选用声明了 `outputSchema` 的服务。

## 值得正式支持的功能

| 成熟度 | 范围 | 取舍 |
| --- | --- | --- |
| 核心 | `tools`、Direct、Code Mode 整体返回、可唯一匹配的数组与扁平对象 | 作为所选工具的默认行为。每次发布都检查文件字节、JSON 和说明文字的归属。 |
| 可选 | `deduplicate` | 保留按工具启用的方式。删除独立长文本副本后，完整字段还在，但有些下游依赖独立文本块。 |
| 显式例外 | `allowMissingSchema` | 仅给已核实的服务使用。OpenCode 能从文本推断 JSON，单靠推断无法确认服务是否提供过结构化数据。 |
| 进阶 | `compactFullText` 和 `opencode-mcp-output/restore` | 维护 `full_text/v1` 解码器与往返测试。只有下游能接受单条结果改变 JSON 结构时才开启编码。 |

[真实工具记录](real-tools.md)说明了默认行为的价值。图表在 Direct 缺 JSON，在 Code Mode 缺单独的 SVG。只返回文本和 PNG 的截图工具没有第三部分可以补。[非图表实测](nonchart.md)中，28 个案例只有 18 个命中精确去重，另外 10 个没有节省。正式版不承诺固定的 token 或费用收益。

## 继续实验的功能

下表均为**已随包提供**的选项。保留现有用户的配置，入门示例不启用。每组都要求工具同时列在 `tools` 和 `onDemand` 中。组合前请先看[配置手册](guide.zh-CN.md#按需读取)。

| 工作流 | 选项 | 扩大使用范围前还要验证什么 |
| --- | --- | --- |
| 读取字段或页 | `onDemand`、`readLimitBytes`、`batchRead`、`previewReads`、`stableReader` | 宿主压缩或重启后能恢复原文，或安全拒绝失效引用。计入[额外往返](on-demand.md)和工具定义。 |
| 首次选择内容 | `firstRead`、`guardedFirstRead`、`autoPreview`、`autoRead`、`cacheAwarePreview` | 在独立任务和选错字段的情况下保持全文准确率，同时比较[费用与延迟](feedback.md)。 |
| 复用可见结果 | `reuseDocuments` | 验证[文档变化](history.md)、上下文缺失和权限边界。先前相同且仍可见的结果可以覆盖重复内容，仅凭路径无法判断。 |
| 核验或刷新文件 | `currentFile` 及其子选项 `fill`、`refresh`、`cacheScope` | 文件修改后须核对新的来源调用记录，并处理权限变化。扩大支持前还要验证[传输限制](native.md)和[缓存波动](prefix.md)。 |

**现有配置无需迁移。** 若要退回核心行为，对声明了输出 Schema 的服务只保留原 `tools` 名单，重启并新建会话。无 Schema 的例外单独复核。移除配置不会清除宿主已保存的消息。

## 留在研究目录的工作

- **通用历史压缩到此收尾。** 保留历史原文。[模型配对实验](live-prefill.md#中文结论)出现过静默错答，[校准回放](calibrated-prefill.md#中文结论)的收益也不足以支持下一轮付费试验。插件没有通用历史压缩开关。
- **保留本地准备阶段的优化。** [研究脚本](../tests/longtext/prefill_fast.py)只在同一个可信执行方持有同一份固定历史时复用计算，每次发送仍核验权限。它没有进入安装包，也没有建立跨会话的文档库。
- **普通会话保留完整工具目录。** [精简目录](catalog.md)需要宿主给出明确的调用限制。[按需加载 Schema](discovery.zh-CN.md)会增加查询，还缺少模型能可靠自主选工具的证据。

## 发布前怎样验收

1. 用 Node 24 运行 `npm test`，检查[包内文件](../tests/package.test.mjs)和[两类全文还原路径](../restore.mjs)。研究脚本、快照和请求记录均不随包分发。
2. 对解包后的插件跑 [CLI 兼容矩阵](compatibility.md)，覆盖未选工具、字段投影、歧义批次和 PNG 字节。脚本端点只能验证请求内容，无法据此判断模型答题准确率。
3. 扩大默认范围前，建议在相同输入上与核心配置配对比较。按工作负载分别核对正确性、新鲜度、权限、补读、重试和损失的缓存折扣。历史压缩只有在可信执行方能于发送时核验权限，并有新证据支持稳定超过 10% 的净费用收益时，才值得重启评估。

### 安装与回退

- **当前版本** · 两份 README 和图表示例都固定到 `v0.15.0`。[包测试](../tests/package.test.mjs)核对示例和两份配置。[本地演示](guide.zh-CN.md#本地演示)是该标签之后添加的源码命令。
- **候选包** · 用 `npm pack --dry-run --ignore-scripts` 检查内容。将 `PLUGIN_DIR` 指向解包目录，执行[演示和兼容性测试](compatibility.md#run-one-version)。本地包通过测试后，仍需单独检查 GitHub 下载。
- **实际分发** · 在没有其他插件副本的空项目里按[图表示例](guide.zh-CN.md#图表示例)安装。核对两种模式，开启精确去重后应只少一份独立 SVG。移除插件条目并重启后应恢复宿主原有行为。
- **升级** · 只保留一个插件条目。修改版本前保存能正常工作的包地址和选项。需要回退时恢复两者并重启。已有用户无需为了这次文档和演示更新切换版本。

[运行模块](design.md#runtime-map) · [包清单](../package.json) · [早期研究记录](research.md#release-notes-and-study-summaries)

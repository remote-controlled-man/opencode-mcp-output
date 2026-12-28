# Replyfold 配置手册

[English](guide.md) · [快速安装](../README.zh-CN.md) · [正式版范围](release.zh-CN.md) · [研究结论](research.zh-CN.md)

想先看效果，可以直接跑[本地演示](#本地演示)。已有 MCP 工具时，按[安装](#安装)接入一个可信工具即可。只需要完整结果时，无需开启后续优化。

| 需求 | 从哪里开始 |
| --- | --- |
| 保留文字、原图和 JSON | [单次返回](#图表示例) · [多个结果](#多个结果) · [无 Schema 的例外](#没有输出-schema-怎么办) |
| 减少同一次调用中的重复内容 | [去除独立重复文本](#去除独立重复文本) · [可逆全文视图](#可逆全文视图) |
| 试用实验功能 | [按需读取](#按需读取) · [选择预览策略](#选择预览策略) · [复用与文件刷新](#复用与文件刷新) |
| 核对边界 | [排查问题](#排查问题) · [隐私与适用范围](#隐私与适用范围) · [离线验证](#离线验证) |

## 安装

[已测试版本](compatibility.md)包括 OpenCode CLI 2.5.0、2.5.1、2.6.0 和 2.6.6。复现实验建议用 2.6.6。2.4.6 无法在 Code Mode 补回说明文字。

### 已有 MCP 服务

把下面的插件条目合并到项目 `opencode.jsonc` 或 `opencode.json` 的 `plugins` 数组。保留已有服务、插件和权限。这个 [GitHub 包安装方式](https://opencode.ai/docs/plugins/)已在 2.6.6 空项目验证。首次下载需要联网，请等待下载完成。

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

工具名要与 OpenCode 目录精确匹配，例如 `tools.maps["read-legend"]` 对应 `maps.read-legend`。空列表不启用任何工具，不支持通配符。插件不会替你注册服务或授予权限。保存后重启 OpenCode 并新建会话。后文直接包含 `tools` 的配置都是插件的 `options` 内容。停用时移除插件条目并重启。

### 本地安装

也可把固定版插件下载到项目配置旁，或单独放在版本控制目录之外。

```sh
git clone --depth 1 --branch v0.15.0 https://github.com/remote-controlled-man/opencode-mcp-output.git
```

若目录与配置文件相邻，将上面的 `package` 值换成 `"./opencode-mcp-output"`。也可填写包含 `index.js` 的目录的绝对路径。两种安装方式只选一种。OpenCode 提供插件 SDK，无需编译，也无需在插件目录执行 `npm install`。该标签早于下面的演示命令。

### 本地演示

在 macOS 或 Linux 上准备好 Python 3.12、Node 24、npm 和命令行能找到的 OpenCode CLI。演示使用 Python 标准库。请在临时目录下载 **main 分支最新源码**，已有最新源码时只执行最后一行。

```sh
git clone --depth 1 https://github.com/remote-controlled-man/opencode-mcp-output.git &&
  cd opencode-mcp-output &&
  npm run demo
```

演示从[图表示例](../examples/opencode.json)读取插件选项，通过临时项目的 `opencode.jsonc` 加载本地插件。它用本机 MCP 服务回放[真实 ECharts 的存档结果](real-tools.md)，每次由本地脚本端点请求一张图。检查 Direct 和 Code Mode 启用前后的独立 SVG、PNG 数据和完整 JSON。两行 `on` 都应显示三项，最后出现 `PASS`。演示本身不需要账号、密钥或下载 ECharts，不会调用模型。

这个演示验证的是隔离项目中的插件，不会加载你项目里的服务，也无法保证模型一定选对工具。要试用真实的图表服务，请继续下一节。

## 图表示例

在 **main 分支最新源码的根目录**检查[示例配置](../examples/opencode.json)。配置使用固定版本的 GitHub 插件和本地 ECharts 命令。为便于观察三部分输出，默认关闭独立文本去重。在新目录中试用以下命令，如果目录已经存在，后续步骤会停止。

```sh
mkdir replyfold-playground && cd replyfold-playground &&
  cp ../examples/opencode.json opencode.json &&
  npm install --prefix .mcp/chart --no-save --no-package-lock --ignore-scripts @ryuk3nd0/echarts-mcp@1.0.0
```

已有项目只需合并缺少的条目，在项目根目录执行上面 `npm install` 那一行。插件条目只保留一份。示例使用 macOS 或 Linux 的可执行文件路径。不要提交生成的 `.mcp/chart/node_modules`。在包含配置和 `.mcp` 的目录启动 OpenCode，在新会话中试用以下提示。调用真实模型可能产生费用。想免费验证可直接看[离线验证](#离线验证)。

> 调用 chart.render_echart 一次，绘制 A 为 4、B 为 7 的柱状图。同时请求 SVG 和 PNG。使用 Code Mode 时请返回完整结果。

以下 Code Mode 程序返回整份图表结果。

```js
const chart = await tools.chart.render_echart({
  option: {
    xAxis: { type: "category", data: ["A", "B"] },
    yAxis: { type: "value" },
    series: [{ type: "bar", data: [4, 7] }]
  },
  formats: ["svg", "png"],
  width: 320, height: 200, devicePixelRatio: 1
})
return chart
```

Direct 会在缺少等价 JSON 文本时补上它。Code Mode 返回完整对象时，插件可补回独立说明文字。两条路径都保留原生文件。`return chart.width` 仍然只返回宽度。请检查下一次请求中是否有 SVG、原生 PNG 和含 `svg` 的 JSON，界面可能只展示一部分。

### 多个结果

`firstOptions` 和 `secondOptions` 应产生可区分的结果和图片。即使顺序改变，也可按内容匹配。

```js
const [a, b] = await Promise.all([
  tools.chart.render_echart(firstOptions),
  tools.chart.render_echart(secondOptions)
])
return { second: b, first: a }
```

数组或扁平对象中的值与文件能唯一对应时，说明前会出现 `result["second"] · chart.render_echart · files 2` 这样的标签。数组下标从 0 开始，文件编号从 1 开始。未选中的调用、重复值或文件、额外日志、遗漏结果都可能使整批保持原样。[匹配规则](design.md)

### 没有输出 Schema 怎么办

确认服务可信后，把工具名同时加入 `tools` 和 `allowMissingSchema`。这项例外只影响输出匹配，不会授予调用权限。

```json
{
  "tools": ["screen.take_screenshot", "pdf.pdf_render_pages"],
  "allowMissingSchema": ["screen.take_screenshot", "pdf.pdf_render_pages"]
}
```

OpenCode 可能从 JSON 文本推断对象，插件无法据此区分推断值与服务提供的结构化数据。单独的普通字符串保持原样。与原文一致的普通字符串可以参与批量匹配。

## 去除独立重复文本

```json
{
  "tools": ["chart.render_echart"],
  "deduplicate": ["chart.render_echart"]
}
```

只有不含附加字段的普通文本块、至少 256 个 UTF-16 代码单元、与**本次调用**的一个完整 JSON 字符串值逐字相同时，独立副本才会省略。空白也要相同。短说明、键名、子串、带注释的文本和仅在其他调用中出现的内容都会保留。

启用后图表的 SVG 仍在 JSON 中，PNG 和文件标签保留。若下游依赖独立文本的位置，移除 `deduplicate` 并重启。[去重实测](token-cost.md)

## 可逆全文视图

```json
{
  "tools": ["vision.ocr_image", "reader.read_pdf_as_text"],
  "compactFullText": ["vision.ocr_image", "reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"]
}
```

`compactFullText` 可独立启用。它只处理单次完整结果中能由 `lines` 或 `pages` 精确还原的 `full_text`。程序仍能读原字段。发给模型的文本块改为 `full_text/v1` 视图，`data.full_text` 为 `null`，同时带有拼接规则和校验值。无法往返还原或净缩短不足 256 个 UTF-16 代码单元时，保留原表示。

按原键顺序保存**完整视图**为 `view.json`。在插件目录用 Node 24.21 执行以下命令，无需模型、会话或再次调用 MCP。

```sh
node restore.mjs < view.json > original.json
```

也可从 `opencode-mcp-output/restore` 导入 `restoreFullText`，传入解析后的视图。规则无效或校验失败会抛出错误。下游需要直接读取原始结构时请关闭此项。[OCR 与 PDF 还原实测](internal.md)

## 按需读取

**从这里到文件刷新都属于实验功能，默认关闭。** 目标已知且只需一次时，Code Mode 可直接返回选中字段，省去补读。需要后续查看时，再考虑给声明了 Schema 的工具加上 `onDemand`。

```json
{
  "tools": ["docs.extract"],
  "onDemand": ["docs.extract"]
}
```

工具名要同时出现在两个列表。符合条件的单条结果会显示字段目录，其中 `$mcpOutput` 为 `mcp_output_read`，`ref` 是本次结果的引用，`fields` 中的数字表示数组长度。顶层警告、单独的说明和原生文件仍然可见。目录无法净省 512 个 UTF-16 代码单元或宿主隐藏读取工具时，普通按需读取保留通常的输出。强制刷新依赖读取工具，缺失时会终止相关轮次。

使用目录返回的 `ref` 调用 `mcp_output_read`。路径用 JSON Pointer，`~1` 表示斜杠，`~0` 表示波浪号。数组按返回顺序从 0 开始。

| 读取目标 | 参数 |
| --- | --- |
| 返回的第二页正文 | `{"ref":"<ref>","path":"/pages/1/text"}` |
| 前两条页面记录 | `{"ref":"<ref>","path":"/pages","start":0,"count":2}` |
| OCR 第 4 至第 6 行 | `{"ref":"<ref>","path":"/lines","start":3,"count":3}` |
| 完整原始 JSON | `{"ref":"<ref>","path":""}` |

- 路径指向原始对象。已核实的可逆视图也接受 `/data/lines` 等显示路径。原对象有同名 `data` 时优先读原字段。
- `readLimitBytes` 默认 16,000，接受 16,000 至 1,048,576 的整数。返回 `chunk` 类型时保留原参数，按 `next` 继续设置 `chunk`，直到 `next` 为 `null`。按顺序拼接每块已解码的 `json` 字符串，最后解析一次。
- 只有同一会话、同一代理、仍启用该工具且结果完整保留时，才能依靠引用恢复。宿主压缩、截断或移除历史都可能导致失效。需要长期存档时不要只留引用。加大读取上限也不能找回宿主已截掉的数据。

### 选择预览策略

先选一种策略。在同一工具上同时配置多个名单时，优先顺序为 `guardedFirstRead`、`firstRead`、`cacheAwarePreview`、`reuseDocuments`、`autoPreview`。

| 配置 | 何时使用 | 限制 |
| --- | --- | --- |
| [`previewReads`](guide.md#reduce-follow-up-requests) | 为固定工具配置常用字段和范围 | 固定选择优先于从问题推断。路径无效时保留原结果。 |
| [`batchRead`](guide.md#reduce-follow-up-requests) | 设为 `true`，同一引用一次读取 1 至 16 项 | `path` 改为选择数组。普通批次一项无效会整批失败，受保护模式可能返回部分结果。 |
| [`firstRead`](guide.md#select-fields-in-the-source-call) | 工具输入 Schema 出现 `_mcpOutput` 时，调用方可指定字段 | 插件在调用服务前移除这个参数。省略时仍可能出现目录。 |
| [`guardedFirstRead`](guide.md#keep-the-full-result-when-no-fields-are-selected) | 省略选择时保留通常的完整表示。指定选择时，预览会附带可用的部分数值和布尔元数据 | 查看 `resolvedPath` 和每项错误。有效但无关的字段仍需补读。 |
| [`autoPreview`](guide.md#choose-a-preview-after-the-result-arrives) | 根据明确的单页或 JSON Pointer 生成预览 | 保留的块至少 16 KiB，目录加预览最多占原块的 25%。整篇任务慎用。 |
| [`autoRead`](guide.md#choose-by-size) | 按工具估算将读取的比例，可结合 `maxStepMs` | `expectedFraction` 默认 0.5，`overheadBytes` 默认 49,152。依据是字节和上一步耗时，无法预测最终账单。 |
| [`stableReader`、`cacheAwarePreview`](guide.md#keep-the-reader-stable-and-use-source-cache-hits) | 稳定读取工具定义，后者还用来源请求的缓存比例提高预览门槛 | 稳定定义会影响其他轮次。启用 `cacheAwarePreview` 或 `reuseDocuments` 也会启用稳定读取工具。 |

例如，给 `docs.extract` 配置以下选项，适合试验首次选字段以及选错之后的批量补读。

```json
{
  "tools": ["docs.extract"],
  "onDemand": ["docs.extract"],
  "guardedFirstRead": ["docs.extract"],
  "batchRead": true
}
```

以下为 Direct 模式的**工具调用参数**。将 `file` 改为实际服务的参数名。仅在宿主展示 `_mcpOutput` 参数时传入。

```json
{
  "file": "dispatch.pdf",
  "_mcpOutput": [
    { "path": "/total_pages" },
    { "path": "/pages/4/text" }
  ]
}
```

### 复用与文件刷新

[`reuseDocuments`](guide.md#reuse-a-document-across-questions) 要求同一工具也在 `tools` 和 `onDemand` 中。每次实际调用仍正常执行。只有完整 JSON 匹配且当前请求中还看得到相应内容时，才可能用 `sameAsCall` 标记重复部分。用新结果自己的 `ref` 读取原文。它不会根据路径假定文件没变，也不会压缩整个聊天历史。

要让插件额外读取一个本地文件并核对版本，使用以下配置。先替换路径、工具、参数和版本标签。仅适用于你信任的本地只读提取器。

```json
{
  "tools": ["reader.read_pdf_as_text"],
  "allowMissingSchema": ["reader.read_pdf_as_text"],
  "deduplicate": ["reader.read_pdf_as_text"],
  "compactFullText": ["reader.read_pdf_as_text"],
  "onDemand": ["reader.read_pdf_as_text"],
  "reuseDocuments": ["reader.read_pdf_as_text"],
  "currentFile": {
    "tool": "reader.read_pdf_as_text",
    "argument": "file_path",
    "args": {"file_path": "/work/reports/depot.pdf"},
    "revision": "pdf-reader-1",
    "fill": true
  }
}
```

1. **版本提示。** 使用规范绝对路径或规范 `file://` URI，固定全部参数。只支持不超过 64 MiB 的普通文件。不适合符号链接、并发写入或权限持续变化的环境。服务、配置或权限策略变更时更新 `revision`。
2. **自动补读。** 先正常提取一次，在同一会话用字面前缀 `Current file: ` 追问，例如 `Current file: 第 11 页的编号是什么？`。`fill` 在此配置中默认开启。仅靠提示时模型可能忽略重新读取要求。文件修改后请核对新调用记录。
3. **[强制刷新](guide.md#require-a-local-refresh-before-answering)。** 在 `currentFile` 内加 `"refresh": "openai-http"` 后，插件可针对 `Current file: ` 问题通过 OpenCode 发起指定调用。限单个活动轮次、纯文本问题、OpenAI Responses 流式 HTTP 请求，须显式设置提供方 `transport` 为 `http`、`encoding` 为 `none`。不支持 WebSocket。权限被拒或无法核实刷新时，当前轮次会停止。
4. **[稳定请求](guide.md#keep-tools-and-prior-questions-stable)。** 启用刷新后，可在 `currentFile` 内添加 `cacheScope`，它会替换匹配请求的 `prompt_cache_key`。使用 16 至 64 位英文字母、数字、下划线或连字符。按用户和工作区隔离，存入私有配置，勿填凭据。共享路由键不保证命中，也不会导入其他会话的历史。

移除 `currentFile` 可停止插件对本地文件的读取。退回核心配置时，只保留声明了输出 Schema 的工具的 `tools` 名单，重启并新建会话。

## 排查问题

| 现象 | 先检查 |
| --- | --- |
| 无法运行演示 | 使用 main 分支最新源码。v0.15.0 标签和解包目录没有演示脚本。检查 `opencode --version`、`python3 --version` 和本地回环端口权限。 |
| 找不到项目工具 | 在项目根目录运行 `opencode debug config --standalone`，私下核对配置来源、精确工具名和可执行文件路径。 |
| Direct 没有变化 | 工具名、非空输出 Schema、是否已有等价 JSON 文本。 |
| Code Mode 缺少文字 | 核对 CLI 版本。先只调用一次，去掉日志和额外字段，返回完整对象。 |
| SVG 只在 JSON 中 | 检查实际插件选项中的 `deduplicate`。旧版示例启用了它。需要独立文本块时删掉该项并重启。 |
| 引用失效或读到旧数据 | 核对会话、代理和引用。按需重新授权调用来源工具，新结果可能与旧版不同。 |

在本次 2.6.6 空项目测试中，`opencode mcp list --standalone` 和 `opencode plugin list --standalone` 都显示空列表，但实际图表调用成功，下一次请求也包含了三部分。仅凭列表不能判断加载失败。调整权限之前先核对实际调用。反馈问题时请勿粘贴原始配置、令牌或本地路径。

## 隐私与适用范围

只选择允许将完整内容交给模型服务商的工具。OpenCode 可能保存嵌套调用的文字、摘要值和本地文件版本信息，即使程序只返回部分字段。按需读取不能用于脱敏。插件本身不写文件，也不独立发起网络请求。强制刷新可检查匹配的请求体，并通过 OpenCode 发起指定的 MCP 操作。路径、调用参数和结果都可能进入历史和模型请求。

## 离线验证

在包含测试的源码仓库根目录用 Node 24 运行 `npm test`。要核对真实 OpenCode 发出的请求，请按[兼容性测试](compatibility.md#run-one-version)准备 Python 3.12、CLI 和依赖，再运行 `npm run test:compat`。首次安装依赖可能需要联网，测试使用本机脚本端点，无需模型密钥。服务商后续截断、桌面渲染和模型回答质量不在这项检查内。

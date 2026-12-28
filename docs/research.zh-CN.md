# Replyfold 研究结论与复现入口

[English](research.md) · [正式版范围](release.zh-CN.md) · [配置手册](guide.zh-CN.md) · [兼容性](compatibility.md) · [最初的客户端对照](https://github.com/remote-controlled-man/mcp-output-probe)

**核心保留输出补齐，通用历史压缩到此收尾。** 证据最充分的是 OpenCode 下一次请求中有哪些内容。单看一条工具结果缩短了多少，无法判断模型能否答对、最终费用能否下降。

## 哪些结论值得用于产品决策

| 取舍 | 观察结果 | 证据类型 |
| --- | --- | --- |
| 默认保留完整返回 | 同一张图在 Direct 缺 JSON，在 Code Mode 缺独立 SVG。启用插件后两条路径都保留了三部分，包括原 PNG。 | [真实 MCP 服务与脚本端点](real-tools.md) |
| 按工具启用精确去重 | 18 个非图表案例合计节省 48.75%，另外 10 个没有节省。 | [下一次请求中的工具文本](nonchart.md) |
| 保留可逆解码能力 | 10 个对象还原一致，另 2 个短结果原样通过。与同样移除可处理对象格式空白的对照相比，少用 32.60%。 | [OCR 与 PDF 文本计数](internal.md) |
| 按需读取继续实验 | 只看目录节省 5.69%，每个符合条件的结果再补读一个字段，估算消耗反而增加 34.68%。 | [无缓存的完整请求序列](on-demand.md) |
| 可见文档复用继续实验 | 36/36 答案正确，12 组对话只有 4 组同时降低 token、估算费用和耗时。 | [历史 API 用量与耗时](history.md) |
| 普通会话保留完整目录 | 宿主没有明确限制时，按限制精简的收益为零。按需加载 Schema 还会增加调用。 | [本地目录回放](catalog.md) · [按需发现](discovery.zh-CN.md) · [数据表](discovery-tables.md) |

每行对照不同，百分比不能相加。工具文本计数不含对话历史和图片。脚本端点验证客户端发送的内容。按用量折算的费用使用各研究当时的费率。模拟缓存折扣只能用于情景估算。

## 历史压缩

**本方向停止迭代，插件继续保留历史原文。** 已发布的 [`reuseDocuments`](guide.zh-CN.md#复用与文件刷新) 处理的是本次返回与当前仍可见结果的重复部分。下列研究尝试在提问前省略早先的证据，安装包不包含该机制。

| 证据 | 发现 | 适用范围 |
| --- | --- | --- |
| [过去的 GPT-5.5 配对实测](live-prefill.md#中文结论) | 全文答对 11/12，选择性补齐答对 10/12。总 token 降低 12.24%，按实测缓存用量折算的费用增加 71.04%。 | 含两组对照。普通问题中有四次原文不足，模型均未主动补读，其中一次直接选错版本。 |
| [保守规则的本地回放](guarded-prefill.md#中文结论) | 遇到不确定的指代时保留全文，在该样本覆盖了所需记录。 | 原文齐全不能证明模型能答对。 |
| [缓存校准模拟](calibrated-prefill.md#中文结论) | 52 个合成窗口、1,442 次请求，动态规则全部选择全文，净收益 0%。事先知道所有折扣时，在两种格式间最优切换也只能省 0.203%。 | 两档文档共用同一折扣序列。上限只适用于这次回放，并假设没有意外补读。 |
| [本地准备耗时](calibrated-prefill.md#3-can-local-preparation-get-cheaper) | 存档中 360 对请求逐字节一致，复用计算后平均准备耗时从 25.16 降至 1.77 毫秒。 | 每个规划器只处理一份固定历史。时间不含网络和模型执行。 |

保留[本地优化](../tests/longtext/prefill_fast.py)和[回归测试](../tests/longtext/test_prefill_calibration.py)以便复现。当前证据不支持再付费验证。[重新评估的条件](release.zh-CN.md#发布前怎样验收)

**无需模型即可复现。** 可从[已有长文本记录](longtext-methods.md#check-published-observations)入手，或用 Python 3.12 [复算缓存预测和费用回放表](calibrated-prefill.md#reproduce-without-a-model)。无需执行历史报告中涉及付费请求的命令。

## 按问题查找原始报告

以下链接指向原始报告和数据，部分仅提供英文。更多版本细节见[早期记录](research.md#release-notes-and-study-summaries)。

| 主题 | 报告 |
| --- | --- |
| 结果保真与去重 | [截图、PDF 和图表](real-tools.md) · [图表计数](token-cost.md) · [其他工具](nonchart.md) · [JSON 内部重复](internal.md) |
| 读取成本 | [按需读取](on-demand.md) · [批量与缓存](cache.md) · [模型自主选择](choice.md) · [大小与读取比例](scale.md) · [付费对照](live.md) |
| 首次选字段 | [耗时反馈](feedback.md) · [首次选择](first.md) · [模型选字段](picks.md) · [回退与纠错](guarded.md) · [自动预览](auto.md) |
| 文档复用 | [缓存与预览](stability.md) · [连续提问](history.md) · [文件版本](versions.md) · [自主决策](decisions.md) · [混合刷新](hybrid.md) |
| 宿主控制 | [本地刷新](native.md) · [稳定前缀](prefix.md) · [目录限制](catalog.md) · [按需加载](discovery.zh-CN.md) |
| 历史依赖与权限 | [可撤销约定](recovery.md) · [独立状态](independent.md) · [首次风险与撤权](ceiling.md) · [本地声明](local-history.md) |
| 原文恢复 | [单次补齐](inline.md) · [整批预留](batch-restore.md) · [发送前判断](dependencies.md) · [增量传输](continuation.md) · [会话续接](session-state.md) |
| 收尾实验 | [批量补齐](stable-batch.md) · [独立样本](named-prefill.md) · [模型是否补读](live-prefill.md) · [隐含依赖](guarded-prefill.md) · [缓存校准](calibrated-prefill.md) |

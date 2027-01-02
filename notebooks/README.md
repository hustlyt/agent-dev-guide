# AI Agent 开发指南 · Jupyter 实验

这里按课程 P0–P8 安排实验。编号 01–05 沿用初版，按课程进度学习时，在 03 之后做 09 的表格分析，再做 06、04、05 和 10。每份都可以在空内核中独立运行。建议打开对应的课程页，先读 Notebook 指定的段落，运行前写下预测，运行后用一条工具回执、一段轨迹或一个指标解释差异。

| 阶段与原教程 | 动手实验 | 完成后拿什么验收 |
| --- | --- | --- |
| [P0 · API 与工具](../docs/phase-p0.html) | [01 · Responses API 工具调用](01-responses-tools.ipynb) | 零次、多次和错误参数三种情况，每条工具回执能关联回原始请求 |
| [P1 · 经典范式](../docs/phase-p1.html) | [02 · 手写循环](02-agent-loop.ipynb)，先学决策与观察 | 用同一问题比较预先规定步骤和根据工具结果选择下一步 |
| [P2 · Agent Harness](../docs/phase-p2.html) | 继续 [02 · 手写循环](02-agent-loop.ipynb)，再看权限和子任务 | 给出拒绝操作前后的状态、子任务输入与返回结果 |
| [P3 · 框架与 SDK](../docs/phase-p3.html) | [03 · Agents SDK](03-agents-sdk.ipynb) | 对照手写版，在相同任务中定位失败的工具调用，写出 SDK 接管的步骤 |
| [P4 · 上下文与协议](../docs/phase-p4.html) | [06 · MCP 和用户记忆](06-context-memory-mcp.ipynb) | 实际列出并调用一个只读工具，验证同一用户跨会话可读、另一用户读不到 |
| [P5 · 多智能体](../docs/phase-p5.html) | [04 · 交接与研究任务](04-handoffs.ipynb) | 对同一组取景地材料生成单 Agent 与委派版报告，把新增证据与额外成本放在一起比较 |
| [P6 · 评估](../docs/phase-p6.html) | [05 · 失败轨迹与回归集](05-evaluate-traces.ipynb) | 找出失败步骤，固定用例比较两版，给出退化样例及原因 |
| [P7 · 生产部署](../docs/phase-p7.html) | [07 · Webhook 与重试](07-webhook-recovery.ipynb) | 写入成功后模拟回执丢失，重启本机服务、重放请求，用数据库行数验证幂等 |
| [P8 · 训练智能体（选修）](../docs/phase-p8.html) | [08 · SFT 与组内相对奖励](08-group-relative-training.ipynb) | 在二动作策略上做小规模训练，用三个种子与常数奖励对照解释结果 |
| [P0 / P3 · 综合实验](../docs/phase-p3.html) | [09 · 可核验的表格分析](09-table-agent.ipynb) | 在 12 条模拟订单上用 Pandas 计算标准答案，再比较 Responses API 和 Agents SDK 的工具回执 |
| [P6 · 轨迹回归](../docs/phase-p6.html) | [10 · 从运行轨迹提取回归用例](10-trace-regression.ipynb) | 重放 09 中同一张表的三道题，发现“工具成功但悄悄换列”的错误并验证修复 |
| [P6 · 浏览器评测（选做）](../docs/phase-p6.html) | [11 · 用 Stagehand 比较浏览器动作的成功率](11-stagehand-evals.ipynb) | 离线校验判分，再比较两个模型各三轮的真实记录 |
| [P4 / P7 · 事件与恢复（选做）](../docs/phase-p4.html) | [12 · MCP Events：断线续传、去重与恢复](12-mcp-event-inbox.ipynb) | 用 SQLite 验证收件与 checkpoint 原子提交、重复事件和历史缺口；可以不启动 Jupyter，直接运行 `python3 notebooks/event_inbox_lab.py` |

**P4 / P7 进阶选做（标准库，无需 Jupyter 或模型）：** 运行 `python3 notebooks/compaction_lab.py`，用合成历史验证后台摘要的稳定前缀、调用/结果配对和下一轮预算；运行 `python3 notebooks/mcp_task_handle_lab.py`，用临时 SQLite 检查相同任务句柄的轮询、输入、取消及重试。每个脚本含 6 项自测，不是 Codex 或 MCP 协议的真实集成测试。见 [P4 后台压缩](../docs/phase-p4.html#background-compaction-budget) 与 [P7 任务句柄](../docs/phase-p7.html#mcp-task-handle-recovery)。

**P7 真实 Tasks 协议（选做）：** 解压后进入 `notebooks/mcp-task-wire`，运行 `npm ci --ignore-scripts --no-audit --no-fund` 和 `node probe.mjs`。固定 SDK 版本，在回环地址验证输入、取消、503、结果契约、新客户端、TTL 与真实服务进程重启；不需要模型凭证。见 [P7 线协议与结果契约](../docs/phase-p7.html#mcp-task-wire-contract)。

09 和 10 使用随实验提供的 [订单数据](fixtures/table-sales.csv)、[题目与预期](fixtures/table-cases.json) 和 [只读查询函数](table_tools.py)。可直接从任一份开始。06 的邮件助手实验使用同一封模拟邮件，比较偏好、历史示例和操作规则如何改变草稿。

## 怎样和原教程一起学

**P1 → P3 用同一个案例做两遍。** 先读 [Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) 的 workflow 与 agent 两节，再带着“谁决定下一步”做 02。读 [learn-claude-code 的 s06](https://github.com/shareAI-lab/learn-claude-code/blob/main/s06_subagent/README.zh.md) 时，写下子代理收到什么、可读什么、向父代理返回什么。在 03 保持初始笔记、输入和审批结果相同，比较两种实现怎样处理被拒绝的写入。完整 P2 阶段项目还要求实现能读写真实文件、执行 Shell、请求确认和压缩上下文的命令行 Agent。

**P4 → P6 先存证据，再评估回答。** 做 06 时保存工具清单、一次读取回执和协商出的协议版本。做 04 时先写出你认为合格的地点和快照 ID，再看两份研究报告。做 05 时挑一条“工具调用正确但回答错误”的记录，尝试改判分器使它失败，并检查原来答对的记录是否仍通过。这样可以把工具行为、来源依据和答案质量分别检查。

**P7 → P8 根据学习目标选。** 走应用路线时，先做完 07，再按 P7 原文部署自己的无头服务，保留真实触发记录和用量。走训练路线时，继续做 08 的消融实验；再选一篇论文，替换教学用的二动作策略和合成数据，记录可复现的训练设置。

## 启动

在仓库根目录执行以下命令。示例使用 Python 3.11。启动后打开 notebooks 目录中的 01，选择 **Run → Run All Cells**，再修改最后的练习并重跑相关单元格。

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r notebooks/requirements.txt
python -m jupyterlab .
```

安装依赖后，默认练习可离线完成。01、03、04、09、10 还提供真实模型实验。在启动 JupyterLab 的终端设置环境变量 OPENAI_API_KEY，并在对应 Notebook 中把 RUN_LIVE 改为 True 后从头运行。可用 OPENAI_MODEL 指定账号可访问且支持工具调用的模型。真实调用按 API 用量计费。

[Responses API 工具调用文档](https://developers.openai.com/api/docs/guides/function-calling) · [OpenAI Agents SDK 快速入门](https://openai.github.io/openai-agents-python/quickstart/)

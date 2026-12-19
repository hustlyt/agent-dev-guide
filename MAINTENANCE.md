# Agent Harness 课程维护记录

本记录追踪课程教学、源码分析和实验；资料库的每周收录流程见 [UPDATE_PLAYBOOK.md](UPDATE_PLAYBOOK.md)。

## 2026-12-19（北京时间）

- **已完成**：实验 12 的 Everything npm 固定版本更新到 2.4.1；P7 在收件箱实验之后增加 10 分钟自测，用两个独立 SQLite 文件模拟下游已经提交、编排器未记录完成时的重试。
- **核验**：Python 3.14.6、Node.js 26.3.1，实际解析 SDK server 2.6.0、node 2.1.3。回环探针通过事件发现、重放、游标截断、仅实时事件对照、Everything 进程重启；重启后同一 tick 仍为同一 ID，不表示持久事件日志。SQLite 收件箱五项测试通过；新自测验证尝试键留下 2 条、稳定业务键留下 1 条。未运行 OpenCode 自动化或真实外部服务。
- **暂缓**：不把 [Everything webhook 跟踪项](https://github.com/modelcontextprotocol/servers/issues/5930) 当成当前固定版本的能力，也不把 [OpenCode 审批信息展示](https://github.com/anomalyco/opencode/pull/72214) 当成执行作用域或故障恢复验证。三条选读候选留待核对现有教学重叠。
- **下轮优先**：在隔离配置中验证明确支持 Events 的 OpenCode 版本，对照同进程断线、完整重启和下游写入后的重试；发布前继续核对以前的本地 P2/P4/P6 内容，避免夹带原工作树改动。

## 2026-12-06（北京时间）

- **专题教程**：新增 Agent 沙箱实践与 Qwen4 私有化部署，保留两份 HTML 与实验 ZIP 原件。已检查归档完整性、脚本语法和课程链接；本次未部署模型或 Kubernetes。
- **P2/P4 教学补充**：加入 Git 检查点回退与项目记忆混合召回；验证临时 Git 仓库和 SQLite 模拟，本轮未运行两个上游服务。

## 2026-12-05（北京时间）

- **P2/P6 教学补充**：收录 Browser Use 中文选读与实验 11 的离线定位对照；旧位置引用误点与重新观察后正确定位均可复现。该对照模拟 Harness 行为，未运行真实 Stagehand 模型。
- **已完成**：P4/P7 实验 12 增加可选的真实协议回环探针，保留原有的无网络 SQLite 主实验。在 Notebook、网页预览和实验 ZIP 中提供运行入口、结果对照和自测答案。
- **实测环境**：Linux，Node.js 26.3.1、Python 3.14.6、Everything npm 2.4.0（实际解析 SDK server 2.4.0、node 2.1.2），MCP 2026-07-28。使用 [Everything Events 实现](https://github.com/modelcontextprotocol/servers/pull/5652) 中的两个模拟事件；npm 2.3.1 安装包未包含该事件实现，不能仅据仓库某个提交的 package.json 版本号选包。
- **实测结果**：`server/discover` 和 `events/list` 通过；保存 cursor 后断开，再开流可重放下一条 `clock-tick`；短 `maxAgeMs` 使 `active.truncated=true`；`custom-event` 不补送断线期间的消息，实时消息 cursor 为 null；重启 Everything 后同一 tick 仍产生相同事件 ID（由时间计算，不是持久事件日志）。SQLite 五项回归、站点构建和实验下载检查通过。
- **观察与暂缓**：OpenCode [v2.4.4](https://github.com/anomalyco/opencode/releases/tag/v2.4.4) 的 `mcp_resilience` 与 Code Mode 持久化仍在实验开关后，留待故障对照后再收录。[v2.4.5](https://github.com/anomalyco/opencode/releases/tag/v2.4.5) 的工具连接恢复不等价于 Events 重放。未验证 OpenCode 真实订阅、自动化执行或客户端完整重启。未测试 webhook；Everything 的此实现只提供 poll 和 push。
- **下次优先**：在项目级配置、隔离账号环境中，用支持 Events 的 OpenCode 发布版创建经过授权的测试 watch，比较同进程断线和客户端完整重启后，已提交 cursor 对自动化行为的影响。再用实验 07 设计副作用已发生但完成记录尚未提交的重试对照。

## 2026-12-04（北京时间）

- **已完成**：实验 12 纳入 P4（MCP）与 P7（生产与恢复）；区分核心通知、Events、Tasks 与宿主自有 Channel，补充 OpenCode 源码阅读路线、投递模式选择及本地 SQLite 练习。实验 11 保留在 P6，用来比较浏览器动作的终态判分。
- **核验范围**：课程站点构建；实验 12 五个离线测试（事务回滚、重启去重、截断、陈旧页、订阅隔离）；实验 11 离线评分 1/3。未运行 Stagehand 真实模型对照，也未做 MCP Events 的客户端/服务端互操作。
- **观察与暂缓**：不把 Claude Code Channels 当作官方 Events 扩展支持的证据；不把客户端矩阵当作互操作测试，也不把本地事务等同于外部副作用恰好一次。复查以 [扩展概览](https://modelcontextprotocol.io/extensions/events/overview) 和 [支持矩阵](https://modelcontextprotocol.io/extensions/client-matrix) 为起点。
- **下次优先**：用一对明确支持同一交付模式的客户端/服务端跑一次真实集成；验证断线、截断和重放，记录版本、预期、轨迹及结果。再评估是否补一节 worker 崩溃后的下游幂等。

### P2 阅读补充

- 保留 Harness 图解英文原条目，增加中文译文入口；P2 补 Pi 与 OpenCode 的会话恢复源码题和折叠参考答案。仅做源码阅读设计，不宣称实测服务端重启后的任务行为。

# Agent Harness 课程维护记录

本记录追踪课程教学、源码分析和实验；资料库的每周收录流程见 [UPDATE_PLAYBOOK.md](UPDATE_PLAYBOOK.md)。

## 2026-12-04（北京时间）

- **已完成**：实验 12 纳入 P4（MCP）与 P7（生产与恢复）；区分核心通知、Events、Tasks 与宿主自有 Channel，补充 OpenCode 源码阅读路线、投递模式选择及本地 SQLite 练习。实验 11 保留在 P6，用来比较浏览器动作的终态判分。
- **核验范围**：课程站点构建；实验 12 五个离线测试（事务回滚、重启去重、截断、陈旧页、订阅隔离）；实验 11 离线评分 1/3。未运行 Stagehand 真实模型对照，也未做 MCP Events 的客户端/服务端互操作。
- **观察与暂缓**：不把 Claude Code Channels 当作官方 Events 扩展支持的证据；不把客户端矩阵当作互操作测试，也不把本地事务等同于外部副作用恰好一次。复查以 [扩展概览](https://modelcontextprotocol.io/extensions/events/overview) 和 [支持矩阵](https://modelcontextprotocol.io/extensions/client-matrix) 为起点。
- **下次优先**：用一对明确支持同一交付模式的客户端/服务端跑一次真实集成；验证断线、截断和重放，记录版本、预期、轨迹及结果。再评估是否补一节 worker 崩溃后的下游幂等。

### P2 阅读补充

- 保留 Harness 图解英文原条目，增加中文译文入口；P2 补 Pi 与 OpenCode 的会话恢复源码题和折叠参考答案。仅做源码阅读设计，不宣称实测服务端重启后的任务行为。

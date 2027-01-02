# Agent Harness 课程维护记录

本记录追踪课程教学、源码分析和实验；资料库的每周收录流程见 [UPDATE_PLAYBOOK.md](UPDATE_PLAYBOOK.md)。

## 2027-01-02（北京时间，周维护）

- **实际改进（隔离同仓库，基线 71d64aa）**：P7 保留上一轮 SQLite 任务句柄自测，追加真实 HTTP Tasks 结果契约实验，含明确输出 Schema、故障注入、同 ID/不同客户端、TTL、独立服务进程重启与独立 host 验收。新增 `notebooks/mcp-task-wire/{probe.mjs,package.json,package-lock.json}`，补实验 README、下载包构建及 changelog。未收录额外资源，不重复昨天用户尚未提交的 Design Words、Sprites 及 P4 FishWoWater 内容。
- **一手资料与复现**：MCP [2026-07-28 Tasks 扩展](https://github.com/modelcontextprotocol/ext-tasks/blob/main/specification/2026-07-28/tasks.md)，固定 [TS SDK 09a097d 的 client extension](https://github.com/modelcontextprotocol/typescript-sdk/blob/09a097deb995baa66467bf044d21b62c1f9a0eef/packages/client/src/ext/tasks/tasksClientExtension.ts#L89-L155) 和 [官方 cake example](https://github.com/modelcontextprotocol/typescript-sdk/tree/09a097deb995baa66467bf044d21b62c1f9a0eef/examples/ext-tasks)。发起端缓存工具输出验证器，新的客户端仅凭 taskId 没有该缓存；保存句柄之外还应持久化原契约身份、授权边界和业务验收信息。不是所有 Tasks 客户端的保证。
- **本周技术调研（北京时间 12-26 到 01-02，必要时回溯）**：[OpenCode v2.7.0](https://github.com/anomalyco/opencode/releases/tag/v2.7.0)（12-29）允许 Code Mode 调用受限自身 API，新增 opencode_api 权限，[#76688](https://github.com/anomalyco/opencode/pull/76688)；与已经收录的 Code Mode 章衔接，观察独立权限比只限制 shell 更重要，未验证真实权限。 [DeepSeek Harness 0.4.0-rc.1](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.4.0-rc.1)（12-26 UTC）会话全文搜索及多目录， [0.4.1-alpha.1](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.4.1-alpha.1)（12-29）子代理模型按提供方选择和父模型独立授权；均为预发布，不用它替换稳定教程。 [LangGraph PostgresSaver 3.3.1](https://github.com/langchain-ai/langgraph/releases/tag/checkpointpostgres%3D%3D3.3.1)（12-29）与 [#10351](https://github.com/langchain-ai/langgraph/pull/10351) 支持 DeltaChannel 相关剪枝；增量链最新 checkpoint 可能依赖祖先 writes，应保留必要链或先建立快照，后续需要真实 Postgres 练习。
- **观察/暂缓**：Codex 0.181.0-alpha 系列为预发布，12-27 到 12-28 多次发版；本轮维持原有固定 0.180.0 源码读法，未引入未经实测的 alpha 行为。OpenCode CLI Rust preview、Pi 1.12.0、Claude Code、A2A Python、Temporal、MCP SDK/协议及 Kubernetes Agent Sandbox 发布列表已查看，未筛出更高优先级且本轮有可复现证据的独立教学机制。 [ToolDerive v2](https://arxiv.org/html/2612.22756v2) 是预印本；固定检索候选与执行前置条件的对照值得后续单独研究，不直接引用为普遍成功率。Roost 作为报价索引候选，尚非实际性能测试；不塞进本轮协议教材。
- **实际验证（Linux，Node 26.3.1，npm 11.16.0，Python 3.14.6）**：使用源提交 09a097d、pnpm 工作区 frozen lockfile 构建；官方 HTTP example 的输入完成、取消、未知 ID 全通过；同一自定义 probe 分别运行于源码构建与 npm client/server/core 2.6.0、hono 2.0.2、@hono/node-server 2.1.3、zod 4.2.0，8 个明确断言场景通过（包括 TTL 和内存 store 置换）；观测 wire 2026-07-28，主 probe 5 次 tools/call、13 次 tasks/get、3 次 update、1 次 cancel；独立服务进程重启另测。实验 ZIP 检查与字节核对通过，解压到干净目录以锁定缓存 npm ci --offline 后重跑通过。旧三个 Python 实验 17 项通过。站点构建 247 条资料、27 条日志、815 站内链接/锚点与 Git diff --check 通过。
- **未验证**：Codex rust-v0.180.0 tarball 实际读取其测试函数，尝试 cargo test --locked -p codex-rmcp-client --test mcp_2026_mrtr tasks::transient_poll_failure_retries_only_the_accepted_task -- --exact，300 秒在获取 Git 依赖和 rusty_v8/Chromium 子模块阶段超时（124），未编译/执行该测试。OpenCode Events 客户端真实重连仍未跑；无真实模型调用、外部副作用、生产权限测试或跨 SDK 互操作。本次未碰原工作树或其他课程。
- **下轮优先**：在已有 Rust 缓存或可控 CI 中完成 Codex 定点测试，或者选可重现的轻量跨 SDK Tasks 互操作，再处理 OpenCode Events 自动化恢复；以稳定 ID、状态迁移、输出契约、授权和业务幂等为共同验收。LangGraph DeltaChannel 真实 Postgres 剪枝/重建和 OpenCode Code Mode API 权限为候选，避免重复当前教程。

## 2026-12-27（北京时间，用户指定选读）

- P2 新增高策《Tool Calling 与 Code Mode》导读及 Pydantic 对照、Monty/Cloudflare 官方入口；不重复既有 Codex/Pi 教程。Python 离线教具对照 5/50/200 条记录的目标正确性与模型可见 JSON 字节数，模拟部分写入后响应丢失并验证稳定键去重；未实测模型 token、真实沙箱延迟或上游 benchmark。
- P2 沙箱安全八图及中文配读合并为一条；P4/P7 对照 AnkaCloud 控制面、跨线程笔记和沙箱生命周期。已看八图、中文全文、项目官网及 runner/reconciler 源码；未实机部署和验证安全边界。
- Naina 系列仅收录可访问目录和公开介绍，明显标记付费项目，不能替换既有开源主线。

## 2026-12-26（北京时间，用户指定选读）

- P2/P4/P7 添加四个经过视频目录与公开源码入口核对的 Harness 工作坊，给已有 Decoding AI 增完整视频链接；强调单条实现路线与统一验收。未完整播放、未运行上游项目。

- P7 增加 Workspace 与 Compute 生命周期分离；读原文及 Pi Durable、Cloudflare、DeltaBox、Modal 和 Bowl 官方资料。用标准库模拟验证旧快照提交被拒绝、新 attach 保留用户编辑。未运行真实 VM、文件系统或存储压测。此次仅本机可逆修改，不参与周更独立提交。

## 2026-12-26（北京时间）

- **实际改进（独立副本，基线 f64c9e9）**：P4 在 Pi 压缩选读后加入后台摘要安装与下一轮输入预算的源码对照；加入 8080→9090、调用/结果配对、旧候选拒绝和超预算停止的离线练习。P7 在事件/幂等之后加入 MCP Tasks 句柄与轮询、进度/结果、输入和取消的独立练习；两个脚本纳入实验包。构建发现已提交的文档解析索引使用非法 category/format（rag/github），独立修复为已有枚举 examples/repo；不带入本机其他未提交改动。
- **本周高价值证据（12-20 至 12-26，必要时回溯合入 PR）**：Codex [0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0)（12-23）发布预输入预算修复 [#68618](https://github.com/openai/codex/pull/68618) 与 MCP Tasks 支持 [#68372](https://github.com/openai/codex/pull/68372)、进度 [#68972](https://github.com/openai/codex/pull/68972)（PR 12-16/17 合并）。OpenCode [v2.6.7](https://github.com/anomalyco/opencode/releases/tag/v2.6.7)（12-22）删除 opt-in 空闲压缩 [#74413](https://github.com/anomalyco/opencode/pull/74413)，保留接近阈值的后台候选。区分项目报告与课程本地实验。MCP [Tasks 扩展](https://modelcontextprotocol.io/extensions/tasks/overview) 是可选协议，不能由 release notes 推导全部实现互操作。
- **分类/暂缓**：[Claude Code releases](https://github.com/anthropics/claude-code/releases) 中工具重放、恢复和旧目录相关修复用于观察回归设计，暂无开源源码或本地复现，不作为新章；[A2A Python 1.5.0-rc.0](https://github.com/a2aproject/a2a-python/releases/tag/v1.5.0-rc.0)（12-22）引入 1.1 相关协商、任务恢复及队列机制，属于 SDK 预发布，等待协议与 SDK 稳定并做互操作对照再更新主线。Kubernetes [Agent Sandbox v1.0.15](https://github.com/kubernetes-sigs/agent-sandbox/releases/tag/v1.0.15)（12-17，回溯）PVC Delete/Retain 与按 namespace 控制器值得在下一次沙箱实测复核，不夹带本机尚未提交的 P2/P7 沙箱盘点。P4 已含文档解析与引用入口；P6 Lab 10 已有同答案不同工具参数的回归，自测证据合流另待独立样本。
- **实际验证**：Python 3.14.6 标准库两个脚本各 6 项断言通过，既有 Events 收件箱 5 项通过；站点构建 221 条资料、20 条日志，747 个站内链接/锚点及实验 ZIP 完整性和新增脚本字节核对通过。新引文已核对官方原文，未重新扫描所有历史外链；实验为合成历史/SQLite，非真实模型压缩、成本测量、MCP Tasks 线协议或 OpenCode/Codex 互操作。已核对 Codex PR diff 的入口及官方扩展说明。OpenCode 本机版本 1.19.6，未运行新版真实自动化；上轮 Everything 回环结果不代表宿主恢复。
- **下一轮优先**：隔离支持 Events 的 OpenCode 版本及项目、回环 fixture，分同进程重连/完整重启观察已提交游标；随后验证明确支持 Tasks 的客户端/服务端组合（轮询断线、input_required、取消/TTL），对照本轮离线脚本。沙箱验证优先做 PVC Retain/删除后的内容与任务状态对照。跟踪 A2A 1.1 发布、Temporal/LangGraph 持久化、Pi、DeepSeek Harness、Claude Code 及 MCP SDK/扩展；候选以机制、可复现与课程缺口为准。

## 2026-12-22（北京时间）

- **P2/P7 选读**：资料库新增 16 个沙箱项目并深化已有 OpenSandbox，合计覆盖用户清单 17 项。P2 区分工具接口、进程级策略和专用浏览器；P7 区分生命周期控制面、节点运行时与存储。
- **实验**：同任务不同权限策略的 Python 离线模拟，以及跨后端统一验收清单；区分文件快照、内存快照和外部副作用。
- **核验范围**：核对官方项目入口与架构说明；Python 离线模拟两组通过、课程构建通过（234 条资料）、745 个站内链接与锚点通过、Git diff 检查通过。未安装/运行真实沙箱，不引用项目自报速度为实测排名。修复前次文档解析资料索引的非法分类/格式以恢复构建。
- **后续**：优先比较 SWE-ReX 两个后端及 Kubernetes Agent Sandbox 的已验证版本，再选 E2B/CubeSandbox 做快照和启动时延对照。

## 2026-12-19（北京时间）

- **已完成**：实验 12 的 Everything npm 固定版本更新到 2.4.1；P7 在收件箱实验之后增加 10 分钟自测，用两个独立 SQLite 文件模拟下游已经提交、编排器未记录完成时的重试。
- **核验**：Python 3.14.6、Node.js 26.3.1，实际解析 SDK server 2.6.0、node 2.1.3。回环探针通过事件发现、重放、游标截断、仅实时事件对照、Everything 进程重启；重启后同一 tick 仍为同一 ID，不表示持久事件日志。SQLite 收件箱五项测试通过；新自测验证尝试键留下 2 条、稳定业务键留下 1 条。未运行 OpenCode 自动化或真实外部服务。
- **暂缓**：不把 [Everything webhook 跟踪项](https://github.com/modelcontextprotocol/servers/issues/5930) 当成当前固定版本的能力，也不把 [OpenCode 审批信息展示](https://github.com/anomalyco/opencode/pull/72214) 当成执行作用域或故障恢复验证。三条选读候选留待核对现有教学重叠。
- **下轮优先**：在隔离配置中验证明确支持 Events 的 OpenCode 版本，对照同进程断线、完整重启和下游写入后的重试；发布前继续核对以前的本地 P2/P4/P6 内容，避免夹带原工作树改动。
## 2026-12-20（北京时间）

- **P4 选读**：加入文档智能分析工具链分层：MinerU、PaddleOCR、Docling、Marker、OpenDataLoader PDF 为主线；MarkItDown、OCRmyPDF、LiteParse 为轻量补充；GLM-OCR、HunyuanOCR、dots.mocr、olmOCR 为模型选读；Unstructured、RAGFlow、LlamaParse 和 Xberg 作为平台/跨格式对照。
- **新增练习**：固定同一组数字 PDF、扫描页、表格和公式，比较阅读顺序、表格/公式保真度、bbox/页码回溯、耗时、资源占用与提示注入处理；将解析、切块、召回和重排错误分开记录。
- **核验范围**：已核对项目公开仓库/官方入口并完成 JSON、Markdown diff 检查；未在本机运行全部工具，未宣称清单中的精度或速度排名。站点构建受当前文件系统只读权限阻塞，待可写工作区重建生成文件。
- **下次优先**：在可写环境固定一份含双栏、表格、公式和扫描页的公开样本，至少实测 MinerU、Docling、PaddleOCR 和 MarkItDown，记录版本、许可证、硬件和失败样本。

## 2026-12-13（北京时间）

- **P2/P6 选读**：补充分层排障、自测及代码评估，衔接实验 10；已核对原文、课程公开大纲和 LangGraph 官方中断说明。
- **核验范围**：本地 Python 模拟验收和站内链接检查；未运行 LangSmith、线上 CI 或真实模型。

## 2026-12-12（北京时间）

- **P4 选读**：加入 RAG 重排导读及 IoTDB 模拟练习；用同一问题比较正确片段排第 4 与从未被召回。
- **核验范围**：运行预设分数的 Python 对照并验证站点与新增锚点；未运行 BGE 或连接真实 IoTDB。

## 2026-12-11（北京时间）

- **P2 选修**：新增 DeepLearning.AI 文件整理案例，公开示例用于阅读审批事件与工具范围；不替换手写主线。
- **核验范围**：Python 临时文件对照验证拒绝不移动、授权后移动，站点和本次内部链接检查通过；未运行 OpenWorker SDK 或核验完整课程视频。

## 2026-12-07（北京时间）

- **P2/P7 教学补充**：实测模拟启动失败未触发写入；实验 07 增加 sysdojo 热身，原实验代码和源专题 ZIP 不变。
- **P2/P7 教学补充**：收录 Harness 中文架构地图，核对固定版本的 OpenHands 客户端、路由和会话服务；本次未运行真实 Docker 会话。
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

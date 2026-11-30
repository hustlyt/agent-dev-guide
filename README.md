# 深入学习 AI Agent 开发

学习路线 + 持续更新的资料库：官方教程、社区课程、工程文章、论文、视频和 AI 生成的教程。

**网站：** https://hustlyt.github.io/agent-dev-guide/ · [资料库（可搜索）](https://hustlyt.github.io/agent-dev-guide/resources.html) · [更新日志](https://hustlyt.github.io/agent-dev-guide/changelog.html) · [RSS](https://hustlyt.github.io/agent-dev-guide/feed.xml)

在本仓库根目录运行 `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs`，打开 [本地课程](http://127.0.0.1:8000/) 可阅读当前工作区中的站点。

课程站点的「实验」菜单提供 Notebook 网页预览、关联章节和完整实验包。各阶段页面的「本章实验」列出该阶段要做的任务。[Jupyter 实验与运行说明](notebooks/README.md)包含本地启动方法。

「专题教程」收录按学习需求生成的独立教程。新增时，将自包含的 HTML 放入 `documents/`，在 `content/tutorials.json` 登记文件名、标题和简介，再运行构建。

## 怎么更新

每周一 09:00（北京时间）由定时任务自动运行，流程和质量标准见 [UPDATE_PLAYBOOK.md](UPDATE_PLAYBOOK.md)：

1. `scripts/check.py`：刷新 GitHub Star 和最近提交时间，检查所有链接（连续两次失败才算失效）
2. `scripts/discover.py`：从 GitHub、23 个官方/社区 RSS 源、博客页、Hacker News、Reddit、arXiv 搜集候选
3. agent 补充网络搜索，打开原文按 10 分制评分，≥ 7 分才收录
4. `scripts/build.py`：校验数据并生成 `docs/`，推送后由 GitHub Pages 发布

只依赖 Python 3.11+ 标准库和 `gh` CLI。

## 目录

| 路径 | 内容 |
|---|---|
| `data/resources.json` | 资料库（唯一数据源） |
| `data/changelog.json` | 更新日志 |
| `data/reviewed.json` | 已审核过的 URL，避免重复审核 |
| `data/sources.json` | 搜集用的数据源和关键词 |
| `content/` | 教程页面正文：`home.html`、`phases/`（各阶段阅读清单）、`phases.json`、`capstone.html`、`tips.html`，以及样式 |
| `content/labs.json` | 实验目录、章节关联和任务要求 |
| `notebooks/` | 实验源文件、示例数据和运行依赖 |
| `docs/` | 生成的网站（不要手改） |
| `scripts/lookup.py` | 查某个 URL 是否已收录/审核过、相近条目和 GitHub 数据（评估单个链接时用） |
| `.claude/skills/evaluate-course/` | 评估用户发来的课程链接的 Skill（`.agents/skills/` 是指向它的软链接） |

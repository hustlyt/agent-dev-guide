"""Build the static site into docs/ from data/*.json and content/*.

Pages: index.html (guide + resource table), changelog.html, feed.xml (RSS of
the changelog), resources.json (machine-readable copy).
Validates data first and exits non-zero on any problem, so a bad update is
never published.
"""
from __future__ import annotations

import html
import json
import shutil
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from email.utils import format_datetime
import datetime as dt

from common import CONTENT, DOCS, FORMATS, ROOT, STATUSES, TYPES, TZ, load, norm_url, today

SITE_URL = "https://hustlyt.github.io/agent-dev-guide/"
REPO_URL = "https://github.com/hustlyt/agent-dev-guide"
TITLE = "深入学习 AI Agent 开发"

e = html.escape


# ---------- validation ----------

def validate(data: dict, log: list) -> list[str]:
    errs = []
    cats = {c["id"] for c in data["categories"]}
    ids, urls = set(), {}
    req = ["id", "title", "url", "category", "type", "format", "lang", "desc", "added"]
    for r in data["resources"]:
        rid = r.get("id", "?")
        for k in req:
            if not r.get(k):
                errs.append(f"{rid}: 缺少字段 {k}")
        if rid in ids:
            errs.append(f"{rid}: id 重复")
        ids.add(rid)
        if r.get("category") not in cats:
            errs.append(f"{rid}: 未知分类 {r.get('category')}")
        if r.get("type") not in TYPES:
            errs.append(f"{rid}: 未知类型 {r.get('type')}")
        if r.get("format") not in FORMATS:
            errs.append(f"{rid}: 未知形式 {r.get('format')}")
        if r.get("status", "ok") not in STATUSES:
            errs.append(f"{rid}: 未知状态 {r.get('status')}")
        if not str(r.get("url", "")).startswith("https://"):
            errs.append(f"{rid}: URL 必须是 https")
        k = norm_url(r.get("url", ""))
        if k in urls:
            errs.append(f"{rid}: URL 与 {urls[k]} 重复")
        urls[k] = rid
    for entry in log:
        for k in ("date", "summary"):
            if not entry.get(k):
                errs.append(f"changelog {entry.get('date')}: 缺少 {k}")
        for rid in entry.get("added", []):
            if rid not in ids:
                errs.append(f"changelog {entry['date']}: added 里的 {rid} 不在资料库中")
    return errs


# ---------- rendering ----------

def md_links(text: str) -> str:
    """Escape text, then turn [label](https://url) into links."""
    import re
    return re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)",
                  lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', e(text))


def stars(n) -> str:
    if n is None:
        return "—"
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def score_badge(r: dict) -> str:
    score = r.get("score")
    if score is None:
        return ""
    if score >= 9:
        label, text = "★★★", "顶级"
    elif score >= 8:
        label, text = "★★☆", "推荐"
    elif score >= 7:
        label, text = "★☆☆", "收录"
    else:
        label, text = "☆☆☆", "备选"
    return f' <span class="sc-badge" title="评分 {score}/10">{label} {text}</span>'


def badge(r: dict) -> str:
    out = ""
    if r.get("pick"):
        out += ' <span class="pick">★推荐</span>'
    st = r.get("status", "ok")
    if st == "archived":
        out += ' <span class="badge warn">已归档</span>'
    elif st == "stale":
        out += ' <span class="badge warn">久未更新</span>'
    elif st == "broken":
        out += ' <span class="badge bad">链接失效</span>'
    return out


def resource_table(data: dict, new_ids: set[str]) -> str:
    cats = data["categories"]
    rows = []
    for c in cats:
        items = [r for r in data["resources"] if r["category"] == c["id"] and r.get("status") != "removed"]
        if not items:
            continue
        items.sort(key=lambda r: (not r.get("pick"), -(r.get("stars") or 0)))
        rows.append(f'<tr class="cat" data-c="{c["id"]}"><td colspan="5">{e(c["name"])}'
                    f'<span class="cnt">{len(items)}</span></td></tr>')
        for r in items:
            extra = "".join(f' · <a href="{e(x["url"])}">{e(x["label"])}</a>' for x in r.get("extra_links", []))
            isnew = r["id"] in new_ids
            new = ' <span class="badge new">新</span>' if isnew else ""
            tcls = {"official": "t-off", "ai": "t-ai"}.get(r["type"], "")
            note = f'<div class="note-sm">{e(r["note"])}</div>' if r.get("note") else ""
            search = " ".join([r["title"], r["desc"], r.get("note", ""), r.get("github") or "",
                               r["lang"], TYPES[r["type"]], FORMATS[r["format"]]]).lower()
            rows.append(
                f'<tr data-t="{r["type"]}" data-f="{r["format"]}" data-zh="{int("中文" in r["lang"])}" '
                f'data-new="{int(isnew)}" data-c="{c["id"]}" data-sc="{r.get("score", 0)}" data-s="{e(search)}">'
                f'<td><a href="{e(r["url"])}">{e(r["title"])}</a>{badge(r)}{new}{score_badge(r)}{extra}{note}</td>'
                f'<td class="{tcls}">{TYPES[r["type"]]}<span class="fmt">{FORMATS[r["format"]]}</span></td>'
                f'<td class="hide-sm">{e(r["lang"])}</td>'
                f'<td class="n">{stars(r.get("stars"))}</td>'
                f'<td>{md_links(r["desc"])}</td></tr>')
    total = sum(1 for r in data["resources"] if r.get("status") != "removed")
    chips = "".join(f'<button data-k="c:{c["id"]}">{e(c["name"])}</button>' for c in cats
                    if any(r["category"] == c["id"] for r in data["resources"]))
    return f'''<header class="pagehead"><h1>资料库</h1>
<p class="lead">{total} 条教程、课程、文档、文章、论文与视频，每周自动检索并经质量审核后更新。支持搜索标题、说明、仓库名，可叠加筛选。</p></header>
<div class="toolbar">
  <input id="q" type="search" placeholder="搜索，例如：mcp、评估、中文、langgraph…" aria-label="搜索资料" autofocus>
  <div class="filters" id="filters" data-group="main">
    <button class="on" data-k="all">全部</button>
    <button data-k="t:official">官方</button><button data-k="t:community">第三方</button>
    <button data-k="t:academic">学术</button><button data-k="t:ai">AI 生成</button>
    <button data-k="f:article">文章</button><button data-k="f:video">视频</button>
    <button data-k="f:paper">论文</button><button data-k="f:course">课程</button>
    <button data-k="zh">只看中文</button><button data-k="new">最近新增</button>
    <button data-k="sc:9">★★★ 顶级</button><button data-k="sc:8">★★☆ 推荐+</button><button data-k="sc:7">★☆☆ 收录+</button>
  </div>
  <details class="catbox"><summary>按分类</summary><div class="filters" id="catfilters">{chips}</div></details>
  <p class="note" id="count" aria-live="polite"></p>
</div>
<div class="tblwrap"><table class="tbl" id="reftbl">
<thead><tr><th>资料</th><th>类型</th><th class="hide-sm">语言</th><th>★</th><th>说明</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody></table></div>
<p id="empty" class="empty" hidden>没有匹配的资料。换个关键词，或取消筛选。</p>
<p class="note">★ 为 GitHub Star 数，每周自动刷新，仅代表热度。评分（★★★/★★☆/★☆☆/☆☆☆）由维护者按内容质量、来源可信度、维护状态、独特性四维度人工评定，满分 10，≥ 7 收录，详见<a href="about.html#rating">关于页评分标准</a>。"久未更新"= 超过一年无提交；"链接失效"= 连续两次检查失败，下次更新时会被替换或移除。</p>'''


def changelog_html(log: list, by_id: dict) -> str:
    parts = []
    for entry in log:
        def li(ids, cls):
            out = []
            for x in ids:
                if isinstance(x, dict):  # removed/changed entries keep their own text
                    out.append(f'<li class="{cls}">{e(x.get("title", x.get("id", "")))}'
                               f'{" — " + e(x["reason"]) if x.get("reason") else ""}</li>')
                elif x in by_id:
                    r = by_id[x]
                    out.append(f'<li class="{cls}"><a href="{e(r["url"])}">{e(r["title"])}</a> — {md_links(r["desc"])}</li>')
            return "".join(out)
        stats = entry.get("stats", {})
        stat_txt = " · ".join(f"{k} {v}" for k, v in stats.items())
        body = ""
        if entry.get("added"):
            body += f'<h4>新增 {len(entry["added"])}</h4><ul>{li(entry["added"], "add")}</ul>'
        if entry.get("changed"):
            body += f'<h4>调整 {len(entry["changed"])}</h4><ul>{li(entry["changed"], "chg")}</ul>'
        if entry.get("removed"):
            body += f'<h4>移除 {len(entry["removed"])}</h4><ul>{li(entry["removed"], "del")}</ul>'
        if entry.get("guide_changes"):
            body += "<h4>教程正文</h4><ul>" + "".join(f"<li>{e(x)}</li>" for x in entry["guide_changes"]) + "</ul>"
        parts.append(f'''<article class="log" id="v{e(entry["date"])}">
<header><time>{e(entry["date"])}</time><h3>{e(entry["summary"])}</h3>
{f'<p class="note">{e(stat_txt)}</p>' if stat_txt else ""}</header>
{body}</article>''')
    return "\n".join(parts) or "<p>暂无记录。</p>"


NAV = [("home", "index.html", "首页"), ("path", "path.html", "学习路线"), ("labs", "labs.html", "实验"),
       ("tutorials", "tutorials.html", "专题教程"),
       ("refs", "resources.html", "资料库"),
       ("tools", "tools.html", "工具网站"), ("about", "about.html", "关于"),
       ("changelog", "changelog.html", "更新日志")]

SEARCH_JS = r"""
(function(){
  const q=document.getElementById('q'); if(!q) return;
  const rows=[...document.querySelectorAll('#reftbl tbody tr')];
  const items=rows.filter(r=>!r.classList.contains('cat'));
  const cnt=document.getElementById('count'), empty=document.getElementById('empty');
  let key='all', cat='';
  function ok(r){
    if(cat && r.dataset.c!==cat) return false;
    if(key==='all') return true;
    if(key==='zh') return r.dataset.zh==='1';
    if(key==='new') return r.dataset.new==='1';
    const [k,v]=key.split(':');
    if(k==='sc') return parseInt(r.dataset.sc||0)>=parseInt(v);
    return r.dataset[k]===v;
  }
  function apply(){
    const words=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let n=0;
    items.forEach(r=>{
      const show=ok(r)&&words.every(w=>r.dataset.s.includes(w));
      r.style.display=show?'':'none'; if(show) n++;
    });
    rows.forEach((r,i)=>{ if(!r.classList.contains('cat')) return; let j=i+1,any=false;
      while(j<rows.length&&!rows[j].classList.contains('cat')){ if(rows[j].style.display!=='none') any=true; j++; }
      r.style.display=any?'':'none';
      const k=r.querySelector('.cnt'); if(k){ let m=0; for(let t=i+1;t<rows.length&&!rows[t].classList.contains('cat');t++) if(rows[t].style.display!=='none') m++; k.textContent=m; } });
    cnt.textContent='显示 '+n+' / '+items.length+' 条';
    empty.hidden=n>0;
    const u=new URL(location); q.value?u.searchParams.set('q',q.value):u.searchParams.delete('q');
    history.replaceState(null,'',u);
  }
  document.querySelectorAll('#filters button').forEach(b=>b.addEventListener('click',()=>{
    document.querySelectorAll('#filters button').forEach(x=>x.classList.remove('on'));
    b.classList.add('on'); key=b.dataset.k; apply(); }));
  const cb=[...document.querySelectorAll('#catfilters button')];
  cb.forEach(b=>b.addEventListener('click',()=>{
    const on=b.classList.contains('on'); cb.forEach(x=>x.classList.remove('on'));
    cat=on?'':b.dataset.k.slice(2); if(!on) b.classList.add('on'); apply(); }));
  q.addEventListener('input',apply);
  document.addEventListener('keydown',ev=>{ if(ev.key==='/'&&document.activeElement!==q){ev.preventDefault();q.focus();} });
  const init=new URL(location).searchParams.get('q'); if(init) q.value=init;
  apply();
})();
"""


TOOLS_SEARCH_JS = r"""
(function(){
  const q=document.getElementById('tq'); if(!q) return;
  const cards=[...document.querySelectorAll('.tool-card')];
  const cnt=document.getElementById('tcount'), empty=document.getElementById('tempty');
  function apply(){
    const words=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let n=0;
    cards.forEach(c=>{
      const show=words.every(w=>c.dataset.s.includes(w));
      c.style.display=show?'':'none'; if(show) n++;
    });
    cnt.textContent='显示 '+n+' / '+cards.length+' 个';
    empty.hidden=n>0;
    const u=new URL(location); q.value?u.searchParams.set('q',q.value):u.searchParams.delete('q');
    history.replaceState(null,'',u);
  }
  q.addEventListener('input',apply);
  document.addEventListener('keydown',ev=>{ if(ev.key==='/'&&document.activeElement!==q){ev.preventDefault();q.focus();} });
  const init=new URL(location).searchParams.get('q'); if(init) q.value=init;
  apply();
})();
"""


def tools_table(data: dict, new_ids: set[str]) -> str:
    items = [r for r in data["resources"] if r["category"] == "tools" and r.get("status") != "removed"]
    items.sort(key=lambda r: (-(r.get("score") or 0), -(r.get("stars") or 0)))
    score_key = {9: ("★★★", "顶级"), 8: ("★★☆", "推荐"), 7: ("★☆☆", "收录"), 6: ("☆☆☆", "备选")}
    cards = []
    for r in items:
        isnew = r["id"] in new_ids
        new = ' <span class="badge new">新</span>' if isnew else ""
        score = r.get("score")
        sc_label, sc_text = score_key.get(score, ("", ""))
        sc_html = f'<span class="sc-badge" title="评分 {score}/10">{sc_label} {sc_text}</span>' if sc_label else ""
        extra = "".join(f' · <a href="{e(x["url"])}">{e(x["label"])}</a>' for x in r.get("extra_links", []))
        note = f'<p class="note-sm">{e(r["note"])}</p>' if r.get("note") else ""
        fmt = FORMATS.get(r["format"], r["format"])
        star_txt = stars(r.get("stars"))
        star_html = f'<span class="stat">★ {star_txt}</span>' if star_txt != "—" else ""
        search = " ".join([r["title"], r["desc"], r.get("note", ""), r.get("github") or "",
                           r["lang"], TYPES[r["type"]], fmt]).lower()
        cards.append(
            f'<article class="tool-card" data-s="{e(search)}">'
            f'<header><h3><a href="{e(r["url"])}">{e(r["title"])}</a>{new}</h3>'
            f'<div class="tool-meta">{sc_html}'
            f'<span class="tag">{fmt}</span><span class="tag">{e(r["lang"])}</span>'
            f'{star_html}</div></header>'
            f'<p class="tool-desc">{md_links(r["desc"])}</p>'
            f'<div class="tool-links"><span class="muted">{e(r["url"])}</span>{extra}</div>'
            f'{note}</article>')
    total = len(items)
    return f'''<header class="pagehead">
<h1>工具与辅助网站</h1>
<p class="lead">收录辅助学习和使用 AI Agent 的工具网站：提示词查看器、模板库、生态清单等。每周同步检索更新。</p>
</header>
<div class="toolbar">
  <input id="tq" type="search" placeholder="搜索，例如：prompt、history、模板…" aria-label="搜索工具" autofocus>
  <p class="note" id="tcount" aria-live="polite"></p>
</div>
<div class="tool-grid" id="tool-grid">
{chr(10).join(cards)}
</div>
<p id="tempty" class="empty" hidden>没有匹配的工具。换个关键词。</p>
<p class="note">评分标准同资料库（满分 10，≥ 7 收录）：实用性、来源可信度、维护状态、独特性，详见<a href="about.html#rating">关于页评分标准</a>。</p>'''


def page(title: str, body: str, active: str, updated: str, desc: str = "") -> str:
    css = (CONTENT / "style.css").read_text(encoding="utf-8")
    nav = "".join(f'<a href="{href}"{" class=on" if key == active else ""}>{label}</a>'
                  for key, href, label in NAV)
    desc = desc or "AI Agent 开发深入学习路线与持续更新的资料库：官方教程、社区课程、工程文章、论文与视频。"
    script = f"<script>{SEARCH_JS}</script>" if active == "refs" else (
             f"<script>{TOOLS_SEARCH_JS}</script>" if active == "tools" else "")
    body_class = ' class="wide-page"' if active in ("labs", "path", "refs") else ""
    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="alternate" type="application/rss+xml" title="{e(TITLE)} 更新日志" href="feed.xml">
<script src="theme.js"></script>
<style>{css}</style></head>
<body{body_class}><div class="topbar"><div class="wrap-top"><a class="brand" href="index.html">Agent 开发指南</a>
<nav>{nav}</nav>
<label class="theme-control" hidden>主题 <select id="theme" aria-label="页面主题">
<option value="auto">跟随系统</option><option value="light">亮色</option><option value="dark">暗色</option>
</select></label></div></div>
<div class="wrap">
{body}
<footer>最近更新：{e(updated)} · 每周一自动检索新资料、核对链接、审核后发布 ·
<a href="changelog.html">更新日志</a> · <a href="feed.xml">RSS</a> · <a href="{REPO_URL}">源码与数据</a></footer>
</div>
{script}</body></html>
'''


def feed_xml(log: list, by_id: dict) -> str:
    items = []
    for entry in log[:30]:
        d = dt.datetime.fromisoformat(entry["date"]).replace(hour=9, tzinfo=TZ)
        added = "".join(f"<li><a href='{by_id[x]['url']}'>{e(by_id[x]['title'])}</a> — {e(by_id[x]['desc'])}</li>"
                        for x in entry.get("added", []) if isinstance(x, str) and x in by_id)
        desc = f"<p>{e(entry['summary'])}</p>" + (f"<ul>{added}</ul>" if added else "")
        items.append(f"""<item><title>{e(entry['date'] + ' ' + entry['summary'])}</title>
<link>{SITE_URL}changelog.html#v{entry['date']}</link><guid>{SITE_URL}changelog.html#v{entry['date']}</guid>
<pubDate>{format_datetime(d)}</pubDate><description>{e(desc)}</description></item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{e(TITLE)} · 更新日志</title><link>{SITE_URL}</link>
<description>每周新增的 AI Agent 教程、文档与文章</description><language>zh-CN</language>
{''.join(items)}
</channel></rss>
"""


def build_lab_download() -> None:
    labs = ROOT / "notebooks"
    sources = [labs / "README.md", labs / "requirements.txt", labs / "table_tools.py",
               labs / "event_inbox_lab.py", labs / "mcp_events_probe.py",
               labs / "compaction_lab.py", labs / "mcp_task_handle_lab.py",
               labs / "mcp-task-wire/probe.mjs", labs / "mcp-task-wire/package.json",
               labs / "mcp-task-wire/package-lock.json",
               *labs.glob("*.ipynb"), *labs.glob("fixtures/*.csv"), *labs.glob("fixtures/*.json")]
    with ZipFile(DOCS / "jupyter-labs.zip", "w") as archive:
        for path in sorted(sources):
            data = path.read_bytes()
            if path.suffix in {".ipynb", ".md"}:
                # The standalone download opens course links on the published site.
                data = data.replace(b"](../docs/", f"]({SITE_URL}".encode())
            info = ZipInfo(path.relative_to(ROOT).as_posix())
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)


def lab_link(lab: dict) -> str:
    lab_id = lab["id"]
    return f'<a href="lab-{e(lab_id)}.html">{e(lab_id.split("-")[0])} · {e(lab["title"])}</a>'


def lab_layout(labs: list, body: str, active_id: str | None = None) -> str:
    overview_active = ' class="on" aria-current="page"' if active_id is None else ""
    links = [f'<a href="labs.html"{overview_active}>实验总览</a>']
    for lab in labs:
        lab_id = lab["id"]
        active = ' class="on" aria-current="page"' if lab_id == active_id else ""
        links.append(f'<a href="lab-{e(lab_id)}.html"{active}><b>{e(lab_id.split("-")[0])}</b> {e(lab["title"])}</a>')
    return ('<div class="layout"><nav class="side lab-side" aria-label="实验导航">'
            + "".join(links) + f'</nav><div>{body}</div></div>')


def lab_tasks(assignments: list, link) -> str:
    items = []
    for entry, assignment in assignments:
        optional = '<span class="tag">选做</span>' if assignment["optional"] else ""
        items.append(f'<li>{link(entry)}{optional}<span>{e(assignment["task"])}</span></li>')
    return '<ul class="lab-tasks">' + "".join(items) + '</ul>'


def chapter_labs(assignments: list) -> str:
    if not assignments:
        return ""
    return ('<section class="chapter-labs" id="chapter-labs" aria-labelledby="chapter-labs-title">'
            '<h2 id="chapter-labs-title">本章实验</h2>'
            + lab_tasks(assignments, lab_link) + '</section>')


def lab_phase_tasks(lab: dict, by_phase: dict) -> str:
    def phase_link(phase_id):
        phase = by_phase[phase_id]
        return f'<a href="phase-{phase_id}.html#chapter-labs">{phase["label"]} · {e(phase["title"])}</a>'

    return lab_tasks([(a["id"], a) for a in lab["phases"]], phase_link)


def labs_index(labs: list, by_phase: dict) -> str:
    cards = "".join(
        f'<article class="card lab-card"><h2>{lab_link(lab)}</h2>{lab_phase_tasks(lab, by_phase)}</article>'
        for lab in labs
    )
    return (f'<header class="pagehead"><h1>实验</h1><p class="lead">在网页预览 {len(labs)} 份 Jupyter Notebook，'
            '按章节完成任务。运行代码时，请下载完整实验包并在本地启动 JupyterLab。</p>'
            '<div class="heroactions"><a class="btn" href="jupyter-labs.zip" download>下载完整实验包</a>'
            '<a class="btn ghost" href="#run">本地运行说明</a></div></header>'
            f'<div class="grid lab-grid">{cards}</div>'
            '<section id="run"><h2>在本地启动 JupyterLab</h2>'
            '<p>解压实验包，在包含 notebooks 目录的解压位置打开终端。以下命令以 Python 3.11 为例。</p>'
            '<pre><code>python3.11 -m venv .venv\nsource .venv/bin/activate\n'
            'python -m pip install -r notebooks/requirements.txt\npython -m jupyterlab .</code></pre>'
            '<p>在 JupyterLab 左侧打开 notebooks 目录，选择对应的 .ipynb 文件，'
            '按顺序运行单元格。默认实验可离线完成。配置密钥后可按 Notebook 说明选做真实模型实验。</p></section>')


def lab_preview(lab: dict, notebook: dict, by_phase: dict) -> str:
    cells = []
    for index, cell in enumerate(notebook["cells"]):
        source = "".join(cell["source"])
        if cell["cell_type"] == "markdown":
            if not index and source.startswith("# "):
                _, _, source = source.partition("\n")
            source = source.replace("](../docs/", "](")
            cells.append(f'<div class="notebook-markdown">{e(source.strip())}</div>')
        elif cell["cell_type"] == "code":
            cells.append(f'<pre aria-label="Python 代码"><code class="language-python">{e(source)}</code></pre>')
    return (f'<p class="crumb">实验 {e(lab["id"].split("-")[0])}</p>'
            f'<header class="pagehead"><h1>{e(lab["title"])}</h1></header>'
            f'<section class="chapter-labs" aria-label="关联章节">{lab_phase_tasks(lab, by_phase)}</section>'
            '<article class="notebook" aria-label="Notebook 单元格">' + "".join(cells) + '</article>'
            '<script defer src="vendor/markdown-it.min.js"></script>'
            '<script defer src="vendor/prism.min.js" data-manual></script>'
            '<script defer src="notebook.js"></script>')


def main() -> int:
    data = load("resources.json")
    log = load("changelog.json", [])
    log.sort(key=lambda x: x["date"], reverse=True)
    errs = validate(data, log)
    if errs:
        print("数据校验失败：\n" + "\n".join(f"  - {x}" for x in errs), file=sys.stderr)
        return 1
    by_id = {r["id"]: r for r in data["resources"]}
    updated = log[0]["date"] if log else today()
    # "new" = added in the latest 2 changelog entries, excluding the initial import
    new_ids = {x for entry in log[:2] if not entry.get("initial") for x in entry.get("added", []) if isinstance(x, str)}

    phases = json.loads((CONTENT / "phases.json").read_text(encoding="utf-8"))
    rd = lambda n: (CONTENT / n).read_text(encoding="utf-8")  # noqa: E731
    tutorials = json.loads(rd("tutorials.json"))
    tutorial_sources = {path.name: path for path in (ROOT / "documents").glob("*.html") if path.is_file()}
    tutorial_downloads = {
        path.name: path for path in (ROOT / "documents").glob("*.zip") if path.is_file()
    }
    for tutorial in tutorials:
        download = tutorial.get("download")
        if download and download not in tutorial_downloads:
            print(f"专题实验包不存在：documents/{download}", file=sys.stderr)
            return 1
        if tutorial["file"] not in tutorial_sources:
            print(f'专题教程源文件不存在：documents/{tutorial["file"]}', file=sys.stderr)
            return 1
    labs = json.loads(rd("labs.json"))
    phases_by_id = {p["id"]: p for p in phases}
    lab_ids = [lab["id"] for lab in labs]
    notebook_paths = {p.stem: p for p in (ROOT / "notebooks").glob("*.ipynb")}
    if len(lab_ids) != len(set(lab_ids)) or set(lab_ids) != notebook_paths.keys():
        print("实验目录中的 ID 必须与 Notebook 文件一一对应。", file=sys.stderr)
        return 1
    labs_by_phase = {p["id"]: [] for p in phases}
    previews = {}
    for lab in labs:
        assignments = lab["phases"]
        assigned_ids = {a["id"] for a in assignments}
        if not assigned_ids or len(assigned_ids) != len(assignments) or assigned_ids - phases_by_id.keys():
            print(f'实验 {lab["id"]} 必须关联有效且不重复的章节。', file=sys.stderr)
            return 1
        for assignment in assignments:
            labs_by_phase[assignment["id"]].append((lab, assignment))
        notebook = json.loads(notebook_paths[lab["id"]].read_text(encoding="utf-8"))
        previews[lab["id"]] = lab_preview(lab, notebook, phases_by_id)

    def phase_cards(detail: bool) -> str:
        out = []
        for p in phases:
            extra = (f'<p class="goal">产出：{p["goal"]}</p>' if detail else "")
            out.append(f'<a class="pcard" href="phase-{p["id"]}.html"><span class="pno">{p["label"]}'
                       f'<small>{p["weeks"]}</small></span><span><b>{e(p["title"])}</b>'
                       f'<span class="ps">{e(p["summary"])}</span>{extra}</span></a>')
        return '<div class="pgrid">' + "".join(out) + "</div>"

    def write(name: str, title: str, body: str, active: str, desc: str = "") -> None:
        (DOCS / name).write_text(page(title, body, active, updated, desc), encoding="utf-8")

    latest = ""
    if log:
        l0 = log[0]
        latest = (f'<p class="latest">最近一次更新 <a href="changelog.html#v{e(l0["date"])}">{e(l0["date"])}</a>：'
                  f'{e(l0["summary"])}</p>')
    header = rd("header.html").replace("<!-- LATEST -->", latest)

    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir()
    total = sum(1 for r in data["resources"] if r.get("status") != "removed")
    home = (header + rd("home.html")
            + '<section id="roadmap"><h2>学习路线一览 <small>9 个阶段，点进去看每周要读什么、做什么</small></h2>'
            + phase_cards(False) + '<p><a href="path.html">查看完整路线 →</a></p></section>'
            + f'<section class="cta"><h2>资料库</h2><p>{total} 条精选教程、文章、论文与视频，支持搜索与筛选。'
              '<a href="resources.html">打开资料库 →</a></p></section>')
    write("index.html", f"{TITLE}：学习路线与资料库", home, "home")

    if tutorials:
        (DOCS / "documents").mkdir()
    tutorial_cards = []
    for tutorial in tutorials:
        filename = tutorial["file"]
        shutil.copyfile(tutorial_sources[filename], DOCS / "documents" / filename)
        download = tutorial.get("download")
        download_link = ""
        if download:
            shutil.copyfile(tutorial_downloads[download], DOCS / "documents" / download)
            download_link = f'<p><a href="documents/{e(download)}" download>下载实验包（ZIP）</a></p>'
        tutorial_cards.append(
            f'<article class="card"><h2><a href="documents/{e(filename)}">{e(tutorial["title"])}</a></h2>'
            f'<p>{e(tutorial["summary"])}</p>{download_link}</article>'
        )
    tutorial_intro = "按学习需求生成的独立教程，集中收在这里，方便回看。"
    write("tutorials.html", f"专题教程 · {TITLE}",
          f'<header class="pagehead"><h1>专题教程</h1><p class="lead">{tutorial_intro}</p></header>'
          + '<div class="grid">' + "".join(tutorial_cards) + "</div>", "tutorials", tutorial_intro)

    path_p0 = phases[0]
    path_p1 = phases[1]
    path_side = (
        f'<a href="path.html" class="on"><b>{e(path_p0["label"])}</b> {e(path_p0["title"])}</a>'
        + "".join(f'<a href="phase-{q["id"]}.html"><b>{q["label"]}</b> {e(q["title"])}</a>'
                  for q in phases[1:]))
    path_pn = ('<nav class="pn">'
               + '<a href="index.html">← 首页</a>'
               + f'<a href="phase-{path_p1["id"]}.html">{path_p1["label"]} {e(path_p1["title"])} →</a>'
               + '</nav>')
    p0_content = rd("phases/" + path_p0["id"] + ".html")
    path_body = (f'<div class="layout"><aside class="side">'
                 f'{path_side}</aside>'
                 f'<article class="phasepage"><p class="crumb">{path_p0["label"]} · {path_p0["weeks"]}</p>'
                 f'<h1>{e(path_p0["title"])}</h1><p class="lead">{e(path_p0["summary"])}</p>'
                 f'{chapter_labs(labs_by_phase[path_p0["id"]])}'
                 f'<h2>要读什么</h2>{p0_content}'
                 f'<div class="goal big">✔ 学完应做出：{path_p0["goal"]}</div>{path_pn}</article></div>')
    write("path.html", f"学习路线 · {TITLE}", path_body, "path")

    for i, p in enumerate(phases):
        prev_ = phases[i - 1] if i else None
        next_ = phases[i + 1] if i + 1 < len(phases) else None
        side = "".join(f'<a href="phase-{q["id"]}.html"{" class=on" if q is p else ""}>'
                       f'<b>{q["label"]}</b> {e(q["title"])}</a>' for q in phases)
        pn = ('<nav class="pn">'
              + (f'<a href="phase-{prev_["id"]}.html">← {prev_["label"]} {e(prev_["title"])}</a>' if prev_
                 else '<a href="index.html">← 首页</a>')
              + (f'<a href="phase-{next_["id"]}.html">{next_["label"]} {e(next_["title"])} →</a>' if next_
                 else '<a href="about.html">关于 →</a>') + '</nav>')
        body = (f'<div class="layout"><aside class="side">{side}</aside>'
                f'<article class="phasepage"><p class="crumb">{p["label"]} · {p["weeks"]}</p>'
                f'<h1>{e(p["title"])}</h1><p class="lead">{e(p["summary"])}</p>'
                f'{chapter_labs(labs_by_phase[p["id"]])}'
                f'<h2>要读什么</h2>{rd(f"phases/{p["id"]}.html")}'
                f'<div class="goal big">✔ 学完应做出：{p["goal"]}</div>{pn}</article></div>')
        write(f"phase-{p['id']}.html", f"{p['label']} {p['title']} · {TITLE}", body, "path", p["summary"])

    write("labs.html", f"实验 · {TITLE}", lab_layout(labs, labs_index(labs, phases_by_id)), "labs",
          "按章节查看 Jupyter 实验任务、验收要求和 Notebook 预览。")
    for lab in labs:
        write(f'lab-{lab["id"]}.html', f'{lab["title"]} · 实验 · {TITLE}',
              lab_layout(labs, previews[lab["id"]], lab["id"]), "labs", "Jupyter Notebook 网页预览与章节任务。")
    shutil.copytree(CONTENT / "vendor", DOCS / "vendor")
    shutil.copyfile(CONTENT / "notebook.js", DOCS / "notebook.js")
    shutil.copyfile(CONTENT / "theme.js", DOCS / "theme.js")

    write("resources.html", f"资料库 · {TITLE}", resource_table(data, new_ids), "refs",
          f"{total} 条 AI Agent 教程、文档、文章、论文与视频，可搜索与筛选。")
    write("tools.html", f"工具网站 · {TITLE}", tools_table(data, new_ids), "tools",
          "辅助学习和使用 AI Agent 的工具网站：提示词查看器、模板库、生态清单等。")
    write("about.html", f"关于 · {TITLE}",
          '<header class="pagehead"><h1>关于</h1><p class="lead">毕业项目建议、学习建议，以及资料库与工具网站的评分标准。</p></header>'
          + rd("about.html"), "about")
    log_body = (f'<header class="pagehead"><h1>更新日志</h1><p class="lead">每周一自动检索 GitHub、官方博客、技术社区、arXiv，'
                f'经质量审核后收录。也可以 <a href="feed.xml">订阅 RSS</a>。</p></header>'
                + changelog_html(log, by_id))
    write("changelog.html", f"更新日志 · {TITLE}", log_body, "changelog")
    (DOCS / "feed.xml").write_text(feed_xml(log, by_id), encoding="utf-8")
    pub = [{k: v for k, v in r.items() if k not in ("fail_count",)} for r in data["resources"]]
    (DOCS / "resources.json").write_text(json.dumps({"updated": updated, "categories": data["categories"],
                                                     "resources": pub}, ensure_ascii=False, indent=1), encoding="utf-8")
    (DOCS / ".nojekyll").write_text("")
    build_lab_download()
    print(f"built docs/: {len(data['resources'])} resources, {len(log)} changelog entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Turn full briefing markdown files into static public pages.

Usage:
  python3 tools/build_pages.py path/to/briefings/            # every YYYY-MM-DD.md in the folder
  python3 tools/build_pages.py path/to/briefings/2026-12-11.md

Writes b/YYYY-MM-DD.html and b/index.html (archive). Pages are plain HTML with
inline CSS and no external scripts or fonts, so they load anywhere GitHub Pages does.

Privacy: drops sections about the user's tasks and comment Q&A, and any line
that links to claude.ai (private docs). Sections that mix tasks with the
self-check or glossary keep everything except the task lines.
"""
import html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "b")
PRIVATE_HEAD = re.compile(r"任务|评论问答|Try it|PRD|作业")
KEEP_HEAD = re.compile(r"自测|术语|Glossary|面试题|测验|Quiz")
PRIVATE_LINE = re.compile(r"claude\.ai|选中文字|@\w|本周任务|今日任务|动手任务|深度任务|周任务|PRD 作业|作业：|Mac ?(仍|还|离线|未)")
WD = "一二三四五六日"


def clean(md):
    out, drop = [], 0  # drop = heading level that started a private section, 0 = keep
    for line in md.splitlines():
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            lvl, head = len(m.group(1)), m.group(2)
            if drop and lvl > drop:
                continue
            drop = 0
            if PRIVATE_HEAD.search(head):
                if KEEP_HEAD.search(head):
                    head = re.sub(r"\s*[+＋]?\s*(下周|本周)任务(提醒|预告)?\s*[+＋]?\s*", " ", head).strip(" +")
                    line = m.group(1) + " " + head
                else:
                    drop = lvl
                    continue
        if drop:
            continue
        if PRIVATE_LINE.search(line) and not line.startswith("#"):
            continue
        out.append(line)
    return "\n".join(out)


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
    s = re.sub(r"(?<![\"'>])(https?://[^\s<）)，。；]+)", r'<a href="\1" rel="noopener">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*\s][^*]*)\*(?!\*)", r"<em>\1</em>", s)
    return s


def render(md):
    lines, h, i = md.splitlines(), [], 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            n = len(m.group(1)); h.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                t = "<tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr>"
                t += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
                h.append(f'<div class="tw"><table>{t}</table></div>')
            continue
        if ln.startswith(">"):
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i].lstrip("> ")); i += 1
            h.append("<blockquote>" + "<br>".join(inline(x) for x in q) + "</blockquote>"); continue
        if re.match(r"^\s*([-*]|\d+[.)、])\s+", ln):
            ordered = bool(re.match(r"^\s*\d", ln)); items = []
            while i < len(lines) and (re.match(r"^\s*([-*]|\d+[.)、])\s+", lines[i]) or (lines[i].startswith("  ") and lines[i].strip())):
                if re.match(r"^\s*([-*]|\d+[.)、])\s+", lines[i]):
                    items.append(re.sub(r"^\s*([-*]|\d+[.)、])\s+", "", lines[i]))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            tag = "ol" if ordered else "ul"
            h.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        p = [ln]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||>|\s*([-*]|\d+[.)、])\s)", lines[i]):
            p.append(lines[i]); i += 1
        h.append("<p>" + "<br>".join(inline(x) for x in p) + "</p>")
    return "\n".join(h)


CSS = """:root{--bg:#fbf8f2;--ink:#2b2a27;--ink2:#6b675f;--line:#e4ddcf;--acc:#b5532f}
@media (prefers-color-scheme:dark){:root{--bg:#1d1c1a;--ink:#ece7dd;--ink2:#a9a296;--line:#3a3833;--acc:#e48a63}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.75 -apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC",sans-serif}
main{max-width:760px;margin:0 auto;padding:24px 16px 64px}nav{font-size:14px;color:var(--ink2);display:flex;gap:16px;flex-wrap:wrap;margin-bottom:8px}
a{color:var(--acc);word-break:break-word}h1{font-size:28px;line-height:1.3;margin:8px 0 4px}h2{font-size:21px;margin:36px 0 8px;padding-top:16px;border-top:1px solid var(--line)}
h3{font-size:18px;margin:24px 0 6px}h4{font-size:16px;margin:16px 0 4px}.sub{color:var(--ink2);font-size:14px;margin:0 0 16px}
blockquote{margin:12px 0;padding:8px 14px;border-left:3px solid var(--acc);color:var(--ink2)}code{font-size:.9em;background:var(--line);padding:1px 4px;border-radius:4px}
.tw{overflow-x:auto}table{border-collapse:collapse;font-size:15px;margin:12px 0;min-width:100%}th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
ul.arch{list-style:none;padding:0}ul.arch li{padding:10px 0;border-bottom:1px solid var(--line)}ul.arch small{color:var(--ink2);margin-left:8px}"""


def page(title, body, nav):
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head><body><main>{nav}{body}</main></body></html>
"""


def weekday(d):
    import datetime
    return "周" + WD[datetime.date.fromisoformat(d).weekday()]


def build(paths):
    os.makedirs(OUT, exist_ok=True)
    for p in paths:
        d = os.path.basename(p)[:-3]
        md = clean(open(p, encoding="utf8").read())
        md = re.sub(r"^# .*\n", "", md, count=1)
        nav = '<nav><a href="../">← 日日是好日</a><a href="./">全部简报</a></nav>'
        body = f"<h1>每日简报 {d}</h1><p class='sub'>{weekday(d)} · 由 Claude 整理（Anthropic 的 AI）</p>" + render(md)
        with open(os.path.join(OUT, d + ".html"), "w", encoding="utf8") as f:
            f.write(page(f"每日简报 {d}", body, nav))
        print("page", d)
    days = sorted((f[:-5] for f in os.listdir(OUT) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.html", f)), reverse=True)
    items = "".join(f'<li><a href="{d}.html">每日简报 {d}</a><small>{weekday(d)}</small></li>' for d in days)
    nav = '<nav><a href="../">← 日日是好日</a></nav>'
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf8") as f:
        f.write(page("全部简报", f"<h1>全部简报</h1><p class='sub'>共 {len(days)} 期</p><ul class='arch'>{items}</ul>", nav))


if __name__ == "__main__":
    a = sys.argv[1]
    if os.path.isdir(a):
        build(sorted(os.path.join(a, f) for f in os.listdir(a) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", f)))
    else:
        build(sys.argv[1:])

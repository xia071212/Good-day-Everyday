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
import datetime, html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "b")
PRIVATE_HEAD = re.compile(r"任务|评论问答|Try it|PRD|作业")
KEEP_HEAD = re.compile(r"自测|术语|Glossary|面试题|测验|Quiz")
PRIVATE_LINE = re.compile(r"claude\.ai|选中文字|@\w|本周任务|今日任务|动手任务|深度任务|周任务|PRD 作业|作业：|Mac ?(仍|还|离线|未)")
WD = "一二三四五六日"
MON = ["January","February","March","April","May","June","July","August","September","October","November","December"]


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


CSS = """:root{--paper:#fbf8f2;--sheet:#fffdf9;--ink:#33302b;--ink2:#857e73;--ink3:#bcb4a7;--hair:#e9e2d6;--accent:#c0503f;--wash:#f4ecdc;
--ai:#7f9c6e;--handson:#6f97b3;--macro:#5f6c9c;--product:#c48a5c;--quiz:#c0503f;--words:#a8789a;
--display:"Marcellus","Optima","Candara",serif;--serif:"Noto Serif SC","Songti SC","STSong","SimSun",serif;
--sans:"PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei",system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--paper:#1e1d1b;--sheet:#262420;--ink:#ece6dc;--ink2:#a69f94;--ink3:#6c675f;--hair:#39352f;--accent:#e07e6c;--wash:#2e2a24;
--ai:#a2bc92;--handson:#93b6cf;--macro:#9ea8d4;--product:#dcaa82;--quiz:#e07e6c;--words:#cfa3c2;color-scheme:dark}}
*{box-sizing:border-box}html,body{margin:0;background:var(--paper);color:var(--ink)}
body{font-family:var(--sans);font-size:15.5px;line-height:1.85;letter-spacing:.02em;-webkit-font-smoothing:antialiased}
.wrap{max-width:820px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-left,0px))}
.bar{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:20px 0 16px;flex-wrap:wrap}
.logo{color:var(--ink);text-decoration:none;border:0;display:flex;align-items:baseline;gap:10px}
.logo b{font-family:var(--serif);font-weight:500;font-size:17px;letter-spacing:.22em}.logo i{font-family:var(--display);font-style:normal;font-size:12.5px;color:var(--ink2);letter-spacing:.12em}
.navp{display:flex;gap:2px;background:var(--sheet);border:1px solid var(--hair);border-radius:99px;padding:4px}
.navp a{color:var(--ink2);text-decoration:none;border:0;font-size:13px;letter-spacing:.14em;padding:4px 14px;border-radius:99px}.navp a:hover{color:var(--ink);background:var(--wash)}
.cover{position:relative;border-radius:26px;overflow:hidden;aspect-ratio:1897/560;background:#dfe3ea}
.cover img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center 60%;display:block}
.cover .t{position:absolute;left:0;right:0;top:18%;text-align:center;font-family:var(--display);font-size:clamp(30px,7vw,64px);line-height:1;letter-spacing:.08em;color:#fffaf0;text-shadow:0 1px 18px rgba(30,30,60,.25)}
.cover .s{position:absolute;left:50%;transform:translateX(-50%);top:calc(18% + clamp(40px,8.4vw,78px));white-space:nowrap;font-family:var(--display);font-size:12px;letter-spacing:.32em;color:#fffaf0;opacity:.95}
.head{position:relative;margin:-44px 20px 34px;background:var(--sheet);border-radius:22px;padding:24px 28px 20px;box-shadow:0 18px 40px -28px rgba(60,45,20,.45)}
.head h1{margin:6px 0 4px;font-family:var(--serif);font-weight:500;font-size:clamp(24px,5vw,30px);letter-spacing:.08em;line-height:1.4}
.head .meta{color:var(--ink2);font-size:13px;letter-spacing:.08em}
.toc{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.pill{display:inline-block;font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;border:1px solid currentColor;border-radius:99px;padding:0 10px;line-height:1.9;white-space:nowrap;text-decoration:none}
.toc a.pill{color:var(--c);font-size:12px;letter-spacing:.08em;text-transform:none;padding:1px 12px}.toc a.pill:hover{background:var(--wash)}
.sec{--c:var(--ink2);background:var(--sheet);border:1px solid var(--hair);border-radius:22px;padding:24px 28px 18px;margin:0 0 22px;scroll-margin-top:16px}
.sec>.kick{color:var(--c)}
.sec h2{margin:8px 0 14px;padding-bottom:12px;border-bottom:1px solid var(--hair);font-family:var(--serif);font-weight:500;font-size:21px;line-height:1.5;letter-spacing:.08em;color:var(--ink)}
.sec h2::before{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--c);margin-right:10px;vertical-align:3px}
.sec h3{margin:26px 0 8px;font-family:var(--serif);font-weight:500;font-size:18px;line-height:1.55;letter-spacing:.04em;color:var(--c)}
.sec h4{margin:18px 0 6px;font-size:15.5px;color:var(--ink)}
.sec p{margin:0 0 12px}.sec strong{color:var(--ink);font-weight:600;background:linear-gradient(transparent 62%,color-mix(in srgb,var(--c) 22%,transparent) 0)}
.sec ul,.sec ol{margin:0 0 14px;padding-left:1.4em}.sec li{margin:4px 0}.sec li::marker{color:var(--c)}
a{color:var(--c,var(--accent));text-decoration:none;border-bottom:1px solid color-mix(in srgb,var(--c,var(--accent)) 40%,transparent);word-break:break-word}a:hover{border-bottom-color:currentColor}
blockquote{margin:14px 0;padding:10px 16px;background:var(--wash);border-radius:14px;color:var(--ink)}
code{font-size:.88em;background:var(--wash);padding:1px 6px;border-radius:6px}
.tw{overflow-x:auto;margin:12px 0 16px;border:1px solid var(--hair);border-radius:14px}
table{border-collapse:collapse;font-size:14px;width:100%}th{background:var(--wash);font-weight:600;color:var(--ink)}
th,td{padding:8px 12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--hair)}tr:last-child td{border-bottom:0}
.src{font-size:13px;color:var(--ink2)}
.foot{border-top:1px solid var(--hair);margin-top:36px;padding:20px 0 44px;font-size:12px;color:var(--ink2);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
.foot a{color:var(--ink2);border-color:var(--ink3)}
.arch{list-style:none;margin:0;padding:0}.arch li{display:flex;align-items:baseline;gap:14px;padding:14px 0;border-bottom:1px dashed var(--hair)}
.arch .d{font-family:var(--display);font-size:20px;min-width:62px;color:var(--ink)}.arch .d small{display:block;font-family:var(--sans);font-size:11px;color:var(--ink2);letter-spacing:.14em}
.arch a{color:var(--ink);border:0;font-family:var(--serif);font-size:16px}.arch a:hover{color:var(--accent)}.arch .h{color:var(--ink2);font-size:13px;display:block;line-height:1.6}
@media (max-width:600px){body{font-size:15px}.cover{aspect-ratio:16/8}.head{margin:-30px 10px 24px;padding:18px 18px 16px}.sec{padding:18px 16px 12px;border-radius:18px}.sec h2{font-size:19px}}"""

SECTIONS = [  # (pattern in h2, css color var, English kicker)
    (r"速览|今日要点|Highlights", "--accent", "Today"),
    (r"宏观|Macro|政策", "--macro", "Macro & Policy"),
    (r"实战|GitHub|Hands-on|开源", "--handson", "Hands-on"),
    (r"AI 前沿|AI前沿|前沿|AI / 科技|Frontier", "--ai", "AI Frontier"),
    (r"产品|Product", "--product", "Product Sense"),
    (r"面试|自测|测验|Quiz|Self-check", "--quiz", "Interview & Quiz"),
    (r"术语|Glossary|Terms", "--words", "Glossary"),
    (r"回顾|Review", "--accent", "Week in Review"),
    (r"跟进|接下来|预告|看点|Follow", "--ink2", "What's Next"),
    (r"资料", "--product", "Your Notes"),
]


def sectionize(body_html):
    parts = re.split(r"(?=<h2>)", body_html)
    out, toc = [], []
    for i, part in enumerate(parts):
        m = re.match(r"<h2>(.*?)</h2>", part, re.S)
        if not m:
            if part.strip():
                out.append(f'<section class="sec">{part}</section>')
            continue
        title = re.sub(r"<[^>]+>", "", m.group(1))
        var, kick = "--ink2", "Section"
        for pat, v, k in SECTIONS:
            if re.search(pat, title):
                var, kick = v, k
                break
        sid = f"s{i}"
        short = re.split(r"[：:（(]", title)[0].strip() or title
        toc.append(f'<a class="pill" href="#{sid}" style="--c:var({var})">{html.escape(short)}</a>')
        out.append(f'<section class="sec" id="{sid}" style="--c:var({var})"><span class="pill kick">{kick}</span>{part}</section>')
    return "\n".join(out), "".join(toc)


def page(title, cover_t, cover_s, head, body):
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{html.escape(title)}</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='12' fill='%23c0503f'/%3E%3C/svg%3E">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Marcellus&family=Noto+Serif+SC:wght@400;500&display=swap" media="print" onload="this.media='all'">
<style>{CSS}</style></head><body><div class="wrap">
<header class="bar"><a class="logo" href="../"><b>日日是好日</b><i>EVERY DAY A GOOD DAY</i></a><nav class="navp"><a href="../">首页</a><a href="./">全部简报</a></nav></header>
<div class="cover"><img src="../img/study.jpg" alt=""><div class="t">{cover_t}</div><div class="s">{cover_s}</div></div>
<div class="head">{head}</div>
{body}
<footer class="foot"><span>日日是好日 · EVERY DAY A GOOD DAY</span><span>由 Claude 整理（Anthropic 的 AI）</span></footer>
</div></body></html>
"""


def weekday(d):
    return "周" + WD[datetime.date.fromisoformat(d).weekday()]


def build(paths):
    os.makedirs(OUT, exist_ok=True)
    for p in paths:
        d = os.path.basename(p)[:-3]
        md = clean(open(p, encoding="utf8").read())
        md = re.sub(r"^# .*\n", "", md, count=1)
        body, toc = sectionize(render(md))
        dt = datetime.date.fromisoformat(d)
        head = (f'<span class="pill" style="color:var(--accent)">Daily Briefing</span>'
                f'<h1>每日简报 · {dt.month} 月 {dt.day} 日</h1><div class="meta">{d} · {weekday(d)}</div>'
                f'<nav class="toc">{toc}</nav>')
        cover_s = f"{dt.day} · {['MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY','SUNDAY'][dt.weekday()]} · BRIEFING"
        with open(os.path.join(OUT, d + ".html"), "w", encoding="utf8") as f:
            f.write(page(f"每日简报 {d}", MON[dt.month - 1], cover_s, head, body))
        print("page", d)
    days = sorted((f[:-5] for f in os.listdir(OUT) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.html", f)), reverse=True)
    items = []
    try:
        import json
        heads = {r["date"]: r for r in json.load(open(os.path.join(ROOT, "data", "briefings.json"), encoding="utf8"))}
    except Exception:
        heads = {}
    for d in days:
        hs = heads.get(d, {}).get("headlines") or []
        lead = "；".join(h.get("t", "") for h in hs[:2] if h.get("t"))
        dt = datetime.date.fromisoformat(d)
        items.append(f'<li><div class="d">{dt.month}/{dt.day}<small>{weekday(d)}</small></div><div><a href="{d}.html">每日简报 {d}</a>'
                     + (f'<span class="h">{html.escape(lead)}</span>' if lead else "") + "</div></li>")
    head = f'<span class="pill" style="color:var(--accent)">Archive</span><h1>全部简报</h1><div class="meta">共 {len(days)} 期 · 点任一天读全文</div>'
    body = f'<section class="sec" style="--c:var(--accent)"><ul class="arch">{"".join(items)}</ul></section>'
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf8") as f:
        f.write(page("全部简报", "Briefings", "EVERY DAY A GOOD DAY", head, body))


if __name__ == "__main__":
    a = sys.argv[1]
    if os.path.isdir(a):
        build(sorted(os.path.join(a, f) for f in os.listdir(a) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", f)))
    else:
        build(sys.argv[1:])

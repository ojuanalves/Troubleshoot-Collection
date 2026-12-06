#!/usr/bin/env python3
"""Builds the static FortiOS CLI field guide (GitHub Pages ready)."""
import html, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(__file__))
from content import CATEGORIES, GROUPS, LEVELS, STOP_DEBUG, I

HERE = os.path.dirname(os.path.abspath(__file__))
ICON_SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "icons")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "docs")
SITE_NAME = "FortiOS CLI Field Guide"
VERSION = "FortiOS 7.2 – 7.6"
LEVEL_KEYS = ["none", "low", "medium", "high", "outage"]

esc = lambda s: html.escape(s, quote=True)

def slugify(s):
    s = re.sub(r"[`*()\"']", "", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

# ------------------------------------------------------------------ inline markdown
def md(text):
    codes = []
    def keep(m):
        codes.append(m.group(1)); return f"\x00{len(codes)-1}\x00"
    t = re.sub(r"`([^`]+)`", keep, text)
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    def put(m):
        code = codes[int(m.group(1))]
        return f'<code class="ic" data-copy="{esc(code)}" title="Click to copy">{hl_inline(code)}</code>'
    return re.sub(r"\x00(\d+)\x00", put, t)

def hl_inline(code):
    e = esc(code)
    return re.sub(r"(&lt;[^&\s]+?&gt;)", r'<span class="ph">\1</span>', e)

# ------------------------------------------------------------------ CLI highlighter
VERBS = {"diagnose", "get", "execute", "show", "config", "set", "unset", "edit", "next", "end",
         "move", "sudo", "fnsysctl", "append", "delete", "select"}
TOK = re.compile(r'"[^"]*"|\[<[^>]+>\]|<[^>]+>|\s+|\|[^\s]*|[^\s"]+')

def hl_line(line, lang):
    if lang != "FortiOS CLI":
        return hl_inline(line)
    s = line.strip()
    if s.startswith("#"):
        return f'<span class="cm">{esc(line)}</span>'
    out, first, after_pipe = [], True, False
    for m in TOK.finditer(line):
        t = m.group(0)
        if t.isspace():
            out.append(t); continue
        if t.startswith('"'):
            out.append(f'<span class="str">{hl_inline(t)}</span>')
        elif t.startswith("[<"):
            out.append(f'<span class="opt">[<span class="ph">{esc(t[1:-1])}</span>]</span>')
        elif t.startswith("<"):
            out.append(f'<span class="ph">{esc(t)}</span>')
        elif t == "|":
            out.append('<span class="pipe">|</span>'); after_pipe = True; first = False; continue
        elif first and t in VERBS:
            out.append(f'<span class="kw">{esc(t)}</span>')
        elif after_pipe and t == "grep":
            out.append(f'<span class="kw2">{esc(t)}</span>')
        elif t.startswith("-") and not re.fullmatch(r"-\d+", t):
            out.append(f'<span class="flag">{esc(t)}</span>')
        elif re.fullmatch(r"-?\d+", t):
            out.append(f'<span class="num">{esc(t)}</span>')
        else:
            out.append(esc(t))
        first = False
        after_pipe = False if t != "grep" else after_pipe
    return "".join(out)

def hl(code, lang="FortiOS CLI"):
    return "\n".join(hl_line(l, lang) for l in code.split("\n"))

# ------------------------------------------------------------------ components
def impact(lv, big=False):
    bars = "".join(f'<i class="{"on" if i <= lv else ""}"></i>' for i in range(5))
    name = LEVELS[lv][0]
    return (f'<span class="impact lv{lv}{" big" if big else ""}" title="Impact: {name}. {esc(LEVELS[lv][1].replace("`", ""))}">'
            f'<span class="bars">{bars}</span><span class="lbl">{name}</span></span>')

KIND_LABEL = {"note": "Note", "warning": "Warning", "caution": "Caution", "important": "Important"}
KIND_ICON = {
    "note": '<svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 9v5M10 6.2v.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    "important": '<svg viewBox="0 0 20 20"><rect x="2" y="2" width="16" height="16" rx="4" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 6v5M10 13.8v.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    "warning": '<svg viewBox="0 0 20 20"><path d="M10 2.5 18 17H2z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M10 8v4.2M10 14.6v.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    "caution": '<svg viewBox="0 0 20 20"><path d="M6.5 2h7L18 6.5v7L13.5 18h-7L2 13.5v-7z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M10 6v5M10 13.8v.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
}

def callout(kind, text):
    return (f'<div class="callout {kind}"><span class="co-ic">{KIND_ICON[kind]}</span>'
            f'<div><span class="co-title">{KIND_LABEL[kind]}</span><p>{md(text)}</p></div></div>')

COPY_SVG = '<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="2.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M13 4.5V4a1.5 1.5 0 0 0-1.5-1.5h-7A1.5 1.5 0 0 0 3 4v7a1.5 1.5 0 0 0 1.5 1.5H5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>'

def codeblock(code, lang="FortiOS CLI", extra_attr=""):
    n = code.count("\n") + 1
    return (f'<div class="code"{extra_attr}><div class="code-bar"><span class="code-lang">{esc(lang)}</span>'
            f'<span class="code-lines">{n} line{"s" if n > 1 else ""}</span>'
            f'<button class="copy" type="button" aria-label="Copy command">{COPY_SVG}<span>Copy</span></button></div>'
            f'<pre><code>{hl(code, lang)}</code></pre></div>')

def example(ex, lang):
    if not ex:
        return ""
    body = []
    for part in ex:
        if isinstance(part, tuple):
            body.append(codeblock(part[1], lang))
        else:
            body.append(f"<p>{md(part)}</p>")
    return (f'<details class="example" open><summary><span class="chev"></span>Example</summary>'
            f'<div class="ex-body">{"".join(body)}</div></details>')

def seg(key, options, default):
    btns = "".join(f'<button type="button" data-v="{v}" class="{"on" if v == default else ""}">{l}</button>' for v, l in options)
    return f'<div class="seg" data-k="{key}" data-default="{default}" role="radiogroup">{btns}</div>'

def field(key, label, ph, val="", w="", typ="text", hint=""):
    return (f'<label class="field {w}"><span>{label}{f"<em>{hint}</em>" if hint else ""}</span>'
            f'<input data-k="{key}" type="{typ}" placeholder="{esc(ph)}" value="{esc(val)}" spellcheck="false" autocomplete="off"></label>')

def builder(kind):
    if kind == "iprope":
        return ('<div class="builder" data-builder="iprope"><div class="b-grid">'
                + field("src", "Source IP", "10.210.14.139")
                + field("sport", "Source port", "0", "0", "narrow")
                + field("dst", "Destination IP", "57.144.179.32")
                + field("dport", "Destination port", "443", "", "narrow")
                + field("intf", "Source interface", "port3", hint="entry point")
                + '<div class="field wide"><span>Protocol</span>'
                + seg("proto", [("1", "ICMP <b>1</b>"), ("6", "TCP <b>6</b>"), ("17", "UDP <b>17</b>"), ("47", "GRE <b>47</b>"), ("50", "ESP <b>50</b>")], "6")
                + '</div></div><button type="button" class="b-reset">Reset fields</button></div>')
    if kind == "flow":
        return ('<div class="builder" data-builder="flow"><div class="b-grid">'
                + field("saddr", "Source IP", "10.210.14.139")
                + field("daddr", "Destination IP", "57.144.179.32")
                + field("sport", "Source port", "any", "", "narrow")
                + field("dport", "Destination port", "443", "", "narrow")
                + field("vd", "VDOM name", "root", hint="optional")
                + '<label class="field narrow"><span>Packets to trace</span><input data-k="count" type="number" min="1" value="9999"></label>'
                + '<div class="field wide"><span>Protocol</span>'
                + seg("proto", [("", "Any"), ("1", "ICMP <b>1</b>"), ("6", "TCP <b>6</b>"), ("17", "UDP <b>17</b>")], "")
                + '</div><div class="field wide"><span>Show</span><div class="toggles">'
                + '<label class="tg"><input type="checkbox" data-k="fn" checked><i></i>function-name</label>'
                + '<label class="tg"><input type="checkbox" data-k="iprope" checked><i></i>iprope</label>'
                + '<label class="tg"><input type="checkbox" data-k="ts" checked><i></i>timestamp</label>'
                + '</div></div></div><button type="button" class="b-reset">Reset fields</button></div>')
    return ""

def render_item(it, ids):
    iid = it["id"] or slugify(it["name"])
    base, k = iid, 2
    while iid in ids:
        iid = f"{base}-{k}"; k += 1
    ids.add(iid); it["_id"] = iid
    note = callout(it["kind"], it["note"]) if it["note"] else ""
    b = builder(it["builder"]) if it["builder"] else ""
    cb = codeblock(it["cmd"], it["lang"], f' data-out="{it["builder"]}"' if it["builder"] else "")
    return (f'<article class="cmd-card lv{it["lv"]}" id="{iid}" data-level="{it["lv"]}">'
            f'<header class="cmd-head"><h3><a class="anchor" href="#{iid}">{md(it["name"])}</a></h3>{impact(it["lv"])}</header>'
            f'<p class="desc">{md(it["desc"])}</p>{note}{b}{cb}{example(it["ex"], it["lang"])}</article>')

def render_table(t):
    al = ' class="center"' if t.get("align") == "center" else ""
    head = "".join(f"<th>{md(h)}</th>" for h in t["head"])
    rows = "".join("<tr>" + "".join(f"<td>{md(c)}</td>" for c in r) + "</tr>" for r in t["rows"])
    return (f'<div class="ref"><div class="ref-title">{md(t["title"])}</div>'
            f'<div class="table-wrap"><table{al}><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div></div>')

# ------------------------------------------------------------------ layout
ORDER = [c for g in GROUPS for c in CATEGORIES if c["group"] == g]

def icon_url(root, slug):
    return f"{root}assets/icons/{slug}.svg"

SB_SEARCH = '''    <div class="search" role="search">
    <svg class="s-ic" viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.8" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m13 13 4.5 4.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
    <input id="q" type="search" placeholder="Search" autocomplete="off" spellcheck="false" aria-label="Search commands" aria-controls="results" aria-expanded="false">
    <kbd class="s-kbd">/</kbd>
    <div id="results" class="results" role="listbox" hidden></div>
  </div>'''

def sidebar(root, active):
    out = ['<nav class="sidebar" aria-label="Sections"><div class="sb-search">' + SB_SEARCH + '</div><div class="sb-inner">']
    for g in GROUPS:
        cats = [c for c in ORDER if c["group"] == g]
        gid = slugify(g)
        out.append(f'<div class="sb-group" data-g="{gid}"><button class="sb-head" type="button" aria-expanded="true">'
                   f'<span>{g}</span><span class="sb-chev"></span></button><ul>')
        if g == "Getting started":
            cur = ' class="active" aria-current="page"' if active == "index" else ""
            out.append(f'<li><a href="{root}index.html"{cur}><img src="{root}assets/icons/overview.svg" alt=""><span>Overview</span></a></li>')
            out.append(f'<li><a href="{root}index.html#impact-scale"><img src="{root}assets/icons/impact.svg" alt=""><span>Impact scale</span></a></li>')
        for c in cats:
            is_cur = active == c["slug"]
            cur = ' class="active" aria-current="page"' if is_cur else ""
            subs = [x for x in c["sections"] if x["title"]]
            link = (f'<a href="{root}cli/{c["slug"]}.html"{cur}><img src="{icon_url(root, c["slug"])}" alt=""><span>{esc(c["title"])}</span>'
                    f'<span class="sb-count">{c["_count"]}</span></a>')
            if len(subs) < 2:
                out.append(f'<li>{link}</li>'); continue
            sub = "".join(
                f'<li><a href="{root}cli/{c["slug"]}.html#{x["_id"]}" data-sec="{x["_id"]}"><span>{esc(x["title"])}</span>'
                f'<span class="sb-count">{x["_n"] or ""}</span></a></li>' for x in subs)
            out.append(f'<li class="has-sub{" open cur" if is_cur else ""}" data-c="{c["slug"]}"><div class="sb-row">{link}'
                       f'<button class="sb-disc" type="button" aria-label="Show subcategories of {esc(c["title"])}" aria-expanded="{"true" if is_cur else "false"}"></button></div>'
                       f'<ul class="sb-sub">{sub}</ul></li>')
        out.append("</ul></div>")
    out.append('</div></nav>')
    return "".join(out)

STOP_ATTR = esc(STOP_DEBUG)

def shell(title, root, active, main, toc="", desc=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · {SITE_NAME}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#0e0f12">
<link rel="icon" href="{root}assets/icons/brand.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/css/site.css">
</head>
<body data-root="{root}" data-page="{active}">
<a class="skip" href="#main">Skip to content</a>
<header class="topbar"><span class="glass-sheen" aria-hidden="true"></span>
  <button class="menu-btn" type="button" aria-label="Open navigation"><span></span><span></span><span></span></button>
  <a class="brand" href="{root}index.html"><img src="{root}assets/icons/brand.svg" alt=""><span class="brand-name">FortiOS <b>CLI Field Guide</b></span></a>
  <span class="ver-chip">{VERSION}</span>
  <span class="top-gap"></span>
  <button class="kill" type="button" data-copy="{STOP_ATTR}" title="Copies: diagnose debug disable + diagnose debug reset">
    <svg viewBox="0 0 20 20" aria-hidden="true"><rect x="4" y="4" width="12" height="12" rx="2.5" fill="currentColor"/></svg><span>Stop debug</span></button>
</header>
<div class="layout">
{sidebar(root, active)}
<div class="scrim"></div>
<main id="main" class="content">
{main}
<footer class="foot"><span>{SITE_NAME} · field reference for day-to-day troubleshooting.</span><span>Unofficial. Validate commands against <a href="https://docs.fortinet.com/product/fortigate/7.6" rel="noopener">docs.fortinet.com</a> for your build.</span></footer>
</main>
</div>
<div class="toast" role="status" aria-live="polite"></div>
<script src="{root}assets/js/search-index.js"></script>
<script src="{root}assets/js/site.js"></script>
</body>
</html>
"""

def toc_html(entries):
    if not entries:
        return ""
    li = "".join(f'<li class="t{lvl}"><a href="#{i}">{esc(t)}</a></li>' for lvl, i, t in entries)
    return f'<aside class="toc" aria-label="On this page"><div class="toc-inner"><div class="toc-title">On this page</div><ul>{li}</ul></div></aside>'

def filterbar(levels):
    return ('<div class="toolbar"><div class="seg filter" role="radiogroup" aria-label="Filter by impact">'
            '<button type="button" class="on" data-f="all">All</button>'
            '<button type="button" data-f="safe"><i class="dot lv0"></i>None – Low</button>'
            '<button type="button" data-f="change"><i class="dot lv2"></i>Medium</button>'
            '<button type="button" data-f="risk"><i class="dot lv4"></i>High – Outage</button></div>'
            '<button type="button" class="ex-toggle">Collapse examples</button></div>')

def distribution(levels):
    total = len(levels) or 1
    segs = "".join(f'<i class="lv{l}" style="flex:{levels.count(l)}"></i>' for l in range(5) if levels.count(l))
    legend = " · ".join(f"{levels.count(l)} {LEVELS[l][0].lower()}" for l in range(5) if levels.count(l))
    return f'<div class="dist" title="{legend}"><div class="dist-bar">{segs}</div><span>{legend}</span></div>'

def category_page(c, idx):
    root = "../"
    ids, toc, body = set(), [], []
    levels = []
    has_subs = sum(1 for x in c["sections"] if x["title"]) >= 2
    for s in c["sections"]:
        blocks = []
        if s["title"]:
            sid = s["_id"]
            ids.add(sid)
            toc.append((2, sid, s["title"]))
            n = f'<span class="h-count">{s["_n"]}</span>' if s["_n"] else '<span class="h-count ref">reference</span>'
            blocks.append(f'<h2 id="{sid}" class="subcat"><a class="anchor" href="#{sid}">{esc(s["title"])}</a>{n}</h2>')
        elif has_subs:
            blocks.append(f'<div class="common-label"><span>Applies to every subcategory</span></div>')
        for b in s["blocks"]:
            if b["t"] == "item":
                blocks.append(render_item(b, ids)); levels.append(b["lv"])
                toc.append((3, b["_id"], re.sub(r"[`*]", "", b["name"])))
            elif b["t"] == "table":
                blocks.append(render_table(b))
            else:
                blocks.append(callout(b["kind"], b["text"]))
        body.append(f'<section class="sec">{"".join(blocks)}</section>')
    prev_c = ORDER[idx - 1] if idx > 0 else None
    next_c = ORDER[idx + 1] if idx + 1 < len(ORDER) else None
    pn = '<nav class="pager">'
    pn += (f'<a class="prev" href="{prev_c["slug"]}.html"><span>Previous</span><b>{esc(prev_c["title"])}</b></a>' if prev_c
           else f'<a class="prev" href="../index.html"><span>Previous</span><b>Overview</b></a>')
    pn += (f'<a class="next" href="{next_c["slug"]}.html"><span>Next</span><b>{esc(next_c["title"])}</b></a>' if next_c else "<span></span>")
    pn += "</nav>"
    head = (f'<div class="crumbs"><a href="../index.html">Home</a><span>/</span><span>{c["group"]}</span><span>/</span><b>{esc(c["title"])}</b></div>'
            f'<header class="page-head"><div class="ph-icon"><img src="{icon_url(root, c["slug"])}" alt=""></div>'
            f'<div><h1>{esc(c["title"])}</h1><p class="lead">{md(c["lead"])}</p>'
            f'<div class="meta"><span class="count">{len(levels)} command{"s" if len(levels) != 1 else ""}</span>{distribution(levels)}</div></div></header>')
    chips = ""
    if has_subs:
        chips = '<nav class="subnav" aria-label="Subcategories">' + "".join(
            f'<a href="#{x["_id"]}">{esc(x["title"])}{f"<b>{x[chr(95)+chr(110)]}</b>" if x["_n"] else ""}</a>' for x in c["sections"] if x["title"]) + '</nav>'
    main = head + chips + filterbar(levels) + "".join(body) + pn
    return shell(c["title"], root, c["slug"], main, toc_html(toc), c["lead"])

def index_page():
    root = ""
    stop = I("Stop any debug", "Turns off console debug output and resets every debug level. Keep this one handy; the **Stop debug** button in the top bar copies it too.",
             STOP_DEBUG, ["Run it right after a `diagnose debug application ike -1` session so the console stops scrolling."],
             lv=0, kind="important", id="stop-debug",
             note="**Use debug commands carefully on production devices.** Filter first, and stop the debug as soon as you have what you need.")
    ruler_stops = "".join(
        f'<div class="r-stop lv{i}"><div class="r-head">{impact(i, True)}</div><p>{md(LEVELS[i][1])}</p></div>' for i in range(5))
    groups = []
    for g in GROUPS[1:]:
        cards = []
        for c in [x for x in ORDER if x["group"] == g]:
            mx = c["_max"]
            cards.append(f'<a class="cat-card" href="cli/{c["slug"]}.html"><div class="cc-top"><img src="{icon_url(root, c["slug"])}" alt="">'
                         f'{impact(mx)}</div><h3>{esc(c["title"])}</h3><p>{md(c["lead"])}</p>'
                         f'<span class="cc-foot">{c["_count"]} command{"s" if c["_count"] != 1 else ""}<span class="arrow">→</span></span></a>')
        groups.append(f'<section class="cat-group"><h2 id="{slugify(g)}">{g}</h2><div class="cat-grid">{"".join(cards)}</div></section>')
    total = sum(c["_count"] for c in ORDER)
    main = f"""
<div class="crumbs"><b>Home</b></div>
<header class="hero">
  <div class="hero-text">
    <span class="eyebrow">FortiGate · {VERSION}</span>
    <h1>FortiOS troubleshooting<br>CLI field guide</h1>
    <p class="lead">Day-to-day CLI commands, grouped by what you're chasing. Every command shows what it does, how much it can hurt in production, and a ready-to-copy block. Replace anything in <code class="ic">&lt;angle-brackets&gt;</code> with the real value.</p>
    <div class="hero-stats"><span><b>{total}</b> commands</span><span><b>{len(ORDER)}</b> categories</span><span><kbd>/</kbd> to search</span></div>
  </div>
  <img class="hero-art" src="assets/icons/fortigate.svg" alt="">
</header>
<section class="sec">{render_item(stop, set())}</section>
<section class="sec" id="impact-scale">
  <h2><a class="anchor" href="#impact-scale">Impact scale</a></h2>
  <p class="sub">Each command carries a five-step rating from <b>None</b> to <b>Outage</b>. Check it before running anything on a production unit.</p>
  <div class="ruler"><div class="r-grad"></div><div class="r-stops">{ruler_stops}</div></div>
</section>
{"".join(groups)}
"""
    toc = toc_html([(2, "stop-debug", "Stop any debug"), (2, "impact-scale", "Impact scale")] +
                   [(2, slugify(g), g) for g in GROUPS[1:]])
    return shell("Overview", root, "index", main, toc, "FortiOS troubleshooting CLI field guide")

# ------------------------------------------------------------------ search index
def search_index():
    idx = []
    for c in ORDER:
        url = f'cli/{c["slug"]}.html'
        idx.append({"k": "Category", "t": c["title"], "d": c["lead"], "u": url, "c": c["group"], "i": c["slug"]})
        for s in c["sections"]:
            if s["title"]:
                idx.append({"k": "Subcategory", "t": s["title"], "d": f'{c["title"]} › {s["title"]}', "u": f'{url}#{s["_id"]}', "c": c["title"], "i": c["slug"]})
            for b in s["blocks"]:
                if b["t"] == "item":
                    idx.append({"k": "Command", "t": re.sub(r"[`*]", "", b["name"]), "d": re.sub(r"[`*]", "", b["desc"]),
                                "x": b["cmd"], "u": f'{url}#{b["_id"]}', "c": c["title"], "i": c["slug"], "l": b["lv"]})
    idx.append({"k": "Command", "t": "Stop any debug", "d": "Turns off console debug output and resets debug levels.",
                "x": STOP_DEBUG, "u": "index.html#stop-debug", "c": "Overview", "i": "overview", "l": 0})
    idx.append({"k": "Section", "t": "Impact scale", "d": "Overview › Impact scale", "u": "index.html#impact-scale", "c": "Overview", "i": "impact"})
    return "window.SEARCH_INDEX=" + json.dumps(idx, ensure_ascii=False, separators=(",", ":")) + ";\n"

# ------------------------------------------------------------------ build
def main():
    os.makedirs(os.path.join(OUT, "assets", "js"), exist_ok=True)
    for sub in ("css", "js"):
        src = os.path.join(HERE, "assets", sub)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(OUT, "assets", sub), dirs_exist_ok=True)
    for c in CATEGORIES:
        for sec in c["sections"]:
            sec["_id"] = slugify(sec["title"]) if sec["title"] else None
            sec["_n"] = sum(1 for b in sec["blocks"] if b["t"] == "item")
        its = [b for s in c["sections"] for b in s["blocks"] if b["t"] == "item"]
        c["_count"] = len(its); c["_max"] = max(b["lv"] for b in its)
    icons_dir = os.path.join(OUT, "assets", "icons")
    os.makedirs(icons_dir, exist_ok=True)
    os.makedirs(os.path.join(OUT, "cli"), exist_ok=True)
    used = set()
    for c in CATEGORIES:
        assert c["icon"] not in used, c["icon"]; used.add(c["icon"])
        shutil.copy(os.path.join(ICON_SRC, c["icon"] + "-white.svg"), os.path.join(icons_dir, c["slug"] + ".svg"))
    for name, src in [("overview", "Extended-Fabric-Ecosystem-white"), ("impact", "Low-Latency-white"),
                      ("fortigate", "FortiGate-white"), ("brand", "Fortinet-logomark-rgb-red")]:
        p = os.path.join(ICON_SRC, src + ".svg")
        if not os.path.exists(p):
            p = os.path.join(ICON_SRC, "FortiGate-white.svg") if name == "overview" else p
        dst = os.path.join(icons_dir, name + ".svg")
        shutil.copy(p, dst)
        if name == "brand":
            svg = open(dst).read().replace('viewBox="0 0 183 160"', 'viewBox="50 50 83 58"')
            open(dst, "w").write(svg)
    for i, c in enumerate(ORDER):
        with open(os.path.join(OUT, "cli", c["slug"] + ".html"), "w") as f:
            f.write(category_page(c, i))
    with open(os.path.join(OUT, "index.html"), "w") as f:
        f.write(index_page())
    with open(os.path.join(OUT, "assets", "js", "search-index.js"), "w") as f:
        f.write(search_index())
    nf = shell("Not found", "/", "404", '<div class="crumbs"><a href="./">Home</a></div><header class="hero"><div class="hero-text"><h1>Page not found</h1><p class="lead">Use the search bar above, or go back to the <a href="./">overview</a>.</p></div></header>')
    # 404 on GitHub Pages is served at any depth; use site-relative paths via <base> inside page
    nf = nf.replace("<head>", '<head>\n<script>document.write(\'<base href="\'+(location.pathname.split("/").length>2&&location.hostname.endsWith("github.io")?"/"+location.pathname.split("/")[1]+"/":"/")+\'">\')</script>').replace('data-root="/"', 'data-root=""').replace('="/assets', '="assets').replace('href="/index.html', 'href="index.html').replace('href="/cli/', 'href="cli/')
    with open(os.path.join(OUT, "404.html"), "w") as f:
        f.write(nf)
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    print("pages:", len(ORDER) + 1, "items:", sum(c["_count"] for c in ORDER))

if __name__ == "__main__":
    main()

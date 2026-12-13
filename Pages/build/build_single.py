#!/usr/bin/env python3
"""Builds the whole field guide as ONE self-contained HTML file
(CSS, JS, icons and search index inlined; navigation via #anchors).

Usage: python3 build_single.py [output.html]   (default: ../docs/index.html)
"""
import base64, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B
B.ICON_SRC = os.path.join(HERE, "icons")

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "docs", "index.html")

# ---- same preprocessing as build.main(), without writing files
for c in B.CATEGORIES:
    for sec in c["sections"]:
        sec["_id"] = B.slugify(sec["title"]) if sec["title"] else None
        sec["_n"] = sum(1 for b in sec["blocks"] if b["t"] == "item")
    its = [b for s in c["sections"] for b in s["blocks"] if b["t"] == "item"]
    c["_count"] = len(its)
    c["_max"] = max(b["lv"] for b in its)

# ---- ids must be unique across the single page
GLOBAL_IDS = {"overview", "impact-scale"}
for c in B.CATEGORIES:
    for sec in c["sections"]:
        if sec["title"]:
            base, k = sec["_id"], 2
            while sec["_id"] in GLOBAL_IDS:
                sec["_id"] = f"{base}-{c['slug']}" if k == 2 else f"{base}-{c['slug']}-{k}"; k += 1
            GLOBAL_IDS.add(sec["_id"])
_render_item = B.render_item
B.render_item = lambda it, ids: _render_item(it, GLOBAL_IDS)

# ---- capture page bodies instead of full documents
_shell = B.shell
B.shell = lambda title, root, active, main, toc="", desc="": main
real_filterbar = B.filterbar
B.filterbar = lambda levels: ""          # one global toolbar instead of one per category

index_main = B.index_page()
cat_mains = [(c, B.category_page(c, i)) for i, c in enumerate(B.ORDER)]
B.shell = _shell

toolbar = real_filterbar(None)
index_main = index_main.replace('<section class="sec">', toolbar + '<section class="sec">', 1)
main = f'<div class="catpage" id="overview">{index_main}</div>' + "".join(
    f'<div class="catpage" id="cat-{c["slug"]}">{m}</div>' for c, m in cat_mains)

html = _shell("FortiOS CLI Field Guide", "", "index", main)

# ---- links -> in-page anchors
html = re.sub(r'href="\.\./index\.html"', 'href="#overview"', html)
html = re.sub(r'href="(?:\.\./)?cli/[a-z0-9-]+\.html#([^"]+)"', r'href="#\1"', html)
html = re.sub(r'href="(?:\.\./)?cli/([a-z0-9-]+)\.html"', r'href="#cat-\1"', html)
html = re.sub(r'href="index\.html#([^"]+)"', r'href="#\1"', html)
html = re.sub(r'href="index\.html"', 'href="#overview"', html)
html = re.sub(r'href="([a-z0-9-]+)\.html"', r'href="#cat-\1"', html)

# ---- icons -> data URIs
icons = {}
def icon_uri(name):
    if name not in icons:
        path = os.path.join(HERE, "_icons_tmp", name + ".svg")
        icons[name] = "data:image/svg+xml;base64," + base64.b64encode(open(path, "rb").read()).decode()
    return icons[name]

# build icon set (same mapping as build.main())
import shutil
tmp = os.path.join(HERE, "_icons_tmp")
shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for c in B.CATEGORIES:
    shutil.copy(os.path.join(B.ICON_SRC, c["icon"] + "-white.svg"), os.path.join(tmp, c["slug"] + ".svg"))
for name, src in [("overview", "Extended-Fabric-Ecosystem-white"), ("impact", "Low-Latency-white"),
                  ("fortigate", "FortiGate-white"), ("brand", "Fortinet-logomark-rgb-red")]:
    dst = os.path.join(tmp, name + ".svg")
    shutil.copy(os.path.join(B.ICON_SRC, src + ".svg"), dst)
    if name == "brand":
        svg = open(dst).read().replace('viewBox="0 0 183 160"', 'viewBox="50 50 83 58"')
        open(dst, "w").write(svg)

html = re.sub(r'(?:\.\./)?assets/icons/([\w-]+)\.svg', lambda m: icon_uri(m.group(1)), html)

# ---- CSS / JS inline
css = open(os.path.join(HERE, "assets", "css", "site.css")).read()
css += """
/* single-file additions */
html { scroll-behavior: smooth; }
.catpage { scroll-margin-top: 76px; }
.catpage + .catpage { margin-top: 56px; padding-top: 34px; border-top: 1px solid var(--line); }
[id] { scroll-margin-top: 76px; }
"""
js = open(os.path.join(HERE, "assets", "js", "site.js")).read()
old = "ROOT + \"assets/icons/\" + e.i + '.svg\" alt=\"\">'"
assert old in js and "</script" not in js
js = js.replace(old, "(window.ICONS[e.i] || \"\") + '\" alt=\"\">'")

idx = json.loads(B.search_index()[len("window.SEARCH_INDEX="):].rsplit(";", 1)[0])
for e in idx:
    u = e["u"]
    u = re.sub(r"^(?:cli/)?[a-z0-9-]+\.html#", "#", u) if "#" in u else re.sub(r"^cli/([a-z0-9-]+)\.html$", r"#cat-\1", u)
    e["u"] = u
safe = lambda s: s.replace("</", "<\\/")
data_js = ("window.ICONS=" + json.dumps({k: icon_uri(k) for k in [f[:-4] for f in os.listdir(tmp)]}, separators=(",", ":")) + ";\n"
           "window.SEARCH_INDEX=" + json.dumps(idx, ensure_ascii=False, separators=(",", ":")) + ";\n")

spy = """
(function(){
  var pages=[].slice.call(document.querySelectorAll('.catpage')), links={};
  [].slice.call(document.querySelectorAll('.sidebar a[href^="#"]')).forEach(function(a){ (links[a.getAttribute('href')]=links[a.getAttribute('href')]||[]).push(a); });
  function spy(){
    var y=140, cur=pages[0];
    pages.forEach(function(p){ if(p.getBoundingClientRect().top<=y) cur=p; });
    [].slice.call(document.querySelectorAll('.sidebar a.active')).forEach(function(a){a.classList.remove('active');a.removeAttribute('aria-current');});
    (links['#'+cur.id]||[]).forEach(function(a){a.classList.add('active');a.setAttribute('aria-current','page');});
  }
  addEventListener('scroll',function(){requestAnimationFrame(spy);},{passive:true}); spy();
  [].slice.call(document.querySelectorAll('.sidebar a')).forEach(function(a){a.addEventListener('click',function(){document.body.classList.remove('nav-open');});});
})();
"""

html = re.sub(r'<link rel="stylesheet" href="[^"]*">', lambda m: "<style>\n" + css + "</style>", html, count=1)
html = re.sub(r'<script src="[^"]*search-index\.js"></script>\n<script src="[^"]*site\.js"></script>',
              lambda m: "<script>\n" + safe(data_js) + "</script>\n<script>\n" + js + "\n" + spy + "</script>", html, count=1)
html = re.sub(r"<title>.*?</title>", "<title>FortiOS CLI Field Guide</title>", html, count=1)
assert "assets/" not in html.replace("window.ICONS", ""), re.findall(r".{40}assets/.{40}", html)[:3]

ids = re.findall(r'\sid="([^"]+)"', html)
dups = {i for i in ids if ids.count(i) > 1}
assert not dups, dups
shutil.rmtree(tmp)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
open(OUT, "w").write(html)
print(f"{OUT}: {len(html)//1024} KB, {len(B.ORDER)} categories")

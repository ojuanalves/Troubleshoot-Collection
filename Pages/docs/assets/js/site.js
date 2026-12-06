/* FortiOS CLI Field Guide — interactions */
(function () {
  "use strict";
  var ROOT = document.body.getAttribute("data-root") || "";
  var store = {
    get: function (k) { try { return JSON.parse(localStorage.getItem("fgcli:" + k)); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem("fgcli:" + k, JSON.stringify(v)); } catch (e) {} }
  };
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
  var escH = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };

  /* ---------------------------------------------------------------- toast + copy */
  var toastEl = $(".toast"), toastT;
  function toast(html) {
    toastEl.innerHTML = html; toastEl.classList.add("show");
    clearTimeout(toastT); toastT = setTimeout(function () { toastEl.classList.remove("show"); }, 1800);
  }
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (res, rej) {
      var ta = document.createElement("textarea"); ta.value = text; ta.setAttribute("readonly", "");
      ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy") ? res() : rej(); } catch (e) { rej(e); } document.body.removeChild(ta);
    });
  }
  function preview(t) { var l = t.split("\n").filter(function (x) { return x.trim(); }); return escH(l[0].slice(0, 60)) + (l.length > 1 ? " <span style='opacity:.6'>+" + (l.length - 1) + " lines</span>" : ""); }

  document.addEventListener("click", function (e) {
    var btn = e.target.closest(".copy");
    if (btn) {
      var code = btn.closest(".code").querySelector("pre").textContent;
      copyText(code).then(function () {
        btn.classList.add("done"); btn.querySelector("span").textContent = "Copied";
        setTimeout(function () { btn.classList.remove("done"); btn.querySelector("span").textContent = "Copy"; }, 1400);
        toast("Copied <code>" + preview(code) + "</code>");
      });
      return;
    }
    var dc = e.target.closest("[data-copy]");
    if (dc) {
      var t = dc.getAttribute("data-copy");
      copyText(t).then(function () { toast((dc.classList.contains("kill") ? "Stop-debug block copied: " : "Copied ") + "<code>" + preview(t) + "</code>"); });
    }
  });

  /* ---------------------------------------------------------------- sidebar */
  var closed = store.get("closedGroups") || [];
  $$(".sb-group").forEach(function (g) {
    var id = g.getAttribute("data-g"), head = $(".sb-head", g);
    var hasActive = !!$("a.active", g);
    if (closed.indexOf(id) > -1 && !hasActive) { g.classList.add("closed"); head.setAttribute("aria-expanded", "false"); }
    head.addEventListener("click", function () {
      var c = g.classList.toggle("closed"); head.setAttribute("aria-expanded", String(!c));
      closed = closed.filter(function (x) { return x !== id; }); if (c) closed.push(id); store.set("closedGroups", closed);
    });
  });
  var sb = $(".sidebar"), act = $(".sidebar a.active");
  if (sb && act) { var sp = store.get("sbScroll"); if (sp != null) sb.scrollTop = sp; var r = act.getBoundingClientRect(); if (r.top < 70 || r.bottom > innerHeight - 20) act.scrollIntoView({ block: "center" }); }
  window.addEventListener("beforeunload", function () { if (sb) store.set("sbScroll", sb.scrollTop); });
  $(".menu-btn").addEventListener("click", function () { document.body.classList.toggle("nav-open"); });
  $(".scrim").addEventListener("click", function () { document.body.classList.remove("nav-open"); });

  /* ---------------------------------------------------------------- search */
  var IDX = window.SEARCH_INDEX || [];
  IDX.forEach(function (e) { e._h = (e.t + " " + e.d + " " + (e.x || "") + " " + e.c).toLowerCase(); e._t = e.t.toLowerCase(); e._x = (e.x || "").toLowerCase(); });
  var q = $("#q"), box = $("#results"), sel = -1, cur = [];
  var LV = ["None", "Low", "Medium", "High", "Outage"];

  function mark(text, toks) {
    var s = escH(text);
    toks.forEach(function (t) { if (t.length < 2) return; var re = new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;") + ")", "ig"); s = s.replace(/(<[^>]*>)|([^<]+)/g, function (m, tag, txt) { return tag ? tag : txt.replace(re, "<mark>$1</mark>"); }); });
    return s;
  }
  function bestLine(x, toks) {
    var lines = x.split("\n").filter(function (l) { return l.trim() && l.trim().charAt(0) !== "#"; });
    for (var i = 0; i < lines.length; i++) { var ll = lines[i].toLowerCase(); if (toks.some(function (t) { return ll.indexOf(t) > -1; })) return lines[i].trim(); }
    return (lines[0] || "").trim();
  }
  function search(query) {
    var ql = query.toLowerCase().trim(); if (!ql) return [];
    var toks = ql.split(/\s+/);
    var out = [];
    IDX.forEach(function (e) {
      for (var i = 0; i < toks.length; i++) if (e._h.indexOf(toks[i]) < 0) return;
      var s = 0;
      if (e._t === ql) s += 200;
      if (e._t.indexOf(ql) === 0) s += 120; else if (e._t.indexOf(ql) > -1) s += 70;
      if (e._x.indexOf(ql) > -1) s += 60;
      toks.forEach(function (t) { if (e._t.indexOf(t) > -1) s += 18; if (e._x.indexOf(t) > -1) s += 8; });
      if (e.k === "Category") s += 25; if (e.k === "Subcategory") s += 12;
      out.push({ e: e, s: s });
    });
    out.sort(function (a, b) { return b.s - a.s; });
    return out.slice(0, 14).map(function (o) { return o.e; });
  }
  function render() {
    var query = q.value; cur = search(query); sel = cur.length ? 0 : -1;
    if (!query.trim()) { box.hidden = true; q.setAttribute("aria-expanded", "false"); return; }
    var toks = query.toLowerCase().trim().split(/\s+/);
    if (!cur.length) { box.innerHTML = '<div class="r-empty">No match for <b>' + escH(query) + "</b>. Try a verb (<code>sniffer</code>), a daemon (<code>fnbamd</code>) or a category.</div>"; }
    else {
      box.innerHTML = cur.map(function (e, i) {
        var lv = e.l != null ? '<span class="impact lv' + e.l + '" title="Impact: ' + LV[e.l] + '"><span class="bars">' + [0, 1, 2, 3, 4].map(function (k) { return '<i class="' + (k <= e.l ? "on" : "") + '"></i>'; }).join("") + "</span></span>" : "";
        return '<a class="r-row' + (i === 0 ? " sel" : "") + '" role="option" href="' + ROOT + e.u + '" data-i="' + i + '">' +
          '<img src="' + ROOT + "assets/icons/" + e.i + '.svg" alt="">' +
          '<div class="r-main"><div class="r-title">' + mark(e.t, toks) + "</div>" +
          '<div class="r-desc">' + mark(e.d, toks) + "</div>" +
          (e.x ? '<div class="r-cmd">' + mark(bestLine(e.x, toks), toks) + "</div>" : "") + "</div>" +
          '<div class="r-side"><span class="r-kind ' + e.k + '">' + e.k + '</span><span class="r-cat">' + escH(e.c) + "</span>" + lv + "</div></a>";
      }).join("") + '<div class="r-foot"><span><kbd>↑</kbd> <kbd>↓</kbd> move</span><span><kbd>↵</kbd> open</span><span><kbd>esc</kbd> close</span></div>';
    }
    box.hidden = false; q.setAttribute("aria-expanded", "true");
  }
  function move(d) {
    var rows = $$(".r-row", box); if (!rows.length) return;
    sel = (sel + d + rows.length) % rows.length;
    rows.forEach(function (r, i) { r.classList.toggle("sel", i === sel); });
    rows[sel].scrollIntoView({ block: "nearest" });
  }
  q.addEventListener("input", render);
  q.addEventListener("focus", function () { if (q.value.trim()) render(); });
  q.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown") { e.preventDefault(); move(1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
    else if (e.key === "Enter") { var r = $$(".r-row", box)[sel]; if (r) { e.preventDefault(); location.href = r.getAttribute("href"); box.hidden = true; } }
    else if (e.key === "Escape") { box.hidden = true; q.blur(); }
  });
  document.addEventListener("click", function (e) { if (!e.target.closest(".search")) box.hidden = true; });
  box.addEventListener("click", function () { box.hidden = true; });
  document.addEventListener("keydown", function (e) {
    var typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
    if ((e.key === "/" && !typing) || (e.key.toLowerCase() === "k" && (e.metaKey || e.ctrlKey))) { e.preventDefault(); q.focus(); q.select(); }
  });

  /* ---------------------------------------------------------------- hash flash */
  function flash() {
    var id = decodeURIComponent(location.hash.slice(1)); if (!id) return;
    var el = document.getElementById(id); if (!el || !el.classList.contains("cmd-card")) return;
    if (el.hidden) { setFilter("all"); }
    el.classList.add("flash"); setTimeout(function () { el.classList.remove("flash"); }, 1800);
  }
  window.addEventListener("hashchange", flash); setTimeout(flash, 60);

  /* ---------------------------------------------------------------- impact filter */
  var RULES = { all: [0, 1, 2, 3, 4], safe: [0, 1], change: [2], risk: [3, 4] };
  function setFilter(f) {
    $$(".toolbar .filter button").forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-f") === f); });
    $$(".cmd-card").forEach(function (c) { c.hidden = RULES[f].indexOf(+c.getAttribute("data-level")) < 0; });
    $$(".sec").forEach(function (s) { var cards = $$(".cmd-card", s); s.hidden = cards.length > 0 && cards.every(function (c) { return c.hidden; }); });
  }
  $$(".toolbar .filter button").forEach(function (b) { b.addEventListener("click", function () { setFilter(b.getAttribute("data-f")); }); });

  /* ---------------------------------------------------------------- examples */
  var exBtn = $(".ex-toggle");
  function applyEx(open) { $$("details.example").forEach(function (d) { d.open = open; }); if (exBtn) exBtn.textContent = open ? "Collapse examples" : "Expand examples"; }
  var exPref = store.get("examplesOpen"); if (exPref === false) applyEx(false);
  if (exBtn) exBtn.addEventListener("click", function () { var open = exBtn.textContent.indexOf("Expand") === 0; applyEx(open); store.set("examplesOpen", open); });

  /* ---------------------------------------------------------------- subcategories in sidebar */
  var openSubs = store.get("openSubs") || [];
  $$(".has-sub").forEach(function (li) {
    var id = li.getAttribute("data-c"), btn = $(".sb-disc", li);
    if (openSubs.indexOf(id) > -1) { li.classList.add("open"); btn.setAttribute("aria-expanded", "true"); }
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      var o = li.classList.toggle("open"); btn.setAttribute("aria-expanded", String(o));
      openSubs = openSubs.filter(function (x) { return x !== id; }); if (o) openSubs.push(id); store.set("openSubs", openSubs);
    });
  });
  var subLinks = $$(".has-sub.cur .sb-sub a");
  if (subLinks.length && "IntersectionObserver" in window) {
    var heads = subLinks.map(function (a) { return document.getElementById(a.getAttribute("data-sec")); }).filter(Boolean);
    var spy = function () {
      var y = window.scrollY + 120, cur = null;
      heads.forEach(function (h) { if (h.getBoundingClientRect().top + window.scrollY <= y) cur = h.id; });
      subLinks.forEach(function (a) { a.classList.toggle("on", a.getAttribute("data-sec") === cur); });
    };
    window.addEventListener("scroll", function () { requestAnimationFrame(spy); }, { passive: true }); spy();
  }
  $$(".sb-sub a").forEach(function (a) { a.addEventListener("click", function () { document.body.classList.remove("nav-open"); }); });

  /* ---------------------------------------------------------------- liquid-glass bar */
  var bar = $(".topbar"), ticking = false;
  function glass() {
    var y = window.scrollY || 0;
    bar.style.setProperty("--s", Math.min(y / 140, 1).toFixed(3));
    bar.style.setProperty("--p", ((y % 1400) / 1400).toFixed(3));
    ticking = false;
  }
  window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(glass); } }, { passive: true });
  glass();

  /* ---------------------------------------------------------------- CLI highlighter (builders) */
  var VERBS = ["diagnose", "get", "execute", "show", "config", "set", "unset", "edit", "next", "end", "move", "sudo"];
  function hlLine(line) {
    var out = "", first = true;
    (line.match(/"[^"]*"|<[^>]+>|\s+|[^\s"]+/g) || []).forEach(function (t) {
      if (/^\s+$/.test(t)) { out += t; return; }
      if (t.charAt(0) === "<") out += '<span class="ph">' + escH(t) + "</span>";
      else if (t.charAt(0) === '"') out += '<span class="str">' + escH(t) + "</span>";
      else if (first && VERBS.indexOf(t) > -1) out += '<span class="kw">' + t + "</span>";
      else if (/^-?\d+$/.test(t)) out += '<span class="num">' + t + "</span>";
      else out += escH(t);
      first = false;
    });
    return out;
  }
  function paint(codeEl, lines) {
    codeEl.innerHTML = lines.map(hlLine).join("\n");
    var bar = codeEl.closest(".code").querySelector(".code-lines");
    if (bar) bar.textContent = lines.length + (lines.length > 1 ? " lines" : " line");
  }

  /* ---------------------------------------------------------------- builders */
  var ipRe = /^(25[0-5]|2[0-4]\d|1?\d?\d)(\.(25[0-5]|2[0-4]\d|1?\d?\d)){3}$/;
  function validate(inp) {
    var v = inp.value.trim(), k = inp.getAttribute("data-k"), bad = false;
    if (v) {
      if (/^(src|dst|saddr|daddr)$/.test(k)) bad = !ipRe.test(v);
      else if (/port$/.test(k)) bad = !/^\d+$/.test(v) || +v > 65535;
      else if (k === "intf" || k === "vd") bad = /\s/.test(v);
    }
    inp.classList.toggle("bad", bad);
  }
  function wire(b, build) {
    var card = b.closest(".cmd-card"), codeEl = $(".code pre code", card), key = "builder:" + b.getAttribute("data-builder");
    var saved = store.get(key) || {};
    $$("input", b).forEach(function (i) {
      var k = i.getAttribute("data-k");
      if (saved[k] != null) { if (i.type === "checkbox") i.checked = saved[k]; else i.value = saved[k]; }
    });
    $$(".seg", b).forEach(function (s) {
      var k = s.getAttribute("data-k");
      if (saved[k] != null) $$("button", s).forEach(function (x) { x.classList.toggle("on", x.getAttribute("data-v") === saved[k]); });
      s.addEventListener("click", function (e) { var x = e.target.closest("button"); if (!x) return; $$("button", s).forEach(function (y) { y.classList.toggle("on", y === x); }); update(); });
    });
    function vals() {
      var v = {};
      $$("input", b).forEach(function (i) { v[i.getAttribute("data-k")] = i.type === "checkbox" ? i.checked : i.value.trim(); });
      $$(".seg", b).forEach(function (s) { var on = $("button.on", s); v[s.getAttribute("data-k")] = on ? on.getAttribute("data-v") : ""; });
      return v;
    }
    function update() { $$("input[type=text]", b).forEach(validate); var v = vals(); store.set(key, v); paint(codeEl, build(v)); }
    b.addEventListener("input", update); b.addEventListener("change", update);
    $(".b-reset", b).addEventListener("click", function () {
      store.set(key, null);
      $$("input", b).forEach(function (i) { if (i.type === "checkbox") i.checked = true; else i.value = i.defaultValue; });
      $$(".seg", b).forEach(function (s) { var d = s.getAttribute("data-default"); $$("button", s).forEach(function (x) { x.classList.toggle("on", x.getAttribute("data-v") === d); }); });
      update();
    });
    update();
  }
  var BUILD = {
    iprope: function (v) {
      return ["diagnose firewall iprope lookup " + [v.src || "<src-ip>", v.sport || "0", v.dst || "<dst-ip>", v.dport || "<dst-port>", v.proto || "<protocol>", v.intf || "<src-interface>"].join(" ")];
    },
    flow: function (v) {
      var L = ["diagnose debug disable", "diagnose debug flow trace stop", "diagnose debug flow filter clear"];
      if (v.vd) L.push("diagnose debug flow filter vd-name " + v.vd);
      if (v.proto) L.push("diagnose debug flow filter proto " + v.proto);
      if (v.saddr) L.push("diagnose debug flow filter saddr " + v.saddr);
      if (v.daddr) L.push("diagnose debug flow filter daddr " + v.daddr);
      if (v.sport) L.push("diagnose debug flow filter sport " + v.sport);
      if (v.dport) L.push("diagnose debug flow filter dport " + v.dport);
      if (!v.vd && !v.proto && !v.saddr && !v.daddr && !v.sport && !v.dport) L.push("diagnose debug flow filter saddr <src-ip>");
      L.push("diagnose debug flow show console enable");
      if (v.fn) L.push("diagnose debug flow show function-name enable");
      if (v.iprope) L.push("diagnose debug flow show iprope enable");
      if (v.ts) L.push("diagnose debug console timestamp enable");
      L.push("diagnose debug flow trace start " + (/^\d+$/.test(v.count) ? v.count : "9999"));
      L.push("diagnose debug enable");
      return L;
    }
  };
  $$(".builder").forEach(function (b) { var k = b.getAttribute("data-builder"); if (BUILD[k]) wire(b, BUILD[k]); });
})();

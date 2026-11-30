/* 🗂 Work tabs — your open work as a strip at the top of the chat (Scott 2026-11-30,
 * docs/OUTLINE_2026-11-30_ailab-work-tabs.md W1 + W2; W3 saved sets + W4 phone↔Lab sync come later).
 * Self-contained. Uses the host page's theme vars (--panel/--panel2/--line/--text/--dim/--accent).
 *   WorkTabs.touch(id, store)   host calls it whenever a chat is shown (works before mount too)
 *   WorkTabs.mount({ app, get, post, at, onOpen }) → { reload, close, list }
 *     app   "lab" (🧭 Guided) | "labchat" (🛠 Improve) — its own chats open in place, others by href
 *     get/post  same as ChatSidebar (→ /api/guided/<sub>); "index" gives titles, projects, last change
 *     at    element the strip goes in front of (the page's <main>, right under the header — touch test 2026-11-30)
 *     onOpen(row)  open a same-app chat in place
 * One list for Guided + Improve (localStorage "ailab.worktabs", 8 kept, newest first). Shows with 2+ tabs.
 * W1 × closes the tab only (the chat stays in ☰ / 🧵). A dot = it changed, or is "Waiting on you", since you looked.
 * W2 tabs grouped by project with its colour + symbol; long-press / right-click → 🗂 Move to project.
 * W3 📚 tab sets (2026-11-30): save the open tabs under a name, reopen them in one tap, forget one. Kept in
 *    localStorage "ailab.worktabs.sets" (12 sets).
 * W4 sync (2026-11-30): tabs + sets also live on gandalf (`worktabs` → forge/chat/worktabs.py), so the Lab on the desktop
 *    and in phone Chrome share them; Iris's 📱 research-chat tabs show as one "📱 N on phone" chip (they open in Iris). */
(function () {
  "use strict";
  var KEY = "ailab.worktabs", SETS = "ailab.worktabs.sets", MAX = 8, MAXSETS = 12, POLL = 20000, HOLD = 550;
  var HREF = { lab: "/guided", labchat: "/improve", improve: "/improve" };
  var srvRev = -1, srvSig = "", dirty = false, pushT = 0, others = [];
  var o = null, strip = null, idx = { chats: [], projects: [], styles: {} }, rows = {}, cur = "", loaded = false, loadedAt = 0;

  function now() { return Date.now() / 1000; }
  function list() { try { var a = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(a) ? a.filter(function (x) { return x && x.id; }) : []; } catch (e) { return []; } }
  function save(a) { try { localStorage.setItem(KEY, JSON.stringify(a.slice(0, MAX))); } catch (e) {} push(); }
  function sig() { return JSON.stringify([list().map(function (x) { return [x.id, x.store, x.t || "", x.p || ""]; }),
    sets().map(function (x) { return [x.name, x.tabs.map(function (t) { return t.id; })]; })]); }
  function push() {                            /* W4: changes go to gandalf (only when something real changed) */
    if (!o || !o.post || srvRev < 0) return;    /* nothing goes up before the first read — a stale page must not wipe the other device */
    if (sig() === srvSig) { dirty = false; return; }
    dirty = true; clearTimeout(pushT);
    pushT = setTimeout(function () {
      var s0 = sig();
      o.post("worktabs", { app: "lab", tabs: list(), sets: sets() }).then(function (d) {
        if (!d || d.rev == null) return;
        srvRev = d.rev; srvSig = s0; dirty = sig() !== s0; others = (d.tabs || []).filter(function (t) { return t.store === "rchat"; });
      }, function () {});
    }, 800);
  }
  function adopt(d) {                          /* gandalf's lab tabs + sets become ours (keeping when we last looked) */
    var mine = (d.tabs || []).filter(function (t) { return t.store !== "rchat"; }), local = list(), seenBy = {};
    local.forEach(function (x) { seenBy[x.id] = x.seen; });
    var a = mine.map(function (t) { var r = rows[t.id];         /* this page's index wins for title/project — no echo push */
      return { id: t.id, store: r ? r.store : t.store, t: r ? r.title : t.t, p: r ? (r.project || "") : t.p, seen: seenBy[t.id] || t.seen || 0 }; });
    if (cur && !a.some(function (x) { return x.id === cur; })) { var c = local.filter(function (x) { return x.id === cur; })[0]; if (c) a.unshift(c); }
    try { localStorage.setItem(KEY, JSON.stringify(a.slice(0, MAX))); localStorage.setItem(SETS, JSON.stringify((d.sets || []).slice(0, MAXSETS))); } catch (e) {}
    srvSig = sig();
  }
  function pull() {
    if (!o || !o.get) return;
    o.get("worktabs").then(function (d) {
      if (!d || d.rev == null) return;
      others = (d.tabs || []).filter(function (t) { return t.store === "rchat"; });
      if (d.rev !== srvRev && !dirty) {
        var srvLab = (d.tabs || []).some(function (t) { return t.store !== "rchat"; }) || (d.sets || []).length;
        srvRev = d.rev;
        if (!srvLab && (list().length || sets().length)) { srvSig = ""; push(); }   /* first sync: gandalf learns this browser's tabs */
        else {
          adopt(d);
          var a = list(), i = a.map(function (x) { return x.id; }).indexOf(cur);   /* the chat on screen goes to the front */
          if (i > 0) { var c = a.splice(i, 1)[0]; c.seen = now(); a.unshift(c); save(a); } else if (i < 0 && !a.length) push();
        }
      }
      draw();
    }, function () {});
  }
  function sets() { try { var a = JSON.parse(localStorage.getItem(SETS) || "[]"); return Array.isArray(a) ? a.filter(function (x) { return x && x.name && Array.isArray(x.tabs); }) : []; } catch (e) { return []; } }
  function saveSets(a) { try { localStorage.setItem(SETS, JSON.stringify(a.slice(0, MAXSETS))); } catch (e) {} push(); }
  function saveSet(name) {                     /* same name = replace; newest first */
    name = String(name || "").trim().slice(0, 40); if (!name) return null;
    var tabs = list().map(function (x) { return { id: x.id, store: x.store, t: x.t || "", p: x.p || "" }; }); if (!tabs.length) return null;
    var low = name.toLowerCase();
    saveSets([{ name: name, tabs: tabs, at: now() }].concat(sets().filter(function (x) { return x.name.toLowerCase() !== low; })));
    return name;
  }
  function forgetSet(name) { saveSets(sets().filter(function (x) { return x.name !== name; })); draw(); }
  function openSet(name) {                     /* the set's tabs become the open tabs (chats that are gone are skipped) */
    var st = sets().filter(function (x) { return x.name === name; })[0]; if (!st) return false;
    var t = now(), a = st.tabs.filter(function (x) { return !loaded || rows[x.id]; })
      .map(function (x) { return { id: x.id, store: x.store, t: x.t, p: x.p, seen: t }; });
    if (!a.length) return false;
    save(a); cur = ""; draw(); open(a[0]); return true;
  }
  function same(store) { return !!o && (store === o.app || (o.app === "labchat" && store === "improve")); }
  function el(t, cls, txt) { var e = document.createElement(t); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }

  function touch(id, store) {
    if (!id) return;
    var was = cur; cur = id;
    var a = list(), had = a.filter(function (x) { return x.id === id; })[0], first = a[0] && a[0].id === id;
    var r = rows[id], e = had || { id: id, store: store || (o && o.app) || "lab", t: "", p: "" };
    e.seen = Math.max(now(), r ? r.at : 0);
    if (store) e.store = store;
    save([e].concat(a.filter(function (x) { return x.id !== id; })));
    if (!first || !had || was !== id) draw(); else markActive();
  }
  function close(id) {
    var a = list().filter(function (x) { return x.id !== id; });
    save(a);
    if (id === cur && a.length) { cur = ""; open(a[0]); }
    draw();
  }

  /* group key: a big project (has a style) · 🎨 content (any other project) · "" none */
  function gkey(p) { return !p ? "" : idx.styles[p] ? p : "content"; }
  function gstyle(k) {
    var s = idx.styles[k], dark = document.documentElement.dataset.theme !== "light";
    if (!s) return { bg: "var(--panel2)", fg: "var(--dim)", bar: "var(--line)", sym: k ? "🎨" : "○" };
    return { bg: dark ? s.dark_bg : s.light_bg, fg: dark ? s.dark_tx : s.light_tx, bar: s.dark_bg || s.light_bg, sym: s.symbol || "●" };
  }
  function gname(k) { return !k ? "No project" : k === "content" ? "Content" : k; }
  function groups(a) {                         /* W2: keep newest-first, but tabs of one project sit together */
    var order = [], by = {};
    a.forEach(function (x) { var k = gkey(x.p); if (!by[k]) { by[k] = []; order.push(k); } by[k].push(x); });
    return order.map(function (k) { return { key: k, tabs: by[k] }; });
  }
  function dot(x) {
    if (x.id === cur) return false;
    var r = rows[x.id]; if (!r) return false;
    return r.label === "Waiting on you" || (r.at || 0) > (x.seen || 0) + 1;
  }

  function css() {
    if (document.getElementById("wt-css")) return;
    var s = el("style"); s.id = "wt-css";
    s.textContent =
      "#wt-strip{display:flex;gap:6px;align-items:center;overflow-x:auto;overscroll-behavior-x:contain;scrollbar-width:thin;" +
      "padding:6px 10px;margin:0;border-bottom:1px solid var(--line);background:var(--bg);scroll-margin-top:140px;-webkit-overflow-scrolling:touch}" +
      "#wt-strip[hidden]{display:none}" +
      ".wt-g{flex:0 0 auto;font-size:.9rem;font-weight:700;letter-spacing:.03em;text-transform:uppercase;border-radius:999px;" +
      "padding:4px 10px;white-space:nowrap;margin-left:4px}" +
      ".wt-g:first-child{margin-left:0}" +
      ".wt-tab{flex:0 0 auto;display:flex;align-items:center;gap:4px;min-height:44px;max-width:min(220px,46vw);padding:0 0 0 10px;font-size:max(1rem,17px);" +
      "border:1px solid var(--line);border-left-width:4px;border-radius:10px;background:var(--panel);color:var(--text);" +
      "cursor:pointer;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}" +
      ".wt-tab.on{background:var(--panel2);border-top-color:var(--accent);border-right-color:var(--accent);border-bottom-color:var(--accent);font-weight:700}" +
      ".wt-tab .wt-t{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}" +
      ".wt-tab .wt-d{width:9px;height:9px;border-radius:50%;background:var(--accent);flex:0 0 auto}" +
      ".wt-tab .wt-x{min-height:44px;min-width:44px;border:0;background:transparent;color:var(--dim);font-size:1.05rem;cursor:pointer;border-radius:0 8px 8px 0}" +
      ".wt-tab .wt-x:hover{background:var(--line)}" +
      "@media (max-width:700px){.wt-gn{display:none}.wt-g{padding:4px 8px}}" +
      ".wt-sets{flex:0 0 auto;min-height:44px;min-width:52px;padding:0 10px;border:1px dashed var(--line);border-radius:10px;" +
      "background:transparent;color:var(--text);cursor:pointer;font-size:max(1rem,17px);margin-left:4px}" +
      ".wt-menu .wt-ph{color:var(--text);min-height:44px;display:flex;align-items:center}" +
      ".wt-menu{position:fixed;z-index:62;background:var(--panel);border:1px solid var(--line);border-radius:10px;display:flex;" +
      "flex-direction:column;min-width:200px;max-height:70vh;overflow:auto;box-shadow:0 8px 24px rgba(0,0,0,.4)}" +
      ".wt-menu .wt-mh{padding:8px 14px;color:var(--dim);font-size:.95rem;border-bottom:1px solid var(--line)}" +
      ".wt-menu button{min-height:46px;text-align:left;padding:8px 14px;border:0;border-bottom:1px solid var(--line);" +
      "background:transparent;color:var(--text);cursor:pointer;font-size:1rem}" +
      ".wt-menu button:last-child{border-bottom:0}";
    document.head.appendChild(s);
  }

  function open(x) {
    var r = rows[x.id] || x, store = r.store || x.store;
    if (same(store) && o.onOpen) { o.onOpen({ id: x.id, store: store, title: r.title || x.t, project: r.project || x.p }); return; }
    var h = HREF[store]; if (h) location.href = h + "?chat=" + encodeURIComponent(x.id);
  }

  function menu(x, anchor) {
    var old = document.getElementById("wt-menu"); if (old) old.remove();
    var m = el("div", "wt-menu"); m.id = "wt-menu"; m.setAttribute("role", "menu");
    function act(label, fn) { var b = el("button", null, label); b.type = "button"; b.onclick = function () { m.remove(); fn(); }; m.appendChild(b); }
    m.appendChild(el("div", "wt-mh", "🗂 Move “" + (x.t || "chat") + "” to"));
    (idx.projects || []).filter(function (p) { return p !== "content" && p !== x.p; }).forEach(function (p) {
      act(gstyle(p).sym + " " + p, function () { move(x, p); });
    });
    act("🎨 Content / other…", function () { var p = prompt("Project or content shelf name", x.p && !idx.styles[x.p] ? x.p : ""); if (p != null && p.trim()) move(x, p.trim()); });
    if (x.p) act("○ No project", function () { move(x, ""); });
    act("✕ Close this tab", function () { close(x.id); });
    if (list().length > 1) act("✕ Close the other tabs", function () { save(list().filter(function (y) { return y.id === x.id; })); draw(); });
    document.body.appendChild(m);
    var b = anchor.getBoundingClientRect(), w = window.innerWidth || 412;
    m.style.top = Math.round(b.bottom + 4) + "px"; m.style.left = Math.max(8, Math.min(Math.round(b.left), w - 216)) + "px";
    setTimeout(function () { document.addEventListener("click", function h(e) { if (!m.contains(e.target)) { m.remove(); document.removeEventListener("click", h); } }); }, 0);
  }
  function move(x, p) {
    var a = list(); a.forEach(function (y) { if (y.id === x.id) y.p = p; }); save(a); draw();
    if (o && o.post) o.post("meta", { id: x.id, project: p }).then(function () { reload(); }, function () {});
  }

  function tab(x) {
    var st = gstyle(gkey(x.p));
    var b = el("div", "wt-tab" + (x.id === cur ? " on" : "")); b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", x.id === cur ? "true" : "false"); b.tabIndex = 0;
    b.dataset.id = x.id; b.style.borderLeftColor = st.bar; b.title = (x.t || "Chat") + (x.p ? " · " + x.p : "") + " — hold for Move / Close";
    var t = el("span", "wt-t", x.t || "Chat"); b.appendChild(t);
    if (dot(x)) { var d = el("span", "wt-d"); d.title = "Changed since you looked"; b.appendChild(d); }
    var cx = el("button", "wt-x", "×"); cx.type = "button"; cx.setAttribute("aria-label", "Close tab " + (x.t || "")); cx.dataset.wtx = x.id;
    b.appendChild(cx);
    var held = false, tm = 0;
    b.onpointerdown = function (e) { if (e.target === cx) return; held = false; clearTimeout(tm); tm = setTimeout(function () { held = true; menu(x, b); }, HOLD); };
    b.onpointerup = b.onpointerleave = b.onpointercancel = function () { clearTimeout(tm); };
    b.oncontextmenu = function (e) { if (e.preventDefault) e.preventDefault(); clearTimeout(tm); held = true; menu(x, b); };
    b.onclick = function (e) {
      if (e && e.target === cx) { close(x.id); return; }
      if (held) { held = false; return; }
      if (x.id !== cur) open(x);
    };
    b.onkeydown = function (e) { if (e.key === "Enter" || e.key === " ") { if (e.preventDefault) e.preventDefault(); if (x.id !== cur) open(x); } };
    return b;
  }

  function draw() {
    if (!strip) return;
    var a = list();
    if (loaded) {                                     /* drop chats that are gone (archived / filed private) */
      var keep = a.filter(function (x) { return rows[x.id] || x.id === cur || (x.seen || 0) > loadedAt - 30; });   /* a new chat may not be indexed yet */
      if (keep.length !== a.length) { a = keep; save(a); }
      a.forEach(function (x) { var r = rows[x.id]; if (r) { x.t = r.title; x.p = r.project || ""; x.store = r.store; } });
      save(a);
    }
    strip.replaceChildren();
    var ns = sets().length;
    strip.hidden = a.length < 2 && !ns && !others.length;
    if (strip.hidden) return;
    if (a.length < 2) { if (others.length) strip.appendChild(phoneBtn()); strip.appendChild(setsBtn(ns)); return; }   /* 📚 / 📱 alone */
    groups(a).forEach(function (g) {
      var st = gstyle(g.key), lab = el("span", "wt-g", st.sym); lab.appendChild(el("span", "wt-gn", " " + gname(g.key))); lab.title = gname(g.key);
      lab.style.background = st.bg; lab.style.color = st.fg; strip.appendChild(lab);
      g.tabs.forEach(function (x) { strip.appendChild(tab(x)); });
    });
    if (others.length) strip.appendChild(phoneBtn());
    strip.appendChild(setsBtn(ns));
  }
  function phoneBtn() {                        /* W4: Iris research chats open on the phone — listed, not opened here */
    var b = el("button", "wt-sets wt-phone", "📱 " + others.length + " on phone"); b.type = "button";
    b.title = "Chats open in Iris on your phone"; b.setAttribute("aria-label", others.length + " chats open on your phone");
    b.onclick = function () {
      var old = document.getElementById("wt-menu"); if (old) old.remove();
      var m = el("div", "wt-menu"); m.id = "wt-menu";
      m.appendChild(el("div", "wt-mh", "📱 Open in Iris ▸ 💬 Research chat on your phone"));
      others.forEach(function (t) { m.appendChild(el("div", "wt-mh wt-ph", "💬 " + (t.t || "Iris chat"))); });
      place(m, b);
    };
    return b;
  }
  function setsBtn(ns) {
    var b = el("button", "wt-sets", "📚" + (ns ? " " + ns : "")); b.type = "button";
    b.title = "📚 Tab sets — save these tabs, or reopen a saved set"; b.setAttribute("aria-label", "Tab sets");
    b.onclick = function () { setsMenu(b); };
    return b;
  }
  function setsMenu(anchor) {
    var old = document.getElementById("wt-menu"); if (old) old.remove();
    var m = el("div", "wt-menu"); m.id = "wt-menu"; m.setAttribute("role", "menu");
    function act(label, fn, cls) { var b = el("button", cls || null, label); b.type = "button"; b.onclick = function () { m.remove(); fn(); }; m.appendChild(b); }
    var a = list(), ss = sets();
    m.appendChild(el("div", "wt-mh", "📚 Tab sets"));
    if (a.length) act("💾 Save " + (a.length === 1 ? "this tab" : "these " + a.length + " tabs") + " as a set…", function () {
      var def = (a[0] && a[0].p) ? a[0].p + " " + new Date().toLocaleDateString(undefined, { weekday: "short" }) : "";
      var n = prompt("Name this set (same name replaces it)", def);
      if (n != null && saveSet(n)) draw();
    });
    ss.forEach(function (x) { act("▶ " + x.name + " · " + x.tabs.length, function () { openSet(x.name); }, "wt-set"); });
    if (ss.length) act("🗑 Forget a set…", function () {
      var m2 = el("div", "wt-menu"); m2.id = "wt-menu"; m2.appendChild(el("div", "wt-mh", "🗑 Forget which set?"));
      ss.forEach(function (x) { var b = el("button", null, "🗑 " + x.name); b.type = "button"; b.onclick = function () { m2.remove(); forgetSet(x.name); }; m2.appendChild(b); });
      place(m2, anchor);
    });
    place(m, anchor);
  }
  function place(m, anchor) {
    document.body.appendChild(m);
    var b = anchor.getBoundingClientRect(), w = window.innerWidth || 412;
    m.style.top = Math.round(b.bottom + 4) + "px"; m.style.left = Math.max(8, Math.min(Math.round(b.left), w - 216)) + "px";
    setTimeout(function () { document.addEventListener("click", function h(e) { if (!m.contains(e.target)) { m.remove(); document.removeEventListener("click", h); } }); }, 0);
  }
  function markActive() { if (!strip) return; strip.childNodes.forEach && strip.childNodes.forEach(function (n) {
    if (n.dataset && n.dataset.id) { var on = n.dataset.id === cur; n.classList.toggle("on", on); n.setAttribute("aria-selected", on ? "true" : "false"); } }); }

  function reload() {
    if (!o || !o.get) return;
    pull();
    o.get("index").then(function (d) {
      if (!d || !d.chats) return;
      idx = { chats: d.chats, projects: d.projects || [], styles: d.styles || {} };
      rows = {}; d.chats.forEach(function (c) { rows[c.id] = c; });
      loaded = true; loadedAt = now();
      var a = list(), r = rows[cur]; if (r) { a.forEach(function (x) { if (x.id === cur) x.seen = Math.max(x.seen || 0, r.at); }); save(a); }
      draw();
    }, function () {});
  }

  function mount(opts) {
    o = opts || {}; css();
    strip = el("div"); strip.id = "wt-strip"; strip.setAttribute("role", "tablist"); strip.setAttribute("aria-label", "Open work tabs"); strip.hidden = true;
    var at = o.at; if (at && at.parentNode) at.parentNode.insertBefore(strip, at); else document.body.insertBefore(strip, document.body.firstChild);
    draw(); reload();
    setInterval(function () { if (!document.hidden) reload(); }, POLL);
    return { reload: reload, close: close, list: list, sets: sets, saveSet: saveSet, openSet: openSet };
  }

  window.WorkTabs = { mount: mount, touch: touch, _t: { others: function () { return others; }, rev: function () { return srvRev; }, groups: groups, gkey: gkey, dot: dot, list: list, sets: sets, saveSet: saveSet, openSet: openSet, forgetSet: forgetSet, rows: function () { return rows; } } };
})();

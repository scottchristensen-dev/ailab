/* 🗂 Chat sidebar — one index across 🧭 Guided · 🛠 Improve · 📱 Ask Iris (Scott 2026-11-28).
 * Self-contained. Uses the host page's theme vars (--bg/--panel/--line/--text/--accent…).
 * ChatSidebar.mount({ get, post, app, onOpen, projectHead }):
 *   get(sub)  → GET  /api/guided/<sub>  returns JSON   (sub: "index?project=…&q=…")
 *   post(sub,body) → POST /api/guided/<sub>
 *   app       → this page's store id ("lab" Guided, "labchat" Improve) — its own chats open in place
 *   onOpen(chat) → host opens a same-app chat; cross-app rows navigate by href
 *   projectHead(project) → optional {next, continue_phrase, onContinue, onConsolidate} for the project panel
 * threads → optional {onContinue(t), onCheck(t)}: adds the 🧵 Threads tab (work sessions from handoffs, 2026-11-29)
 * Desktop ≥900px: fixed 288px left column (body gets margin-left). Phone: ☰ opens a full-height drawer. */
(function () {
  "use strict";
  var OPEN_HREF = { lab: "/guided", labchat: "/improve", iris: null, improve: "/improve", rchat: null };
  var APP_ICON = { lab: "🧭", labchat: "🛠", improve: "🛠", iris: "📱", rchat: "📱" };

  /* 🎨 project colours — same FNV-1a + muted palette as Hermes index.py / Iris (2026-11-28) */
  var PAL = [["#CFE0CF","#1A2033","#3B5A44","#E8DFC8"],["#D3E1EF","#1A2033","#34506B","#E8DFC8"],["#EBDCC3","#1A2033","#5B4A33","#E8DFC8"],
    ["#E8D1D4","#1A2033","#5E3F47","#E8DFC8"],["#D8DCE3","#1A2033","#3E4656","#E8DFC8"],["#EBDFB8","#1A2033","#5E5024","#E8DFC8"],
    ["#DED7EA","#1A2033","#4A4160","#E8DFC8"],["#D7DFC4","#1A2033","#45522F","#E8DFC8"]];
  var SYM = ["●","■","▲","◆","★","⬟","⬢","✚"];
  function projStyle(pid) {
    var h = 0x811C9DC5, b = new TextEncoder().encode(String(pid || "").toLowerCase());
    for (var i = 0; i < b.length; i++) { h ^= b[i]; h = Math.imul(h, 0x01000193) >>> 0; }
    var p = PAL[h % 8], dark = document.documentElement.dataset.theme !== "light";
    return { bg: dark ? p[2] : p[0], fg: dark ? p[3] : p[1], sym: SYM[(h >>> 8) % 8] };
  }
  function paint(e, pid) { var st = projStyle(pid); e.style.background = st.bg; e.style.color = st.fg; e.style.borderColor = st.bg; return st; }
  var CAP = 6;   /* rows per time group before "Show more" — less scrolling */

  function el(t, cls, txt) { var e = document.createElement(t); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function fmtWhen(ts) {
    var d = new Date(ts * 1000), now = new Date(), day = 864e5;
    var a = new Date(d.getFullYear(), d.getMonth(), d.getDate()), b = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var diff = (b - a) / day;
    if (diff <= 0) return "Today"; if (diff === 1) return "Yesterday"; if (diff < 7) return "This week"; return "Older";
  }

  function css() {
    if (document.getElementById("cs-css")) return;
    var s = el("style"); s.id = "cs-css";
    s.textContent =
      "#cs-tog{position:fixed;top:8px;left:8px;z-index:60;min-height:44px;min-width:44px;border-radius:12px;border:1px solid var(--line);" +
      "background:var(--panel);color:var(--text);font-size:1.3rem;cursor:pointer}" +
      "#cs-side{position:fixed;top:0;bottom:0;left:0;width:288px;z-index:59;background:var(--panel);border-right:1px solid var(--line);" +
      "display:flex;flex-direction:column;transform:translateX(-100%);transition:transform .22s ease;overflow:hidden}" +
      "#cs-side.cs-show{transform:none}" +
      "#cs-back{position:fixed;inset:0;z-index:58;background:rgba(0,0,0,.45);opacity:0;pointer-events:none;transition:opacity .22s}" +
      "#cs-back.cs-show{opacity:1;pointer-events:auto}" +
      "#cs-side .cs-top{display:flex;gap:6px;padding:10px;border-bottom:1px solid var(--line)}" +
      "#cs-side .cs-scroll{overflow:auto;padding:8px;display:flex;flex-direction:column;gap:6px;flex:1}" +
      ".cs-btn{min-height:44px;padding:8px 12px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);color:var(--text);cursor:pointer;font-size:1rem}" +
      ".cs-btn.pri{background:var(--accent);color:var(--accent-ink);border-color:var(--accent);font-weight:600}" +
      "#cs-q{flex:1;min-height:44px;padding:8px 12px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);color:var(--text);font-size:1rem}" +
      ".cs-h{font-size:.95rem;color:var(--dim);margin:8px 4px 2px;text-transform:uppercase;letter-spacing:.04em}" +
      ".cs-row{display:flex;align-items:center;gap:8px;min-height:48px;padding:8px 10px;border-radius:10px;border:1px solid transparent;cursor:pointer;color:var(--text)}" +
      ".cs-row:hover{background:var(--panel2);border-color:var(--line)}" +
      ".cs-row .cs-t{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:1.02rem}" +
      ".cs-row .cs-sub{font-size:.95rem;color:var(--dim);white-space:nowrap}" +
      ".cs-x{min-height:40px;min-width:40px;border:0;background:transparent;color:var(--dim);cursor:pointer;font-size:1.1rem;border-radius:8px}" +
      ".cs-x:hover{background:var(--line)}" +
      ".cs-proj{display:flex;flex-wrap:wrap;gap:6px;padding:0 4px}" +
      ".cs-chip{min-height:40px;padding:6px 12px;border-radius:999px;border:1px solid var(--line);background:var(--panel2);color:var(--text);cursor:pointer;font-size:.95rem}" +
      ".cs-chip.on{border-color:var(--accent);background:var(--calm);font-weight:600}" +
      ".cs-head{border:1px solid var(--accent);border-radius:12px;background:var(--panel2);padding:10px;display:grid;gap:8px;margin:4px}" +
      ".cs-menu{position:fixed;z-index:61;background:var(--panel);border:1px solid var(--line);border-radius:10px;display:flex;flex-direction:column;min-width:170px;box-shadow:0 8px 24px rgba(0,0,0,.4)}" +
      ".cs-menu button{min-height:46px;text-align:left;padding:8px 14px;border:0;border-bottom:1px solid var(--line);background:transparent;color:var(--text);cursor:pointer;font-size:1rem}" +
      ".cs-menu button:last-child{border-bottom:0}" +
      "#cs-side{width:min(300px,86vw)}" +
      ".cs-row{border-left:3px solid transparent}" +
      ".cs-more{min-height:40px;border:1px dashed var(--line);border-radius:10px;background:transparent;color:var(--dim);cursor:pointer;font-size:.95rem}" +
      ".cs-head .cs-pn{font-weight:700;letter-spacing:.04em;text-transform:uppercase;font-size:1.05rem;border-radius:8px;padding:6px 10px;text-align:center}" +
      /* 🧵 Threads tab (2026-11-29) */
      ".cs-tabs{display:flex;gap:6px;padding:8px 10px 0}" +
      ".cs-tab{flex:1;min-height:44px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);color:var(--text);cursor:pointer;font-size:1rem}" +
      ".cs-tab.on{border-color:var(--accent);background:var(--calm);font-weight:700}" +
      ".cs-card{border:1px solid var(--line);border-left-width:4px;border-radius:12px;background:var(--panel2);padding:10px;display:grid;gap:6px}" +
      ".cs-card .cs-nm{font-weight:700;font-size:1.05rem;cursor:pointer;display:flex;gap:6px;align-items:baseline}" +
      ".cs-card .cs-nm span:first-child{flex:1;min-width:0}" +
      ".cs-card .cs-meta{color:var(--dim);font-size:.95rem}" +
      ".cs-card .cs-wait{font-size:.98rem;line-height:1.35;white-space:normal;display:-webkit-box;-webkit-line-clamp:2;line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}" +
      ".cs-card.full .cs-wait{display:block}" +
      ".cs-card .cs-acts{display:flex;gap:6px}.cs-card .cs-acts .cs-btn{flex:0 0 52px;padding:6px;font-size:1.15rem}" +
      ".cs-card .cs-acts .cs-btn.pri{flex:1 1 auto;white-space:nowrap;font-size:1rem}" +
      /* phone: the fixed ☰ sits over the drawer's top-left corner — keep ＋ New clear of it */
      "#cs-side .cs-top{padding-left:62px}" +
      /* an input's built-in width (~20 chars) pushed the drawer 110 px wider than the phone (touch test 2026-11-29) */
      "#cs-q{min-width:0;width:0}#cs-side .cs-top,#cs-side .cs-scroll,.cs-card,.cs-proj{min-width:0;max-width:100%;box-sizing:border-box}" +
      ".cs-card .cs-sess{display:grid;gap:2px;font-size:.92rem;color:var(--dim);border-top:1px solid var(--line);padding-top:6px}" +
      /* 🖥 desktop: compact — mouse, many chats at a glance */
      "@media(min-width:900px){#cs-side{transform:none;width:260px}#cs-tog{display:none}#cs-back{display:none}body.cs-push{margin-left:260px}body.cs-push footer{left:260px}" +
      "#cs-side .cs-top{padding:8px}#cs-side .cs-scroll{gap:2px;padding:6px}" +
      ".cs-row{min-height:34px;padding:3px 8px;gap:6px}.cs-row .cs-t{font-size:.95rem}.cs-x{min-height:28px;min-width:28px;font-size:1rem}" +
      ".cs-chip{min-height:30px;padding:3px 10px;font-size:.95rem}.cs-btn,#cs-q{min-height:36px;padding:5px 10px;font-size:.95rem}" +
      ".cs-h{font-size:.95rem;margin:6px 4px 1px}.cs-more{min-height:30px;font-size:.95rem}.cs-head{padding:8px;gap:6px}}";
    document.head.appendChild(s);
  }

  function mount(o) {
    css();
    var PK = "ailab.cs.project." + (o.app || "");
    var state = { project: (function () { try { return localStorage.getItem(PK) || ""; } catch (e) { return ""; } })(), q: "", open: {}, data: { chats: [], projects: [] } };
    function setProj(p) { state.project = p || ""; try { localStorage.setItem(PK, state.project); } catch (e) {} load(); if (o.onProject) o.onProject(state.project); }
    var tog = el("button", null, "☰"); tog.id = "cs-tog"; tog.setAttribute("aria-label", "Chats");
    var back = el("div"); back.id = "cs-back";
    var side = el("div"); side.id = "cs-side";
    var top = el("div", "cs-top");
    var neu = el("button", "cs-btn pri", "＋ New"); neu.style.flex = "0 0 auto";
    var q = el("input"); q.id = "cs-q"; q.placeholder = "🔍 Search"; q.setAttribute("aria-label", "Search chats");
    top.appendChild(neu); top.appendChild(q);
    var scroll = el("div", "cs-scroll");
    var TK = "ailab.cs.tab." + (o.app || ""), tabs = null;
    state.tab = o.threads ? ((function () { try { return localStorage.getItem(TK); } catch (e) { return null; } })() || "threads") : "chats";
    side.appendChild(top);
    if (o.threads) {
      tabs = el("div", "cs-tabs");
      [["threads", "🧵 Threads"], ["chats", "💬 Chats"]].forEach(function (p) {
        var b = el("button", "cs-tab", p[1]); b.type = "button"; b.dataset.tab = p[0];
        b.onclick = function () { state.tab = p[0]; try { localStorage.setItem(TK, p[0]); } catch (e) {} load(); };
        tabs.appendChild(b);
      });
      side.appendChild(tabs);
    }
    side.appendChild(scroll);
    document.body.appendChild(tog); document.body.appendChild(back); document.body.appendChild(side);
    if (window.matchMedia("(min-width:900px)").matches) document.body.classList.add("cs-push");

    function openDrawer(v) { side.classList.toggle("cs-show", v); back.classList.toggle("cs-show", v); }
    tog.onclick = function () { openDrawer(!side.classList.contains("cs-show")); };
    back.onclick = function () { openDrawer(false); };
    neu.onclick = function () { if (o.onNew) o.onNew(); else location.href = (OPEN_HREF[o.app] || "/") + "?new=1"; };
    var qt; q.oninput = function () { clearTimeout(qt); qt = setTimeout(function () { state.q = q.value.trim(); load(); }, 180); };

    function openChat(c) {
      if (c.store === o.app || (o.app === "labchat" && c.store === "improve") || (o.app === "lab" && c.store === "lab")) {
        if (o.onOpen) { o.onOpen(c); openDrawer(false); return; }
      }
      var href = OPEN_HREF[c.store];
      if (href) location.href = href + "?chat=" + encodeURIComponent(c.id);
      else alert(c.app + " chats open on your phone in Ask Iris.");
    }

    function rowMenu(c, anchor) {
      var old = document.getElementById("cs-menu"); if (old) old.remove();
      var m = el("div", "cs-menu"); m.id = "cs-menu";
      function act(label, fn) { var b = el("button", null, label); b.onclick = function () { m.remove(); fn(); }; m.appendChild(b); }
      act(c.pinned ? "📌 Unpin" : "📌 Pin", function () { meta(c.id, { pinned: !c.pinned }); });
      act("✏️ Rename", function () { var t = prompt("Rename this chat", c.title); if (t != null) meta(c.id, { title: t }); });
      act("🗂 Move to project…", function () { var p = prompt("Project name (blank = none)", c.project || ""); if (p != null) meta(c.id, { project: p }); });
      act("🗄 Archive", function () { meta(c.id, { archived: true }); });
      document.body.appendChild(m);
      var r = anchor.getBoundingClientRect();
      m.style.top = Math.min(r.bottom, window.innerHeight - m.offsetHeight - 8) + "px";
      m.style.left = Math.min(r.left, window.innerWidth - m.offsetWidth - 8) + "px";
      setTimeout(function () { document.addEventListener("click", function h(e) { if (!m.contains(e.target)) { m.remove(); document.removeEventListener("click", h); } }); }, 0);
    }

    function rowEl(c) {
      var row = el("div", "cs-row");
      row.appendChild(el("span", null, c.status + " " + (APP_ICON[c.store] || "")));
      var t = el("div", "cs-t", (c.pinned ? "📌 " : "") + c.title); row.appendChild(t);
      if (c.project) { var rs = projStyle(c.project); row.style.borderLeftColor = rs.bg;
        if (!state.project) { var sub = el("span", "cs-sub", rs.sym + " " + c.project); row.appendChild(sub); } }
      var x = el("button", "cs-x", "⋯"); x.setAttribute("aria-label", "Chat menu");
      x.onclick = function (e) { e.stopPropagation(); rowMenu(c, x); };
      row.appendChild(x);
      row.onclick = function () { openChat(c); };
      return row;
    }

    function projectHead() {
      if (!state.project) return null;
      var h = el("div", "cs-head");
      var pn = el("div", "cs-pn"); var pst = paint(pn, state.project); pn.textContent = pst.sym + " " + state.project; h.appendChild(pn);
      h.style.borderColor = pst.bg;
      var ph = o.projectHead && o.projectHead(state.project);
      if (ph && ph.next) { var n = el("div", "cs-sub"); n.textContent = "➡️ " + ph.next; n.style.whiteSpace = "normal"; h.appendChild(n); }
      var row = el("div"); row.style.display = "flex"; row.style.gap = "6px";
      if (ph && ph.onContinue) { var b = el("button", "cs-btn pri", "▶ Continue"); b.onclick = ph.onContinue; row.appendChild(b); }
      if (ph && ph.onConsolidate) { var c2 = el("button", "cs-btn", "🔄 Consolidate"); c2.onclick = ph.onConsolidate; row.appendChild(c2); }
      if (row.childNodes.length) h.appendChild(row);
      return h;
    }


    /* 🧵 one card per work thread: where it stands + ▶ Continue · 📋 Copy · 🗺 Check */
    function copyText(txt, btn) {
      function done() { var o0 = btn.textContent; btn.textContent = "✅"; setTimeout(function () { btn.textContent = o0; }, 1500); }
      if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(txt).then(done, function () { prompt("Copy this:", txt); }); }
      else prompt("Copy this:", txt);
    }
    function threadCard(t) {
      var c = el("div", "cs-card");
      if (t.project) c.style.borderLeftColor = projStyle(t.project).bg;
      var nm = el("div", "cs-nm"); nm.appendChild(el("span", null, "🧵 " + t.name));
      var when = el("span", "cs-meta", t.last.slice(5).replace("-", "/")); nm.appendChild(when); c.appendChild(nm);
      var meta = (t.step ? "Step " + t.step + " · " : "") + t.count + (t.count === 1 ? " session" : " sessions")
        + (t.project ? " · " + projStyle(t.project).sym + " " + t.project : "") + (t.only_project ? " · ☁ " + t.only_project + " only in Project" : "");
      c.appendChild(el("div", "cs-meta", meta));
      var w = (t.waiting || [])[0];
      var line = t.state === "waiting" ? "⏳ " + w : t.state === "next" ? "➡️ Next: " + w : "✅ Nothing waiting";
      if (t.newest_only_in_project) line = "☁ Newest session is only in the claude.ai Project. " + (w ? "Before it: " + w : "");
      c.appendChild(el("div", "cs-wait", line));
      var acts = el("div", "cs-acts");
      var go = el("button", "cs-btn pri", "▶ Continue"); go.type = "button";
      go.onclick = function () { openDrawer(false); o.threads.onContinue(t); };
      var cp = el("button", "cs-btn", "📋"); cp.type = "button"; cp.title = "Copy the continue phrase: " + t.phrase;
      cp.setAttribute("aria-label", "Copy the continue phrase");
      cp.onclick = function () { copyText(t.phrase, cp); };
      var ck = el("button", "cs-btn", "🗺"); ck.type = "button"; ck.title = "Check where this stands";
      ck.setAttribute("aria-label", "Check where this stands");
      ck.onclick = function () { openDrawer(false); o.threads.onCheck(t); };
      acts.appendChild(go); acts.appendChild(cp); acts.appendChild(ck); c.appendChild(acts);
      var sess = null;
      nm.onclick = function () {
        c.classList.toggle("full");
        if (sess) { sess.remove(); sess = null; return; }
        sess = el("div", "cs-sess");
        (t.sessions || []).slice(0, 15).forEach(function (s) {
          sess.appendChild(el("div", null, (s.where === "project" ? "☁ " : "📄 ") + s.date.slice(5) + " · " + s.file.replace(/^HANDOFF_\d{4}-\d{2}-\d{2}_/, "").replace(/\.md$/, "")));
        });
        sess.appendChild(el("div", null, "📋 " + t.phrase)); c.appendChild(sess);
      };
      return c;
    }
    function renderThreads() {
      var arr = state.threads || [];
      scroll.appendChild(el("div", "cs-h", "🧵 Work threads · newest first"));
      var lim = (state.open.threads || state.q) ? arr.length : 12;
      arr.slice(0, lim).forEach(function (t) { scroll.appendChild(threadCard(t)); });
      if (arr.length > lim) { var mb = el("button", "cs-more", "Show " + (arr.length - lim) + " more");
        mb.onclick = function () { state.open.threads = true; render(); }; scroll.appendChild(mb); }
      if (!arr.length) scroll.appendChild(el("div", "cs-sub", state.q ? "No thread matches that." : "No threads in the last 30 days."));
    }
    function render() {
      scroll.replaceChildren();
      var d = state.data;
      var pf = el("div"); pf.className = "cs-h"; pf.textContent = "🗂 Projects"; scroll.appendChild(pf);
      var chips = el("div", "cs-proj");
      var all = el("button", "cs-chip" + (state.project ? "" : " on"), "All"); all.onclick = function () { setProj(""); }; chips.appendChild(all);
      (d.projects || []).forEach(function (p) {
        var c = el("button", "cs-chip" + (state.project === p ? " on" : ""));
        var st = paint(c, p); c.textContent = st.sym + " " + p;
        if (state.project === p) c.style.boxShadow = "0 0 0 2px var(--accent)";
        c.onclick = function () { setProj(state.project === p ? "" : p); }; chips.appendChild(c);
      });
      scroll.appendChild(chips);
      if (tabs) [].forEach.call(tabs.children, function (b) { b.classList.toggle("on", b.dataset.tab === state.tab); });
      if (state.tab === "threads") { renderThreads(); return; }
      var ph = projectHead(); if (ph) scroll.appendChild(ph);
      var pinned = d.chats.filter(function (c) { return c.pinned; });
      if (pinned.length) { scroll.appendChild(Object.assign(el("div", "cs-h", "📌 Pinned"), {})); pinned.forEach(function (c) { scroll.appendChild(rowEl(c)); }); }
      var groups = {}, order = ["Today", "Yesterday", "This week", "Older"];
      d.chats.filter(function (c) { return !c.pinned; }).forEach(function (c) { (groups[fmtWhen(c.at)] = groups[fmtWhen(c.at)] || []).push(c); });
      order.forEach(function (g) {
        var arr = groups[g]; if (!arr) return;
        scroll.appendChild(el("div", "cs-h", "🕘 " + g + " · " + arr.length));
        var lim = (state.open[g] || state.q) ? arr.length : CAP;
        arr.slice(0, lim).forEach(function (c) { scroll.appendChild(rowEl(c)); });
        if (arr.length > lim) { var mb = el("button", "cs-more", "Show " + (arr.length - lim) + " more");
          mb.onclick = function () { state.open[g] = true; render(); }; scroll.appendChild(mb); }
      });
      if (!d.chats.length) scroll.appendChild(el("div", "cs-sub", "No chats yet."));
    }

    function load() {
      if (state.tab === "threads") {
        o.get("threads?days=30&project=" + encodeURIComponent(state.project) + "&q=" + encodeURIComponent(state.q))
          .then(function (r) { if (r && r.ok) { state.threads = r.threads; render(); } }).catch(function () {});
        if (state.data.projects && state.data.projects.length) return;            // chips need the chat index once
      }
      var qs = "index?project=" + encodeURIComponent(state.project) + "&q=" + encodeURIComponent(state.q);
      o.get(qs).then(function (r) { if (r && r.ok) { state.data = r; if (state.tab !== "threads") render(); else if (state.threads) render(); } }).catch(function () {});
    }
    function meta(id, body) { body.id = id; o.post("meta", body).then(load).catch(function () {}); }

    load();
    return { reload: load, open: function () { openDrawer(true); }, setProject: function (p) { if ((p || "") !== state.project) setProj(p); }, project: function () { return state.project; } };
  }
  window.ChatSidebar = { mount: mount, projStyle: projStyle };
})();

/* 🗂 Chat sidebar — one index across 🧭 Guided · 🛠 Improve · 📱 Ask Iris (Scott 2026-11-28).
 * Self-contained. Uses the host page's theme vars (--bg/--panel/--line/--text/--accent…).
 * ChatSidebar.mount({ get, post, app, onOpen, projectHead }):
 *   get(sub)  → GET  /api/guided/<sub>  returns JSON   (sub: "index?project=…&q=…")
 *   post(sub,body) → POST /api/guided/<sub>
 *   app       → this page's store id ("lab" Guided, "labchat" Improve) — its own chats open in place
 *   onOpen(chat) → host opens a same-app chat; cross-app rows navigate by href
 *   projectHead(project) → optional {next, continue_phrase, onContinue, onConsolidate} for the project panel
 * Desktop ≥900px: fixed 288px left column (body gets margin-left). Phone: ☰ opens a full-height drawer. */
(function () {
  "use strict";
  var OPEN_HREF = { lab: "/guided", labchat: "/improve", iris: null, improve: "/improve", rchat: null };
  var APP_ICON = { lab: "🧭", labchat: "🛠", improve: "🛠", iris: "📱", rchat: "📱" };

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
      ".cs-row .cs-sub{font-size:.8rem;color:var(--dim);white-space:nowrap}" +
      ".cs-x{min-height:40px;min-width:40px;border:0;background:transparent;color:var(--dim);cursor:pointer;font-size:1.1rem;border-radius:8px}" +
      ".cs-x:hover{background:var(--line)}" +
      ".cs-proj{display:flex;flex-wrap:wrap;gap:6px;padding:0 4px}" +
      ".cs-chip{min-height:40px;padding:6px 12px;border-radius:999px;border:1px solid var(--line);background:var(--panel2);color:var(--text);cursor:pointer;font-size:.95rem}" +
      ".cs-chip.on{border-color:var(--accent);background:var(--calm);font-weight:600}" +
      ".cs-head{border:1px solid var(--accent);border-radius:12px;background:var(--panel2);padding:10px;display:grid;gap:8px;margin:4px}" +
      ".cs-menu{position:fixed;z-index:61;background:var(--panel);border:1px solid var(--line);border-radius:10px;display:flex;flex-direction:column;min-width:170px;box-shadow:0 8px 24px rgba(0,0,0,.4)}" +
      ".cs-menu button{min-height:46px;text-align:left;padding:8px 14px;border:0;border-bottom:1px solid var(--line);background:transparent;color:var(--text);cursor:pointer;font-size:1rem}" +
      ".cs-menu button:last-child{border-bottom:0}" +
      "@media(min-width:900px){#cs-side{transform:none}#cs-tog{display:none}#cs-back{display:none}body.cs-push{margin-left:288px}body.cs-push footer{left:288px}}";
    document.head.appendChild(s);
  }

  function mount(o) {
    css();
    var state = { project: "", q: "", data: { chats: [], projects: [] } };
    var tog = el("button", null, "☰"); tog.id = "cs-tog"; tog.setAttribute("aria-label", "Chats");
    var back = el("div"); back.id = "cs-back";
    var side = el("div"); side.id = "cs-side";
    var top = el("div", "cs-top");
    var neu = el("button", "cs-btn pri", "＋ New"); neu.style.flex = "0 0 auto";
    var q = el("input"); q.id = "cs-q"; q.placeholder = "🔍 Search"; q.setAttribute("aria-label", "Search chats");
    top.appendChild(neu); top.appendChild(q);
    var scroll = el("div", "cs-scroll");
    side.appendChild(top); side.appendChild(scroll);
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
      if (!state.project && c.project) { var sub = el("span", "cs-sub", c.project); row.appendChild(sub); }
      var x = el("button", "cs-x", "⋯"); x.setAttribute("aria-label", "Chat menu");
      x.onclick = function (e) { e.stopPropagation(); rowMenu(c, x); };
      row.appendChild(x);
      row.onclick = function () { openChat(c); };
      return row;
    }

    function projectHead() {
      if (!state.project) return null;
      var h = el("div", "cs-head");
      h.appendChild(el("div", null, "🗂 " + state.project));
      var ph = o.projectHead && o.projectHead(state.project);
      if (ph && ph.next) { var n = el("div", "cs-sub"); n.textContent = "➡️ " + ph.next; n.style.whiteSpace = "normal"; h.appendChild(n); }
      var row = el("div"); row.style.display = "flex"; row.style.gap = "6px";
      if (ph && ph.onContinue) { var b = el("button", "cs-btn pri", "▶ Continue"); b.onclick = ph.onContinue; row.appendChild(b); }
      if (ph && ph.onConsolidate) { var c2 = el("button", "cs-btn", "🔄 Consolidate"); c2.onclick = ph.onConsolidate; row.appendChild(c2); }
      if (row.childNodes.length) h.appendChild(row);
      return h;
    }

    function render() {
      scroll.replaceChildren();
      var d = state.data;
      var pf = el("div"); pf.className = "cs-h"; pf.textContent = "🗂 Projects"; scroll.appendChild(pf);
      var chips = el("div", "cs-proj");
      var all = el("button", "cs-chip" + (state.project ? "" : " on"), "All"); all.onclick = function () { state.project = ""; load(); }; chips.appendChild(all);
      (d.projects || []).forEach(function (p) {
        var c = el("button", "cs-chip" + (state.project === p ? " on" : ""), p);
        c.onclick = function () { state.project = p; load(); }; chips.appendChild(c);
      });
      scroll.appendChild(chips);
      var ph = projectHead(); if (ph) scroll.appendChild(ph);
      var pinned = d.chats.filter(function (c) { return c.pinned; });
      if (pinned.length) { scroll.appendChild(Object.assign(el("div", "cs-h", "📌 Pinned"), {})); pinned.forEach(function (c) { scroll.appendChild(rowEl(c)); }); }
      var groups = {}, order = ["Today", "Yesterday", "This week", "Older"];
      d.chats.filter(function (c) { return !c.pinned; }).forEach(function (c) { (groups[fmtWhen(c.at)] = groups[fmtWhen(c.at)] || []).push(c); });
      order.forEach(function (g) { if (groups[g]) { scroll.appendChild(el("div", "cs-h", "🕘 " + g)); groups[g].forEach(function (c) { scroll.appendChild(rowEl(c)); }); } });
      if (!d.chats.length) scroll.appendChild(el("div", "cs-sub", "No chats yet."));
    }

    function load() {
      var qs = "index?project=" + encodeURIComponent(state.project) + "&q=" + encodeURIComponent(state.q);
      o.get(qs).then(function (r) { if (r && r.ok) { state.data = r; render(); } }).catch(function () {});
    }
    function meta(id, body) { body.id = id; o.post("meta", body).then(load).catch(function () {}); }

    load();
    return { reload: load, open: function () { openDrawer(true); }, setProject: function (p) { state.project = p || ""; load(); } };
  }
  window.ChatSidebar = { mount: mount };
})();

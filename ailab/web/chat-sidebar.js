/* 🗂 Chat sidebar — one index across 🧭 Guided · 🛠 Improve · 📱 Ask Iris (Scott 2026-11-28).
 * Self-contained. Uses the host page's theme vars (--bg/--panel/--line/--text/--accent…).
 * ChatSidebar.mount({ get, post, app, onOpen, projectHead }):
 *   get(sub)  → GET  /api/guided/<sub>  returns JSON   (sub: "index?project=…&q=…")
 *   post(sub,body) → POST /api/guided/<sub>
 *   app       → this page's store id ("lab" Guided, "labchat" Improve) — its own chats open in place
 *   onOpen(chat) → host opens a same-app chat; cross-app rows navigate by href
 *   projectHead(project) → optional {next, continue_phrase, onContinue, onConsolidate} for the project panel
 * threads → optional {onContinue(t), onCheck(t)}: adds the 🧵 Threads tab (work sessions from handoffs, 2026-11-29)
 * sessions → optional {onUnnamed()}: 🗂 Sessions S3–S5 (2026-11-29) — ONE list (chats + 🧵 threads) with search,
 *   status / kind / tag filter chips, a timeline under each row (tap the name) and statuses that update themselves
 *   (the list re-reads every 20 s while it is on screen). Replaces the two tabs.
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
      ".cs-x{min-height:44px;min-width:44px;border:0;background:transparent;color:var(--dim);cursor:pointer;font-size:1.1rem;border-radius:8px}" +
      ".cs-x:hover{background:var(--line)}" +
      ".cs-proj{display:flex;flex-wrap:wrap;gap:6px;padding:0 4px}" +
      ".cs-chip{min-height:44px;min-width:44px;padding:6px 12px;border-radius:999px;border:1px solid var(--line);background:var(--panel2);color:var(--text);cursor:pointer;font-size:.95rem}" +
      ".cs-chip.on{border-color:var(--accent);background:var(--calm);font-weight:600}" +
      ".cs-head{border:1px solid var(--accent);border-radius:12px;background:var(--panel2);padding:10px;display:grid;gap:8px;margin:4px}" +
      ".cs-menu{position:fixed;z-index:61;background:var(--panel);border:1px solid var(--line);border-radius:10px;display:flex;flex-direction:column;min-width:170px;box-shadow:0 8px 24px rgba(0,0,0,.4)}" +
      ".cs-menu button{min-height:46px;text-align:left;padding:8px 14px;border:0;border-bottom:1px solid var(--line);background:transparent;color:var(--text);cursor:pointer;font-size:1rem}" +
      ".cs-menu button:last-child{border-bottom:0}" +
      "#cs-side{width:min(300px,86vw)}" +
      ".cs-row{border-left:3px solid transparent}" +
      ".cs-more{min-height:44px;border:1px dashed var(--line);border-radius:10px;background:transparent;color:var(--dim);cursor:pointer;font-size:.95rem}" +
      ".cs-head .cs-pn{font-weight:700;letter-spacing:.04em;text-transform:uppercase;font-size:1.05rem;border-radius:8px;padding:6px 10px;text-align:center}" +
      /* 🧵 Threads tab (2026-11-29) */
      ".cs-tabs{display:flex;gap:6px;padding:8px 10px 0}" +
      ".cs-tab{flex:1;min-height:44px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);color:var(--text);cursor:pointer;font-size:1rem}" +
      ".cs-tab.on{border-color:var(--accent);background:var(--calm);font-weight:700}" +
      ".cs-card{border:1px solid var(--line);border-left-width:4px;border-radius:12px;background:var(--panel2);padding:10px;display:grid;gap:6px}" +
      ".cs-card .cs-nm{font-weight:700;font-size:1.05rem;cursor:pointer;display:flex;gap:6px;align-items:baseline}" +
      ".cs-card .cs-pic{width:34px;height:34px;border-radius:8px;object-fit:contain;background:#fff;flex:0 0 auto;align-self:center}" +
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
      /* 🗂 Sessions S3–S5: filter chips, status pill, timeline */
      ".cs-filt{display:flex;flex-wrap:wrap;gap:6px;padding:0 4px}" +
      ".cs-pill{display:inline-block;border-radius:999px;padding:2px 10px;font-size:.95rem;font-weight:600;border:1px solid var(--line);background:var(--calm);color:var(--text);white-space:nowrap}" +
      ".cs-pill.w{border-color:var(--warn)}.cs-pill.b{border-color:var(--accent)}.cs-pill.d{border-color:var(--ok)}" +
      ".cs-card .cs-tags{display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center;color:var(--dim);font-size:.95rem}" +
      ".cs-tl{display:grid;gap:0;border-top:1px solid var(--line);padding-top:6px}" +
      ".cs-ev{display:grid;grid-template-columns:28px 1fr;gap:6px;padding:4px 0 8px;border-left:2px solid var(--line);margin-left:12px;padding-left:10px;position:relative}" +
      ".cs-ev .cs-ei{position:absolute;left:-14px;top:2px;width:26px;height:26px;border-radius:50%;background:var(--panel);border:1px solid var(--line);display:flex;align-items:center;justify-content:center;font-size:.9rem}" +
      ".cs-ev .cs-eb{grid-column:1/-1;padding-left:14px;min-width:0}" +
      ".cs-ev .cs-et{font-size:.98rem;line-height:1.3;overflow-wrap:anywhere}.cs-ev .cs-ed{font-size:.95rem;color:var(--dim);line-height:1.3;overflow-wrap:anywhere}" +
      ".cs-ev.tap{cursor:pointer}.cs-ev.tap .cs-et{text-decoration:underline}" +
      ".cs-card .cs-nm .cs-caret{flex:0 0 auto;color:var(--dim)}" +
      ".cs-filt .cs-chip,#cs-side details>summary,#cs-side .cs-more{min-height:44px}.cs-filt .cs-chip{padding:6px 9px;white-space:nowrap;min-width:44px}.cs-card[data-sid] .cs-nm{min-height:44px;align-items:center}" +
      "@media(min-width:900px){.cs-card{padding:8px;gap:4px}.cs-card .cs-nm{font-size:.98rem}.cs-card .cs-acts .cs-btn{flex-basis:40px}" +
      ".cs-filt .cs-chip,#cs-side .cs-more{min-height:30px}.cs-card[data-sid] .cs-nm{min-height:0}}" +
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
    if (o.sessions) { q.placeholder = "🔍 Search sessions"; q.setAttribute("aria-label", "Search sessions by name, project, tag or status"); }
    top.appendChild(neu); top.appendChild(q);
    var scroll = el("div", "cs-scroll");
    var TK = "ailab.cs.tab." + (o.app || ""), tabs = null;
    var SESS = !!o.sessions;
    state.tests = false; state.status = ""; state.kind = ""; state.tag = ""; state.tl = {}; state.tlOpen = ""; state.sig = "";
    state.tab = SESS ? "sessions" : o.threads ? ((function () { try { return localStorage.getItem(TK); } catch (e) { return null; } })() || "threads") : "chats";
    side.appendChild(top);
    if (o.threads && !SESS) {
      tabs = el("div", "cs-tabs");
      [["threads", "🧵 Threads"], ["chats", "💬 Chats"]].forEach(function (p) {
        var b = el("button", "cs-tab", p[1]); b.type = "button"; b.dataset.tab = p[0];
        b.onclick = function () { state.tab = p[0]; try { localStorage.setItem(TK, p[0]); } catch (e) {} load(); };
        tabs.appendChild(b);
      });
      side.appendChild(tabs);
    }
    side.appendChild(scroll);
    /* 🔒 privacy fold (Scott 2026-11-29): personal lists start one tap away. The desktop column shows on load, so
       its chat list sits behind a face; on a phone the ☰ drawer already is that tap. */
    var priv = el("button", "cs-btn cs-priv", "🔒 🗂 Your chats — tap to show"); priv.type = "button";
    priv.style.cssText = "width:100%;min-height:52px;margin:8px 0;font-weight:700";
    var hideB = el("button", "cs-btn", "🔒 Hide"); hideB.type = "button"; hideB.style.cssText = "min-height:44px;margin:6px 0";
    function veil(v) { [q, tabs, scroll, hideB].forEach(function (x) { if (x) x.style.display = v ? "none" : ""; }); priv.style.display = v ? "" : "none"; }
    priv.onclick = function () { veil(false); }; hideB.onclick = function () { veil(true); };
    side.insertBefore(priv, tabs || scroll); side.appendChild(hideB);
    document.body.appendChild(tog); document.body.appendChild(back); document.body.appendChild(side);
    if (window.matchMedia("(min-width:900px)").matches) { document.body.classList.add("cs-push"); veil(true); } else veil(false);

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
      if (SESS) act("🚦 Status…", function () { statusMenu(c, anchor); });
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
    /* ── 🗂 Sessions S3–S5 ─────────────────────────────────────────────────────────────────────────────────────── */
    var ST_ICON = { "Planning": "🧭", "Building": "🔨", "Waiting on you": "⏳", "Done": "✅", "Parked": "🅿" };
    var ST_SHORT = { "Waiting on you": "Waiting" };
    var ST_CLS = { "Building": "b", "Waiting on you": "w", "Done": "d" };
    function statusMenu(c, anchor) {
      var old = document.getElementById("cs-menu"); if (old) old.remove();
      var m = el("div", "cs-menu"); m.id = "cs-menu";
      (state.sess.statuses || []).concat([""]).forEach(function (st) {
        var b = el("button", null, st ? (ST_ICON[st] || "") + " " + st : "🔄 Let it update itself");
        b.onclick = function () { m.remove(); meta(c.id, { status: st }); }; m.appendChild(b);
      });
      document.body.appendChild(m);
      var r = anchor.getBoundingClientRect();
      m.style.top = Math.max(8, Math.min(r.bottom, window.innerHeight - m.offsetHeight - 8)) + "px";
      m.style.left = Math.max(8, Math.min(r.left, window.innerWidth - m.offsetWidth - 8)) + "px";
      setTimeout(function () { document.addEventListener("click", function h(e) { if (!m.contains(e.target)) { m.remove(); document.removeEventListener("click", h); } }); }, 0);
    }
    function fmtAt(ts) {
      if (!ts) return "";
      var d = new Date(ts * 1000), n = new Date(), p = function (x) { return (x < 10 ? "0" : "") + x; };
      var hm = p(d.getHours()) + ":" + p(d.getMinutes());
      return d.toDateString() === n.toDateString() ? hm : p(d.getMonth() + 1) + "/" + p(d.getDate()) + " " + hm;
    }
    function contThread(t) {                       /* a chat that picked the thread up after its newest handoff → open it */
      var c0 = (t.chats || []).slice().sort(function (a, b) { return b.at - a.at; })[0];
      openDrawer(false);
      if (c0 && c0.at >= t.at) {
        openChat({ id: c0.id, store: c0.store, app: "" });
        if (o.threads.onReopen) setTimeout(function () { o.threads.onReopen(t); }, 700);   /* box ready, one tap from Send */
      } else o.threads.onContinue(t);
    }
    function timelineEl(r) {
      var box = el("div", "cs-tl"), d = state.tl[r.id];
      if (!d) { box.appendChild(el("div", "cs-meta", "⏳ Reading what happened…")); return box; }
      if (d.error) { box.appendChild(el("div", "cs-meta", "⚠ " + d.error)); return box; }
      (d.waiting || []).slice(0, 3).forEach(function (w) { box.appendChild(el("div", "cs-ed", "⏳ " + w)); });
      if (d.status_why) box.appendChild(el("div", "cs-ed", d.status_why));
      (d.events || []).forEach(function (e) {
        var row = el("div", "cs-ev"); row.appendChild(el("span", "cs-ei", e.icon));
        var b = el("div", "cs-eb"); b.appendChild(el("div", "cs-et", e.title));
        var sub = [fmtAt(e.at) || e.date || "", e.detail || ""].filter(Boolean).join(" · ");
        if (sub) b.appendChild(el("div", "cs-ed", sub));
        row.appendChild(b);
        if (e.chat) { row.classList.add("tap"); row.onclick = function () { openDrawer(false); openChat({ id: e.chat, store: e.store, app: "" }); }; }
        box.appendChild(row);
      });
      var ph = d.continue && d.continue.phrase;
      if (ph) { var pr = el("button", "cs-more", "📋 " + ph); pr.type = "button"; pr.style.textAlign = "left"; pr.style.padding = "6px 10px";
        pr.style.whiteSpace = "normal"; pr.style.overflowWrap = "anywhere"; pr.onclick = function () { copyText(ph, pr); }; box.appendChild(pr); }
      return box;
    }
    function toggleTl(r) {
      state.tlOpen = state.tlOpen === r.id ? "" : r.id; render();
      if (!state.tlOpen) return;
      o.get("session/timeline?" + (r.kind === "thread" ? "key=" + encodeURIComponent(r.key) : "id=" + encodeURIComponent(r.id)))
        .then(function (d) { state.tl[r.id] = d && d.ok ? d : { error: (d && d.error) || "could not read it" }; if (state.tlOpen === r.id) render(); })
        .catch(function (e) { state.tl[r.id] = { error: (e && e.message) || "could not read it" }; if (state.tlOpen === r.id) render(); });
    }
    function sessCard(r) {
      var c = el("div", "cs-card"); c.dataset.sid = r.id; c.dataset.kind = r.kind;
      if (r.project) c.style.borderLeftColor = projStyle(r.project).bg;
      var open = state.tlOpen === r.id;
      var nm = el("div", "cs-nm"); nm.setAttribute("role", "button"); nm.tabIndex = 0; nm.setAttribute("aria-expanded", open ? "true" : "false");
      if (r.pic) { var im = el("img", "cs-pic"); im.src = (o.picBase || "/api/guided/") + r.pic; im.alt = ""; im.loading = "lazy"; im.title = r.place || "";   /* 📍 2026-11-30: its (sub-)project's picture */
        im.onerror = function () { im.remove(); }; nm.appendChild(im); }
      nm.appendChild(el("span", null, (r.pinned ? "📌 " : "") + (r.kind === "thread" ? "🧵 " : r.pic ? "" : (APP_ICON[r.store] || "💬") + " ") + r.name));
      nm.appendChild(el("span", "cs-meta", r.kind === "thread" && r.last ? r.last.slice(5).replace("-", "/") : fmtAt(r.at)));
      nm.appendChild(el("span", "cs-caret", open ? "▾" : "▸"));
      nm.onclick = function () { toggleTl(r); };
      nm.onkeydown = function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggleTl(r); } };
      c.appendChild(nm);
      var tg = el("div", "cs-tags");
      if (r.status) { var pill = el("span", "cs-pill " + (ST_CLS[r.status] || ""), (ST_ICON[r.status] || "") + " " + r.status);
        pill.title = r.status_by === "you" ? "You set this" : "Updates itself"; tg.appendChild(pill); }
      if (r.project && !state.project) tg.appendChild(el("span", null, projStyle(r.project).sym + " " + r.project));
      if (r.kind === "thread") tg.appendChild(el("span", null, (r.step ? "step " + r.step + " · " : "") + r.count + (r.count === 1 ? " handoff" : " handoffs")));
      else if (r.thread_name) tg.appendChild(el("span", null, "🧵 " + r.thread_name));
      if (r.builds) tg.appendChild(el("span", null, "🚀 " + r.builds));
      (r.tags || []).slice(0, 4).forEach(function (t) { tg.appendChild(el("span", null, "#" + t)); });
      if (tg.childNodes.length) c.appendChild(tg);
      var why = r.kind === "thread"
        ? (r.newest_only_in_project ? "☁ Newest handoff is only in the claude.ai Project. " + (r.status_why ? "Before it: " + r.status_why : "")
           : r.state === "waiting" ? "⏳ " + r.status_why : r.state === "next" ? "➡️ Next: " + r.status_why : "")
        : (r.status_by === "auto" ? r.status_why : "");
      if (why) c.appendChild(el("div", "cs-wait", why));
      var acts = el("div", "cs-acts");
      var go = el("button", "cs-btn pri", "▶ Continue"); go.type = "button";
      go.onclick = function () { if (r.kind === "thread") contThread(r); else openChat({ id: r.id, store: r.store, app: r.app }); };
      acts.appendChild(go);
      if (r.kind === "thread") {
        var cp = el("button", "cs-btn", "📋"); cp.type = "button"; cp.title = "Copy the continue phrase: " + r.phrase;
        cp.setAttribute("aria-label", "Copy the continue phrase"); cp.onclick = function () { copyText(r.phrase, cp); }; acts.appendChild(cp);
        var ck = el("button", "cs-btn", "🗺"); ck.type = "button"; ck.title = "Check where this stands"; ck.setAttribute("aria-label", "Check where this stands");
        ck.onclick = function () { openDrawer(false); o.threads.onCheck(r); }; acts.appendChild(ck);
      } else {
        var x = el("button", "cs-btn", "⋯"); x.type = "button"; x.setAttribute("aria-label", "Session menu: pin, rename, project, status, archive");
        x.onclick = function (e) { e.stopPropagation(); rowMenu({ id: r.id, title: r.name, pinned: r.pinned, project: r.project }, x); }; acts.appendChild(x);
      }
      c.appendChild(acts);
      if (open) c.appendChild(timelineEl(r));
      return c;
    }
    function chipRow(items, cur, set) {
      var row = el("div", "cs-filt");
      items.forEach(function (it) {
        var b = el("button", "cs-chip" + (cur === it[0] ? " on" : ""), it[1]); b.type = "button"; b.setAttribute("aria-pressed", cur === it[0] ? "true" : "false");
        if (it[2]) b.setAttribute("aria-label", it[2]);
        b.onclick = function () { set(cur === it[0] ? "" : it[0]); }; row.appendChild(b);
      });
      return row;
    }
    function renderSessions() {
      var d = state.sess || { sessions: [], counts: {}, statuses: [], tags: [] };
      scroll.appendChild(el("div", "cs-h", "🚦 Status"));
      /* phone: 4 rows of chips pushed the first card off the screen (Scott 2026-11-29) → statuses with nothing in them
         are left out, short labels, and 💬/🧵 share the same rows */
      var sts = [["", "All"]].concat((d.statuses || []).filter(function (s0) { return (d.counts[s0] || 0) > 0 || state.status === s0; })
        .map(function (s0) { return [s0, (ST_ICON[s0] || "") + " " + (ST_SHORT[s0] || s0) + " " + (d.counts[s0] || 0), s0 + ": " + (d.counts[s0] || 0)]; }));
      var frow = chipRow(sts, state.status, function (v) { state.status = v; load(); });
      /* 🤖 2026-11-30 (Scott: "I don't want current claude builds to cross into my ailab … behind a 'claude' chip"):
         the list is Lab work only; Claude-session work (🧵 threads + chats that picked one up) shows only when this chip is on */
      var krow = chipRow([["claude", "🤖 Claude" + (d.claude ? " " + d.claude : ""), "Work from Claude sessions — shown only when picked"]], state.kind, function (v) { state.kind = v; load(); });
      [].slice.call(krow.children).forEach(function (b, i) { if (!i) b.style.marginLeft = "auto"; frow.appendChild(b); });
      scroll.appendChild(frow);
      if ((d.tags || []).length || state.tag) {
        var det = el("details"); det.open = !!state.tag || !!state.open.tags;
        det.ontoggle = function () { state.open.tags = det.open; };
        var sm = el("summary", "cs-h", "🏷 Tags" + (state.tag ? " · #" + state.tag : "")); sm.style.cursor = "pointer"; sm.style.minHeight = "40px"; sm.style.display = "flex"; sm.style.alignItems = "center";
        det.appendChild(sm);
        var tl = (d.tags || []).slice(); if (state.tag && tl.indexOf(state.tag) < 0) tl.unshift(state.tag);
        det.appendChild(chipRow(tl.map(function (t) { return [t, "#" + t]; }), state.tag, function (v) { state.tag = v; load(); }));
        scroll.appendChild(det);
      }
      var arr = d.sessions || [];
      var filt = state.q || state.status || state.kind || state.tag;
      var pinned = arr.filter(function (r) { return r.pinned; });
      if (pinned.length) { scroll.appendChild(el("div", "cs-h", "📌 Pinned")); pinned.forEach(function (r) { scroll.appendChild(sessCard(r)); }); }
      var groups = {}, order = ["Today", "Yesterday", "This week", "Older"];
      arr.filter(function (r) { return !r.pinned; }).forEach(function (r) { var g = fmtWhen(r.at); (groups[g] = groups[g] || []).push(r); });
      order.forEach(function (g) {
        var a = groups[g]; if (!a) return;
        scroll.appendChild(el("div", "cs-h", "🕘 " + g + " · " + a.length));
        var lim = (state.open[g] || filt) ? a.length : CAP;
        a.forEach(function (r, i) { if (i < lim || r.id === state.tlOpen) scroll.appendChild(sessCard(r)); });
        if (a.length > lim) { var mb = el("button", "cs-more", "Show " + (a.length - lim) + " more");
          mb.onclick = function () { state.open[g] = true; render(); }; scroll.appendChild(mb); }
      });
      if (!arr.length) scroll.appendChild(el("div", "cs-sub", filt ? "No session matches that." : "No sessions yet."));
      if (d.tests && !filt) {
        var tb = el("button", "cs-more", state.tests ? "🧪 Hide the " + d.tests + " test chats" : "🧪 " + d.tests + " test chats hidden — show"); tb.type = "button";
        tb.onclick = function () { state.tests = !state.tests; load(); }; scroll.appendChild(tb);
      }
      if (d.unnamed && !filt) {
        var un = el("button", "cs-more", "🏷 " + d.unnamed + " chats have no name — name them"); un.type = "button";
        if (o.sessions.onUnnamed) un.onclick = function () { openDrawer(false); o.sessions.onUnnamed(); }; else un.disabled = true;
        scroll.appendChild(un);
      }
    }
    function render() {
      var keepY = scroll.scrollTop;
      if (SESS) setTimeout(function () { scroll.scrollTop = keepY; }, 0);
      scroll.replaceChildren();
      var d = SESS ? (state.sess || { projects: [] }) : state.data;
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
      if (SESS) { var ph0 = projectHead(); if (ph0) scroll.appendChild(ph0); renderSessions(); return; }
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

    function load(quiet) {
      if (SESS) {
        var u = "sessions?days=30&project=" + encodeURIComponent(state.project) + "&q=" + encodeURIComponent(state.q) +
          "&status=" + encodeURIComponent(state.status) + "&kind=" + encodeURIComponent(state.kind || "lab") + "&tag=" + encodeURIComponent(state.tag) + (state.tests ? "&tests=1" : "");
        state.want = u;                                                          // a slower, older answer is dropped
        o.get(u).then(function (r) {
          if (!(r && r.ok) || u !== state.want) return;
          var sig = JSON.stringify(r);
          if (quiet === true && sig === state.sig) return;                       // nothing changed → no redraw
          state.sig = sig; state.sess = r;
          if (quiet === true && state.tlOpen) delete state.tl[state.tlOpen];     // something moved → the open timeline re-reads
          render();
          if (quiet === true && state.tlOpen) { var cur = (r.sessions || []).filter(function (x) { return x.id === state.tlOpen; })[0];
            if (cur) { state.tlOpen = ""; toggleTl(cur); } }
        }).catch(function () {});
        return;
      }
      if (state.tab === "threads") {
        o.get("threads?days=30&project=" + encodeURIComponent(state.project) + "&q=" + encodeURIComponent(state.q))
          .then(function (r) { if (r && r.ok) { state.threads = r.threads; render(); } }).catch(function () {});
        if (state.data.projects && state.data.projects.length) return;            // chips need the chat index once
      }
      var qs = "index?project=" + encodeURIComponent(state.project) + "&q=" + encodeURIComponent(state.q);
      o.get(qs).then(function (r) { if (r && r.ok) { state.data = r; if (state.tab !== "threads") render(); else if (state.threads) render(); } }).catch(function () {});
    }
    function meta(id, body) { body.id = id; o.post("meta", body).then(function () { load(); }).catch(function () {}); }

    load();
    if (SESS) setInterval(function () {            /* S5: statuses update themselves — re-read while the list is on screen */
      var shown = side.classList.contains("cs-show") || window.matchMedia("(min-width:900px)").matches;
      if (shown && !document.hidden && !document.getElementById("cs-menu") && document.activeElement !== q) load(true);
    }, 20000);
    return { reload: load, open: function () { openDrawer(true); }, setProject: function (p) { if ((p || "") !== state.project) setProj(p); }, project: function () { return state.project; } };
  }
  window.ChatSidebar = { mount: mount, projStyle: projStyle };
})();

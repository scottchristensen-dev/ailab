/* 🎯 Focus bar — one component for the Lab (🛠 Improve / 💬 chat) and Iris (💬 Research chat). Guided focus G6, 2026-11-27.
 * Pick Project ▸ page/folder ▸ mode before you type; the chat gets that area's real files (Hermes forge/chat/focus.py).
 * Copies: ~/ailab/ailab/web/focus-bar.js (inlined in improve.html), ~/hermes/companion-app/www/focus-bar.js. Edit one, copy all.
 *   const bar = FocusBar.mount(el, { get: path => fetchJson(path), key: 'ailab.focus', onChange: st => …,
 *                                    starters: elForChips, onStarter: text => … });
 *   get(path) is called with 'focus' and 'focus/areas?project=…' (the /iris/chat/ routes, through the page's own proxy). */
(function () {
  "use strict";
  var CSS = ".fbar{display:grid;gap:8px}" +
    ".fbar .fb-sum{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.fbar .fb-sum b{flex:1 1 180px;min-width:0;overflow-wrap:anywhere}" +
    ".fbar select,.fbar input{font:inherit;font-size:1rem;color:var(--text);background:var(--panel2,var(--bg));border:1px solid var(--line,var(--border));" +
      "border-radius:10px;padding:10px 12px;min-height:36px;width:100%;box-sizing:border-box}" +
    ".fbar .fb-list{display:grid;gap:4px;max-height:36vh;overflow-y:auto}" +
    ".fbar .fb-list button,.fbar .fb-chip,.fbar .fb-btn{font:inherit;font-size:1.062rem;color:var(--text);min-height:34px;padding:4px 10px;border-radius:10px;" +
      "border:1px solid var(--line,var(--border));background:var(--panel2,var(--bg));cursor:pointer;text-align:left;overflow-wrap:anywhere}" +
    ".fbar .fb-chip{border-radius:999px;text-align:center}" + "@media(max-width:999px){.fbar .fb-list button,.fbar .fb-chip,.fbar .fb-btn{min-height:44px}.fbar select,.fbar input{min-height:44px}}" +
    ".fbar [aria-pressed=true]{border-color:var(--accent);background:var(--calm,var(--card));font-weight:600}" +
    ".fbar .fb-btn.pri{background:var(--accent);color:var(--accent-ink,var(--bg));border-color:var(--accent);font-weight:600;text-align:center}" +
    ".fbar .fb-row{display:flex;gap:6px;flex-wrap:wrap}.fbar .fb-row>*{flex:1 1 120px}" +
    ".fbar .fb-note{color:var(--dim,var(--text-2));font-size:.95em}" +
    ".fb-starts{display:flex;gap:6px;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}.fb-starts::-webkit-scrollbar{display:none}" +
    ".fb-starts .fb-chip{flex:0 0 auto;font:inherit;font-size:1rem;color:var(--text);min-height:34px;padding:4px 10px;border-radius:999px;" +
      "border:1px solid var(--line,var(--border));background:var(--panel2,var(--bg));cursor:pointer}";
  function rd(k, d) { try { var v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }
  function wr(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
  function css() { if (document.getElementById("fbCss")) return; var s = el("style"); s.id = "fbCss"; s.textContent = CSS; document.head.appendChild(s); }

  function mount(root, o) {
    css();
    var KEY = o.key || "focus.bar", PK = "focus.presets";
    var projects = [], modes = [], areas = [], st = o.initial !== undefined ? o.initial : rd(KEY, null);
    var pick = st ? { project: st.project, area: st.area || "all", mode: st.mode || "" } : { project: "", area: "all", mode: "" };
    var open = !st, q = "";
    root.classList.add("fbar");

    function label(s) {
      var p = projects.filter(function (x) { return x.id === s.project; })[0], a = areas.filter(function (x) { return x.id === s.area; })[0];
      var m = modes.filter(function (x) { return x.id === s.mode; })[0];
      return (p ? p.icon + " " + p.label : s.project) + (a && a.id !== "all" ? " ▸ " + a.label : "") + (m ? " ▸ " + m.icon + " " + m.label : "");
    }
    async function loadAreas() {
      areas = [];
      if (!pick.project) return;
      try { var d = await o.get("focus/areas?project=" + encodeURIComponent(pick.project)); areas = d.areas || []; } catch (e) { areas = []; }
    }
    function starters() {
      if (!o.starters) return;
      o.starters.innerHTML = ""; o.starters.classList.add("fb-starts");
      var m = st && modes.filter(function (x) { return x.id === st.mode; })[0];
      o.starters.hidden = !m;
      (m ? m.starts : []).forEach(function (t) {
        var b = el("button", "fb-chip", t); b.type = "button";
        b.onclick = function () { if (o.onStarter) o.onStarter(t.replace(/…/g, "").replace(/\s+/g, " ").trim() + (t.indexOf("…") >= 0 ? " " : "")); };
        o.starters.appendChild(b);
      });
    }
    function setIt(s) {
      st = s; wr(KEY, s); open = !s; draw();
      if (o.onChange) o.onChange(s);
    }
    function draw() {
      root.innerHTML = "";
      starters();
      if (!open) {
        var row = el("div", "fb-sum");
        row.appendChild(el("b", "", "🎯 " + (st ? st.label : "No focus")));
        var ch = el("button", "fb-btn", "🎯 Change"); ch.type = "button"; ch.onclick = function () { open = true; draw(); };
        row.appendChild(ch); root.appendChild(row); return;
      }
      root.appendChild(el("b", "", "🎯 What are we working on?"));
      root.appendChild(el("div", "fb-note", "Pick before you type — the AI gets the real files for it."));
      var sel = el("select"); sel.setAttribute("aria-label", "Project");
      projects.forEach(function (p) { var op = el("option", "", p.icon + " " + p.label); op.value = p.id; sel.appendChild(op); });
      sel.value = pick.project;
      sel.onchange = async function () { pick.project = sel.value; pick.area = "all"; q = ""; await loadAreas(); draw(); };
      root.appendChild(sel);
      var srch = el("input"); srch.type = "search"; srch.placeholder = "🔎 Page or folder… (blank = whole project)"; srch.value = q;
      srch.setAttribute("aria-label", "Find a page or folder");
      var list = el("div", "fb-list");
      function paintList() {
        list.innerHTML = "";
        var hits = areas.filter(function (a) { return !q || a.label.toLowerCase().indexOf(q) >= 0; });
        hits.slice(0, q ? 40 : 12).forEach(function (a) {
          var b = el("button", "", a.label); b.type = "button"; b.setAttribute("aria-pressed", String(a.id === pick.area));
          b.onclick = function () { pick.area = a.id; paintList(); }; list.appendChild(b);
        });
        var more = hits.length - Math.min(hits.length, q ? 40 : 12);
        if (more > 0) list.appendChild(el("div", "fb-note", more + " more — type to find a page or folder."));
      }
      srch.oninput = function () { q = srch.value.trim().toLowerCase(); paintList(); };
      root.appendChild(srch); paintList(); root.appendChild(list);
      var mrow = el("div", "fb-row");
      modes.forEach(function (m) {
        var b = el("button", "fb-chip", m.icon + " " + m.label); b.type = "button"; b.setAttribute("aria-pressed", String(m.id === pick.mode));
        b.onclick = function () { pick.mode = pick.mode === m.id ? "" : m.id; draw(); }; mrow.appendChild(b);
      });
      root.appendChild(mrow);
      var act = el("div", "fb-row");
      var go = el("button", "fb-btn pri", "🎯 Set focus"); go.type = "button";
      go.onclick = function () { if (pick.project) setIt({ project: pick.project, area: pick.area, mode: pick.mode, label: label(pick) }); };
      var sv = el("button", "fb-btn", "⭐ Save preset"); sv.type = "button";
      sv.onclick = function () { var name = label(pick); var l = rd(PK, []).filter(function (x) { return x.name !== name; });
        l.unshift({ name: name, project: pick.project, area: pick.area, mode: pick.mode }); wr(PK, l.slice(0, 10)); draw(); };
      act.appendChild(go); act.appendChild(sv);
      if (st) { var no = el("button", "fb-btn", "✕ No focus"); no.type = "button"; no.onclick = function () { setIt(null); }; act.appendChild(no); }
      root.appendChild(act);
      var pr = el("div", "fb-row");
      rd(PK, []).forEach(function (p) {
        var b = el("button", "fb-chip", "⭐ " + p.name); b.type = "button"; b.title = "One tap sets it · long-press to delete";
        b.onclick = function () { setIt({ project: p.project, area: p.area, mode: p.mode, label: p.name }); };
        b.oncontextmenu = function (e) { e.preventDefault(); wr(PK, rd(PK, []).filter(function (x) { return x.name !== p.name; })); draw(); };
        pr.appendChild(b);
      });
      if (pr.children.length) root.appendChild(pr);
    }
    (async function () {
      try { var d = await o.get("focus"); projects = d.projects || []; modes = d.modes || []; } catch (e) { root.textContent = "🎯 Focus needs Hermes (" + (e.message || e) + ")"; return; }
      if (!pick.project && projects[0]) pick.project = projects[0].id;
      await loadAreas(); draw();
    })();
    return {
      get state() { return st; },
      set: function (s) { st = s || null; if (s) pick = { project: s.project, area: s.area || "all", mode: s.mode || "" }; open = !st; wr(KEY, st); loadAreas().then(draw); },
      open: function () { open = true; draw(); }
    };
  }
  window.FocusBar = { mount: mount };
})();

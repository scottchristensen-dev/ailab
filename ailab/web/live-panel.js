/* 🪟 Hermes in the Lab — the shared live screen (2026-11-30, OUTLINE_2026-11-30_hermes-in-lab).
 * One panel, used by 🪞 Show & change (/live), the Lab's 🪞 view and 🧭 Guided:
 *   ▦ Pages  — every page of the app as a picture card, grouped like the app's own home cards; tap = open it.
 *   ⬅ Now    — the real running app, fully clickable (look-through port; the app's owner rules still decide).
 *   ➡ New    — the same app with only this workspace's changed page files swapped in (look-only unless 🔓).
 *   👆       — point at a spot. In Guided it becomes a 📍 area card in the chat (✏ Change · ➕ Add to · 🛠 Fix · 🧱 Build on).
 *   ✨       — a quick page change by the Lab's agent → New reloads → 🚦 checks + 🤖 robot → ✅ Keep (→ ✋ Waiting) / 🗑.
 * Nothing here writes the real code. API: window.LivePanel.mount(root, {app, project, onArea, key}) → {open(path), close()}. */
(function () {
  "use strict";
  if (window.LivePanel) return;
  const LS = k => "ailab." + k;
  const sget = (k, d) => { try { const v = localStorage.getItem(LS(k)); return v == null ? d : JSON.parse(v); } catch (e) { return d; } };
  const sset = (k, v) => { try { localStorage.setItem(LS(k), JSON.stringify(v)); } catch (e) {} };
  async function api(path, body) {
    try {
      const r = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const d = await r.json().catch(() => ({}));
      return (r.ok && d.ok !== false) ? { ok: true, ...d } : { ok: false, ...d, message: d.message || d.error || ("HTTP " + r.status) };
    } catch (e) { return { ok: false, message: "The Lab is not answering." }; }
  }
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (k === "class") e.className = v; else e.setAttribute(k, v === true ? "" : v);
    }
    for (const c of kids.flat()) if (c != null && c !== false) e.append(c.nodeType ? c : String(c));
    return e;
  }
  function css() {
    if (document.getElementById("lp-css")) return;
    const s = document.createElement("style"); s.id = "lp-css";
    s.textContent = `
.lp{display:grid;gap:8px;font-size:1.062rem;color:var(--text,#e8dfc8)}
.lp .lpbar{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.lp button,.lp select,.lp input[type=search]{font:inherit;font-size:1rem;min-height:44px;min-width:44px;border-radius:10px;border:1px solid var(--line,#2a3d57);background:var(--panel2,#1b2b40);color:inherit;padding:0 12px;cursor:pointer}
.lp button.pri{background:var(--accent,#c9a54a);color:var(--accent-ink,#1a1408);border-color:var(--accent,#c9a54a);font-weight:700}
.lp button[disabled]{opacity:.5;cursor:default}
.lp .seg{display:inline-flex;border:1px solid var(--line,#2a3d57);border-radius:10px;overflow:hidden}
.lp .seg button{border:0;border-radius:0;min-width:58px}
.lp .seg button[aria-pressed=true]{background:var(--accent,#c9a54a);color:var(--accent-ink,#1a1408);font-weight:700}
.lp .where{flex:1 1 200px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lp .note{color:var(--dim,#a9a08c);font-size:1rem}
.lp .frames{display:grid;gap:8px;grid-template-columns:1fr 1fr;resize:vertical;overflow:hidden;height:var(--lp-h,62vh);min-height:220px}
.lp .frames[data-show=now],.lp .frames[data-show=new]{grid-template-columns:1fr}
.lp .frames[data-show=now] .col[data-side=new],.lp .frames[data-show=new] .col[data-side=now]{display:none}
.lp .col{display:grid;grid-template-rows:auto 1fr;min-height:0}
.lp .col h4{margin:0 0 4px;font-size:1rem;color:var(--dim,#a9a08c)}
.lp iframe{width:100%;height:100%;border:2px solid var(--line,#2a3d57);border-radius:10px;background:#fff}
.lp .col[data-side=new] iframe{border-color:var(--accent,#c9a54a)}
.lp .map{border:1px solid var(--line,#2a3d57);border-radius:12px;padding:10px;background:var(--panel,#142133);max-height:70vh;overflow:auto}
.lp .map h5{margin:12px 0 6px;font-size:1.062rem}
.lp .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:8px}
.lp .pg{display:grid;gap:4px;text-align:left;padding:6px;min-height:0;border-radius:10px;background:var(--panel2,#1b2b40)}
.lp .pg img,.lp .pg .noimg{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top;border-radius:6px;background:var(--bg,#0d1520);display:block}
.lp .pg .noimg{display:flex;align-items:center;justify-content:center;font-size:1.875rem}
.lp .pg b{font-size:1rem}.lp .pg small{color:var(--dim,#a9a08c);font-size:.88rem;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.lp .pg.here{outline:3px solid var(--accent,#c9a54a)}
.lp .chip{border-radius:999px;background:var(--calm,#26394f)}
.lp .light{border-radius:10px;padding:8px 12px;border:1px solid var(--line,#2a3d57);background:var(--panel,#142133)}
.lp .light[data-l=green]{border-color:var(--ok,#6f9c7a)}.lp .light[data-l=yellow]{border-color:var(--warn,#b89558)}.lp .light[data-l=red]{border-color:var(--bad,#b97a6c)}
.lp .light ul{margin:4px 0 0 18px;padding:0}
.lp textarea{font:inherit;font-size:1.062rem;width:100%;min-height:64px;box-sizing:border-box;border-radius:10px;border:1px solid var(--line,#2a3d57);background:var(--bg,#0d1520);color:inherit;padding:8px;resize:vertical}
.lp .areas{display:flex;flex-wrap:wrap;gap:6px;align-items:center;border:1px dashed var(--accent,#c9a54a);border-radius:10px;padding:8px}
.lp.big{position:fixed;inset:0;z-index:60;background:var(--bg,#0d1520);padding:10px;overflow:auto}
.lp.big .frames{height:calc(100vh - 210px)}
@media (max-width:820px){.lp .frames{grid-template-columns:1fr}.lp .frames[data-show=both] .col[data-side=now]{display:none}.lp .seg button[data-k=both]{display:none}}
`;
    document.head.appendChild(s);
  }

  function mount(root, opt) {
    css(); opt = opt || {};
    const KEY = opt.key || "lp";
    let S = null, app = null, apps = [], pid = opt.project || "", ports = null, path = sget(KEY + ".path", "/"), title = "";
    let picked = null, chg = { pages: [], other: [] }, seen = {}, chk = null, robot = null, robotBusy = false, busy = false, timer = null, map = null, shotT = null;

    const where = h("span", { class: "where", title: "The page showing in Now" }, "⏳");
    const pagesBtn = h("button", { type: "button", "aria-expanded": "false", title: "Every page as a picture — tap one to open it" }, "▦ Pages");
    const reload = h("button", { type: "button", title: "Load both sides again", "aria-label": "Reload" }, "🔄");
    const show = h("span", { class: "seg", role: "group", "aria-label": "Which side to show" });
    const bigBtn = h("button", { type: "button", title: "Full screen (Esc to go back)", "aria-label": "Full screen" }, "⛶");
    const saveBox = h("input", { type: "checkbox" });
    const saveLbl = h("label", { class: "note", title: "Off = New is look-only. On = New may save, and live connections work — saving goes to the real app's data." }, saveBox, " 🔓 New may save");
    const mapBox = h("div", { class: "map", hidden: true });
    const fNow = h("iframe", { title: "Now — the app as it is today" }), fNew = h("iframe", { title: "New — the app with the change" });
    const frames = h("div", { class: "frames", "data-show": sget(KEY + ".show", "now") },
      h("div", { class: "col", "data-side": "now" }, h("h4", {}, "⬅ Now — click around"), fNow),
      h("div", { class: "col", "data-side": "new" }, h("h4", {}, "➡ New — with your change"), fNew));
    const showBtns = [["now", "Now"], ["both", "Both"], ["new", "New"]].map(([k, n]) =>
      h("button", { type: "button", "data-k": k, "aria-pressed": String(frames.dataset.show === k), onclick: () => setShow(k) }, n));
    show.append(...showBtns);
    const pickBtn = h("button", { type: "button", title: "Then tap the part of the Now page you mean" }, "👆 Point at it");
    const pickChip = h("button", { type: "button", class: "chip", hidden: true, title: "Tap to forget this spot" });
    const areas = h("div", { class: "areas", hidden: true });
    const ask = h("textarea", { placeholder: "Quick page change — e.g. make the Save button bigger and green", "aria-label": "What to change on this page" });
    const goBtn = h("button", { type: "button", class: "pri" }, "✨ Make it");
    const stopBtn = h("button", { type: "button", hidden: true }, "⏹ Stop");
    const status = h("span", { class: "note", role: "status" });
    const light = h("div", { class: "light", role: "status" }, "⚪ Loading…");
    const keepBtn = h("button", { type: "button", class: "pri", disabled: true }, "✅ Keep");
    const tossBtn = h("button", { type: "button", disabled: true }, "🗑 Throw away");
    const quick = h("details", { open: sget(KEY + ".quick", !opt.onArea) || undefined, ontoggle: e => sset(KEY + ".quick", e.target.open) },
      h("summary", {}, "✨ Quick page change (the Lab's agent edits a copy — you see it in New first)"),
      h("div", { style: "display:grid;gap:6px;margin-top:6px" }, ask, h("div", { class: "lpbar" }, goBtn, stopBtn, status),
        light, h("div", { class: "lpbar" }, keepBtn, tossBtn)));
    const panel = h("section", { class: "lp", "aria-label": "Hermes live screen" },
      h("div", { class: "lpbar" }, pagesBtn, where, reload, show, bigBtn),
      mapBox,
      frames,
      h("div", { class: "lpbar" }, pickBtn, pickChip, saveLbl),
      areas, quick);
    root.replaceChildren(panel);

    /* height is kept */
    try { const hh = sget(KEY + ".h", 0); if (hh) frames.style.setProperty("--lp-h", hh + "px");
      new ResizeObserver(() => { if (!panel.classList.contains("big") && frames.offsetHeight > 200) sset(KEY + ".h", frames.offsetHeight); }).observe(frames); } catch (e) {}

    function setShow(k) { frames.dataset.show = k; sset(KEY + ".show", k); showBtns.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.k === k))); }
    /* phone: swipe the frames left/right to flip Now ↔ New */
    let x0 = null;
    frames.addEventListener("touchstart", e => { x0 = e.touches[0].clientX; }, { passive: true });
    frames.addEventListener("touchend", e => { if (x0 == null || innerWidth > 820) return; const dx = e.changedTouches[0].clientX - x0; x0 = null;
      if (Math.abs(dx) > 90) setShow(dx < 0 ? "new" : "now"); }, { passive: true });
    bigBtn.onclick = () => { panel.classList.toggle("big"); bigBtn.textContent = panel.classList.contains("big") ? "✕" : "⛶"; };
    const esc = e => { if (e.key === "Escape" && panel.classList.contains("big")) bigBtn.click(); };
    document.addEventListener("keydown", esc);

    const url = (side, p, bust) => { const i = p.indexOf("#"), base = i < 0 ? p : p.slice(0, i), hash = i < 0 ? "" : p.slice(i);
      return `${location.protocol}//${location.hostname}:${ports[side]}${base}${bust ? (base.includes("?") ? "&" : "?") + "_lab=" + Date.now() : ""}${hash}`; };
    function load(side) { if (!ports) return; seen[side] = null; (side === "now" ? fNow : fNew).src = url(side, path, true); }
    function loadBoth() { chk = null; robot = null; load("now"); load("new"); paint(); }
    function go(p) { path = p || "/"; sset(KEY + ".path", path); picked = null; pickChip.hidden = true; areas.hidden = true; paintWhere(); loadBoth(); refresh(true); closeMap(); }
    function fileOf(p) { const s = (p || "/").split(/[?#]/)[0].replace(/^\/+/, "").split("/")[0]; return (s || "index").replace(/\.html$/, "") + ".html"; }
    function pageInfo() { const f = fileOf(path); for (const g of (map ? map.groups : [])) for (const x of g.pages) if (x.file === f) return x; return null; }
    function paintWhere() { const pi = pageInfo(); where.textContent = (pi ? `${pi.icon || "📄"} ${pi.name}` : (title || path)) + "  ·  " + path.split("?")[0]; }

    /* ---------- ▦ page map ---------- */
    function closeMap() { mapBox.hidden = true; pagesBtn.setAttribute("aria-expanded", "false"); }
    pagesBtn.onclick = () => { if (!mapBox.hidden) return closeMap(); mapBox.hidden = false; pagesBtn.setAttribute("aria-expanded", "true"); paintMap(); };
    async function loadMap() { const r = await api(`/api/live/map?app=${encodeURIComponent(app.name)}`); if (r.ok) map = r; paintWhere(); return r; }
    function paintMap(filter) {
      if (!map) { mapBox.replaceChildren(h("p", { class: "note" }, "⏳ Loading the pages…")); return; }
      const q = (filter == null ? (mapBox.querySelector("input") || {}).value || "" : filter).toLowerCase().trim();
      const find = h("input", { type: "search", placeholder: `Find one of ${map.count} pages…`, "aria-label": "Find a page", value: q });
      find.oninput = () => { paintMap(find.value); const f = mapBox.querySelector("input"); if (f) { f.focus(); f.setSelectionRange(f.value.length, f.value.length); } };
      const st = map.shots || {}, shotBtn = h("button", { type: "button", disabled: st.running || undefined, title: "Take a fresh picture of every page (about a minute)" },
        st.running ? `📸 ${st.done}/${st.total}…` : "📸 Refresh pictures");
      shotBtn.onclick = async () => { const r = await api("/api/live/shots", { app: app.name, project: pid });
        if (!r.ok) { shotBtn.textContent = `${r.icon || "⚠️"} ${r.message}`; return; } map.shots = r.shots; paintMap(); watchShots(); };
      const note = st.error ? h("span", { class: "note" }, "⚠️ " + st.error)
        : st.signin ? h("span", { class: "note" }, `🔒 ${st.signin} page(s) showed a sign-in to the robot — their pictures show that.`) : null;
      const cur = fileOf(path), kids = [];
      for (const g of map.groups) {
        const ps = g.pages.filter(x => !q || (x.name + " " + x.title + " " + x.what + " " + x.file).toLowerCase().includes(q));
        if (!ps.length) continue;
        kids.push(h("h5", {}, `${g.name} · ${ps.length}`), h("div", { class: "grid" }, ps.map(x =>
          h("button", { type: "button", class: "pg" + (x.file === cur ? " here" : ""), title: x.what || x.title, onclick: () => go(x.path) },
            x.thumb ? h("img", { loading: "lazy", alt: "", src: `/api/live/thumb?app=${encodeURIComponent(app.name)}&file=${encodeURIComponent(x.file)}&v=${x.thumb}` })
                    : h("span", { class: "noimg", "aria-hidden": "true" }, x.icon || "📄"),
            h("b", {}, `${x.icon ? x.icon + " " : ""}${x.name}`), x.what ? h("small", {}, x.what) : null))));
      }
      mapBox.replaceChildren(h("div", { class: "lpbar" }, find, shotBtn, note), ...(kids.length ? kids : [h("p", { class: "note" }, "Nothing matches.")]));
    }
    function watchShots() { clearTimeout(shotT); shotT = setTimeout(async () => {
      const r = await api("/api/live/shots", { status: 1 }); if (!r.ok || !map) return; map.shots = r.shots;
      if (r.shots.running) { if (!mapBox.hidden) paintMap(); watchShots(); } else { await loadMap(); if (!mapBox.hidden) paintMap(); } }, 2500); }

    /* ---------- messages from the pages ---------- */
    const onMsg = e => {
      const d = e.data || {}; if (d.lab !== "live") return;
      const side = e.source === fNow.contentWindow ? "now" : e.source === fNew.contentWindow ? "new" : null; if (!side) return;
      if (d.type === "picked" && side === "now") {
        picked = d.el; pickBtn.textContent = "👆 Point at it"; pickChip.hidden = false;
        pickChip.textContent = `📍 ${picked.text ? "“" + picked.text.slice(0, 40) + "”" : "<" + picked.tag + ">"} ✕`;
        paintAreas();
        try { fNew.contentWindow.postMessage({ lab: "live", type: "show", selector: picked.selector }, "*"); } catch (x) {}
        return;
      }
      if (side === "now" && d.path && (d.type === "loaded" || d.type === "moved")) {        /* Scott clicked around in Now */
        const p = d.path.replace(/([?&])_lab=\d+&?/, "$1").replace(/[?&]$/, "");
        if (p !== path) { path = p; sset(KEY + ".path", path); if (frames.dataset.show !== "now") load("new"); refresh(false); }
        title = d.title || ""; paintWhere();
      }
      if (d.type === "loaded" || d.type === "errors" || d.type === "moved")
        seen[side] = { errors: d.errors || [], blocked: d.blocked || [], loaded: d.type === "loaded" || !!(seen[side] && seen[side].loaded) };
      paint();
    };
    addEventListener("message", onMsg);

    pickBtn.onclick = () => {
      if (!ports) return;
      if (frames.dataset.show === "new") setShow(innerWidth > 820 ? "both" : "now");
      try { fNow.contentWindow.postMessage({ lab: "live", type: "pick", on: true }, "*"); } catch (x) {}
      pickBtn.textContent = "👆 Now tap the part…"; status.textContent = "Tap the part of the ⬅ Now page you mean.";
    };
    pickChip.onclick = () => { picked = null; pickChip.hidden = true; areas.hidden = true; };

    /* 📍 Guided: the picked spot becomes an area card in the chat */
    function area(kind) { const pi = pageInfo();
      return { kind, app: app.name, project: pid, path, file: fileOf(path), page: pi ? pi.name : (title || path), icon: pi ? pi.icon : "📄",
               selector: picked.selector, tag: picked.tag, text: picked.text, html: picked.html }; }
    function paintAreas() {
      if (!opt.onArea || !picked) { areas.hidden = true; status.textContent = picked ? "Got it. Now say what to change." : ""; if (picked) ask.focus(); return; }
      areas.hidden = false;
      areas.replaceChildren(h("b", {}, "📍 Use this spot:"), ...[["change", "✏ Change"], ["add", "➕ Add to"], ["fix", "🛠 Fix"], ["build", "🧱 Build on"]].map(([k, n]) =>
        h("button", { type: "button", onclick: async ev => { ev.target.disabled = true; const a = area(k);
          try { await opt.onArea(a); } finally { ev.target.disabled = false; } } }, n)),
        h("span", { class: "note" }, "→ it goes into the chat with a picture of the spot"));
    }

    /* ---------- 🚦 light (same rules as 🪞 since 2026-11-23) ---------- */
    function paint() {
      const n = chg.pages.length + chg.other.length, pf = fileOf(path);
      keepBtn.disabled = tossBtn.disabled = !n || busy;
      let l = "white", text = "", why = [];
      if (!app) text = "⚪ Loading…";
      else if (!app.up) { l = "red"; text = `🔌 ${app.name} is not running, so there is nothing to show yet. Start it, then press 🔄.`; }
      else if (busy) text = "⏳ The AI is making your change…";
      else if (!n) text = "⚪ No change yet. New is the same as Now.";
      else {
        const bad = chk ? chk.syntax.files.filter(f => !f.ok) : [];
        const nowE = (seen.now && seen.now.errors) || [], newE = (seen.new && seen.new.errors) || [], blocked = (seen.new && seen.new.blocked) || [];
        const fresh = newE.filter(x => !nowE.includes(x)), shown = chg.pages.some(f => f === pf || f.endsWith("/" + pf));
        if (chk && chk.new != null && chk.new >= 400 && !(chk.now >= 400)) { l = "red"; why.push(`The New page did not open (the app answered ${chk.new}).`); }
        bad.forEach(f => { l = "red"; why.push(`${f.file.split("/").pop()}: the code has a mistake — ${f.message}`); });
        fresh.forEach(x => { l = "red"; why.push(`New error on the page: ${x}`); });
        if (l !== "red") {
          if (!chk || !seen.new || !seen.new.loaded) { l = "yellow"; text = "⏳ Checking the New page…"; }
          else {
            if (chg.other.length) why.push(`Behind-the-scenes code changed too (${chg.other.map(f => f.split("/").pop()).join(", ")}). The preview cannot show that part.`);
            if (!shown) why.push(`The change is on another page (${chg.pages.map(f => f.split("/").pop()).join(", ")}). Open it from ▦ Pages to see it.`);
            if (blocked.length) why.push(`The New page tried something the preview holds back: ${blocked[0]}`);
            if (newE.length) why.push(`The page has ${newE.length} error(s), but the Now page has the same ones.`);
            if (!chk.syntax.node) why.push("The code check could not run (node is not installed here).");
            if (robotBusy) why.push("🤖 The robot is testing the change in a real browser…");
            else if (!robot) why.push("🤖 The robot test has not run yet.");
            else if (robot.level === "red") { l = "red"; why.unshift(...robot.why); }
            else why.push(...robot.why);
            l = l === "red" ? "red" : why.length ? "yellow" : "green";
          }
        }
        text = text || (l === "green" ? `🟢 Works. ${(robot && robot.good || []).join(" ")}` : l === "yellow" ? "🟡 Looks OK, but check this:" : "🔴 Something broke:");
      }
      light.dataset.l = l;
      light.replaceChildren(text, why.length ? h("ul", {}, why.slice(0, 6).map(x => h("li", {}, x))) : "");
      if (n && !opt.onArea) quick.open = true;
    }
    async function refresh(check) {
      if (!app || !pid) return;
      const r = await api(`/api/live/changed?project=${encodeURIComponent(pid)}&app=${encodeURIComponent(app.name)}`);
      if (r.ok) chg = r.changed;
      if (check && chg.pages.length + chg.other.length) {
        const c = await api("/api/live/check", { project: pid, app: app.name, path });
        if (c.ok) { chk = c; chg = c.changed; }
        robotBusy = true; robot = null; paint();
        const rb = await api("/api/live/robot", { project: pid, app: app.name, path, selector: picked ? picked.selector : "" });
        robotBusy = false;
        robot = rb.ok ? rb.robot : { level: "yellow", why: [`🤖 Robot test did not run: ${rb.message || "no answer"}`] };
      }
      paint();
    }

    /* ---------- ✨ quick change by the Lab's agent ---------- */
    async function model() {
      const proj = (S.projects || []).find(x => x.id === pid) || {};
      const provs = (S.providers || []).filter(x => (!proj.sensitive || x.local) && !x.off);
      const prov = (provs.find(x => x.id === sget("provider", "")) || provs[0] || {}).id;
      if (!prov) return null;
      let m = sget("model." + prov, "");
      if (!m) { const r = await api(`/api/models?provider=${encodeURIComponent(prov)}&project=${encodeURIComponent(pid)}`); m = r.ok && r.models[0] || ""; }
      return m ? { prov, m } : null;
    }
    function taskText() {
      const file = (app.web ? app.web + "/" : "") + fileOf(path), copy = `repos/${app.repo}/${file}`, have = chg.pages.includes(file);
      let t = `Change one page of the ${app.name} app.\nWhat Scott wants: ${ask.value.trim()}\n`;
      if (picked) t += `The spot he pointed at on the page: a <${picked.tag}>${picked.text ? ` showing "${picked.text}"` : ""}; CSS path: ${picked.selector}; its HTML starts: ${picked.html}\n`;
      return t + `The page's file is ${file} in the linked folder "${app.repo}".\nSteps: 1) ${have
        ? `Your copy ${copy} already exists and holds earlier changes — do NOT pull it again; keep working on that copy.`
        : `repo pull that one file from "${app.repo}" (it lands at ${copy}).`} 2) Find the spot: run grep -n with a few words from it on ${copy}, then read only those lines (the file can be big). 3) Change your copy with edit, one spot at a time, matching the code around it. Change only what was asked — nothing else. 4) If the page's script lives in another file you must change, pull and edit that one too, and run node --check on any .js file you changed. 5) Do NOT propose. Scott looks at the live preview and presses Keep himself. Then done, with one plain sentence saying what you changed.`;
    }
    const RUN = () => "liverun." + pid;
    async function poll() {
      const id = sget(RUN(), null); if (!id || !panel.isConnected) return;
      const r = await api(`/api/agent/run?id=${encodeURIComponent(id)}`);
      if (!r.ok) { sset(RUN(), null); busy = false; stopBtn.hidden = true; goBtn.disabled = false; return paint(); }
      const run = r.run;
      if (run.state === "running") {
        busy = true; goBtn.disabled = true; stopBtn.hidden = false;
        status.textContent = `🤖 Working… step ${run.steps.length} of up to ${run.step_cap} · $${run.usd.toFixed(3)}`;
        paint(); timer = setTimeout(poll, 1500); return;
      }
      busy = false; goBtn.disabled = false; stopBtn.hidden = true; sset(RUN(), null);
      status.textContent = run.why ? run.why.slice(0, 300) : "Done.";
      if (frames.dataset.show === "now") setShow(innerWidth > 820 ? "both" : "new");
      load("new"); await refresh(true);
      if (picked) setTimeout(() => { try { fNew.contentWindow.postMessage({ lab: "live", type: "show", selector: picked.selector }, "*"); } catch (x) {} }, 2500);
    }
    goBtn.onclick = async () => {
      if (!app) return;
      if (!(S.flags || {}).agent) { status.textContent = "⏸ The 🤖 Agent is not switched on, so the AI cannot make changes."; return; }
      if (!ask.value.trim()) { status.textContent = "✏️ Say what you want changed first."; ask.focus(); return; }
      const pm = await model();
      if (!pm) { status.textContent = "⚠️ No AI model is ready. Pick one on the Lab's main screen first."; return; }
      goBtn.disabled = true; status.textContent = `🤖 Starting (${pm.m})…`;
      const r = await api("/api/agent/start", { project: pid, provider: pm.prov, model: pm.m, task: taskText(), kind: "live" });
      if (!r.ok) { goBtn.disabled = false; status.textContent = `${r.icon || "⚠️"} ${r.message || "Didn't start."}`; return; }
      sset(RUN(), r.run.id); busy = true; paint(); poll();
    };
    stopBtn.onclick = async () => { const id = sget(RUN(), null); if (id) await api("/api/agent/stop", { id }); };
    keepBtn.onclick = async () => {
      keepBtn.disabled = true;
      const r = await api("/api/live/keep", { project: pid, app: app.name, note: ask.value.trim().slice(0, 200) });
      if (!r.ok) { status.textContent = `${r.icon || "⚠️"} ${r.message || "Could not keep it."}`; return paint(); }
      status.replaceChildren(`✋ ${r.held.length} change(s) are waiting for your OK. `,
        h("a", { href: "/#yours=held", target: "_top" }, "Open ✋ Waiting"), r.skipped.length ? ` · not kept: ${r.skipped.join(" ")}` : "");
      refresh(false);
    };
    let sure = 0;
    tossBtn.onclick = async () => {
      if (Date.now() - sure > 4000) { sure = Date.now(); tossBtn.textContent = "🗑 Sure? Tap again"; setTimeout(() => { tossBtn.textContent = "🗑 Throw away"; }, 4000); return; }
      sure = 0; tossBtn.textContent = "🗑 Throw away";
      const r = await api("/api/live/discard", { project: pid, app: app.name });
      status.textContent = r.ok ? "🗑 Thrown away. New is the same as Now again." : `${r.icon || "⚠️"} ${r.message || "Could not throw it away."}`;
      chk = null; load("new"); refresh(false);
    };
    saveBox.onchange = async () => { const r = await api("/api/live/writes", { allow: saveBox.checked }); saveBox.checked = !!(r.ok && r.writes); load("new"); };
    reload.onclick = () => { loadBoth(); refresh(true); };

    /* ---------- start ---------- */
    (async () => {
      S = await api("/api/state");
      if (!S.ok) { light.textContent = "🔌 The Lab server isn't answering."; return; }
      if (!(S.flags || {}).live) {
        root.replaceChildren(h("div", { class: "lp" }, h("div", { class: "light", "data-l": "yellow" },
          "⏸ Show & change is switched off. Turn on 🪞 in the Lab's ⚙️ switches (flag \"live\"), then come back.")));
        return;
      }
      const r = await api("/api/live/apps");
      if (!r.ok) { light.textContent = `${r.icon || "⚠️"} ${r.message || "Show & change is not answering."}`; return; }
      apps = r.apps;
      if (!apps.length) { light.textContent = "🔗 No app is set up yet. On gandalf: python3 -m ailab link hermes ~/hermes — then come back."; return; }
      app = apps.find(a => a.name === (opt.app || "hermes")) || apps[0];
      if (!pid) { const hm = await api("/api/live/home", { app: app.name }); pid = hm.ok ? hm.project : "scratch"; }
      const o = await api("/api/live/open", { project: pid, app: app.name });
      if (!o.ok) { light.dataset.l = "red"; light.textContent = `${o.icon || "⚠️"} ${o.message || "Could not open the preview."}`; return; }
      ports = o.ports; chg = o.changed; saveBox.checked = !!o.writes;
      await loadMap(); paintWhere(); loadBoth(); refresh(true); poll();
      if (map && map.shots && map.shots.running) watchShots();
    })();

    return {
      open: go,
      project: () => pid,
      close() { clearTimeout(timer); clearTimeout(shotT); removeEventListener("message", onMsg); document.removeEventListener("keydown", esc); },
    };
  }
  window.LivePanel = { mount };
})();

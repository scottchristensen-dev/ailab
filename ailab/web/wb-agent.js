/* 🧪 Workbench preview + agent — split out of index.html (Lab upgrade U2, 2026-12-01). Classic script: shares globals with the other wb-*.js, load order = index.html order. */
/* ---------- live preview (flag `preview`) ---------- */
let pvTimer = null, pvPoll = null, pvFile = store.get("pvfile", "index.html");
function previewView(wb) {
  if (!S.flags.preview) return wb ? null : [offCard("preview", "👁", "Live preview")];
  const p = curProject(), src = `/preview/${encodeURIComponent(p.id)}/`;
  const note = h("span", { class: "note", id: "pvnote", role: "status" });
  const tabs = h("div", { class: "bar2", id: "pvtabs", role: "group", "aria-label": "Files" }, "⏳");
  const ed = h("textarea", { class: "code", id: "pvcode", spellcheck: "false", "aria-label": "Code",
    oninput: () => edited(), onkeydown: e => {
      if ((e.ctrlKey || e.metaKey) && e.key === "s") { e.preventDefault(); save(); }
      else if (e.key === "Tab" && !e.shiftKey) { e.preventDefault(); ed.setRangeText("  ", ed.selectionStart, ed.selectionEnd, "end"); edited(); }
    } });
  const saveBtn = h("button", { class: "btn pri", id: "pvsave", title: "Save (Ctrl+S) — the preview reloads", onclick: save }, "💾 Save");
  const restore = h("div", { class: "warnbox", id: "pvrestore", hidden: true });
  const frame = h("iframe", { sandbox: "allow-scripts allow-forms allow-modals", referrerpolicy: "no-referrer",
    class: "frame", id: "pvframe", title: "Live preview", src });
  let disk = "", lastV = "", t = null;
  const key = () => `pvdraft.${p.id}.${pvFile}`;

  function edited() {
    const dirty = ed.value !== disk;
    store.set(key(), dirty ? ed.value : null);                   // instant local copy
    note.textContent = dirty ? "✏️ not saved yet" : "";
    clearTimeout(t);
    if (dirty) t = setTimeout(() => api("/api/autosave", { project: p.id, field: "file:" + pvFile, text: ed.value })
      .then(r => { if (ed.value !== disk) note.textContent = r.ok ? "✏️ not saved yet · 💾 draft kept" : "✏️ not saved · ⚠️ draft only on this device"; }), 700);
    paintTabs();
  }
  async function save() {
    saveBtn.disabled = true;
    const r = await api("/api/preview/file", { project: p.id, path: pvFile, text: ed.value });
    saveBtn.disabled = false;
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Not saved."}`; return; }
    disk = ed.value; store.set(key(), null); note.textContent = "✅ saved — reloading"; paintTabs(); poll();
  }
  let files = [];
  function paintTabs() {
    tabs.innerHTML = "";
    files.filter(f => f.editable).forEach(f => {
      const dirty = store.get(`pvdraft.${p.id}.${f.path}`, null) != null;
      tabs.append(h("button", { class: "tab", "aria-pressed": String(f.path === pvFile), onclick: () => { open(f.path); if (wb) wb.onPick(); } },
        f.path, dirty ? h("span", { class: "dot", title: "not saved" }, " ●") : null));
    });
  }
  async function open(path) {
    pvFile = path; store.set("pvfile", path);
    const r = await api(`/api/preview/file?project=${encodeURIComponent(p.id)}&path=${encodeURIComponent(path)}`);
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message}`; return; }
    disk = r.text; ed.value = r.text;
    const draft = store.get(key(), null);
    restore.hidden = draft == null || draft === disk; restore.innerHTML = "";
    if (!restore.hidden) restore.append("↩ You have an unsaved edit of this file. ",
      h("button", { class: "btn", onclick: () => { ed.value = draft; restore.hidden = true; edited(); } }, "Bring it back"),
      " ", h("button", { class: "btn", onclick: () => { store.set(key(), null); restore.hidden = true; paintTabs(); } }, "✕ Drop it"));
    note.textContent = ""; paintTabs(); if (wb) wb.onOpen(path);
  }
  async function refresh() {                                  // the agent changed files: new list, and reload the open file unless you're mid-edit
    const r = await api(`/api/preview/files?project=${encodeURIComponent(p.id)}`); if (!r.ok) return;
    files = r.files; if (!files.some(f => f.path === pvFile && f.editable)) pvFile = (files.find(f => f.editable) || {}).path;
    if (pvFile && (ed.value === disk || !disk)) open(pvFile); else paintTabs();
  }
  async function poll() {
    if (!(view === "preview" || (wb && view === "start")) || document.hidden) return;
    const r = await api(`/api/preview/version?project=${encodeURIComponent(p.id)}`);
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message}`; return; }
    if (lastV && r.v !== lastV) { frame.src = `${src}?v=${r.v}`; if (note.textContent.startsWith("✅")) note.textContent = "✅ saved · 🔄 reloaded"; }
    lastV = r.v;
  }
  api(`/api/preview/files?project=${encodeURIComponent(p.id)}`).then(r => {
    if (!r.ok) { tabs.textContent = `${r.icon || "⚠️"} ${r.message}`; ed.disabled = saveBtn.disabled = true; return; }
    files = r.files; if (!files.some(f => f.path === pvFile && f.editable)) pvFile = (files.find(f => f.editable) || {}).path;
    if (pvFile) open(pvFile); else tabs.textContent = "📭 no editable files";
  });
  pvPoll = poll; clearInterval(pvTimer); pvTimer = setInterval(poll, 1200); poll();
  const tools = h("div", { class: "bar2" },
    h("span", { "aria-hidden": "true" }, "👁"),
    h("button", { class: "ib", title: "Reload", "aria-label": "Reload preview", onclick: () => { frame.src = `${src}?r=${Date.now()}`; } }, "↻"),
    h("button", { class: "ib", id: "pvcap", title: "Screen capture", "aria-label": "Screen capture", onclick: () => capture(frame, p.id, note) }, "📸"),
    h("a", { class: "ib", href: src, target: "_blank", rel: "noopener", title: "Open in its own tab", "aria-label": "Open in its own tab" }, "↗"),
    h("span", { class: "note", id: "pvcapnote" }));
  if (wb) return { tabs, saveBtn, note, restore, ed, tools, frame, refresh,
    pick: path => { if (files.some(f => f.path === path && f.editable)) { open(path); wb.onPick(); } else note.textContent = "📦 That file can't be edited here."; } };
  return [projectRow(), h("section", { class: "split" },
    h("div", { class: "pane" }, h("div", { class: "bar2" }, tabs, saveBtn), note, restore, ed),
    h("div", { class: "pane pvpane" }, tools, frame))];
}

/* 📸 the browser asks which tab to share; we grab one frame and crop it to the preview */
async function capture(frame, pid, note, lane) {
  const out = note || $("#pvcapnote");
  if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) {
    out.textContent = "📸 Use the phone's own screenshot here — capture needs a desktop browser."; return;
  }
  let stream;
  try {
    stream = await navigator.mediaDevices.getDisplayMedia({ video: { displaySurface: "browser" }, audio: false,
      preferCurrentTab: true, selfBrowserSurface: "include" });
  } catch (e) { out.textContent = "📸 Capture cancelled."; return; }
  try {
    const v = h("video", { muted: true, playsinline: true }); v.srcObject = stream; await v.play();
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const b = frame.getBoundingClientRect(), sx = v.videoWidth / innerWidth, sy = v.videoHeight / innerHeight;
    const c = h("canvas", { width: Math.round(b.width * sx), height: Math.round(b.height * sy) });
    c.getContext("2d").drawImage(v, b.left * sx, b.top * sy, b.width * sx, b.height * sy, 0, 0, c.width, c.height);
    const png = c.toDataURL("image/png");
    const a = h("a", { href: png, download: `preview-${pid}-${Date.now()}.png` }); a.click();
    const r = lane ? await api("/api/compare/capture", { project: pid, id: lane.id, lane: lane.k, png })
                   : await api("/api/preview/capture", { project: pid, png });
    out.textContent = r.ok ? `📸 saved ${r.file || "for this model"}` : `📸 downloaded · ⚠️ ${r.message || "not kept in the project"}`;
  } finally { stream.getTracks().forEach(t => t.stop()); }
}
document.addEventListener("visibilitychange", () => { if (!document.hidden && (view === "preview" || view === "start") && pvPoll) pvPoll(); });

/* ---------- agent (flag `agent`) ---------- */
let agTimer = null;
const ICON = { list: "📂", read: "📖", write: "📝", edit: "✏️", repo: "🔗", run: "▶️", hermes: "🔌", done: "✅", bad_reply: "↻", ask: "❓", plan: "🗺" };
const STATE = { waiting: "⏳ Waiting", skipped: "⏭ Skipped", running: "⏳ Working", done: "✅ Done", unproven: "⚠️ Not proven", stopped: "⏹ Stopped", capped: "🧢 Hit a limit", interrupted: "⏸ Paused — Lab restarted",
                refused: "🔒 Refused", failed: "⚠️ Failed" };
/* 🚨 2026-11-27 (Scott, 🛠 idea #1): a 🤖 Make run that went wrong → the 💬 Lab chat with the error already typed in.
   Nothing is sent: the chat page fills its box, Scott picks 🔒/🔓 + ⚡/💪/🧠 and taps ▶. */
const ASK_STATES = ["failed", "unproven", "capped", "refused"];
function askChatText(p, run, step) {
  const cut = (s, n) => { s = String(s == null ? "" : s).replace(/\s+/g, " ").trim(); return s.length > n ? s.slice(0, n - 1) + "…" : s; };
  const all = run.steps || [], errs = all.filter(s => (s.result || {}).error), bad = step || errs[errs.length - 1];
  const line = s => `#${s.n} ${s.action} ${cut(s.path || s.cmd || s.tool || s.summary || "", 80)}${(s.result || {}).error ? " ⚠️ " + cut(s.result.error, 160) : ""}`;
  return [`🚨 A 🤖 Make run went wrong — please look and tell me the fix.`,
    `📁 ${p.name || p.id} · run ${run.id || "?"} · ${STATE[run.state] || run.state}`,
    `📝 ${cut(String(run.task || "").split("\n")[0], 160)}`,
    bad ? `⚠️ Step ${bad.n} (${bad.action}): ${cut(bad.result.error, 400)}` : null,
    run.why ? `ℹ️ ${cut(run.why, 300)}` : null,
    all.length ? "🔨 Last steps:\n" + all.slice(-3).map(line).join("\n") : null].filter(Boolean).join("\n").slice(0, 1800);
}
function askChatBtn(p, run, step) {
  return h("button", { class: "btn askchat", type: "button", title: "Open the 💬 Lab chat with this error typed in — you pick the brain and tap ▶",
    onclick: e => { e.stopPropagation(); location.href = "/improve#ask=" + encodeURIComponent(askChatText(p, run, step)); } }, "🚨 Ask 💬 chat about this");
}
/* ---------- 🎨 picture Looks (2026-11-24, Scott: "checkboxes for style/theme/mood… must not take the whole screen") ----------
   One line under the idea box: 🎨 Look: [Oil painting ✕] [Moody ✕] … [🎨 Change]. Change opens a sheet: tabs (Medium ·
   Style · Theme · Mood · Light · Colour · Camera · Era · Finish), 8 chips + Show all, search across every tab, Saved Looks.
   Limits: Medium 1 (a new one replaces it) · 3 per tab · 8 in all. Clashes are a soft note. The Look rides in the task as
   one `Look: a · b · c` line, so 🔁 Make another and ✏️ Change it carry it like Style/Shape. Catalog: ailab/looks.json. */
let LOOKS = null;
async function looksLoad(force) { if (!LOOKS || force) { const r = await api("/api/looks"); if (r.ok) LOOKS = r; } return LOOKS; }
const LOOK_SEP = " · ";
const lookFill = (el, ...k) => el.replaceChildren(...k.flat().filter(x => x != null));   /* replaceChildren prints null as text */
function lookFromText(t) { const m = String(t || "").match(/^Look:\s*(.*)$/m); return m ? m[1].split(/\s*[·;|,]\s*/).map(s => s.trim()).filter(Boolean) : []; }
function lookStrip(t) { return String(t || "").replace(/^Look:.*(?:\n|$)/gm, "").replace(/\n+$/, ""); }
function lookIndex() { const ix = {}; (LOOKS ? LOOKS.tabs : []).forEach(t => (t.items || []).forEach(it => { ix[it.n.toLowerCase()] = { tab: t, it }; })); return ix; }
function lookClashes(names) {
  const low = new Set(names.map(n => n.toLowerCase())), out = [];
  ((LOOKS && LOOKS.clash) || []).forEach(([a, bs]) => { if (low.has(a.toLowerCase())) bs.split("|").forEach(b => { if (low.has(b.toLowerCase())) out.push(`${a} + ${b}`); }); });
  return out;
}
/* Returns { row, get(), set(names), text(task) → task with the Look line, show(on) } */
function lookPicker(pid) {
  const key = "look." + pid;
  let cur = store.get(key, null), shown = false;
  const row = h("div", { class: "lookrow", id: "aglook", role: "group", "aria-label": "Picture look", hidden: true });
  const save = () => store.set(key, cur);
  looksLoad().then(L => { if (cur == null) { cur = (L && L.last) || []; save(); } paint(); });
  function paint() {
    row.hidden = !shown;
    if (!shown) return;
    const c = cur || [], clash = LOOKS ? lookClashes(c) : [];
    lookFill(row, h("span", { class: "tlead" }, "🎨 Look:"),
      ...(c.length ? c.map(n => h("button", { class: "lchip", type: "button", title: `Take ${n} off`, "aria-label": `Take ${n} off`,
        onclick: () => { cur = c.filter(x => x !== n); save(); paint(); } }, n, h("span", { "aria-hidden": "true" }, " ✕")))
        : [h("span", { class: "note" }, "none yet")]),
      h("button", { class: "btn lookbtn", type: "button", id: "aglookbtn", onclick: open }, c.length ? "🎨 Change" : "🎨 Pick a look"),
      clash.length ? h("span", { class: "note lookwarn" }, `⚠️ ${clash.join(", ")} may fight each other`) : null);
  }
  async function open() {
    await looksLoad(true);
    if (!LOOKS) return;
    const ix = lookIndex(), maxT = LOOKS.max_total || 8;
    let picks = [...(cur || [])], tab = store.get("looktab", LOOKS.tabs[0].id), all = false, q = "";
    const dlg = h("dialog", { class: "lookdlg", "aria-label": "Pick a look" });
    const search = h("input", { type: "search", placeholder: "🔎 Search every tab — e.g. neon, film, gothic", "aria-label": "Search looks", maxlength: 40 });
    const tabsEl = h("div", { class: "looktabs", role: "tablist" }), chipsEl = h("div", { class: "lookchips" });
    const picked = h("div", { class: "lookpicked", "aria-live": "polite" }), note = h("div", { class: "note", role: "status" });
    const savedSel = h("select", { "aria-label": "Saved looks" }), nameIn = h("input", { type: "text", placeholder: "Name this look", "aria-label": "Name for this look", maxlength: 40 });
    const tabOf = n => (ix[n.toLowerCase()] || {}).tab;
    function toggle(it, t) {
      note.textContent = "";
      const has = picks.some(p => p.toLowerCase() === it.n.toLowerCase());
      if (has) { picks = picks.filter(p => p.toLowerCase() !== it.n.toLowerCase()); return paintDlg(); }
      const max = t.max || 3, same = picks.filter(p => tabOf(p) && tabOf(p).id === t.id);
      if (max === 1 && same.length) picks = picks.filter(p => !same.includes(p));          /* Medium: the new one replaces it */
      else if (same.length >= max) { note.textContent = `✋ ${max} ${t.label} picks at most — take one off first.`; return paintDlg(); }
      if (picks.length >= maxT) { note.textContent = `✋ ${maxT} picks at most — take one off first.`; return paintDlg(); }
      picks.push(it.n); paintDlg();
    }
    const chip = (it, t, label) => { const on = picks.some(p => p.toLowerCase() === it.n.toLowerCase());
      return h("button", { class: "tchip" + (on ? " on" : ""), type: "button", "aria-pressed": String(on), title: it.p || it.n, onclick: () => toggle(it, t) },
        (on ? "✓ " : "") + it.n + (label ? ` · ${t.label}` : "")); };
    function paintDlg() {
      const term = q.trim().toLowerCase();
      tabsEl.replaceChildren(...LOOKS.tabs.map(t => { const n = picks.filter(p => tabOf(p) && tabOf(p).id === t.id).length;
        return h("button", { class: "looktab" + (t.id === tab && !term ? " on" : ""), type: "button", role: "tab", "aria-selected": String(t.id === tab && !term),
          onclick: () => { tab = t.id; store.set("looktab", tab); all = false; q = ""; search.value = ""; paintDlg(); } },
          `${t.icon || ""} ${t.label}${n ? ` (${n})` : ""}`); }));
      if (term) {
        const hits = LOOKS.tabs.flatMap(t => (t.items || []).filter(it => (it.n + " " + (it.p || "")).toLowerCase().includes(term)).map(it => chip(it, t, true)));
        chipsEl.replaceChildren(...(hits.length ? hits : [h("span", { class: "note" }, "Nothing matches — try another word.")]));
      } else {
        const t = LOOKS.tabs.find(x => x.id === tab) || LOOKS.tabs[0], items = t.items || [], few = innerWidth < 700 ? 6 : 8;
        const list = all ? items : items.slice(0, few);
        lookFill(chipsEl, ...list.map(it => chip(it, t)),
          items.length > few ? h("button", { class: "tchip more2", type: "button", onclick: () => { all = !all; paintDlg(); } }, all ? "▴ Fewer" : `▾ Show all ${items.length}`) : null,
          h("span", { class: "note looklimit" }, t.max === 1 ? "Pick 1" : `Up to ${t.max || 3}`));
      }
      const clash = lookClashes(picks);
      lookFill(picked, h("b", {}, `Your look (${picks.length}/${maxT}): `),
        ...(picks.length ? picks.map(n => h("button", { class: "lchip", type: "button", "aria-label": `Take ${n} off`, onclick: () => { picks = picks.filter(x => x !== n); paintDlg(); } }, n, " ✕"))
          : [h("span", { class: "note" }, "nothing picked — the picture follows your words only")]),
        clash.length ? h("div", { class: "note lookwarn" }, `⚠️ ${clash.join(", ")} may fight each other (it still runs).`) : null);
      const sv = LOOKS.saved || [];
      savedSel.replaceChildren(h("option", { value: "" }, sv.length ? `⭐ Saved looks (${sv.length})` : "No saved looks yet"),
        ...sv.map(s => h("option", { value: s.name }, `${s.name} — ${s.look.join(LOOK_SEP)}`)));
    }
    search.oninput = () => { q = search.value; paintDlg(); };
    savedSel.onchange = () => { const s = (LOOKS.saved || []).find(x => x.name === savedSel.value); if (s) { picks = [...s.look]; nameIn.value = s.name; note.textContent = `⭐ Using “${s.name}”.`; paintDlg(); } };
    const saveBtn = h("button", { class: "btn", type: "button", onclick: async () => {
      const r = await api("/api/looks/save", { name: nameIn.value, look: picks });
      if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't save."}`; return; }
      LOOKS.saved = r.saved; note.textContent = `💾 Saved “${nameIn.value.trim()}”.`; paintDlg(); } }, "💾 Save");
    const delBtn = h("button", { class: "btn", type: "button", title: "Delete the saved look picked on the left", onclick: async () => {
      if (!savedSel.value) { note.textContent = "Pick a saved look first."; return; }
      const r = await api("/api/looks/delete", { name: savedSel.value }); if (r.ok) { LOOKS.saved = r.saved; note.textContent = "🗑 Deleted."; paintDlg(); } } }, "🗑");
    const done = () => { cur = picks; save(); paint(); dlg.close(); };
    dlg.append(h("form", { method: "dialog", onsubmit: e => { e.preventDefault(); done(); } },
      h("div", { class: "lookhead" }, h("h3", {}, "🎨 Look"), h("button", { class: "btn", type: "button", "aria-label": "Close without changes", onclick: () => dlg.close() }, "✕")),
      search, tabsEl, chipsEl, note, picked,
      h("div", { class: "runbar looksaved" }, savedSel, delBtn, nameIn, saveBtn),
      h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "submit" }, "✅ Use this look ⭐"),
        h("button", { class: "btn", type: "button", onclick: () => { picks = []; note.textContent = ""; paintDlg(); } }, "Clear all"))));
    dlg.addEventListener("close", () => dlg.remove());
    dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });
    document.body.append(dlg); paintDlg(); dlg.showModal(); search.blur();
  }
  return {
    row,
    get: () => [...(cur || [])],
    set(names) { cur = [...names]; save(); paint(); },
    show(on) { if (shown !== !!on) { shown = !!on; paint(); } },
    text(t) { return shown && (cur || []).length && !/^Look:/m.test(t) ? `${t.replace(/\s+$/, "")}\nLook: ${cur.join(LOOK_SEP)}` : t; },
  };
}

/* ---------- 🎬 Production (2026-11-26, Scott: "organizing a cast for a hollywood film … interviewed by the crew …
   setting the scene"). One line under the idea box: 🎬 Scene: [Close-up shot ✕] [+3 extras ✕] [🎬 Cast & crew].
   The sheet walks: 🎭 Casting (leads from the global cast, 0–4 extras the Lab designs — a description is optional) →
   one crew question at a time (ready answers · write-in · 🎲 Crew decides) → 📋 Call sheet (tap a line to change it,
   save it as a Scene). Lighting / mood / medium / style / colour / texture questions show the 🎨 Look's own tabs and
   land in the Look line — one list, never two. Scene answers ride in the task as `Scene: q=answer · …` and
   `Extras: n · description` lines, before the Look line, so 🔁 Make another and ✏️ Change it carry them.
   🎞 Lens wall: an answer with a sample picture shows base → sample side by side. Catalog: ailab/scene.json. */
let SCENE = null;
async function sceneLoad(force) { if (!SCENE || force) { const r = await api("/api/scene"); if (r.ok) SCENE = r; } return SCENE; }
const sceneSlug = s => String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
const sceneClean = v => String(v || "").replace(/[\r\n·|]+/g, " ").replace(/\s+/g, " ").replace(/^[ .;,]+|[ .;,]+$/g, "").slice(0, 120);
function sceneFromText(t) {
  const out = { scene: [], extras: { n: 0, descs: [] } };
  (String(t || "").match(/^Scene:.*$/gm) || []).forEach(l => l.replace(/^Scene:\s*/, "").split(/\s*[·|]\s*/).forEach(piece => {
    const i = piece.indexOf("="), q = i > 0 ? piece.slice(0, i).trim().toLowerCase() : "note", v = sceneClean(i > 0 ? piece.slice(i + 1) : piece);
    if (v) out.scene.push([q, v]); }));
  const m = String(t || "").match(/^Extras:\s*(.*)$/m);
  if (m) { const b = m[1].split(/\s*[·|]\s*/); out.extras = { n: Math.max(0, Math.min(4, parseInt(b[0], 10) || 0)), descs: b.slice(1).map(sceneClean).filter(Boolean) }; }
  return out;
}
function sceneStrip(t) { return String(t || "").replace(/^(?:Scene|Extras):.*(?:\n|$)/gm, "").replace(/\n+$/, ""); }
/* Returns { row, show(on), text(task) → task with the Scene/Extras lines, fromText(task), get() } */
function productionPicker(p, look, ctl) {
  const key = "prod." + p.id;
  let cur = store.get(key, null) || { scene: [], extras: { n: 0, descs: [] } }, shown = false;
  const row = h("div", { class: "lookrow", id: "agprod", role: "group", "aria-label": "Cast and scene", hidden: true });
  const save = () => store.set(key, cur);
  const has = () => cur.scene.length || cur.extras.n;
  function paint() {
    row.hidden = !shown;
    if (!shown) return;
    lookFill(row, h("span", { class: "tlead" }, "🎬 Scene:"),
      ...cur.scene.map(([q, v], i) => h("button", { class: "lchip", type: "button", title: `Take ${v} off`, "aria-label": `Take ${v} off`,
        onclick: () => { cur.scene.splice(i, 1); save(); paint(); } }, v, h("span", { "aria-hidden": "true" }, " ✕"))),
      cur.extras.n ? h("button", { class: "lchip", type: "button", title: "Take the extras off", "aria-label": "Take the extras off",
        onclick: () => { cur.extras = { n: 0, descs: [] }; save(); paint(); } }, `+${cur.extras.n} extra${cur.extras.n === 1 ? "" : "s"}`, h("span", { "aria-hidden": "true" }, " ✕")) : null,
      has() ? null : h("span", { class: "note" }, "not set"),
      h("button", { class: "btn lookbtn", type: "button", id: "agprodbtn", onclick: open }, has() ? "🎬 Change" : "🎬 Cast & crew"));
  }
  async function open() {
    await Promise.all([sceneLoad(true), looksLoad(true)]);
    if (!SCENE) return;
    const video = (ctl.kinds() || []).includes("video");
    const crew = Object.fromEntries(SCENE.crew.map(c => [c.id, c])), maxX = SCENE.max_extras || 4;
    const lookTab = id => ((LOOKS && LOOKS.tabs) || []).find(t => t.id === id);
    const lix = LOOKS ? lookIndex() : {}, maxLook = (LOOKS && LOOKS.max_total) || 8;
    let ans = cur.scene.map(x => [...x]), ex = { n: cur.extras.n, descs: [...cur.extras.descs] }, lk = look.get();
    let quick = store.get("prodquick", true), step = 0, all = false;
    const qs = () => SCENE.questions.filter(q => (!q.kinds || (video && q.kinds.includes("video"))) && (!q.look || lookTab(q.look)) && (!quick || q.quick));
    const steps = () => ["cast", ...qs().map(q => q.id), "sheet"];
    const dlg = h("dialog", { class: "lookdlg proddlg", "aria-label": "Cast and crew" });
    const body = h("div", { class: "prodbody" }), note = h("div", { class: "note", role: "status" }), foot = h("div", { class: "runbar" }), prog = h("span", { class: "note" });
    const of = q => q.look ? lk.filter(n => lix[n.toLowerCase()] && lix[n.toLowerCase()].tab.id === q.look) : ans.filter(a => a[0] === q.id).map(a => a[1]);
    function pick(q, name) {
      note.textContent = "";
      const mine = of(q), on = mine.some(v => v.toLowerCase() === name.toLowerCase());
      if (q.look) {
        const t = lookTab(q.look), max = t.max || 3;
        if (on) lk = lk.filter(n => n.toLowerCase() !== name.toLowerCase());
        else { if (max === 1 || mine.length >= max) lk = lk.filter(n => n !== mine[0]);
          if (lk.length >= maxLook) { note.textContent = `✋ The 🎨 Look holds ${maxLook} picks — take one off first.`; return paintStep(); }
          lk.push(name); }
      } else {
        const max = q.max || 1;
        if (on) ans = ans.filter(a => !(a[0] === q.id && a[1].toLowerCase() === name.toLowerCase()));
        else { if (mine.length >= max) { const drop = mine[0]; ans = ans.filter(a => !(a[0] === q.id && a[1] === drop)); } ans.push([q.id, name]); }
      }
      paintStep();
    }
    function sample(q, name) {                              /* 🎞 lens wall: base → this answer, when a sample has been made */
      const sm = SCENE.samples || {}, f = (sm.have || {})[`${sceneSlug(q.look ? "look-" + q.look : q.id)}__${sceneSlug(name)}`];
      if (!f) return null;
      const pic = (file, cap) => h("figure", {}, h("img", { src: `/api/scene/sample?f=${encodeURIComponent(file)}`, alt: cap, loading: "lazy" }), h("figcaption", { class: "note" }, cap));
      return h("div", { class: "prodsample" }, sm.base ? pic(sm.base, "Before") : null, pic(f, name));
    }
    function castStep() {
      const leads = h("div", { class: "lookchips" }, h("span", { class: "note" }, "Loading the cast…"));
      (async () => {
        const x = await api(`/api/cast?project=${encodeURIComponent(p.id)}`);
        if (!x.ok) { leads.replaceChildren(h("span", { class: "note" }, `${x.icon || "⚠️"} ${x.message || "The global cast isn't reachable."} Your words decide who is in it.`)); return; }
        const ids = new Set((x.chosen || {}).ids || []), chars = x.characters || [];
        leads.replaceChildren(...(chars.length ? chars.slice(0, 40).map(c => h("button", { class: "tchip prodlead" + (ids.has(c.id) ? " on" : ""), type: "button", "aria-pressed": String(ids.has(c.id)), title: c.brief || c.name,
          onclick: async e => { e.currentTarget.disabled = true;
            const r = await api(ids.has(c.id) ? "/api/cast/leave" : "/api/cast/use", { project: p.id, id: c.id });
            note.textContent = r.ok ? (ids.has(c.id) ? `✕ ${c.name} is off the cast.` : `🎭 ${c.name} is a lead.`) : `${r.icon || "⚠️"} ${r.message || "Didn't work."}`;
            if (ctl.castChanged) ctl.castChanged(); paintStep(); } },
          c.anchor_path ? h("img", { src: `/api/cast/pic?path=${encodeURIComponent(c.anchor_path)}`, alt: "" }) : null, (ids.has(c.id) ? "✓ " : "") + c.name))
          : [h("span", { class: "note" }, "No characters saved yet — ⭐ Make a character on any picture, or skip: your words decide who is in it.")]));
      })();
      const descs = h("div", { class: "prodextras" });
      const paintX = () => {
        count.textContent = String(ex.n);
        descs.replaceChildren(...Array.from({ length: ex.n }, (_, i) => h("input", { type: "text", maxlength: 120, value: ex.descs[i] || "", "aria-label": `Extra ${i + 1} description (optional)`,
          placeholder: `Extra ${i + 1} — leave empty and the Lab designs them`, oninput: e => { ex.descs[i] = e.target.value; } })));
      };
      const count = h("b", { class: "prodcount", "aria-live": "polite" }, "0");
      const stepBtn = (d, label, aria) => h("button", { class: "btn", type: "button", "aria-label": aria, onclick: () => { ex.n = Math.max(0, Math.min(maxX, ex.n + d)); paintX(); } }, label);
      const box = h("div", {}, h("h4", {}, "🎭 Leads — tap who stars"), leads,
        h("h4", {}, `🧑‍🤝‍🧑 Extras — background people the Lab makes (0–${maxX})`),
        h("div", { class: "runbar" }, stepBtn(-1, "−", "One extra fewer"), count, stepBtn(1, "+", "One extra more"), h("span", { class: "note" }, "They stay behind the lead and each looks different.")), descs);
      paintX();
      return box;
    }
    function qStep(q) {
      const c = crew[q.crew] || { icon: "🎬", label: "Crew" }, mine = of(q), t = q.look ? lookTab(q.look) : null;
      const items = (t ? t.items : q.items) || [], few = innerWidth < 700 ? 6 : 9;
      const isOn = it => mine.some(v => v.toLowerCase() === it.n.toLowerCase());
      const list = all ? items : [...items.slice(0, few), ...items.slice(few).filter(isOn)];   /* a pick is never hidden under Show all (live: God rays) */
      const max = t ? (t.max || 3) : (q.max || 1);
      const typed = mine.filter(v => !items.some(it => it.n.toLowerCase() === v.toLowerCase()));
      const own = h("input", { type: "text", maxlength: 120, placeholder: "✏️ Or say it your way", "aria-label": `Your own answer for ${q.label}` });
      const add = () => { const v = sceneClean(own.value); if (v) { own.value = ""; pick(q, v); } };
      own.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); add(); } };
      const last = mine[mine.length - 1];
      return h("div", {}, h("div", { class: "prodcrew" }, h("span", { class: "prodface", "aria-hidden": "true" }, c.icon), h("div", {}, h("div", { class: "note" }, `${c.label} asks · ${q.label}`), h("h4", {}, q.ask))),
        q.hint ? h("div", { class: "note" }, q.hint) : null,
        t ? h("div", { class: "note" }, `🎨 These are your Look's ${t.label} picks — one list, shared.`) : null,
        h("div", { class: "lookchips" }, ...list.map(it => { const on = mine.some(v => v.toLowerCase() === it.n.toLowerCase());
            return h("button", { class: "tchip" + (on ? " on" : ""), type: "button", "aria-pressed": String(on), title: it.p || it.n, onclick: () => pick(q, it.n) }, (on ? "✓ " : "") + it.n); }),
          ...typed.map(v => h("button", { class: "tchip on", type: "button", "aria-pressed": "true", title: "Your own words — tap to take off", onclick: () => pick(q, v) }, "✓ ✏️ " + v)),
          items.length > few ? h("button", { class: "tchip more2", type: "button", onclick: () => { all = !all; paintStep(); } }, all ? "▴ Fewer" : `▾ Show all ${items.length}`) : null,
          h("span", { class: "note looklimit" }, max === 1 ? "Pick 1" : `Up to ${max}`)),
        h("div", { class: "runbar" }, own, h("button", { class: "btn", type: "button", onclick: add }, "➕ Add")),
        last ? sample(q, last) : null);
    }
    function sheet() {
      const line = (label, vals, i) => h("button", { class: "prodline", type: "button", title: "Tap to change", onclick: () => { step = i; all = false; paintStep(); } },
        h("b", {}, label), h("span", {}, vals.length ? vals.join(LOOK_SEP) : "🎲 crew decides"));
      const st = steps(), sv = SCENE.saved || [];
      const savedSel = h("select", { "aria-label": "Saved scenes" }, h("option", { value: "" }, sv.length ? `⭐ Saved scenes (${sv.length})` : "No saved scenes yet"), ...sv.map(s => h("option", { value: s.name }, s.name)));
      const nameIn = h("input", { type: "text", placeholder: "Name this scene", "aria-label": "Name for this scene", maxlength: 40 });
      savedSel.onchange = () => { const s = sv.find(x => x.name === savedSel.value); if (!s) return;
        ans = (s.scene || []).map(x => [...x]); ex = { n: (s.extras || {}).n || 0, descs: [...((s.extras || {}).descs || [])] }; if ((s.look || []).length) lk = [...s.look];
        note.textContent = `⭐ Using “${s.name}”.`; paintStep(); };
      const saveBtn = h("button", { class: "btn", type: "button", onclick: async () => {
        const r = await api("/api/scene/save", { name: nameIn.value, scene: ans, extras: ex, look: lk });
        if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't save."}`; return; }
        SCENE.saved = r.saved; note.textContent = `💾 Saved “${nameIn.value.trim()}”.`; paintStep(); } }, "💾 Save");
      const delBtn = h("button", { class: "btn", type: "button", title: "Delete the saved scene picked on the left", onclick: async () => {
        if (!savedSel.value) { note.textContent = "Pick a saved scene first."; return; }
        const r = await api("/api/scene/delete", { name: savedSel.value }); if (r.ok) { SCENE.saved = r.saved; note.textContent = "🗑 Deleted."; paintStep(); } } }, "🗑");
      const other = ans.filter(a => !SCENE.questions.some(q => q.id === a[0])).map(a => a[1]);
      return h("div", {}, h("h4", {}, "📋 Call sheet"),
        h("div", { class: "prodsheet" }, line("🧑‍🤝‍🧑 Extras", ex.n ? [`${ex.n}`, ...ex.descs.slice(0, ex.n).map(sceneClean).filter(Boolean)] : ["none"], 0),
          ...qs().map(q => line(`${(crew[q.crew] || {}).icon || ""} ${q.label}`, of(q), st.indexOf(q.id))),
          other.length ? h("div", { class: "note" }, `Also kept: ${other.join(LOOK_SEP)}`) : null),
        quick ? h("div", { class: "note" }, "Quick interview — switch to Full for lens, depth of field, composition, weather and more.") : null,
        h("div", { class: "runbar looksaved" }, savedSel, delBtn, nameIn, saveBtn));
    }
    const done = () => {
      ex.descs = ex.descs.slice(0, ex.n).map(sceneClean);
      while (ex.descs.length && !ex.descs[ex.descs.length - 1]) ex.descs.pop();
      const box = ctl.task();
      if (box && !box.value.trim()) {                      /* empty idea box: the Director's answers become his words */
        const lead = ans.filter(a => ["subject", "action", "setting"].includes(a[0]));
        if (lead.length) { box.value = lead.map(a => a[1]).join(", "); if (box.oninput) box.oninput(); ans = ans.filter(a => !lead.includes(a)); }
      }
      cur = { scene: ans, extras: ex }; save(); look.set(lk); paint(); dlg.close();
    };
    function paintStep() {
      const st = steps(); step = Math.max(0, Math.min(st.length - 1, step));
      const id = st[step], q = SCENE.questions.find(x => x.id === id);
      prog.textContent = `${step + 1} of ${st.length}`;
      lookFill(body, id === "cast" ? castStep() : id === "sheet" ? sheet() : qStep(q));
      const go = d => () => { step += d; all = false; note.textContent = ""; paintStep(); };
      lookFill(foot, step > 0 ? h("button", { class: "btn", type: "button", onclick: go(-1) }, "◀ Back") : null,
        q ? h("button", { class: "btn", type: "button", title: "Skip this one — the crew (the writer model) decides", onclick: () => {
          if (q.look) lk = lk.filter(n => !(lix[n.toLowerCase()] && lix[n.toLowerCase()].tab.id === q.look)); else ans = ans.filter(a => a[0] !== q.id);
          go(1)(); } }, "🎲 Crew decides") : null,
        id !== "sheet" ? h("button", { class: "btn pri", type: "button", onclick: go(1) }, "Next ▶") : h("button", { class: "btn pri", type: "submit" }, "✅ Use this scene ⭐"),
        id !== "sheet" ? h("button", { class: "btn", type: "button", title: "Stop here — the crew fills in the rest", onclick: () => { step = st.length - 1; paintStep(); } }, "📋 Call sheet")
          : h("button", { class: "btn", type: "button", onclick: () => { ans = []; ex = { n: 0, descs: [] }; note.textContent = "Cleared — your 🎨 Look is untouched."; paintStep(); } }, "Clear all"));
    }
    const seg = h("div", { class: "seg", role: "group", "aria-label": "Interview length" });
    const paintSeg = () => lookFill(seg, ...[[true, "⚡ Quick ⭐"], [false, "🎬 Full"]].map(([v, label]) => h("button", { type: "button", "aria-pressed": String(quick === v),
      onclick: () => { const id = steps()[step]; quick = v; store.set("prodquick", v); const i = steps().indexOf(id); step = i < 0 ? (id === "sheet" ? steps().length - 1 : 0) : i; paintSeg(); paintStep(); } }, label)));
    dlg.append(h("form", { method: "dialog", onsubmit: e => { e.preventDefault(); done(); } },
      h("div", { class: "lookhead" }, h("h3", {}, "🎬 Cast & crew"), prog, h("button", { class: "btn", type: "button", "aria-label": "Close without changes", onclick: () => dlg.close() }, "✕")),
      seg, body, note, foot));
    dlg.addEventListener("close", () => dlg.remove());
    dlg.addEventListener("click", e => { if (e.target === dlg) dlg.close(); });
    document.body.append(dlg); paintSeg(); paintStep(); dlg.showModal();
  }
  paint();
  return {
    row,
    get: () => ({ scene: cur.scene.map(x => [...x]), extras: { n: cur.extras.n, descs: [...cur.extras.descs] } }),
    show(on) { if (shown !== !!on) { shown = !!on; paint(); } },
    fromText(t) { const x = sceneFromText(t); if (x.scene.length || x.extras.n) { cur = x; save(); paint(); } },
    text(t) {
      if (!shown || !has() || /^(Scene|Extras):/m.test(t)) return t;
      const sc = cur.scene.length ? `\nScene: ${cur.scene.map(([q, v]) => `${q}=${v}`).join(LOOK_SEP)}` : "";
      const xt = cur.extras.n ? `\nExtras: ${[cur.extras.n, ...cur.extras.descs.filter(Boolean)].join(LOOK_SEP)}` : "";
      return `${String(t).replace(/\s+$/, "")}${sc}${xt}`;
    },
  };
}

/* ---------- 🏃 Motion Presets (2026-11-25, Scott: "saved presets of motions, movements and interactions between 2–10
   participants … tap one and it goes into the prompt"). One line under the idea box, like 🎨 Look:
   🏃 Motion: [Bench spot · Mara + Jun ✕] [High five · Mara + Jun ✕] [🏃 Add] [⏱ Timeline] — Add opens the library sheet
   (search, shelves, tiny moving previews), then "Who does this?". The timeline: one row per person, drag a block to move
   it, drag its edge to stretch it, "then" chains it to the one before; the words box underneath says the same thing —
   change either and the other follows. Make: 🖼 one picture per motion ⭐ or 🎬 one video from chained clips. */
const MOT_FEEL = f => f < 0.3 ? "😌 calm" : f > 0.7 ? "💥 explosive" : "🙂 natural";
function motPreview(c, big) {
  if (!c || !c.preview) return h("span", { class: "motprev empty" }, "🏃");
  const src = `/api/motion/file?id=${encodeURIComponent(c.id)}&f=${encodeURIComponent(c.preview)}`;
  if (c.preview.endsWith(".mp4")) {
    const v = h("video", { class: "motprev" + (big ? " big" : ""), src, muted: true, loop: true, playsinline: true, preload: "metadata", "aria-label": `Preview of ${c.name}` });
    v.muted = true;
    const go = () => v.play().catch(() => {}), stop = () => { v.pause(); };
    v.addEventListener("mouseenter", go); v.addEventListener("mouseleave", stop);
    v.addEventListener("click", e => { e.preventDefault(); v.paused ? go() : stop(); });
    if (big) setTimeout(go, 50);
    return v;
  }
  return h("img", { class: "motprev" + (big ? " big" : ""), src, alt: `Preview of ${c.name}`, loading: "lazy" });
}
/* ---------- 🧩 LoRA shelf (mage M5, 2026-11-27): up to 3 LoRAs per project, a strength each; paste a CivitAI / HF link →
   Hermes shows what it is (size, model family, trigger words, licence) → ⬇ downloads only on his tap. One line, like 🏃 Motion. */
function loraPicker(p) {
  let shown = false, view = null;
  const row = h("div", { class: "lookrow lorarow", id: "aglora", role: "group", "aria-label": "LoRAs", hidden: true });
  const note = h("span", { class: "note", role: "status" });
  async function load() { view = await api(`/api/loras?project=${encodeURIComponent(p.id)}`); paint(); }
  async function save(picks) {
    const r = await api("/api/loras/pick", { project: p.id, picks });
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message}`; return false; }
    view = { ...(view || {}), picks: r.picks }; paint(); return true;
  }
  function paint() {
    row.hidden = !shown;
    if (!shown) return;
    const picks = (view && view.picks) || [];
    lookFill(row, h("span", { class: "tlead" }, "🧩 LoRAs:"),
      picks.length ? picks.map(x => h("button", { class: "lchip", type: "button", "aria-label": `Take ${x.name} off`, title: "Take it off",
        onclick: () => save(picks.filter(y => y.name !== x.name)) }, `${x.name.replace(/\.safetensors$/, "")} ${(+x.strength).toFixed(2)}`, h("span", { "aria-hidden": "true" }, " ✕")))
        : [h("span", { class: "note" }, "none")],
      h("button", { class: "btn lookbtn", type: "button", id: "agloraopen", onclick: () => openShelf() }, "🧩 Change"), note);
  }
  function openShelf() {
    const dlg = h("dialog", { class: "lookdlg loradlg", "aria-label": "LoRA shelf", style: "max-width:min(96vw,620px)" });
    const list = h("div", { class: "loralist" }), msg = h("div", { class: "note", role: "status" });
    const link = h("input", { type: "url", placeholder: "Paste a CivitAI or Hugging Face link", "aria-label": "LoRA link", style: "flex:1;min-height:44px" });
    const card = h("div", { class: "loracard" });
    let picks = ((view && view.picks) || []).map(x => ({ ...x }));
    function paintList() {
      const inst = (view && view.installed) || [];
      if (!inst.length) { list.replaceChildren(h("p", { class: "note" }, view && view.ok === false ? `🔌 ${view.message}` : "No LoRAs on gandalf yet — paste a link below.")); return; }
      list.replaceChildren(...inst.map(r => {
        const on = picks.find(x => x.name === r.name);
        const box = h("input", { type: "checkbox", checked: !!on, "aria-label": `Use ${r.title || r.name}` });
        /* per-kind range + start (M5 A/Bs 2026-11-27): detail −3…3 from 1 · painting 0…1.5 from 0.7 · shading/other from 0.8 */
        const lo = r.strength_min ?? 0, hi = r.strength_max ?? 1.5, d0 = r.strength_default ?? 0.8;
        const lab = h("span", { class: "note" }), v0 = on ? +on.strength : d0;
        const rng = h("input", { type: "range", min: String(lo), max: String(hi), step: "0.05", value: String(v0), disabled: !on, "aria-label": `Strength of ${r.name}`,
          title: r.kind === "detail" ? "Below 0 = simpler, above 0 = more detail" : `Starts at ${d0} for a ${r.kind || "style"} LoRA` });
        const say = v => { lab.textContent = `${(+v).toFixed(2)}`; };
        say(v0);
        box.onchange = () => {
          if (box.checked) {
            if (picks.length >= ((view && view.max) || 3)) { box.checked = false; msg.textContent = "🧩 Up to 3 at once — take one off first."; return; }
            picks.push({ name: r.name, strength: +rng.value });
          } else picks = picks.filter(x => x.name !== r.name);
          rng.disabled = !box.checked; msg.textContent = "";
        };
        rng.oninput = () => { say(rng.value); const x = picks.find(y => y.name === r.name); if (x) x.strength = +rng.value; };
        return h("div", { class: "loraitem", style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap;min-height:48px;border-bottom:1px solid var(--line,#444);padding:4px 0" },
          h("label", { style: "display:flex;gap:8px;align-items:center;min-height:44px;flex:1 1 220px" }, box,
            h("span", {}, h("b", {}, r.title || r.name), h("div", { class: "note" },
              `${r.kind ? r.kind + " · " : ""}${r.base} · ${r.mb} MB${r.triggers && r.triggers.length ? " · 🔑 " + r.triggers.slice(0, 3).join(", ") : ""}${r.artist_style ? " · 🎨 artist style — never client work" : r.client_ok ? "" : " · personal use only"}`))),
          h("span", { class: "rngpad", style: "display:flex;gap:6px;align-items:center" }, rng, lab),
          /* 🎨 Scott 2026-11-27: he marks a LoRA that copies an artist's style → Hermes never uses it on client work */
          h("label", { class: "note", style: "display:flex;gap:6px;align-items:center;min-height:44px", title: "Copies an artist's style — never used for client work" },
            h("input", { type: "checkbox", checked: !!r.artist_style, "aria-label": `${r.name} copies an artist's style`,
              onchange: async e => { const x = await api("/api/loras/mark", { project: p.id, name: r.name, artist_style: e.target.checked });
                if (x.ok) { await load(); paintList(); } else { e.target.checked = !e.target.checked; msg.textContent = `${x.icon || "⚠️"} ${x.message}`; } } }), "🎨 artist"));
      }));
    }
    async function lookUp() {
      const url = link.value.trim();
      if (!url) { msg.textContent = "Paste a link first."; return; }
      msg.textContent = "⏳ Asking Hermes what it is…"; card.replaceChildren();
      const r = await api("/api/loras/fetch", { project: p.id, url });
      if (!r.ok) { msg.textContent = `${r.icon || "⚠️"} ${r.message}`; return; }
      const v = r.preview || {}; msg.textContent = "";
      const dl = h("button", { class: "btn pri", type: "button", disabled: !!v.installed }, v.installed ? "✓ Already on gandalf" : `⬇ Download${v.mb ? ` (${v.mb} MB)` : ""}`);
      dl.onclick = () => download(url, dl);
      card.replaceChildren(h("div", { style: "border:1px solid var(--line,#444);border-radius:8px;padding:8px;margin-top:6px" },
        h("b", {}, v.title || v.file), h("div", { class: "note" }, `${v.base_label || v.base || "model family unknown"} · ${v.mb ? v.mb + " MB" : "size unknown"}${v.nsfw ? " · 🔞" : ""}`),
        v.triggers && v.triggers.length ? h("div", { class: "note" }, `🔑 trigger words: ${v.triggers.join(", ")}`) : null,
        h("div", { class: "note" }, `📜 ${v.licence || "licence not stated"} — personal use until you've read it`),
        v.artist_style ? h("div", { class: "note lookwarn" }, "🎨 CivitAI tags it as an artist's style — it will be marked so it never goes into client work") : null,
        h("div", { class: "runbar" }, dl)));
    }
    async function download(url, btn) {
      btn.disabled = true; btn.textContent = "⏳ Downloading…";
      const r = await api("/api/loras/fetch", { project: p.id, url, confirm: true });
      if (!r.ok) { btn.disabled = false; btn.textContent = "⬇ Try again"; msg.textContent = `${r.icon || "⚠️"} ${r.message}`; return; }
      if (!r.key) { await load(); paintList(); btn.textContent = "✓ On gandalf"; return; }
      for (let i = 0; i < 400; i++) {
        await new Promise(res => setTimeout(res, 3000));
        const j = await api(`/api/loras/job?key=${encodeURIComponent(r.key)}`);
        if (j.ok && j.state === "done") { btn.textContent = "✓ Downloaded"; await load(); paintList(); return; }
        if (!j.ok || j.state === "failed") { btn.disabled = false; btn.textContent = "⬇ Try again";
          msg.textContent = `⚠️ ${(j.error && j.error.message) || j.message || "The download stopped."}`; return; }
      }
      msg.textContent = "⏳ Still downloading — it will show here when it's done.";
    }
    const done = h("button", { class: "btn pri", type: "button", onclick: async () => { if (await save(picks)) { dlg.close(); dlg.remove(); } else msg.textContent = note.textContent; } }, "✓ Use these");
    dlg.append(h("h3", {}, "🧩 LoRAs"),
      h("p", { class: "note" }, "Up to 3. They steer local SDXL pictures (Illustrious / Pony / SDXL — the run picks the model they fit). Trigger words go after your words. $0."),
      list, h("h4", {}, "➕ Add one"), h("div", { class: "runbar" }, link, h("button", { class: "btn", type: "button", onclick: lookUp }, "🔎 Look it up")), card, msg,
      h("div", { class: "runbar" }, done, h("button", { class: "btn", type: "button", onclick: () => { dlg.close(); dlg.remove(); } }, "✕ Close")));
    document.body.append(dlg); paintList(); dlg.showModal();
    if (!view || !view.installed) load().then(paintList);
  }
  return { row, show(on) { if (shown !== !!on) { shown = !!on; if (shown && !view) load(); else paint(); } }, refresh: load };
}
function motionPicker(p, ctl) {
  let shown = false, view = null;
  const row = h("div", { class: "lookrow motrow", id: "agmotion", role: "group", "aria-label": "Motion", hidden: true });
  const note = h("span", { class: "note", role: "status" });
  async function load() { const r = await api(`/api/motion/scene?project=${encodeURIComponent(p.id)}`); if (r.ok) view = r; paint(); }
  async function send(body) {
    const r = await api("/api/motion/scene", { project: p.id, ...body });
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Not saved."}`; return null; }
    view = r; paint(); return r;
  }
  function paint() {
    row.hidden = !shown;
    if (!shown) return;
    const v = view || { resolved: [], presets: {}, warn: [] };
    lookFill(row, h("span", { class: "tlead" }, "🏃 Motion:"),
      ...(v.resolved.length ? v.resolved.map(b => { const c = v.presets[b.preset] || {};
        return h("button", { class: "lchip", type: "button", title: `Take ${c.name} off`, "aria-label": `Take ${c.name || "this motion"} off`,
          onclick: () => send({ scene: { ...v.scene, blocks: v.scene.blocks.filter(x => x.id !== b.id) } }) },
          `${c.name || "?"} · ${Object.values(b.who).join(" + ") || "nobody yet"}`, h("span", { "aria-hidden": "true" }, " ✕")); })
        : [h("span", { class: "note" }, "none yet")]),
      h("button", { class: "btn lookbtn", type: "button", id: "agmotionadd", onclick: () => openLibrary() }, "🏃 Add a motion"),
      v.resolved.length ? h("button", { class: "btn lookbtn", type: "button", id: "agmotiontl", onclick: () => openTimeline() }, "⏱ Timeline · make") : null,
      v.warn && v.warn.length ? h("span", { class: "note lookwarn" }, `⚠️ ${v.warn[0][1]} actions at once`) : null, note);
  }
  /* ---- the library sheet */
  async function openLibrary() {
    let shelf = store.get("motshelf", ""), q = "";
    const dlg = h("dialog", { class: "lookdlg motdlg", "aria-label": "Pick a motion" });
    const search = h("input", { type: "search", placeholder: "🔎 Search motions — e.g. spot, dance, hug", "aria-label": "Search motions", maxlength: 40 });
    const shelvesEl = h("div", { class: "looktabs", role: "tablist" }), list = h("div", { class: "motlist" }), msg = h("div", { class: "note", role: "status" });
    async function paintLib() {
      const r = await api(`/api/motions?q=${encodeURIComponent(q)}&shelf=${encodeURIComponent(shelf)}`);
      if (!r.ok) { msg.textContent = "⚠️ Couldn't load the motions."; return; }
      shelvesEl.replaceChildren(h("button", { class: "looktab" + (!shelf ? " on" : ""), type: "button", onclick: () => { shelf = ""; store.set("motshelf", ""); paintLib(); } }, "All"),
        ...r.shelves.map(s => h("button", { class: "looktab" + (s === shelf ? " on" : ""), type: "button", onclick: () => { shelf = s; store.set("motshelf", s); paintLib(); } }, s)));
      list.replaceChildren(...(r.motions.length ? r.motions.map(c => h("div", { class: "motcard" }, motPreview(c),
        h("div", {}, h("b", {}, c.name), h("div", { class: "note" }, `${c.people[0] === c.people[1] ? c.people[0] : c.people.join("–")} people · ${c.seconds} s · 🎥 ${c.camera} · ${c.source === "video" ? "🎞 from a video" : c.source === "result" ? "⭐ from a result" : "✍️ written"}${c.poses ? " · 🦴 poses" : ""}`),
          h("div", { class: "note" }, c.words)),
        h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "button", onclick: () => { dlg.close(); whoDoes(c); } }, "Use ⭐"),
          h("button", { class: "btn", type: "button", "aria-label": `Delete ${c.name}`, title: "Move to the motions trash (kept, not wiped)",
            onclick: async () => { if (!confirm(`Delete “${c.name}”? It moves to the trash folder.`)) return; await api("/api/motion/delete", { id: c.id }); paintLib(); } }, "🗑"))))
        : [h("p", { class: "note" }, "No motions here yet. ⭐ Pull one from a video (open a video in 📚 Library → 🏃 Save its motion, or a 🎞 breakdown scene → 🏃 Use this motion), or ✍️ write one below.")]));
    }
    search.oninput = () => { q = search.value; paintLib(); };
    dlg.append(h("form", { method: "dialog", onsubmit: e => e.preventDefault() },
      h("div", { class: "lookhead" }, h("h3", {}, "🏃 Motions"), h("button", { class: "btn", type: "button", "aria-label": "Close", onclick: () => dlg.close() }, "✕")),
      search, shelvesEl, list, msg,
      h("div", { class: "runbar" }, h("button", { class: "btn", type: "button", onclick: () => { dlg.close(); writeForm(); } }, "✍️ Write a new motion"),
        h("span", { class: "note" }, "⭐ Pull from a video: open the video in 📚 Library → 🏃 Save its motion"))));
    dlg.addEventListener("close", () => dlg.remove());
    document.body.append(dlg); paintLib(); dlg.showModal(); search.blur();
  }
  /* ---- "Who does this?" — one person per role; everyone else is in the background */
  function whoDoes(c) {
    const people = [...new Set([...(view ? view.cast : []), ...(view ? view.scene.people : [])])];
    const dlg = h("dialog", { class: "lookdlg", "aria-label": `Who does ${c.name}?` });
    const msg = h("div", { class: "note", role: "status" });
    const extra = h("input", { type: "text", placeholder: "Add people (comma between names)", "aria-label": "Add people", maxlength: 120 });
    const sels = c.roles.map((r, i) => h("select", { "aria-label": `Who is the ${r.label}?` }, h("option", { value: "" }, "— pick —"),
      ...people.map((n, j) => h("option", { value: n, selected: j === i }, n))));
    const all = () => [...new Set([...people, ...extra.value.split(",").map(s => s.trim()).filter(Boolean)])];
    extra.oninput = () => { const ns = all(); sels.forEach(s => { const keep = s.value;
      s.replaceChildren(h("option", { value: "" }, "— pick —"), ...ns.map(n => h("option", { value: n, selected: n === keep }, n))); }); };
    const add = async () => {
      const who = {}; c.roles.forEach((r, i) => { if (sels[i].value) who[r.key] = sels[i].value; });
      if (Object.keys(who).length < c.roles.filter(r => r.min > 0).length) { msg.textContent = "👥 Pick someone for each part first."; return; }
      if (new Set(Object.values(who)).size < Object.values(who).length) { msg.textContent = "👥 One person can't take two parts in the same motion."; return; }
      await send({ people: all(), add: { preset: c.id, who } }); dlg.close();
    };
    dlg.append(h("form", { method: "dialog", onsubmit: e => { e.preventDefault(); add(); } },
      h("div", { class: "lookhead" }, h("h3", {}, `👥 Who does “${c.name}”?`), h("button", { class: "btn", type: "button", "aria-label": "Close", onclick: () => dlg.close() }, "✕")),
      motPreview(c, true), h("p", { class: "note" }, c.words),
      ...c.roles.map((r, i) => h("label", { class: "motrole" }, h("span", {}, `${r.key} · ${r.label}`), sels[i])),
      people.length ? null : h("p", { class: "note" }, "No cast in this project yet — type names below, or pick a cast in 📚 Library → 🎭 Global cast."), extra,
      h("p", { class: "note" }, "Everyone else in the scene carries on in the background (you can give them an idle motion on the ⏱ Timeline)."), msg,
      h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "submit" }, "✅ Add to the scene ⭐"))));
    dlg.addEventListener("close", () => dlg.remove());
    document.body.append(dlg); dlg.showModal();
  }
  /* ---- ✍️ write a motion (the writer drafts the key moments; a test render is priced first, only if he taps it) */
  function writeForm() {
    const dlg = h("dialog", { class: "lookdlg", "aria-label": "Write a motion" });
    const words = h("textarea", { rows: 3, placeholder: "{A} spots {B} on the bench — use {A}, {B}… for the people", "aria-label": "What happens", maxlength: 400 });
    const name = h("input", { type: "text", placeholder: "Name (e.g. Bench spot)", "aria-label": "Name", maxlength: 40 });
    const roles = h("input", { type: "text", placeholder: "Parts, comma between (e.g. lifter, spotter)", "aria-label": "Parts", maxlength: 200 });
    const feel = h("input", { type: "range", min: 0, max: 100, value: 50, "aria-label": "Feel: calm to explosive" }), feelLab = h("span", { class: "note" }, MOT_FEEL(0.5));
    feel.oninput = () => { feelLab.textContent = MOT_FEEL(feel.value / 100); };
    const msg = h("div", { class: "note", role: "status" });
    dlg.append(h("form", { method: "dialog", onsubmit: e => { e.preventDefault();
        if (!words.value.trim()) { msg.textContent = "✍️ Say what happens first."; return; }
        ctl.start(`🏃 Write a motion: ${name.value || words.value.slice(0, 40)}`, ["image"], false,
          { fill: { mode: "write", words: words.value, name: name.value, roles: roles.value.split(",").map(s => s.trim()).filter(Boolean), feel: feel.value / 100 } });
        dlg.close(); } },
      h("div", { class: "lookhead" }, h("h3", {}, "✍️ Write a motion"), h("button", { class: "btn", type: "button", "aria-label": "Close", onclick: () => dlg.close() }, "✕")),
      name, words, roles, h("label", { class: "motrole" }, h("span", {}, "Feel"), feel, feelLab), msg,
      h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "submit" }, "✍️ Draft the key moments ⭐ ($0–$0.01)"))));
    dlg.addEventListener("close", () => dlg.remove());
    document.body.append(dlg); dlg.showModal();
  }
  /* ---- ⏱ the timeline */
  function openTimeline() {
    const dlg = h("dialog", { class: "lookdlg tldlg", "aria-label": "Motion timeline" });
    const body = h("div", { class: "tl" }), wordsBox = h("textarea", { rows: 3, "aria-label": "The timeline in words", maxlength: 2000 });
    const msg = h("div", { class: "note", role: "status", "aria-live": "polite" });
    const clipsSel = h("select", { "aria-label": "How the clips move" }, h("option", { value: "local" }, "🏠 AI motion on this computer ⭐ ($0, slow)"),
      h("option", { value: "venice" }, "🔓 Venice AI motion (price first)"), h("option", { value: "free" }, "🆓 Pan-and-zoom ($0, no AI motion)"));
    const shapeSel = h("select", { "aria-label": "Shape" }, ...["Tall (phone)", "Wide (screen)", "Square"].map(s => h("option", { value: s }, s)));
    let wordsDirty = false;
    wordsBox.oninput = () => { wordsDirty = true; };
    const useWords = async () => { if (!wordsDirty) return; wordsDirty = false; const r = await send({ words: wordsBox.value }); if (r) { paintTl(); msg.textContent = (r.notes || []).join(" ") || "✅ Blocks updated from your words."; } };
    wordsBox.addEventListener("blur", useWords);
    const setBlock = async (id, patch) => { const sc = { ...view.scene, blocks: view.scene.blocks.map(b => b.id === id ? { ...b, ...patch } : b) }; if (await send({ scene: sc })) paintTl(); };
    function paintTl() {
      const v = view, L = Math.max(4, v.length || 0), pct = t => `${(t / L) * 100}%`;
      const camRow = h("div", { class: "tlrow" }, h("span", { class: "tlname" }, "🎥 Camera"),
        h("div", { class: "tllane" }, ...v.scene.camera.map(c => h("button", { class: "tlblk cam", type: "button", style: `left:${pct(c.start)};width:${pct(c.dur)}`,
          title: `${c.move} — tap to take it off`, onclick: () => send({ scene: { ...v.scene, camera: v.scene.camera.filter(x => x.id !== c.id) } }).then(paintTl) }, c.move))),
        h("select", { "aria-label": "Add a camera move", onchange: e => { if (!e.target.value) return;
          send({ scene: { ...v.scene, camera: [...v.scene.camera, { move: e.target.value, start: 0, dur: L }] } }).then(paintTl); } },
          h("option", { value: "" }, "＋ move"), ...["slow orbit", "low tracking", "slow push-in", "pull-out", "pan left", "pan right", "tracking", "handheld", "tilt up"].map(m => h("option", { value: m }, m))));
      const lanes = v.scene.people.map(n => {
        const lane = h("div", { class: "tllane", "aria-label": `${n}'s row` });
        (v.rows[n] || []).forEach(b => {
          const c = v.presets[b.preset] || {};
          const blk = h("div", { class: "tlblk", style: `left:${pct(b.t0)};width:${pct(b.dur)}`, tabindex: 0, role: "button",
            "aria-label": `${c.name} from ${b.t0} to ${b.t1} seconds — drag to move, drag the right edge to stretch, tap for options` },
            h("span", {}, `${c.name}${b.after ? " ⛓" : b.start != null ? " 📌" : ""}`), h("span", { class: "tlgrip", "aria-hidden": "true" }));
          let sx = 0, sy = 0, mode = "", moved = false;
          blk.addEventListener("pointercancel", () => { mode = ""; blk.style.left = pct(b.t0); blk.style.width = pct(b.dur); });   /* the page took the swipe (scroll) */
          blk.addEventListener("pointerdown", e => { sx = e.clientX; sy = e.clientY; moved = false; mode = e.target.classList.contains("tlgrip") ? "dur" : "move"; blk.setPointerCapture(e.pointerId); });
          blk.addEventListener("pointermove", e => { if (!mode) return; const dx = e.clientX - sx;
            if (!moved && Math.abs(e.clientY - sy) > 10 && Math.abs(dx) < 8) { mode = ""; return; }   /* up/down = not a drag, not a tap */
            if (Math.abs(dx) > 4) moved = true;
            if (!moved) return; const w = lane.getBoundingClientRect().width || 1, dt = dx / w * L;
            if (mode === "move") blk.style.left = pct(Math.max(0, b.t0 + dt)); else blk.style.width = pct(Math.max(0.5, b.dur + dt)); });
          blk.addEventListener("pointerup", e => { const m = mode; mode = ""; if (!m) return; if (!moved) return blockMenu(b, c);
            const w = lane.getBoundingClientRect().width || 1, dt = Math.round((e.clientX - sx) / w * L * 2) / 2;
            if (m === "move") setBlock(b.id, { start: Math.max(0, b.t0 + dt), after: null }); else setBlock(b.id, { dur: Math.max(0.5, b.dur + dt) }); });
          blk.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); blockMenu(b, c); }
            if (e.key === "ArrowRight") setBlock(b.id, { start: b.t0 + 0.5, after: null }); if (e.key === "ArrowLeft") setBlock(b.id, { start: Math.max(0, b.t0 - 0.5), after: null }); });
          lane.append(blk);
        });
        const idle = h("select", { "aria-label": `${n}'s idle motion when not busy`, title: "What they do in the background", onchange: e => send({ scene: { ...v.scene, idle: { ...v.scene.idle, [n]: e.target.value } } }) },
          h("option", { value: "" }, "idle: carry on"));
        api("/api/motions").then(r => { if (r.ok) r.motions.filter(m => m.people[0] === 1).forEach(m => idle.append(h("option", { value: m.id, selected: v.scene.idle[n] === m.id }, `idle: ${m.name}`))); });
        return h("div", { class: "tlrow" }, h("span", { class: "tlname" }, n), lane, idle);
      });
      const ruler = h("div", { class: "tlrow tlruler" }, h("span", { class: "tlname" }, ""), h("div", { class: "tllane" },
        ...Array.from({ length: Math.floor(L) + 1 }, (_, i) => h("span", { class: "tltick", style: `left:${pct(i)}` }, `${i}s`))), h("span", {}));
      const warn = v.warn && v.warn.length ? h("div", { class: "step lookwarn" }, `⚠️ ${v.warn[0][1]} separate actions at ${v.warn[0][0]} s — video models get shaky past about ${v.max_actions}. `,
        h("button", { class: "btn pri", type: "button", onclick: () => send({ split: true }).then(paintTl) }, "✂️ Split into shots ⭐"),
        h("span", { class: "note" }, " (the ~3 limit is a guess until tested)")) : null;
      body.replaceChildren(...[ruler, camRow, ...lanes, warn].filter(Boolean),
        h("div", { class: "note" }, `🖼 ${v.plan.pictures} picture${v.plan.pictures === 1 ? "" : "s"} · 🎬 ${v.plan.clips} clip${v.plan.clips === 1 ? "" : "s"} of ≤ ${v.plan.clip_max_s} s (${v.length} s in all) · ⛓ each clip starts from the last frame of the one before`));
      if (!wordsDirty) wordsBox.value = v.words;
    }
    function blockMenu(b, c) {
      const m = h("dialog", { class: "lookdlg", "aria-label": `${c.name} options` });
      const feel = h("input", { type: "range", min: 0, max: 100, value: Math.round(b.feel * 100), "aria-label": "Feel: calm to explosive" }), fl = h("span", { class: "note" }, MOT_FEEL(b.feel));
      feel.oninput = () => { fl.textContent = MOT_FEEL(feel.value / 100); };
      const mom = h("select", { "aria-label": "Key moment for the picture" }, ...(c.moments || []).map(x => h("option", { value: x.star ? "" : x.name, selected: (b.moment || "") === (x.star ? "" : x.name) }, `${x.star ? "⭐ " : ""}${x.name}${x.pose ? " 🦴" : ""}`)));
      const prev = view.resolved.filter(x => x.id !== b.id && x.t1 <= b.t0 + 0.01);
      const after = h("select", { "aria-label": "Starts after" }, h("option", { value: "" }, "no chain"), ...prev.map(x => h("option", { value: x.id, selected: b.after === x.id }, `then — after ${(view.presets[x.preset] || {}).name} (${Object.values(x.who).join(" + ")})`)));
      const at = h("input", { type: "number", min: 0, step: 0.5, value: b.start != null ? b.start : "", placeholder: "at … s", "aria-label": "Pin at seconds" });
      const dur = h("input", { type: "number", min: 0.5, max: 30, step: 0.5, value: b.dur, "aria-label": "Seconds long" });
      m.append(h("form", { method: "dialog", onsubmit: e => { e.preventDefault();
          setBlock(b.id, { feel: feel.value / 100, moment: mom.value, after: after.value || null, start: at.value === "" ? null : +at.value, dur: +dur.value || b.dur }); m.close(); } },
        h("div", { class: "lookhead" }, h("h3", {}, `🏃 ${c.name}`), h("button", { class: "btn", type: "button", "aria-label": "Close", onclick: () => m.close() }, "✕")),
        h("label", { class: "motrole" }, h("span", {}, "Feel"), feel, fl), h("label", { class: "motrole" }, h("span", {}, "Picture moment"), mom),
        h("label", { class: "motrole" }, h("span", {}, "⛓ Then"), after), h("label", { class: "motrole" }, h("span", {}, "📌 At (s)"), at),
        h("label", { class: "motrole" }, h("span", {}, "Seconds"), dur),
        h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "submit" }, "✅ Done"),
          h("button", { class: "btn", type: "button", onclick: () => { send({ scene: { ...view.scene, blocks: view.scene.blocks.filter(x => x.id !== b.id) } }).then(paintTl); m.close(); } }, "🗑 Take it off"))));
      m.addEventListener("close", () => m.remove()); document.body.append(m); m.showModal();
    }
    const make = kind => { const idea = ctl.idea().trim() || "the scene";
      ctl.start(idea, kind === "video" ? ["video"] : ["image"], false, { motion: { make: kind, clips: clipsSel.value, shape: shapeSel.value }, n: kind === "picture" ? Math.max(1, view.plan.pictures) : 1 });
      dlg.close(); };
    dlg.append(h("form", { method: "dialog", onsubmit: e => e.preventDefault() },
      h("div", { class: "lookhead" }, h("h3", {}, "⏱ Timeline"), h("button", { class: "btn", type: "button", "aria-label": "Close", onclick: () => dlg.close() }, "✕")),
      body, h("label", { class: "note" }, "✍️ In words (e.g. “after the lift, Mara and Jun high five”) — change these or the blocks, the other follows:"), wordsBox,
      h("div", { class: "runbar" }, h("button", { class: "btn", type: "button", onclick: useWords }, "↻ Use these words"), h("button", { class: "btn", type: "button", onclick: () => { dlg.close(); openLibrary(); } }, "🏃 Add a motion")),
      msg, h("div", { class: "runbar" }, shapeSel, clipsSel),
      h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "button", onclick: () => make("picture") }, "🖼 Make pictures ⭐"),
        h("button", { class: "btn", type: "button", onclick: () => make("video") }, "🎬 Make the video"),
        h("span", { class: "note" }, "Venice clips show one price card first; nothing spends without your tap."))));
    dlg.addEventListener("close", () => dlg.remove());
    document.body.append(dlg); paintTl(); dlg.showModal();
  }
  return { row, show(on) { if (shown !== !!on) { shown = !!on; if (shown && !view) load(); else paint(); } }, refresh: load, openLibrary };
}
/* 🏃 the draft card of a pull / write / save-from-result run: name it, pick the ⭐ moment, 💾 Save */
function motionDraftCard(run, onSaved) {
  const d = run.batch && run.batch.draft; if (!d || run.state !== "done") return null;
  const name = h("input", { type: "text", value: d.name || "", placeholder: "Name this motion", "aria-label": "Motion name", maxlength: 40 });
  const words = h("textarea", { rows: 2, "aria-label": "Motion words", maxlength: 400 }); words.value = d.words || "";
  const shelf = h("select", { "aria-label": "Shelf" }, ...["sports", "lifting", "track", "dance", "everyday", "fight", "play", "romance", "work", "travel", "other"].map(s => h("option", { value: s, selected: (d.shelves || [])[0] === s }, s)));
  let star = Math.max(0, (d.moments || []).findIndex(m => m.star));
  const moms = h("div", { class: "runbar" }), msg = h("div", { class: "note", role: "status" });
  const paintM = () => moms.replaceChildren(...(d.moments || []).map((m, i) => h("button", { class: "tchip" + (i === star ? " on" : ""), type: "button", "aria-pressed": String(i === star),
    title: "The ⭐ moment is the default picture", onclick: () => { star = i; paintM(); } }, `${i === star ? "⭐ " : ""}${m.name}${m.pose ? " 🦴" : ""}`)));
  paintM();
  const pl = run.batch.pull || {};
  return h("div", { class: "step motdraft" }, h("b", {}, "🏃 New motion — check it, name it, save it"),
    pl.poses === false ? h("div", { class: "note lookwarn" }, `🦴 No poses: ${pl.poses_note || "the pose tools didn't answer"}. Saved as words; pictures follow the words only.`) : null,
    name, words, h("div", { class: "note" }, "Key moments (tap the ⭐ default):"), moms, h("label", { class: "motrole" }, h("span", {}, "Shelf"), shelf), msg,
    h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "button", onclick: async () => {
      const r = await api("/api/motion/save", { run: run.id, name: name.value, words: words.value, star, shelves: [shelf.value] });
      msg.textContent = r.ok ? `💾 Saved “${r.motion.name}” — it's in 🏃 Add a motion.` : `${r.icon || "⚠️"} ${r.message}`;
      if (r.ok && onSaved) onSaved(r.motion); } }, "💾 Save ⭐")));
}
/* 🏃 ⭐ pull a motion from a video: pick the time range (one movement, ≤ 30 s); Hermes finds poses + camera ($0, gandalf) */
function motionPullForm(path, hooks, dflt) {
  const dlg = h("dialog", { class: "lookdlg", "aria-label": "Pull a motion from this video" });
  const a = h("input", { type: "number", min: 0, step: 0.1, value: (dflt && dflt.start) || 0, "aria-label": "From (seconds)" });
  const b = h("input", { type: "number", min: 0.5, step: 0.1, value: (dflt && dflt.end) || 5, "aria-label": "To (seconds)" });
  const n = h("select", { "aria-label": "Key moments" }, ...[2, 3, 4, 5, 6].map(x => h("option", { value: x, selected: x === 4 }, `${x} key moments${x === 4 ? " ⭐" : ""}`)));
  const vid = h("video", { class: "motprev big", src: dflt && dflt.url ? dflt.url : "", controls: true, muted: true, playsinline: true, hidden: !(dflt && dflt.url) });
  const msg = h("div", { class: "note", role: "status" });
  const setA = h("button", { class: "btn", type: "button", onclick: () => { a.value = vid.currentTime.toFixed(1); } }, "⏮ From here");
  const setB = h("button", { class: "btn", type: "button", onclick: () => { b.value = vid.currentTime.toFixed(1); } }, "⏭ To here");
  dlg.append(h("form", { method: "dialog", onsubmit: e => { e.preventDefault();
      const s = +a.value, t = +b.value;
      if (!(t > s)) { msg.textContent = "⏱ “To” must be after “From”."; return; }
      if (t - s > 30) { msg.textContent = "⏱ Pick up to 30 seconds — one movement, not the whole video."; return; }
      hooks.motionFill({ mode: "pull", path, start: s, end: t, moments: +n.value }); dlg.close(); } },
    h("div", { class: "lookhead" }, h("h3", {}, "🏃 Pull a motion from this video"), h("button", { class: "btn", type: "button", "aria-label": "Close", onclick: () => dlg.close() }, "✕")),
    vid, dflt && dflt.url ? h("div", { class: "runbar" }, setA, setB) : null,
    h("label", { class: "motrole" }, h("span", {}, "From (s)"), a), h("label", { class: "motrole" }, h("span", {}, "To (s)"), b), n,
    h("p", { class: "note" }, "Hermes grabs the key moments, the poses (🦴) and the camera move on this computer — $0, nothing leaves it. Then the uncensored writer words it and you name it."), msg,
    h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "submit" }, "🏃 Pull the motion ⭐ ($0)"))));
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg); dlg.showModal();
}

/* ⭐ Rate it · ✅ Accept · 🔁 Did the change work? · 🗂 source pool (Scott 2026-11-25, picks Q1-1 · Q2 pool · Q3-1).
   Same row on the 👀 Stage and in 📚 Library; 48 px stars for thumbs, keys 1–5 work on a focused star row. */
const RATE = {}, rateBus = new EventTarget();
let chgHint = null;                                 /* 📚 Library ✏️ Change passes the file it starts from */
async function rateLoad(pid, force) {
  if (!force && RATE[pid] && Date.now() - RATE[pid].t < 4000) return RATE[pid];
  const r = await api(`/api/rate?project=${encodeURIComponent(pid)}`);
  RATE[pid] = r.ok ? { ...r, t: Date.now() } : { files: {}, pool: [], changes: [], tally: { better: 0, same: 0, worse: 0 }, reasons: {}, roles: {}, t: Date.now() };
  return RATE[pid];
}
const rateNotify = pid => { if (RATE[pid]) RATE[pid].t = 0; rateBus.dispatchEvent(new CustomEvent("change", { detail: pid })); };
const baseWords = t => String(t || "").split("\nChange:")[0].trim();
const RATE_TIP = ["", "1 ★ — missed", "2 ★ — weak", "3 ★ — okay", "4 ★ — good", "5 ★ — love it"];
function rateRow(pid, it, start) {
  /* it: {path, kind pic|vid|doc|page, run, task, sources} · start(task, ids) begins a new run (keeps nothing cleared) */
  const box = h("div", { class: "raterow", "data-path": it.path });
  const note = h("span", { class: "note", role: "status" });
  let row = {}, words = it.task || "";
  async function wordsFor() {
    if (words || row.task) return baseWords(words || row.task);
    const s = await api(`/api/shelf/source?project=${encodeURIComponent(pid)}&path=${encodeURIComponent(it.path)}`);
    words = s.ok && s.task ? s.task : ""; return baseWords(words);
  }
  async function send(stars, reasons) {
    const r = await api("/api/rate", { project: pid, path: it.path, stars, reasons, run: it.run || "", task: it.task || "", sources: it.sources || [] });
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't save the rating."}`; return; }
    row = r.row; note.textContent = stars ? `⭐ Saved — ${RATE_TIP[stars]}${(it.sources || []).length ? " · counted for its sources" : ""}` : "Rating cleared."; paint(); rateNotify(pid);
  }
  async function accept() {
    note.textContent = "⏳ Accepting…";
    const r = await api("/api/shelf/accept", { project: pid, path: it.path, run: it.run || "", task: it.task || "", sources: it.sources || [] });
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't accept it."}`; return; }
    row = r.row; note.textContent = r.source ? "✅ Accepted — it is now your 🖼 Start from. Your words and choices are still in 🤖 Make." : `✅ Accepted${r.item ? ` as #${r.item.n}` : ""} — your words and choices are still in 🤖 Make.${r.note ? " " + r.note : ""}`;
    rateNotify(pid); await rateLoad(pid, true); paint();
  }
  async function useAsSource(then) {
    const r = await api("/api/refs/pin", { project: pid, path: it.path, role: "start" });
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't make it a source."}`; return false; }
    note.textContent = "📥 It's your 🖼 Start from now."; rateNotify(pid); await rateLoad(pid, true); if (!then) paint(); return true;
  }
  function paint() {
    const st = +row.stars || 0, pool = (RATE[pid] || {}).pool || [], isStart = pool.some(x => x.path === it.path && x.on && x.role === "start");
    const stars = h("span", { class: "stars", role: "group", "aria-label": "Rate it, 1 to 5 stars", tabindex: "0",
      onkeydown: e => { if (/^[0-5]$/.test(e.key)) { e.preventDefault(); send(+e.key, row.reasons || []); } } },
      ...[1, 2, 3, 4, 5].map(n => h("button", { class: "star" + (n <= st ? " on" : ""), type: "button", "aria-label": RATE_TIP[n], "aria-pressed": String(n === st), title: RATE_TIP[n] + (n === st ? " (tap again to clear)" : ""),
        onclick: () => send(n === st ? 0 : n, row.reasons || []) }, n <= st ? "★" : "☆")));
    const reasons = st ? h("div", { class: "rreasons", role: "group", "aria-label": "Why? (optional)" }, h("span", { class: "note" }, "Why? (optional)"),
      ...Object.entries((RATE[pid] || {}).reasons || {}).map(([k, v]) => { const on = (row.reasons || []).includes(k);
        return h("button", { class: "tchip" + (on ? " on" : ""), type: "button", "aria-pressed": String(on),
          onclick: () => send(st, on ? row.reasons.filter(x => x !== k) : (row.reasons || []).concat(k)) }, v); })) : null;
    const acc = row.accepted ? h("span", { class: "accepted", title: "Accepted — a winner. Nothing was cleared." }, "✅ Accepted")
      : h("button", { class: "btn pri", type: "button", ...(it.kind === "pic" || it.kind === "vid" ? { "data-hlb-act": "✅ Accept" } : {}),   /* approve in the viewer (2026-12-09) */
          title: "Save it as a winner. Your prompt, chips and sources stay on screen so you can build on it.", onclick: accept }, "✅ Accept");
    const build = [];
    if (start) {
      if (it.kind === "pic") {
        build.push(isStart ? h("span", { class: "note" }, "🖼 Your Start from ✓")
          : h("button", { class: "btn", type: "button", title: "The next 🖼 picture starts from this one", onclick: () => useAsSource() }, "📥 Use as source"));
        build.push(h("button", { class: "btn", type: "button", title: "Same words, this picture as the 🖼 Start from — a new take", onclick: async () => {
          const w = await wordsFor(); if (!isStart && !(await useAsSource(true))) return; start(w || "More like this picture", ["image"]); } }, "🖼 More like this"));
        build.push(h("button", { class: "btn", type: "button", title: "A video that starts from this picture", onclick: async () => {
          const w = await wordsFor(); if (!isStart && !(await useAsSource(true))) return; start(`${w ? w.split("\n")[0] + "\n" : ""}Bring this picture to life`, ["video"]); } }, "🎬 Video from it"));
      } else if (it.kind === "vid") {
        build.push(h("button", { class: "btn", type: "button", title: "Same words, a new take", onclick: async () => { const w = await wordsFor();
          if (!w) { note.textContent = "❓ The Lab no longer has the words this was made from."; return; } start(w, ["video"]); } }, "🔁 More like this"));
      }
    }
    box.replaceChildren(...[h("div", { class: "rtop" }, stars, acc, ...(row.accepted || it.kind === "pic" ? build : [])), reasons, note].filter(Boolean));
  }
  rateLoad(pid).then(d => { row = d.files[it.path] || {}; paint(); });
  return box;
}
/* 🧭 Lab capture C4 (2026-11-25): saved shot plans that run on the test surfaces through Hermes — 🖼 Refresh my portfolio
   shots (never publishes: ✋ Use this copies one into the portfolio inbox) · 🎬 Demo clip of a build (app or page). */
function recipesBox() {
  const box = h("div", { class: "captools" }), thumb = x => `/api/capture/thumb?path=${encodeURIComponent(x)}`;
  let data = null, demoApp = "", running = "", msg = "";
  async function load() { box.replaceChildren(h("div", { class: "note" }, "🧭 Asking Hermes what the recipes would take…"));
    data = await api("/api/capture/recipes"); paint(); }
  function list(title, rows, why) {
    return rows && rows.length ? h("details", {}, h("summary", {}, `${title} (${rows.length})`),
      h("ul", {}, ...rows.map(r => h("li", {}, `${r.id} ${r.title}${why ? " — " + why : ""}`)))) : null;
  }
  function paint() {
    if (!data || !data.ok) { box.replaceChildren(h("div", { class: "note" }, `⚠️ ${(data && data.message) || "Hermes didn't answer."}${data && data.fix ? " 👉 " + data.fix : ""}`),
      h("button", { class: "btn", type: "button", onclick: load }, "🔄 Try again")); return; }
    const pf = data.portfolio || { run: [], desktop: [], unknown: [] }, apps = data.apps || [];
    box.replaceChildren(
      h("section", { class: "verdict" }, h("h3", {}, "🖼 Refresh my portfolio shots"),
        h("p", { class: "note" }, `${pf.run.length} shot${pf.run.length === 1 ? "" : "s"} the test surfaces can take now · nothing is published — you pick which go to the portfolio inbox.`),
        list("✋ Need your desktop (not automatic)", pf.desktop, "take these in HIL"),
        list("📍 Hermes doesn't know where these are", pf.unknown, "name the app or page in ~/hermes-data/captures/recipes.json"),
        h("div", { class: "runbar" }, h("button", { class: "btn pri yours", type: "button", disabled: !!running || !pf.run.length, onclick: () => go("portfolio", {}) },
          running === "portfolio" ? "🧭 Capturing…" : `▶ Take ${pf.run.length} shot${pf.run.length === 1 ? "" : "s"} ⭐`))),
      h("section", { class: "verdict" }, h("h3", {}, "🎬 Demo clip of a build"),
        h("p", { class: "note" }, "Opens the app on the test phone, records ~10 s, frames it 9:16. Night Shift does this by itself after a green build."),
        apps.length ? h("div", { class: "opts" }, ...apps.slice(0, 12).map(a => h("button", { class: "opt", type: "button", "aria-pressed": demoApp === a ? "true" : "false",
          onclick: () => { demoApp = a; paint(); } }, `📱 ${a.split(".").length > 3 ? a.split(".").slice(-2).join(" ") : a.split(".").pop()}`))) : h("div", { class: "note" }, `📱 ${data.apps_note || "No apps found on the test phone."}`),
        h("div", { class: "runbar" }, h("button", { class: "btn pri", type: "button", disabled: !!running || !demoApp, onclick: () => go("demo", { app: demoApp, title: demoApp.split(".").pop() }) },
          running === "demo" ? "🎬 Recording…" : "▶ Make the demo clip"))),
      ...(msg ? [h("div", { class: "note", role: "status" }, msg)] : []), out);   /* a bare null here printed the word "null" */
  }
  const out = h("div", { class: "captools" });
  async function go(rid, extra) {
    running = rid; msg = "🧭 Running on gandalf's test surfaces ($0)…"; out.replaceChildren(); paint();
    const s = await api("/api/capture/recipe", { recipe: rid, ...extra });
    if (!s.ok) { running = ""; msg = `⚠️ ${s.message}${s.fix ? " 👉 " + s.fix : ""}`; paint(); return; }
    let j = {}; for (let i = 0; i < 600; i++) { await new Promise(r => setTimeout(r, 2000));
      j = await api(`/api/capture/job?key=${encodeURIComponent(s.key)}`);
      if (!j.ok || j.state !== "running") break;
      msg = `🧭 ${(j.detail && j.detail.phase) || "working"} — ${(j.detail && j.detail.elapsed) || 0} s`; paint(); }
    running = "";
    if (!j.ok || j.state !== "done") { msg = `⚠️ ${(j.error && j.error.message) || j.message || "The recipe didn't finish."}${j.error && j.error.fix ? " 👉 " + j.error.fix : ""}`; paint(); return; }
    msg = ""; paint(); result(j.result || {});
  }
  function result(r) {
    if (r.recipe === "demo") { const p = (r.polished && r.polished.path) || (r.clip && r.clip.path) || "";
      out.replaceChildren(h("section", { class: "verdict" }, h("h3", {}, "🎬 Demo clip"), p ? h("img", { src: thumb(p), alt: "Demo clip poster" }) : null,
        h("div", { class: "note" }, p ? `Saved: ${p.split("/").pop()} · in Hermes's Media library` : "No clip came out."),
        r.polish_error ? h("div", { class: "note" }, `⚠️ ${r.polish_error}`) : null)); return; }
    const used = {};
    out.replaceChildren(h("section", { class: "verdict" }, h("h3", {}, `🖼 ${(r.captured || []).length} new portfolio shot${(r.captured || []).length === 1 ? "" : "s"}`),
      h("div", { class: "pics" }, ...(r.captured || []).map(c => h("figure", {}, h("a", { href: thumb(c.path), target: "_blank", rel: "noopener" }, h("img", { src: thumb(c.path), alt: `${c.id} ${c.title}`, loading: "lazy" })),
        h("figcaption", {}, `${c.id} ${c.title}${c.kind === "clip" ? " · 🎥 clip" : ""}`),
        h("button", { class: "btn", type: "button", "data-hlb-act": "✋ Use this", onclick: async e => { const b = e.target; b.disabled = true;
          const u = await api("/api/capture/use", { path: c.path, shot: c.id });
          b.textContent = u.ok ? "✅ In the portfolio inbox" : `⚠️ ${u.message || "Couldn't copy it"}`; used[c.id] = u.ok; } }, "✋ Use this")))),
      ...(r.failed || []).map(f => h("div", { class: "note" }, `⚠️ ${f.id} ${f.title}: ${f.error}${f.fix ? " 👉 " + f.fix : ""}`)),
      h("div", { class: "note" }, "Nothing is published. Shots you ✋ Use go to the portfolio inbox; Website Studio swaps them in only after your OK.")));
  }
  load();
  return box;
}
/* ✨ Lab capture C3.3 (2026-11-25): one tap from a 🎥 capture to Hermes Quick Cut, or ✨ Polish here
   (shape · tap zoom · tap rings · caption line) → ↔️ Before | After → ✋ Keep / ✕ Not this. The original is never changed. */
function captureTools(pid, it) {
  if (!it || !it.hermes) return null;
  const clip = /\.mp4$/i.test(it.path), lib = String(it.library || "");
  const hq = (homeUrl() || reachable("http://127.0.0.1:8780/")).replace(/\/+$/, "");
  const qc = clip && lib.startsWith("media: ") ? `${hq}/quickcut?src=${encodeURIComponent("media:" + lib.slice(7))}&return=${encodeURIComponent(location.href)}` : "";
  const st = { frame: "9:16", zoom: clip, rings: clip, title: "" }, box = h("div", { class: "captools" });
  let open = false, busy = false, msg = "";
  const opt = (lbl, on, fn) => h("button", { class: "opt", type: "button", "aria-pressed": on ? "true" : "false", onclick: fn }, lbl);
  const FR = [["📱 9:16 ⭐", "9:16"], ["⬛ 1:1", "1:1"], ["🖼 4:5", "4:5"], ["🖥 16:9", "16:9"], ["◻ As it is", "none"]];
  function tools() {
    box.replaceChildren(
      h("div", { class: "runbar" }, qc ? h("a", { class: "btn", href: qc, target: "_blank", rel: "noopener" }, "✂️ Open in Quick Cut") : null,
        h("button", { class: "btn" + (open ? "" : " yours"), type: "button", "aria-expanded": open ? "true" : "false",
          onclick: () => { open = !open; tools(); } }, "✨ Polish")),
      open ? h("div", { class: "captools" },
        h("div", { class: "note" }, "📐 Shape"), h("div", { class: "opts" }, ...FR.map(([l, v]) => opt(l, st.frame === v, () => { st.frame = v; tools(); }))),
        clip ? h("div", { class: "opts" }, opt("🔍 Zoom on taps", st.zoom, () => { st.zoom = !st.zoom; tools(); }),
          opt("⭕ Tap rings", st.rings, () => { st.rings = !st.rings; tools(); })) : null,
        h("input", { type: "text", maxlength: 60, placeholder: "💬 One caption line (optional)", value: st.title, oninput: e => { st.title = e.target.value; } }),
        h("div", { class: "runbar" }, h("button", { class: "btn pri yours", type: "button", disabled: busy, onclick: go }, busy ? "✨ Polishing…" : "▶ Polish ⭐")),
        msg ? h("div", { class: "note", role: "status" }, msg) : null) : null);
  }
  async function go() {
    busy = true; msg = "✨ Polishing on gandalf ($0) — the original stays as it is…"; tools();
    const r = await api("/api/capture/polish", { project: pid, path: it.path, hermes: it.hermes, ...st });
    busy = false;
    if (!r.ok) { msg = `⚠️ ${r.message || "The polish didn't work."}${r.fix ? " 👉 " + r.fix : ""}`; tools(); return; }
    msg = ""; result(r.item);
  }
  function result(n) {
    const u = x => `/preview/${pid}/${encodeURI(x)}`;
    box.replaceChildren(h("section", { class: "verdict ba", "aria-label": "Before and after" }, h("h3", {}, "↔️ Before | After"),
      n.before_after ? h("a", { href: u(n.before_after), target: "_blank", rel: "noopener", title: "Open full size" },
        h("img", { src: u(n.before_after), alt: "The capture before and after the polish — tap for full size" })) : null,
      clip ? h("video", { src: u(n.path), controls: true, playsinline: true, preload: "metadata" }) : (n.before_after ? null : h("img", { src: u(n.path), alt: "The polished picture" })),
      ...(n.notes || []).map(t => h("div", { class: "note" }, t)),
      h("div", { class: "runbar vbtns" },
        h("button", { class: "btn pri yours", type: "button", onclick: () => { box.replaceChildren(h("div", { class: "note", role: "status" },
          `✋ Kept — ${n.path} · also in Hermes's library (✂️ edited by the Lab)`), h("a", { class: "btn", href: u(n.path), download: n.path.split("/").pop() }, "⬇ Download")); } }, "✋ Keep"),
        h("button", { class: "btn", type: "button", onclick: async () => { await api("/api/capture/drop", { project: pid, path: n.path }); open = true; tools(); } }, "✕ Not this"))));
  }
  tools();
  return box;
}
function runFiles(run) {
  if (!run) return [];
  const pics = run.pictures || [], vids = run.videos || [];
  if (pics.length) return [pics[pics.length - 1].path];
  if (vids.length) return [vids[vids.length - 1].path];
  return (run.made || []).map(m => m.path).filter(Boolean).slice(0, 3);
}
function changeWords(task) {
  const t = String(task || ""), m = t.match(/\nChange: ([^\n]+)/) || t.match(/^Change (?:what you just made[^:]*|[^\n:]+): ([^\n]+)/);
  return m ? m[1].trim() : "";
}
function verdictBox(pid, run) {
  const pend = store.get("chg." + run.id, null);
  if (!pend || run.state === "running" || run.state === "asking") return null;
  const after = runFiles(run), kindOf = x => LIB_KIND(x);
  const box = h("section", { class: "verdict", "aria-label": "Did the change work?" });
  const fig = (x, cap) => { const k = kindOf(x), u = `/preview/${pid}/${encodeURI(x)}`;
    return h("figure", {}, h("figcaption", {}, cap), k === "pic" ? h("img", { src: u, alt: cap, loading: "lazy" })
      : k === "vid" ? h("video", { src: u, controls: true, playsinline: true, preload: "metadata" }) : h("div", { class: "note" }, `📄 ${x}`)); };
  function paint() {
    const t = (RATE[pid] || {}).tally || { better: 0, same: 0, worse: 0 }, n = t.better + t.same + t.worse;
    const line = n ? `Changes that worked here: ${t.better}/${n}` : "";
    if (pend.verdict) { box.replaceChildren(h("div", { class: "note" }, `🔁 You said: ${({ better: "👍 Better", same: "😐 Same", worse: "👎 Worse" })[pend.verdict]}${line ? " · " + line : ""}`,
      h("button", { class: "btn", type: "button", onclick: () => { pend.verdict = ""; store.set("chg." + run.id, pend); paint(); } }, "Change my answer"))); return; }
    const vote = v => async () => {
      const r = await api("/api/rate/change", { project: pid, run: run.id, parent: pend.parent || "", change: pend.change || changeWords(run.task),
        before: pend.before || [], after, verdict: v, kind: after[0] ? kindOf(after[0]) : "" });
      if (!r.ok) return;
      pend.verdict = v; store.set("chg." + run.id, pend); if (RATE[pid]) RATE[pid].tally = r.tally; paint(); rateNotify(pid);
    };
    box.replaceChildren(h("h3", {}, "🔁 Did the change work?"), h("p", { class: "note" }, `“${pend.change || changeWords(run.task)}”`),
      h("div", { class: "ba2" }, ...(pend.before || []).slice(0, 1).map(x => fig(x, "⬅️ Before")), ...after.slice(0, 1).map(x => fig(x, "➡️ After"))),
      h("div", { class: "runbar vbtns" }, h("button", { class: "btn pri", type: "button", onclick: vote("better") }, "👍 Better"),
        h("button", { class: "btn", type: "button", onclick: vote("same") }, "😐 Same"), h("button", { class: "btn", type: "button", onclick: vote("worse") }, "👎 Worse")),
      line ? h("div", { class: "note" }, line) : "");
  }
  rateLoad(pid).then(paint);
  return box;
}

/* 📥 Source (Scott 2026-11-25: "my source button … upload my own image to work on"): pick a picture from this computer →
   shrunk to ≤ 2048 px here → <project>/sources/ → 📌 pinned, so the next 🖼 picture starts from it (same cast strip as 📚 Library). */
function sourcePicker(p, onAdd) {
  const file = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp", hidden: true });
  const note = h("span", { class: "note", role: "status" });
  const strip = h("div", { class: "srcstrip", id: "agsrc", hidden: true });
  const btn = h("button", { class: "btn", type: "button", id: "agsrcbtn", onclick: () => file.click(),
    title: "Pick a picture — or drop pictures and files (PDF, docs, text, sheets) here for this project" }, "📥 Source");
  /* 📂 A5 drag-in file grants (MASTER P7 M5): drop on 📥 Source — a picture becomes a source as before; any other file is
     copied into this project's sources/files/, so the Lab reads it here only (one-off, logged). */
  const takeDrop = async fl => {
    for (const f of fl) {
      if (/^image\/(png|jpeg|webp)$/.test(f.type)) { const dt = new DataTransfer(); dt.items.add(f); file.files = dt.files; await file.onchange(); continue; }
      note.textContent = `📄 Adding ${f.name}…`;
      const data = await new Promise((ok, bad) => { const rd = new FileReader(); rd.onload = () => ok(rd.result); rd.onerror = bad; rd.readAsDataURL(f); }).catch(() => "");
      let x; try { x = await api("/api/refs/file", { project: p.id, name: f.name, data }); } catch (e) { x = { status: 0 }; }
      note.textContent = x.ok ? `📄 ${x.name} is in this project (sources/files/) — the Lab can read it here.`
        : x.status === 404 || x.status === 0 ? "🔄 The Lab needs a restart to take files — then drop it again." : `${x.icon || "⚠️"} ${x.message || "Couldn't add it."}`;
    }
  };
  btn.addEventListener("dragover", e => { e.preventDefault(); btn.classList.add("drop"); });
  btn.addEventListener("dragleave", () => btn.classList.remove("drop"));
  btn.addEventListener("drop", e => { e.preventDefault(); btn.classList.remove("drop"); takeDrop([...(e.dataTransfer && e.dataTransfer.files || [])]); });
  let refs = [], pool = [];
  const pic = r => `/preview/${p.id}/${encodeURI(r)}`;
  const ROLE_OPTS = [["start", "🖼 Start from"], ["who", "👤 Who"], ["style", "🎨 Style"], ["scene", "🧱 Scene"], ["auto", "❔ Lab decides"], ["pose", "🦴 Pose"]];
  /* 🕶 battery 2026-11-26 (Scott pick 1): a hat / sunglasses / thing in the hand in a 👤 Who photo rides into the picture */
  let propTimer = 0, propTries = 0;
  function propNote(x) {
    if (x.role !== "who") return null;
    if (x.props && x.props.length) return h("span", { class: "note propwarn", role: "note", style: "display:block;color:var(--warn);font-weight:600",
      title: "Things in this photo tend to show up in every picture made from it" }, `⚠️ ${x.props.join(", ")} in this photo may show up — say what to wear, or use a photo without it`);
    if (!x.props_checked && x.props_error) return h("span", { class: "note propfail", style: "display:block" }, `👁 couldn't check this photo yet (${x.props_error.slice(0, 80)}) — it tries again on the next picture`);
    if (!x.props_checked && propTries < 8) { if (!propTimer) propTimer = setTimeout(() => { propTimer = 0; propTries++; load(); }, 25000);
      return h("span", { class: "note", style: "display:block" }, "👁 checking for hats and sunglasses… ($0 — waits if gandalf's card is busy)"); }
    if (!x.props_checked) return h("span", { class: "note propfail", style: "display:block" }, "👁 no answer yet — it checks again on the next picture");
    return null;
  }
  function card(x, on) {
    const sel = h("select", { "aria-label": `Job of ${x.path.split("/").pop()}`, title: "What this picture does for the next one — the Lab guessed ❔ ones; change it any time",
      onchange: async () => { const r = await api("/api/refs/role", { project: p.id, path: x.path, role: sel.value }); if (r.ok) { rateNotify(p.id); load(); } } },
      ...ROLE_OPTS.map(([v, n]) => h("option", { value: v, selected: x.role === v }, n)));
    const rec = x.n ? ` · ${x.avg}★ ×${x.n}` : "";
    let strong = null;                                     /* 🎨 Style: how strongly its look is applied (local SDXL) */
    /* 🦴 mage M4 live 2026-11-27: the same slider for a 🦴 Pose source — arms followed at 0.85, the stride didn't */
    const SL = x.role === "style" ? { lo: 0.2, hi: 1.2, d: 0.8, icon: "🎨", aria: "Style strength",
        word: v => v <= 0.4 ? "subtle" : v <= 0.7 ? "light" : v <= 0.95 ? "medium" : "strong",
        title: "How strongly this picture's look is applied — subtle keeps your Look (e.g. Photo), strong paints everything in its style" }
      : x.role === "pose" ? { lo: 0.4, hi: 1.5, d: 1.2, icon: "🦴", aria: "Pose strength",
        word: v => v <= 0.6 ? "loose" : v <= 1.0 ? "guided" : v <= 1.3 ? "strict" : "very strict",
        title: "How closely new pictures follow this pose — strict copies the legs and stride too; loose keeps only the rough shape" } : null;
    if (SL) {
      const lab = h("span", { class: "note" }), v0 = +x.strength || SL.d, word = SL.word;
      const rng = h("input", { type: "range", min: String(SL.lo), max: String(SL.hi), step: "0.05", value: String(v0), "aria-label": `${SL.aria} of ${x.path.split("/").pop()}`,
        title: SL.title });
      const say = v => { lab.textContent = `${SL.icon} ${(+v).toFixed(2)} · ${word(+v)}`; };
      say(v0);
      const save = async () => { const r = await api("/api/refs/strength", { project: p.id, path: x.path, strength: +rng.value });
        if (r.ok) { say(r.strength); rateNotify(p.id); } else note.textContent = `${r.icon || "⚠️"} ${r.message}`; };
      rng.oninput = () => say(rng.value);
      rng.onchange = save;                                 /* keyboard: ← → still work on the focused slider */
      /* 👆 Argus 2026-11-25: on a phone a vertical swipe that started on the slider jumped it (0.4 → 0.7) and barely
         scrolled. The finger now only moves it after a clear sideways drag; a tap or an up/down swipe leaves it alone. */
      const pad = h("div", { class: "rngpad" }, rng);
      let st = null;
      const valAt = cx => { const b = rng.getBoundingClientRect(), f = Math.max(0, Math.min(1, (cx - b.left) / b.width));
        return Math.round((SL.lo + f * (SL.hi - SL.lo)) * 20) / 20; };
      pad.addEventListener("pointerdown", e => { st = { x: e.clientX, y: e.clientY, on: false, id: e.pointerId }; });
      pad.addEventListener("pointermove", e => { if (!st || e.pointerId !== st.id) return;
        const dx = e.clientX - st.x, dy = e.clientY - st.y;
        if (!st.on) { if (Math.abs(dy) > 8 && Math.abs(dy) > Math.abs(dx)) { st = null; return; }
          if (Math.abs(dx) < 8) return; st.on = true; try { pad.setPointerCapture(e.pointerId); } catch (_) {} }
        rng.value = String(valAt(e.clientX)); say(rng.value); e.preventDefault(); });
      const end = () => { if (st && st.on) save(); st = null; };
      pad.addEventListener("pointerup", end); pad.addEventListener("pointercancel", () => { st = null; });
      strong = h("label", { class: "srcstrength" }, lab, pad);
    }
    return h("span", { class: "srccard" + (on ? "" : " off") }, h("img", { src: pic(x.path), alt: x.path.split("/").pop(), loading: "lazy" }),
      h("span", { class: "srcmeta" }, sel, h("span", { class: "note" }, `${x.from === "accept" ? "✅ accepted" : x.from === "upload" ? "📥 yours" : "📌"}${rec}${x.why ? " · " + x.why : ""}`), strong, propNote(x)),
      on ? h("button", { class: "btn", type: "button", "aria-label": `Stop using ${x.path.split("/").pop()}`, title: "Stop using it (stays in 🗂 Pool)", onclick: async () => {
          const r = await api("/api/refs/unpin", { project: p.id, path: x.path }); if (r.ok) { note.textContent = ""; rateNotify(p.id); load(); } } }, "✕")
        : h("button", { class: "btn", type: "button", title: "Use it again", onclick: async () => {
          const r = await api("/api/refs/pin", { project: p.id, path: x.path }); if (r.ok) { rateNotify(p.id); load(); } else note.textContent = `${r.icon || "⚠️"} ${r.message}`; } }, "↩ Use"));
  }
  function paint() {
    const onRows = pool.filter(x => x.on), offRows = pool.filter(x => !x.on);
    btn.textContent = onRows.length ? `📥 Source ✓ ${onRows.length}` : "📥 Source";
    btn.classList.toggle("pri", !!onRows.length);
    btn.title = onRows.length ? `${onRows.length} picture${onRows.length > 1 ? "s" : ""} of yours in use — each new 🖼 picture takes the best 4 (🖼 Start from first). Tap to add another.` : "Upload your own picture to work on — the next 🖼 picture starts from it";
    strip.hidden = !onRows.length && !offRows.length && !note.textContent;
    strip.replaceChildren(file,
      ...(onRows.length ? [h("div", { class: "note" }, `✅ In use (${onRows.length}) — each new 🖼 picture in this project takes the best 4: one 🖼 Start from, then 👤 Who, 🎨 Style, 🧱 Scene; higher ★ first. A 🦴 Pose picture is never sent — its pose steers a local SDXL picture.`),
        h("div", { class: "srcrow" }, ...onRows.map(x => card(x, true)))] : []),
      ...(offRows.length ? [h("details", { class: "srcpool" }, h("summary", {}, `🗂 Pool (${offRows.length}) — not in use`), h("div", { class: "srcrow" }, ...offRows.map(x => card(x, false))))] : []),
      note);
  }
  async function load() { const d = await rateLoad(p.id, true); pool = d.pool || []; refs = pool.filter(x => x.on).map(x => x.path); paint(); }
  rateBus.addEventListener("change", e => { if (e.detail === p.id) load(); });
  function shrink(f) {
    /* the page's CSP allows data: pictures, not blob: — read the file as data first (live 2026-11-25: blob: was refused) */
    return new Promise((ok, bad) => { const img = new Image(), rd = new FileReader();
      img.onload = () => { const k = Math.min(1, 2048 / Math.max(img.naturalWidth, img.naturalHeight));
        const c = document.createElement("canvas"); c.width = Math.round(img.naturalWidth * k); c.height = Math.round(img.naturalHeight * k);
        c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
        ok(f.type === "image/png" && k === 1 && f.size < 6e6 ? c.toDataURL("image/png") : c.toDataURL("image/jpeg", 0.92)); };
      img.onerror = () => bad(new Error("not a picture"));
      rd.onload = () => { img.src = rd.result; }; rd.onerror = () => bad(new Error("unreadable")); rd.readAsDataURL(f); });
  }
  file.onchange = async () => {
    const f = file.files[0]; file.value = ""; if (!f) return;
    note.textContent = `📥 Adding ${f.name}…`; paint();
    let data; try { data = await shrink(f); } catch (e) { note.textContent = "🖼 That file isn't a picture the browser can open."; paint(); return; }
    let x; try { x = await api("/api/refs/upload", { project: p.id, data }); } catch (e) { x = { status: 0 }; }
    if (!x.ok) { note.textContent = x.status === 404 || x.status === 413 || x.status === 0
        ? "🔄 The Lab needs a restart to take pictures (desktop icon) — then 📥 Source again."
        : `${x.icon || "⚠️"} ${x.message || "Couldn't add it."}`; paint(); return; }
    note.textContent = `✅ ${f.name} is your 🖼 Start from — say what to change, then ▶ Start.`; await load(); rateNotify(p.id); if (onAdd) onAdd(x.path);
  };
  load();
  return { btn, strip, load };
}

function agentView(wb) {
  if (!S.flags.agent) return wb ? null : [offCard("agent", "🤖", "Agent")];
  const p = curProject();
  const provs = S.providers.filter(x => !p.sensitive || x.local);
  const prov = provs.find(x => x.id === store.get("provider", "") && !x.off) ? store.get("provider") : (provs.find(x => !x.off) || provs[0]).id;   // 2026-11-23: never open on a provider Hermes has off
  const modelSel = h("select", { "aria-label": "Model", onchange: e => store.set("model." + prov, e.target.value) }, h("option", {}, "⏳"));
  const legend = h("div", { class: "legend" }), hint = h("div", { class: "hint", id: "aghint", hidden: true });
  let loaded = null;
  const provSel = h("select", { "aria-label": "Provider", onchange: e => { store.set("provider", e.target.value); render(); } },
    provs.map(x => h("option", { value: x.id, selected: x.id === prov }, `${x.icon} ${x.id}${x.off ? " · off in Hermes" : ""}`)));
  api(`/api/models?provider=${encodeURIComponent(prov)}&project=${encodeURIComponent(p.id)}`).then(r => {
    modelSel.innerHTML = "";
    if (!r.ok) { modelSel.append(h("option", { value: "" }, `${r.icon || "⚠️"} ${r.message || "no models"}`)); return; }
    /* 2026-11-24 (Scott 2): lists put 🔓 uncensored first, but the build agent's first-time default is the first model that
       isn't — most uncensored models can't call tools, so builds stall on them */
    const tgs = r.tags || {}, uncOn = !!store.get("artonly", true),      /* 2026-11-24 (Scott): "fully uncensored as default. i will have to choose censorship" */
      want = store.get("model." + prov, r.models.find(m => ((tgs[m] || {}).limits === UNC) === uncOn) || r.models[0]);
    r.models.forEach(m => modelSel.append(h("option", { value: m, selected: m === want }, mlabel(r, m))));
    if (r.legend) legend.replaceChildren(legendNote(r), artToggle(modelSel, r));
    loaded = r; suggest();
  });
  /* 💡 Suggested model (2026-11-23): reads the task, picks from the list already loaded for this provider —
     nothing is sent anywhere. The research behind it: people pick the wrong tier for the job and never see the cost. */
  function wantFor(text) {
    const t = text.toLowerCase();
    if (!t.trim()) return null;
    /* 🎨 2026-11-24 (Scott: "I need something more neutral and uncensored"): an art idea — also inside a 🧱 build prompt —
       gets 🔓 uncensored models first, never the research/coding pick (it suggested a filtered model for an art prompt) */
    const idea = (t.match(/idea \(scott'?s words\)\W*\s*(.+)/) || [null, t])[1];
    const esc = w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const hits = (CTYPES || []).filter(ty => (ty.words || []).some(w => new RegExp(`(^|[^a-z0-9])${esc(w.toLowerCase())}([^a-z0-9]|$)`).test(idea)));
    if (hits.length && hits.every(ty => ["image", "video", "text"].includes(ty.id))) return { use: "💬 general", why: "it's an art idea — 🔓 uncensored models first", art: true };
    if (/\b(screenshot|picture|photo|image|icon|logo|mockup|diagram|look at the)\b/.test(t)) return { use: "🖼 sees images", why: "the task mentions pictures" };
    if (/\b(research|compare|investigate|analy[sz]e|explain why|which is better|pros and cons|audit|review the design)\b/.test(t)) return { use: "🔬 reasoning / research", why: "the task asks for research or reasoning" };
    if (/\b(refactor|architecture|rewrite|migrate|whole app|across (all|every)|multi-step|complex|hardest|big change)\b/.test(t)) return { use: "🧠 hardest work", why: "the task is a big change" };
    if (/\b(typo|rename|one line|small|quick|tiny|simple|colou?r|padding|label|wording)\b/.test(t)) return { use: "⚡ fast & cheap", why: "the task is small" };
    return { use: "💻 coding", why: "it's a coding task" };
  }
  const RANK = { "": 0, free: 0, "$": 1, "$$": 2, "$$$": 3, "$$$$": 4 };
  function suggest() {
    if (!loaded || !loaded.ok) { hint.hidden = true; return; }
    /* 🧩 M3 (2026-11-24): the picked chips decide the kind of model; 🖼/🎬 art types try 🎨 fewer-limits models first */
    const picked = typePicked().map(id => (CTYPES || []).find(t => t.id === id)).filter(Boolean);
    const art = picked.some(t => t.art);
    const w = picked.length ? { use: picked[0].use, why: `you picked ${picked.map(t => t.icon + " " + t.label).join(" + ")}`, art } : wantFor(task.value);
    if (!w) { hint.hidden = true; return; }
    /* 2026-11-23: real code in a linked folder (Hermes, ailab) — local models got lost in the live test; claude-sonnet-5-5 finished it for ~$0.06 */
    const build = !w.art && w.use !== "💬 general";
    const stall = () => { hint.replaceChildren("🔓 Uncensored model. Many of them can't run the build tools — if this build stalls, untick 🔓 uncensored only in ⚙️ Options to let a 🔒 filtered coder do the code."); hint.hidden = false; };
    if (!store.get("artonly", true) && /linked folders?|repo (find|pull|propose)/i.test(task.value)) {
      const strong = "claude-sonnet-5-5", here = S.providers.find(x => x.id === prov) || {};
      if (here.local) {
        const hosted = provs.find(x => !x.local && x.id === "claude") || provs.find(x => !x.local);
        hint.replaceChildren("💡 Changing real code in a linked folder needs a strong hosted model — local models got lost on this in testing (claude-sonnet-5-5 finished one for about $0.06). ",
          hosted ? h("button", { class: "btn", type: "button", onclick: () => { store.set("provider", hosted.id); if (hosted.id === "claude") store.set("model.claude", strong); render(); } }, `Switch to ${hosted.icon} ${hosted.id}`)
                 : h("span", { class: "note" }, "This project is 🔒 local-only, so expect to steer it step by step."));
        hint.hidden = false; return;
      }
      if (loaded.models.includes(strong)) {
        if (modelSel.value === strong) { hint.hidden = true; return; }
        hint.replaceChildren(`💡 For real code in a linked folder try ${strong} — it finished a Hermes change in 6 steps for about $0.06. `,
          h("button", { class: "btn", type: "button", onclick: () => { modelSel.value = strong; store.set("model." + prov, strong); hint.hidden = true; } }, "Use it"));
        hint.hidden = false; return;
      }
    }
    const tg = loaded.tags || {}, picks = loaded.picks || {};
    const unc = m => (tg[m] || {}).limits === UNC;
    /* 2026-11-24 (Scott 2): 🔓 uncensored first for art + writing only; builds get a coder first */
    const uncOn = !!store.get("artonly", true);
    const freeFirst = uncOn || !!w.art || w.use === "💬 general";
    const freer = freeFirst ? loaded.models.filter(unc) : [];
    const fits = freer.length ? freer : loaded.models.filter(m => (tg[m] || {}).use === w.use || (picks[m] || "").includes(w.use.slice(3)));
    if (freer.length) w.why += w.art ? " — 🔓 uncensored for art" : w.use === "💬 general" ? " — 🔓 uncensored for writing" : " — 🔓 uncensored is your default";
    const pool = fits.length ? fits : loaded.models.filter(m => picks[m]);           // nothing tagged for it → the ⭐ picks
    if (!pool.length) { hint.hidden = true; return; }
    /* policy 2026-11-24: 🔓 uncensored first, then ⭐ picks, then cheapest */
    const uo = (a, b) => freeFirst ? (unc(b) ? 1 : 0) - (unc(a) ? 1 : 0) : (unc(a) ? 1 : 0) - (unc(b) ? 1 : 0);
    const cheapest = [...pool].sort((a, b) => uo(a, b) || (picks[b] ? 1 : 0) - (picks[a] ? 1 : 0) || RANK[(tg[a] || {}).tier || ""] - RANK[(tg[b] || {}).tier || ""])[0];
    if (cheapest === modelSel.value) { if (build && unc(cheapest)) stall(); else hint.hidden = true; return; }
    const tier = (tg[cheapest] || {}).tier;
    hint.replaceChildren(`💡 For this task try ${cheapest}${tier ? " (" + tier + ")" : ""} — ${w.why}${fits.length ? "" : " (no model here is tagged for it; this is a ⭐ pick)"}. `,
      h("button", { class: "btn", type: "button", onclick: () => { modelSel.value = cheapest; store.set("model." + prov, cheapest); hint.hidden = true; } }, "Use it"));
    hint.hidden = false;
  }
  const task = h("textarea", { id: "agtask", "aria-label": "Task", placeholder: "Say it in plain words. e.g. Add a footer with today's year, then check it's there.  (Ctrl+Enter starts)" });
  task.onkeydown = e => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); startBtn.click(); } };
  task.value = store.get("agtask." + p.id, "");
  /* 🧩 M2 (2026-11-24): what are you making? Tap any number of chips. Until you tap, the Lab's ⭐ guess follows your words. */
  const tkey = "ctypes." + p.id;
  const tstate = () => store.get(tkey, { ids: [], manual: false });
  function typePicked() { const st = tstate(); return st.manual ? st.ids : ctypeGuess(task.value); }
  const typeRow = h("div", { class: "typerow", id: "agtypes", role: "group", "aria-label": "What are you making?" });
  const look = lookPicker(p.id);                         /* 🎨 shows only while 🖼 Image is picked */
  const prod = productionPicker(p, look, { kinds: () => typePicked(), task: () => task });   /* 🎬 cast + crew interview (2026-11-26) */
  const motion = motionPicker(p, { start: (...a) => startWith(...a), idea: () => task.value });   /* 🏃 Motion Presets */
  const lora = loraPicker(p);                            /* 🧩 LoRA shelf (mage M5) — 🖼 Image only */
  const src = sourcePicker(p, () => { const on = typePicked(); if (!on.includes("image")) { store.set(tkey, { ids: on.concat("image"), manual: true }); paintTypes(); suggest(); } task.focus(); });
  let typesOpen = false;                                   /* phones: all chips shown only after ▾ All types */
  function paintTypes() {
    const st = tstate(), on = typePicked();
    try { batchPaint(); } catch (e) { /* 🎛 row not built yet */ }
    typeRow.classList.toggle("open", typesOpen);
    typeRow.replaceChildren(h("span", { class: "tlead" }, "🧩 Making:"),
      ...(CTYPES || []).map(ty => h("button", { class: "tchip" + (on.includes(ty.id) ? " on" : ""), type: "button", "aria-pressed": String(on.includes(ty.id)),
        title: on.includes(ty.id) && !st.manual ? "The Lab's guess from your words — tap to change" : "Tap to pick (any number)",
        onclick: () => { const ids = on.includes(ty.id) ? on.filter(x => x !== ty.id) : on.concat(ty.id);
          store.set(tkey, { ids, manual: true }); paintTypes(); suggest(); } },
        `${ty.icon} ${ty.label}${on.includes(ty.id) && !st.manual ? " ⭐" : ""}`)),
      ...(st.manual ? [h("button", { class: "tchip reset", type: "button", title: "Go back to the Lab's ⭐ guess from your words",
        onclick: () => { store.set(tkey, { ids: [], manual: false }); paintTypes(); suggest(); } }, "↺ Guess for me")] : []),
      h("button", { class: "tchip more", type: "button", "aria-expanded": String(typesOpen),
        onclick: () => { typesOpen = !typesOpen; paintTypes(); } }, typesOpen ? "▴ Fewer" : on.length ? "▾ More" : "▾ Pick what you're making"));
    capGlow();
    look.show(on.includes("image") || on.includes("video"));   /* 🎬 2026-11-25 (Scott: "I need access to the mood/theme options") */
    motion.show(on.includes("image") || on.includes("video"));
    lora.show(on.includes("image"));
    prod.show(on.includes("image") || on.includes("video"));
  }
  /* 👉 🎥 Capture (Lab capture C2, Scott 2026-11-25 "make where I type glow"): with 🎥 on, the box glows until he has
     typed a sentence, then ▶ Start glows. Nothing glows while a run is going. */
  function capGlow() {
    const sb = document.getElementById("agstart"), stop = document.getElementById("agstop");
    const on = typePicked().includes("capture") && !(stop && !stop.disabled);
    const typed = task.value.trim().length >= 8;
    task.classList.toggle("yours", on && !typed);
    if (sb) sb.classList.toggle("yours", on && typed);
  }
  ctypesLoad().then(() => { paintTypes(); suggest(); });
  let t = null;
  task.oninput = () => { store.set("agtask." + p.id, task.value); clearTimeout(t); if (!tstate().manual) paintTypes(); suggest(); capGlow();
    t = setTimeout(() => api("/api/autosave", { project: p.id, field: "agent-task", text: task.value }), 700); };
  // 2026-11-22 goal starters: fill the task box (Hermes studio tools → connected mode only)
  const GOALS = [
    ["🍄 Mario level", "Make a fresh Mario-type level for Pidima. Steps: 1) hermes mario_level_spec. 2) Design your OWN map: 13 rows, 120 or more columns, with pits, block rows, enemies and a staircase before the flag. 3) hermes mario_level_check, fix every problem it lists, check again. 4) hermes mario_level_make with a short name. 5) Write the final map to level.txt. Then done."],
    ["🎮 Game code", "Change the Pidima game: (say here what to change — e.g. make the jump a little higher, add a double jump, bigger touch buttons). Steps: 1) hermes pidima_source (copies the game files into this project). 2) read the file you need. 3) change it with edit, one spot at a time. 4) run: node --check engine.js && node --check game.js && node bot.js --js 10 — fix and repeat until exit 0. 5) hermes pidima_propose with the files you changed and a one-line note. Then done."],
    ["🐧 Linux app", "Make a Linux app: (say here what it should do). Steps: 1) hermes linux_app_describe. 2) hermes linux_app_change for anything missing, one change per call. 3) hermes linux_app_build; if the verdict is not pass, read the problems, change, build again. 4) hermes linux_app_package. Then done, with the app id and the .deb file name."]];
  // 🔗 linked code folders (python3 -m ailab link hermes ~/hermes) — works in standalone too
  // A program (python3 -m ailab program hermes hermes hermes-forge) gets ONE starter naming all its folders; folders in no program keep their own.
  const PROGS = S.programs || {}, inProg = new Set(Object.values(PROGS).flat());
  const units = Object.entries(PROGS).concat((S.repos || []).filter(n => !inProg.has(n)).map(n => [n, [n]]));
  const REPOS = units.map(([n, fs]) => [`🛠 Change ${n}`, fs.length > 1
    ? `Change the ${n} program: (say here what to change). Its code is in ${fs.length} linked folders: ${fs.map(f => `"${f}"`).join(", ")}. Steps: 1) repo find in the first folder to locate the code (the folder name goes in "repo"); if it finds nothing there, try the next folder. 2) repo pull only the files you need, from the folder each one is in (they land in repos/<folder>/…). 3) read them. 4) change your copies with edit, one spot at a time, matching the code around it. 5) run a check on each changed file (python3 -m py_compile <file>, or node --check <file>) and fix until it passes. 6) repo propose the changed files, once per folder, with a one-line note. Then done, saying what you changed and how you checked it.`
    : `Change the ${n} code: (say here what to change). Steps: 1) repo find in "${fs[0]}" to locate the code. 2) repo pull only the files you need (they land in repos/${fs[0]}/…). 3) read them. 4) change your copy with edit, one spot at a time, matching the code around it. 5) run a check on each changed file (python3 -m py_compile <file>, or node --check <file>) and fix until it passes. 6) repo propose the files you changed, with a one-line note. Then done, saying what you changed and how you checked it.`]);
  const repoRow = h("div", { class: "runbar", id: "agrepos" }, REPOS.map(([label, text]) =>
    h("button", { class: "btn pri", type: "button", title: "Fill the task box", onclick: () => { task.value = text; task.oninput(); task.focus(); task.setSelectionRange(text.indexOf("("), text.indexOf(")") + 1); task.scrollTop = 0; } }, label)),
    REPOS.length ? h("span", { class: "note" }, "reads the real code · changes wait for your ✅") : h("span", { class: "note" }, "🔗 No code folder linked yet — on gandalf: python3 -m ailab link hermes ~/hermes"));
  const goals = h("div", { class: "runbar", id: "aggoals" }, GOALS.map(([label, text]) =>
    h("button", { class: "btn", type: "button", title: S.mode === "connected" ? "Fill the task box" : "Needs 🔌 connected mode (Hermes studio tools)",
      onclick: () => { task.value = text; task.oninput(); task.focus(); } }, label)),
    S.mode === "connected" ? null : h("span", { class: "note" }, "🏝 Standalone — these need 🔌 Hermes"));
  /* 🎛 Batch create (2026-11-24 Module 3): how many + the Similar ↔ Wild dial + the cost before anything runs */
  const BN = [1, 2, 3, 4, 6, 8, 12, 16, 24];
  const bCount = h("select", { id: "agbatchn", "aria-label": "How many to make" }, BN.map(n => h("option", { value: String(n) }, n === 1 ? "1 (one)" : String(n))));
  bCount.value = String(store.get("batchn", 1));
  const bDial = h("input", { type: "range", id: "agbatchdial", min: "0", max: "100", step: "1", value: String(store.get("batchdial", 20)), "aria-label": "How different each one is, Similar to Wild" });
  const bWord = h("b", { class: "dialword" }), bCost = h("span", { class: "note", role: "status" });
  /* ⚡ M7 (2026-11-28): a quick look at fast steps, then 🎨 remake the ones he ticks at full (same words + seed) */
  const bQuick = h("input", { type: "checkbox", id: "agbatchquick", "aria-describedby": "agbatchquickhelp" });
  bQuick.checked = !!store.get("batchquick", false);
  const bQuickRow = h("label", { class: "bquick", title: "Fast steps first (Illustrious: same picture as the full one; other models can look rough on busy scenes) — tick the ones you like, then 🎨 Remake them at full" },
    bQuick, " ⚡ Quick look first ", h("span", { class: "note", id: "agbatchquickhelp" }, "— remake the ones you like at full"));
  const batchRow = h("div", { class: "batchrow", id: "agbatch", hidden: true },
    h("label", { class: "bcount" }, "🎛 How many ", bCount),
    h("div", { class: "bdial" }, h("span", { class: "note" }, "🟢 Similar"), bDial, h("span", { class: "note" }, "🔴 Wild"), bWord), bQuickRow, bCost);
  const mins = s => s < 90 ? `${Math.round(s)} s` : `${Math.round(s / 60)} min`;
  const dialWord = d => d < 34 ? "🟢 Similar — your words, a fresh one each time" : d < 67 ? "🟡 Middle — pose, light and setting change" : "🔴 Wild — style, scene and mood reimagined; your subject stays";
  let bKind = "", bTimer = null;
  function batchPaint() {
    const d = +bDial.value, n = +bCount.value;
    bWord.textContent = n < 2 ? "Pick 2 or more to make a batch" : dialWord(d); bDial.disabled = n < 2;
    bQuickRow.hidden = n < 2;
    clearTimeout(bTimer);
    bTimer = setTimeout(async () => {
      const e = await api("/api/batch/estimate", { ctypes: typePicked(), n, project: p.id, quick: n > 1 && bQuick.checked });
      bKind = e.ok ? e.kind || "" : ""; batchRow.hidden = !bKind;
      if (!bKind) return;
      const noun = bKind === "picture" ? "picture" : "doc";
      bQuickRow.hidden = n < 2 || bKind !== "picture";
      if (e.local) { bCost.textContent = `🏠 on gandalf · ${n < 2 ? "one picture" : `${n} pictures`} · about ${mins(e.est_s)} at ${e.speed === "full" ? "🎨 full" : "⚡ fast"} · $0`
        + (e.est_usd >= 0.01 ? ` (writer about $${e.est_usd.toFixed(2)})` : ""); return; }
      bCost.textContent = n < 2 ? `One ${noun} · about $${e.per_usd.toFixed(3)}`
        : `${n} ${noun}s · about $${e.est_usd.toFixed(2)} · today $${e.today_usd.toFixed(2)} of $${e.cap_usd.toFixed(2)}` + (e.fits ? "" : ` · ⚠️ too much — ${e.max_n} fit today`);
    }, 250);
  }
  bCount.onchange = () => { store.set("batchn", +bCount.value); batchPaint(); };
  bDial.oninput = () => { store.set("batchdial", +bDial.value); batchPaint(); };
  bQuick.onchange = () => { store.set("batchquick", bQuick.checked); batchPaint(); };
  const batchReq = () => bKind && +bCount.value > 1 ? { n: +bCount.value, dial: +bDial.value, ...(bKind === "picture" && bQuick.checked ? { quick: true } : {}) } : null;
  /* 🪄 Prompt improvement cycle (2026-11-24, Scott: "i want my prompts to get an improvement cycle"): his words → the
     🔓 uncensored writer adds what is missing and keeps every word → ✍️ Yours beside 🪄 Improved →
     ✓ Use it · 🔁 Again · ✏️ Fix it · ✗ Keep mine, as many rounds as he likes. Nothing runs until ▶ Start. */
  const impBtn = h("button", { class: "btn", type: "button", id: "agimpbtn", title: "The writer model makes your prompt stronger and keeps every word you wrote. You check it before anything runs." }, "🪄 Improve my prompt");
  const impNote = h("span", { class: "note", role: "status" }), impCard = h("div", { class: "impcard", hidden: true });
  const impRow = h("div", { class: "improve", id: "agimprove" }, h("div", { class: "runbar" }, impBtn, impNote), impCard);
  let impMine = "", impRound = 0, impSpent = 0;
  async function impGo(prev, fix) {
    if (!prev) { impMine = task.value.trim(); impRound = 0; impSpent = 0; }
    if (!impMine) { impNote.textContent = "✏️ Type your idea first — rough words are fine."; task.focus(); return; }
    impBtn.disabled = true; impNote.textContent = "🪄 Improving…";
    const r = await api("/api/agent/rephrase", { project: p.id, mode: "prompt", text: impMine, previous: prev || "", fix: fix || "", ctypes: typePicked(), provider: prov, model: modelSel.value === "⏳" ? "" : modelSel.value });
    impBtn.disabled = false;
    if (!r.ok) { impNote.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't improve it just now — your own words work too."}`; return; }
    impRound++; impSpent += +r.usd || 0; impNote.textContent = "";
    const ta = h("textarea", { "aria-label": "Improved prompt — change anything you like" }); ta.value = r.text;
    const fixIn = h("input", { type: "text", placeholder: "What should it fix? e.g. shorter · more about the light", "aria-label": "What to fix in the improved prompt" });
    const close = () => { impCard.hidden = true; impCard.replaceChildren(); };
    const again = () => { if (fixIn.value.trim()) impGo(ta.value, fixIn.value.trim()); else fixIn.focus(); };
    fixIn.onkeydown = e => { if (e.key === "Enter") again(); };
    impCard.hidden = false;
    impCard.replaceChildren(
      h("details", {}, h("summary", {}, "✍️ Yours"), h("div", { class: "impmine" }, impMine)),
      h("b", {}, `🪄 Improved · round ${impRound} · $${impSpent.toFixed(4)}`),
      r.learned && (r.learned.kept || r.learned.tossed) ? h("span", { class: "note", title: "The writer saw the prompts you ✅ kept and 🗑 threw away in this project" }, `🧠 learned from ${r.learned.kept} kept · ${r.learned.tossed} thrown away`) : null, ta,
      h("div", { class: "runbar" },
        h("button", { class: "btn pri", type: "button", onclick: () => { task.value = ta.value.trim(); task.oninput(); close(); impNote.textContent = "✓ In the box — press ▶ Start when you're ready."; task.focus(); } }, "✓ Use it ⭐"),
        h("button", { class: "btn", type: "button", title: "A fresh, different take on your words", onclick: () => impGo(ta.value, "") }, "🔁 Again"),
        h("button", { class: "btn", type: "button", onclick: () => { close(); impNote.textContent = "✗ Kept your words."; } }, "✗ Keep mine")),
      h("div", { class: "runbar" }, fixIn, h("button", { class: "btn", type: "button", onclick: again }, "✏️ Fix it")));
  }
  impBtn.onclick = () => impGo("", "");
  const startBtn = h("button", { class: "btn pri", id: "agstart" }, "▶ Start");
  let lastShown = null;                                      /* the last finished run on screen — a ✏️ change starts from it */
  /* 2026-11-24: questions with choices + a plan to OK before it builds (on unless Scott unticks it) */
  const askFirst = h("input", { type: "checkbox", id: "agaskfirst", checked: !!store.get("askfirst", true), onchange: e => store.set("askfirst", e.target.checked) });
  const askRow = h("label", { class: "askrow", title: "The AI asks 1–3 quick choices (with its ⭐ pick) and shows a plan before it builds. Small exact changes skip this." }, askFirst, "❓ Ask me first");
  const stopBtn = h("button", { class: "btn", id: "agstop", disabled: true }, "⏹ Stop");
  /* 🔼 2026-12-02 (Scott): push this job to the next, stronger (pricier) model on its ladder — running or ended */
  const upBtn = h("button", { class: "btn", id: "agup", type: "button", hidden: true, title: "Switch this run to the stronger model on its ladder (Settings → 🆕 Model Scout → 🏅 Ranking)" }, "🔼 Try a smarter model");
  const climbChip = h("span", { class: "faint", id: "agclimb", hidden: true });
  /* 🆕 New (2026-11-24, Scott: "clear the fields to work on a new build/image/doc"): empties the task box, Look chips,
     Change it box and result — keeps the project, the model and past runs (they stay in history and on disk) */
  const newBtn = h("button", { class: "btn", id: "agnew", type: "button", title: "Clear the screen for the next build, picture or doc — keeps the project, model and past runs" }, "🆕 New");
  newBtn.onclick = () => {
    clearTimeout(agTimer);
    const keepKind = typePicked();                           /* picked or guessed from the words — read before they go */
    task.value = ""; store.set("agtask." + p.id, ""); api("/api/autosave", { project: p.id, field: "agent-task", text: "" });
    /* 2026-11-25 live: clearing the kind too sent the next picture idea to the code builder ("who writes the code?").
       The kind chip (🖼 Image, 🎬 Video…) stays — the next one is usually the same kind; tap it off to change. */
    store.set(tkey, { ids: keepKind, manual: keepKind.length > 0 }); typesOpen = false; paintTypes(); suggest();
    store.set("agrun." + p.id, null);
    steps.innerHTML = ""; final.hidden = true; final.replaceChildren(); status.textContent = "🆕 Cleared — say what to make next.";
    startBtn.disabled = false; stopBtn.disabled = true; held.hidden = true;
    if (wb && wb.onClear) wb.onClear();
    task.focus();
  };
  const status = h("span", { class: "note", id: "agstatus", role: "status" });
  /* 🏃 2026-11-24 (Scott: "make pictures while a video renders"): every run working on this project — tap to watch, ⏹ to stop */
  const liveRow = h("div", { class: "liverow", id: "aglive", hidden: true });
  let liveTimer = 0;
  async function paintLive() {
    clearTimeout(liveTimer);
    const r = await api(`/api/agent/live?project=${encodeURIComponent(p.id)}`);
    const runs = r.ok ? (r.runs || []) : [], cur = store.get("agrun." + p.id, null);
    liveRow.hidden = !runs.length || (runs.length === 1 && runs[0].id === cur);
    liveRow.replaceChildren(...(liveRow.hidden ? [] : [h("span", { class: "note" }, `🏃 ${runs.length} working:`),
      ...runs.map(x => h("span", { class: "livechip" + (x.id === cur ? " on" : "") },
        h("button", { class: "chip", type: "button", title: x.task, onclick: () => { store.set("agrun." + p.id, x.id); poll(); paintLive(); } },
          `${x.icon} ${x.waiting ? "❓ " : ""}${x.task.slice(0, 28)}${x.task.length > 28 ? "…" : ""} · ${x.stage}`),
        h("button", { class: "chip", type: "button", title: "Stop this run", "aria-label": "Stop this run",
          onclick: async () => { await api("/api/agent/stop", { id: x.id }); paintLive(); } }, "⏹")))]));
    if (runs.length && document.contains(liveRow)) liveTimer = setTimeout(paintLive, 3000);
  }
  setTimeout(paintLive, 300);
  const held = h("button", { class: "chip", id: "agheld", hidden: true, onclick: () => wb ? wb.showChanges() : go("review") });
  const steps = h("div", { class: "steps", id: "agsteps", "aria-live": "polite" });
  const final = h("div", { class: "final", id: "agfinal", hidden: true });

  function paint(run) {
    if (run && run.state !== "running") lastShown = run;
    status.textContent = `${run.stuck ? `🟠 Stuck — nothing new for ${Math.round(run.quiet_s / 60)} min` : STATE[run.state] || run.state} · ${stepsWords(run)} · $${run.usd.toFixed(4)} / $${run.cap_usd.toFixed(2)}`;
    steps.innerHTML = "";
    const stage = [], put = el => { if (wb) stage.push(el); else steps.append(el); };
    if (!wb) steps.append(stageCard(run));                         /* 📣 M3: the first thing you see — what is happening now */
    if (run.batch) { const bg = batchGrid(p.id, run, startWith); if (bg) put(bg); }   /* 🎛 the batch grid fills in as each one lands */
    const mdc = motionDraftCard(run, () => motion.refresh()); if (mdc) put(mdc);   /* 🏃 name + save a pulled/written motion */
    if (run.state !== "running") {                         /* 📦 + ✏️ right under it (2026-11-24) */
      if (run.gate) put(h("button", { class: "btn pri gatebtn", type: "button", title: "Carry on with the build prompt — it stops again at the next check-in",
        onclick: () => startWith(run.gate.next_task, run.ctypes && run.ctypes.length ? run.ctypes : null, false) }, `▶ Go on to ${run.gate.next_name} ⭐`));
      const mc = run.batch ? null : madeCard(p.id, run), shownBig = !!((run.pictures || []).length || (run.videos || []).length);
      if (mc) put(wb ? h("details", { class: "madefold", open: !shownBig }, h("summary", {}, `📦 Files made (${(run.made || []).length})`), mc) : mc);
      else if (!run.batch && run.state === "done" && !run.gate) put(h("div", { class: "step" }, "ℹ️ No files were made or changed in this run."));
      const cb = run.batch ? null : changeBox(p.id, run, startWith, { prov, model: modelSel.value }); if (cb) put(cb);
    }
    const ml = memLine(run); if (ml && !wb) steps.append(h("div", { class: "step" }, ml));
    /* M5: plain progress list from the build prompt's modules */
    if ((run.plan || []).length) { const IC = { done: "✅", doing: "🔨", left: "⏳" };
      steps.append(h("div", { class: "step plan" }, run.plan.map(m => h("div", {}, `${IC[m.state]} ${m.module}`)))); }
    const lastStep = run.steps[run.steps.length - 1];
    if (run.state === "running" && !run.question && !run.picture && lastStep && lastStep.why) steps.append(h("div", { class: "step" }, `🔨 Last step: ${lastStep.why}`));
    if (run.question) steps.prepend(h("button", { class: "btn pri", type: "button", onclick: () => { askShown = ""; askPop(run); } },
      run.question.kind === "plan" ? "🗺 The plan is ready — tap to look and press Go" : "❓ The AI has a quick choice for you — tap to answer"));
    askPop(run);
    const hasErr = run.steps.some(s => (s.result || {}).error);
    if (ASK_STATES.includes(run.state) || (run.state === "stopped" && hasErr)) steps.append(askChatBtn(p, run));
    /* 2026-11-24: the raw step log is folded away — the list above and the picture are the main view */
    const log = h("details", { class: "steplog", open: !!store.get("steplog", false) }, h("summary", { onclick: () => store.set("steplog", !log.open) }, `🔎 Step by step (${run.steps.length})`));
    if (ml && wb) log.append(h("div", { class: "step" }, ml));
    run.steps.forEach(s => {
      const r = s.result || {};
      if (s.action === "bad_reply") {                         /* a retry is not an alarm: calm card, no red, costs no step */
        log.append(h("div", { class: "step retry" }, h("div", { class: "hd" }, h("span", { class: "n" }, s.n), h("span", { "aria-hidden": "true" }, "↻"), h("b", {}, "tried again"),
          h("span", {}, r.cut ? "The reply was too long and got cut off — it was told to write in smaller parts." : "The model answered in words, not an action — it was asked again.")),
          h("div", { class: "why" }, "This did not use up a step.")));
        return;
      }
      const cls = "step" + (r.held ? " held" : "") + (r.error ? " err" : "");
      const line = s.action === "write" ? `${s.path} (${s.bytes || 0} bytes)` : s.action === "run" ? s.cmd
        : s.action === "read" || s.action === "edit" ? s.path : s.action === "hermes" ? s.tool
        : s.action === "repo" ? `${s.do || ""} ${s.repo || ""} ${s.pattern || s.dir || (Array.isArray(s.paths) ? s.paths.join(", ") : "")}`.slice(0, 160) : s.action === "done" ? (s.summary || "") : "";
      const body = r.held ? `✋ Held for your approval — not written (${r.approval})`
        : r.error ? `⚠️ ${r.error}` : r.output != null ? `exit ${r.exit}\n${r.output}` : r.text != null ? r.text.slice(0, 2000)
        : JSON.stringify(r, null, 1).slice(0, 2000);
      log.append(h("div", { class: cls },
        h("div", { class: "hd" }, h("span", { class: "n" }, s.n), h("span", { "aria-hidden": "true" }, r.held ? "✋" : ICON[s.action] || "•"),
          h("b", {}, s.action), h("span", {}, line)),
        s.why ? h("div", { class: "why" }, s.why) : null,
        s.action === "done" ? null : h("details", {}, h("summary", {}, "output"), h("pre", {}, body)),
        r.error && run.state !== "running" ? askChatBtn(p, run, s) : null));
    });
    steps.append(log);
    const running = run.state === "running";
    /* 🏃 art runs share a project: ▶ Start stays on (the Lab says no if a second build would clash) */
    startBtn.disabled = false; stopBtn.disabled = !running; newBtn.disabled = running && !run.art;
    upBtn.hidden = !!run.art || !run.step_up_to || run.state === "done";
    if (!upBtn.hidden) { upBtn.textContent = `🔼 Try a smarter model (${String(run.step_up_to).split("/").pop()})`; upBtn.dataset.run = run.id; }
    const cl = run.climbs || [];
    climbChip.hidden = !cl.length;
    climbChip.textContent = cl.length ? `${cl.length > 1 ? "🏆" : "🔼"} on ${String(run.model).split("/").pop()} — climbed ${cl.length}× (${cl[cl.length - 1].why})` : "";
    final.hidden = running || !run.why || !!wb; final.replaceChildren(run.why || "");   /* 🧹 M1: the Stage says it once */
    if (run.can_continue) final.append(" ", h("button", { class: "btn pri", type: "button", title: "Give it more steps and carry on from where it stopped", onclick: () => more(run) }, "▶ Continue ⭐"));
    if (run.can_resume) final.append(" ", h("button", { class: "btn pri", type: "button", title: "The Lab restarted mid-run — carry on from the last step", onclick: () => more(run, "resume") }, "▶ Resume ⭐"));
    if (!wb && !running && (run.state === "done" || run.state === "unproven")) (run.handoffs || []).forEach(ho => final.append(" ", handoffBtn(ho, true)));
    if (running) { clearTimeout(agTimer); agTimer = setTimeout(poll, 1000); }
    else if (run.review && run.review.state === "checking") { clearTimeout(agTimer); agTimer = setTimeout(poll, 2500); }   /* 🔍 U3.3 */
    else api("/api/agent/approvals").then(a => { const n = (a.items || []).length;
      held.hidden = !n; held.textContent = wb ? `✋ ${n} waiting — look` : `✋ ${n} waiting for your approval — 📋 open`; });
    if (wb) wb.onRun(run, stage);
  }
  async function more(run, how) {                        /* ▶ Continue (step limit) or ▶ Resume (Lab restarted, 2026-11-24) */
    const a = await api(how === "resume" ? "/api/agent/resume" : "/api/agent/more", { id: run.id });
    if (!a.ok) { status.textContent = `${a.icon || "⚠️"} ${a.message || "Could not continue — start a new run."}`; return; }
    store.set("agrun." + p.id, a.run.id); paint(a.run);
  }
  let pollLost = 0;                                      /* 🔌 2026-11-28 live: a Lab restart mid-run froze the page on "⏳ Working" */
  async function poll() {
    const id = store.get("agrun." + p.id, null); if (!id || !(view === "agent" || (wb && view === "start"))) return;
    let r;
    try { r = await api(`/api/agent/run?id=${encodeURIComponent(id)}`); }
    catch (e) { r = { ok: false, status: 0 }; }
    if (!r.ok && (r.status === 0 || r.status >= 500)) {   /* the Lab isn't answering: keep asking, say so */
      pollLost += 1;
      status.textContent = pollLost < 60 ? `🔌 The Lab isn't answering (it may be restarting) — checking again… ${pollLost * 2} s`
                                         : "🔌 The Lab stopped answering for 2 minutes — on gandalf: systemctl --user status ailab, then reload this page";
      clearTimeout(agTimer); if (pollLost < 60) agTimer = setTimeout(poll, 2000); return;
    }
    const wasLost = pollLost; pollLost = 0;
    if (!r.ok) {
      store.set("agrun." + p.id, null);
      status.textContent = wasLost ? "🔄 The Lab restarted and this run was lost — pictures already made are in 📚 Library; press ▶ Start to make the rest" : "";
      return;
    }
    if (r.spend) { S.spend = r.spend; paintBar(); }
    paint(r.run);
  }
  /* 🔓→🔒 remodel M2b (Scott: "fully uncensored as default. i will have to choose censorship"): a build on a 🔓 model
     stops at one card — 🔓 Stay uncensored ⭐ · 🔒 a filtered coder for this run only · ✖. Never switched silently. */
  const cenCard = h("div", { class: "impcard", id: "agcensor", hidden: true });
  const ART_IDS = ["image", "video", "text", "capture"];   /* 🎥 a capture run writes no code — never ask who codes (live 2026-11-26) */
  function censorChoice() {                               /* null = no card; else the 🔒 coders on this provider, best first */
    if (!loaded || !loaded.ok || !store.get("artonly", true) || store.get("censorstay." + p.id, false)) return null;
    const tg = loaded.tags || {}, picks = loaded.picks || {}, unc = m => (tg[m] || {}).limits === UNC;
    if (!unc(modelSel.value)) return null;
    const ids = typePicked(), w = wantFor(task.value);
    const build = ids.length ? ids.some(id => !ART_IDS.includes(id)) : !!(w && !w.art && w.use !== "💬 general");
    if (!build) return null;
    const code = m => (tg[m] || {}).use === "💻 coding" ? 0 : picks[m] ? 1 : 2;
    return loaded.models.filter(m => !unc(m)).sort((a, b) => code(a) - code(b));
  }
  startBtn.addEventListener("click", () => { task.classList.remove("yours"); startBtn.classList.remove("yours"); });
  startBtn.onclick = () => {
    if (!task.value.trim()) { status.textContent = "✏️ Tell the agent what to do first."; return; }
    /* 🖼 picture guard (2026-11-26, Scott pick 1): 🖼 Image + 🔧 Edit existing made a 24-step coding run with a GATE
       (dolphin3:8b) instead of a picture. Ask once per Start; "Just the picture" drops 🔧 for this project's chips. */
    const ids0 = typePicked();
    if (ids0.includes("image") && ids0.includes("edit") && !startBtn.__picOk) {
      const close = () => { cenCard.hidden = true; cenCard.replaceChildren(); };
      const pic = h("button", { class: "btn pri yours", type: "button", onclick: () => {
        store.set(tkey, { ids: ids0.filter(x => x !== "edit"), manual: true }); paintTypes(); close();
        startBtn.__picOk = true; try { startBtn.onclick(); } finally { startBtn.__picOk = false; } } }, "🖼 Just make the picture ⭐");
      cenCard.hidden = false;
      cenCard.replaceChildren(h("div", { class: "cenline" },
        h("b", {}, "🖼 + 🔧 Edit existing = a code job (the coding agent, many steps), not a picture."),
        pic,
        h("button", { class: "btn", type: "button", onclick: () => { close(); startBtn.__picOk = true; try { startBtn.onclick(); } finally { startBtn.__picOk = false; } } }, "🔧 No — edit this project's files"),
        h("button", { class: "btn", type: "button", onclick: close }, "✖ Cancel")));
      cenCard.scrollIntoView({ block: "nearest" }); pic.focus();
      return;
    }
    const coders = censorChoice();
    if (!coders) { doStart(); return; }
    const close = () => { cenCard.hidden = true; cenCard.replaceChildren(); };
    const stay = h("input", { type: "checkbox", "aria-label": "Don't ask again in this project — always stay uncensored" });
    cenCard.hidden = false;
    cenCard.replaceChildren(h("div", { class: "cenline" }, h("b", {}, "🔓 Build — who writes the code?"),
        h("button", { class: "btn pri", type: "button", onclick: () => { if (stay.checked) store.set("censorstay." + p.id, true); close(); doStart(); } }, "🔓 Stay uncensored ⭐"),
        coders.length ? h("button", { class: "btn", type: "button", title: "This run only. Your model choice stays 🔓. With a game, site or app chip the 🔓 writer still writes your words and art — the coder gets a plain brief.",
          onclick: () => { close(); doStart(coders[0]); } }, `🔒 Filtered coder, this run only: ${coders[0]}`)
          : h("span", { class: "note" }, "🔒 No filtered coder on this provider — pick another provider in ⚙️ Options if you want one."),
        h("button", { class: "btn", type: "button", onclick: close }, "✖ Cancel")),
      h("details", {}, h("summary", { class: "note" }, "ℹ️ Why am I asked?"),
        h("p", { class: "note" }, `${modelSel.value} is uncensored. Many uncensored models can't run the build tools, so a build can stall.`),
        h("label", { class: "note", style: "display:inline-flex;gap:6px;align-items:center;min-height:44px" }, stay, "Don't ask again in this project — always stay 🔓")));
    cenCard.scrollIntoView({ block: "nearest" });
  };
  async function doStart(model) {
    startBtn.disabled = true;
    const r = await api("/api/agent/start", { project: p.id, provider: prov, model: model || modelSel.value, task: look.text(prod.text(task.value)), ask_first: askFirst.checked, ctypes: typePicked(), batch: batchReq() });
    if (!r.ok) { startBtn.disabled = false; status.textContent = `${r.icon || "⚠️"} ${r.message || "Didn't start."}`; return; }
    store.set("agrun." + p.id, r.run.id); paint(r.run); paintLive();
  };
  upBtn.onclick = async () => {
    const id = upBtn.dataset.run || store.get("agrun." + p.id, null); if (!id) return;
    upBtn.disabled = true;
    const a = await api("/api/agent/stepup", { id });
    upBtn.disabled = false;
    if (!a.ok) { status.textContent = `${a.icon || "⚠️"} ${a.message || a.error || "Could not switch the model."}`; return; }
    status.textContent = `🔼 Now on ${String(a.run.model).split("/").pop()} — the stronger model carries on.`;
    store.set("agrun." + p.id, a.run.id); paint(a.run);
  };
  stopBtn.onclick = async () => {
    const id = store.get("agrun." + p.id, null); if (!id) return;
    stopBtn.disabled = true; const r = await api("/api/agent/stop", { id }); if (r.ok) paint(r.run);
  };
  poll();
  /* 🖼 Make another / Change it start a new run from the result pane with these words and chips */
  async function startWith(text, ids, ask, batch, extra) {   /* extra: 🧾 U5.2 {clip: {...}} — a recipe form's picks */
    const cw = changeWords(text), pend = cw ? { parent: lastShown ? lastShown.id : "", before: chgHint || runFiles(lastShown), change: cw } : null;
    chgHint = null;
    const lk = lookFromText(text); if (lk.length) look.set(lk);      /* 🎨 the Look rides along; the box stays your words */
    prod.fromText(text);                                             /* 🎬 the Scene and extras ride along the same way */
    task.value = sceneStrip(lookStrip(text)); task.oninput();
    if (ids) store.set(tkey, { ids, manual: true });
    paintTypes();
    const r = await api("/api/agent/start", { project: p.id, provider: prov, model: modelSel.value, task: text, ask_first: !!ask, ctypes: ids || typePicked(), batch: batch || null, ...(extra || {}) });
    if (!r.ok) { status.textContent = `${r.icon || "⚠️"} ${r.message || "Didn't start."}`; return r; }
    if (pend) store.set("chg." + r.run.id, pend);                /* 🔁 the Stage asks "did the change work?" when it's done */
    store.set("agrun." + p.id, r.run.id); paint(r.run); return r;
  }
  if (wb) return { startWith, typeRow, improve: impRow, censor: cenCard, picker: h("div", { class: "picker" }, provSel, modelSel, legend), task: h("div", {}, growBox(task, "task box"), src.strip, prod.row, look.row, motion.row, lora.row, hint), srcBtn: src.btn, goals, repoRow, startBtn, stopBtn, upBtn, climbChip, newBtn, askRow, held, status, liveRow, final, steps, more, batchRow, paint };   /* paint: 🔍 U3.3 ⭐ Fix these restarts the run view */
  return [projectRow(), h("section", { class: "agent" },
    typeRow, h("div", { class: "picker" }, provSel, modelSel), legend, task, src.strip, impRow, prod.row, look.row, motion.row, lora.row, hint, batchRow, repoRow, goals,
    h("div", { class: "runbar" }, startBtn, src.btn, stopBtn, upBtn, newBtn, askRow, held, climbChip,
      S.flags.preview ? h("button", { class: "btn", onclick: () => go("preview") }, "👁 Preview") : null),
    cenCard, liveRow, status, final, steps,
    h("details", {}, h("summary", {}, "ℹ️ Limits"),
      h("p", {}, "Runs in the sandbox (no internet, writes only in this project). Stops at the step cap, the $ cap, ⏹ Stop, or Hermes STOP_SHIFTS. Writes anywhere else wait for your approval.")))];
}

/* ---------- 🪞 Show & change (flag `live`, 2026-11-23; 2026-11-30 → the shared 🪟 live-panel.js) ----------
   A running app: ▦ Pages map, ⬅ Now (click around) beside ➡ New (only this project's changed pages swapped in).
   👆 point → say it → ✨ the agent edits its copy → 🚦 + 🤖 → ✅ Keep (✋ Waiting) or 🗑. Same panel as /live and 🧭 Guided. */
let liveTimer = null, liveMsg = null, livePanel = null;
function liveView() {
  if (!S.flags.live) return [offCard("live", "🪞", "Show & change")];
  const p = curProject(), box = h("div", { id: "live" }, h("p", { class: "note" }, "⏳ Opening the live screen…"));
  const start = () => { if (livePanel) livePanel.close(); livePanel = LivePanel.mount(box, { app: "hermes", project: p.id, key: "lp.lab" }); };
  if (window.LivePanel) setTimeout(start);
  else { const sc = document.createElement("script"); sc.src = "/live-panel.js?v=3"; sc.onload = start; document.head.appendChild(sc); }
  return [projectRow(), h("div", { class: "runbar" },
    h("a", { class: "btn", href: "/live?p=" + encodeURIComponent(p.id), title: "The same screen on its own page — bigger, easy to bookmark" }, "↗ Own page (/live)"),
    h("a", { class: "btn", href: "/guided", title: "Bigger work — new studios, Python, several pages — with the coach" }, "🧭 Bigger work → Guided")), box];
}


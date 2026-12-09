/* 🧪 Workbench core: top bar, back trail, projects, Yours, state — split out of index.html (Lab upgrade U2, 2026-12-01). Classic script: shares globals with the other wb-*.js, load order = index.html order. */
"use strict";
const $ = (s, el) => (el || document).querySelector(s);
const h = (tag, attrs, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) e.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat()) if (k != null) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
};
const store = {
  get(k, d) { try { const v = localStorage.getItem("ailab." + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem("ailab." + k, JSON.stringify(v)); } catch (e) {} },
};
async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  let j = {}; try { j = await r.json(); } catch (e) {}
  j.status = r.status; return j;
}

const PATHS = [
  { id: "chat", flag: "router", sym: "💬", name: "Ask models", tip: "Pick a model, ask, see the cost of every answer." },
  { id: "preview", flag: "preview", sym: "👁", name: "Live preview", tip: "Code on one side, the running page on the other." },
  { id: "agent", flag: "agent", sym: "🤖", name: "Agent", tip: "Plan → write → run → check, step by step, with a Stop button." },
  { id: "review", flag: null, sym: "📋", name: "Review", tip: "Send a demo to Hermes for your OK; apply or reject held agent writes." },
  { id: "compare", flag: "compare", sym: "⚖️", name: "Compare models", tip: "Same task, 2–4 models, side by side." },
  { id: "live", flag: "live", sym: "🪞", name: "Show & change", tip: "A running page: Now beside New. Say what to change, see it, keep it or throw it away." },
  { id: "prompt", flag: "prompt", sym: "📝", name: "Prompt builder", tip: "Say your idea → get a build prompt in your format → send it to the Lab agent or to Claude." },
  { id: "memory", flag: "memory", sym: "🧠", name: "Memory", tip: "What the Lab knows about you — copied from your Claude setup, kept up to date, yours to change." },
];
let S = null;                          // server state
let view = "start", trail = [];        // ← retraces this trail
let chatLog = [];

/* ---------- top bar ---------- */
function setTheme(t) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem("ailab.theme", t); } catch (e) {}
  $("#theme").textContent = t === "dark" ? "☀️" : "🌙";
}
$("#settings").onclick = () => go("settings");
$("#libtop").onclick = () => go("library");
$("#memtop").onclick = () => go("memory");          /* 🌙 Mind M5 (2026-11-27, Scott: "can't find memory or reflector") */
$("#spend").onclick = () => { const c = S && S.mode === "connected", sp = (S && S.spend) || {};
  navNote(`${c ? "🔌 Connected to Hermes — one budget" : "🏝 Standalone — own keys"} · 💲 ${sp.today_usd != null ? "$" + sp.today_usd.toFixed(2) + " of $" + (sp.cap_usd || 0).toFixed(2) + " today" : "spend unknown"}`); };
$("#theme").onclick = () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
$("#theme").textContent = document.documentElement.dataset.theme === "dark" ? "☀️" : "🌙";
$("#full").onclick = () => {
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  else document.documentElement.requestFullscreen?.().catch(() => {});
};
/* Back / Home (2026-11-22 fix): inside the Lab they walk the trail; at the start page they return to Hermes.
   Where Hermes is: config hermes_url, else the ?from= the Hermes card passes, else the page that linked here. */
/* 2026-11-24 online Lab: opened through Tailscale (…ts.net), a 127.0.0.1 Hermes address can't work — use the same
   ts.net name on Hermes's port (8780) instead. */
const onTailnet = /\.ts\.net$/i.test(location.hostname);
const reachable = u => { try { const x = new URL(u); if (onTailnet && /^(127\.0\.0\.1|localhost)$/i.test(x.hostname)) return `https://${location.hostname}:${x.port || 8780}${x.pathname}${x.search}${x.hash}`; return u; } catch (e) { return u; } };
const okUrl = u => { try { const x = new URL(reachable(u)); return /^https?:$/.test(x.protocol) && x.origin !== location.origin ? x.href : ""; } catch (e) { return ""; } };
(function rememberFrom() {
  const q = new URLSearchParams(location.search), f = okUrl(q.get("from") || "") || okUrl(document.referrer || "");
  if (f) store.set("from", f);
  if (q.has("from")) { q.delete("from"); history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q : "")); }
})();
const backUrl = () => okUrl((S && S.hermes_url) || "") || okUrl(store.get("from", "") || "");
const homeUrl = () => { const u = okUrl((S && S.hermes_url) || ""); if (u) return u; const f = okUrl(store.get("from", "") || ""); return f ? new URL(f).origin + "/" : ""; };
function navNote(t) {
  let n = $("#navnote"); if (!n) { n = h("div", { id: "navnote", role: "status" }); document.body.append(n); }
  n.textContent = t; n.classList.add("on"); clearTimeout(navNote.t); navNote.t = setTimeout(() => n.classList.remove("on"), 2600);
}
function leave(u) { if (u) location.href = u; else navNote("This is the Lab's first page. Open the Lab from its Hermes card once and ← ⌂ will go back there."); }
function goBack() { if (trail.length) { view = trail.pop(); render(); } else leave(backUrl()); }
function goHome() { if (view !== "start" && view !== "welcome") { trail = []; view = "start"; render(); } else leave(homeUrl()); }
$("#back").onclick = goBack;
$("#home").onclick = goHome;
/* the phone's / browser's own Back button walks the same trail */
try { history.replaceState({ lab: 1 }, ""); history.pushState({ lab: 2 }, ""); } catch (e) {}
addEventListener("popstate", () => {
  if (/yours=/.test(location.hash || "")) { openYours(); return; }   /* 👉 a #yours= link opened in this tab — not a Back */
  if (trail.length) { try { history.pushState({ lab: 2 }, ""); } catch (e) {} goBack(); }
  else if (backUrl()) location.href = backUrl();
  else history.back();
});
function go(v) { if (v !== view) { trail.push(view); view = v; render(); } }

function paintBar() {
  const connected = S.mode === "connected";
  $("#mode").innerHTML = "";
  $("#mode").append(connected ? "🔌" : "🏝", h("span", { class: "lbl" }, connected ? "Hermes" : "Standalone"));
  $("#mode").title = connected ? "Connected to Hermes — one budget, Hermes holds the keys" : "Standalone — own keys, own $ cap";
  $("#spend").title = `${connected ? "🔌 Hermes" : "🏝 Standalone"} · spent today / daily cap — tap for details`;
  const sp = S.spend || {};
  if (sp.today_usd == null) { $("#spendtxt").textContent = "?"; $("#spendbar").style.width = "0"; return; }
  $("#spendtxt").replaceChildren(`$${sp.today_usd.toFixed(2)}`, h("span", { class: "cap" }, ` / $${sp.cap_usd.toFixed(2)}`));
  const pct = Math.min(100, (sp.today_usd / (sp.cap_usd || 1)) * 100);
  $("#spendbar").style.width = pct + "%";
  $("#spendbar").style.background = pct >= 90 ? "var(--bad)" : pct >= 70 ? "var(--warn)" : "var(--ok)";
}

/* ---------- project ---------- */
/* 👆 Argus 2026-11-25: on a 393 px phone the wrapped top bar's 2nd row (💲 chip) sat on the sticky 🤖 Make / 👀 Stage
   tabs and ate the 👀 Stage tap. The tabs now sit under the bar's real height. */
(function hdrWatch() { const hd = document.querySelector("header"); if (!hd) return;
  const set = () => { const b = [...hd.children].reduce((m, c) => Math.max(m, c.getBoundingClientRect().bottom), hd.getBoundingClientRect().bottom);
    document.documentElement.style.setProperty("--hdrh", Math.ceil(b - hd.getBoundingClientRect().top + 4) + "px"); };
  try { new ResizeObserver(set).observe(hd); new MutationObserver(set).observe(hd, { childList: true, subtree: true, characterData: true }); } catch (e) {}
  addEventListener("resize", set); setTimeout(set, 300); set(); })();
const curProject = () => S.projects.find(p => p.id === store.get("project", "scratch")) || S.projects[0];
function projectRow() {            // the switcher lives in the top bar now; views keep only the 🔒 note
  const p = curProject();
  return p.sensitive ? h("div", { class: "lock" }, "🔒 This project stays on this computer — Ollama only") : document.createDocumentFragment();
}
function paintProjects() {
  const sel = $("#projsel"); sel.innerHTML = "";
  const cur = curProject().id, opt = p => h("option", { value: p.id, selected: p.id === cur }, (p.sensitive ? "🔒 " : "📁 ") + p.name);
  if (!C.tree) S.projects.forEach(p => sel.append(opt(p)));
  else {                                   /* 🎨 P1: grouped — big projects, then Content folders; Tests/Private only when shown */
    const t = C.tree, by = {}, ip = t.in_projects || {};
    const walk = (fs, pre) => fs.forEach(f => { if (f.locked) return; const lab = (pre ? pre + " › " : "") + f.label;
      f.items.forEach(k => (by[lab] = by[lab] || []).push(k.slice(4))); walk(f.children, lab); });
    walk(t.folders, "");
    const seen = new Set(), add = (label, ids) => { const g = h("optgroup", { label });
      ids.forEach(id => { const p = S.projects.find(x => x.id === id); if (p && !seen.has(id)) { seen.add(id); g.append(opt(p)); } });
      if (g.children.length) sel.append(g); };
    add("🗂 Projects", (t.projects || []).map(pr => projectWs(pr.id)).concat(Object.keys(ip).map(k => k.slice(4))));
    Object.keys(by).forEach(l => add("🎨 " + l, by[l]));
    const filed = new Set((t.filed || []).map(k => k.slice(4)));
    add("📥 Unsorted", S.projects.filter(p => !filed.has(p.id) && p.id !== "scratch").map(p => p.id).filter(id => !seen.has(id)));
    if (!seen.has(cur)) { const p = S.projects.find(x => x.id === cur); if (p) sel.prepend(opt(p)); }
  }
  sel.append(h("option", { value: "__new" }, "➕ New project…"));
}
$("#projsel").onchange = e => {
  if (e.target.value === "__new") { paintProjects(); newProject(); return; }
  store.set("project", e.target.value); chatLog = []; render();
};
$("#projnew").onclick = () => newProject();
/* 📍 Where (2026-11-24, Scott: "easier ways to know where things are in project storage") */
function copyText(t, note) {
  const ok = () => { note.textContent = "📋 Copied: " + t; };
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(ok, () => { note.textContent = t; });
  else { const ta = h("textarea", {}, t); document.body.append(ta); ta.select(); try { document.execCommand("copy"); ok(); } catch (e) { note.textContent = t; } ta.remove(); }
}
async function showWhere() {
  const d = $("#wheredlg"), body = $("#wherebody"), note = $("#wherenote"), p = curProject();
  body.textContent = "⏳"; note.textContent = ""; d.showModal();
  const w = await api(`/api/where?project=${encodeURIComponent(p.id)}`);
  if (!w.ok) { body.textContent = `${w.icon || "⚠️"} ${w.message || "Couldn't find the folder."}`; return; }
  const row = (icon, label, path, which) => h("div", { class: "whererow" },
    h("div", {}, h("b", {}, `${icon} ${label}`)), h("code", { class: "wherepath" }, path),
    h("div", { class: "runbar" },
      h("button", { class: "btn", type: "button", onclick: () => copyText(path, note) }, "📋 Copy path"),
      which ? h("button", { class: "btn", type: "button", onclick: async () => { const r = await api("/api/where/open", { project: p.id, which }); note.textContent = r.message || (r.ok ? "📂 Opened" : "⚠️ Couldn't open it"); } }, "📂 Open") : null));
  body.innerHTML = "";
  body.append(h("p", { class: "note" }, `${p.name}: ${w.files} files · ${w.mb} MB`),
    row("📁", "Project folder", w.folder, "folder"), row("🖼", "Pictures", w.pictures, "pictures"),
    row("📝", "Documents", w.docs, "docs"), row("🎨", "Gallery copies (Image Studio)", w.gallery, "gallery"),
    w.backup ? h("p", { class: "note" }, `🗄 Old hidden copy kept as a backup: ${w.backup}`) : null);
}
$("#projwhere").onclick = () => showWhere();
function paintWaiting(n) {
  const c = $("#waiting"); c.hidden = !n; c.textContent = n ? `✋ ${n}` : "";
  c.setAttribute("aria-label", n ? `${n} change${n === 1 ? "" : "s"} waiting for your OK` : "");
}
$("#waiting").onclick = () => { store.set("wbtab", "code"); if (view !== "start") { trail.push(view); view = "start"; } render(); };
/* 👉 a link with #yours=… opens the ✋ list by itself (2026-11-25), so Scott lands on the glowing button */
/* 👉 #yours=rebuild:<project>:<shot> (2026-11-25, Scott: "walk me through with my glowing circle") — opens the project,
   then glows one thing at a time: 🎬 Rebuild fold → ⚖️ the rebuild → 🔁 Retry on that shot. A bar says the step; ✕ stops. */
function capWalk(pid) {        /* 👉 #yours=capture[:project] — 🎥 on, then the box glows where he types (Lab capture C2) */
  pid = pid || store.get("project", "");
  if (!pid || !(S.projects || []).some(x => x.id === pid)) pid = (S.projects || [])[0] ? S.projects[0].id : "";
  if (!pid) return;
  store.set("project", pid);
  store.set("ctypes." + pid, { ids: ["capture"], manual: true }); store.set("wbtab", "agent");
  trail = []; view = "start"; render();
  let tries = 0;
  const t = setInterval(() => { const box = $("#agtask");
    if (box) { clearInterval(t); box.classList.add("yours"); const sb = $("#agstart"); if (sb) sb.classList.remove("yours");
      /* live 2026-11-25: an old picture prompt left in the box became the capture request — start empty, keep the old
         words (agtask.prev.<project>) so nothing is lost */
      if (box.value.trim()) { store.set("agtask.prev." + pid, box.value); store.set("agtask." + pid, ""); box.value = ""; }
      box.placeholder = "🎥 Say what to film — e.g. 3 phone shots and a 10 second clip of this project's page";
      box.scrollIntoView({ block: "center", behavior: "smooth" }); box.focus();
      history.replaceState(history.state, "", location.pathname + location.search); }
    else if (++tries > 40) clearInterval(t); }, 250);
}
function rebuildWalk(m) {
  const pid = m[1], shot = +m[2] || 1;
  store.set("project", pid); trail = []; view = "start"; render();
  const bar = h("div", { class: "rbwalk", role: "status", "aria-live": "polite", style: "position:fixed;left:50%;bottom:16px;transform:translateX(-50%);max-width:min(94vw,680px);z-index:2147483000;display:flex;gap:.7rem;align-items:center;padding:.75rem 1rem;background:#0d1520;color:#e8dfc8;border:3px solid #e2c56e;border-radius:14px;font:600 1.188rem/1.4 system-ui,sans-serif" });
  const txt = h("span", {}), x = h("button", { type: "button", "aria-label": "Stop the walk-through", style: "min-width:44px;min-height:44px;border-radius:10px;border:1px solid #e2c56e;background:transparent;color:#e8dfc8;font-size:1.25rem" }, "✕");
  bar.append(txt, x); document.body.append(bar);
  let cur = null, done = false, tries = 0;
  const glow = e => { if (cur && cur !== e) cur.classList.remove("yours"); if (e && e !== cur) { e.classList.add("yours"); e.scrollIntoView({ block: "center", behavior: "smooth" }); } cur = e; };
  const stop = () => { clearInterval(t); glow(null); bar.remove(); history.replaceState(history.state, "", location.pathname + location.search); };
  x.onclick = stop;
  const t = setInterval(() => {
    if (done) return;
    const fold = $("#wbrebuild");
    const row = [...document.querySelectorAll(".rbbox .trow")].find(r => r.textContent.startsWith(`Shot ${shot} ·`));
    const retry = row && [...row.querySelectorAll("button")].find(b => b.textContent.includes("Retry"));
    const pick = fold && fold.open && [...fold.querySelectorAll(".rbbox button")].find(b => b.textContent.startsWith("⚖️"));
    if (retry) { txt.textContent = `👉 Step 3 of 3 — tap 🔁 Retry this shot on shot ${shot} ($0)`; glow(retry);
      if (!retry.__w) { retry.__w = 1; retry.addEventListener("click", () => { done = true; glow(null); txt.textContent = "✅ Done — shot " + shot + " is being re-made. Watch 🤖 Make, then ⚖️ again to look."; setTimeout(stop, 9000); }); } }
    else if (pick) { txt.textContent = "👉 Step 2 of 3 — tap the ⚖️ rebuild to open it"; glow(pick); }
    else if (fold) { txt.textContent = "👉 Step 1 of 3 — tap 🎬 Rebuild a video with my cast"; glow(fold.querySelector("summary")); }
    else { txt.textContent = "⏳ Opening the project…"; if (++tries > 120) { txt.textContent = "⚠️ Couldn't find 🎬 Rebuild in this project — open the project's workbench and try the link again."; glow(null); } }
  }, 400);
}
/* 🎬 #yours=bd:<breakdown>:<scene> (2026-11-25) — Harvest's "Make one like this in the AI Lab": opens his last project,
   📚 Library → 🎞 Video breakdowns → that scene, and glows 🎬 Make one like this. Nothing is made until he taps it. */
function bdWalk(m) {
  const id = m[1], sc = +m[2] || 0, pid = store.get("project");
  const bar = h("div", { class: "rbwalk", role: "status", "aria-live": "polite", style: "position:fixed;left:50%;bottom:16px;transform:translateX(-50%);max-width:min(94vw,680px);z-index:2147483000;display:flex;gap:.7rem;align-items:center;padding:.75rem 1rem;border-radius:14px;background:#0d1520;color:#e8dfc8;border:2px solid #e2c56e;font-size:1.125rem" });
  const txt = h("span", {}), x = h("button", { type: "button", "aria-label": "Stop", style: "min-width:44px;min-height:44px;border-radius:10px;border:1px solid #e2c56e;background:transparent;color:#e8dfc8;font-size:1.25rem" }, "✕");
  bar.append(txt, x); document.body.append(bar);
  let cur = null, opened = false, tries = 0;
  const stop = () => { clearInterval(t); if (cur) cur.classList.remove("yours"); bar.remove(); history.replaceState(history.state, "", location.pathname + location.search); };
  x.onclick = stop;
  if (!pid) { txt.textContent = "👉 Open a project first (🚪 start), then tap the Harvest button again — the scene goes into that project."; trail = []; view = "start"; render(); return; }
  store.set("project", pid); store.set("libopen", true); trail = []; view = "start"; render();
  const t = setInterval(() => {
    const lib = $("#wblib"), fold = $("#libbreakdown");
    const card = document.getElementById(`bd-${id}-${sc}`);
    const mk = card && [...card.querySelectorAll("button")].find(b => b.textContent.startsWith("🎬"));
    if (mk) { if (cur !== mk) { mk.classList.add("yours"); mk.scrollIntoView({ block: "center", behavior: "smooth" }); cur = mk;
        mk.addEventListener("click", () => { txt.textContent = "✅ Started — watch 🤖 Make."; mk.classList.remove("yours"); setTimeout(stop, 6000); }, { once: true }); }
      txt.textContent = `👉 Scene ${sc + 1} — tap 🎬 Make one like this (your cast goes in for the people)`; return; }
    if (lib && fold) { lib.open = true; if (!fold.open) fold.open = true;
      const box = fold.querySelector("#bdbox"); if (box && box.open && !opened) { opened = true; box.open(id, sc); }
      txt.textContent = "⏳ Opening the scene…"; }
    else txt.textContent = "⏳ Opening the project…";
    if (++tries > 120) { txt.textContent = "⚠️ Couldn't open that scene — is Hermes up? Try the button again."; clearInterval(t); }
  }, 400);
}
/* 👉 #yours=ratings[:project] (2026-11-26, Scott: "take me through this and make anything I need to do glow") — checks
   the 2026-11-25 fixes live, one glowing tap at a time: a picture on the 👀 Stage → ✅ Accept → 🎬 Video from it → the
   Steps line must say "First frame: your 🖼 Start from". The AI's own questions glow by themselves on the way. ✕ stops. */
function ratingsWalk(pid) {
  pid = pid || store.get("project", "");
  if (!pid || !(S.projects || []).some(x => x.id === pid)) pid = (S.projects || [])[0] ? S.projects[0].id : "";
  if (pid) { store.set("project", pid);
    const ct = store.get("ctypes." + pid, null);                 /* make sure a typed line makes a 🖼 picture */
    if (!ct || !(ct.ids || []).includes("image")) store.set("ctypes." + pid, { ids: ["image"], manual: true }); }
  trail = []; view = "start"; render();
  const bar = h("div", { class: "rbwalk", role: "status", "aria-live": "polite", style: "position:fixed;left:50%;bottom:16px;transform:translateX(-50%);width:min(94vw,680px);box-sizing:border-box;justify-content:space-between;z-index:2147483000;display:flex;gap:.7rem;align-items:center;padding:.75rem 1rem;background:#0d1520;color:#e8dfc8;border:3px solid #e2c56e;border-radius:14px;font:600 1.188rem/1.4 system-ui,sans-serif" });
  const txt = h("span", {}), x = h("button", { type: "button", "aria-label": "Stop the walk-through", style: "min-width:44px;min-height:44px;border-radius:10px;border:1px solid #e2c56e;background:transparent;color:#e8dfc8;font-size:1.25rem" }, "✕");
  bar.append(txt, x); document.body.append(bar);
  let cur = null, phase = "pick", since = 0, tries = 0;
  const seen = e => !!e && e.getClientRects().length > 0;
  const btnTxt = (t, root) => [...(root || document).querySelectorAll("#main button")].find(b => b.textContent.trim().startsWith(t) && seen(b));
  const anyTxt = t => [...document.querySelectorAll("#main button")].find(b => b.textContent.trim().startsWith(t) && !b.closest("details:not([open])"));
  const glow = e => { if (cur && cur !== e) cur.classList.remove("yours"); if (e && e !== cur) { e.classList.add("yours"); e.scrollIntoView({ block: "center", behavior: "smooth" }); } cur = e; };
  const stop = () => { clearInterval(t); glow(null); bar.remove(); history.replaceState(history.state, "", location.pathname + location.search); };
  x.onclick = stop;
  const stageTab = () => [...document.querySelectorAll(".wbtabs button")].find(b => b.textContent.includes("Stage") && seen(b));
  const makeTab = () => [...document.querySelectorAll(".wbtabs button")].find(b => b.textContent.includes("Make") && seen(b));
  /* a hidden target on a phone sits on the other tab: glow the tab first */
  const reach = (e, tab, say) => { if (seen(e)) { glow(e); txt.textContent = say; return true; }
    const tb = tab(); if (e && tb) { glow(tb); txt.textContent = say.replace(/^👉 (Step \d of \d) — .*/, "👉 $1 — tap the glowing tab first"); return true; } return false; };
  const t = setInterval(() => {
    const main = $("#main"), text = main ? main.textContent : "";
    if (phase === "video") {                                   /* 🎬 run going: wait for the first-frame line */
      if (text.includes("First frame: your 🖼 Start from")) { phase = "done"; glow(null);
        txt.textContent = "✅ It used your 🖼 Start from as the first frame — fix confirmed. Let the clip finish, then ⭐ it."; setTimeout(stop, 15000); return; }
      const q = document.querySelector(".yours:not(.rbwalk *)");
      txt.textContent = q && q !== cur ? "👉 Answer the glowing question (length / shape / path) — any choice is fine" : "⏳ Watching the 🤖 Make steps for “First frame: your 🖼 Start from”…";
      const mt = makeTab(); if (mt && !seen($("#agstart")) && !q) glow(mt); else if (cur === mt) glow(null);
      if (Date.now() - since > 6 * 60e3) { phase = "done"; glow(null); txt.textContent = "⚠️ No “First frame: your 🖼 Start from” line after 6 min — tell Claude: “video didn't use the Start from”."; }
      return;
    }
    if (phase === "done") return;
    const vid = anyTxt("🎬 Video from it");
    if (vid) {
      if (!vid.__rw) { vid.__rw = 1; vid.addEventListener("click", () => { phase = "video"; since = Date.now(); glow(null); }, { once: true }); }
      reach(vid, stageTab, "👉 Step 3 of 3 — tap 🎬 Video from it (local video is $0; a Venice price card asks before spending)"); return;
    }
    const acc = anyTxt("✅ Accept");
    if (acc) { reach(acc, stageTab, "👉 Step 2 of 3 — ⭐ rate it if you like, then tap the glowing ✅ Accept"); return; }
    const box = $("#agtask");
    if (box) { const st = $("#agstart");
      if (!box.value.trim()) { reach(box, makeTab, "👉 Step 1 of 3 — no picture on the Stage yet: type a picture to make, e.g. “a red fox in snow”"); }
      else { const lab = st && st.textContent.trim();
        if (st && lab.startsWith("▶")) reach(st, makeTab, "👉 Step 1 of 3 — tap ▶ Start to make the picture (local = $0)");
        else { glow(null); txt.textContent = "⏳ Making the picture — the ✅ Accept button glows when it's on the Stage"; } }
      return;
    }
    if (!S.flags || !S.flags.agent) { glow($("#settings")); txt.textContent = "⚠️ The 🤖 Agent is switched off here — tap the glowing ⚙️, switch it on, then open the link again."; return; }
    txt.textContent = "⏳ Opening the project…";
    if (++tries > 120) { txt.textContent = "⚠️ Couldn't find the workbench — open a project and try the link again."; glow(null); }
  }, 500);
}
/* 👉 #yours=labtest[:project] (2026-11-26, Scott: "take me through all the live test steps with glowing buttons") — the
   live test of Lab control + content, one glowing tap at a time. It types the test sentences itself.
   Check: Hermes has the new tools (else a glowing 🔄 restarts its tool service) → Test 1: phone shots → reel (the Lab
   starts the test phone itself) → Test 2: the Lab works a desktop window under his ✋. The AI's own cards glow by
   themselves; the bar says what each tap should show. ✕ stops. */
function labTestWalk(pid) {
  pid = pid || store.get("project", "");
  if (!pid || !(S.projects || []).some(x => x.id === pid)) pid = (S.projects || [])[0] ? S.projects[0].id : "";
  if (!pid) return;
  store.set("project", pid);
  store.set("ctypes." + pid, { ids: ["capture"], manual: true }); store.set("wbtab", "agent");
  trail = []; view = "start"; render();
  const T1 = 'Open Epochron (app dev.scott.horae) on the test phone and take a shot of the month view, then record 8 seconds of it, then put it together as a reel for my portfolio titled "Epochron"';
  const T2 = 'Record 10 seconds of my desktop window titled "AI Lab" while you press Page_Down two times';
  const bar = h("div", { class: "rbwalk", role: "status", "aria-live": "polite", style: "position:fixed;left:50%;bottom:16px;transform:translateX(-50%);width:min(94vw,720px);box-sizing:border-box;justify-content:space-between;z-index:2147483000;display:flex;gap:.7rem;align-items:center;padding:.75rem 1rem;border-radius:14px;background:#0d1520;color:#e8dfc8;border:2px solid #e2c56e;font-size:1.125rem;line-height:1.35;box-shadow:0 6px 24px rgba(0,0,0,.45)" });
  const bst = "min-height:44px;border-radius:10px;border:1px solid #e2c56e;background:#1b2433;color:#e8dfc8;font-size:1.062rem;padding:0 .8rem;white-space:nowrap";
  const txt = h("span", {}), act = h("button", { type: "button", hidden: true, style: bst }, ""),
    x = h("button", { type: "button", "aria-label": "Stop the walk-through", style: bst + ";min-width:44px;font-size:1.25rem" }, "✕");
  bar.append(txt, act, x); document.body.append(bar);
  let cur = null, phase = "check", busy = false, since = Date.now(), filled = "", asked = false, lastCheck = 0, live = [], liveAt = 0, endWhy = "";
  const seen = e => !!e && e.getClientRects().length > 0;
  const glow = e => { if (cur && cur !== e) cur.classList.remove("yours"); if (e && e !== cur) { e.classList.add("yours"); e.scrollIntoView({ block: "center", behavior: "smooth" }); } cur = e; };
  const say = (t, btn, fn) => { txt.textContent = t; if (btn) { act.hidden = false; act.textContent = btn; act.onclick = fn; if (!cur || cur === act) glow(act); } else { act.hidden = true; if (cur === act) glow(null); } };
  const stop = () => { clearInterval(t); glow(null); bar.remove(); history.replaceState(history.state, "", location.pathname + location.search); };
  x.onclick = stop;
  const makeTab = () => [...document.querySelectorAll(".wbtabs button")].find(b => b.textContent.includes("Make") && seen(b));
  const dlg = () => { const d = document.getElementById("askdlg"); return d && d.open ? d : null; };
  const fill = words => { const box = $("#agtask"); if (!box) return false;
    if (filled !== words) { if (box.value.trim() && box.value !== T1 && box.value !== T2) store.set("agtask.prev." + pid, box.value);
      box.value = words; store.set("agtask." + pid, words); box.dispatchEvent(new Event("input", { bubbles: true })); filled = words; }
    return true; };
  const startStep = (n, words, what) => { const box = $("#agtask"), st = $("#agstart");
    if (!box) { say("⏳ Opening the project…"); return; }
    fill(words);
    if (!seen(st)) { const mt = makeTab(); if (mt) { glow(mt); say(`👉 Test ${n} of 2 — tap the glowing 🤖 Make tab`); } return; }
    if (st.textContent.trim().startsWith("▶")) { glow(st); say(`👉 Test ${n} of 2 — ${what}. The words are typed for you: tap the glowing ▶ Start`);
      if (!st.__lt) { st.__lt = 1; st.addEventListener("click", () => { phase = "run" + n; since = Date.now(); asked = false; glow(null); }); } }
    else { glow(null); say("⏳ A run is going — wait for it to finish (or ⏹ Stop it), then ▶ Start glows"); } };
  const t = setInterval(async () => {
    if (busy) return;
    const main = $("#main"), text = main ? main.textContent : "", d = dlg(), dt = d ? d.textContent : "";
    if (phase === "check") {
      if (Date.now() - lastCheck < 4000) return;
      lastCheck = Date.now(); busy = true;
      let c = null; try { c = await api("/api/capture/selfcheck"); } catch (e) {}
      busy = false;
      if (!c || !c.lab) { say("⚠️ This Lab is still the old code — double-click the 🧪 “AI Lab live test” icon on your desktop (it restarts the Lab), then this page comes back by itself."); return; }
      if (!c.connected) { glow($("#settings")); say("⚠️ The Lab isn't connected to Hermes — tap the glowing ⚙️ and switch to connected, then come back."); return; }
      if (!c.hermes) { say(c.hermes_up ? "👉 Check 1 of 1 — Hermes's tool service still runs the old code. Tap the glowing 🔄 (it waits for running work, never kills it)" : "⚠️ Hermes isn't answering — tap 🔄 to restart its tool service",
        "🔄 Restart it for me", async () => { busy = true; glow(null); say("⏳ Restarting Hermes's tool service — up to 2 minutes…");
          let r = null; try { r = await api("/api/capture/restart-hermes", { go: true }); } catch (e) {}
          busy = false; lastCheck = Date.now() + 6000;
          if (!r || !r.ok) say("⚠️ " + ((r && r.message) || "The restart didn't go through") + (r && r.fix ? " 👉 " + r.fix : "") + " — checking again in a moment."); }); return; }
      glow(null); phase = "t1"; return;
    }
    /* live 2026-11-26 (Scott: "I get ran in loops"): ▶ Start stays on during art runs, so "Start shows ▶" never meant
       "finished" — the walk called a running test failed and had him start a 2nd and 3rd run that fought over the
       phone. Now the Lab's own list of working runs decides: old runs are stopped first, one test run at a time. */
    if (Date.now() - liveAt > 1800) { liveAt = Date.now(); busy = true;
      try { const r = await api(`/api/agent/live?project=${encodeURIComponent(pid)}`); live = r.ok ? (r.runs || []) : []; } catch (e) {}
      busy = false; }
    if (phase === "t1" || phase === "t2") {
      const n = phase === "t1" ? 1 : 2;
      if (live.length) { say(`👉 ${live.length} earlier run${live.length > 1 ? "s are" : " is"} still going here and would fight over the phone. Tap the glowing button:`,
        `⏹ Stop ${live.length > 1 ? "them" : "it"} for me`, async () => { busy = true; glow(null); say("⏳ Stopping…");
          for (const x of live) { try { await api("/api/agent/stop", { id: x.id }); } catch (e) {} }
          live = []; liveAt = 0; busy = false; }); return; }
      if (cur === act) glow(null); act.hidden = true;
      startStep(n, n === 1 ? T1 : T2, n === 1 ? "phone shots → one reel (the Lab starts the test phone itself)" : "the Lab works a window on your real desktop"); return;
    }
    if (phase === "run1" || phase === "run2") {
      const n = phase === "run1" ? 1 : 2, age = Date.now() - since;
      const cen = $("#agcensor"), cenBtn = cen && !cen.hidden && cen.querySelector("button.pri");
      if (cenBtn) { since = Date.now(); glow(cenBtn); say("👉 Tap the glowing 🔓 Stay uncensored ⭐ — then the test starts"); return; }
      if (d && dt.includes("Shot plan")) { glow(null); say(n === 1 ? "👉 The plan — its last line must start with 🎞. Tap the glowing ▶ Start ⭐ (once)" : "👉 The plan — one 🖥 desktop step. Tap the glowing ▶ Start ⭐ (once)"); return; }
      if (d && dt.includes("portfolio inbox")) { glow(null); say("👉 The reel is made. Tap “Keep it here for now” (or ✋ Send it to the portfolio inbox — nothing is published)"); return; }
      if (d && dt.includes("real desktop")) { glow(null); say("👉 Tap “I'll tap ✋ Allow in Hermes Needs You — go on”"); return; }
      if (d) { glow(null); say("👉 Answer the glowing card — ⭐ is the safe pick"); return; }
      const wait = [...document.querySelectorAll("#main button.pri")].find(b => /tap to look|tap to answer/.test(b.textContent) && seen(b));
      if (wait) { glow(wait); say("👉 The Lab is waiting for you — tap the glowing gold bar to open its card"); return; }
      if (live.length || age < 8000) {                         /* still working — nothing for him to tap */
        if (cur && cur !== act) glow(null);
        const stg = (live[0] && live[0].stage) || "starting";
        say(n === 1 ? `⏳ Test 1 running — ${stg}. Nothing to tap. (The phone can take 1–3 min to start the first time.)`
                    : `⏳ Test 2 running — ${stg}. Hands off the mouse while the Lab works the window.`);
        return; }
      /* no run working any more → read how it ended, once */
      busy = true; let run = null;
      try { const id = store.get("agrun." + pid, null); const r = id ? await api(`/api/agent/run?id=${encodeURIComponent(id)}`) : null; run = r && r.ok ? r.run : null; } catch (e) {}
      busy = false;
      const why = (run && run.why) || "", all = run ? JSON.stringify(run.steps || []) : "";
      if (n === 1 && why.includes("one reel made")) { phase = "pass1"; return; }
      if (n === 2 && /needs Scott's ✋|✋ card is waiting/.test(all + why)) { phase = "hand"; return; }
      if (n === 2 && /[1-9]\d* clips? in captures/.test(why)) { phase = "pass2"; return; }
      endWhy = (why || "no reason given").slice(0, 220); phase = "fail" + n; return;
    }
    if (phase === "hand") { say("👉 Hermes is asking for your ✋. Open Hermes → ✋ Needs You → tap ✋ Allow (2 h). Then tap this:", "▶ I allowed it — run again", () => { glow(null); phase = "t2"; filled = ""; }); return; }
    if (phase === "fail1" || phase === "fail2") { const n = phase === "fail1" ? 1 : 2;
      say(`⚠️ Test ${n} finished without ${n === 1 ? "a reel" : "a clip"}: ${endWhy} — send Claude a screenshot of this bar. Or:`, `▶ Try test ${n} again`, () => { glow(null); phase = "t" + n; filled = ""; }); return; }
    if (phase === "pass1") { say("✅ Test 1 passed — the reel is in captures/ (👀 Stage shows it). Next: the desktop.", "▶ Next: test 2", () => { glow(null); phase = "t2"; filled = ""; }); return; }
    if (phase === "pass2") { phase = "done"; glow(null); say("🏁 Both tests passed — tell Claude: “lab live test passed”. Look at the clip on the 👀 Stage."); setTimeout(stop, 30000); }
  }, 600);
}
/* 👉 #yours=props[:project] (2026-11-26, Scott pick 1 + "make anything I need to do glow") — live check of the 🕶 props
   warning: 📥 Source → pick the photo with sunglasses → set its job to 👤 Who → the card warns. One glow at a time; ✕ stops. */
function propsWalk(pid) {
  pid = pid || store.get("project", "");
  if (!pid || !(S.projects || []).some(x => x.id === pid)) pid = (S.projects || [])[0] ? S.projects[0].id : "";
  if (pid) store.set("project", pid);
  trail = []; view = "start"; render();
  const bar = h("div", { class: "rbwalk", role: "status", "aria-live": "polite", style: "position:fixed;left:50%;bottom:16px;transform:translateX(-50%);width:min(94vw,680px);box-sizing:border-box;justify-content:space-between;z-index:2147483000;display:flex;gap:.7rem;align-items:center;padding:.75rem 1rem;background:#0d1520;color:#e8dfc8;border:3px solid #e2c56e;border-radius:14px;font:600 1.188rem/1.4 system-ui,sans-serif" });
  const txt = h("span", {}), x = h("button", { type: "button", "aria-label": "Stop the walk-through", style: "min-width:44px;min-height:44px;border-radius:10px;border:1px solid #e2c56e;background:transparent;color:#e8dfc8;font-size:1.25rem" }, "✕");
  bar.append(txt, x); document.body.append(bar);
  let cur = null, tries = 0, done = false;
  const seen = e => !!e && e.getClientRects().length > 0;
  const glow = e => { if (cur && cur !== e) cur.classList.remove("yours"); if (e && e !== cur) { e.classList.add("yours"); e.scrollIntoView({ block: "center", behavior: "smooth" }); } cur = e; };
  const stop = () => { clearInterval(t); glow(null); bar.remove(); history.replaceState(history.state, "", location.pathname + location.search); };
  x.onclick = stop;
  const makeTab = () => [...document.querySelectorAll(".wbtabs button")].find(b => b.textContent.includes("Make") && seen(b));
  const t = setInterval(() => {
    if (done) return;
    const cards = [...document.querySelectorAll(".srcrow .srccard")].filter(c => !c.closest("details:not([open])"));
    const warn = cards.map(c => c.querySelector(".propwarn")).find(Boolean);
    if (warn) { done = true; glow(warn); txt.textContent = "✅ The 👁 spotted it — that warning is the check. Done."; setTimeout(stop, 15000); return; }
    const who = cards.find(c => { const s = c.querySelector("select"); return s && s.value === "who"; });
    if (who) { glow(null);
      const fail = who.querySelector(".propfail");
      txt.textContent = who.textContent.includes("checking for hats") ? "⏳ The 👁 is looking at the photo ($0 — longer if gandalf's card is busy making a picture)…"
        : fail ? "⚠️ " + fail.textContent + " — tell Claude what it says."
        : "⚠️ The 👁 found nothing on that photo. If it does show sunglasses or a hat, tell Claude: “props check found nothing”."; return; }
    const sel = cards.length ? cards[0].querySelector("select") : null;      /* newest photo is first */
    if (sel && seen(sel)) { glow(sel); txt.textContent = "👉 Step 2 of 2 — set this photo's job to 👤 Who in the glowing box"; return; }
    const src = [...document.querySelectorAll("#main button")].find(b => b.textContent.trim().startsWith("📥 Source"));
    if (src) { if (!seen(src)) { const mt = makeTab(); if (mt) { glow(mt); txt.textContent = "👉 Tap the glowing 🤖 Make tab first"; return; } }
      glow(src); txt.textContent = "👉 Step 1 of 2 — tap 📥 Source and pick a photo with sunglasses or a hat (your who-test b.jpg has them)"; return; }
    txt.textContent = "⏳ Opening the project…";
    if (++tries > 120) { txt.textContent = "⚠️ Couldn't find 📥 Source — open a project and try the link again."; glow(null); }
  }, 500);
}
/* 👉 #yours=look[:project] (2026-11-26) — live check of the drawn-Look fix: take the 🖼 Start from off (✕), keep 👤 Who,
   then ▶ Start with the words + Look already in the box. One glow at a time; ✕ on the bar stops. */
function lookWalk(pid) {
  pid = pid || store.get("project", "");
  if (!pid || !(S.projects || []).some(x => x.id === pid)) pid = (S.projects || [])[0] ? S.projects[0].id : "";
  if (pid) store.set("project", pid);
  trail = []; view = "start"; render();
  const bar = h("div", { class: "rbwalk", role: "status", "aria-live": "polite", style: "position:fixed;left:50%;bottom:16px;transform:translateX(-50%);width:min(94vw,680px);box-sizing:border-box;justify-content:space-between;z-index:2147483000;display:flex;gap:.7rem;align-items:center;padding:.75rem 1rem;background:#0d1520;color:#e8dfc8;border:3px solid #e2c56e;border-radius:14px;font:600 1.188rem/1.4 system-ui,sans-serif" });
  const txt = h("span", {}), x = h("button", { type: "button", "aria-label": "Stop the walk-through", style: "min-width:44px;min-height:44px;border-radius:10px;border:1px solid #e2c56e;background:transparent;color:#e8dfc8;font-size:1.25rem" }, "✕");
  bar.append(txt, x); document.body.append(bar);
  let cur = null, tries = 0, started = false;
  const seen = e => !!e && e.getClientRects().length > 0;
  const glow = e => { if (cur && cur !== e) cur.classList.remove("yours"); if (e && e !== cur) { e.classList.add("yours"); e.scrollIntoView({ block: "center", behavior: "smooth" }); } cur = e; };
  const stop = () => { clearInterval(t); glow(null); bar.remove(); history.replaceState(history.state, "", location.pathname + location.search); };
  x.onclick = stop;
  const makeTab = () => [...document.querySelectorAll(".wbtabs button")].find(b => b.textContent.includes("Make") && seen(b));
  const t = setInterval(() => {
    if (started) { const st = $("#agstart");
      if (st && st.textContent.trim().startsWith("▶")) { glow(null); txt.textContent = "✅ Made — tell Claude “look done” and I'll judge it."; setTimeout(stop, 20000); started = false; }
      else txt.textContent = "⏳ Making it — the Steps should say “🎨 … charcoal drawing”…";
      return; }
    const cards = [...document.querySelectorAll(".srcrow .srccard")].filter(c => !c.closest("details:not([open])"));
    const startCard = cards.find(c => { const s = c.querySelector("select"); return s && s.value === "start"; });
    if (startCard) { const b = [...startCard.querySelectorAll("button")].find(b => b.textContent.trim() === "✕");
      if (b && seen(b)) { glow(b); txt.textContent = "👉 Step 1 of 2 — tap the glowing ✕ to take the 🖼 Start from off (it stays in the Pool)"; return; }
      const mt = makeTab(); if (mt) { glow(mt); txt.textContent = "👉 Tap the glowing 🤖 Make tab first"; return; } }
    const box = $("#agtask"), st = $("#agstart");
    if (box && st) {
      if (!box.value.trim()) { glow(box); txt.textContent = "👉 Type the picture again (e.g. Mara at a night market holding a paper lantern) — your Look chips stay"; return; }
      if (!seen(st)) { const mt = makeTab(); if (mt) { glow(mt); txt.textContent = "👉 Tap the glowing 🤖 Make tab first"; return; } }
      glow(st); txt.textContent = "👉 Step 2 of 2 — tap the glowing ▶ Start (same words, same Look, b.jpg as 👤 Who)";
      if (!st.__lw) { st.__lw = 1; st.addEventListener("click", () => { started = true; glow(null); }, { once: true }); }
      return; }
    txt.textContent = "⏳ Opening the project…";
    if (++tries > 120) { txt.textContent = "⚠️ Couldn't find the workbench — open test 3 and try the link again."; glow(null); }
  }, 500);
}
async function openYours() {                 /* opens the row's project (past the 🚪 start screen), then the ✋ list */
  const lw = /yours=look(?::([\w-]+))?/.exec(location.hash || "");
  if (lw) { lookWalk(lw[1]); return; }
  const pw = /yours=props(?::([\w-]+))?/.exec(location.hash || "");
  if (pw) { propsWalk(pw[1]); return; }
  const rt = /yours=ratings(?::([\w-]+))?/.exec(location.hash || "");
  if (rt) { ratingsWalk(rt[1]); return; }
  const lt = /yours=labtest(?::([\w-]+))?/.exec(location.hash || "");
  if (lt) { labTestWalk(lt[1]); return; }
  const cap = /yours=capture(?::([\w-]+))?/.exec(location.hash || "");
  if (cap) { capWalk(cap[1]); return; }
  const bd = /yours=bd:(bd-[0-9a-f]{16}):(\d+)/.exec(location.hash || "");
  if (bd) { bdWalk(bd); return; }
  const rb = /yours=rebuild:([\w-]+):(\d+)/.exec(location.hash || "");
  if (rb) { rebuildWalk(rb); return; }
  const m = /yours=\w+:([\w-]+)/.exec(location.hash || "");
  if (m) { try { const r = await api("/api/review"); const it = (r.held || []).find(x => x.id === m[1]);
    if (it && it.project) { store.set("project", it.project); trail = []; view = "start"; render(); } } catch (e) {} }
  let tries = 0; const t = setInterval(() => { const w = $("#waiting");
  if (w && !w.hidden) { clearInterval(t); w.click(); } else if (++tries > 40) clearInterval(t); }, 250); }
function newProject() {
  const d = $("#newproj"); $("#pname").value = ""; $("#psens").checked = false;
  d.onclose = async () => {
    if (d.returnValue !== "ok" || !$("#pname").value.trim()) return;
    const r = await api("/api/projects", { name: $("#pname").value, sensitive: $("#psens").checked });
    if (r.ok) { S.projects.push(r.project); store.set("project", r.project.id);
      if (C.tree) { await api("/api/guided/content/auto", { key: "lab:" + r.project.id, name: r.project.name }); await loadContent(); }
      render(); }
  };
  d.returnValue = "";                                   /* Esc must never reuse an earlier "ok" */
  d.onclick = (e) => { if (e.target === d) d.close("cancel"); };   /* tap outside the box = close */
  d.showModal();
}

/* ---------- ⚙️ Settings → 🔑 Keys (2026-11-23) ----------
   Standalone: keys go to the OS keyring, else ~/.config/ailab/keys.env (owner-only). Never shown back; Test = list models.
   Connected: Hermes holds every hosted key (Vault) — this page shows Hermes's answer and links to its Settings. */
/* ---------- ⚙️ Settings → 📂 Folder access (Scott 2026-11-28: "grant ailab access to folders and files") ----------
   👁 read = look + copy · ✏️ read + write = new files go straight in; changing or deleting an existing file waits for
   your ✅ in 📋 Review (backup / trash kept 30 days). ERASMUS + bot folders stay 👁. Only this panel changes the list. */
function accessPanel() {
  const list = h("div", {}), logBox = h("div", { class: "note" }), msg = h("p", { class: "note" });
  const say = (t, bad) => { msg.textContent = t; msg.style.color = bad ? "var(--bad, inherit)" : ""; };
  const ICON = { grant: "➕", mode: "🔁", revoke: "✖", find: "🔎", list: "📄", pull: "📥", write_new: "✏️", change_asked: "✋",
    delete_asked: "✋🗑", deleted: "🗑", applied: "✅" };
  const draw = async () => {
    const r = await api("/api/access");
    list.replaceChildren(); logBox.replaceChildren();
    if (!r.ok) { say("✗ " + (r.message || r.code), true); return; }
    if (!(r.grants || []).length) list.append(h("p", { class: "note" }, "No folders shared yet. The Lab can still read its own projects and your linked code (🔗 hermes, ailab)."));
    (r.grants || []).forEach(g => {
      const rw = g.mode === "readwrite";
      const flip = h("button", { class: "btn", type: "button", disabled: g.locked, title: g.locked ? "ERASMUS / bot folders stay read only" : "",
        onclick: async () => { const x = await api("/api/access", { op: "mode", name: g.name, mode: rw ? "read" : "readwrite" });
          x.ok ? draw() : say("✗ " + (x.message || x.code), true); } }, rw ? "👁 Make read only" : "✏️ Allow changes");
      const rm = h("button", { class: "btn", type: "button", onclick: async () => {
        const x = await api("/api/access", { op: "remove", name: g.name }); x.ok ? (say(`✖ ${g.name} no longer shared.`), draw()) : say("✗ " + (x.message || x.code), true); } }, "✖ Stop sharing");
      list.append(h("div", { class: "keyrow" },
        h("div", {}, h("b", {}, `📂 ${g.name}`), h("div", { class: "note" }, g.path)),
        h("div", { class: "st" }, rw ? "✏️ Lab can read and change — changes & deletes wait for your ✅" : "👁 Lab can read and copy" + (g.locked ? " · 🔒 always" : "")),
        h("div", { class: "acts" }, flip, rm)));
    });
    const rows = (r.log || []).slice(0, 12);
    if (rows.length) {
      const d = h("details", {}, h("summary", {}, `🧾 What the Lab did (${rows.length} latest)`));
      rows.forEach(x => d.append(h("div", {}, `${ICON[x.action] || "•"} ${new Date(x.at * 1000).toLocaleString()} · ${x.folder || ""} ${x.path || ""}`)));
      logBox.append(d);
    }
  };
  const path = h("input", { type: "text", placeholder: "Folder path, e.g. ~/Pictures/art", "aria-label": "Folder path", autocomplete: "off", spellcheck: "false" });
  const mode = h("select", { "aria-label": "Access" }, h("option", { value: "readwrite" }, "✏️ Read + write ⭐"), h("option", { value: "read" }, "👁 Read only"));
  const add = h("button", { class: "btn pri", type: "button", onclick: async () => {
    if (!path.value.trim()) { say("Type the folder path first.", true); path.focus(); return; }
    add.disabled = true; const x = await api("/api/access", { op: "add", path: path.value, mode: mode.value }); add.disabled = false;
    if (!x.ok) { say("✗ " + (x.message || x.code), true); return; }
    path.value = ""; say(`✅ Shared ${x.grant.path} as 📂 ${x.grant.name}.` + (x.grant.note ? " " + x.grant.note : "")); draw();
  } }, "➕ Share folder");
  const box = h("details", { open: true }, h("summary", {}, h("b", {}, "📂 Folder access")),
    h("p", { class: "note" }, "Pick folders the Lab may use. ✏️ = new files go straight in; changing or deleting a file waits for your ✅ in 📋 Review (undo for 30 days)."),
    h("div", { class: "keyrow" }, path, mode, add), msg, list, logBox);
  draw();
  return box;
}

function settingsView() {
  const box = h("div", { class: "keys" }, h("h2", {}, "⚙️ Settings"), accessPanel(), h("h3", {}, "🔑 Keys"), h("p", { class: "note", id: "keysnote" }, "⏳"));
  api("/api/keys").then(k => {
    const note = $("#keysnote");
    if (k.mode === "connected") {
      note.textContent = "🔌 Connected: Hermes holds every hosted key in its Vault and makes the calls. Add or rotate keys in Hermes.";
      const hu = (homeUrl() || reachable("http://127.0.0.1:8780/")).replace(/\/$/, "");      // Hermes dashboard default port is 8780
      box.append(h("p", {}, h("a", { class: "btn pri", href: hu + "/#aikeys", target: "_blank", rel: "noopener" }, "Open Hermes → Settings → API keys"),
        " ", h("span", { class: "note" }, "Paste the key there, Save, then switch the provider on. Come back and reload this page.")));
      if (k.note) box.append(h("p", { class: "note" }, k.note));
      (k.providers || []).forEach(p => box.append(h("div", { class: "keyrow" },
        h("div", {}, h("b", {}, `${p.icon} ${p.id}`)),
        h("div", { class: "st" }, !p.listed ? "⏸ Off in Hermes, or no key yet — turn it on in Hermes → Settings → API keys" : p.set ? `✅ key in Hermes · ${p.models.length} model${p.models.length === 1 ? "" : "s"}` : "⛔ no key in Hermes",
          ["qwen", "kimi", "gemini"].includes(p.id) ? h("div", {}, "⚠️ Goes straight to " + ({qwen: "Alibaba", kimi: "Moonshot", gemini: "Google"})[p.id] + " — not the private (no-data-kept) 🌐 OpenRouter route. 🔒 strict filters.") : null),
        h("div", { class: "acts" }))));
      return;
    }
    note.textContent = k.store && k.store.keyring ? "Keys are saved in your OS keyring (service “ailab”). They are never shown back."
      : `No OS keyring found — keys are saved owner-only in ${k.store ? k.store.file : "keys.env"}. They are never shown back.`;
    const SRC = { keyring: "✅ in OS keyring", file: "✅ in keys.env", environment: "✅ from the environment", none: "⛔ not set" };
    (k.providers || []).forEach(p => {
      const inp = h("input", { type: "password", autocomplete: "off", spellcheck: "false", placeholder: p.set ? "Paste a new key to replace it" : "Paste the key", "aria-label": `${p.id} key` });
      const st = h("div", { class: "st" }, SRC[p.source] || p.source), msg = h("div", { class: "msg" }, p.problem || "");
      const say = (t, bad) => { msg.textContent = t; msg.style.color = bad ? "var(--bad, inherit)" : ""; };
      const save = h("button", { class: "btn pri", type: "button", onclick: async () => {
        if (!inp.value.trim()) { say("Paste the key first.", true); inp.focus(); return; }
        save.disabled = true; say("Saving…");
        const r = await api("/api/keys/set", { provider: p.id, key: inp.value }); inp.value = "";
        save.disabled = false;
        if (!r.ok) { say("✗ " + (r.message || r.code || r.status), true); return; }
        st.textContent = SRC[r.source]; say(`Saved to the ${r.source === "file" ? "key file" : "OS keyring"}. Press Test to check it.`);
      } }, "💾 Save");
      const test = h("button", { class: "btn", type: "button", onclick: async () => {
        test.disabled = true; say("Testing — asking the provider for its model list…");
        const r = await api("/api/keys/test", { provider: p.id }); test.disabled = false;
        say(r.ok ? `✅ Works — ${r.models} models listed.` : "✗ " + (r.message || r.code || r.status), !r.ok);
      } }, "🧪 Test");
      const rm = h("button", { class: "btn", type: "button", onclick: async () => {
        rm.disabled = true; const r = await api("/api/keys/remove", { provider: p.id }); rm.disabled = false;
        if (r.ok) { st.textContent = SRC.none; say((r.removed || []).length ? `Removed from ${r.removed.join(" and ")}.` : "Nothing stored by the Lab to remove (an environment variable stays yours)."); }
        else say("✗ " + (r.message || r.code), true);
      } }, "🗑 Remove");
      box.append(h("div", { class: "keyrow" }, h("div", {}, h("b", {}, `${p.icon} ${p.id}`), st, h("div", { class: "st" }, p.env)),
        inp, h("div", { class: "acts" }, save, test, rm), msg));
    });
  });
  return [box, pictureRouteBox(), videoPathsBox(), proofBox()];
}
/* 🏠 Picture route (local pictures M3, 2026-11-24, Scott 1): local-first (gandalf's card, $0) or Venice-first.
   Saved in <lab home>/picture_route.json; a picture_first line in the config file overrides it (shown here). */
function pictureRouteBox() {
  const box = h("section", { class: "keys", "aria-label": "Picture route" }, h("h3", {}, "🖼 Pictures: which side first"),
    h("p", { class: "note" }, "🏠 Local = the 5 models on gandalf's graphics card ($0, nothing leaves the house). 🌐 Venice = online, uses the Venice key in Hermes. If the first side can't make the picture, the other side tries once."));
  const msg = h("p", { class: "note", role: "status" }, "⏳");
  let paint = () => {};
  const mk = (v, label) => h("button", { class: "btn", type: "button", "data-v": v, "aria-pressed": "false", onclick: async () => {
    msg.textContent = "Saving…"; paint(await api("/api/picture_first", { first: v }));
  } }, label);
  const bl = mk("local", "🏠 Local first"), bv = mk("venice", "🌐 Venice first");
  /* ⚡ speed (2026-11-25, Scott 1): fast = Hyper 8-step add-on, measured ~15 s vs ~30 s, same look. Local SDXL models only. */
  const smsg = h("p", { class: "note", role: "status" }, "");
  const sk = (v, label) => h("button", { class: "btn", type: "button", "data-s": v, "aria-pressed": "false", onclick: async () => {
    smsg.textContent = "Saving…"; paint(await api("/api/picture_first", { speed: v }));
  } }, label);
  const bf = sk("fast", "⚡ Fast (~15 s)"), bq = sk("full", "🎨 Full (~30 s)");
  paint = (r) => {
    if (!r.ok) { msg.textContent = "⚠️ " + (r.message || r.code || "Couldn't load the picture route"); return; }
    [bl, bv].forEach(b => { const on = b.dataset.v === r.first; b.className = on ? "btn pri" : "btn"; b.setAttribute("aria-pressed", String(on)); });
    msg.textContent = r.cfg ? `The Lab's config file says “${r.cfg}” — that wins over this switch.`
      : r.first === "local" ? "Now: 🏠 local first, 🌐 Venice if the card can't." : "Now: 🌐 Venice first, 🏠 local if Venice can't.";
    [bf, bq].forEach(b => { const on = b.dataset.s === r.speed; b.className = on ? "btn pri" : "btn"; b.setAttribute("aria-pressed", String(on)); });
    smsg.textContent = r.cfg_speed ? `The Lab's config file says “${r.cfg_speed}” — that wins over this switch.`
      : r.speed === "fast" ? "Now: ⚡ fast on gandalf's photo, anime and drawn models (FLUX.2 Klein is already fast)."
      : "Now: 🎨 full settings — slower, the most steps.";
  };
  box.append(h("div", { class: "acts" }, bl, " ", bv), msg,
    h("h3", {}, "⚡ Local picture speed"), h("div", { class: "acts" }, bf, " ", bq), smsg);
  api("/api/picture_first").then(paint);
  return box;
}
/* 🛤 Video paths (2026-11-24, Scott: "plan for other paths … so as future methods are found they can be added as a
   switch/toggle"): every way the Lab can make a video, each switched on/off, one ⭐ default. New paths show up here
   by themselves (added in <lab home>/video_paths.json or in code). */
/* 🧪 U6 (2026-12-01): the weekly proof — six small jobs, one per lane, every week; this week vs last, ▶ Run now. */
function proofBox() {
  const box = h("section", { class: "keys", "aria-label": "Weekly proof" }, h("h3", {}, "🧪 Weekly proof"),
    h("p", { class: "note" }, "Six small jobs — one per kind of work — run by themselves each week, so you hear about a break before you need it."));
  const body = h("div", {}, h("p", { class: "note" }, "⏳")), note = h("span", { class: "note", role: "status" });
  const mark = v => v === true ? "✅" : v === false ? "❌" : v === null ? "⏭" : "·";
  const paint = r => {
    if (!r.ok) { body.replaceChildren(h("p", {}, "⚠️ " + (r.message || "Couldn't load the weekly proof"))); return; }
    const s = r.settings || {};
    body.replaceChildren(
      h("p", { class: "st" }, `${s.on ? "On" : "Off"} · ${String(s.day || "sun").toUpperCase()} ${s.hour ?? 3}:00 · cap $${(s.cap_usd ?? 0.5).toFixed(2)} a week · ${r.week ? "latest " + r.week + " ($" + (r.usd_week ?? 0) + ")" : "not run yet"}`),
      (r.regressions || []).length ? h("p", { class: "note", style: "color:var(--accent)" }, "✋ Broke since last week: " + r.regressions.map(x => `${x.label} — ${x.why}`).join(" · ")) : "",
      h("ul", { style: "list-style:none;padding:0;margin:4px 0" }, ...(r.table || []).map(t => h("li", { style: "padding:6px 0;border-bottom:1px solid var(--line);display:flex;gap:8px;align-items:center" },
        /* 2026-12-02 Argus look: ↻ sat wherever the text wrapped (left, middle, right per row) — now its own column on the right */
        h("div", { style: "flex:1;min-width:0" }, h("b", {}, `${t.icon} ${t.label} `), h("span", { title: "last 8 weeks" }, (t.last8 || []).map(mark).join(" ")), " ",
        h("span", { class: "note" }, t.now ? `${mark(t.now.ok)} ${t.now.why} · ${t.now.secs}s · $${t.now.usd}` : "not run"),
        t.now && (t.now.tail || []).length ? h("details", {}, h("summary", { class: "note" }, "what happened"), h("ol", { class: "note" }, ...t.now.tail.map(x => h("li", {}, x)))) : ""),
        h("button", { class: "btn", type: "button", style: "flex:none", title: `Run only the ${t.label} proof again`, "aria-label": `Run only the ${t.label} proof again`,
          onclick: async e => { const x = await api("/api/proof/run", { only: [t.id] }); e.target.textContent = x.ok ? "⏳ running…" : "⚠️ busy"; } }, "↻")))),
      h("div", { class: "acts" }, h("button", { class: "btn pri", type: "button", disabled: r.running,
        onclick: async () => { const x = await api("/api/proof/run", {}); note.textContent = x.ok ? "🧪 Running — one job after another, about 15–30 minutes. Come back later." : `${x.icon || "⚠️"} ${x.message || "Didn't start."}`; } },
        r.running ? "⏳ Running…" : "▶ Run now"), note));
  };
  box.append(body);
  api("/api/proof").then(paint);
  return box;
}
/* ☁️ U5.3 (2026-12-01): rented-GPU readiness under its path — which host has a key, both caps, and the Hermes 🔑 Keys
   row (sign-up button, steps, key page link, ✔ Test key) one tap away. The Lab never sees the key. */
function rentBox() {
  const box = h("div", { class: "note" }, "⏳ Asking Hermes about rented graphics cards…");
  api("/api/rent_status").then(r => {
    /* no hermes_url set (the usual case on gandalf) → Hermes's own dashboard on this machine, port 8780 */
    const base = (homeUrl() || `${location.protocol}//${location.hostname}:8780`).replace(/\/+$/, "");
    const link = (hash, label) => base ? h("a", { class: "btn", href: base + "/" + hash, target: "_blank", rel: "noopener" }, label) : h("span", { class: "note" }, "(open Hermes → Settings → 🔑 Keys)");
    if (!r.ok || !r.connected) { box.replaceChildren("🔌 Rented graphics cards go through Hermes — switch the Lab to connected mode."); return; }
    if (!r.hosts) { box.replaceChildren("⚠️ Hermes didn't answer about renting (restart hermes-mcp after an update)."); return; }
    const c = r.caps || {};
    box.replaceChildren(
      h("div", {}, "🔑 " + (r.why || (r.ready ? "A rental key is saved." : "No rental key yet."))),
      h("ul", {}, ...r.hosts.map(x => h("li", {}, `${x.key_set ? "✅" : "○"} ${x.label}${x.adult_ok ? " — terms allow adult art" : " — safe work only"} · ${x.usd_hr_4090 == null ? "price shows in your account" : "about $" + x.usd_hr_4090 + "/hour"} `,
        link(x.keys_hash, x.key_set ? "🔑 Open / ✔ Test key ↗" : "🔑 Add the key — steps inside ↗")))),
      h("div", {}, `💲 Today ${"$"}${c.day_used ?? 0} of ${"$"}${c.day_cap ?? 10} paid cloud · this month ${"$"}${c.month_used ?? 0} of ${"$"}${c.month_cap ?? 50} rent.`));
  });
  return box;
}
function videoPathsBox() {
  const box = h("section", { class: "keys", "aria-label": "Video paths" }, h("h3", {}, "🎬 Video paths"),
    h("p", { class: "note" }, "Ways the Lab can make your videos. Switch each on or off; ⭐ is used when you don't pick. The ones that are on show up on the \"Start from?\" card."));
  const list = h("div", {}, h("p", { class: "note" }, "⏳"));
  box.append(list);
  const paint = (r) => {
    if (!r.ok) { list.replaceChildren(h("p", {}, "⚠️ " + (r.message || r.code || "Couldn't load the video paths"))); return; }
    list.replaceChildren(...r.paths.map(pa => {
      /* 🔒 2026-11-24 (Scott: "keep 14B model off by default. takes an unlock button to use"): a locked path can't be
         switched on or made default until Unlock is pressed; Lock again switches it back off. */
      const shut = pa.locked && !pa.unlocked;
      const on = h("input", { type: "checkbox", checked: pa.on, disabled: shut, "aria-label": `Use ${pa.label}` });
      on.onchange = async () => paint(await api("/api/video_paths", { id: pa.id, on: on.checked }));
      const star = h("button", { class: "btn" + (pa.star ? " pri" : ""), type: "button", disabled: pa.star || shut, "aria-pressed": pa.star ? "true" : "false",
        onclick: async () => paint(await api("/api/video_paths", { star: pa.id })) }, pa.star ? "⭐ Default" : "Make default");
      const lock = !pa.locked ? null : h("button", { class: "btn" + (shut ? " pri" : ""), type: "button", "aria-pressed": shut ? "false" : "true",
        onclick: async () => paint(await api("/api/video_paths", { id: pa.id, unlock: shut })) }, shut ? "🔓 Unlock" : "🔒 Lock again");
      return h("div", { class: "keyrow" }, h("label", { class: "chk" }, on, " ", h("b", {}, (shut ? "🔒 " : "") + pa.label)),
        h("div", { class: "st" }, (shut ? "Locked — off until you press Unlock. " : "") + pa.what + (pa.kind === "rented" ? "" : (pa.model ? ` · model ${pa.model}` : "")) + (pa.why ? ` — ${pa.why}` : ""),
          pa.kind === "rented" ? rentBox() : null),   /* inside the text column — as its own child it squeezed the row to one letter wide (U6.5 live) */
        h("div", { class: "acts" }, ...[lock, star].filter(Boolean)));
    }));
  };
  api("/api/video_paths").then(paint);
  return box;
}

/* ---------- 📝 Prompt builder (2026-11-24 M4) ----------
   Idea → ✨ draft (a model, uses his memory + the project's latest handoff) or 📄 plain template (free) → he edits →
   🤖 Lab agent (small) or ✳️ Claude (big: queues Module 0 as a night AUDIT + gives a continue line). He picks. */
function promptView() {
  if (!S.flags.prompt) return [offCard("prompt", "📝", "Prompt builder", "the Prompt builder build (M4)")];
  const p = curProject();
  const box = h("div", { class: "keys" }, h("h2", {}, "📝 Turn an idea into a build prompt"));
  const idea = h("textarea", { id: "pbidea", placeholder: "💡 What do you want built? (plain words)", "aria-label": "Your idea",
    style: "width:100%;min-height:110px", oninput: e => store.set("pbidea", e.target.value) });
  idea.value = store.get("pbidea", "");
  const repoSel = h("select", { "aria-label": "Which program" }, h("option", { value: "" }, "📁 Which program? (optional)"));
  const provs = S.providers.filter(x => !x.off && (!p.sensitive || x.local));
  /* 2026-11-24: the prompt writer is its own pick — default = the strongest 🎨 fewer-limits model (Settings: prompt_writer).
     The 🤖 Lab agent keeps its own coder model. */
  const W = S.prompt_writer || [];
  const pickProv = store.get("pbprov", "") || W[0] || "";
  const prov = provs.find(x => x.id === pickProv) ? pickProv : provs.find(x => x.id === store.get("provider", "")) ? store.get("provider") : (provs[0] || {}).id;
  const provSel = h("select", { "aria-label": "Provider", onchange: e => { store.set("pbprov", e.target.value); render(); } },
    provs.map(x => h("option", { value: x.id, selected: x.id === prov }, `${x.icon} ${x.id}`)));
  const modelSel = h("select", { "aria-label": "Model that writes the prompt", onchange: e => store.set("pbmodel." + prov, e.target.value) }, h("option", {}, "⏳"));
  if (prov) api(`/api/models?provider=${encodeURIComponent(prov)}&project=${encodeURIComponent(p.id)}`).then(r => {
    modelSel.innerHTML = ""; if (!r.ok) { modelSel.append(h("option", { value: "" }, r.message || "no models")); return; }
    const writer = W[0] === prov && r.models.includes(W[1]) ? W[1] : "";
    const want = store.get("pbmodel." + prov, writer || r.models[0]);
    r.models.forEach(m => modelSel.append(h("option", { value: m, selected: m === want }, (m === writer ? "✍️ " : "") + mlabel(r, m))));
  });
  const agentProv = store.get("provider", "") || prov, agentModel = () => store.get("model." + agentProv, "");
  const msg = h("p", { class: "note", role: "status" });
  const say = t => { msg.textContent = t; };
  const out = h("textarea", { id: "pbout", "aria-label": "The build prompt — edit it freely", style: "width:100%;min-height:340px;font-family:inherit",
    oninput: e => store.set("pbout", e.target.value) });
  out.value = store.get("pbout", "");
  const hint = h("div", { class: "hint", hidden: !out.value });
  let size = store.get("pbsize", null);
  const paintHint = () => { hint.hidden = !out.value; hint.replaceChildren(size ? (size.size === "big"
    ? `💡 Looks big (${size.why}) — ✳️ Claude suggested.` : `💡 Looks small (${size.why}) — 🤖 Lab agent suggested.`) : "", copyRow); };
  const copyRow = h("span", {});
  const got = (r) => { if (!r.ok) { say("✗ " + (r.message || r.code)); return; }
    out.value = r.md; store.set("pbout", r.md); size = { size: r.size, why: r.why }; store.set("pbsize", size); paintHint();
    say((r.fallback ? "⚠️ The model didn't follow the format — here is the plain template instead. " : "✅ Draft ready — change anything, then send. ")
      + (r.writer ? `✍️ ${r.writer}${(r.skipped || []).length ? ` (${r.skipped.join(", ")} couldn't answer)` : ""} · ` : "")
      + (r.usd ? `$${r.usd.toFixed(4)}` : "") + ((r.memory_used || []).length ? ` · 🧠 used: ${r.memory_used.join(", ")}` : "")); };
  const draftB = h("button", { class: "btn pri", type: "button", onclick: async () => {
    if (!idea.value.trim()) { say("Type your idea first."); idea.focus(); return; }
    draftB.disabled = true; say("⏳ Writing your build prompt…");
    got(await api("/api/prompt/draft", { idea: idea.value, repo: repoSel.value, project: p.id, provider: prov, model: modelSel.value }));
    draftB.disabled = false;
  } }, "✨ Write it");
  const plainB = h("button", { class: "btn", type: "button", onclick: async () => {
    if (!idea.value.trim()) { say("Type your idea first."); idea.focus(); return; }
    got(await api("/api/prompt/plain", { idea: idea.value, repo: repoSel.value }));
  } }, "📄 Plain template (free)");
  const send = (target) => async () => {
    if (!out.value.includes("## Module 0")) { say("The prompt needs a “## Module 0” (the audit + gate)."); return; }
    await ctypesLoad();
    const tst = store.get("ctypes." + p.id, { ids: [], manual: false });
    const r = await api("/api/prompt/send", { md: out.value, target, repo: repoSel.value, project: p.id, ctypes: tst.manual ? tst.ids : ctypeGuess(idea.value),
      provider: target === "lab" && agentModel() ? agentProv : prov, model: target === "lab" && agentModel() ? agentModel() : modelSel.value });
    if (!r.ok) { say("✗ " + (r.message || r.code)); return; }
    if (target === "lab") { store.set("agrun." + p.id, r.run.id); say(`🤖 Lab agent started on Module 0 · saved ${r.file}`); go("agent"); return; }
    const line = h("input", { type: "text", readonly: true, value: r.continue, "aria-label": "Continue line", style: "width:100%" });
    const cp = h("button", { class: "btn", type: "button", onclick: () => { navigator.clipboard && navigator.clipboard.writeText(r.continue); cp.textContent = "✅ Copied"; } }, "📋 Copy");
    copyRow.replaceChildren(line, cp); paintHint();
    say(r.order ? `✳️ Queued for the night as a Module 0 audit (no commits) — ${r.order.split("/").pop()}. Or paste the line below into Claude now.`
      : `✳️ Saved ${r.file}. Not queued: ${(r.refused || []).join("; ")}. Paste the line below into Claude.`);
  };
  const toLab = h("button", { class: "btn", type: "button", onclick: send("lab") }, "🤖 Send to Lab agent");
  const toClaude = h("button", { class: "btn", type: "button", onclick: send("claude") }, "✳️ Send to Claude");
  const saveB = h("button", { class: "btn", type: "button", onclick: async () => {
    const r = await api("/api/prompt/save", { md: out.value }); say(r.ok ? `💾 Saved ${r.file}` : "✗ " + (r.message || r.code)); } }, "💾 Save");
  api("/api/prompt").then(r => { if (!r.ok) return; (r.repos || []).forEach(n => repoSel.append(h("option", { value: n, selected: n === store.get("pbrepo", "") }, `📁 ${n}`)));
    repoSel.onchange = e => store.set("pbrepo", e.target.value); if (!r.agent_on) { toLab.disabled = true; toLab.title = "Switch 🤖 Agent on first"; } });
  paintHint();
  box.append(idea, h("div", { class: "picker" }, repoSel, provSel, modelSel), h("div", { class: "hint" }, draftB, plainB), msg,
    out, hint, h("div", { class: "row" }, saveB, toLab, toClaude));
  return [box];
}

/* ---------- 🧠 Memory (2026-11-24 M1) ----------
   One card per subject. [claude-import] lines come from his Claude setup (🔄 replaces them), [lab] lines the Lab
   saved, [scott] lines he added. Sensitive info is never saved automatically — only typed here by Scott. */
const MSRC = { "claude-import": "📥 from Claude", lab: "🧪 Lab saved", scott: "✋ you added" };
function memoryView() {
  if (!S.flags.memory) return [offCard("memory", "🧠", "Memory", "the Memory build (M1–M3)")];
  const box = h("div", { class: "keys" }, h("h2", {}, "🧠 What the Lab knows about you"),
    h("p", { class: "note" }, "Copied from your Claude setup and kept up to date. Keys, health, money and identity are never saved on their own — only if you type them here yourself."));
  const msg = h("p", { class: "note", id: "memmsg", role: "status" });
  const list = h("div", { id: "memlist" }, "⏳");
  const say = (t) => { msg.textContent = t; };
  const imp = h("button", { class: "btn pri", type: "button", onclick: async () => {
    imp.disabled = true; say("⏳ Copying your Claude setup…");
    const r = await api("/api/memory/import", {}); imp.disabled = false;
    if (!r.ok) { say("✗ " + (r.message || r.code)); return; }
    const sk = Object.entries(r.report.skipped || {}).map(([k, n]) => `${n} ${k}`).join(", ");
    say(`✅ ${r.report.subjects.length} subjects checked · ${r.report.added} lines copied · ${r.report.unchanged} unchanged` +
        (sk ? ` · skipped (never saved, not shown): ${sk}` : ""));
    load();
  } }, "🔄 Copy from my Claude setup");
  const undo = h("button", { class: "btn", type: "button", onclick: async () => {
    const r = await api("/api/memory/undo", {}); say(r.ok ? `↶ Undid the last change to “${r.undone}”.` : "✗ " + (r.message || r.code)); load();
  } }, "↶ Undo last change");
  const q = h("input", { type: "search", placeholder: "🔎 Search what it knows", "aria-label": "Search memory",
    style: "width:100%;min-height:44px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);color:inherit;padding:8px 10px;font:inherit" });
  q.oninput = () => load();
  /* ⬇ / ⬆ review round-trip (M3): download → work through it with any chatbot → upload its answers → before/after → ✅ */
  const dl = h("button", { class: "btn", type: "button", onclick: async () => {
    const r = await api("/api/memory/review", {});
    if (!r.ok) { say("✗ " + (r.message || r.code)); return; }
    const a = h("a", { href: URL.createObjectURL(new Blob([r.md], { type: "text/markdown" })), download: r.file });
    document.body.append(a); a.click(); a.remove(); say(`⬇ ${r.file} — open it in any chatbot, answer, then ⬆ upload what it gives back.`);
  } }, "⬇ Review .md");
  const file = h("input", { type: "file", accept: ".md,.txt,text/markdown,text/plain", hidden: true });
  const up = h("button", { class: "btn", type: "button", onclick: () => file.click() }, "⬆ Upload answers");
  const diff = h("div", { id: "memdiff" });
  file.onchange = async () => {
    const f = file.files[0]; file.value = ""; if (!f) return;
    const md = await f.text();
    const r = await api("/api/memory/answers", { md });
    diff.textContent = "";
    if (!r.ok) { say("✗ " + (r.message || r.code)); return; }
    if (!r.changes.length) { say("ℹ️ No changes found in that file" + (r.unread.length ? ` (${r.unread.length} lines could not be read)` : "") + "."); return; }
    const KIND = { change: "✏️ change", remove: "🗑 remove", add: "➕ add" };
    const ticks = r.changes.map(c => {
      const cb = h("input", { type: "checkbox", checked: true, "aria-label": `${KIND[c.kind]} in ${c.subject}` });
      diff.append(h("label", { class: "keyrow", style: "display:flex;gap:10px;align-items:flex-start" }, cb,
        h("div", {}, h("b", {}, `${KIND[c.kind]} · ${c.subject}`),
          c.before != null ? h("div", { class: "st" }, "Before: ", h("s", {}, c.before)) : null,
          c.after != null ? h("div", {}, "After: ", c.after) : null)));
      return [cb, c.id];
    });
    const ok = h("button", { class: "btn pri", type: "button", onclick: async () => {
      const ids = ticks.filter(([cb]) => cb.checked).map(([, id]) => id);
      if (!ids.length) { say("Nothing ticked."); return; }
      const w = await api("/api/memory/apply", { md, ids });
      if (!w.ok) { say("✗ " + (w.message || w.code)); return; }
      diff.textContent = "";
      const un = h("button", { class: "btn", type: "button", onclick: async () => {
        const u = await api("/api/memory/undo", w.undo ? { ids: w.undo } : { count: w.writes }); say(u.ok ? "↶ That review was undone." : "✗ " + (u.message || u.code)); un.remove(); load();
      } }, "↶ Undo this review");
      say(`✅ ${w.applied} change${w.applied === 1 ? "" : "s"} saved.`); msg.append(" ", un); load();
    } }, `✅ Save ${ticks.length} change${ticks.length === 1 ? "" : "s"}`);
    const no = h("button", { class: "btn", type: "button", onclick: () => { diff.textContent = ""; say("✋ Nothing changed."); } }, "✋ Cancel");
    diff.append(h("div", { class: "row" }, no, ok));
    say(`Check the ${r.changes.length} change${r.changes.length === 1 ? "" : "s"} below — untick any you don't want.` +
        (r.unread.length ? ` (${r.unread.length} lines could not be read — they are ignored.)` : ""));
  };
  /* 🧠 Mind M1 (2026-11-27): 📜 constitution — proposed from his rules, only his ✅ makes a line real — and
     🗂 what every chat sees first (the always block + index). /api/mind?audience=local is the same call the portals use. */
  const mindBox = h("div", { id: "mindbox" });
  async function loadMind() {
    const r = await api("/api/mind?audience=local&portal=memory-page");
    mindBox.textContent = "";
    if (!r.ok) return;
    const big = "min-height:44px;min-width:44px";
    const rules = h("div", {});
    if (r.constitution.length) rules.append(h("ul", { style: "margin:6px 0 10px 18px" }, ...r.constitution.map(t => h("li", {}, t))));
    else rules.append(h("p", { class: "note" }, "No hard rules yet. Tap ✨ and keep the ones that are truly never / always."));
    r.proposals.forEach(pr => {
      const yes = h("button", { class: "btn pri", type: "button", style: big, "aria-label": "Keep this rule", onclick: () => decide(pr.id, true) }, "✅");
      const no = h("button", { class: "btn", type: "button", style: big, "aria-label": "Not a hard rule", onclick: () => decide(pr.id, false) }, "✗");
      rules.append(h("div", { class: "keyrow", style: "display:flex;gap:8px;align-items:center" },
        h("span", { style: "flex:1;min-width:0;overflow-wrap:anywhere" }, pr.text, " ", h("span", { class: "st" }, pr.from)), no, yes));
    });
    const sug = h("button", { class: "btn", type: "button", style: big, onclick: async () => {
      sug.disabled = true; const w = await api("/api/mind/propose", {}); sug.disabled = false;
      say(w.ok ? (w.added ? `✨ ${w.added} lines to look at — ✅ keeps one, ✗ drops it.` : "✨ Nothing new to suggest.") : "✗ " + (w.message || w.code));
      loadMind();
    } }, "✨ Suggest from my rules");
    async function decide(id, ok) {
      const w = await api("/api/mind/decide", { id, ok });
      say(w.ok ? (ok ? "📜 Added to your hard rules." : "✗ Dropped — it won't be asked again.") : "✗ " + (w.message || w.code));
      loadMind(); if (ok) load();
    }
    const cons = h("details", { class: "keyrow", style: "display:block" },
      h("summary", { style: "cursor:pointer;min-height:44px" }, h("b", {}, "📜 Hard rules"), " ",
        h("span", { class: "st" }, `${r.constitution.length} kept` + (r.proposals.length ? ` · ${r.proposals.length} to look at` : ""))),
      h("p", { class: "note" }, "Read first in every chat. Nothing is added without your ✅."), rules, h("div", { class: "hint" }, sug));
    if (r.proposals.length) cons.open = true;
    const first = h("details", { class: "keyrow", style: "display:block" },
      h("summary", { style: "cursor:pointer;min-height:44px" }, h("b", {}, "🗂 What every chat sees first"), " ",
        h("span", { class: "st" }, `${r.always_chars} letters · ${r.index.length} subjects it can open`)),
      h("p", { class: "note" }, "A model on gandalf gets all of this. A hosted model gets your rules and only the lines that fit the task."),
      h("pre", { style: "white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;margin:0" }, r.always || "(empty)"));
    /* 🕒 Mind M3: what every chat knows is happening now (pictures looked at on gandalf, notes) — ✗ forgets one */
    const n = await api("/api/now");
    const rows = (n.ok && n.now) || [];
    const list = h("div", {});
    rows.slice(0, 12).forEach(x => {
      const when = new Date(x.at * 1000).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" });
      const txt = x.text || (x.state === "looking" ? "👁 gandalf is looking at it…" : "✗ no description" + (x.why ? " — " + x.why : ""));
      const del = h("button", { class: "btn", type: "button", style: big, "aria-label": "Forget this", onclick: async () => {
        const w = await api("/api/now/forget", { id: x.id }); say(w.ok ? "🗑 Forgotten (picture deleted too)." : "✗ " + (w.message || w.code)); loadMind();
      } }, "✗");
      list.append(h("div", { class: "keyrow", style: "display:flex;gap:8px;align-items:center" },
        x.pic ? h("img", { src: "/api/now/pic?id=" + encodeURIComponent(x.id), alt: "📸", loading: "lazy",
          style: "width:56px;height:56px;object-fit:cover;border-radius:8px;flex:none" }) : h("span", { style: "font-size:1.6em;flex:none" }, "📝"),
        h("span", { style: "flex:1;min-width:0;overflow-wrap:anywhere" }, h("span", { class: "st" }, `${when} · ${x.where} `), txt), del));
    });
    if (!rows.length) list.append(h("p", { class: "note" }, "Nothing yet. 📎 a screenshot in 🛠 Lab chat."));
    const nowCard = h("details", { class: "keyrow", style: "display:block" },
      h("summary", { style: "cursor:pointer;min-height:44px" }, h("b", {}, "🕒 Now"), " ",
        h("span", { class: "st" }, `${rows.length} in the last 7 days`)),
      h("p", { class: "note" }, "Iris and every chat see these lines, never the pictures. Hosted models only when you ask about now."), list);
    /* 🗄 Mind M4: search earlier handoffs, plans and chats — the same search the Lab agent and Claude (MCP) use */
    const sq = h("input", { type: "search", placeholder: "🗄 Search earlier work (handoffs, plans, chats)", "aria-label": "Search earlier work",
      style: "width:100%;min-height:44px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);color:inherit;padding:8px 10px;font:inherit" });
    const sres = h("div", {});
    let st = 0;
    sq.oninput = () => { clearTimeout(st); st = setTimeout(async () => {
      const term = sq.value.trim(); sres.textContent = ""; if (term.length < 3) return;
      sres.textContent = "⏳";
      const r = await api("/api/mind?audience=local&portal=memory-page&limit=8&search=" + encodeURIComponent(term));
      sres.textContent = "";
      if (!r.ok) { sres.textContent = "✗ " + (r.message || r.code); return; }
      if (!r.hits.length) { sres.append(h("p", { class: "note" }, "Nothing found.")); return; }
      const icon = { docs: "📄", "iris-chat": "💬", "lab-chat": "🛠" };
      r.hits.forEach(x => sres.append(h("div", { class: "keyrow", style: "display:block;overflow-wrap:anywhere" },
        h("div", {}, `${icon[x.kind] || "📄"} `, h("b", {}, x.file), " ", h("span", { class: "st" }, x.date)),
        h("div", { class: "note" }, x.snippet))));
    }, 350); };
    const arch = h("details", { class: "keyrow", style: "display:block" },
      h("summary", { style: "cursor:pointer;min-height:44px" }, h("b", {}, "🗄 Earlier work"), " ", h("span", { class: "st" }, "search")),
      h("p", { class: "note" }, "Handoffs, plans and chats. Hosted models only ever get handoffs and plans, never chats."), sq, sres);
    /* 🌙 Mind M5 (2026-11-27, Scott 1,1,1): last night's Reflector proposals — nothing changes without a tap */
    const rf = await api("/api/mind/reflector", {});
    const rlist = h("div", {});
    const items = (rf.ok && rf.items) || [];
    const stLabel = { applied: "✅ done", rejected: "✗ kept as is", kept: "both kept", stale: "⚠ changed since — skipped" };
    async function tap(id, choice) {
      const w = await api("/api/mind/reflect", { id, choice });
      if (!w.ok) { say("✗ " + (w.message || w.code)); loadMind(); return; }
      const un = w.state === "applied" ? h("button", { class: "btn", type: "button", style: big, onclick: async () => {
        const u = await api("/api/mind/reflect_undo", { id }); say(u.ok ? "↶ Undone." : "✗ " + (u.message || u.code)); un.remove(); loadMind(); load();
      } }, "↶ Undo") : null;
      say({ applied: "✅ Done.", rejected: "✗ Kept as is — it won't be asked again.", kept: "Both kept." }[w.state] || "Saved.");
      if (un) msg.append(" ", un);
      loadMind(); if (w.state === "applied") load();
    }
    const btn = (label, aria, fn, pri) => h("button", { class: "btn" + (pri ? " pri" : ""), type: "button", style: big, "aria-label": aria, onclick: fn }, label);
    items.forEach(x => {
      const wait = x.state === "waiting";
      const tail = wait ? [] : [h("span", { class: "st", style: "flex:none" }, stLabel[x.state] || x.state)];
      let body, acts = [];
      if (x.kind === "remove") {
        body = h("span", {}, h("b", {}, "Duplicate "), h("span", { class: "st" }, `${x.subject} · ${x.why}`), h("br"), "“" + x.before + "”",
          h("div", { class: "note" }, `Stays in ${x.keep.subject}.`));
        if (wait) acts = [btn("✗", "Keep it", () => tap(x.id, "no")), btn("🗑", "Remove this copy", () => tap(x.id, "ok"), true)];
      } else if (x.kind === "conflict") {
        body = h("span", {}, h("b", {}, "Which is true? "), x.ask, h("br"), h("span", { class: "st" }, "A · " + x.a.subject), " ", x.a.text,
          h("br"), h("span", { class: "st" }, "B · " + x.b.subject), " ", x.b.text);
        if (wait) acts = [btn("A", "Keep A, remove B", () => tap(x.id, "keep_a")), btn("B", "Keep B, remove A", () => tap(x.id, "keep_b")),
          btn("Both", "Both are true", () => tap(x.id, "both"))];
      } else if (x.kind === "add") {
        body = h("span", {}, h("b", {}, "📏 Rule found "), h("span", { class: "st" }, x.why), h("br"), x.text,
          x.orig && x.orig !== x.text ? h("div", { class: "note" }, "Original: " + x.orig) : null);
        if (wait) acts = [btn("✗", "Not a rule", () => tap(x.id, "no")), btn("✅", "Keep this rule", () => tap(x.id, "ok"), true)];
      } else {
        body = h("span", {}, h("b", {}, "🕒 Now → one line "), h("span", { class: "st" }, x.why), h("br"), x.text,
          h("details", {}, h("summary", { style: "cursor:pointer;min-height:44px" }, `the ${x.texts.length} lines`),
            h("ul", { style: "margin:4px 0 4px 18px" }, ...x.texts.map(t => h("li", {}, t)))));
        if (wait) acts = [btn("✗", "Leave them", () => tap(x.id, "no")), btn("✅", "Merge into one line", () => tap(x.id, "ok"), true)];
      }
      rlist.append(h("div", { class: "keyrow", style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap" },
        h("div", { style: "flex:1 1 220px;min-width:0;overflow-wrap:anywhere" + (wait ? "" : ";opacity:.6") }, body), ...acts, ...tail));
    });
    if (!items.length) rlist.append(h("p", { class: "note" }, (rf.ok && rf.summary) || "Nothing to look at."));
    const refl = h("details", { class: "keyrow", style: "display:block" },
      h("summary", { style: "cursor:pointer;min-height:44px" }, h("b", {}, "🌙 Reflector"), " ",
        h("span", { class: "st" }, rf.ok && rf.date ? `${rf.waiting} to look at · ${rf.date}` : "no pass yet")),
      h("p", { class: "note" }, "Each night gandalf looks for duplicates, lines that disagree, repeated Now notes and up to 5 lasting rules from your build docs. Nothing changes without your tap; ↶ undoes."),
      rlist);
    if (rf.ok && rf.waiting) refl.open = true;
    mindBox.append(refl, cons, first, nowCard, arch);
  }
  box.append(h("div", { class: "hint" }, imp, dl, up, undo, file), msg, diff, mindBox, q, list);

  function card(sub) {
    const body = h("div", {}, "⏳");
    const d = h("details", { class: "keyrow", style: "display:block" },
      h("summary", { style: "cursor:pointer;min-height:44px" }, h("b", {}, sub.name), " ",
        h("span", { class: "st" }, `${sub.count} · ${sub.description || ""}`)), body);
    d.ontoggle = async () => {
      if (!d.open) return;
      const r = await api("/api/memory?name=" + encodeURIComponent(sub.name)); body.textContent = "";
      if (!r.ok) { body.textContent = "✗ " + (r.message || r.code); return; }
      const lines = r.subject.lines.slice();
      const save = async () => {
        const w = await api("/api/memory/save", { name: sub.name, description: r.subject.description, lines });
        say(w.ok ? `💾 Saved “${sub.name}”.` : "✗ " + (w.message || w.code));
      };
      const ul = h("ul", { style: "padding-left:1.1em" });
      const paint = () => { ul.textContent = ""; lines.forEach((l, i) => ul.append(h("li", { style: "margin:6px 0" },
        h("span", { class: "st" }, MSRC[l.source] || l.source), " ", l.text, " ",
        h("button", { class: "ib", type: "button", title: "Remove this line", "aria-label": "Remove this line",
          onclick: async () => { lines.splice(i, 1); paint(); await save(); } }, "🗑")))); };
      paint();
      const add = h("input", { type: "text", placeholder: "Add a line yourself", "aria-label": "Add a line" });
      const addb = h("button", { class: "btn", type: "button", onclick: async () => {
        if (!add.value.trim()) return; lines.push({ source: "scott", text: add.value.trim() }); add.value = ""; paint(); await save();
      } }, "➕ Add");
      body.append(ul, h("div", { class: "hint" }, add, addb));
    };
    return d;
  }
  async function load() {
    const term = q.value.trim();
    const r = await api("/api/memory");
    list.textContent = "";
    if (!r.ok) { list.textContent = "✗ " + (r.message || r.code); return; }
    let subs = r.subjects;
    if (term) {
      const hits = await api("/api/memory?q=" + encodeURIComponent(term));
      const names = new Set((hits.hits || []).map(x => x.name)); subs = subs.filter(s => names.has(s.name));
    }
    if (!subs.length) list.append(h("p", { class: "note" }, term ? "Nothing matches." : "Empty so far — press 🔄 to copy your Claude setup."));
    subs.forEach(s => list.append(card(s)));
  }
  load(); loadMind();
  return [box];
}


/* 🧪 Workbench compare + library + render/boot — split out of index.html (Lab upgrade U2, 2026-12-01). Classic script: shares globals with the other wb-*.js, load order = index.html order. */
/* ---------- ⚖️ Compare (flag `compare`, M8) ---------- */
let cmpTimer = null;
const modelCache = {};
function modelsFor(prov, pid) {
  const k = prov + "|" + pid;
  if (!modelCache[k]) modelCache[k] = api(`/api/models?provider=${encodeURIComponent(prov)}&project=${encodeURIComponent(pid)}`);
  return modelCache[k];
}
function compareView() {
  if (!S.flags.compare) return [offCard("compare", "⚖️", "Compare models")];
  if (!S.flags.agent) return [h("div", { class: "offcard", role: "status" }, h("div", { class: "big" }, "⏸"),
    h("h2", {}, "⚖️ Compare needs 🤖 Agent switched on first"), h("p", {}, "Each model runs the agent loop. Nothing is sent and nothing is spent."))];
  const p = curProject();
  const provs = S.providers.filter(x => !p.sensitive || x.local);
  let lanes = store.get("cmplanes." + p.id, null) || [{ provider: provs[0].id, model: "" }, { provider: provs[0].id, model: "" }];
  const laneBox = h("div", { class: "lanes", id: "cmplanes" });
  function saveLanes() { store.set("cmplanes." + p.id, lanes); }
  function paintLanes() {
    laneBox.innerHTML = "";
    lanes.forEach((ln, i) => {
      if (!provs.some(x => x.id === ln.provider)) ln.provider = provs[0].id;
      const ms = h("select", { "aria-label": `Model ${i + 1}`, onchange: e => { ln.model = e.target.value; saveLanes(); } }, h("option", {}, "⏳"));
      const ps = h("select", { "aria-label": `Provider ${i + 1}`, onchange: e => { ln.provider = e.target.value; ln.model = ""; saveLanes(); paintLanes(); } },
        provs.map(x => h("option", { value: x.id, selected: x.id === ln.provider }, `${x.icon} ${x.id}`)));
      modelsFor(ln.provider, p.id).then(r => {
        ms.innerHTML = "";
        if (!r.ok) { ms.append(h("option", { value: "" }, `${r.icon || "⚠️"} ${r.message || "no models"}`)); return; }
        if (!ln.model || !r.models.includes(ln.model)) { ln.model = r.models[0] || ""; saveLanes(); }
        r.models.forEach(m => ms.append(h("option", { value: m, selected: m === ln.model }, mlabel(r, m))));
      });
      laneBox.append(h("div", { class: "lanerow" }, h("b", {}, `${i + 1}`), ps, ms,
        lanes.length > 2 ? h("button", { class: "ib", title: "Remove", "aria-label": `Remove model ${i + 1}`,
          onclick: () => { lanes.splice(i, 1); saveLanes(); paintLanes(); } }, "✕") : null));
    });
    addBtn.hidden = lanes.length >= 4;
  }
  const addBtn = h("button", { class: "btn", id: "cmpadd", onclick: () => { lanes.push({ provider: provs[0].id, model: "" }); saveLanes(); paintLanes(); } }, "➕ Add a model");
  const task = h("textarea", { id: "cmptask", "aria-label": "Task", placeholder: "⚖️ The task every model gets, e.g. Add a footer with today's year." });
  const checks = h("textarea", { id: "cmpchecks", "aria-label": "Checks", style: "min-height:60px",
    placeholder: "🧪 Checks, one per line (optional) — e.g. grep -q footer index.html" });
  task.value = store.get("cmptask." + p.id, ""); checks.value = store.get("cmpchecks." + p.id, "");
  let t = null;
  const keep = () => { store.set("cmptask." + p.id, task.value); store.set("cmpchecks." + p.id, checks.value); clearTimeout(t);
    t = setTimeout(() => api("/api/autosave", { project: p.id, field: "compare-task", text: task.value + "\n---checks---\n" + checks.value }), 700); };
  task.oninput = keep; checks.oninput = keep;
  const startBtn = h("button", { class: "btn pri", id: "cmpstart" }, "▶ Compare");
  const stopBtn = h("button", { class: "btn", id: "cmpstop", disabled: true }, "⏹ Stop");
  const status = h("span", { class: "note", id: "cmpstatus", role: "status" });
  const final = h("div", { class: "final", id: "cmpfinal", hidden: true });
  const grid = h("div", { class: "cmpgrid", id: "cmpgrid", "aria-live": "polite" });
  const after = h("div", { id: "cmpafter", hidden: true });
  const hist = h("div", { id: "cmphist" });

  function paint(c) {
    const running = c.state === "running";
    status.textContent = `${STATE[c.state] || c.state} · $${c.usd.toFixed(4)} / $${c.cap_usd.toFixed(2)} (≤ $${c.lane_cap_usd.toFixed(2)} per model)`;
    startBtn.disabled = running; stopBtn.disabled = !running;
    final.hidden = running || !c.why; final.textContent = c.why || "";
    const n = c.checks.length;
    const best = c.lanes.filter(l => l.state !== "waiting" && l.state !== "skipped")
      .sort((a, b) => (b.passed - a.passed) || (a.usd - b.usd))[0];
    grid.innerHTML = "";
    c.lanes.forEach(l => {
      const note = h("span", { class: "note" });
      const card = h("article", { class: "lanecard" + (!running && best && n && best.k === l.k ? " best" : ""), "data-lane": l.k },
        h("h3", {}, `${l.provider} · ${l.model}`),
        h("div", { class: "m" }, h("span", {}, STATE[l.state] || l.state), !running && best && n && best.k === l.k ? h("b", {}, "🏅 best") : null),
        h("div", { class: "m" }, h("span", {}, "⏱ Time"), h("span", {}, l.secs == null ? "—" : `${l.secs} s`)),
        h("div", { class: "m" }, h("span", {}, "💲 Cost"), h("span", {}, `$${l.usd.toFixed(4)}`)),
        h("div", { class: "m" }, h("span", {}, "🔤 Tokens"), h("span", {}, `${l.tokens_in} in · ${l.tokens_out} out`)),
        h("div", { class: "m" }, h("span", {}, "👣 Steps"), h("span", {}, String(l.steps))),
        h("div", { class: "m" }, h("span", {}, "🧪 Checks"), h("span", {}, n ? `${l.passed}/${n} passed` : "none set")),
        l.checks.length ? h("details", {}, h("summary", {}, "check results"),
          l.checks.map(x => h("div", {}, `${x.ok ? "✅" : "❌"} ${x.cmd}`))) : null,
        l.why ? h("details", {}, h("summary", {}, "ℹ️ how it ended"), h("p", {}, l.why)) : null);
      if (!running && l.state !== "waiting" && l.state !== "skipped") {
        const fr = h("iframe", { sandbox: "allow-scripts allow-forms allow-modals", referrerpolicy: "no-referrer", title: `Result of ${l.model}`, src: `/compare-page/${p.id}/${c.id}/lanes/${l.k}/index.html` });
        card.append(fr, h("div", { class: "runbar" },
          h("button", { class: "ib", title: "Screen capture", "aria-label": `Screen capture of ${l.model}`,
            onclick: () => capture(fr, p.id, note, { id: c.id, k: l.k }) }, l.shot ? "📸✓" : "📸"), note));
      }
      grid.append(card);
    });
    after.hidden = running || c.state === "failed";
    if (running) { clearTimeout(cmpTimer); cmpTimer = setTimeout(poll, 1500); }
    else loadHist();
  }
  async function poll() {
    const id = store.get("cmp." + p.id, null); if (!id || view !== "compare") return;
    const r = await api(`/api/compare?project=${encodeURIComponent(p.id)}&id=${encodeURIComponent(id)}`);
    if (!r.ok) { store.set("cmp." + p.id, null); status.textContent = ""; return; }
    if (r.spend) { S.spend = r.spend; paintBar(); }
    paint(r.comparison); paintAfter(r.comparison);
  }
  function paintAfter(c) {
    after.innerHTML = "";
    const title = h("input", { type: "text", id: "cmptitle", maxlength: 80, placeholder: "Title for Review", "aria-label": "Title" });
    const wu = h("textarea", { id: "cmpwu", "aria-label": "Write-up", placeholder: "📝 What you compared and what you learned." });
    title.value = store.get("cmptitle." + c.id, ""); wu.value = store.get("cmpwu." + c.id, "");
    title.oninput = () => store.set("cmptitle." + c.id, title.value);
    wu.oninput = () => store.set("cmpwu." + c.id, wu.value);
    const out = h("span", { class: "note", role: "status" });
    const send = h("button", { class: "btn pri", id: "cmpsend" }, "📋 Send to Review");
    send.onclick = async () => {
      send.disabled = true;
      const r = await api("/api/compare/review", { project: p.id, id: c.id, title: title.value, writeup: wu.value });
      send.disabled = false;
      out.textContent = r.ok ? (r.where === "hermes" ? "📋 Sent — waiting for your OK in Hermes." : "🏝 Kept here (standalone).")
        : `${r.icon || "⚠️"} ${r.message || "Not sent."}`;
    };
    after.append(h("div", { class: "runbar" },
      h("a", { class: "btn", href: `/compare-page/${p.id}/${c.id}/`, target: "_blank", rel: "noopener" }, "📄 Open saved page")),
      h("details", { class: "cmpform" }, h("summary", {}, "📋 Send to Review as a portfolio piece"), title, wu,
        h("div", { class: "runbar" }, send, out)));
  }
  async function loadHist() {
    const r = await api(`/api/compare?project=${encodeURIComponent(p.id)}`);
    hist.innerHTML = "";
    if (!r.ok || !r.items.length) return;
    hist.append(h("details", {}, h("summary", {}, `🗂 Past comparisons (${r.items.length})`),
      r.items.map(it => h("button", { class: "btn", style: "display:block;width:100%;text-align:left;margin-top:6px",
        onclick: () => { store.set("cmp." + p.id, it.id); poll(); } },
        `${STATE[it.state] || it.state} · ${it.models.length} models · $${(it.usd || 0).toFixed(4)} · ${it.task}`))));
  }
  startBtn.onclick = async () => {
    if (!task.value.trim()) { status.textContent = "✏️ Write the task first."; return; }
    startBtn.disabled = true;
    const r = await api("/api/compare/start", { project: p.id, task: task.value, lanes,
      checks: checks.value.split("\n").map(x => x.trim()).filter(Boolean) });
    if (!r.ok) { startBtn.disabled = false; status.textContent = `${r.icon || "⚠️"} ${r.message || "Didn't start."}`; return; }
    store.set("cmp." + p.id, r.comparison.id); paint(r.comparison);
  };
  stopBtn.onclick = async () => {
    const id = store.get("cmp." + p.id, null); if (!id) return;
    stopBtn.disabled = true; const r = await api("/api/compare/stop", { id }); if (r.ok) paint(r.comparison);
  };
  paintLanes();
  if (store.get("cmp." + p.id, null)) poll(); else loadHist();
  return [projectRow(), h("section", { class: "agent", id: "compare" },
    task, laneBox, h("div", { class: "runbar" }, addBtn), checks,
    h("div", { class: "runbar" }, startBtn, stopBtn), status, final, grid, after, hist,
    h("details", {}, h("summary", {}, "ℹ️ Limits"),
      h("p", {}, "Each model gets its own copy of the project and runs in the sandbox (no internet), one after another. One $ cap for the whole comparison, split evenly, inside the daily cap. ⏹ Stop ends the current model and skips the rest.")))];
}

/* ---------- 📋 Review (M6): demos → Hermes; held writes → Apply / Reject ---------- */
const RSTATE = { waiting: "✋ waiting for Scott", approved: "✓ approved (dry run)", published: "🌐 published",
                 rejected: "✗ rejected", kept: "🏝 kept here" };
function reviewView() {
  const p = curProject();
  const box = h("section", { class: "agent", id: "review" });
  const title = h("input", { type: "text", id: "rvtitle", maxlength: 80, placeholder: "Demo title", "aria-label": "Demo title",
    style: "width:100%;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--panel)" });
  const wu = h("textarea", { id: "rvwriteup", "aria-label": "Write-up", placeholder: "📝 What it is, what the model did, how you checked it." });
  const models = h("input", { type: "text", id: "rvmodels", "aria-label": "Models used", placeholder: "Models used (comma separated)",
    style: "width:100%;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--panel)" });
  title.value = store.get("rvtitle." + p.id, ""); wu.value = store.get("rvwu." + p.id, "");
  let t = null;
  const keep = () => { store.set("rvtitle." + p.id, title.value); store.set("rvwu." + p.id, wu.value); clearTimeout(t);
    t = setTimeout(() => api("/api/autosave", { project: p.id, field: "review-writeup", text: title.value + "\n\n" + wu.value }), 700); };
  title.oninput = keep; wu.oninput = keep;
  const capNote = h("p", { class: "note", id: "rvcap" }, "⏳");
  const sendBtn = h("button", { class: "btn pri", id: "rvsend" }, S.mode === "connected" ? "📤 Send to Hermes Review" : "💾 Keep for Review");
  const out = h("p", { class: "note", id: "rvout", role: "status" });
  const sentBox = h("div", { class: "steps", id: "rvsent" });
  const heldBox = h("div", { class: "steps", id: "rvheld" });
  sendBtn.onclick = async () => {
    sendBtn.disabled = true; out.textContent = "⏳";
    const ms = models.value.split(",").map(x => x.trim()).filter(Boolean);
    const r = await api("/api/review/send", { project: p.id, title: title.value, writeup: wu.value, models: ms });
    sendBtn.disabled = false;
    out.textContent = r.ok ? (r.where === "hermes" ? "📤 Sent — it waits in Hermes 📋 Review for Scott's OK." : "💾 " + r.note)
      : `${r.icon || "⚠️"} ${r.message || "Not sent."}`;
    if (r.ok) load();
  };
  async function load() {
    const r = await api(`/api/review?project=${encodeURIComponent(p.id)}`);
    if (!r.ok) { out.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't load Review."}`; return; }
    if (!models.value && r.project) models.value = (r.project.models || []).join(", ");
    capNote.textContent = r.project && r.project.capture ? `📸 Screenshot: ${r.project.capture} (the latest capture)`
      : "📸 No capture yet — take one in 👁 Live preview (desktop), or send without a screenshot.";
    sentBox.innerHTML = "";
    if (!r.sent.length) sentBox.append(h("p", { class: "note" }, "Nothing sent yet."));
    r.sent.forEach(x => sentBox.append(h("div", { class: "step" },
      h("div", { class: "hd" }, h("b", {}, x.title), h("span", { class: "chip" }, RSTATE[x.state] || x.state)),
      h("div", { class: "why" }, `${x.project} · ${new Date(x.at * 1000).toLocaleString()} · ${(x.models || []).join(", ") || "models not recorded"}`),
      x.url ? h("div", { class: "why" }, "→ " + x.url) : null, x.why ? h("div", { class: "why" }, x.why) : null,
      x.note ? h("div", { class: "why" }, x.note) : null)));
    heldBox.innerHTML = "";
    if (!r.held.length) heldBox.append(h("p", { class: "note" }, "No held writes."));
    r.held.forEach(x => {
      const cf = h("input", { type: "text", "aria-label": "Type apply", placeholder: "type apply",
        style: "padding:8px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);max-width:9rem" });
      const note = h("span", { class: "note" });
      const ok = h("button", { class: "btn pri", onclick: async () => {
        if (x.guarded) note.textContent = "🧪 testing it in a safe copy first — can take a few minutes…";
        const a = await api("/api/review/apply", { id: x.id, sha: x.sha, confirm: cf.value });
        note.textContent = (a.ok && (a.guarded || []).length) ? "✅ written · 🛡 copy saved · 👀 watching · 🔄 restarting" : a.ok ? `✅ written${a.backup ? " (old copy kept)" : ""}` : `${a.icon || "⚠️"} ${a.message}`;
        if (a.ok) setTimeout(load, 900);
      } }, "✅ Apply");
      const no = h("button", { class: "btn", onclick: async () => {
        const a = await api("/api/review/reject", { id: x.id });
        note.textContent = a.ok ? "✗ rejected (kept, not deleted)" : `⚠️ ${a.message}`; if (a.ok) setTimeout(load, 900);
      } }, "✗ Reject");
      heldBox.append(h("div", { class: "step held" },
        h("div", { class: "hd" }, h("span", { "aria-hidden": "true" }, "✋"), h("b", {}, x.target)),
        h("div", { class: "why" }, `From the agent in ${x.project} · ${x.bytes} bytes · outside the project folder${x.guarded ? " · 🛡 guarded (tested, copied, undoes itself if it breaks)" : ""}`),
        h("details", {}, h("summary", {}, "what would be written"), h("pre", {}, x.preview)),
        h("div", { class: "runbar" }, cf, ok, no, note)));
    });
  }
  load();
  box.append(...[
    h("h2", { style: "margin:4px 0" }, "📤 Send a demo"),
    p.sensitive ? h("p", { class: "warnbox" }, "🔒 This project is sensitive — it can't go to Review.") : null,
    title, wu, models, capNote, h("div", { class: "runbar" }, sendBtn), out,
    h("details", {}, h("summary", {}, "ℹ️ What happens"),
      h("p", {}, S.mode === "connected"
        ? "Hermes holds it in 📋 Review. Scott approves with his owner PIN on the 🧪 AI Lab card. Approve runs a dry run unless he types publish; then it goes to scottchristensen.dev/lab/…"
        : "Standalone: the demo is kept on this computer. Publishing only happens through Hermes Review (connected mode).")),
    h("h2", { style: "margin:10px 0 4px" }, "📨 Sent"), sentBox,
    h("h2", { style: "margin:10px 0 4px" }, "✋ Held agent writes"), heldBox].filter(Boolean));
  return [projectRow(), box];
}

/* 🚪 Clean start (2026-11-25, Scott: "start in a current or new project with a fresh and clean slate").
   Shown every time the Lab opens. Every choice lands on an empty box — files and past runs stay in the project. */
function freshStart(pid) {
  store.set("project", pid); chatLog = [];
  ["wbopt", "wbdetails", "wbfilesed", "libopen", "wbsteps", "steplog"].forEach(k => store.set(k, false));
  store.set("wbtab", "agent"); store.set("agrun." + pid, null); store.set("agtask." + pid, ""); store.set("freshgo", 1);
  trail = []; view = "start"; render();
}
/* 🎨 Projects = big picture, Content beside them (MASTER 2026-11-29 Phase 1, Scott by voice).
   The Hermes registry gives the big projects; Content gives folders (type › subject › destination). Lab workspaces
   are filed into a folder or onto a project. 🧪 Tests hide behind a toggle; 🔒 Private needs his password (30 min).
   No Hermes (standalone) → C.tree stays null and every picker falls back to the flat list. */
const C = { tree: null, err: "" };
const ctok = () => { try { return sessionStorage.getItem("ctok") || ""; } catch (e) { return ""; } };
async function loadContent() {
  const q = new URLSearchParams({ tests: store.get("showtests", false) ? "1" : "0", unlock: ctok() });
  const r = await api("/api/guided/content?" + q.toString());
  if (!r.ok) { C.tree = null; C.err = r.error || ""; return; }
  C.tree = r;
  const placed = new Set(r.filed || []);
  const tried = store.get("ctried", []);
  const fresh = (S.projects || []).filter(p => p.id !== "scratch" && !placed.has("lab:" + p.id) && !tried.includes(p.id));
  if (fresh.length) {                                     /* first sight: test-looking names → Tests, a project's own name → that project */
    for (const p of fresh) await api("/api/guided/content/auto", { key: "lab:" + p.id, name: p.name });
    store.set("ctried", tried.concat(fresh.map(p => p.id)).slice(-400));
    return loadContent();
  }
}
function collectItems(folders, out = []) { (folders || []).forEach(f => { out.push(...f.items); collectItems(f.children, out); }); return out; }
function folderPaths(folders, pre = "", out = []) {
  (folders || []).forEach(f => { if (f.locked) return; const lab = (pre ? pre + " › " : "") + f.icon + " " + f.label;
    out.push([f.path, lab]); folderPaths(f.children, lab, out); }); return out;
}
const wsOf = key => (S.projects || []).find(p => "lab:" + p.id === key);
function projectWs(pid) {                               /* a big project's Lab workspace: one filed onto it, else its own id */
  const m = Object.entries((C.tree || {}).in_projects || {}).find(([, v]) => v === pid);
  return m ? m[0].slice(4) : pid;
}
async function openBig(pr) {
  const id = projectWs(pr.id);
  if (!(S.projects || []).some(p => p.id === id)) {
    const r = await api("/api/projects", { id, name: pr.label });
    if (r.ok) S.projects.push(r.project); else return;
  }
  freshStart(id);
}
function moveSel(key) {
  const opts = [["", "📂 Move to…"], ...((C.tree || {}).projects || []).map(p => ["@" + p.id, "🗂 " + p.icon + " " + p.label]),
    ...folderPaths(C.tree.folders)];
  return h("select", { "aria-label": "Move to", onchange: async e => { if (!e.target.value) return;
      await api("/api/guided/content/file", { key, path: e.target.value }); await loadContent(); render(); } },
    opts.map(([v, l]) => h("option", { value: v }, l)));
}
function wsRow(key, big) {
  if (key.startsWith("creator:")) {                       /* 🔞 a person's project (Hermes Web Harvest 🗂 People, 2026-11-30) */
    const id = key.slice(8), hq = (homeUrl() || reachable("http://127.0.0.1:8780/")).replace(/\/+$/, "");
    return h("div", { class: "wsrow" }, big("👤", id, "Their pages · grab new", () => window.open(`${hq}/harvest?person=${encodeURIComponent(id)}`, "_blank", "noopener")), moveSel(key));
  }
  const p = wsOf(key); if (!p) return null;
  return h("div", { class: "wsrow" }, big(p.sensitive ? "🔒" : "📁", p.name, null, () => freshStart(p.id)), moveSel(key));
}
function lockForm(f, onDone) {
  const t = C.tree, pw = h("input", { type: "password", placeholder: t.has_password ? "Private password" : "New password (4+)", autocomplete: "current-password" });
  const note = h("span", { class: "note", role: "status" });
  const go = async () => {
    if (!t.has_password) { const r = await api("/api/guided/content/password", { new: pw.value }); if (!r.ok) { note.textContent = r.error || "Couldn't set it"; return; } }
    const r = await api("/api/guided/content/unlock", { password: pw.value });
    if (!r.ok) { note.textContent = "❌ " + (r.error || "Wrong password"); return; }
    try { sessionStorage.setItem("ctok", r.token); } catch (e) {}
    await loadContent(); onDone();
  };
  pw.addEventListener("keydown", e => { if (e.key === "Enter") go(); });
  return h("div", { class: "lockrow" }, pw, h("button", { class: "btn pri", type: "button", onclick: go }, t.has_password ? "🔓 Open" : "🔐 Set + open"), note);
}
function folderNode(f, big) {
  if (f.locked) {
    const d = h("details", {}, h("summary", {}, `${f.icon} ${f.label}`, h("span", { class: "cnt" }, ` · locked${f.count ? " · " + f.count : ""}`)));
    d.append(lockForm(f, render)); return d;
  }
  const kids = [...f.children.map(c => folderNode(c, big)), ...f.items.map(k => wsRow(k, big)).filter(Boolean)];
  const add = h("button", { class: "btn", type: "button", onclick: async () => {
    const inp = h("input", { type: "text", placeholder: "Subfolder name (subject or where it's going)", maxlength: 60 });
    const row = h("div", { class: "lockrow" }, inp, h("button", { class: "btn pri", type: "button", onclick: async () => {
      if (!inp.value.trim()) return; await api("/api/guided/content/folder", { parent: f.path, label: inp.value }); await loadContent(); render(); } }, "✓ Add"));
    add.replaceWith(row); inp.focus(); } }, "＋ Subfolder");
  return h("details", { open: !!store.get("copen." + f.path, false), ontoggle: e => store.set("copen." + f.path, e.target.open) },
    h("summary", {}, `${f.icon} ${f.label}`, h("span", { class: "cnt" }, f.count ? ` · ${f.count}` : "")), ...kids, add);
}
function contentPicker(big, last) {
  const t = C.tree, prs = (t.projects || []).filter(p => p.status !== "done");
  const placed = new Set(t.filed || []);
  const unsorted = (S.projects || []).filter(p => p.id !== "scratch" && p.id !== last.id && !placed.has("lab:" + p.id)
    && !prs.some(x => x.id === p.id));
  const hiddenTests = (t.hidden || {}).tests || 0;
  return [
    h("details", { class: "optfold", open: true }, h("summary", {}, `🗂 Projects (${prs.length})`),
      h("div", { class: "wplist" }, prs.map(pr => big(pr.icon || "📦", pr.label, null, () => openBig(pr))))),
    h("details", { class: "optfold", open: !!store.get("copen.__content", true), ontoggle: e => store.set("copen.__content", e.target.open) },
      h("summary", {}, "🎨 Content"), h("div", { class: "ctree" }, ...t.folders.map(f => folderNode(f, big)))),
    unsorted.length ? h("details", { class: "optfold" }, h("summary", {}, `📥 Unsorted (${unsorted.length}) — file each one`),
      h("div", { class: "ctree" }, ...unsorted.map(p => wsRow("lab:" + p.id, big)).filter(Boolean))) : null,
    h("button", { class: "btn", type: "button", onclick: async () => { store.set("showtests", !store.get("showtests", false)); await loadContent(); render(); } },
      store.get("showtests", false) ? "🧪 Hide tests" : `🧪 ${hiddenTests} test item${hiddenTests === 1 ? "" : "s"} hidden — show`),
    t.unlocked ? h("button", { class: "btn", type: "button", onclick: async () => { await api("/api/guided/content/lock", { unlock: ctok() });
      try { sessionStorage.removeItem("ctok"); } catch (e) {} await loadContent(); render(); } }, "🔒 Lock Private") : null,
  ].filter(Boolean);
}
function welcomeView() {
  const last = curProject(), others = S.projects.filter(p => p.id !== last.id);
  const big = (icon, title, sub, on, pri) => h("button", { class: "wbig" + (pri ? " pri" : ""), type: "button", onclick: on },
    h("span", { class: "wi", "aria-hidden": "true" }, icon), h("span", {}, title, sub ? h("span", { class: "ws" }, sub) : null));
  const pick = h("details", { class: "optfold", open: others.length <= 6 }, h("summary", {}, `📂 Pick a project (${others.length})`),
    h("div", { class: "wplist" }, others.map(p => big(p.sensitive ? "🔒" : "📁", p.name, null, () => freshStart(p.id)))));
  return [h("div", { class: "welcome" }, h("h2", {}, "🧪 What are we making?"),
    big("▶", `Continue ${last.name}`, "Clean screen · your files and past work stay", () => freshStart(last.id), true),
    ...(C.tree ? contentPicker(big, last) : [others.length ? pick : null]),
    big("➕", "New project", "Its own folder, empty", () => { const d = $("#newproj"); newProject();
      d.addEventListener("close", () => { if (d.returnValue === "ok" && $("#pname").value.trim()) { store.set("freshgo", 1); trail = []; view = "start"; } }, { once: true }); }),
    big("📚", "See everything I've made", "All projects, pictures, videos, writing, pages", () => go("library")))];
}

/* 📚 Library — everything (2026-11-25, Scott: "view my library entirely or select projects"). All projects by default;
   tick projects to narrow it. Tap a thing → big view → ✏️ Change this / ↗ Go to its project. */
function libraryAllView() {
  const KINDS = [["", "All"], ["pic", "🖼"], ["vid", "🎬"], ["doc", "📝"], ["page", "🌐"], ["kept", "✅ Kept"]];
  const WHEN = [[0, "Any time"], [1, "Today"], [7, "7 days"], [30, "30 days"]];
  let items = [], picked = store.get("liball.projects", []), kind = store.get("liball.kind", ""), days = store.get("liball.days", 0), cur = null, more = 0;
  const box = h("div", { class: "liball" }), projChips = h("div", { class: "runbar" }), kindChips = h("div", { class: "runbar" }), whenChips = h("div", { class: "runbar" });
  const count = h("p", { class: "note", role: "status" }, "⏳ Gathering every project…"), strip = h("div", { class: "libstrip" }), big = h("div", { class: "libbig", hidden: true });
  const filt = h("details", { class: "libfilt", open: !!store.get("liball.filt", false), ontoggle: e => store.set("liball.filt", e.target.open) },
    h("summary", {}, "🎚 Filters"), kindChips, whenChips);
  const pname = id => (S.projects.find(p => p.id === id) || {}).name || id;
  const url = it => `/preview/${it.project}/${encodeURI(it.path)}`;
  const chip = (on, label, fn, title) => h("button", { class: "tchip" + (on ? " on" : ""), type: "button", "aria-pressed": String(on), title: title || "", onclick: fn }, label);
  function shown() {
    const cut = days ? Date.now() / 1000 - days * 86400 : 0;
    return items.filter(it => (!picked.length || picked.includes(it.project)) && (!cut || (it.mtime || 0) >= cut)
      && (!kind || (kind === "kept" ? !!it.kept : LIB_KIND(it.path) === kind)));
  }
  function paint() {
    projChips.replaceChildren(chip(!picked.length, `🌐 All projects`, () => { picked = []; store.set("liball.projects", picked); more = 0; paint(); }),
      ...S.projects.filter(p => items.some(it => it.project === p.id)).map(p => chip(picked.includes(p.id), `${p.sensitive ? "🔒" : "📁"} ${p.name}`, () => {
        picked = picked.includes(p.id) ? picked.filter(x => x !== p.id) : picked.concat(p.id); store.set("liball.projects", picked); more = 0; paint(); })));
    kindChips.replaceChildren(...KINDS.map(([k, n]) => chip(k === kind, n, () => { kind = k; store.set("liball.kind", k); more = 0; paint(); })));
    whenChips.replaceChildren(...WHEN.map(([d, n]) => chip(d === days, `🕑 ${n}`, () => { days = d; store.set("liball.days", d); more = 0; paint(); })));
    const list = shown(), cutAt = list.slice(0, 48 + more);
    count.textContent = items.length ? `${list.length} of ${items.length} things${picked.length ? ` · ${picked.length} project${picked.length === 1 ? "" : "s"}` : " · all projects"}` : "Nothing made yet. What you make shows up here.";
    strip.replaceChildren(...cutAt.map(it => { const k = LIB_KIND(it.path), name = it.path.split("/").pop();
      return h("button", { class: "libtile" + (cur === it ? " on" : ""), type: "button", title: `${pname(it.project)} · ${it.path}`, "aria-label": `Open ${name} from ${pname(it.project)}`, onclick: () => open(it) },
        k === "pic" ? h("img", { src: url(it), alt: "", loading: "lazy", decoding: "async" }) : k === "vid" ? h("video", { src: url(it) + "#t=0.5", preload: "metadata", playsinline: true, muted: true }) : h("span", { class: "ln" }, name),
        h("span", { class: "lk", "aria-hidden": "true" }, LIB_ICON[k]), it.kept ? h("span", { class: "lkept", title: "Kept" }, `#${it.kept}`) : null,
        picked.length === 1 ? null : h("span", { class: "lp" }, pname(it.project))); }),
      ...(list.length > cutAt.length ? [h("button", { class: "libtile", type: "button", title: "Show more", onclick: () => { more += 96; paint(); } }, `+${list.length - cutAt.length}`)] : []));
  }
  const pl = libPlayer({ list: () => shown(), cur: () => cur, open: it => open(it), kind: it => LIB_KIND(it.path), box: big });
  function goTo(it, msg) { store.set("libgo", { project: it.project, path: it.path }); store.set("libopen", true); store.set("wbtab", "code");
    store.set("project", it.project); trail = []; view = "start"; render(); if (msg) navNote(msg); }
  function open(it) {
    cur = it; const k = LIB_KIND(it.path), u = url(it), name = it.path.split("/").pop();
    const body = k === "pic" ? h("img", { src: u, alt: name }) : k === "vid" ? h("video", { src: u, controls: true, playsinline: true, preload: "metadata" })
      : k === "page" ? h("iframe", { src: u, sandbox: "allow-scripts allow-forms allow-modals", referrerpolicy: "no-referrer", title: name, style: "width:100%;height:60vh;border:1px solid var(--line);border-radius:12px" })
      : h("pre", {}, "⏳");
    if (k === "doc") { if (/\.(md|txt)$/i.test(name)) fetch(u).then(r => r.text()).then(t => { body.textContent = t.slice(0, 60000); }).catch(() => { body.textContent = "Couldn't open it here — use ⬇ Download."; });
      else body.textContent = `📄 ${name} — ⬇ Download opens it.`; }
    big.hidden = false;
    big.replaceChildren(h("div", { class: "runbar" }, h("b", {}, `${LIB_ICON[k]} ${name}`),
        h("button", { class: "btn pri", type: "button", title: "Opens it in its project, ready to make the next version", onclick: () => goTo(it, "✏️ Opened in its project — use ✏️ Change this under it.") }, "✏️ Change this"),
        h("button", { class: "btn", type: "button", onclick: () => goTo(it) }, `↗ Go to ${pname(it.project)}`),
        h("a", { class: "btn", href: u, download: name }, "⬇"), h("a", { class: "btn", href: u, target: "_blank", rel: "noopener", title: "Full size" }, "⤢"),
        h("button", { class: "btn", type: "button", "aria-label": "Close", onclick: () => { cur = null; pl.stop(); big.hidden = true; big.replaceChildren(); paint(); } }, "✖")), pl.bar(),
      h("div", { class: "note wherepath" }, `📁 ${pname(it.project)} · 📍 ${it.path}`), body);
    pl.hook(body, k); paint(); big.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
  (async () => {
    const all = await Promise.all(S.projects.map(async p => {
      const [r, sh] = await Promise.all([api(`/api/preview/files?project=${encodeURIComponent(p.id)}`), api(`/api/shelf?project=${encodeURIComponent(p.id)}`)]);
      if (!r.ok) return [];
      const kept = {}; if (sh.ok) (sh.kept || []).forEach(x => (x.files || []).forEach(f => { kept[f] = x.n; }));
      return (r.files || []).filter(f => LIB_KIND(f.path) && !/^repos\//.test(f.path)).map(f => ({ ...f, project: p.id, kept: kept[f.path] || 0 }));
    }));
    items = all.flat().sort((a, b) => (b.mtime || 0) - (a.mtime || 0));
    picked = picked.filter(id => S.projects.some(p => p.id === id));
    paint();
  })();
  if (!S.flags.preview) return [offCard("preview", "📚", "Library")];
  /* Argus 2026-11-25: on a phone 10 project chips pushed the first picture to y=450 of 738 — fold them there */
  const projSum = h("summary", {}, "📁 Projects"), projFold = h("details", { class: "libfilt", open: matchMedia("(min-width: 700px)").matches }, projSum, projChips);
  const paint0 = paint; paint = () => { paint0(); projSum.textContent = `📁 Projects — ${picked.length ? picked.map(pname).join(", ") : "all"}`; };
  box.append(h("h2", { style: "margin:4px 0" }, "📚 Everything you've made"), projFold, filt, count, big, strip);
  return [box];
}

function render() {
  const main = $("#main"); main.innerHTML = "";
  clearInterval(pvTimer); pvTimer = null; pvPoll = null; clearTimeout(agTimer); clearTimeout(cmpTimer);
  clearTimeout(liveTimer); if (liveMsg) { removeEventListener("message", liveMsg); liveMsg = null; } if (livePanel) { livePanel.close(); livePanel = null; }
  main.classList.toggle("wide", view === "start" || view === "library" || view === "live" || (view === "preview" && !!S.flags.preview));
  paintProjects();
  const path = PATHS.find(p => p.id === view);
  let kids;
  if (view === "start") kids = startView();
  else if (view === "welcome") kids = welcomeView();
  else if (view === "library") kids = libraryAllView();
  else if (view === "chat") kids = chatView();
  else if (view === "preview") kids = previewView();
  else if (view === "agent") kids = agentView();
  else if (view === "review") kids = reviewView();
  else if (view === "compare") kids = compareView();
  else if (view === "live") kids = liveView();
  else if (view === "settings") kids = settingsView();
  else if (view === "memory") kids = memoryView();
  else if (view === "prompt") kids = promptView();
  else kids = [offCard(path.flag, path.sym, path.name, path.later)];
  main.append(...kids);
  $("#back").disabled = false;
  store.set("view", view);
}

(async function boot() {
  const r = await api("/api/state");
  if (!r.ok) { $("#main").innerHTML = ""; $("#main").append(h("div", { class: "offcard" }, h("div", { class: "big" }, "🔌"), h("h2", {}, "The Lab server isn't answering."))); return; }
  S = r;
  { const qp = new URLSearchParams(location.search).get("p");                     /* 🎨 P1b: /?p=<id> from the project wall */
    if (qp && (S.projects || []).some(x => x.id === qp)) { store.set("project", qp); history.replaceState(null, "", "/workbench"); } }
  paintBar();
  /* 2026-11-25 (Scott, pick 2A): every open starts at 🚪 Continue / Pick / New — then a clean slate */
  view = "welcome"; render();
  loadContent().then(() => { if (C.tree) { paintProjects(); if (view === "welcome") render(); } }).catch(() => {});   /* 🎨 P1 */
  if (/^#(memory|reflector)$/.test(location.hash || "")) go("memory");   /* 🧠 direct link: /#memory */
  if (/yours=/.test(location.hash || "")) openYours();   /* 👉 a #yours= link: skip 🚪 and land on the glowing button */
})();

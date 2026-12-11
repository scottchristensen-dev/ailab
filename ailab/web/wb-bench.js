/* 🧪 Workbench views + bench: views, workbench, cast, video breakdown — split out of index.html (Lab upgrade U2, 2026-12-01). Classic script: shares globals with the other wb-*.js, load order = index.html order. */
/* ---------- views ---------- */
function offCard(flag, sym, name, later) {
  return h("div", { class: "offcard", id: "offcard", role: "status" },
    h("div", { class: "big", "aria-hidden": "true" }, "⏸"),
    h("h2", {}, `${sym} ${name} — not switched on yet`),
    h("p", {}, "Nothing is sent and nothing is spent."),
    h("details", {}, h("summary", {}, "ℹ️ Why?"),
      h("p", {}, later ? `This part arrives in build step ${later}.`
        : "Each part is switched on by Scott, one at a time, after it is tested (step M7). Order: 💬 Ask models → 👁 Live preview → 🤖 Agent → ⚖️ Compare.")));
}
function diffPre(text) {
  const pre = h("pre", { class: "diff" });
  String(text || "").split("\n").forEach(l => pre.append(h("span", { class:
    l.startsWith("@@") ? "hunk" : l.startsWith("+") && !l.startsWith("+++") ? "add" : l.startsWith("-") && !l.startsWith("---") ? "del" : "" }, l + "\n")));
  return pre;
}
/* ⤢ Enlarge (2026-11-23): wraps a textarea; the button (or Esc) toggles a near-full-screen view. Typing is never lost —
   it is the same element, just restyled. */
function growBox(ta, label) {
  const wrap = h("div", { class: "boxwrap" });
  const btn = h("button", { class: "ib grow", type: "button", title: `Enlarge the ${label}`, "aria-label": `Enlarge the ${label}`, "aria-pressed": "false" }, "⤢");
  const set = (on) => { wrap.classList.toggle("big", on); btn.textContent = on ? "⤡" : "⤢"; btn.setAttribute("aria-pressed", String(on));
    btn.title = btn.ariaLabel = `${on ? "Shrink" : "Enlarge"} the ${label}`; ta.focus(); };
  btn.onclick = () => set(!wrap.classList.contains("big"));
  wrap.addEventListener("keydown", e => { if (e.key === "Escape" && wrap.classList.contains("big")) { e.preventDefault(); e.stopPropagation(); set(false); } });
  wrap.append(ta, btn);
  return wrap;
}

/* 🧱 Pane layout (2026-11-23): order + widths live on this device (store "wblayout"); the code pane is the flexible one.
   Gutters are real buttons: drag with pointer capture, or focus and use ← → (16px a step). ◀ ▶ swap a pane with its neighbour. */
const PANES = ["agent", "code"], PANE_MIN = { files: 150, code: 280, agent: 300 };
function wbLayout() { const l = store.get("wblayout2", null); return l && Array.isArray(l.order) && l.order.length === PANES.length && PANES.every(x => l.order.includes(x)) ? { order: l.order, widths: l.widths || {} } : { order: [...PANES], widths: {} }; }
function wbSave(l) { store.set("wblayout2", l); }
function wbResetLayout() { store.set("wblayout2", null); render(); }
function layoutPanes(sec, panes) {
  const l = wbLayout();
  sec.classList.add("custom");               // 2026-11-23: gutters are grid cells too — always lay out all 5 columns (first launch wrapped)
  sec.replaceChildren();
  const cols = [];
  l.order.forEach((id, i) => {
    if (i) { sec.append(gutter(l.order[i - 1], id)); cols.push("12px"); }
    sec.append(panes[id]);
    cols.push(id === "code" ? "minmax(0, 1fr)" : l.widths[id] ? `${l.widths[id]}px` : "minmax(320px, 0.5fr)");
  });
  sec.style.gridTemplateColumns = cols.join(" ");
  function gutter(a, b) {
    const target = a !== "code" ? a : b, sign = a !== "code" ? 1 : -1;   // the side pane this gutter resizes, and which way grows it
    const g = h("button", { class: "gutter", type: "button", role: "separator", "aria-orientation": "vertical",
      "aria-label": `Resize ${target} pane. Drag, or use the left and right arrow keys.` });
    const cur = () => l.widths[target] || panes[target].getBoundingClientRect().width;
    const clamp = (w) => Math.round(Math.max(PANE_MIN[target], Math.min(w, sec.clientWidth - 12 - PANE_MIN.code)));
    const apply = (w) => { l.widths[target] = clamp(w); wbSave(l); layoutPanes(sec, panes); };
    let x0 = 0, w0 = 0, live = null;
    g.addEventListener("pointerdown", e => { if (e.button !== 0) return; x0 = e.clientX; w0 = cur(); live = w0; g.setPointerCapture(e.pointerId); e.preventDefault(); });
    g.addEventListener("pointermove", e => { if (!g.hasPointerCapture(e.pointerId)) return; live = clamp(w0 + sign * (e.clientX - x0));
      const c = [...cols]; c[l.order.indexOf(target) * 2] = `${live}px`; sec.style.gridTemplateColumns = c.join(" "); });   // cols, not a split string: "minmax(0, 1fr)" holds a space
    g.addEventListener("lostpointercapture", () => { if (live != null) apply(live); live = null; });
    g.addEventListener("keydown", e => { if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return; e.preventDefault();
      const k = [...sec.querySelectorAll(".gutter")].indexOf(g); apply(cur() + (e.key === "ArrowRight" ? 16 : -16) * sign); sec.querySelectorAll(".gutter")[k].focus(); });
    return g;
  }
}
function paneBar(id, title, sec, panes) {
  const mv = (d) => { const L = wbLayout(), o = [...L.order], j = o.indexOf(id), k = j + d; if (k < 0 || k > PANES.length - 1) return; [o[j], o[k]] = [o[k], o[j]];
    wbSave({ order: o, widths: L.widths }); layoutPanes(sec, panes); const b = sec.querySelector(`[data-pane="${id}"] .panebar .ib`); if (b) b.focus(); };
  return h("div", { class: "panebar" }, h("h2", {}, title),
    h("button", { class: "ib", type: "button", "aria-label": `Move ${id} pane left`, title: "Move left", onclick: () => mv(-1) }, "◀"),
    h("button", { class: "ib", type: "button", "aria-label": `Move ${id} pane right`, title: "Move right", onclick: () => mv(1) }, "▶"));
}

/* 🛠 The workbench — front page. Left: files. Middle: code, changes waiting, preview, run output. Right: the task box + agent steps. */
/* 📚 Library (2026-11-24, Scott: "easy access to a library of content built so far in the individual project folders").
   Every picture, video, piece of writing and page in this project's folder, newest first. Tap one → it opens big right here. */
const LIB_KIND = f => /\.(png|jpe?g|webp|gif)$/i.test(f) ? "pic" : /\.(mp4|webm|mov)$/i.test(f) ? "vid" : /\.(md|txt|pdf|docx)$/i.test(f) ? "doc" : /\.html?$/i.test(f) ? "page" : "";
const LIB_ICON = { pic: "🖼", vid: "🎬", doc: "📝", page: "🌐" };
/* 🎭 R1 (Scott 2026-11-25): the global cast — one library every project pulls from. castPicker is also the start screen
   of 📖 Story and 🎬 Rebuild: "♻️ Reuse a cast" (pick list) · "🆕 Make a new one" (🎲 the Lab designs N distinct people). */
/* ⭐ asset library M1 (Scott 2026-11-25): any picture → a character card in the global cast (Hermes). Adults only. */
function charForm(pid, rel, onDone) {
  const note = h("span", { class: "note", role: "status" });
  const name = h("input", { type: "text", maxlength: "40", placeholder: "Name (e.g. Mara)", "aria-label": "Character name" });
  const age = h("input", { type: "number", min: "18", max: "120", value: "25", "aria-label": "Age, 18 or over" });
  const brief = h("textarea", { rows: "2", maxlength: "600", placeholder: "A few words — look, style, who they are (optional)", "aria-label": "Short description" });
  const here = h("input", { type: "checkbox", checked: true });
  const form = h("div", { class: "charform" });
  const save = h("button", { class: "btn pri", type: "button" }, "⭐ Save character");
  save.onclick = async () => {
    if (!name.value.trim()) { note.textContent = "✏️ Give the character a name."; name.focus(); return; }
    if (!(+age.value >= 18)) { note.textContent = "🔞 Characters are adults only — age 18 or over."; age.focus(); return; }
    save.disabled = true; note.textContent = "💾 Saving to the global cast…";
    const r = await api("/api/cast/character", { project: pid, path: rel, name: name.value, age: +age.value, brief: brief.value, use_here: here.checked });
    save.disabled = false;
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Not saved."}`; return; }
    note.textContent = `⭐ ${r.name} saved to the global cast` + (r.joined ? " and added to this project's cast — new pictures keep this face." : r.note ? ` — ${r.note}` : ".");
    form.querySelectorAll("input,textarea").forEach(x => { x.disabled = true; }); save.hidden = true;
    if (onDone) onDone(r);
  };
  form.append(h("b", {}, "⭐ Make a character from this picture"), h("label", {}, "Name", name), h("label", {}, "Age (18+)", age),
    h("label", {}, "Short description", brief), h("label", { class: "askrow" }, here, "Use in this project now"),
    h("div", { class: "runbar" }, save, h("button", { class: "btn", type: "button", onclick: () => form.remove() }, "✕ Close"), note));
  setTimeout(() => name.focus(), 0);
  return form;
}
/* ✏️ Edit a picture (mage lessons M2, 2026-11-27): 🔁 refine the whole picture, or 🖌 paint the part to change —
   only that part is redrawn (local SDXL on gandalf, $0). White on black mask → /api/picture/mask → a 🖼 run whose
   batch carries {edit: {src, mask, strength}}. EDIT_START is set by the workbench (its startWith). */
let EDIT_START = null;
function editBtn(pid, rel) {
  const b = h("button", { class: "btn", type: "button", title: "Redraw this picture, or paint the part to change (local, $0)" }, "✏️ Edit");
  b.onclick = () => editDialog(pid, rel);
  return b;
}
function editDialog(pid, rel) {
  const old = document.getElementById("editdlg"); if (old) old.remove();
  const note = h("span", { class: "note", role: "status" });
  const img = h("img", { src: `/preview/${pid}/${encodeURI(rel)}?v=${Date.now()}`, alt: "The picture to edit", style: "max-width:100%;max-height:48vh;display:block;border-radius:8px" });
  const cv = h("canvas", { style: "position:absolute;inset:0;width:100%;height:100%;touch-action:none;cursor:crosshair", "aria-label": "Paint over the part to change" });
  const mask = document.createElement("canvas");
  const wrap = h("div", { style: "position:relative;width:fit-content;max-width:100%;margin:0 auto" }, img, cv);   /* M2 check: ≤ 48vh so ✏️ Make it stays on screen */
  const words = h("input", { type: "text", placeholder: "What should it become? e.g. a red silk dress · golden hour light", "aria-label": "What it should become" });
  const brush = h("input", { type: "range", min: "8", max: "120", value: "40", "aria-label": "Brush size" });
  const str = h("input", { type: "range", min: "15", max: "100", value: "55", "aria-label": "How much may change" });
  const strTxt = h("span", { class: "note" }, "");
  const takes = h("select", { "aria-label": "How many takes" }, ...[1, 2, 3, 4].map(n => h("option", { value: String(n) }, `${n} take${n > 1 ? "s" : ""}`)));
  let painted = false, drawing = false, last = null, history = [];
  const sync = () => { strTxt.textContent = `${painted ? "🖌 painted part" : "🔁 whole picture"} · change ${str.value}%`; };
  img.onload = () => {
    const k = Math.min(1, 1024 / Math.max(img.naturalWidth, img.naturalHeight));
    [cv, mask].forEach(c => { c.width = Math.round(img.naturalWidth * k); c.height = Math.round(img.naturalHeight * k); });
    const m = mask.getContext("2d"); m.fillStyle = "#000"; m.fillRect(0, 0, mask.width, mask.height);
  };
  const pt = e => { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) * cv.width / r.width, (e.clientY - r.top) * cv.height / r.height]; };
  const line = (a, z) => {
    const r = Number(brush.value) * cv.width / cv.getBoundingClientRect().width;
    for (const [c, col] of [[cv.getContext("2d"), "rgba(200,70,60,0.55)"], [mask.getContext("2d"), "#fff"]]) {
      c.strokeStyle = col; c.lineWidth = r; c.lineCap = c.lineJoin = "round";
      c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(z[0], z[1]); c.stroke();
    }
  };
  cv.onpointerdown = e => { if (!cv.width) return; cv.setPointerCapture(e.pointerId); drawing = true; last = pt(e);
    history.push([cv.getContext("2d").getImageData(0, 0, cv.width, cv.height), mask.getContext("2d").getImageData(0, 0, mask.width, mask.height), painted, str.value]);
    if (history.length > 20) history.shift(); line(last, last); if (!painted) { painted = true; str.value = "100"; } sync(); };
  cv.onpointermove = e => { if (!drawing) return; const p2 = pt(e); line(last, p2); last = p2; };
  cv.onpointerup = cv.onpointercancel = () => { drawing = false; };
  const undo = h("button", { class: "btn", type: "button", onclick: () => { const x = history.pop(); if (!x) return;
    cv.getContext("2d").putImageData(x[0], 0, 0); mask.getContext("2d").putImageData(x[1], 0, 0); painted = x[2]; if (!painted && x[3]) str.value = x[3]; sync(); } }, "↩ Undo");   /* M2 check: no paint left → slider back to what it was */
  const clear = h("button", { class: "btn", type: "button", onclick: () => { cv.getContext("2d").clearRect(0, 0, cv.width, cv.height);
    const m = mask.getContext("2d"); m.fillStyle = "#000"; m.fillRect(0, 0, mask.width, mask.height); painted = false; history = []; str.value = "55"; sync(); } }, "🧽 Clear paint");
  str.oninput = sync;
  const go = h("button", { class: "btn pri", type: "button" }, "✏️ Make it");
  go.onclick = async () => {
    const t = words.value.trim();
    if (!t) { note.textContent = "Say what it should become first."; words.focus(); return; }
    if (!EDIT_START) { note.textContent = "Open the 🖼 workbench first."; return; }
    go.disabled = true; note.textContent = "⏳";
    let maskRel = "";
    if (painted) {
      const r = await api("/api/picture/mask", { project: pid, data: mask.toDataURL("image/png") });
      if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message}`; go.disabled = false; return; }
      maskRel = r.path;
    }
    const r = await EDIT_START(t, { n: Number(takes.value), edit: { src: rel, mask: maskRel, strength: Number(str.value) / 100 } });
    go.disabled = false;
    if (r && r.ok === false) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Didn't start."}`; return; }
    d.close(); d.remove();
  };
  const d = h("dialog", { id: "editdlg", "aria-label": "Edit this picture", style: "max-width:min(96vw,720px)" },
    h("h3", {}, "✏️ Edit this picture"),
    h("p", { class: "note" }, "Paint over the part to change (only that part is redrawn), or don't paint to redraw the whole picture. Paint the whole space the new thing should fill — it can't grow past your paint. Local on gandalf, $0."),
    wrap, h("div", { class: "runbar" }, h("label", {}, "🖌 Brush ", brush), undo, clear),
    words, h("div", { class: "runbar" }, h("label", {}, "How much may change ", str), strTxt),
    h("div", { class: "runbar" }, takes, go, h("button", { class: "btn", type: "button", onclick: () => { d.close(); d.remove(); } }, "✕ Close")), note);
  document.body.append(d); sync(); d.showModal(); words.focus();
}
/* 🦴 Copy pose (mage M4, 2026-11-27): this picture becomes the 🦴 Pose source — new pictures copy its pose (local SDXL, $0). */
function poseBtn(pid, rel) {
  const b = h("button", { class: "btn", type: "button", title: "New pictures copy this picture's pose (local, $0). Change it in 📥 Source." }, "🦴 Copy pose");
  b.onclick = async () => {
    b.disabled = true;
    const r = await api("/api/refs/pin", { project: pid, path: rel, role: "pose" });
    b.disabled = false;
    b.textContent = r.ok ? "🦴 Pose set ✓ — type what to make" : `${r.icon || "⚠️"} ${r.message || "Couldn't set it."}`;
    if (r.ok && typeof rateNotify === "function") rateNotify(pid);
  };
  return b;
}
/* ✨ Enhance (mage M3, 2026-11-27): faces + 2× detailed / 4× fast on the model that made the picture — local, $0.
   Rides the edit route: batch {edit: {src, finish: {face, upscale}}} → Hermes image_make finish_image. */
function enhanceBtn(pid, rel) {
  const b = h("button", { class: "btn", type: "button", title: "Fix faces and make it bigger (local, $0)" }, "✨ Enhance");
  b.onclick = () => enhanceDialog(pid, rel);
  return b;
}
function enhanceDialog(pid, rel) {
  const old = document.getElementById("enhdlg"); if (old) old.remove();
  const note = h("span", { class: "note", role: "status" });
  const face = h("input", { type: "checkbox", checked: true, "aria-label": "Fix faces" });
  const ups = [[1, "Same size"], [2, "⬆ 2× detailed (~3–6 min)"], [4, "⬆ 4× fast (~1 min)"]].map(([v, t]) =>
    h("label", { class: "tchip", style: "display:inline-flex;gap:6px;align-items:center;min-height:44px" },
      h("input", { type: "radio", name: "enhup", value: String(v), checked: v === 2 }), t));
  const words = rel.split("/").pop().replace(/\.[a-z]+$/i, "").replace(/^\d{8}-\d{6}-/, "").replace(/[-_]+/g, " ").trim() || "the picture";
  const go = h("button", { class: "btn pri", type: "button" }, "✨ Enhance it");
  go.onclick = async () => {
    const up = Number((document.querySelector('input[name="enhup"]:checked') || {}).value || 2);
    if (up === 1 && !face.checked) { note.textContent = "Pick faces, a bigger size, or both."; return; }
    if (!EDIT_START) { note.textContent = "Open the 🖼 workbench first."; return; }
    go.disabled = true; note.textContent = "⏳";
    const r = await EDIT_START(`${words} (enhanced)`, { n: 1, edit: { src: rel, finish: { face: face.checked, upscale: up } } });
    go.disabled = false;
    if (r && r.ok === false) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Didn't start."}`; return; }
    d.close(); d.remove();
  };
  const d = h("dialog", { id: "enhdlg", "aria-label": "Enhance this picture", style: "max-width:min(96vw,560px)" },
    h("h3", {}, "✨ Enhance this picture"),
    h("img", { src: `/preview/${pid}/${encodeURI(rel)}?v=${Date.now()}`, alt: "The picture to enhance",
               style: "max-width:100%;max-height:36vh;display:block;margin:0 auto;border-radius:8px" }),
    h("p", { class: "note" }, "Redone on the model that made it, on gandalf, $0. The original stays; the new one is saved beside it."),
    h("label", { style: "display:flex;gap:8px;align-items:center;min-height:44px" }, face, "🙂 Fix faces"),
    h("div", { class: "runbar" }, ...ups),
    h("div", { class: "runbar" }, go, h("button", { class: "btn", type: "button", onclick: () => { d.close(); d.remove(); } }, "✕ Close")), note);
  document.body.append(d); d.showModal();
}
function charBtn(pid, rel, onDone) {
  const b = h("button", { class: "btn", type: "button", title: "Save this person as a character card — reuse the face in any project" }, "⭐ Make a character");
  b.onclick = () => {
    const bar = b.closest(".runbar") || b.parentElement, nx = bar.nextElementSibling;
    if (nx && nx.classList.contains("charform")) { nx.remove(); return; }
    bar.after(charForm(pid, rel, onDone));
  };
  return b;
}
/* 📇 Characters shelf (asset library M1): every saved character as a small card — tap for details, 📌 use it here. */
function charShelf(pid) {
  const box = h("div", {}), grid = h("div", { class: "charshelf" }), note = h("span", { class: "note", role: "status" });
  const find = h("input", { type: "search", placeholder: "🔎 Find a character", "aria-label": "Find a character" });
  let chars = [], here = [], openId = "";
  const pic = path => `/api/cast/pic?path=${encodeURIComponent(path)}`;
  async function load() {
    const x = await api(`/api/cast?project=${encodeURIComponent(pid)}`);
    if (!x.ok) { note.textContent = `${x.icon || "⚠️"} ${x.message || "The global cast isn't reachable."}`; return; }
    chars = x.characters || []; here = (x.chosen && x.chosen.ids) || []; paint();
  }
  async function detail(c) {
    const d = h("div", { class: "chardetail" }, "⏳");
    const r = await api(`/api/cast/one?id=${encodeURIComponent(c.id)}`), full = r.ok ? r.character : c, on = here.includes(c.id);
    const used = (full.used_by || []).map(u => u.project).filter(Boolean);
    const act = async (path, msg) => { const a = await api(path, { project: pid, id: c.id });
      note.textContent = a.ok ? (a.note || msg) : `${a.icon || "⚠️"} ${a.message}`; if (a.ok) { here = a.ids || here; paint(); } };
    d.replaceChildren(h("b", {}, `${full.name} · ${full.age != null ? full.age : "age ?"}`), h("span", {}, full.brief || ""),
      (full.sheet_paths || []).length ? h("div", { class: "sheet" }, ...full.sheet_paths.map(s => h("img", { src: pic(s), alt: "", loading: "lazy" }))) : h("span", { class: "note" }, "No character sheet yet."),
      h("span", { class: "note" }, used.length ? `Used in: ${used.join(" · ")}` : "Not used in a project yet."),
      h("div", { class: "runbar" }, on ? h("button", { class: "btn", type: "button", onclick: () => act("/api/cast/leave", `✕ ${c.name} is off this project's cast (the card stays).`) }, "✕ Take off this project")
        : h("button", { class: "btn pri", type: "button", onclick: () => act("/api/cast/use", `📌 ${c.name} is in this project's cast — new pictures keep this face.`) }, "📌 Use in this project"),
        h("button", { class: "btn", type: "button", title: "Type it in any picture or video prompt — the Lab keeps this face (🏷 mage M1)",
          onclick: () => copyText("@" + full.name.replace(/\s+/g, ""), note) }, `🏷 @${full.name.replace(/\s+/g, "")}`),
        h("button", { class: "btn", type: "button", onclick: () => { openId = ""; paint(); } }, "✕ Close")));
    return d;
  }
  function paint() {
    const q = find.value.trim().toLowerCase();
    const xs = chars.filter(c => !q || `${c.name} ${c.brief || ""}`.toLowerCase().includes(q));
    const cards = [];
    xs.forEach(c => {
      cards.push(h("button", { class: "charcard" + (here.includes(c.id) ? " here" : ""), type: "button", "aria-expanded": String(openId === c.id),
        onclick: () => { openId = openId === c.id ? "" : c.id; paint(); } },
        c.anchor_path ? h("img", { src: pic(c.anchor_path), alt: "", loading: "lazy" }) : h("span", {}, "🎭"),
        h("b", {}, c.name), h("span", { class: "note" }, `${c.age != null ? c.age : "?"}${here.includes(c.id) ? " · 📌 here" : ""}${c.uses ? ` · ${c.uses} project${c.uses > 1 ? "s" : ""}` : ""}`)));
      if (openId === c.id) { const slot = h("div", { class: "chardetail" }, "⏳"); cards.push(slot); detail(c).then(d => slot.replaceWith(d)); }
    });
    grid.replaceChildren(...(cards.length ? cards : [h("p", { class: "note" }, chars.length ? "No character matches." : "No characters yet — ⭐ Make a character on any picture.")]));
  }
  find.oninput = paint;
  box.append(h("div", { class: "runbar" }, find, h("button", { class: "btn", type: "button", onclick: load }, "🔄"), note), grid);
  box.refresh = load; load();
  return box;
}
function castPicker(p, hooks, opts) {
  opts = opts || {};
  const box = h("div", { class: "castpick", id: opts.id || "castpick" }), note = h("span", { class: "note", role: "status" });
  async function paint() {
    const x = await api(`/api/cast?project=${encodeURIComponent(p.id)}`);
    if (!x.ok) { box.replaceChildren(h("span", { class: "note" }, `${x.icon || "⚠️"} ${x.message || "The global cast isn't reachable."}`)); return x; }
    const chars = x.characters || [], casts = x.casts || [], ch = x.chosen || {}, byId = Object.fromEntries(chars.map(c => [c.id, c]));
    const thumb = c => h("span", { class: "chip", title: c.brief || c.name }, c.anchor_path ? h("img", { src: `/api/cast/pic?path=${encodeURIComponent(c.anchor_path)}`, alt: "", style: "height:44px;border-radius:6px;vertical-align:middle" }) : null, ` ${c.name}`);
    const rows = [];
    if (ch.ids && ch.ids.length) rows.push(h("div", { class: "trow" }, h("span", {}, `This project uses: 🎭 ${ch.cast}`), ...ch.ids.map(i => byId[i]).filter(Boolean).map(thumb)));
    const picks = casts.map(c => ({ name: c.name, ids: c.ids }));
    /* live 2026-11-25: the list opened on the first saved cast ("Mara & Dina") while the project used Aria & Ben — it now opens on the one in use */
    const inUse = c => ch.cast === c.name && [...(ch.ids || [])].sort().join() === [...c.ids].sort().join();   /* same people, any order (live: Ben,Aria vs Aria,Ben) */
    const sel = h("select", { "aria-label": "Saved casts" }, ...(picks.length ? picks.map((c, i) => h("option", { value: String(i), selected: inUse(c) }, `🎭 ${c.name} (${c.ids.length})${inUse(c) ? " ✓ in use" : ""}`)) : [h("option", { value: "" }, "— no saved casts yet —")]));
    const reuse = h("button", { class: "btn pri", type: "button", disabled: !picks.length, onclick: async () => {
      const c = picks[+sel.value]; if (!c) return; const r = await api("/api/cast/choose", { project: p.id, name: c.name, ids: c.ids });
      note.textContent = r.ok ? `♻️ Using ${c.name} in this project.` : `${r.icon || "⚠️"} ${r.message}`; if (r.ok) { paint(); if (opts.onPick) opts.onPick(r); } } }, "♻️ Reuse a cast");
    const mark = () => { const c = picks[+sel.value]; const u = !!c && inUse(c); reuse.disabled = !c || u; reuse.textContent = u ? "✓ In use" : "♻️ Reuse a cast"; };
    sel.addEventListener("change", mark); mark();
    const n = h("select", { "aria-label": "How many people" }, ...[2, 3, 4].map(k => h("option", { value: String(k), selected: k === 2 }, `${k} people`)));
    const make = h("button", { class: "btn", type: "button", disabled: !(hooks && hooks.castDesign), title: "The Lab designs them — different hair, build and outfit colours on purpose — then 👁 checks it can tell them apart and makes a character sheet each",
      onclick: () => { hooks.castDesign(+n.value, opts.forWhat || ""); note.textContent = "🎲 Designing a new cast — watch 🤖 Make."; } }, "🆕 Make a new one");
    rows.push(h("div", { class: "trow" }, sel, reuse), h("div", { class: "trow" }, n, make));
    if (chars.length) rows.push(h("div", { class: "trow", style: "flex-wrap:wrap" }, h("span", {}, `All characters (${chars.length}):`), ...chars.slice(0, 24).map(thumb)));
    if (opts.importBtn) rows.push(h("div", { class: "trow" }, h("button", { class: "btn", type: "button", title: "Copies this project's 📌 reference pictures into the global cast — the originals stay here",
      onclick: async () => { const r = await api("/api/cast/import", { project: p.id }); note.textContent = r.ok ? `⬆ Copied ${r.copied.length} into the global cast — check each one's age.` : `${r.icon || "⚠️"} ${r.message}`; if (r.ok) paint(); } }, "⬆ Copy my 📌 references into the global cast")));
    box.replaceChildren(...rows, note);
    return x;
  }
  box.refresh = paint;
  paint();
  return box;
}
/* "130/24 steps" (live 2026-11-25): the step limit is the coding agent's. Story, batch, picture, video and doc runs
   log many steps and never stop on that limit, so they show a plain count. */
function stepsWords(run) {
  const n = run.real_steps != null ? run.real_steps : (run.steps || []).length;
  const own = run.picture || run.batch || run.video || run.docmode;
  return own ? `${n} step${n === 1 ? "" : "s"}` : `${n}/${run.step_cap} steps`;
}
/* 🎞 M4 (Scott 2026-11-25): video breakdown — scenes with what is shown, what is said and a shot recipe; ask across
   videos; 🎬 Make one like this (his cast swapped in) · 📌 Use frame as reference. Hermes does the work, $0 on gandalf. */
function breakdownBox(p, hooks) {
  const box = h("div", { class: "bdbox", id: "bdbox" }), note = h("span", { class: "note", role: "status" });
  const list = h("div", { class: "bdlist" }), sheet = h("div", { class: "bdsheet" }), hits = h("div", { class: "bdhits" });
  const fmt = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
  const pic = fp => h("img", { src: `/api/breakdown/pic?path=${encodeURIComponent(fp)}`, alt: "", loading: "lazy", style: "width:100%;max-width:360px;border-radius:8px" });
  const q = h("input", { type: "search", placeholder: "Ask across your videos — e.g. hand slap, kitchen, close-up", "aria-label": "Search video breakdowns" });
  async function search() {
    if (!q.value.trim()) { hits.replaceChildren(); return; }
    const r = await api(`/api/breakdown/search?q=${encodeURIComponent(q.value.trim())}`);
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message}`; return; }
    hits.replaceChildren(...(r.hits || []).map(x => h("button", { class: "bdhit btn", type: "button", onclick: () => openSheet(x.id, x.scene - 1) },
      pic(x.frame_path), h("span", {}, `${x.title} · scene ${x.scene} · ${fmt(x.start)}`), h("span", { class: "note" }, x.shown.slice(0, 120)))),
      (r.hits || []).length ? "" : h("span", { class: "note" }, "Nothing matched."));
  }
  const sbtn = h("button", { class: "btn", type: "button", onclick: search }, "🔎 Ask");
  q.addEventListener("keydown", e => { if (e.key === "Enter") search(); });
  async function openSheet(id, focus) {
    const r = await api(`/api/breakdown?id=${encodeURIComponent(id)}`);
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message}`; return; }
    const act = (path, sc, ok) => async () => { const x = await api(path, { project: p.id, id, scene: sc });
      if (!x.ok) { note.textContent = `${x.icon || "⚠️"} ${x.message}`; return; } ok(x); };
    const cards = (r.scenes || []).map(s => h("div", { class: "bdscene", id: `bd-${id}-${s.i}` },
      pic(s.frame_path),
      h("div", {}, h("b", {}, `Scene ${s.i + 1} · ${fmt(s.start)}–${fmt(s.end)}`),
        h("p", {}, h("b", {}, "Shown: "), s.caption || "—"), h("p", {}, h("b", {}, "Said: "), s.said || "—"),
        h("p", { class: "note" }, h("b", {}, "Recipe: "), ["subject", "setting", "motion", "framing", "camera", "light"].map(k => `${k}: ${(s.recipe || {})[k] || "—"}`).join(" · ")),
        h("div", { class: "runbar" },
          h("button", { class: "btn pri", type: "button", disabled: !(hooks && hooks.make), title: "This shot's recipe as words, with your chosen cast in place of the people — a picture run you can watch in 🤖 Make",
            onclick: act("/api/breakdown/make", s.i, x => { hooks.make(x.task); note.textContent = `🎬 Started: ${x.task.slice(0, 90)}…${x.cast.length ? "" : " (no cast chosen — people stay as person A/B)"}`; }) }, "🎬 Make one like this"),
          h("button", { class: "btn", type: "button", onclick: act("/api/breakdown/frame", s.i, x => { note.textContent = `📌 Frame copied to ${x.path} and pinned as a reference.`; }) }, "📌 Use frame as reference"),
          h("button", { class: "btn", type: "button", disabled: !(hooks && hooks.motionFill), title: "This scene's movement becomes a motion preset (poses + camera on gandalf, $0)",
            onclick: () => { hooks.motionFill({ mode: "pull", path: r.path, start: s.start, end: Math.min(s.end, s.start + 30), moments: 4 }); note.textContent = "🏃 Pulling the motion — watch 🤖 Make, then name it and save it."; } }, "🏃 Use this motion")))));
    sheet.replaceChildren(h("div", { class: "trow" }, h("b", {}, `🎞 ${r.title || r.name}`), h("span", { class: "note" }, `${r.count} scenes · ${Math.round(r.duration || 0)} s${r.private ? " · 🔒 private" : ""}${r.state !== "done" ? ` · ⏸ ${r.state}` : ""}`),
      h("button", { class: "btn", type: "button", onclick: () => sheet.replaceChildren() }, "✕ Close")), ...cards);
    const f = focus != null && document.getElementById(`bd-${id}-${focus}`); if (f) f.scrollIntoView({ block: "center", behavior: "smooth" });
  }
  async function paint() {
    const r = await api("/api/breakdowns");
    if (!r.ok) { list.replaceChildren(h("span", { class: "note" }, `${r.icon || "⚠️"} ${r.message || "Hermes isn't reachable."}`)); return; }
    const xs = r.breakdowns || [];
    list.replaceChildren(...(xs.length ? xs.map(b => h("button", { class: "btn", type: "button", onclick: () => openSheet(b.id) },
      `🎞 ${b.title || b.name} (${b.count})${b.state === "done" ? "" : " ⏸"}`)) : [h("span", { class: "note" }, "No videos broken down yet — open a video in 📚 Library and tap 🎞 Break it down.")]));
  }
  async function start(path) {
    note.textContent = "🎞 Starting the breakdown on gandalf ($0)…";
    const r = await api("/api/breakdown/start", { project: p.id, path });
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message}`; return; }
    if (r.state === "done") { note.textContent = "🎞 Already broken down."; paint(); return openSheet(r.id); }
    const t0 = Date.now();
    const tick = async () => { const s = await api(`/api/breakdown/status?key=${encodeURIComponent(r.key)}`);
      if (!s.ok) { note.textContent = `${s.icon || "⚠️"} ${s.message}`; return; }
      if (s.state === "running") { note.textContent = `🎞 ${(s.detail || {}).phase || "working"} — ${Math.round((Date.now() - t0) / 1000)} s ($0, on gandalf). You can close the page; it keeps going.`; return setTimeout(tick, 3000); }
      if (s.state === "done") { note.textContent = "✅ Breakdown ready."; paint(); return openSheet(r.id); }
      note.textContent = `⚠️ ${(s.error || {}).message || "It stopped."} 👉 ${(s.error || {}).fix || "Tap 🎞 Break it down again."}`; };
    tick();
  }
  box.start = start;
  box.open = openSheet;   /* 🎬 a Harvest #yours=bd: link opens a scene here */
  box.replaceChildren(h("div", { class: "trow" }, q, sbtn), hits, list, sheet, note);
  paint();
  return box;
}
/* 📖 M3 Story (Scott 2026-11-25): pick a cast (♻️ reuse / 🆕 make), say the idea, pick ⚡ Short / 📚 Long / ✍️ Words,
   ▶ Make the story → one chapter per run: 📚 bible → 🗒 shots → 🖼 stills (cast as references, 👁 checked) → 🎞 clips →
   🎙 voice → one film. 📚 Story bible = what every later chapter must respect; edit it here. */
/* 🎬 R3 (Scott 2026-11-25): rebuild a video with his own cast. Start screen = ♻️ reuse / 🆕 make a cast · pick a broken-down
   video · 🔁 whole / 🎯 pick scenes · level · sound · voice · clip path. ⚖️ Review = original and rebuild side by side, in sync,
   a score per shot, 🔁 retry one shot. Results are 🔒 personal. */
function rebuildBox(p, hooks) {
  const box = h("div", { class: "rbbox", id: "rbbox" }), note = h("span", { class: "note", role: "status" });
  const sel = (label, pairs, pick) => h("select", { "aria-label": label }, ...pairs.map(([k, v]) => h("option", { value: String(k), selected: String(k) === String(pick) }, v + (String(k) === String(pick) ? " ⭐" : ""))));
  const src = h("select", { "aria-label": "Which video to rebuild" }), strip = h("div", { class: "rbstrip", hidden: true });
  const mode = sel("Whole video or pick scenes", [["whole", "🔁 Whole video"], ["pick", "🎯 Pick scenes"]], "whole");
  const level = sel("How close", [[2, "🎯 Same shots (framing + camera)"], [3, "🏃 Same movement — hosted, price shown first"]], 2);
  const audio = sel("Sound", [["narrate", "✍️ New words + narrator"], ["keep", "🔊 Keep the original sound"], ["silent", "🔇 Silent"]], "narrate");
  const voice = sel("Voices", [["narrator", "🎙 One narrator"], ["each", "🗣 A voice per character"], ["lipsync", "👄 Talking, lip sync — hosted, not available yet"]], "narrator");
  const clips = sel("How the shots move", [["free", "🆓 Pan-and-zoom ($0)"], ["local", "🏠 AI motion on this computer ($0, slow)"], ["venice", "💲 Venice AI motion (price first)"]], "free");
  const review = h("div", { class: "rbreview" }), list = h("div", { class: "bdlist" });
  let scenes = [];
  async function loadScenes() {
    if (!src.value) return;
    const r = await api(`/api/breakdown?id=${encodeURIComponent(src.value)}`);
    scenes = r.ok ? (r.scenes || []) : [];
    strip.replaceChildren(...scenes.map(s => h("label", { class: "rbscene" }, h("input", { type: "checkbox", value: String(s.i), checked: true }),
      h("img", { src: `/api/breakdown/pic?path=${encodeURIComponent(s.frame_path)}`, alt: "", loading: "lazy" }), ` ${s.i + 1}`)));
  }
  mode.addEventListener("change", () => { strip.hidden = mode.value !== "pick"; if (!strip.hidden && !strip.childElementCount) loadScenes(); });
  src.addEventListener("change", () => { strip.replaceChildren(); if (mode.value === "pick") loadScenes(); });
  const cfg = extra => ({ bd: src.value, mode: mode.value, picks: mode.value === "pick" ? [...strip.querySelectorAll("input:checked")].map(i => +i.value) : [],
    level: +level.value, audio: audio.value, voice: voice.value, clips: clips.value, ...(extra || {}) });
  const go = h("button", { class: "btn pri", type: "button", onclick: () => {
    if (!src.value) { note.textContent = "🎞 Pick a broken-down video first (open a video → 🎞 Break it down)."; return; }
    if (!(hooks && hooks.rebuild)) return;
    hooks.rebuild(`Rebuild “${src.selectedOptions[0].textContent}” with my cast`, cfg());
    note.textContent = "🎬 Rebuild started — watch 🤖 Make. Then ⚖️ Review below."; } }, "▶ Rebuild it");
  async function openReview(bd) {
    const r = await api(`/api/rebuild?project=${encodeURIComponent(p.id)}&bd=${encodeURIComponent(bd)}`);
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message}`; return; }
    const tab = r.table || [];
    const orig = h("video", { src: `/api/rebuild/src?project=${encodeURIComponent(p.id)}&bd=${encodeURIComponent(bd)}`, muted: true, playsinline: true, preload: "metadata" });
    const out = h("video", { src: r.film ? `/preview/${p.id}/${encodeURI(r.film)}` : "", controls: true, playsinline: true, preload: "metadata" });
    const srcT = t => { for (const x of tab) if ((t >= x.out_start && t < x.out_end) || x === tab[tab.length - 1]) {
      const f = Math.max(0, Math.min(1, (t - x.out_start) / ((x.out_end - x.out_start) || 1))); return x.src_start + f * (x.src_end - x.src_start); } return 0; };
    const sync = () => { const want = srcT(out.currentTime); if (Math.abs(orig.currentTime - want) > 0.3) orig.currentTime = want; };
    out.addEventListener("play", () => { sync(); orig.play().catch(() => {}); });
    out.addEventListener("pause", () => orig.pause());
    out.addEventListener("seeked", sync);
    out.addEventListener("timeupdate", sync);
    const shots = (r.beats || []).map(x => { const e = x.eyes || {}, bad = (x.identity || []).concat(x.clip_identity || []);
      return h("div", { class: "trow" + (bad.length || (e.score != null && e.score < 70) ? " warn" : "") },
        x.still ? h("img", { src: `/preview/${p.id}/${encodeURI(x.still)}`, alt: "", style: "height:56px;border-radius:6px" }) : null,
        h("span", {}, `Shot ${x.k + 1} · scene ${x.scene + 1} · ${x.seconds} s · ${e.score != null ? `👁 ${e.score}%` : "👁 —"}`
          + (bad.length ? ` · ⚠️ ${bad.join(", ")}` : "") + (x.error ? ` · ❌ ${x.error}` : "")),
        h("button", { class: "btn", type: "button", title: "Play both from this shot", onclick: () => { out.currentTime = tab.find(t => t.k === x.k)?.out_start || 0; } }, "▶ Jump"),
        h("button", { class: "btn", type: "button", title: "Re-make only this shot — the others stay as they are", onclick: () => { hooks.rebuild(`Retry shot ${x.k + 1} of “${r.title}”`, { ...(r.settings || {}), bd, retry: x.k }); note.textContent = `🔁 Re-making shot ${x.k + 1} only — watch 🤖 Make.`; } }, "🔁 Retry this shot")); });
    const keep = h("button", { class: "btn pri", type: "button", disabled: !r.film, onclick: async () => { const k = await api("/api/batch/keep", { project: p.id, path: r.film, keep: true }); note.textContent = k.ok ? "✅ Kept — it's on your 📚 Library shelf (🔒 personal)." : `⚠️ ${k.message}`; } }, "✅ Keep whole rebuild");
    review.replaceChildren(h("div", { class: "trow" }, h("b", {}, `⚖️ ${r.title} — 🔒 personal`), h("button", { class: "btn", type: "button", onclick: () => review.replaceChildren() }, "✕ Close")),
      ...(r.notes || []).map(n => h("p", { class: "note" }, n)),
      h("div", { class: "rbpair" }, h("figure", {}, orig, h("figcaption", { class: "note" }, "Original (follows the rebuild)")), h("figure", {}, out, h("figcaption", { class: "note" }, "Your rebuild"))),
      ...shots, h("div", { class: "runbar" }, keep));
    review.scrollIntoView({ block: "start", behavior: "smooth" });
  }
  async function paint() {
    const b = await api("/api/breakdowns");
    const done = b.ok ? (b.breakdowns || []).filter(x => x.state === "done") : [];
    src.replaceChildren(...(done.length ? done.map(x => h("option", { value: x.id }, `${x.title || x.name}${x.private ? " 🔒" : ""} (${x.count} scenes)`)) : [h("option", { value: "" }, "— no broken-down videos yet —")]));
    const rr = await api(`/api/rebuild?project=${encodeURIComponent(p.id)}`);
    list.replaceChildren(...((rr.ok && rr.rebuilds) || []).map(x => h("button", { class: "btn", type: "button", onclick: () => openReview(x.bd) }, `⚖️ ${x.title} (${x.shots} shots)`)));
  }
  box.replaceChildren(castPicker(p, hooks, { id: "rbcast", forWhat: "a video rebuild" }),
    h("div", { class: "trow" }, h("span", {}, "Video:"), src), h("div", { class: "trow" }, mode, level), strip,
    h("div", { class: "trow" }, audio, voice, clips),
    recipeRow("rebuild", () => ({ mode: mode.value, level: +level.value, audio: audio.value, voice: voice.value, clips: clips.value }),
      v => { for (const [k, el] of [["mode", mode], ["level", level], ["audio", audio], ["voice", voice], ["clips", clips]]) if (k in v) el.value = String(v[k]);
        strip.hidden = mode.value !== "pick"; }),
    h("div", { class: "runbar" }, go, h("button", { class: "btn", type: "button", onclick: paint }, "↻")),
    h("div", { class: "trow" }, h("span", {}, "⚖️ Review a rebuild:"), list), review, note);
  paint();
  return box;
}
/* 🧾 U5.2 recipes as forms (2026-12-01): save the form's settings under a name; a recipe chip fills the form back in.
   One file for the whole Lab (<lab home>/recipes.json) — Creator Studio reads the same format. The idea words are never saved. */
function recipeRow(kind, getValues, setValues) {
  const row = h("div", { class: "trow recrow" }), note = h("span", { class: "note", role: "status" });
  const name = h("input", { type: "text", maxlength: 60, placeholder: "Name these settings, e.g. Spooky short", "aria-label": "Recipe name" });
  const chips = h("span", {});
  async function paint() {
    const r = await api(`/api/recipes?kind=${encodeURIComponent(kind)}`);
    chips.replaceChildren(...((r.ok && r.recipes) || []).map(x => h("span", { class: "livechip" },
      h("button", { class: "chip", type: "button", title: Object.entries(x.values).map(([k, v]) => `${k}: ${v}`).join(" · "),
        onclick: () => { setValues(x.values); note.textContent = `🧾 “${x.name}” filled in — change anything, then start.`; } }, `${x.icon} ${x.name}`),
      h("button", { class: "chip", type: "button", "aria-label": `Delete recipe ${x.name}`, title: "Delete this recipe", style: "min-width:44px",
        onclick: async () => { await api("/api/recipes/delete", { id: x.id }); paint(); } }, "✕"))));
  }
  const save = h("button", { class: "btn", type: "button", onclick: async () => {
    const r = await api("/api/recipes/save", { kind, name: name.value, values: getValues() });
    note.textContent = r.ok ? `💾 Saved “${r.recipe.name}” — tap it next time.` : `${r.icon || "⚠️"} ${r.message || "Not saved."}`;
    if (r.ok) { name.value = ""; paint(); } } }, "💾 Save as recipe");
  row.append(h("span", {}, "🧾 Recipes:"), chips, name, save, note);
  paint();
  return row;
}
/* 🎞 U5.2 One clip as a form: the 🎬 video run's questions (length · shape · start from) picked here, so it never stops to
   ask them. The 🎞 storyboard tap (U5.1) still comes before the clip is made. */
function clipBox(p, hooks) {
  const box = h("div", { class: "clipbox", id: "clipbox" }), note = h("span", { class: "note", role: "status" });
  const idea = h("textarea", { rows: 2, placeholder: "What happens in the clip, in your words", "aria-label": "Clip idea" });
  const sel = (label, pairs, pick) => h("select", { "aria-label": label }, ...pairs.map(([k, v]) => h("option", { value: k, selected: k === pick }, v + (k === pick ? " ⭐" : ""))));
  const length = sel("Length", [["5 seconds", "5 seconds"], ["8 seconds", "8 seconds"], ["10 seconds", "10 seconds"]], "5 seconds");
  const shape = sel("Shape", [["Tall (phone)", "Tall (phone)"], ["Wide (screen)", "Wide (screen)"], ["Square", "Square"]], "Tall (phone)");
  const path = h("select", { "aria-label": "Start from" });
  api("/api/video_paths").then(r => { const on = (r.paths || []).filter(x => x.on);
    path.replaceChildren(...on.map(x => h("option", { value: x.id, selected: x.star }, x.label + (x.star ? " ⭐" : "")))); });
  const values = () => ({ length: length.value, shape: shape.value, path: path.value });
  const setValues = v => { if (v.length) length.value = v.length; if (v.shape) shape.value = v.shape; if (v.path) path.value = v.path; };
  const go = h("button", { class: "btn pri", type: "button", onclick: () => {
    if (!idea.value.trim()) { note.textContent = "✍️ Say what happens first."; idea.focus(); return; }
    hooks.clip(idea.value.trim(), values());
    note.textContent = "🎞 Making the first frame — you'll get a tap before the clip."; } }, "▶ Make the clip");
  box.append(idea, h("div", { class: "trow" }, length, shape, path), recipeRow("clip", values, setValues), h("div", { class: "runbar" }, go), note);
  return box;
}
function storyBox(p, hooks) {
  const box = h("div", { class: "storybox", id: "storybox" }), note = h("span", { class: "note", role: "status" });
  const idea = h("textarea", { rows: 3, placeholder: "Your story idea, in your words — e.g. two rivals race to light the lighthouse in a storm", "aria-label": "Story idea" });
  const sel = (label, obj, pick) => h("select", { "aria-label": label }, ...Object.entries(obj).map(([k, v]) => h("option", { value: k, selected: k === pick }, v + (k === pick ? " ⭐" : ""))));
  const bibleFold = h("details", { class: "libtoss", id: "storybible" }, h("summary", {}, "📚 Story bible"));
  const chapList = h("div", { class: "storych" });
  let form, clips, narr, fresh;
  async function paint() {
    const x = await api(`/api/story?project=${encodeURIComponent(p.id)}`);
    if (!x.ok) { note.textContent = `${x.icon || "⚠️"} ${x.message || "Story isn't reachable."}`; return; }
    form = sel("Story length", x.forms, "short"); clips = sel("How the shots move", x.clips, "free");
    form.addEventListener("change", () => { clips.disabled = form.value === "words"; });
    narr = h("input", { type: "checkbox", checked: true }); fresh = h("input", { type: "checkbox", checked: !x.bible.title });
    const go = h("button", { class: "btn pri", type: "button", onclick: () => {
      if (!idea.value.trim() && !x.bible.title) { note.textContent = "✍️ Say the idea first."; idea.focus(); return; }
      hooks.story(idea.value.trim() || x.bible.title, { form: form.value, clips: clips.value, narrate: narr.checked, new: fresh.checked });
      note.textContent = "📖 Making the story — watch 🤖 Make and the Stage."; } }, x.bible.title && !fresh.checked ? `▶ Next chapter (${x.next})` : "▶ Make the story");
    fresh.addEventListener("change", () => { go.textContent = fresh.checked || !x.bible.title ? "▶ Make the story" : `▶ Next chapter (${x.next})`; });
    const b = x.bible, lines = a => (a || []).join("\n");
    const f = { title: h("input", { value: b.title || "", "aria-label": "Title" }), tone: h("input", { value: b.tone || "", "aria-label": "Tone" }),
      people: h("textarea", { rows: 3, "aria-label": "People — one per line: Name — who they are" }, lines((b.people || []).map(q => `${q.name} — ${q.who}`))),
      when: h("input", { value: b.when || "", "aria-label": "When — time of day, light, weather" }),
      places: h("textarea", { rows: 2, "aria-label": "Places, one per line" }, lines(b.places)),
      props: h("textarea", { rows: 2, "aria-label": "Things that come back from shot to shot, one per line" }, lines(b.props)), rules: h("textarea", { rows: 2, "aria-label": "Rules, one per line" }, lines(b.rules)),
      facts: h("textarea", { rows: 4, "aria-label": "Facts so far, one per line" }, lines((b.facts || []).map(q => `${q.ch}: ${q.fact}`))) };
    const split = t => t.value.split("\n").map(s => s.trim()).filter(Boolean);
    const save = h("button", { class: "btn", type: "button", onclick: async () => {
      const r = await api("/api/story/bible", { project: p.id, bible: { title: f.title.value, tone: f.tone.value, when: f.when.value,
        people: split(f.people).map(s => { const [n, ...w] = s.split(/\s+[—-]\s+/); return { name: n, who: w.join(" — ") }; }),
        places: split(f.places), props: split(f.props), rules: split(f.rules), facts: split(f.facts).map(s => { const m = s.match(/^(\d+):\s*(.+)$/); return m ? { ch: +m[1], fact: m[2] } : { ch: 0, fact: s }; }) } });
      note.textContent = r.ok ? "💾 Story bible saved — the next chapter follows it." : `${r.icon || "⚠️"} ${r.message}`; } }, "💾 Save the bible");
    const lab = (t, el) => h("label", { class: "chk", style: "display:block;margin:6px 0" }, t, h("br"), el);
    bibleFold.replaceChildren(h("summary", {}, `📚 Story bible${b.title ? ` — “${b.title}” · 🔗 ${(b.facts || []).length} facts` : " — written by the first chapter"}`),
      lab("Title", f.title), lab("Tone", f.tone), lab("🕒 When (time, light, weather)", f.when), lab("👥 People (Name — who)", f.people), lab("📍 Places", f.places),
      lab("🧳 Things that come back (motorbikes, the package…)", f.props), lab("📏 Rules", f.rules), lab("🔗 Facts so far (chapter: fact)", f.facts), save);
    chapList.replaceChildren(...(x.chapters || []).slice().reverse().slice(0, 8).map(c => h("div", { class: "trow" },
      h("span", {}, `📖 Ch ${c.n} · ${(c.shots || []).length} shots`),
      c.film ? h("a", { class: "btn", href: `/preview/${p.id}/${encodeURI(c.film)}`, target: "_blank" }, "🎞 Film") : null,
      c.prose ? h("a", { class: "btn", href: `/preview/${p.id}/${encodeURI(c.prose)}`, target: "_blank" }, "📝 Read") : null,
      h("span", { class: "note" }, (c.outline || "").slice(0, 90)))));
    box.replaceChildren(
      h("div", { class: "note" }, "1 · 🎭 Who is in it"), castPicker(p, hooks, { id: "storycastpick", forWhat: "a story" }),
      h("div", { class: "note" }, "2 · ✍️ The idea"), idea,
      h("div", { class: "trow", style: "flex-wrap:wrap" }, form, clips),
      h("div", { class: "trow", style: "flex-wrap:wrap" }, h("label", { class: "chk" }, narr, " 🎙 Narrator voice"), h("label", { class: "chk" }, fresh, " 🆕 New story")),
      recipeRow("story", () => ({ form: form.value, clips: clips.value, narrate: narr.checked }),
        v => { if (v.form) form.value = v.form; if (v.clips) clips.value = v.clips; if ("narrate" in v) narr.checked = !!v.narrate; clips.disabled = form.value === "words"; }),
      h("div", { class: "runbar" }, go), note, bibleFold, chapList);
  }
  box.refresh = paint;
  paint();
  return box;
}
/* ▶ Library player (Scott 2026-11-25: "click through the media or have it autoplay … slide-shows through and also plays videos
   as they come … options to toggle on/off"). ◀ ▶ / swipe / ← → step through what the filters show; ▶ Slideshow moves on by itself
   (loops); 🎬 Play videos = a video plays to the end then moves on (off = the slideshow skips videos); 📝 Writing & pages = include
   them in the slideshow (off by default; ◀ ▶ always reaches them); ⏱ seconds per picture; ⛶ full screen. Shared by both Libraries. */
function libPlayer(o) {   /* o: { list() → items, cur() → item, open(item), kind(item) → "pic"|"vid"|"doc"|"page", box } */
  let on = !!store.get("libplay.on", false), vids = store.get("libplay.vids", true), docs = !!store.get("libplay.docs", false),
    secs = +store.get("libplay.secs", 5) || 5, timer = 0, body = null, bk = "";
  const ok = k => k === "pic" || (k === "vid" && vids) || ((k === "doc" || k === "page") && docs);
  function step(dir, auto) {
    clearTimeout(timer);
    const L = o.list(); if (!L.length) return;
    let i = L.indexOf(o.cur());
    for (let n = 0; n < L.length; n++) {
      i = (i + dir + L.length) % L.length;
      if (!auto || ok(o.kind(L[i]))) return o.open(L[i]);
    }
    on = false; store.set("libplay.on", false); paintBar();   /* nothing the slideshow may show — stop */
  }
  const later = () => { clearTimeout(timer); const b = body; timer = setTimeout(() => { if (on && b && b.isConnected && !o.box.hidden) step(1, true); }, secs * 1000); };
  function run() {
    clearTimeout(timer);
    if (!body) return;
    if (bk === "vid") {
      body.onended = () => { if (on && vids && body.isConnected) step(1, true); };
      body.onerror = () => { if (on && body.isConnected) step(1, true); };
      if (on && vids) {   /* a video that won't start in 15 s (slow phone / network, Argus 2026-11-25) is skipped, never a stuck slideshow */
        const b = body; b.onplaying = () => clearTimeout(timer);
        timer = setTimeout(() => { if (on && b.isConnected && !o.box.hidden && b.currentTime < 0.1) step(1, true); }, 15000);
        b.muted = false; b.play().catch(() => { b.muted = true; b.play().catch(() => later()); }); return; }
    }
    if (on && (bk !== "vid" || !vids)) later();
  }
  let bar = null;
  const tog = (pressed, label, title, fn) => h("button", { class: "tchip" + (pressed ? " on" : ""), type: "button", "aria-pressed": String(pressed), title, onclick: fn }, label);
  function paintBar() {
    if (!bar) return;
    const sel = h("select", { "aria-label": "Seconds per picture", title: "Seconds each picture stays up",
      onchange: e => { secs = +e.target.value; store.set("libplay.secs", secs); run(); } },
      ...[3, 5, 8, 12].map(s => h("option", { value: s, selected: s === secs }, `⏱ ${s} s`)));
    bar.replaceChildren(
      h("button", { class: "btn", type: "button", "aria-label": "Previous", title: "Previous (←)", onclick: () => step(-1, false) }, "◀"),
      h("button", { class: "btn", type: "button", "aria-label": "Next", title: "Next (→)", onclick: () => step(1, false) }, "▶"),
      tog(on, on ? "⏸ Slideshow on" : "▶ Slideshow", "Moves on by itself; loops at the end", () => { on = !on; store.set("libplay.on", on); paintBar(); run(); }),
      tog(vids, vids ? "🎬 Play videos ✓" : "🎬 Play videos", "On: each video plays to the end, then the slideshow moves on. Off: the slideshow skips videos.",
        () => { vids = !vids; store.set("libplay.vids", vids); paintBar(); run(); }),
      tog(docs, docs ? "📝 Writing & pages ✓" : "📝 Writing & pages", "Include writing and web pages in the slideshow (◀ ▶ always reaches them)",
        () => { docs = !docs; store.set("libplay.docs", docs); paintBar(); }),
      sel,
      h("button", { class: "btn", type: "button", "aria-label": "Full screen", title: "Full screen (Esc to leave)",
        onclick: () => { document.fullscreenElement ? document.exitFullscreen().catch(() => {}) : (o.box.requestFullscreen ? o.box.requestFullscreen().catch(() => {}) : null); } }, "⛶"));
  }
  /* swipe + arrow keys, wired once per box; the key listener drops itself when the view is gone */
  let x0 = null, y0 = 0;
  o.box.addEventListener("touchstart", e => { if (/^(VIDEO|INPUT|TEXTAREA|SELECT|PRE)$/.test(e.target.tagName)) { x0 = null; return; } const t = e.touches[0]; x0 = t.clientX; y0 = t.clientY; }, { passive: true });
  o.box.addEventListener("touchend", e => { if (x0 == null) return; const t = e.changedTouches[0], dx = t.clientX - x0, dy = t.clientY - y0; x0 = null;
    if (Math.abs(dx) > 60 && Math.abs(dx) > 1.5 * Math.abs(dy)) step(dx < 0 ? 1 : -1, false); }, { passive: true });
  const key = e => {
    if (!o.box.isConnected) { document.removeEventListener("keydown", key); return; }
    if (o.box.hidden || e.altKey || e.ctrlKey || e.metaKey || /^(INPUT|TEXTAREA|SELECT)$/.test((e.target || {}).tagName || "") || (e.target || {}).isContentEditable) return;
    if (e.key === "ArrowRight") { e.preventDefault(); step(1, false); } else if (e.key === "ArrowLeft") { e.preventDefault(); step(-1, false); }
  };
  document.addEventListener("keydown", key);
  return {
    bar() { bar = h("div", { class: "runbar libplay" }); paintBar(); return bar; },   /* fresh controls for each open() */
    hook(b, k) { body = b; bk = k; run(); },
    stop() { clearTimeout(timer); body = null; },
  };
}
function libraryBox(p, hooks) {
  const KINDS = [["", "All"], ["pic", "🖼 Pictures"], ["vid", "🎬 Videos"], ["doc", "📝 Writing"], ["page", "🌐 Pages"]];
  let files = [], kind = store.get("libkind." + p.id, ""), all = false, cur = "", keptN = {}, tossed = [], cmp = false, picks = [];
  /* 🧹 remodel M3 (Scott 2026-11-25, pick 1): ✏️ Change this — any Library item becomes the start of the next run;
     ⚖️ Compare — tap two, see them side by side. */
  const media = (f, k, u, name) => k === "pic" ? h("img", { src: u, alt: name }) : k === "vid" ? h("video", { src: u, controls: true, playsinline: true, preload: "metadata" })
    : k === "page" ? h("iframe", { src: u, sandbox: "allow-scripts allow-forms allow-modals", referrerpolicy: "no-referrer", title: name, style: "width:100%;height:60vh;border:1px solid var(--line);border-radius:12px" })
    : h("pre", {}, "⏳");
  function changeBox2(f, k) {
    if (!hooks || !hooks.change) return null;
    const ta = h("textarea", { rows: 2, "aria-label": "What to change", placeholder: "What should change? e.g. make it sunset · add a camel · bigger title" });
    const note = h("span", { class: "note", role: "status" });
    const go = h("button", { class: "btn pri", type: "button" }, "▶ Make this change ⭐");
    go.onclick = async () => {
      const t = ta.value.trim(); if (!t) { note.textContent = "✏️ Type what to change first."; ta.focus(); return; }
      go.disabled = true; note.textContent = "⏳ Finding the words it was made from…";
      const src = await api(`/api/shelf/source?project=${encodeURIComponent(p.id)}&path=${encodeURIComponent(f.path)}`);
      go.disabled = false;
      const base = src.ok && src.task ? String(src.task).split("\nChange:")[0].trim() : "";
      let task, ids = null;
      if (k === "pic" || k === "vid") {
        if (!base) { note.textContent = "❓ The Lab no longer has the words this was made from. Describe the whole thing you want in 🤖 Make instead."; return; }
        task = `${base}\nChange: ${t}`; ids = [k === "pic" ? "image" : "video"];
      } else { task = `Change ${f.path}: ${t}\nRead that file first, change only what this asks, keep everything else the same, check it, then done.`; ids = ["edit"]; }   /* 🔧 Edit existing — never a stale 🖼 chip */
      note.textContent = "▶ Starting…"; chgHint = [f.path]; shut(); paint(); hooks.change(task, ids);
    };
    ta.onkeydown = e => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); go.click(); } };
    return h("div", { class: "libchange" }, h("b", {}, "✏️ Change this"), ta, h("div", { class: "runbar" }, go, note));
  }
  function showCmp() {
    const two = picks.map(pth => files.find(f => f.path === pth)).filter(Boolean);
    big.hidden = false;
    big.replaceChildren(h("div", { class: "runbar" }, h("b", {}, two.length < 2 ? `⚖️ Tap ${2 - two.length} more to compare` : "⚖️ Side by side"),
      h("button", { class: "btn", type: "button", onclick: () => { cmp = false; picks = []; shut(); paint(); } }, "✖ Done comparing")),
      h("div", { class: "libcmp" }, two.map(f => { const k = LIB_KIND(f.path), u = url(f), name = f.path.split("/").pop(), body = media(f, k, u, name);
        if (k === "doc") { if (/\.(md|txt)$/i.test(name)) fetch(u).then(r => r.text()).then(t => { body.textContent = t.slice(0, 20000); }).catch(() => { body.textContent = "Couldn't open it here."; }); else body.textContent = `📄 ${name}`; }
        return h("figure", {}, body, h("figcaption", { class: "note" }, `${keptN[f.path] ? `#${keptN[f.path]} · ` : ""}${name}`),
          h("div", { class: "runbar" }, h("a", { class: "btn", href: u, download: name }, "⬇ Download"),
            h("button", { class: "btn", type: "button", onclick: () => { cmp = false; picks = []; open(f); } }, "👀 Open this one"))); })));
  }
  function tap(f) {
    if (!cmp) return open(f);
    picks = picks.includes(f.path) ? picks.filter(x => x !== f.path) : picks.concat(f.path).slice(-2);
    showCmp(); paint();
  }
  const tossBox = h("details", { class: "libtoss", hidden: true });
  /* 🎭 M2 (Scott 2026-11-25): 📌 up to 4 reference pictures per project keep the face; 🎭 one picture → a character sheet. */
  let refs = [];
  const castStrip = h("div", { class: "trow", id: "libcast", hidden: true });
  function paintCast() {
    castStrip.hidden = !refs.length;
    castStrip.replaceChildren(h("span", {}, `🎭 In use (${refs.length}) — new pictures here take the best 4 (set each one's job under 📥 Source):`),
      ...refs.map(r => h("span", { class: "chip" }, h("img", { src: url({ path: r }), alt: "", style: "height:40px;border-radius:6px;vertical-align:middle" }),
        h("button", { class: "btn", type: "button", "aria-label": `Take ${r.split("/").pop()} off the cast`, onclick: async () => { const x = await api("/api/refs/unpin", { project: p.id, path: r }); if (x.ok) { refs = x.refs; paintCast(); } } }, "✕"))));
  }
  async function loadCast() { const x = await api(`/api/refs?project=${encodeURIComponent(p.id)}`); refs = x.ok ? (x.refs || []) : []; paintCast(); }
  function refBar(f) {
    const note = h("span", { class: "note", role: "status" }), on = refs.includes(f.path);
    const pin = h("button", { class: "btn" + (on ? " on" : ""), type: "button", "aria-pressed": String(on), title: "Every new picture in this project keeps this face (up to 4)",
      onclick: async () => { const x = await api(on ? "/api/refs/unpin" : "/api/refs/pin", { project: p.id, path: f.path });
        if (!x.ok) { note.textContent = `${x.icon || "⚠️"} ${x.message || "Couldn't do that."}`; return; } refs = x.refs; paintCast(); open(f); } }, on ? "📌 Reference ✓" : "📌 Use as reference");
    const sheet = hooks && hooks.sheet ? h("button", { class: "btn", type: "button", title: "Front, side, three-quarter, back and face expressions of this person — 👁 checks each is the same face",
      onclick: () => { hooks.sheet(f.path); note.textContent = "🎭 Character sheet started — 5 views, watch 🤖 Make."; } }, "🎭 Character sheet") : null;
    return h("div", { class: "runbar" }, pin, sheet, charBtn(p.id, f.path, () => { if (shelfBox) shelfBox.refresh(); }), editBtn(p.id, f.path), enhanceBtn(p.id, f.path), poseBtn(p.id, f.path), note);
  }
  /* 🎨 R2 (Scott 2026-11-25): official styles — 🔒 lock a kept result's Look + model + this project's lessons; choose one here. */
  const styleBox = h("details", { class: "libtoss", id: "libstyles", hidden: true });
  async function paintStyles(kept) {
    const st = await api(`/api/styles?project=${encodeURIComponent(p.id)}`);
    if (!st.ok) { styleBox.hidden = true; return; }
    const note = h("span", { class: "note", role: "status" }), styles = st.styles || [], pr = st.proposal;
    const withLook = (kept || []).filter(x => (x.look || []).length || x.model).slice(-6).reverse();
    styleBox.hidden = !styles.length && !withLook.length && !pr;
    const lookTxt = x => [(x.look || []).join(" · "), x.model ? x.model.split("/").pop() : ""].filter(Boolean).join(" — ");
    const nameBox = ph => h("input", { type: "text", maxlength: 40, placeholder: ph, "aria-label": "Style name" });
    const said = r => { note.textContent = r.ok ? "" : `${r.icon || "⚠️"} ${r.message || "Couldn't save that."}`; if (r.ok) paintStyles(kept); };
    const rows = [];
    if (pr) { const nm = nameBox("Name it");
      const ans = async a => said(await api("/api/styles/answer", { project: p.id, sig: pr.sig, answer: a, name: nm.value }));
      rows.push(h("div", { class: "trow", id: "styleprop" }, h("span", {}, `🎨 This looks like a style — ${pr.count} kept results share ${lookTxt(pr)}. Make it official?`), nm,
        h("button", { class: "btn pri", type: "button", onclick: () => ans("yes") }, "🔒 Yes"),
        h("button", { class: "btn", type: "button", onclick: () => ans("later") }, "Not now"),
        h("button", { class: "btn", type: "button", onclick: () => ans("never") }, "Never for this look"))); }
    const sel = h("select", { "aria-label": "Official style for this project", onchange: async e => said(await api("/api/styles/choose", { project: p.id, name: e.target.value })) },
      h("option", { value: "" }, "— no official style —"), ...styles.map(s => h("option", { value: s.name, selected: s.name === st.chosen }, `🔒 ${s.name}`)));
    rows.push(h("div", { class: "trow" }, h("span", {}, "Style for this project:"), sel));
    withLook.forEach(x => { const nm = nameBox("Style name");
      rows.push(h("div", { class: "trow" }, h("span", {}, `#${x.n} · ${lookTxt(x)}`), nm,
        h("button", { class: "btn", type: "button", onclick: async () => said(await api("/api/styles/make", { project: p.id, n: x.n, name: nm.value })) }, "🔒 Make this an official style"))); });
    styleBox.replaceChildren(h("summary", {}, `🎨 Official styles${st.chosen ? ` — using 🔒 ${st.chosen}` : ""}${pr ? " · 💡 1 suggestion" : ""}`), ...rows, note);
    if (pr) styleBox.open = true;
  }
  /* 🧹 remodel M4: 📚 jump chip for the Stage bar (live check: the Library sat ~1300 px below a tall result) + 🏁 Project done */
  const jump = h("button", { class: "chip", type: "button", id: "wblibjump", title: "Jump to this project's 📚 Library", onclick: () => { el.open = true; el.scrollIntoView({ block: "start", behavior: "smooth" }); } }, "📚");
  let doneAt = 0, keptCount = 0;
  function wrap() {
    const note = h("span", { class: "note", role: "status" });
    const mark = async on => { const r = await api("/api/shelf/done", { project: p.id, done: on }); if (r.ok) { doneAt = r.done_at || 0; paint(); wrap(); } else note.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't save that."}`; };
    cur = ""; cmp = false; picks = []; big.hidden = false;
    big.replaceChildren(h("div", { class: "runbar" }, h("b", {}, `🏁 ${p.name || p.id} — ${keptCount} kept · ${files.length} in the Library`),
        h("button", { class: "btn", type: "button", onclick: () => { shut(); paint(); } }, "✖ Close")),
      h("p", { class: "note" }, doneAt ? "🏁 Marked done. Everything stays here — you can keep building any time." : "Happy with it? Mark it done, then take it where it goes next."),
      h("div", { class: "runbar" },
        doneAt ? h("button", { class: "btn", type: "button", onclick: () => mark(false) }, "↩ Not done yet") : h("button", { class: "btn pri", type: "button", onclick: () => mark(true) }, "🏁 Mark it done ⭐"),
        hooks && hooks.where ? h("button", { class: "btn", type: "button", title: "Where this project's files are, with a button to open the folder", onclick: hooks.where }, "📍 Where the files are") : null,
        hooks && hooks.ship ? h("button", { class: "btn", type: "button", title: "Hermes builds Android / Linux / Windows apps from this project", onclick: hooks.ship }, "📦 Make it an app") : null,
        hooks && hooks.fresh ? h("button", { class: "btn", type: "button", onclick: hooks.fresh }, "➕ Start a new project") : null), note);
    big.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
  const strip = h("div", { class: "libstrip" }), chips = h("div", { class: "runbar" }), big = h("div", { class: "libbig", hidden: true });
  const sum = h("summary", {}, "📚 Library"), none = h("p", { class: "note" }, "Nothing made here yet. What you make in this project shows up here.");
  let bdBox = null;
  const bdFold = h("details", { class: "libtoss", id: "libbreakdown" }, h("summary", {}, "🎞 Video breakdowns — scenes, words, shot recipes"));
  const bdEnsure = () => { if (!bdBox) { bdBox = breakdownBox(p, hooks); bdFold.append(bdBox); } return bdBox; };
  bdFold.addEventListener("toggle", () => { if (bdFold.open) bdEnsure(); });
  const bdBtn = f => h("div", { class: "runbar" }, h("button", { class: "btn", type: "button", title: "Scenes, what is shown, what is said and a shot recipe for each — on gandalf, $0",
    onclick: () => { bdFold.open = true; bdEnsure().start(f.path); bdFold.scrollIntoView({ block: "start", behavior: "smooth" }); } }, "🎞 Break it down"));
  const motBtn = (f, k) => h("div", { class: "runbar" }, h("button", { class: "btn", type: "button", disabled: !(hooks && hooks.motionFill),
    title: k === "pic" ? "Save the pose in this picture as a motion preset (poses found on gandalf, $0)" : "Pick a time range — the movement becomes a motion preset (poses + camera found on gandalf, $0)",
    onclick: () => k === "pic" ? hooks.motionFill({ mode: "result", path: f.path }) : motionPullForm(f.path, hooks, { url: url(f) }) }, "🏃 Save its motion"));
  var shelfBox = null;   // var: refBar may run before this line on a restored open picture
  const charFold = h("details", { class: "libtoss", id: "libchars" }, h("summary", {}, "📇 Characters — every saved person, tap for details"));
  charFold.addEventListener("toggle", () => { if (charFold.open && !shelfBox) { shelfBox = charShelf(p.id); charFold.append(shelfBox); } });
  const globalCast = h("details", { class: "libtoss", id: "libglobalcast" }, h("summary", {}, "🎭 Global cast — reuse a cast or make a new one"));
  globalCast.addEventListener("toggle", () => { if (globalCast.open && !globalCast.querySelector(".castpick")) globalCast.append(castPicker(p, hooks, { id: "libcastpick", importBtn: true })); }, { once: false });
  const el = h("details", { class: "libfold", id: "wblib", open: !!store.get("libopen2", true), ontoggle: e => store.set("libopen2", e.target.open) }, sum, chips, castStrip, big, strip, none, tossBox, styleBox, charFold, globalCast, bdFold);
  const url = f => `/preview/${p.id}/${encodeURI(f.path)}`;
  const isKind = (f, k) => k === "kept" ? !!keptN[f.path] : LIB_KIND(f.path) === k;
  const pl = libPlayer({ list: () => files.filter(f => !kind || isKind(f, kind)), cur: () => files.find(f => f.path === cur), open: f => open(f), kind: f => LIB_KIND(f.path), box: big });
  const shut = () => { cur = ""; pl.stop(); big.hidden = true; big.replaceChildren(); };
  function open(f) {
    cur = f.path; const k = LIB_KIND(f.path), u = url(f), name = f.path.split("/").pop();
    const body = k === "pic" ? h("img", { src: u, alt: name }) : k === "vid" ? h("video", { src: u, controls: true, playsinline: true, preload: "metadata" })
      : k === "page" ? h("iframe", { src: u, sandbox: "allow-scripts allow-forms allow-modals", referrerpolicy: "no-referrer", title: name, style: "width:100%;height:60vh;border:1px solid var(--line);border-radius:12px" })
      : h("pre", {}, "⏳");
    if (k === "doc") { if (/\.(md|txt)$/i.test(name)) fetch(u).then(r => r.text()).then(t => { body.textContent = t.slice(0, 60000); }).catch(() => { body.textContent = "Couldn't open it here — use ⬇ Download."; });
      else body.textContent = `📄 ${name} — ⬇ Download opens it.`; }
    big.hidden = false;
    big.replaceChildren(h("div", { class: "runbar" }, h("b", {}, `${LIB_ICON[k]} ${name}`), h("a", { class: "btn", href: u, download: name }, "⬇ Download"),
      h("a", { class: "btn", href: u, target: "_blank", rel: "noopener" }, "⤢ Full size"),
      h("button", { class: "btn", type: "button", onclick: () => { shut(); paint(); } }, "✖ Close")), pl.bar(),
      h("div", { class: "note wherepath", title: "Where this file is in the project folder" }, `📍 ${f.path}`), body, rateRow(p.id, { path: f.path, kind: k }, hooks.change ? (t, ids) => { shut(); paint(); hooks.change(t, ids); } : null),
      k === "pic" ? refBar(f) : k === "vid" ? bdBtn(f) : null, k === "pic" || k === "vid" ? motBtn(f, k) : null, changeBox2(f, k));
    pl.hook(body, k); paint(); big.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
  function paint() {
    const shown = files.filter(f => !kind || isKind(f, kind)), cutAt = all ? shown : shown.slice(0, 12);
    sum.textContent = `${doneAt ? "🏁 " : ""}📚 Library (${files.length})`; jump.textContent = `📚 ${files.length}`;
    none.hidden = files.length > 0;
    chips.replaceChildren(...(files.length ? KINDS.concat([["kept", "✅ Kept"]]).filter(([k]) => !k || files.some(f => isKind(f, k))) : []).map(([k, n]) =>
      h("button", { class: "tchip" + (k === kind ? " on" : ""), type: "button", "aria-pressed": String(k === kind), onclick: () => { kind = k; store.set("libkind." + p.id, k); all = false; paint(); } }, n)),
      ...(files.length > 1 ? [h("button", { class: "tchip" + (cmp ? " on" : ""), type: "button", id: "libcmpbtn", "aria-pressed": String(cmp), title: "Tap two things to see them side by side",
        onclick: () => { cmp = !cmp; picks = []; shut(); if (cmp) showCmp(); paint(); } }, "⚖️ Compare")] : []),
      ...(files.length ? [h("button", { class: "tchip" + (doneAt ? " on" : ""), type: "button", id: "libdonebtn", title: "Wrap up this project: mark it done and take it where it goes next", onclick: wrap }, doneAt ? "🏁 Done" : "🏁 Project done")] : []));
    strip.replaceChildren(...cutAt.map(f => { const k = LIB_KIND(f.path), name = f.path.split("/").pop();
      return h("button", { class: "libtile" + (f.path === cur ? " on" : "") + (picks.includes(f.path) ? " pick" : ""), type: "button", title: f.path, "aria-label": `Open ${name}`, onclick: () => tap(f) },
        k === "pic" ? h("img", { src: url(f), alt: "", loading: "lazy", decoding: "async" }) : k === "vid" ? h("video", { src: url(f) + "#t=0.5", preload: "metadata", playsinline: true }) : h("span", { class: "ln" }, name),
        h("span", { class: "lk", "aria-hidden": "true" }, LIB_ICON[k]), keptN[f.path] ? h("span", { class: "lkept", title: "Kept" }, `#${keptN[f.path]}`) : null,
        rateBadge(f.path)); }),
      ...(shown.length > cutAt.length ? [h("button", { class: "libtile", type: "button", title: "Show everything", onclick: () => { all = true; paint(); } }, `+${shown.length - cutAt.length}`)] : []));
  }
  const rateBadge = path => { const r = ((RATE[p.id] || {}).files || {})[path]; if (!r || !(r.stars || r.accepted)) return null;
    return h("span", { class: "lrate", title: `${r.accepted ? "✅ Accepted" : ""}${r.stars ? ` ${r.stars} ★` : ""}` }, `${r.accepted ? "✅" : ""}${r.stars ? r.stars + "★" : ""}`); };
  rateBus.addEventListener("change", e => { if (e.detail === p.id) rateLoad(p.id, true).then(() => { paint(); loadCast(); }); });
  async function refresh() {
    if (!S.flags.preview) { el.hidden = true; return; }
    rateLoad(p.id, true).then(() => paint());
    const r = await api(`/api/preview/files?project=${encodeURIComponent(p.id)}`);
    if (!r.ok) return;
    const sh = await api(`/api/shelf?project=${encodeURIComponent(p.id)}`);
    keptN = {}; tossed = sh.ok ? (sh.tossed || []) : []; doneAt = sh.ok ? (sh.done_at || 0) : 0; keptCount = sh.ok ? (sh.kept || []).length : 0;
    if (sh.ok) (sh.kept || []).forEach(x => (x.files || []).forEach(f => { keptN[f] = x.n; }));
    tossBox.hidden = !tossed.length;
    paintStyles(sh.ok ? sh.kept : []); loadCast();
    tossBox.replaceChildren(h("summary", {}, `🗑 Thrown away (${tossed.length}) — ↩ comes back for 30 days`), ...tossed.slice().reverse().map(x => { const note = h("span", { class: "note" });
      return h("div", { class: "trow" }, h("span", {}, `${(x.task || "").slice(0, 80) || "(no words)"} · ${(x.files || []).length} file${(x.files || []).length === 1 ? "" : "s"} · ${x.days_left} days left`),
        h("button", { class: "btn", type: "button", onclick: async () => { const b = await api("/api/shelf/restore", { project: p.id, run: x.run });
          if (!b.ok) { note.textContent = `${b.icon || "⚠️"} ${b.message || "Couldn't bring it back."}`; return; } refresh(); } }, "↩ Bring back"), note); }));
    files = (r.files || []).filter(f => LIB_KIND(f.path) && !/^repos\//.test(f.path))
      .sort((a, b) => (b.mtime || 0) - (a.mtime || 0) || (a.path < b.path ? 1 : -1));
    if (kind && !files.some(f => kind === "kept" ? !!keptN[f.path] : LIB_KIND(f.path) === kind)) kind = "";
    if (cur && !files.some(f => f.path === cur)) shut();
    picks = picks.filter(x => files.some(f => f.path === x));
    paint();
    const go2 = store.get("libgo", null);                 /* 📚 Library → ✏️ Change this / ↗ Go: open that file here */
    if (go2 && go2.project === p.id) { store.set("libgo", null); const f = files.find(x => x.path === go2.path);
      if (f) { el.open = true; open(f); setTimeout(() => el.scrollIntoView({ block: "start", behavior: "smooth" }), 50); } }
  }
  return { el, refresh, jump };
}

function startView() {
  const p = curProject();
  let tab = store.get("wbtab", "agent") === "code" ? "code" : "agent", mode = "code", curRun = null, sig = "", lastOut = 0, held = [];
  const sec = h("section", { class: "wb", id: "wb", "data-tab": tab });
  const tabBtns = [["agent", "🤖 Make"], ["code", "👀 Stage"]].map(([t, n]) =>
    h("button", { class: "tab", "data-t": t, "aria-pressed": String(t === tab), onclick: () => setTab(t) }, n));
  function setTab(t) { tab = t; store.set("wbtab", t); sec.dataset.tab = t; tabBtns.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.t === t))); }
  const fileName = h("span", { class: "wbfile", id: "wbfile" }, "—");
  const changes = h("div", { class: "changes", id: "wbchanges", "aria-live": "polite" });
  const waitNone = h("p", { class: "waitnone" }, "✅ Nothing waiting. When the AI wants to change real code, it shows up here for your OK.");
  const outSum = h("summary", {}, "▶ Run output"), outPre = h("pre", {}, "Nothing has run yet.");
  const drawer = h("details", { class: "drawer", id: "wbout" }, outSum, outPre);

  const pv = previewView({ onPick: () => { setTab("code"); if (detFold) detFold.open = true; if (filesEd && !filesEd.open) filesEd.open = true; }, onOpen: path => { fileName.textContent = path; } });
  const ag = agentView({ onRun, showChanges: () => { setTab("code"); changes.scrollIntoView({ block: "nearest" }); },
    onClear: () => { curRun = null; sig = ""; resultBox.hidden = true; } });     /* 🆕 New: the result pane empties too */

  /* ---- changes: agent edits in this project (↩ Undo) + writes held outside it (✅ Apply / ✗ Reject) ---- */
  const keptKey = "wbkept." + p.id;
  /* 2026-11-24: picture first — Before beside Now, the robot's verdict, one Keep / Undo. The code is folded away below. */
  const FR = { sandbox: "allow-scripts allow-forms allow-modals", referrerpolicy: "no-referrer" };
  const baBefore = h("iframe", { ...FR, title: "Before — the page when this run started" });
  const baNow = h("iframe", { ...FR, title: "Now — the page with the AI's changes" });
  const baWrap = h("div", { class: "ba", hidden: true }, h("figure", {}, h("figcaption", {}, "⬅️ Before"), baBefore), h("figure", {}, h("figcaption", {}, "➡️ Now"), baNow));
  const resHead = h("div", { class: "final", role: "status" }), resRobot = h("div", {}), resBtns = h("div", { class: "runbar" }), resNote = h("span", { class: "note" });
  const shipBox = h("div", { class: "shipbox", hidden: true, "aria-live": "polite" });
  const madeBox = h("div", { class: "made", hidden: true });        /* 🖼 pictures / 📝 the writing (2026-11-24) */
  const resultBox = h("div", { class: "result", id: "wbresult", hidden: true }, resHead, madeBox, baWrap, resRobot, resBtns, resNote);
  let madeSig = "";
  function paintMade(run, chg, pics, running) {
    if (run.batch) { madeBox.replaceChildren(); madeBox.hidden = true; madeSig = ""; return; }   /* 🎛 the batch grid is in the agent pane */
    const vids = run.videos || [];
    const sigNow = `${run.id}:${pics.length}:${chg.length}:${vids.length}:${run.state}`;
    if (sigNow === madeSig) return; madeSig = sigNow;
    madeBox.replaceChildren(); madeBox.hidden = true;
    const startNew = ag && ag.startWith ? (t, ids) => ag.startWith(t, ids, false) : null;
    const vb = verdictBox(p.id, run); if (vb) { madeBox.hidden = false; madeBox.append(vb); }   /* 🔁 first thing after a change */
    if (vids.length || run.video || run.docmode) {             /* 🎬 video run · 📝 doc run (2026-11-24): every file as a tile */
      vids.slice().reverse().forEach(v => {
        const url = `/preview/${p.id}/${v.path}`;
        madeBox.hidden = false;
        madeBox.append(h("figure", { class: "vidbig" }, h("video", { src: url, controls: true, playsinline: true, preload: "metadata", style: "width:100%;max-height:75vh;border-radius:12px;background:#000" }),
          h("figcaption", {}, `🎬 ${String(v.model || "").split("/").pop()} · $${(+v.usd || 0).toFixed(2)}${v.duration ? ` · ${v.duration}` : ""}${v.media_item ? " · 💾 in Media Studio" : ""}`),
          eyesBox(v.eyes, !running && ag && ag.startWith ? t => ag.startWith(t, run.ctypes && run.ctypes.length ? run.ctypes : ["video"], false) : null),
          running ? null : captureTools(p.id, v),
          running ? null : rateRow(p.id, { path: v.path, kind: "vid", run: run.id, task: run.task }, startNew),
          v.prompt ? h("details", {}, h("summary", {}, "✍️ The prompt it used"), h("p", {}, v.prompt)) : null,
          h("a", { class: "btn", href: url, download: v.path.split("/").pop() }, "⬇ Download")));
      });
      if (!vids.length && !running && (run.made || []).length) { madeBox.hidden = false;      /* 📝 a doc run: rate what it wrote */
        const m = run.made[0]; madeBox.append(h("div", { class: "note" }, `⭐ Rate what it made: ${m.path.split("/").pop()}`), rateRow(p.id, { path: m.path, kind: LIB_KIND(m.path) || "doc", run: run.id, task: run.task }, startNew)); }
      return;
    }
    if (pics.length) {                                         /* newest first, big */
      madeBox.hidden = false;
      madeBox.append(h("div", { class: "pics" }, [...pics].reverse().map(pc => {
        const url = `/preview/${p.id}/${pc.path}`;
        return h("figure", {}, h("a", { href: url, target: "_blank", rel: "noopener", title: "Open full size" }, h("img", { src: url, alt: pc.prompt ? pc.prompt.slice(0, 140) : "Picture the Lab made", loading: "lazy" })),
          h("figcaption", {}, `🎨 ${String(pc.model || "").split("/").pop()} · $${(+pc.usd || 0).toFixed(3)}${pc.seconds ? ` · ${pc.seconds} s` : ""}${pc.library ? " · 💾 in your Gallery" : ""}`),
          eyesBox(pc.eyes, !running && ag && ag.startWith ? t => ag.startWith(t, run.ctypes && run.ctypes.length ? run.ctypes : ["image"], false) : null),
          running ? null : captureTools(p.id, pc),
          running ? null : rateRow(p.id, { path: pc.path, kind: "pic", run: run.id, task: run.task, sources: pc.sources || [] }, startNew),
          pc.sources && pc.sources.length ? h("div", { class: "note" }, `🗂 Made from ${pc.sources.length} source${pc.sources.length > 1 ? "s" : ""}: ${pc.sources.map(x => x.split("/").pop()).join(", ")}`) : null,
          pc.style_from ? h("div", { class: "note" }, `🎨 Style from ${pc.style_from.split("/").pop()}`) : null,
          pc.prompt ? h("details", {}, h("summary", {}, "✍️ The prompt it used"), h("p", {}, pc.prompt),
            pc.sent ? h("p", { class: "note" }, "➡ Sent to the model (tags + 🧩 LoRA words): ", pc.sent) : null) : null,
          h("a", { class: "btn", href: url, download: pc.path.split("/").pop() }, "⬇ Download"));
      })));
      if (!running && ag && ag.startWith) {                      /* 🔁 Make another · ✏️ Change it */
        const last = pics[pics.length - 1], base = run.task.split("\nChange:")[0].split("\nStyle:")[0].split("\nShape:")[0].split("\nLook:")[0].trim();
        const keep = (last.style ? `\nStyle: ${last.style}` : "") + (last.shape ? `\nShape: ${last.shape}` : "") + ((last.look || []).length ? `\nLook: ${last.look.join(LOOK_SEP)}` : "");
        const ids = run.ctypes && run.ctypes.length ? run.ctypes : ["image"];
        const change = h("input", { type: "text", placeholder: "Say what to change — e.g. make it sunset, add a camel", "aria-label": "What to change in the picture" });
        const go = () => { if (change.value.trim()) ag.startWith(`${base}\nChange: ${change.value.trim()}${keep}`, ids, false); };
        change.onkeydown = e => { if (e.key === "Enter") go(); };
        madeBox.append(h("div", { class: "picchange" },
          h("button", { class: "btn pri", type: "button", title: "Same words and choices, a fresh picture", onclick: () => ag.startWith(base + keep, ids, false) }, "🔁 Make another ⭐")));
      }
      return;
    }
    if (!running && (run.made || []).length) {                  /* 🌐 a page / code run: rate the main file it made */
      const m = run.made.find(x => LIB_KIND(x.path)) || run.made[0];
      madeBox.hidden = false; madeBox.append(h("div", { class: "note" }, `⭐ Rate what it made: ${m.path.split("/").pop()}`), rateRow(p.id, { path: m.path, kind: LIB_KIND(m.path) || "doc", run: run.id, task: run.task }, null));
    }
  }
  /* 2026-11-24 (Scott: "too difficult to navigate"): 📦 is ALWAYS on screen at the top of this pane — no run needed. */
  const shipBar = h("div", { class: "shipbar" },
    h("button", { class: "btn pri", type: "button", title: "Hermes builds Android / Linux / Windows apps from this project (🧪 test builds only you see)",
      onclick: () => { if (!shipBox.hidden) { shipBox.hidden = true; return; } shipOpen(); } }, "📦 Make it an app"), shipBox);
  /* 2026-11-24 lab-ship M3: 📦 Make it an app — Hermes builds Android / Linux / Windows onto the 🧪 test shelf. */
  const PLAT_L = { android: "📱 Android", linux: "🐧 Linux", windows: "🪟 Windows" };
  async function shipOpen(want) {   /* want: platforms picked by the 🧩 chips (Android / Windows / Linux) */
    want = Array.isArray(want) && want.length ? want : null;
    shipBox.hidden = false; shipBox.replaceChildren(h("p", { class: "note" }, "⏳ Looking at the project…"));
    shipBox.scrollIntoView({ block: "nearest", behavior: "smooth" });
    const o = await api(`/api/ship/options?project=${encodeURIComponent(p.id)}`);
    if (!o.ok) { shipBox.replaceChildren(h("p", {}, `${o.icon || "⚠️"} ${o.message || "Can't ship this project."}`)); return; }
    if (!o.options.length) { shipBox.replaceChildren(h("p", {}, "❓ Nothing to ship yet — it needs an index.html, or a folder with project.godot.")); return; }
    const name = h("input", { type: "text", value: o.options[0].name || p.name || "", "aria-label": "App name", maxlength: 60,
      placeholder: "A real name, e.g. Starfall Tetris", title: "A real, unique name — Hermes refuses 'test' or a name another app already has" });
    /* 2026-11-24 Hermes app library: where the app lives once Scott approves it (it always starts in 🧪 Testing) */
    const HOME = [["", "🏠 Let Hermes decide"], ["Hermes", "🏛 Hermes"], ["Tools", "🧰 Tools"], ["Media & fun", "🎮 Media & fun"], ["Gifts", "🎁 Gifts (for someone else)"]];
    const home = h("select", { "aria-label": "Where it goes in the app library" }, HOME.map(([v, l]) => h("option", { value: v }, l)));
    const homeFor = (opt) => { home.value = opt && opt.kind === "godot" ? "Media & fun" : ""; };
    homeFor(o.options[0]);
    let homed = false;
    home.addEventListener("change", () => { homed = true; });
    const sel = h("select", { "aria-label": "What to ship" }, o.options.map((x, i) => h("option", { value: String(i) }, x.label)));
    let named = false;                                  // the app's own title, until Scott types a name himself
    name.addEventListener("input", () => { named = true; });
    sel.addEventListener("change", () => { if (!named) name.value = o.options[+sel.value].name || p.name || ""; if (!homed) homeFor(o.options[+sel.value]); });
    const boxes = Object.keys(PLAT_L).map(k => h("label", { class: "chk" }, h("input", { type: "checkbox", checked: !want || want.includes(k), value: k }), " " + PLAT_L[k]));
    const ori = h("select", { "aria-label": "Screen" }, [["any", "Any way up"], ["landscape", "Sideways"], ["portrait", "Upright"]].map(([v, l]) => h("option", { value: v }, l)));
    const out = h("div", {});
    const go = h("button", { class: "btn pri", type: "button" }, "📦 Build the apps ⭐");
    go.onclick = async () => {
      const opt = o.options[+sel.value], plats = boxes.map(b => b.firstChild).filter(c => c.checked).map(c => c.value);
      if (!plats.length) { out.textContent = "Tick at least one."; return; }
      go.disabled = true; out.replaceChildren(h("p", { class: "note" }, "⏳ Sending to Hermes…"));
      const s = await api("/api/ship/start", { project: p.id, name: name.value, folder: opt.folder, platforms: plats, orientation: ori.value, home_group: home.value });
      if (!s.ok) { go.disabled = false; out.replaceChildren(h("p", {}, `${s.icon || "⚠️"} ${s.message || "Hermes refused."}`)); return; }
      for (let i = 0; i < 160; i++) {                       // ≤ ~70 min of 25 s waits (first Android build is slow)
        const w = await api("/api/ship/wait", { key: s.key });
        if (!w.ok) { out.replaceChildren(h("p", {}, `${w.icon || "⚠️"} ${w.message || "Lost the job."}`)); break; }
        out.replaceChildren(h("p", { class: "note" }, "🔨 " + ((w.notes || []).slice(-1)[0] || "building…")));
        if (w.finished) { shipPaint(out, s.app, w, s.home_group); break; }
      }
      go.disabled = false;
    };
    shipBox.replaceChildren(h("b", {}, "📦 Make it an app"),
      h("p", { class: "note" }, "Hermes builds it on gandalf and puts it on the 🧪 test shelf — find it in Iris 📦 Apps, Hermes Downloads and Drive. Only you can ⬆ Release or share it."),
      h("div", { class: "runbar" }, name, sel, ori), h("div", { class: "runbar" }, home), h("div", { class: "runbar" }, ...boxes), h("div", { class: "runbar" }, go), out);
  }
  /* 🎮 U4.4: one tap — the Godot folder → an Android test build (same Hermes job as 📦, no form) */
  async function tryPhone(btn) {
    btn.disabled = true; shipBox.hidden = false;
    const out = h("div", {}); shipBox.replaceChildren(h("b", {}, "📱 Try on phone"), out);
    out.replaceChildren(h("p", { class: "note" }, "⏳ Looking at the project…"));
    shipBox.scrollIntoView({ block: "nearest", behavior: "smooth" });
    const o = await api(`/api/ship/options?project=${encodeURIComponent(p.id)}`);
    const opt = o.ok && (o.options || []).find(x => x.kind === "godot");
    if (!opt) { out.replaceChildren(h("p", {}, `${o.icon || "⚠️"} ${o.message || "No Godot project (project.godot) found here."}`)); btn.disabled = false; return; }
    const s = await api("/api/ship/start", { project: p.id, name: opt.name || p.name || "", folder: opt.folder, platforms: ["android"],
      orientation: "portrait", home_group: "Media & fun" });
    if (!s.ok) { out.replaceChildren(h("p", {}, `${s.icon || "⚠️"} ${s.message || "Hermes refused."}`)); btn.disabled = false; return; }
    for (let i = 0; i < 160; i++) {
      const w = await api("/api/ship/wait", { key: s.key });
      if (!w.ok) { out.replaceChildren(h("p", {}, `${w.icon || "⚠️"} ${w.message || "Lost the job."}`)); break; }
      out.replaceChildren(h("p", { class: "note" }, "🔨 " + ((w.notes || []).slice(-1)[0] || "building the Android app…")));
      if (w.finished) { shipPaint(out, s.app, w, s.home_group); break; }
    }
    btn.disabled = false;
  }
  function shipPaint(out, app, w, homeGroup) {
    const r = w.result || {}, rows = [];
    if (r.godot && r.godot.check) rows.push(h("li", {}, `${r.godot.check.ok ? "✅" : "❌"} Godot check — ${r.godot.check.why || ""}`));
    for (const [k, v] of Object.entries(r.platforms || {}))
      rows.push(h("li", {}, `${v.ok ? "✅" : v.ok === null ? "⏸" : "❌"} ${PLAT_L[k] || k} — ${v.ok ? "on the 🧪 test shelf" : (v.why || v.result || "failed")}`));
    const base = (okUrl(S.hermes_url || "") || homeUrl() || "").replace(/\/+$/, "");
    out.replaceChildren(h("p", {}, w.state === "done" ? `✅ ${r.name || app} v${r.version || ""} built.` : `⚠️ ${r.why || w.error || "Not built."}`),
      h("ul", {}, ...rows),
      w.state === "done" ? h("p", { class: "note" }, "🧪 In Testing · ", h("b", { class: "notready" }, "Not ready"),
        ` until you ⬆ Release it in Hermes · goes to ${homeGroup && homeGroup !== "Hermes decides" ? homeGroup : "the group Hermes picks (it asks if unsure)"}.`) : "",
      r.platforms && r.platforms.android && r.platforms.android.ok ? h("p", { class: "note" }, "📱 Phone check: Iris → More → 📦 Apps → 🧪 Test → ⬇ install, open it, play a minute.") : "",
      base ? h("p", {}, h("a", { href: `${base}/downloads#app-${encodeURIComponent(app)}`, target: "_blank", rel: "noopener" }, "Open in Hermes Downloads ↗")) : "");
  }
  let baRun = "", baSig = "";
  const changedSteps = run => run.steps.filter(s => s.diff && !s.undone);
  /* ⏪ U3.1 save points: the whole folder back to one point; the Lab saves the state now first, so going back is undoable */
  async function goBack(sha, words, note, btn) {
    if (btn && btn.dataset.armed !== "1") {                /* tap twice, no pop-up: the first tap says what will happen */
      const was = btn.textContent; btn.dataset.armed = "1"; btn.classList.add("pri"); btn.textContent = "⏪ Tap again to go back";
      note.textContent = `The whole project goes back to ${words}. The way it is now is saved first.`;
      setTimeout(() => { btn.dataset.armed = ""; btn.classList.remove("pri"); btn.textContent = was; }, 5000); return;
    }
    const a = await api("/api/agent/goback", { project: p.id, sha });
    if (!a.ok) { note.textContent = `${a.icon || "⚠️"} ${a.message || "Not changed."}`; return; }
    sig = ""; if (curRun) onRun(curRun); if (pv) pv.refresh();
    navNote(`⏪ Back to ${words}. The way it was is saved — ⏪ again to return.`);   /* a toast: the repaint just wiped the card's note (2026-12-01 Argus) */
  }
  async function undoAll() {
    let run = curRun;
    for (const s of changedSteps(run).reverse()) {
      const a = await api("/api/agent/undo", { id: run.id, n: s.n });
      if (!a.ok) { resNote.textContent = `${a.icon || "⚠️"} ${a.message || "Not undone."}`; break; }
      run = a.run;
    }
    sig = ""; onRun(run); if (pv) pv.refresh();
  }
  function paintResult(run) {
    const chg = changedSteps(run), running = run.state === "running", pics = run.pictures || [];
    if (!chg.length && !pics.length && !running && !run.why) { resultBox.hidden = true; syncStage(); return; }
    resultBox.hidden = false; syncStage();
    /* 📣 M3: while it works, the big stage card; when done, the result line */
    resHead.replaceChildren(running ? stageCard(run) : `${STATE[run.state] || run.state} — ${run.why || ""}`);
    /* ⬅️/➡️ Before / Now only for pages and apps — text shows the writing, pictures show the picture (M3) */
    const showBA = !!(S.flags.preview && run.before && chg.length && run.robot_mode !== "none" && !run.picture);
    paintMade(run, chg, pics, running);
    baWrap.hidden = !showBA;
    if (showBA) {
      if (baRun !== run.id) { baRun = run.id; baSig = ""; baBefore.src = `/preview-before/${p.id}/${run.id}/`; }
      const ns = chg.length + ":" + run.state;
      if (baSig !== ns) { baSig = ns; baNow.src = `/preview/${p.id}/?v=${Date.now()}`; }
    }
    resRobot.replaceChildren(); resBtns.replaceChildren(); resNote.textContent = "";
    const rb = run.robot;
    if (rb) resRobot.append(h("div", {}, h("b", {}, `${{ green: "🟢", yellow: "🟡", red: "🔴" }[rb.level] || "🟡"} Robot test: `), [...(rb.good || []), ...(rb.why || [])].join(" ")),
      h("div", { class: "shots" }, (rb.shots || []).map(n => h("figure", {}, h("figcaption", {}, n === "opened.png" ? "📸 When it opened" : n === "phone.png" ? "📱 On a phone (390×844)" : "📸 After the robot pressed start and some keys"),
        h("img", { src: `/api/agent/shot?id=${encodeURIComponent(run.id)}&name=${encodeURIComponent(n)}`, alt: "Robot screenshot", loading: "lazy" })))));
    if (running) return;
    /* 🔍 U3.3 second look: a different model read the plan + the changes */
    const rv = run.review;
    if (rv && rv.state === "checking") resRobot.append(h("div", { class: "note" }, "🔍 Second look — another model is reading the changes against the plan…"));
    else if (rv && rv.state === "clear") resRobot.append(h("div", {}, h("b", {}, "🔍 Second look: "), `no gaps found (${rv.model || "local model"}).`));
    else if (rv && rv.state === "accepted") resRobot.append(h("div", { class: "note" }, `🔍 Second look found ${rv.gaps.length} — you accepted it as is.`));
    else if (rv && rv.state === "gaps") {
      const rn = h("span", { class: "note" });
      resRobot.append(h("div", { class: "look" }, h("b", {}, `🔍 Second look found ${rv.gaps.length}:`), h("ul", {}, ...rv.gaps.map(g => h("li", {}, g))),
        h("div", { class: "row" },
          h("button", { class: "btn pri", type: "button", title: "The builder gets these and more steps, then checks again",
            onclick: async () => { const a = await api("/api/agent/lookfix", { id: run.id }); if (!a.ok) { rn.textContent = `${a.icon || "⚠️"} ${a.message || "Not started."}`; return; }
              store.set("agrun." + p.id, a.run.id); if (ag && ag.paint) ag.paint(a.run); else onRun(a.run); } }, "⭐ Fix these"),
          h("button", { class: "btn", type: "button", onclick: async () => { const a = await api("/api/agent/lookok", { id: run.id }); if (a.ok) onRun(a.run); else rn.textContent = `⚠️ ${a.message || ""}`; } }, "✓ Accept anyway"), rn)));
    }
    const kept = store.get(keptKey, []), open = chg.filter(s => !kept.includes(run.id + ":" + s.n));
    if (run.can_continue && ag) resBtns.append(h("button", { class: "btn pri", type: "button", title: "Give it more steps and carry on from where it stopped", onclick: () => ag.more(run) }, "▶ Continue ⭐"));
    if (run.can_resume && ag) resBtns.append(h("button", { class: "btn pri", type: "button", title: "The Lab restarted mid-run — carry on from the last step", onclick: () => ag.more(run, "resume") }, "▶ Resume ⭐"));
    if (open.length) resBtns.append(
      h("button", { class: run.can_continue || run.can_resume ? "btn" : "btn pri", type: "button", title: "The changes are already in this project. Keep clears them from this list.",
        onclick: () => { store.set(keptKey, kept.concat(open.map(s => run.id + ":" + s.n)).slice(-200)); sig = ""; onRun(run); } }, run.can_continue ? "✓ Keep as is" : "✓ Keep all"),
      h("button", { class: "btn", type: "button", title: "Put every file back the way it was before this run", onclick: undoAll }, "↩ Undo all"),
      run.save_start ? h("button", { class: "btn", type: "button", title: "The whole project as it was before this run started (a save point — works after a Lab restart, can be undone)",
        onclick: e => goBack(run.save_start, "before this run", resNote, e.currentTarget) }, "⏪ Before this run") : "");
    else if (chg.length) resNote.textContent = "✓ Kept.";
    /* 🧩 2026-11-24: the chips said where it goes → that ship target is the ⭐ next step; image/video → their Hermes studio */
    const okEnd = run.state === "done" || run.state === "unproven";
    (run.handoffs || []).forEach(ho => resBtns.append(handoffBtn(ho, okEnd && !open.length)));
    if (run.godot && okEnd) resBtns.append(h("button", { class: open.length ? "btn" : "btn pri", type: "button",
      title: "Hermes builds an Android test app of this Godot game onto the 🧪 test shelf (only you see it)",
      onclick: e => tryPhone(e.currentTarget) }, "📱 Try on phone"));
    const tgt = run.ship || [];
    resBtns.append(tgt.length && okEnd
      ? h("button", { class: open.length ? "btn" : "btn pri", type: "button", title: "Hermes builds it onto the 🧪 test shelf (only you see it)", onclick: () => shipOpen(tgt) },
          `📦 Make it ${tgt.length > 1 ? "the apps" : "an app"}: ${tgt.map(k => PLAT_L[k] || k).join(" + ")}${open.length ? "" : " ⭐"}`)
      : h("button", { class: "btn", type: "button", title: "Hermes builds Android / Linux / Windows apps from this project (🧪 test builds only you see)", onclick: () => shipOpen() }, "📦 Make it an app"));
  }
  function chgCard(icon, title, sub, diff, open, ...controls) {
    return h("div", { class: "chg" }, h("div", { class: "hd" }, h("span", { "aria-hidden": "true" }, icon), h("b", {}, title), h("span", { class: "note" }, sub)),
      h("details", { open }, h("summary", {}, "what changed"), diffPre(diff)), h("div", { class: "runbar" }, ...controls));
  }
  /* 2026-11-25: a ✋ waiting row Scott can judge without reading code — plain words, Before | After pictures, code folded */
  const shotCache = new Map();
  function shotsBox(x) {
    const box = h("div", {});
    if (x.look !== "look") { box.append(h("div", { class: "shotnote" }, "⚙️ Nothing to picture — this changes how it works, not how it looks.")); return box; }
    const key = x.id + ":" + x.sha;
    if (!shotCache.has(key)) shotCache.set(key, api("/api/review/shots", { id: x.id }));
    box.append(h("div", { class: "shotnote" }, "📸 Taking Before | After pictures… (about a minute)"));
    shotCache.get(key).then(m => {
      const kids = [];
      if (m && m.ok && m.ran) {
        const fig = (side, label) => h("figure", {}, h("figcaption", {}, label),
          h("a", { href: `/api/review/shot?id=${encodeURIComponent(x.id)}&side=${side}&v=${m.sha}`, target: "_blank", rel: "noopener" },
            h("img", { src: `/api/review/shot?id=${encodeURIComponent(x.id)}&side=${side}&v=${m.sha}`, alt: `${label} picture`, loading: "lazy" })));
        kids.push(h("div", { class: "shots" }, fig("before", "Before"), fig("after", "After ✨")));
      }
      const why = m && m.ok ? m.why : (m && m.message) || "📸 No pictures.";
      if (why) kids.push(h("div", { class: "shotnote" }, why));
      else if (m && m.ran) kids.push(h("div", { class: "shotnote" }, "Tap a picture to see it big. The gold outline is the changed spot."));
      box.replaceChildren(...kids);
    }).catch(() => { shotCache.delete(key); box.replaceChildren(h("div", { class: "shotnote" }, "📸 Pictures failed — reopen ✋ to try again.")); });
    return box;
  }
  /* 👉 your-turn glow: one thing at a time. A link can point at a row: …8850/#yours=reject:<id> | apply:<id> | held */
  function yours(on, ...els) { els.filter(Boolean).forEach(e => e.classList.toggle("yours", !!on)); }
  function yoursWanted() { const m = /yours=(reject|apply|held)(?::([\w-]+))?/.exec(location.hash || ""); return m ? { what: m[1], id: m[2] || "" } : null; }
  /* 🗑 2026-11-28: a delete gets its own plain card — no pictures, no "what changed" diff, says where it goes */
  function delCard(x, cf, ...controls) {
    const p = x.plain || {}, name = x.target.split("/").pop();
    const lines = [h("div", {}, "🗑 ", h("b", {}, "Delete: "), name)];
    if (p.where) lines.push(h("div", {}, "📍 ", h("b", {}, "Folder: "), p.where));
    if (p.what && !/^Delete \d+ file/.test(p.what)) lines.push(h("div", {}, "💬 ", h("b", {}, "Why: "), p.what));
    lines.push(h("div", {}, "♻️ ", "Goes to the Lab trash (approvals/trash) for 30 days — not gone for good."));
    if (x.moved) lines.push(h("div", { class: "warn" }, "🔀 The file changed after this was asked — Delete will refuse. Reject it and ask again."));
    return h("div", { class: "chg" },
      h("div", { class: "hd" }, h("span", { "aria-hidden": "true" }, "🗑"), h("b", {}, `Delete ${name}?`)),
      h("div", { class: "plain" }, ...lines),
      h("details", {}, h("summary", {}, "📄 What's in it now"), h("div", { class: "path" }, `${x.target} · from ${x.project}`), diffPre(x.diff || x.preview)),
      h("div", { class: "runbar" }, cf, ...controls));
  }
  function heldCard(x, cf, ...controls) {
    if (x.kind === "delete") return delCard(x, cf, ...controls);
    const p = x.plain || {};
    const who = x.guarded === "ailab" ? "🛡 the Lab itself" : x.guarded === "hermes" ? "🛡 Hermes" : "✋ a real file";
    const lines = [];
    if (p.what) lines.push(h("div", {}, "👀 ", h("b", {}, "What changes: "), p.what));
    else lines.push(h("div", {}, "👀 ", h("b", {}, "What changes: "), (x.note || "").replace(/^[a-z-]+: ?/, "") || "(the AI didn't say — see the pictures or the code)"));
    if (p.where) lines.push(h("div", {}, "📍 ", h("b", {}, "Where: "), p.where));
    lines.push(h("div", {}, "⚖️ ", h("b", {}, "Kind: "), p.risk || (x.look === "look" ? "look only" : "how it works")));
    lines.push(h("div", {}, "🛡 ", who + (x.guarded ? " — tested first, a copy is saved, it undoes itself if it breaks" : "")));
    if (x.moved) lines.push(h("div", { class: "warn" }, "🔀 The real file changed after this was proposed — Apply will refuse. Reject it and ask the Lab again."));
    return h("div", { class: "chg" },
      h("div", { class: "hd" }, h("span", { "aria-hidden": "true" }, x.guarded ? "🛡" : "✋"), h("b", {}, p.what ? (p.where || "Change") : x.target.split("/").pop())),
      h("div", { class: "plain" }, ...lines), shotsBox(x),
      h("details", {}, h("summary", {}, "🔧 Show the code"), h("div", { class: "path" }, `${x.new ? "new file" : "change"} · ${x.target} · from ${x.project}`), diffPre(x.diff || x.preview)),
      h("div", { class: "runbar" }, cf, ...controls));
  }
  function paintChanges() {
    const kept = store.get(keptKey, []), rows = [], codeRows = [];
    held.forEach(x => {
      const word = x.kind === "delete" ? "delete" : "apply";     /* 🗑 delete cards: type "delete" (2026-11-29) */
      const cf = h("input", { type: "text", "aria-label": "Type " + word, placeholder: "type " + word }), note = h("span", { class: "note" });
      const want = yoursWanted(), mine = want && want.id === x.id;
      let okB, noB;
      const card = heldCard(x, cf,
        okB = h("button", { class: "btn pri", onclick: async () => {
          if (x.guarded) note.textContent = "🧪 testing it in a safe copy first — can take a few minutes…";
          const a = await api("/api/review/apply", { id: x.id, sha: x.sha, confirm: cf.value });
          note.textContent = guardMsg(a) || (a.ok ? (a.deleted ? "🗑 moved to trash (30 days)" : `✅ written${a.backup ? " (old copy kept)" : ""}`) : `${a.icon || "⚠️"} ${a.message}`); if (a.ok) setTimeout(loadHeld, 700);
        } }, x.kind === "delete" ? "🗑 Delete it" : "✅ Apply"),
        noB = h("button", { class: "btn", onclick: async () => {
          const a = await api("/api/review/reject", { id: x.id }); note.textContent = a.ok ? "✗ rejected (kept, not deleted)" : `⚠️ ${a.message}`; if (a.ok) setTimeout(loadHeld, 700);
        } }, "✗ Reject"), note);
      /* 👉 the glow walks him through it: a link to Reject → ✗ glows; otherwise the box glows, then ✅ once it says apply */
      if (mine && want.what === "reject") yours(true, noB);
      else if (!want || mine) { yours(true, cf); cf.addEventListener("input", () => { const ok = cf.value.trim().toLowerCase() === word; yours(!ok, cf); yours(ok, okB); }); }
      if (mine && !window.__yoursScrolled) { window.__yoursScrolled = 1;      /* once per open; again as the pictures load */
        [300, 1500, 4000].forEach(ms => setTimeout(() => { const e = document.querySelector(".yours"); if (e) e.scrollIntoView({ block: "center", behavior: "smooth" }); }, ms)); }
      rows.push(card);
    });
    if (curRun) curRun.steps.forEach(s => {
      if (!s.diff || s.undone || kept.includes(curRun.id + ":" + s.n)) return;
      const note = h("span", { class: "note" });
      codeRows.push(chgCard("📝", s.path, `step ${s.n} · already written in this project`, s.diff, false,
        h("button", { class: "btn pri", title: "Keep this change and clear it from the list", onclick: () => { store.set(keptKey, kept.concat(curRun.id + ":" + s.n).slice(-200)); paintChanges(); } }, "✓ Keep"),
        h("button", { class: "btn", title: "Put the file back the way it was before this step", onclick: async () => {
          const a = await api("/api/agent/undo", { id: curRun.id, n: s.n });
          if (!a.ok) { note.textContent = `${a.icon || "⚠️"} ${a.message || "Not undone."}`; return; }
          curRun = a.run; paintChanges(); if (pv) pv.refresh();
        } }, "↩ Undo"),
        s.save ? h("button", { class: "btn", title: "Put the whole project back to right after this step — every file, new ones too. The state now is saved first, so this can be undone.",
          onclick: e => goBack(s.save, `right after step ${s.n}`, note, e.currentTarget) }, "⏪ Back to here") : null,
        pv ? h("button", { class: "btn", onclick: () => pv.pick(s.path) }, "📝 Open") : null, note));
    });
    changes.innerHTML = "";
    const gHeld = held.filter(x => x.guarded);
    let allRow = null;
    if (gHeld.length > 1) {
      const cfa = h("input", { type: "text", "aria-label": "Type apply", placeholder: "type apply" }), na = h("span", { class: "note" });
      allRow = h("div", { class: "runbar" }, cfa, h("button", { class: "btn pri", onclick: async () => {
        na.textContent = "🧪 testing all of them together in a safe copy — can take a few minutes…";
        const a = await api("/api/review/apply_group", { items: gHeld.map(x => ({ id: x.id, sha: x.sha })), confirm: cfa.value });
        na.textContent = guardMsg(a) || `${a.icon || "⚠️"} ${a.message}`; if (a.ok) setTimeout(loadHeld, 700);
      } }, `🛡 Apply all ${gHeld.length} together`), na);
    }
    if (rows.length) changes.append(h("h2", {}, `✋ ${rows.length} waiting for your OK`),
      h("p", { class: "panesub" }, "Read what changed, then Apply (type apply) or Reject. Nothing touches your real code until you do."), ...[guardLine, allRow].filter(Boolean), ...rows);
    else if (guardLine) changes.append(guardLine);
    /* code is folded away — the picture above is the review; file-by-file Keep / Undo stays here for when it's wanted */
    if (codeRows.length) changes.append(h("details", { class: "codefold", open: !!store.get("wbcodefold", false), ontoggle: e => store.set("wbcodefold", e.target.open) },
      h("summary", {}, `🧾 Show the code changes (${codeRows.length})`), ...codeRows));
    waitNone.hidden = rows.length + codeRows.length > 0;
    paintWaiting(rows.length + codeRows.length);
  }
  function guardMsg(a) { return a.ok && (a.guarded || []).length ? `✅ written · 🛡 copy saved · 👀 watching ${(a.done || [])[0]?.watching_minutes || 5} min · 🔄 restarting — it goes back by itself if it breaks` : null; }
  var guardLine = h("p", { class: "panesub", id: "guardline" });
  async function loadGuard() {
    const g = await api("/api/guard");
    const link = g.public_url ? h("a", { href: g.public_url, target: "_blank", rel: "noopener", class: "chip", style: "display:inline-flex;align-items:center;min-height:48px" }, "🛟 Rollback page") : null;
    if (!g.ok || !g.up) { guardLine.replaceChildren("🛡 The Guard isn't answering — changes to the Lab and Hermes are blocked until it is. ", link || ""); return; }
    const w = (g.targets || []).filter(t => t.watch).map(t => `👀 watching ${t.label} — ${Math.max(0, Math.round((t.watch.until * 1000 - Date.now()) / 60000))} min left`);
    guardLine.replaceChildren(w.length ? w.join(" · ") + " · " : "🛡 Guard on · ", link || "");
  }
  async function loadHeld() {
    const r = await api(`/api/review?project=${encodeURIComponent(p.id)}`);
    held = r.ok ? (r.held || []) : []; paintChanges(); loadGuard();
  }
  function onRun(run, extras) {
    /* 🧹 M1: 📦 files made, ✏️ Change it, the batch grid and ▶ Go on live on the Stage now (they were in the left pane) */
    if (extras && (run.state === "running" || `${run.id}:${run.steps.length}:${run.state}` !== sig)) stageExtra.replaceChildren(...extras);
    if (run.state === "running" && sig.split(":")[0] !== run.id) setTab("code");     /* phones: a new run flips to 👀 Stage */
    curRun = run;
    if (run.state === "running" && !resultBox.hidden) { const sc = resHead.querySelector(".stagebox"); if (sc) sc.replaceWith(stageCard(run)); }
    const nsig = `${run.id}:${run.steps.length}:${run.state}`;
    if (nsig === sig) { if (run.state === "running" && resultBox.hidden) paintResult(run); return; }
    const grew = sig.split(":")[0] !== run.id || +sig.split(":")[1] !== run.steps.length; sig = nsig;
    const last = [...run.steps].reverse().find(s => s.action === "run" && s.result);
    if (last) {
      const r = last.result;
      outSum.textContent = `▶ Run output · step ${last.n} · ${r.error ? "⚠️ error" : "exit " + r.exit}`;
      outPre.textContent = `$ ${last.cmd || ""}\n${r.error || r.output || "(no output)"}`;
      if (last.n !== lastOut && (r.error || r.exit)) drawer.open = true;     // a failing run opens itself
      lastOut = last.n;
    }
    if (grew && pv && run.steps.some(s => s.diff)) pv.refresh();
    paintResult(run);
    loadHeld();
  }
  loadHeld();

  /* ---- panes ---- */
  const TOOLS = [["live", "live", "🪞 Show & change a page"], ["chat", "router", "💬 Ask a model"], ["compare", "compare", "⚖️ Compare models"], ["review", null, "📋 Send a demo"], ["preview", "preview", "👁 Big preview"],
    ["prompt", "prompt", "📝 Idea → build prompt"], ["memory", "memory", "🧠 What the Lab knows about you"]];   // 2026-11-24 touch test: were unreachable
  const tools = h("div", { class: "runbar wbtools" }, TOOLS.map(([id, flag, name]) =>
    h("button", { class: "btn" + (!flag || S.flags[flag] ? "" : " off"), onclick: () => go(id), "data-path": id }, name)));
  const panes = {};
  /* 🧹 2026-11-24 remodel M1 (Scott: "too much going on with the workspace … simplified and streamlined").
     🤖 Make = the box, 🪄 Improve, one chip row, ▶ Start; the model and ❓ Ask me first fold into ⚙️ Options.
     👀 Stage = the one thing just made, then ✏️ Change it and 🆕 Start new; ✨ starters show while it is empty;
     📚 Library = everything in this project's folder; files, the editor and run output fold into 🔎 Details. */
  const optNow = h("span", { class: "optnow" });
  const optSync = () => { const m = ag && ag.picker.querySelector('select[aria-label="Model"]'), o = m && m.selectedOptions[0];
    if (!(o && o.value && o.textContent !== "⏳")) { optNow.textContent = ""; optNow.title = ""; return; }
    const id = o.value.split("/").pop().replace(/:.*$/, "").replace(/(\d+)[-_](\d+)/g, "$1.$2");
    const nice = id.split(/[-_ ]+/).filter(Boolean).map(w => /^\d/.test(w) ? w : w[0].toUpperCase() + w.slice(1)).join(" ");
    optNow.textContent = "· " + (/🔓|uncensored/i.test(o.textContent) ? "🔓 " : "") + nice; optNow.title = o.textContent; };
  const options = ag ? h("details", { class: "optfold", id: "agoptions", open: !!store.get("wbopt", false), ontoggle: e => store.set("wbopt", e.target.open) },
    h("summary", {}, h("span", { style: "white-space:nowrap" }, "⚙️ Options"), optNow), ag.picker, ag.askRow) : null;
  const impBtn = ag && ag.improve.querySelector("#agimpbtn");
  if (impBtn) { impBtn.classList.add("btn"); impBtn.textContent = "🪄 Improve"; impBtn.setAttribute("aria-label", "Improve my prompt"); }
  if (ag) { ag.picker.addEventListener("change", optSync); new MutationObserver(optSync).observe(ag.picker, { childList: true, subtree: true }); }
  const agentPane = h("div", { class: "pane wbagent agent", "data-pane": "agent" }, paneBar("agent", "🤖 Make", sec, panes),
    ...(ag ? [ag.task, ag.typeRow, ag.batchRow, h("div", { class: "runbar" }, ag.startBtn, impBtn, ag.srcBtn, ag.stopBtn, ag.upBtn, ag.held, ag.climbChip), ag.improve, ag.censor, ag.status, ag.liveRow, ag.final,
      h("details", { class: "optfold", id: "agstepsfold", open: !!store.get("wbsteps", false), ontoggle: e => store.set("wbsteps", e.target.open) }, h("summary", {}, "📜 Steps"), ag.steps), options]
      : [offCard("agent", "🤖", "Agent")]),
    h("details", {}, h("summary", {}, "🧰 More tools"), tools, h("button", { class: "btn", type: "button", onclick: wbResetLayout, title: "Put the two panes back to the standard size and order" }, "🧱 Reset pane layout")));
  const stageExtra = h("div", { class: "stagex", id: "wbstagex" });
  const starters = h("div", { class: "starters", id: "wbstarters" }, h("h3", {}, "✨ Start from one of these — or just type in 🤖 Make"),
    h("div", { class: "runbar" },
      S.flags.prompt ? h("button", { class: "btn", type: "button", id: "goprompt", onclick: () => go("prompt"), title: "Say your idea — get a build prompt in your format — send it" }, "📝 Idea → build prompt") : null,
      S.flags.live ? h("button", { class: "btn", type: "button", id: "golive", onclick: () => go("live"), title: "See a running page, say what to change, see Now beside New" }, "🪞 Show & change a page") : null),
    ag ? h("details", { class: "optfold", id: "wbstory", ontoggle: e => { if (e.target.open && !e.target.querySelector(".storybox")) e.target.append(storyBox(p, libHooks)); } },
      h("summary", {}, "📖 Story — short video, long chapters, or words")) : null,
    ag ? h("details", { class: "optfold", id: "wbclip", ontoggle: e => { if (e.target.open && !e.target.querySelector(".clipbox")) e.target.append(clipBox(p, libHooks)); } },
      h("summary", {}, "🎞 One clip — a short form, then a tap before the clip")) : null,
    ag ? h("details", { class: "optfold", id: "wbrebuild", ontoggle: e => { if (e.target.open && !e.target.querySelector(".rbbox")) e.target.append(rebuildBox(p, libHooks)); } },
      h("summary", {}, "🎬 Rebuild a video with my cast")) : null,
    ag ? h("details", { class: "optfold", id: "wbrecipes", ontoggle: e => { if (e.target.open && !e.target.querySelector(".captools")) e.target.append(recipesBox()); } },
      h("summary", {}, "🧭 Capture recipes — portfolio shots, demo clips")) : null,
    ag ? h("details", { class: "optfold" }, h("summary", {}, "🎯 More ways to start"), ag.repoRow, ag.goals) : null);
  /* 🧹 remodel M2 (Scott 2026-11-25, pick 1): the loop — ✅ Keep & start new (gets a number in 📚 Library) ·
     🗑 Throw away (hidden, ↩ back for 30 days) · 🆕 Just clear (decide later). All three leave a clean slate in the same project. */
  const finNote = h("span", { class: "note", role: "status" });
  const keepBtn = h("button", { class: "btn", type: "button", id: "wbkeep", title: "Marks this as kept — it gets a number in 📚 Library — and clears the screen for the next one. To keep your words on screen, use ✅ Accept on the result instead." }, "🆕 Keep & clear");
  const tossBtn = h("button", { class: "btn", type: "button", id: "wbtoss", title: "Hides what this run made and puts changed files back. You can bring it back from 📚 Library for 30 days." }, "🗑 Throw away");
  const clearStage = msg => { if (!ag) return; ag.newBtn.click(); ag.status.textContent = msg; };
  keepBtn.onclick = async () => {
    if (!curRun) return;
    keepBtn.disabled = true; const r = await api("/api/shelf/keep", { project: p.id, run: curRun.id }); keepBtn.disabled = false;
    if (!r.ok) { finNote.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't keep it."}`; return; }
    clearStage(`✅ Kept as #${r.item.n} in ${p.name || p.id} — say what to make next.`); lib.refresh();
  };
  tossBtn.onclick = async () => {
    if (!curRun) return;
    tossBtn.disabled = true; const r = await api("/api/shelf/toss", { project: p.id, run: curRun.id }); tossBtn.disabled = false;
    if (!r.ok) { finNote.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't throw it away."}`; return; }
    clearStage("🗑 Thrown away — ↩ bring it back from 📚 Library within 30 days."); lib.refresh(); if (pv) pv.refresh();
  };
  const finishBar = h("div", { class: "finishbar", id: "wbfinish", hidden: true }, keepBtn, tossBtn, ag ? ag.newBtn : null, finNote);
  if (ag) { ag.newBtn.textContent = "🆕 Just clear";
    ag.newBtn.title = "Decide later. What was made stays in the project (📚 Library). Clears the screen for the next build, picture or doc.";
    ag.newBtn.addEventListener("click", () => { stageExtra.replaceChildren(); syncStage(); }); }
  if (ag) EDIT_START = (t, batch) => ag.startWith(t, ["image"], false, batch);      /* ✏️ mage M2 */
  const libHooks = { change: (task, ids) => { if (ag) ag.startWith(task, ids, false); },
    sheet: path => { if (ag) ag.startWith("Character sheet of the person in this picture", ["image"], false, { n: 5, sheet: path }); },
    make: task => { if (ag) ag.startWith(task, ["image"], false); },
    castDesign: (n, forWhat) => { if (ag) ag.startWith(`Design a cast of ${n} people` + (forWhat ? ` for: ${forWhat}` : ""), ["image"], false, { cast: { n } }); },
    story: (idea, opts) => { if (ag) ag.startWith(idea, ["image"], false, { story: opts }); },
    clip: (idea, vals) => { if (ag) ag.startWith(idea, ["video"], true, null, { clip: vals }); },   /* 🧾 U5.2 · ask on = the 🎞 tap */
    rebuild: (title, opts) => { if (ag) ag.startWith(title, ["image"], false, { rebuild: opts }); },
    motionFill: fill => { if (ag) ag.startWith(fill.mode === "result" ? "🏃 Save the motion of this result" : "🏃 Pull a motion from a video", ["image"], false, { fill }); }, ship: () => shipOpen(), where: showWhere, fresh: newProject };
  const lib = libraryBox(p, libHooks);
  let libKey = null;
  function syncStage() {
    const empty = resultBox.hidden && !stageExtra.childElementCount, busy = !!(curRun && curRun.state === "running");
    starters.hidden = !empty; shipBar.hidden = empty; finishBar.hidden = empty || (busy && !curRun.art);
    keepBtn.hidden = tossBtn.hidden = busy || !curRun || !(curRun.made || []).length; finNote.textContent = "";
    const k = curRun ? `${curRun.id}:${curRun.state}:${(curRun.made || []).length}:${(curRun.pictures || []).length}:${(curRun.videos || []).length}` : "";
    if (k !== libKey) { libKey = k; lib.refresh(); }             /* 📚 a finished run shows up in the Library straight away */
  }
  let codePane, filesEd = null, detFold = null;
  const detTop = () => h("summary", {}, "🔎 Details", h("span", { class: "note" }, "— files, code, run output"));
  const detAttrs = { class: "detfold", id: "wbdetails", open: !!store.get("wbdetails", false), ontoggle: e => store.set("wbdetails", e.target.open) };
  if (pv) {
    const prevWrap = h("div", { style: "display:none;flex:1;flex-direction:column;gap:8px;min-height:0" }, pv.tools, pv.frame);
    const edWrap = growBox(pv.ed, "file editor");
    if (mode !== "code") edWrap.style.display = "none";
    const segBtns = [["code", "✏️ Edit"], ["preview", "👁 Preview"]].map(([m, n]) =>
      h("button", { "aria-pressed": String(m === mode), onclick: () => { mode = m;
        segBtns.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.m === m)));
        edWrap.style.display = m === "code" ? "" : "none"; prevWrap.style.display = m === "preview" ? "flex" : "none"; }, "data-m": m }, n));
    const edOpen = store.get("wbfilesed", false);
    filesEd = h("details", { class: "filesed", open: edOpen, ontoggle: e => store.set("wbfilesed", e.target.open) },
      h("summary", {}, "✏️ Edit or preview this project's files", h("span", { class: "note" }, "— optional, for hand edits")),
      h("p", { class: "panesub" }, "The current project's own files (left list). Edit by hand and 💾 Save, or 👁 Preview to see the page run."),
      h("div", { class: "bar2" }, "Editing: ", fileName, h("span", { class: "note" }, ` in ${p.name || p.id}`), h("span", { class: "seg", role: "group", "aria-label": "Edit or preview" }, segBtns), pv.saveBtn),
      pv.note, pv.restore, edWrap, prevWrap);
    detFold = h("details", detAttrs, detTop(), h("div", { class: "wbfiles" }, pv.tabs), filesEd, drawer);
  } else {
    detFold = h("details", detAttrs, detTop(), offCard("preview", "👁", "Files & code"), drawer);
  }
  const stageBar = paneBar("code", "👀 Stage", sec, panes);
  stageBar.querySelector("h2").after(lib.jump);
  codePane = h("div", { class: "pane wbcode", "data-pane": "code" }, stageBar,
    resultBox, stageExtra, finishBar, starters, changes, lib.el, shipBar, detFold);
  Object.assign(panes, { code: codePane, agent: agentPane });
  layoutPanes(sec, panes); optSync(); syncStage();
  if (store.get("freshgo", 0) && ag) { store.set("freshgo", 0); ag.newBtn.click(); ag.status.textContent = "🧼 Clean slate — say what to make."; }
  return [projectRow(), h("nav", { class: "wbtabs", "aria-label": "Workbench" }, tabBtns), sec];
}

let saveTimer = null;
function autosave(text) {
  store.set("draft." + curProject().id, text);          // instant local copy
  clearTimeout(saveTimer);
  saveTimer = setTimeout(async () => {
    const r = await api("/api/autosave", { project: curProject().id, field: "chat-draft", text });
    const s = $("#saved"); if (s) s.textContent = r.ok ? "💾 saved" : "⚠️ not saved — kept on this device";
  }, 700);
}

/* ⭐ recommended models (ailab/roster.py): starred + first in every model list; this card says what each is for */
/* 2026-11-23: every model shows a best-use tag + $ tier (ailab/roster.py). ⭐ rows keep their hand-picked job. */
const mlabel = (r, m) => { const t = (r.tags || {})[m] || {}, tier = t.tier ? ` · ${t.tier}` : "", lim = t.limits ? `${t.limits} ` : "";
  return r.picks && r.picks[m] ? `⭐ ${lim}${m} — ${r.picks[m]}${tier}` : `${lim}${m} — ${t.use || ""}${tier}`; };
/* 📦 What was made: one tile per file made or changed — pictures shown, writing shown, pages one tap away */
const KIND_ICON = { picture: "🖼", page: "🌐", doc: "📝", code: "📄", video: "🎬" };
function madeCard(pid, run) {
  const made = run.made || [];
  if (!made.length) return null;
  const tiles = made.map(m => {
    const url = `/preview/${pid}/${m.path}`, name = m.path.split("/").pop(), dir = m.path.split("/").slice(0, -1).join("/");
    let body = null;
    if (m.kind === "picture") body = h("a", { href: url, target: "_blank", rel: "noopener", title: "Full size" }, h("img", { src: `${url}?v=${run.id}`, alt: name, loading: "lazy" }));
    if (m.kind === "video") body = h("video", { src: `${url}?v=${run.id}`, controls: true, preload: "metadata", playsinline: true, style: "width:100%;max-height:70vh;border-radius:10px;background:#000" });   /* 🎬 2026-11-24 */
    if (m.kind === "doc" && !/\.(md|txt)$/i.test(m.path)) body = h("p", { class: "note" }, /\.pdf$/i.test(m.path) ? "📄 PDF copy — tap Open" : "📄 Word copy — tap Download");
    else if (m.kind === "doc") { body = h("div", { class: "docview short" }, "⏳");
      fetch(`${url}?v=${Date.now()}`).then(r => r.ok ? r.text() : Promise.reject()).then(t => { body.textContent = t.length > 1500 ? t.slice(0, 1500) + "\n…" : t; }).catch(() => { body.textContent = "Couldn't open it here — use ⤢ Read all."; }); }
    const open = { page: "👁 Open it", doc: "⤢ Read all", picture: "⤢ Full size", video: "⤢ Play full size" }[m.kind] || "📄 View";
    return h("div", { class: "mtile" },
      h("div", { class: "mhd" }, h("span", { "aria-hidden": "true" }, KIND_ICON[m.kind] || "📄"), h("b", {}, name), h("span", { class: "note" }, (m.new ? "new" : "changed") + (dir ? ` · ${dir}` : ""))),
      body,
      run.folder ? h("div", { class: "note wherepath", title: "Where this file is" }, `📍 ${run.folder}/${m.path}`) : null,
      h("div", { class: "runbar" }, h("a", { class: "btn" + (m.kind === "page" ? " pri" : ""), href: url, target: "_blank", rel: "noopener" }, open),
        h("a", { class: "btn", href: url, download: name }, "⬇ Download"), m.kind === "picture" ? charBtn(pid, m.path) : null, m.kind === "picture" ? editBtn(pid, m.path) : null, m.kind === "picture" ? enhanceBtn(pid, m.path) : null, m.kind === "picture" ? poseBtn(pid, m.path) : null));
  });
  return h("section", { class: "madecard", "aria-label": "What was made" }, h("h3", {}, `📦 What was made (${made.length})`), h("div", { class: "mtiles" }, tiles));
}
/* 🎛 Batch results (2026-11-24 Module 3): one tile per picture/doc (⬇ · ✏️ · ⭐), the earlier ones of the same
   series folded below, and ➕ Make more (same words, same dial, new variations — test small, then go big) */
/* 👁 Eyes (M1, 2026-11-25): match score + what is missing + 🔁 Fix and try again. A check is $0; the fix starts a
   normal run (a paid model still shows its price first). fix = null hides the button (a run is going). */
function eyesBox(e, fix) {
  if (!e) return null;
  if (e.error) return h("p", { class: "eyes note" }, `👁 Couldn't check it: ${e.error}${e.fix ? ` 👉 ${e.fix}` : ""}`);
  if (e.score == null) return h("p", { class: "eyes note" }, e.refused ? "👁 The vision model wouldn't describe this one, so there is no match score." : "👁 The vision model didn't answer, so there is no match score.");
  const miss = e.missing || [];
  return h("div", { class: "eyes" },
    h("span", { class: "eyechip" + (e.low ? " low" : ""), title: "How well it matches your words — checked by a vision model on this computer, $0" }, `👁 ${e.score}% match`),
    h("span", {}, miss.length ? `missing: ${miss.join(" · ")}` : "nothing missing"),
    miss.length && fix && e.fix_task ? h("button", { class: "btn" + (e.low ? " pri" : ""), type: "button", title: "Your words stay the same; the missing things are spelled out. Starts a new run.", onclick: () => fix(e.fix_task) }, "🔁 Fix and try again") : null,
    e.caption ? h("details", {}, h("summary", {}, "👁 What it saw"), h("p", {}, e.caption)) : null);
}
const BATCH_TICKS = {};
function batchGrid(pid, run, startWith) {
  const b = run.batch; if (!b || b.kind === "motionfill") return null;   /* 🏃 a fill run shows its draft card instead */
  const kept = new Set(b.kept || []);
  const base = run.task.split("\nChange:")[0].split("\nStyle:")[0].split("\nShape:")[0].split("\nVariation:")[0].trim();
  const pics = run.pictures || [], last = pics[pics.length - 1] || {};
  const keep = (last.style ? `\nStyle: ${last.style}` : "") + (last.shape ? `\nShape: ${last.shape}` : "");
  const ids = run.ctypes && run.ctypes.length ? run.ctypes : null;
  const ticked = BATCH_TICKS[run.id] || (BATCH_TICKS[run.id] = new Map());   /* ☑ M7: picks survive the grid redrawing */
  let tickPaint = () => {};
  const tile = it => {
    const url = `/preview/${pid}/${it.path}`, name = it.path.split("/").pop();
    const tick = it.kind === "picture" && run.state !== "running" ? h("input", { type: "checkbox", class: "btick", "aria-label": `Pick number ${it.k + 1}` }) : null;
    if (tick) tick.checked = ticked.has(it.path);
    if (tick) tick.onchange = () => { if (tick.checked) ticked.set(it.path, it); else ticked.delete(it.path); tickPaint(); };
    const body = it.kind === "picture"
      ? h("a", { href: url, target: "_blank", rel: "noopener", title: "Full size" }, h("img", { src: url, alt: it.variation || "Batch picture", loading: "lazy" }))
      : it.kind === "video" ? h("video", { src: url, controls: true, playsinline: true, preload: "metadata", "aria-label": it.variation || "Clip" })
      : h("div", { class: "docview short" }, "⏳");
    if (it.kind !== "picture" && it.kind !== "video") fetch(url).then(r => r.ok ? r.text() : Promise.reject()).then(t => { body.textContent = t.length > 900 ? t.slice(0, 900) + "\n…" : t; }).catch(() => { body.textContent = "Open it with ⤢."; });
    const star = h("button", { class: "btn", type: "button", "aria-pressed": String(kept.has(it.path)), ...(kept.has(it.path) ? {} : { "data-hlb-act": "☆ Keep" }), title: "Keep this one — listed in kept.json in the project folder" }, kept.has(it.path) ? "⭐ Kept" : "☆ Keep");
    star.onclick = async () => { const on = star.getAttribute("aria-pressed") !== "true";
      const r = await api("/api/batch/keep", { project: pid, path: it.path, keep: on });
      if (r.ok) { star.setAttribute("aria-pressed", String(on)); star.textContent = on ? "⭐ Kept" : "☆ Keep"; if (on) star.removeAttribute("data-hlb-act"); else star.setAttribute("data-hlb-act", "☆ Keep"); star.closest(".btile").classList.toggle("kept", on); } };
    const chg = h("input", { type: "text", placeholder: "What to change in this one", "aria-label": `What to change in number ${it.k + 1}`, hidden: true });
    const chgGo = () => { const t = chg.value.trim(); if (!t || !startWith) return;
      const txt = it.kind === "picture" ? `${base}${it.variation ? `\nVariation: ${it.variation}` : ""}\nChange: ${t}${keep}`
        : `Change ${it.path}: ${t}\nRead it first, change only what this asks, keep everything else the same, then done.`;
      chgHint = [it.path]; startWith(txt, ids, false); };
    chg.onkeydown = e => { if (e.key === "Enter") chgGo(); };
    const pen = h("button", { class: "btn", type: "button", onclick: () => { if (chg.hidden) { chg.hidden = false; chg.focus(); } else chgGo(); } }, "✏️ Change it");
    return h("div", { class: "mtile btile" + (kept.has(it.path) ? " kept" : "") },
      h("div", { class: "mhd" }, tick ? h("label", { class: "btickl" }, tick, h("b", {}, `#${it.k + 1}${it.best ? " ⭐ best match" : ""}`)) : h("b", {}, `#${it.k + 1}${it.best ? " ⭐ best match" : ""}`),
        h("span", { class: "note" }, (it.speed === "fast" ? "⚡ " : it.speed === "full" ? "🎨 " : "") + (it.variation || "your words as typed"))),
      body, eyesBox(it.eyes, run.state !== "running" && startWith ? t => startWith(t, ids, false) : null),
      it.path && run.state !== "running" ? rateRow(pid, { path: it.path, kind: it.kind === "picture" ? "pic" : it.kind === "video" ? "vid" : LIB_KIND(it.path) || "doc", run: run.id,
        task: `${base}${it.variation ? `\nVariation: ${it.variation}` : ""}${keep}`, sources: (pics.find(x => x.path === it.path) || {}).sources || [] },
        startWith ? (t, i) => startWith(t, i, false) : null) : null, chg,
      run.folder ? h("div", { class: "note wherepath", title: "Where this file is" }, `📍 ${run.folder}/${it.path}`) : null,
      h("div", { class: "runbar" }, h("a", { class: "btn", href: url, download: name }, "⬇ Download"), pen, star,
        it.kind === "picture" ? editBtn(pid, it.path) : null,
        it.kind === "picture" ? enhanceBtn(pid, it.path) : null,
        it.kind === "picture" ? poseBtn(pid, it.path) : null,
        it.kind === "picture" ? charBtn(pid, it.path) : h("a", { class: "btn", href: url, target: "_blank", rel: "noopener", title: "Read all" }, "⤢")));
  };
  /* 👁 M1: once the vision model has checked them, best match first */
  const eyeScore = it => (it.eyes && it.eyes.score != null ? it.eyes.score : -1);
  const items = [...(b.items || [])].sort((x, y) => eyeScore(y) - eyeScore(x) || x.k - y.k), earlier = b.earlier || [];
  const noun = b.kind === "picture" ? "pictures" : "docs";
  const out = h("section", { class: "madecard batchgrid", "aria-label": "Batch results" },
    h("h3", {}, `🎛 Batch — ${items.length} of ${b.n} ${noun} · ${b.remake ? "🎨 remade at full" : b.level_words + ` (dial ${b.dial})`}${b.quick ? " · ⚡ quick look" : ""}`),
    items.length ? h("div", { class: "mtiles" }, items.map(tile)) : h("p", { class: "note" }, "⏳ The first one is on its way…"));
  if (b.kind === "picture" && run.state !== "running" && items.length) {   /* ☑ M7: pick several → one tap */
    const accBtn = h("button", { class: "btn pri", type: "button", disabled: true }, "✅ Accept picked");
    const remBtn = h("button", { class: "btn pri", type: "button", disabled: true, title: "Same words and seed as the ⚡ quick look, made again at 🎨 full steps — clean, about 55 s each" }, "🎨 Remake picked at full");
    const sheetBtn = h("button", { class: "btn", type: "button", title: "The whole grid as one picture, numbered like the tiles — saved in this project" }, "🖼 Contact sheet");
    const tnote = h("span", { class: "note", role: "status" });
    const canRemake = it => it.speed === "fast" && it.seed && it.sent && String(it.model || "").startsWith("local/");
    tickPaint = () => { const n = ticked.size, rn = [...ticked.values()].filter(canRemake).length;
      accBtn.disabled = !n; accBtn.textContent = n ? `✅ Accept ${n} picked` : "✅ Accept picked";
      remBtn.disabled = !rn || !startWith; remBtn.hidden = !items.some(canRemake); remBtn.textContent = rn ? `🎨 Remake ${rn} at full` : "🎨 Remake picked at full"; };
    accBtn.onclick = async () => { accBtn.disabled = true; let ok = 0;
      for (const it of ticked.values()) { const r = await api("/api/shelf/accept", { project: pid, path: it.path, run: run.id,
        task: `${base}${it.variation ? `\nVariation: ${it.variation}` : ""}${keep}`, sources: (pics.find(x => x.path === it.path) || {}).sources || [] }); if (r.ok) ok++; }
      tnote.textContent = `✅ ${ok} of ${ticked.size} accepted`; tickPaint(); };
    remBtn.onclick = async () => { const rows = [...ticked.values()].filter(canRemake).map(it => ({ k: it.k, sent: it.sent, seed: it.seed, model: it.model }));
      remBtn.disabled = true; tnote.textContent = "▶ Starting…";
      const r = await startWith(base + keep, ids, false, { n: rows.length, dial: b.dial, remake: rows });
      if (!r || !r.ok) { tickPaint(); tnote.textContent = r && r.message ? `${r.icon || "⚠️"} ${r.message}` : ""; } };
    sheetBtn.onclick = async () => { sheetBtn.disabled = true; tnote.textContent = "🖼 Making the sheet…";
      const r = await api("/api/batch/sheet", { project: pid, run: run.id }); sheetBtn.disabled = false;
      tnote.replaceChildren(r.ok ? h("a", { href: r.url, target: "_blank", rel: "noopener" }, "🖼 Open the contact sheet") : `${r.icon || "⚠️"} ${r.message}`); };
    tickPaint();
    out.append(h("div", { class: "runbar" }, accBtn, remBtn, sheetBtn, b.sheet_path ? h("a", { class: "btn", href: `/preview/${pid}/${b.sheet_path}`, target: "_blank", rel: "noopener" }, "🖼 Last sheet") : null, tnote));
  }
  if (run.state !== "running" && startWith && items.length) {
    const sizes = [2, 4, 8, 16, 24], want = sizes.find(x => x > b.n) || 24;
    const cnt = h("select", { "aria-label": "How many more" }, sizes.map(x => h("option", { value: String(x) }, String(x))));
    cnt.value = String(want);
    const moreBtn = h("button", { class: "btn pri", type: "button", title: "Same words, same dial — new variations; the grid keeps these ones too" }, "➕ Make more ⭐");
    const note = h("span", { class: "note", role: "status" });
    moreBtn.onclick = async () => { moreBtn.disabled = true; note.textContent = "▶ Starting…";
      const r = await startWith(base + keep, ids, false, { n: +cnt.value, dial: b.dial, from_run: run.id });
      if (!r || !r.ok) { moreBtn.disabled = false; note.textContent = r && r.message ? `${r.icon || "⚠️"} ${r.message}` : ""; } };
    out.append(h("div", { class: "runbar" }, moreBtn, h("label", { class: "bcount" }, "how many ", cnt), note));
  }
  if (earlier.length) out.append(h("details", {}, h("summary", {}, `🗂 Earlier in this batch (${earlier.length})`), h("div", { class: "mtiles" }, earlier.map(tile))));
  return out;
}
/* ✏️ Change it: your own words, or 🪄 Help me say it (the writer model makes them clear — you see and edit before it runs) */
function changeBox(pid, run, startWith, pm) {
  if (!run || run.state === "running" || !startWith || !((run.made || []).length || run.why)) return null;
  const ta = h("textarea", { rows: 2, "aria-label": "What to change", placeholder: "What should change? Your own words are fine — e.g. make the title bigger, add a camel" });
  const note = h("span", { class: "note", role: "status" });
  const ids = run.ctypes && run.ctypes.length ? run.ctypes : null;
  const build = text => {
    if (run.picture) { const pics = run.pictures || [], last = pics[pics.length - 1] || {};
      const base = run.task.split("\nChange:")[0].split("\nStyle:")[0].split("\nShape:")[0].split("\nLook:")[0].trim();
      return `${base}\nChange: ${text}` + (last.style ? `\nStyle: ${last.style}` : "") + (last.shape ? `\nShape: ${last.shape}` : "") + ((last.look || []).length ? `\nLook: ${last.look.join(LOOK_SEP)}` : ""); }
    const made = (run.made || []).map(m => m.path);
    return `Change what you just made${made.length ? ` (${made.join(", ")})` : ""}: ${text}\nRead those files first, change only what this asks, keep everything else the same, check it, then done.`;
  };
  const go = h("button", { class: "btn pri", type: "button", onclick: () => {
    const t = ta.value.trim(); if (!t) { note.textContent = "✏️ Type what to change first."; ta.focus(); return; }
    note.textContent = "▶ Starting…"; startWith(build(t), ids, false); } }, "▶ Make this change ⭐");
  const help = h("button", { class: "btn", type: "button", title: "Type a few rough words — the writer model makes them clear, you check them before anything runs", onclick: async () => {
    const t = ta.value.trim(); if (!t) { note.textContent = "✏️ Type a few rough words first — I'll make them clear."; ta.focus(); return; }
    help.disabled = true; note.textContent = "🪄 Writing it clearly…";
    const r = await api("/api/agent/rephrase", { project: pid, text: t, provider: pm.prov, model: pm.model === "⏳" ? "" : pm.model, picture: !!run.picture, made: (run.made || []).map(m => m.path) });
    help.disabled = false;
    if (!r.ok) { note.textContent = `${r.icon || "⚠️"} ${r.message || "Couldn't help just now — your own words work too."}`; return; }
    ta.value = r.text; note.textContent = `🪄 Here it is ($${(r.usd || 0).toFixed(4)}) — change anything you like, then ▶ Make this change.`; ta.focus(); } }, "🪄 Help me say it");
  ta.onkeydown = e => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); go.click(); } };
  return h("section", { class: "changebox" }, h("h3", {}, "✏️ Change it"), ta, h("div", { class: "runbar" }, go, help), note);
}
/* 📣 stage card: what the run is doing right now, in plain words, plus time and money so far */
const fmtTime = s => s >= 60 ? `${Math.floor(s / 60)} min ${s % 60} s` : `${s} s`;
function stageCard(run) {
  const st = run.stage || { icon: "•", text: STATE[run.state] || run.state, busy: run.state === "running" };
  return h("div", { class: "stagebox" + (st.busy ? " busy" : ""), role: "status", "aria-live": "polite" },
    h("span", { class: "si", "aria-hidden": "true" }, st.icon),
    h("div", {}, h("div", { class: "st" }, st.text),
      h("div", { class: "sm" }, `⏱ ${fmtTime(run.elapsed_s || 0)} · 💲 $${(run.usd || 0).toFixed(4)} so far` +
        (run.picture ? " · 🖼 picture run" : run.batch || run.video || run.docmode ? ` · ${stepsWords(run)}` : ` · step ${run.real_steps != null ? run.real_steps : run.steps.length} of up to ${run.step_cap}`))));
}
/* 🧩 creation types (2026-11-24): the chips, the ⭐ guess (same rule as ailab/creation.py guess) and hand-off buttons */
let CTYPES = null;
const ctypesLoad = () => CTYPES ? Promise.resolve(CTYPES) : api("/api/creation_types").then(r => (CTYPES = r.ok ? r.types : []));
function ctypeGuess(text) {
  const t = " " + (text || "").toLowerCase().replace(/\s+/g, " ") + " ", esc = w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return (CTYPES || []).map((ty, n) => [ty.words.filter(w => new RegExp(`(^|[^a-z0-9])${esc(w.toLowerCase())}(?![a-z0-9])`).test(t)).length, n, ty.id])
    .filter(x => x[0]).sort((a, b) => b[0] - a[0] || a[1] - b[1]).slice(0, 3).map(x => x[2]);
}
function handoffBtn(ho, star) {
  const base = (homeUrl() || "").replace(/\/+$/, "");          /* same Hermes address as the ⌂ Home button (hermes_url, else where the Lab was opened from) */
  if (!base) return h("span", { class: "note" }, `${ho.icon} The brief is in ${ho.file} — take it to Hermes ${ho.name} (open the Lab from Hermes once for a button here).`);
  return h("a", { class: star ? "btn pri" : "btn", href: base + ho.path, target: "_blank", rel: "noopener",
    title: ho.label ? `Opens Hermes ${ho.name} — the picture is in your Gallery (ai-lab)` : `The Lab can't make this itself yet — ${ho.file} in this project has the ready-to-use brief` },
    (ho.label || `${ho.icon} Take the brief to ${ho.name}`) + (star ? " ⭐" : ""));
}
/* 🔓 uncensored only (2026-11-24): hide every model not labelled uncensored. Remembered. */
const UNC = "🔓 uncensored";   /* policy (Scott 2026-11-24): every low/no-censorship model carries this label and comes first */
function artToggle(sel, r) {
  const art = m => ((r.tags || {})[m] || {}).limits === UNC;
  const n = (r.models || []).filter(art).length;
  const cb = h("input", { type: "checkbox", checked: !!store.get("artonly", true), "aria-label": "Uncensored models only — untick to allow filtered models" });
  const apply = () => { store.set("artonly", cb.checked);
    [...sel.options].forEach(o => { o.hidden = cb.checked && !art(o.value); });
    if (cb.checked && sel.selectedOptions[0] && sel.selectedOptions[0].hidden) { const f = [...sel.options].find(o => !o.hidden); if (f) { f.selected = true; sel.dispatchEvent(new Event("change")); } } };
  cb.onchange = apply; if (n) apply();
  return h("label", { class: "note", style: "display:inline-flex;gap:6px;align-items:center;min-height:44px" }, cb,
    n ? `🔓 uncensored only (${n} here) — untick to allow 🔒 filtered models` : "🔓 uncensored only — none on this provider; try ◆ venice, 🌐 openrouter or 🏠 ollama");
}
const legendNote = (r) => h("details", { class: "note" }, h("summary", {}, "What do the tags and $ mean?"), r.legend || "");
function rosterCard(pid) {
  const box = h("div", { id: "rosterbox" }, "⏳");
  const d = h("details", { id: "roster" }, h("summary", {}, "⭐ Which model for what?"), box);
  d.addEventListener("toggle", () => { if (!d.open || d.dataset.got) return; d.dataset.got = "1";
    api(`/api/roster?project=${encodeURIComponent(pid)}`).then(r => {
      box.innerHTML = "";
      if (!r.ok) { box.append(`${r.icon || "⚠️"} ${r.message || "could not load"}`); return; }
      r.rows.forEach(x => box.append(h("p", {},
        h("b", {}, `${x.state.startsWith("ready") ? "✅" : x.provider === "ollama" ? "⬇️" : "🔑"} ${x.model}`), h("br", {}),
        `${x.limits ? x.limits + " " : ""}${x.job} · ${x.from} · ${x.price}`, h("br", {}),
        h("span", { class: "note" }, x.state + (x.todo ? ` — ${x.todo}` : "") + (x.zdr ? ` · private routing: ${x.zdr}` : "")))));
    }); });
  return d;
}
function chatView() {
  if (!S.flags.router) return [offCard("router", "💬", "Ask models")];
  const p = curProject();
  const provs = S.providers.filter(x => !p.sensitive || x.local);
  const prov = provs.find(x => x.id === store.get("provider", "") && !x.off) ? store.get("provider") : (provs.find(x => !x.off) || provs[0]).id;   // 2026-11-23: never open on a provider Hermes has off
  const modelSel = h("select", { "aria-label": "Model", id: "model", onchange: e => store.set("model." + prov, e.target.value) }, h("option", {}, "⏳"));
  const legend = h("div", { class: "legend" });
  const provSel = h("select", { "aria-label": "Provider", onchange: e => { store.set("provider", e.target.value); render(); } },
    provs.map(x => h("option", { value: x.id, selected: x.id === prov }, `${x.icon} ${x.id}${x.off ? " · off in Hermes" : ""}`)));
  api(`/api/models?provider=${encodeURIComponent(prov)}&project=${encodeURIComponent(p.id)}`).then(r => {
    modelSel.innerHTML = "";
    if (!r.ok) { modelSel.append(h("option", { value: "" }, `${r.icon || "⚠️"} ${r.message || "no models"}`)); return; }
    const want = store.get("model." + prov, r.models[0]);
    r.models.forEach(m => modelSel.append(h("option", { value: m, selected: m === want }, mlabel(r, m))));
    if (r.legend) legend.replaceChildren(legendNote(r), artToggle(modelSel, r));
  });
  const log = h("div", { class: "log", id: "log" }, chatLog.map(msgEl));
  const ta = h("textarea", { id: "draft", placeholder: "💬 …", "aria-label": "Message",
    oninput: e => autosave(e.target.value),
    onkeydown: e => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) send(); } });
  ta.value = store.get("draft." + p.id, "");
  const btn = h("button", { class: "send", id: "send", title: "Send (Ctrl+Enter)", "aria-label": "Send", onclick: send }, "➤");
  async function send() {
    const text = ta.value.trim(); if (!text || btn.disabled) return;
    btn.disabled = true; chatLog.push({ role: "user", content: text }); log.append(msgEl(chatLog.at(-1)));
    ta.value = ""; autosave("");
    const r = await api("/api/chat", { project: p.id, provider: prov, model: modelSel.value,
      messages: chatLog.filter(m => !m.err).map(({ role, content }) => ({ role, content })) });
    const m = r.ok ? { role: "assistant", content: r.text, meta: r }
                   : { role: "assistant", content: `${r.icon || "⚠️"} ${r.message || "Something went wrong."}`, err: true };
    chatLog.push(m); log.append(msgEl(m)); log.scrollTop = log.scrollHeight;
    if (r.spend) { S.spend = r.spend; paintBar(); }
    btn.disabled = false; ta.focus();
  }
  return [projectRow(), h("section", { class: "chat" },
    h("div", { class: "picker" }, provSel, modelSel), legend, log,
    h("div", { class: "composer" }, ta, btn), h("div", { class: "saved", id: "saved" }), rosterCard(p.id))];
}
function msgEl(m) {
  const e = h("div", { class: "msg" + (m.role === "user" ? " me" : "") + (m.err ? " err" : "") }, m.content);
  if (m.meta) e.append(h("span", { class: "meta" },
    `${m.meta.model} · $${m.meta.usd.toFixed(4)}${m.meta.priced ? "" : " ~"} · ${m.meta.tokens_in}+${m.meta.tokens_out} tok`));
  if (m.meta) e.append(memLine(m.meta));
  return e;
}

/* M5: the agent asks a real decision → an on-screen pop-up (always closable — closing just leaves it waiting) */
let askShown = "";
function askPop(run) {
  const q = run.question, key = q ? run.id + "|" + (q.kind || "") + "|" + q.text + "|" + (q.plan || []).join("/") : "";
  let d = document.getElementById("askdlg");
  if (!q) { if (d && d.open) d.close(); askShown = ""; return; }
  if (askShown === key && d) return;                      /* shown once; ✕ Later keeps it closed until ❓ is tapped */
  askShown = key; if (d) d.remove();
  const note = h("span", { class: "note" });
  const reply = async (t) => { const r = await api("/api/agent/answer", { id: run.id, answer: t }); if (r.ok) d.close(); else note.textContent = `${r.icon || "⚠️"} ${r.message || "Not sent."}`; };
  const later = h("button", { class: "btn", type: "button", onclick: () => d.close() }, "✕ Later");
  let body, submit;
  if (q.kind === "plan") {                                /* 🗺 plan gate: the list, then Go */
    const free = h("input", { type: "text", placeholder: "…or say what to change in the plan", "aria-label": "What to change" });
    submit = () => { if (free.value.trim()) reply(free.value.trim()); };
    body = [h("h3", {}, q.title || "🗺 Here is the plan"), h("ol", { class: "planlist" }, (q.plan || []).map(x => h("li", {}, `⏳ ${x}`))),
      h("div", { class: "row" }, h("button", { class: "btn pri yours", type: "button", onclick: () => reply("Go") }, q.go || "▶ Go ⭐")),
      free, h("div", { class: "row" }, later, h("button", { class: "btn", type: "submit" }, "✏️ Send change"), note)];
  } else {                                                /* ❓ question cards: options, ⭐ = the AI's recommended pick */
    const items = (q.items && q.items.length) ? q.items : [{ q: q.text, choices: q.choices || [], best: -1, why: "" }];
    const picks = items.map(it => it.best >= 0 ? it.choices[it.best] : "");
    const extra = h("input", { type: "text", placeholder: items.length === 1 && !items[0].choices.length ? "Type your answer" : "…or type your own answer / anything to add", "aria-label": "Your own answer" });
    const compose = () => items.map((it, k) => items.length === 1 ? picks[k] : (picks[k] ? `${it.q} → ${picks[k]}` : "")).filter(Boolean).concat(extra.value.trim() ? [extra.value.trim()] : []).join(" · ");
    const allStar = items.every(it => it.best >= 0);
    submit = () => { const t = compose(); if (t) reply(t); else note.textContent = "👆 Pick one, or type an answer."; };
    const cards = items.map((it, k) => {
      const btns = it.choices.map((c, n) => h("button", { class: "btn" + (n === it.best ? " pri" : ""), type: "button", "aria-pressed": String(picks[k] === c),
        onclick: () => { if (items.length === 1) return reply(c + (extra.value.trim() ? " · " + extra.value.trim() : ""));
          picks[k] = c; btns.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.c === c))); }, "data-c": c }, `${n + 1}. ${c}${n === it.best ? " ⭐" : ""}`));
      /* 🎞 U5.4 Argus: the storyboard card covered the results it pointed at — the pictures now ride on the card (tap = full size) */
      const pics = (it.pics || []).length ? h("div", { class: "qpics", style: "display:flex;gap:6px;overflow-x:auto;padding:4px 0" },
        ...it.pics.map(pc => h("a", { href: `/preview/${encodeURIComponent(run.project)}/${encodeURI(pc.path)}`, target: "_blank", rel: "noopener",
          title: pc.label, style: "flex:0 0 auto;text-align:center;font-size:.938rem;color:inherit;text-decoration:none" },
          h("img", { src: `/preview/${encodeURIComponent(run.project)}/${encodeURI(pc.path)}`, alt: pc.label, loading: "lazy",
            style: `height:${it.pics.length > 1 ? 120 : 220}px;border-radius:8px;display:block` }), pc.label))) : null;
      return h("div", { class: "qitem" }, h("b", {}, items.length > 1 ? `${k + 1}. ${it.q}` : it.q), pics, h("div", { class: "opts" }, btns),
        it.best >= 0 ? h("div", { class: "rec" }, `⭐ recommended${it.why ? " — " + it.why : ""}`) : null);
    });
    body = [h("h3", {}, items.length > 1 ? `❓ ${items.length} quick choices before it builds` : "❓ One quick choice"), ...cards, extra,
      h("div", { class: "row" }, later,
        allStar ? h("button", { class: "btn pri", type: "button", title: "Go with every recommended pick", onclick: () => reply(items.map(it => items.length === 1 ? it.choices[it.best] : `${it.q} → ${it.choices[it.best]}`).join(" · ")) }, "✅ Use all ⭐") : null,
        items.length > 1 || !items[0].choices.length ? h("button", { class: "btn" + (allStar ? "" : " pri"), type: "submit" }, "Send my picks") : h("button", { class: "btn", type: "submit" }, "Send typed answer"), note)];
  }
  d = h("dialog", { id: "askdlg" }, h("form", { method: "dialog", onsubmit: e => { e.preventDefault(); submit(); } }, ...body));
  d.onclick = (e) => { if (e.target === d) d.close(); };
  document.body.append(d); d.showModal();
}

/* 🧠 M2: which memory the model got, and what was saved from what Scott said */
function memLine(x) {
  const used = x.memory_used || [], saved = x.memory_saved || [];
  if (!used.length && !saved.length) return null;
  return h("span", { class: "meta" }, (used.length ? `🧠 used: ${used.join(", ")}` : "") +
    (saved.length ? `${used.length ? " · " : ""}📝 saved to memory: ${saved.map(t => "“" + t + "”").join(" ")}` : ""));
}


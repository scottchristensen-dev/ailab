/* 🗂 Work tabs W1+W2 smoke: work-tabs.js against a tiny fake page (no browser). Prints JSON. */
const fs = require("fs"), path = require("path");
function El(tag) { this.tagName = tag; this.children = []; this.style = {}; this.dataset = {}; this.attrs = {}; this._cls = new Set(); this.textContent = ""; this.hidden = false;
  const self = this; this.classList = { add: c => self._cls.add(c), remove: c => self._cls.delete(c), contains: c => self._cls.has(c),
    toggle: (c, v) => { const on = v === undefined ? !self._cls.has(c) : v; on ? self._cls.add(c) : self._cls.delete(c); return on; } }; }
Object.defineProperty(El.prototype, "className", { get() { return [...this._cls].join(" "); }, set(v) { this._cls = new Set(String(v).split(/\s+/).filter(Boolean)); } });
Object.defineProperty(El.prototype, "childNodes", { get() { return this.children; } });
Object.defineProperty(El.prototype, "parentNode", { get() { return this.parent || null; } });
El.prototype.appendChild = function (c) { c.parent = this; this.children.push(c); return c; };
El.prototype.insertBefore = function (c, ref) { c.parent = this; const i = this.children.indexOf(ref); if (i < 0) this.children.push(c); else this.children.splice(i, 0, c); return c; };
El.prototype.replaceChildren = function () { this.children = []; };
El.prototype.remove = function () { if (this.parent) this.parent.children = this.parent.children.filter(x => x !== this); };
El.prototype.setAttribute = function (k, v) { this.attrs[k] = v; };
El.prototype.contains = function (o) { return o === this || this.children.some(c => c.contains(o)); };
El.prototype.getBoundingClientRect = () => ({ top: 0, left: 0, bottom: 10, right: 10 });
El.prototype.all = function (cls) { let out = this._cls.has(cls) ? [this] : []; this.children.forEach(c => { out = out.concat(c.all(cls)); }); return out; };
const body = new El("body"), head = new El("head"), col = new El("div"), thread = new El("section");
body.appendChild(col); col.appendChild(thread);
const LS = {};
global.document = { createElement: t => new El(t), body, head, documentElement: { dataset: { theme: "dark" } }, hidden: false,
  getElementById: id => { const f = n => n.id === id ? n : n.children.map(f).find(Boolean); return f(body) || f(head) || null; }, addEventListener() {}, removeEventListener() {} };
global.window = { innerWidth: 412 }; global.location = { href: "" }; global.prompt = () => null;
global.localStorage = { getItem: k => (k in LS ? LS[k] : null), setItem: (k, v) => { LS[k] = String(v); } };
global.setTimeout = fn => 0; global.clearTimeout = () => {}; global.setInterval = () => 0;
eval(fs.readFileSync(path.join(__dirname, "..", "ailab", "web", "work-tabs.js"), "utf8"));
const W = window.WorkTabs, out = {}, calls = [], log = [];
const T = Date.now() / 1000;
const INDEX = { chats: [
  { id: "a", store: "lab", title: "Iris call mode", project: "hermes", at: T - 50, label: "" },
  { id: "b", store: "lab", title: "Silver sleeve", project: "erasmus", at: T + 100, label: "" },
  { id: "c", store: "labchat", title: "Lab sidebar", project: "hermes", at: T - 50, label: "Waiting on you" },
  { id: "d", store: "lab", title: "Woodland page", project: "woodland", at: T - 50, label: "" }],
  projects: ["erasmus", "hermes", "content"], styles: { hermes: { dark_bg: "#3B5A44", dark_tx: "#E8DFC8", symbol: "●" },
    erasmus: { dark_bg: "#34506B", dark_tx: "#E8DFC8", symbol: "■" }, content: { dark_bg: "#5B4A33", dark_tx: "#E8DFC8", symbol: "🎨" } } };
let SRV = null;                                                  // W4: gandalf's worktabs (null = route missing → ignored)
const get = sub => { calls.push(sub); return { then(f) { f(sub === "worktabs" ? (SRV || {}) : INDEX); } }; };
const post = (s, b) => { if (s === "worktabs") { SRV.rev++; SRV.tabs = (b.tabs || []).concat(SRV.tabs.filter(t => t.store === "rchat")); SRV.sets = b.sets || []; pushes.push(b); return { then(f) { f(SRV); } }; }
  calls.push("POST " + s + " " + JSON.stringify(b)); return { then(f) { f({ ok: true }); } }; };
const pushes = [];

LS["ailab.worktabs"] = JSON.stringify([{ id: "gone", store: "lab", seen: T - 3600 }]);   // an old tab whose chat is gone
W.touch("fresh", "lab");                                        // a just-made chat the index doesn't list yet — kept
const api = W.mount({ app: "lab", get, post, at: thread, onOpen: c => log.push("open " + c.id) });
const strip = document.getElementById("wt-strip");
out.mounted_top = col.children[0] === strip;
out.one_tab_hidden = strip.hidden === true;                     // gone dropped → only "fresh" → strip hidden
["d", "c", "b", "a"].forEach(id => W.touch(id, INDEX.chats.find(x => x.id === id).store));   // a newest
api.reload();
out.shown = strip.hidden === false;
const tabs = strip.all("wt-tab"), labels = strip.all("wt-g").map(g => g.textContent + g.children.map(c => c.textContent).join(""));
out.tab_order = tabs.map(t => t.dataset.id).join("");        // grouped: hermes a,c · erasmus b · content d
out.groups = labels;
out.active = tabs.filter(t => t._cls.has("on")).map(t => t.dataset.id).join("");
INDEX.chats[1].at = T + 900; api.reload();                      // b changed while you were on a
const tabs2 = strip.all("wt-tab");
out.dots = tabs2.filter(t => t.all("wt-d").length).map(t => t.dataset.id).join("");   // b changed, c waiting
out.colour = tabs[0].style.borderLeftColor;
out.gone_dropped = !W._t.list().some(x => x.id === "gone");
out.fresh_kept = W._t.list().some(x => x.id === "fresh");
// tap b (same app) → onOpen
tabs2.find(t => t.dataset.id === "b").onclick({ target: null });
out.open_same = log.join(",");
// tap c (Improve chat) from Guided → navigates
tabs2.find(t => t.dataset.id === "c").onclick({ target: null });
out.open_cross = location.href;
// × on d closes the tab only
const d = tabs2.find(t => t.dataset.id === "d"); d.onclick({ target: d.all("wt-x")[0] });
out.after_close = W._t.list().map(x => x.id).join("");
out.closed_no_post = !calls.some(c => c.startsWith("POST"));
// long-press menu → move b to hermes
const b = strip.all("wt-tab").find(t => t.dataset.id === "b"); b.oncontextmenu({});
const m = document.getElementById("wt-menu");
out.menu_items = m.all("x").length === 0 && m.children.map(c => c.textContent).slice(0, 3);
m.children.find(c => /hermes/.test(c.textContent)).onclick();
out.move_post = calls.filter(c => c.startsWith("POST")).join(" | ");
out.cap8 = (() => { for (let i = 0; i < 12; i++) W.touch("x" + i, "lab"); return W._t.list().length; })();
// 📚 W3 tab sets
LS["ailab.worktabs"] = JSON.stringify([{ id: "a", store: "lab", seen: T }, { id: "b", store: "lab", seen: T }, { id: "c", store: "labchat", seen: T }]);
api.reload();
out.sets_btn = strip.all("wt-sets").length === 1 && strip.children[strip.children.length - 1]._cls.has("wt-sets");
out.saved = W._t.saveSet("Hermes morning") === "Hermes morning" && W._t.sets().length === 1 && W._t.sets()[0].tabs.length === 3;
W._t.saveSet("hermes MORNING");                                  // same name (any case) replaces
out.replace_same_name = W._t.sets().length === 1 && W._t.sets()[0].name === "hermes MORNING";
W._t.saveSet("   ");
out.blank_ignored = W._t.sets().length === 1;
LS["ailab.worktabs"] = JSON.stringify([{ id: "d", store: "lab", seen: T }]);    // one chat open → strip = 📚 only
api.reload();
out.single_shows_sets = strip.hidden === false && strip.children.length === 1 && strip.children[0]._cls.has("wt-sets");
log.length = 0;
out.open_set = W._t.openSet("hermes MORNING") && W._t.list().map(x => x.id).join("") === "abc" && log[0] === "open a";
// menu: save + open + forget entries
strip.all("wt-sets")[0].onclick();
const sm = document.getElementById("wt-menu");
out.sets_menu = sm.children.map(c => c.textContent);
sm.remove();
W._t.forgetSet("hermes MORNING");
out.forgot = W._t.sets().length === 0;
LS["ailab.worktabs"] = JSON.stringify([{ id: "d", store: "lab", seen: T }]); api.reload();
out.no_sets_single_hidden = strip.hidden === true;
// 🗂 W4 sync with gandalf
global.setTimeout = fn => { fn(); return 0; };
SRV = { rev: 0, tabs: [], sets: [] };
LS["ailab.worktabs"] = JSON.stringify([{ id: "a", store: "lab", seen: T }, { id: "b", store: "lab", seen: T }]);
api.reload();
out.first_sync_pushes = pushes.length >= 1 && pushes[0].app === "lab" && pushes[0].tabs.map(x => x.id).join("") === "ab";
const np = pushes.length; api.reload(); api.reload();
out.no_push_without_change = pushes.length === np;
SRV.rev++; SRV.tabs = [{ id: "c", store: "labchat", t: "Lab sidebar" }, { id: "b", store: "lab" }, { id: "r1", store: "rchat", t: "Silver" }, { id: "r2", store: "rchat", t: "Tax" }];
SRV.sets = [{ name: "Desk", tabs: [{ id: "c", store: "labchat" }], at: T }];
const np2 = pushes.length;
api.reload();
out.adopted = ["c", "b"].every(id => W._t.list().some(x => x.id === id)) && !W._t.list().some(x => x.id === "a") && W._t.sets().length === 1 && W._t.sets()[0].name === "Desk";
out.adopt_no_echo = pushes.length === np2;
out.phone_chip = strip.all("wt-phone").length === 1 && strip.all("wt-phone")[0].textContent === "📱 2 on phone";
strip.all("wt-phone")[0].onclick();
out.phone_menu = document.getElementById("wt-menu").children.map(c => c.textContent);
document.getElementById("wt-menu").remove();
W._t.saveSet("Morning");
out.set_pushed = pushes.length > np2 && pushes[pushes.length - 1].sets.some(x => x.name === "Morning");

console.log(JSON.stringify(out));

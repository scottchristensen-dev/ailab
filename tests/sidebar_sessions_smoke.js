/* 🗂 Sessions S3–S5 smoke: chat-sidebar.js runs against a tiny fake page (no browser needed). Prints JSON. */
const fs = require("fs"), path = require("path");
function El(tag) { this.tagName = tag; this.children = []; this.style = {}; this.dataset = {}; this.attrs = {}; this._cls = new Set(); this.textContent = "";
  const self = this; this.classList = { add: c => self._cls.add(c), remove: c => self._cls.delete(c), contains: c => self._cls.has(c),
    toggle: (c, v) => { const on = v === undefined ? !self._cls.has(c) : v; on ? self._cls.add(c) : self._cls.delete(c); return on; } }; }
Object.defineProperty(El.prototype, "className", { get() { return [...this._cls].join(" "); }, set(v) { this._cls = new Set(String(v).split(/\s+/).filter(Boolean)); } });
Object.defineProperty(El.prototype, "childNodes", { get() { return this.children; } });
Object.defineProperty(El.prototype, "offsetHeight", { get() { return 40; } }); Object.defineProperty(El.prototype, "offsetWidth", { get() { return 100; } });
El.prototype.appendChild = function (c) { c.parent = this; this.children.push(c); return c; };
El.prototype.append = function (...cs) { cs.forEach(c => this.appendChild(c)); };
El.prototype.insertBefore = function (c, ref) { c.parent = this; const i = this.children.indexOf(ref); if (i < 0) this.children.push(c); else this.children.splice(i, 0, c); return c; };   // 2026-11-30: the 🔒 privacy fold uses it
El.prototype.replaceChildren = function () { this.children = []; };
El.prototype.remove = function () { if (this.parent) this.parent.children = this.parent.children.filter(x => x !== this); };
El.prototype.setAttribute = function (k, v) { this.attrs[k] = v; };
El.prototype.contains = function (o) { return o === this || this.children.some(c => c.contains(o)); };
El.prototype.getBoundingClientRect = () => ({ top: 0, left: 0, bottom: 10, right: 10 });
El.prototype.all = function (cls) { let out = this._cls.has(cls) ? [this] : []; this.children.forEach(c => { out = out.concat(c.all(cls)); }); return out; };
El.prototype.text = function () { return this.textContent + this.children.map(c => c.text()).join(" "); };
const body = new El("body"), head = new El("head"); let timers = [];
global.document = { createElement: t => new El(t), body, head, documentElement: { dataset: { theme: "dark" } }, hidden: false, activeElement: null,
  getElementById: id => { const f = n => n.id === id ? n : n.children.map(f).find(Boolean); return f(body) || f(head) || null; }, addEventListener() {}, removeEventListener() {} };
global.window = { matchMedia: () => ({ matches: false }), innerHeight: 800, innerWidth: 412, isSecureContext: false };
global.localStorage = { getItem: () => null, setItem() {} }; global.navigator = {}; global.location = { href: "" }; global.prompt = () => null;
global.setTimeout = fn => { timers.push(fn); return 0; }; global.clearTimeout = () => {}; global.setInterval = () => 0;
global.TextEncoder = require("util").TextEncoder;
eval(fs.readFileSync(path.join(__dirname, "..", "ailab", "web", "chat-sidebar.js"), "utf8"));
const calls = [], log = [];
const LIST = { ok: true, statuses: ["Planning", "Building", "Waiting on you", "Done", "Parked"], counts: { "Waiting on you": 1, "Building": 1 }, tags: ["harvest"],
  projects: ["hermes"], styles: {}, unnamed: 3, tests: 12, count: 2, sessions: [
    { kind: "thread", id: "t:show-me", key: "show-me", name: "Show me", project: "hermes", tags: [], pinned: false, at: Date.now() / 1000, status: "Waiting on you", status_by: "auto",
      status_why: "restart iris", state: "waiting", phrase: "continue show me from the 2026-11-29 handoff", count: 3, step: "m3", last: "2026-11-29", chats: [] },
    { kind: "chat", id: "20261129-aaaa", name: "Iris: record phone calls", app: "🧭 Guided", store: "lab", project: "hermes", tags: ["iris"], pinned: false, at: Date.now() / 1000 - 60,
      status: "Building", status_by: "auto", status_why: "🔨 “Recorder” is building now", builds: 1, thread: "", thread_name: "" }] };
const TL = { ok: true, kind: "chat", status_why: "", events: [{ at: 1000, icon: "🟢", title: "Session started", detail: "x" }, { at: 2000, icon: "🚀", title: "Build started: Recorder", detail: "" },
  { at: 2500, icon: "💬", title: "Chat picked this up: y", chat: "20261129-bbbb", store: "lab" }], continue: { id: "20261129-aaaa", phrase: "continue iris from the handoff" } };
const get = sub => { calls.push(sub); return { then(f) { f(sub.startsWith("session/timeline") ? TL : LIST); return { catch() {} }; } }; };
const sb = window.ChatSidebar.mount({ app: "lab", get, post: (s, b) => { calls.push("POST " + s + " " + JSON.stringify(b)); return { then(f) { f({ ok: true }); return { catch() {} }; } }; },
  onOpen: c => log.push("open " + c.id), sessions: { onUnnamed: () => log.push("unnamed") },
  threads: { onContinue: t => log.push("continue " + t.key), onCheck: t => log.push("check " + t.name) } });
const side = document.getElementById("cs-side");
const out = { tabs: side.all("cs-tab").length, cards: side.all("cs-card").length, first: calls[0] };
const chip = txt => side.all("cs-chip").find(c => c.textContent.includes(txt));
out.statusChip = !!chip("Waiting 1"); out.noZero = !chip("Parked") && !chip("Done") && !chip("Planning"); out.pills = side.all("cs-pill").map(p => p.textContent.trim());
chip("Waiting 1").onclick(); out.statusCall = calls[calls.length - 1];
chip("🤖 Claude").onclick(); out.kindCall = calls[calls.length - 1];
const cards = side.all("cs-card");
cards[0].all("cs-btn")[0].onclick(); cards[0].all("cs-btn")[2].onclick();                          // thread: ▶ Continue, 🗺
side.all("cs-card")[1].all("cs-nm")[0].onclick();                                                    // chat: open the timeline
out.timelineCall = calls.find(c => c.startsWith("session/timeline")); out.events = side.all("cs-ev").length;
out.phrase = side.all("cs-more").some(b => b.textContent.includes("continue iris"));
side.all("cs-ev")[2].onclick(); side.all("cs-card")[1].all("cs-btn")[0].onclick();                 // event → that chat · ▶ Continue → this chat
side.all("cs-card")[1].all("cs-btn")[1].onclick({ stopPropagation() {} });                           // ⋯ menu
const menu = document.getElementById("cs-menu"); out.menu = menu.children.map(b => b.textContent);
menu.children.find(b => b.textContent.includes("Status")).onclick();
const sm = document.getElementById("cs-menu"); out.statusMenu = sm.children.length;
sm.children.find(b => b.textContent.includes("Parked")).onclick(); out.metaCall = calls.find(c => c.startsWith("POST meta"));
out.hiddenWhileFiltered = !side.all("cs-more").some(b => b.textContent.includes("no name"));
chip("Waiting 1").onclick(); chip("🤖 Claude").onclick();                                      // filters off again
side.all("cs-more").find(b => b.textContent.includes("no name")).onclick();
const tl = side.all("cs-more").find(b => b.textContent.includes("12 test chats hidden")); out.testsLine = !!tl;
tl.onclick(); out.testsCall = calls[calls.length - 1];
out.log = log; out.unnamed = side.text().includes("3 chats have no name");
console.log(JSON.stringify(out));

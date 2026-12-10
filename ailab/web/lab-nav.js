/* 🖥 lab-nav.js — one way around the AI Lab (audit 2026-12-09, Scott: "clean, well organized, guided").
   The Desk is the only front door. Every other page gets, in its own top bar:
     ← back (to the Desk when the page had no better place) · 🖥 Desk · ☰ Lab pages (same list everywhere)
   Older front doors (One-box home, Make box, Workbench) stay reachable, filed under "Older screens".
   No colours of its own — the page's theme vars only. Safe to load twice. */
(() => {
  if (window.__labNav) return; window.__labNav = 1;
  const here = location.pathname.replace(/\/+$/, "") || "/";
  if (here === "/" || here === "/desk") return;                     // the Desk has its own ☰ drawer
  const GROUPS = [
    ["Start here", [
      ["🖥", "Desk", "Chat, make, build — the front door", "/desk"],
      ["🧭", "Guided", "Step-by-step building with the coach", "/guided"],
      ["🎬", "Character projects", "Set up · Story · Make", "/charproj"],
    ]],
    ["Your work", [
      ["🗂", "Projects", "Every project, where you stopped", "/projects"],
      ["📦", "Builds library", "Review, ✅ merge, ↩ undo", "/builds"],
      ["🪞", "Show & change", "Hermes live — point at a spot", "/live"],
    ]],
    ["Make the Lab better", [
      ["📓", "Craft Book", "What the Lab has learned", "/craft"],
      ["🛠", "Improve the Lab", "Improve chat", "/improve"],
      ["🔁", "Loop", "AI Lab ↔ Hermes ↔ ProReady", "/loop"],
    ]],
    ["Older screens", [
      ["✦", "One-box home", "The old front door", "/home"],
      ["✦", "Make box", "Picture, video, sound in one box", "/make"],
      ["🧪", "Workbench", "Models side by side, runs, library", "/workbench"],
    ]],
  ];
  const css = `
  .ln-sheet{position:fixed;inset:0;z-index:9000;display:flex;justify-content:flex-end;background:rgba(5,10,18,.55)}
  .ln-sheet[hidden]{display:none}
  .ln-panel{width:min(420px,100%);height:100%;overflow:auto;background:var(--panel,var(--bg));color:var(--text);
    border-left:1px solid var(--line);padding:14px 14px 40px;box-sizing:border-box}
  .ln-head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px}
  .ln-head b{font-size:1.15rem}
  .ln-g{margin:16px 0 6px;font-size:.9rem;font-weight:700;color:var(--dim);text-transform:none}
  .ln-a{display:flex;gap:12px;align-items:center;min-height:52px;padding:8px 12px;border-radius:12px;
    color:var(--text);text-decoration:none;border:1px solid transparent}
  .ln-a:hover,.ln-a:focus-visible{background:var(--panel2);outline:none}
  .ln-a[aria-current="page"]{border-color:var(--accent);background:var(--panel2)}
  .ln-a .i{font-size:1.3rem;width:1.6em;text-align:center;flex:none}
  .ln-a .t{display:block;font-weight:600}
  .ln-a .d{display:block;font-size:.88rem;color:var(--dim);line-height:1.35}
  .ln-desk{text-decoration:none;display:inline-flex;align-items:center;justify-content:center}`;
  function mk(tag, attrs, text) { const e = document.createElement(tag); Object.assign(e, attrs || {}); if (text) e.textContent = text; return e; }
  function sheet() {
    const s = mk("div", { className: "ln-sheet", hidden: true, id: "ln-sheet" });
    s.setAttribute("role", "dialog"); s.setAttribute("aria-modal", "true"); s.setAttribute("aria-label", "Lab pages");
    const p = mk("div", { className: "ln-panel" });
    const h = mk("div", { className: "ln-head" }); h.append(mk("b", {}, "☰ Lab pages"));
    const x = mk("button", { type: "button", className: "ib", title: "Close" }, "✕"); x.setAttribute("aria-label", "Close");
    x.onclick = () => close(); h.append(x); p.append(h);
    for (const [g, items] of GROUPS) {
      p.append(mk("div", { className: "ln-g" }, g));
      for (const [i, t, d, href] of items) {
        const a = mk("a", { className: "ln-a", href });
        if (href === here || (href === "/workbench" && here === "/index.html")) a.setAttribute("aria-current", "page");
        const tx = mk("span"); tx.append(mk("span", { className: "t" }, t), mk("span", { className: "d" }, d));
        a.append(mk("span", { className: "i" }, i), tx); p.append(a);
      }
    }
    s.append(p); s.onclick = (e) => { if (e.target === s) close(); };
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !s.hidden) close(); });
    document.body.append(s); return s;
  }
  let S = null, opener = null;
  function open() { S = S || sheet(); opener = document.activeElement; S.hidden = false; const c = S.querySelector('[aria-current="page"]') || S.querySelector(".ln-a"); if (c) { c.focus({ preventScroll: true }); S.querySelector(".ln-panel").scrollTop = 0; } }
  function close() { if (S) S.hidden = true; opener && opener.focus && opener.focus(); }
  function init() {
    const hd = document.querySelector("body > header") || document.querySelector("header");
    if (!hd || hd.dataset.labnav) return; hd.dataset.labnav = "1";
    const st = mk("style"); st.textContent = css; document.head.append(st);
    const round = !!hd.querySelector(".round") && !hd.querySelector(".ib");      // One-box pages use .round buttons
    const cls = round ? "round" : "ib";
    // ⌂ "Home" links/buttons pointed at the old front door — they become 🖥 Desk
    let desk = null;
    const links = [...hd.querySelectorAll('a[href="/"], a[href="/desk"]')];
    links.forEach((el) => { if ((el.textContent || "").trim() === "←") { el.href = "/desk"; el.title = "Back to the Desk"; el.setAttribute("aria-label", "Back to the Desk"); desk = desk || el; } });
    links.forEach((el) => {
      if ((el.textContent || "").trim() !== "⌂") return;
      if (desk) { el.remove(); return; }                                       // ← already goes to the Desk — one way is enough
      const a = mk("a", { className: cls + " ln-desk", href: "/desk", title: "🖥 Desk — the front door" }, "🖥");
      a.setAttribute("aria-label", "Desk"); el.replaceWith(a); desk = a;
    });
    if (!desk) {
      const a = mk("a", { className: cls + " ln-desk", href: "/desk", title: "🖥 Desk — the front door" }, "🖥");
      a.setAttribute("aria-label", "Desk"); hd.prepend(a);
    }
    if (!document.getElementById("ln-open")) {
      const b = mk("button", { type: "button", className: cls, id: "ln-open", title: "☰ Lab pages — every screen, one list" }, "☰");
      b.setAttribute("aria-label", "Lab pages"); b.setAttribute("aria-haspopup", "dialog"); b.onclick = open;
      const th = hd.querySelector("#theme, #themeBtn");
      const menu = hd.querySelector("#menuBtn");                               // One-box pages: their ☰ stays, ours sits beside it as 🗺
      if (menu) { b.textContent = "🗺"; b.title = "🗺 Lab pages — every screen, one list"; }
      th ? hd.insertBefore(b, th) : hd.append(b);
      // another ☰ on screen (the chats list on Guided / Improve) → ours becomes 🗺 so the two never look alike
      const clash = () => { if ([...document.querySelectorAll("#cs-tog, header button, header a")].some((e) => e !== b && e.getClientRects().length && getComputedStyle(e).visibility !== "hidden" && (e.textContent || "").trim() === "☰")) { b.textContent = "🗺"; b.title = "🗺 Lab pages — every screen, one list"; } };
      clash(); setTimeout(clash, 1500);
    }
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", init) : init();
})();

/* 📥 2026-12-10 right-click a video → ▶ Add to Up Next in Agora (Scott) — lab-upnext.js (same file as Hermes's) */
(function(){if(window.HermesUpNext||document.getElementById('hup-src'))return;var s=document.createElement('script');s.id='hup-src';
 s.src='/lab-upnext.js?v=2026-12-10a';s.dataset.ep='/api/agora/upnext';s.dataset.src='ailab';(document.head||document.documentElement).appendChild(s);})();

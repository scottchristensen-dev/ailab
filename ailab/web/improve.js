/* ✨ AI improve — one button on every prompt box (Scott 2026-12-08: "an ai improvement button should be available at all
   prompt boxes"). Mark a box with data-improve="character|image|video|text|build" (optional data-improve-target = the
   picture model) and the ✨ appears inside its right edge. Tap → Your words | ✨ Improved side by side, added words
   highlighted, what was set aside for later and what was removed — nothing changes until ✅ Use this.
   Server: POST /api/agent/rephrase {mode:'prompt', kind, text, previous} (uncensored writers first, learns from kept/tossed). */
(function () {
  if (window.Improve) return;
  const css = `
  .imp-wrap { position: relative; display: block; min-width: 0; }
  .imp-wrap > input, .imp-wrap > textarea { width: 100%; box-sizing: border-box; padding-right: 50px !important; }
  .imp-btn { position: absolute; right: 2px; top: 50%; transform: translateY(-50%); width: 44px; height: 44px; border: 0;
    background: none; cursor: pointer; font-size: 1.15rem; border-radius: 10px; color: inherit; }
  .imp-wrap > textarea + .imp-btn { top: auto; bottom: 2px; transform: none; }
  .imp-btn:hover, .imp-btn:focus-visible { background: var(--panel, rgba(127,127,127,.15)); }
  .imp-btn[aria-busy="true"] { animation: imp-pulse 1s ease-in-out infinite; }
  @keyframes imp-pulse { 50% { opacity: .35; } }
  .imp-card { border: 1px solid var(--line, #445); border-radius: 12px; background: var(--panel, #1a2233); padding: 10px 12px;
    margin: 6px 0 10px; display: grid; gap: 8px; max-height: 55vh; overflow-y: auto; overscroll-behavior: contain; }
  .imp-card .imp-acts { position: sticky; bottom: -10px; background: var(--panel, #1a2233); padding: 6px 0 2px; }   /* buttons stay in reach */
  .imp-mine summary { cursor: pointer; min-height: 44px; display: flex; align-items: center; color: var(--dim, #9aa); }
  .imp-card h4 { margin: 0; font-size: 1rem; }
  .imp-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  @media (max-width: 560px) { .imp-cols { grid-template-columns: 1fr; } }
  .imp-col { border: 1px solid var(--line, #445); border-radius: 10px; padding: 8px 10px; background: var(--panel2, transparent); }
  .imp-col b { display: block; font-size: 1rem; margin-bottom: 4px; color: var(--dim, #9aa); }
  .imp-col p { margin: 0; white-space: pre-wrap; line-height: 1.55; }
  /* 2026-12-14 Scott: boxed words were hard to read — new words now get a soft gold underline, runs joined */
  .imp-col mark { background: none; color: inherit; padding: 0; text-decoration: underline; text-decoration-color: var(--accent, #c9a54a);
    text-decoration-thickness: 2px; text-underline-offset: 3px; }
  .imp-tags { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 1rem; }
  .imp-tags span.t { border: 1px solid var(--line, #445); border-radius: 999px; padding: 2px 10px; }
  .imp-meta { color: var(--dim, #9aa); font-size: 1rem; }
  .imp-acts { display: flex; flex-wrap: wrap; gap: 8px; }
  .imp-acts button { min-height: 44px; padding: 0 14px; border-radius: 10px; border: 1px solid var(--line, #445);
    background: var(--panel2, transparent); color: inherit; cursor: pointer; font: inherit; }
  .imp-acts button.pri { background: var(--accent, #c9a54a); color: var(--accent-ink, #111); border-color: transparent; font-weight: 700; }
  .imp-err { color: var(--bad, #e88); }`;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

  const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const words = s => (s || '').toLowerCase().match(/[\p{L}\p{N}'’-]+/gu) || [];

  function highlight(p, mine, better) {                 /* words he didn't write get a mark — runs of new words share one */
    const had = new Set(words(mine)); let run = null;
    (better || '').split(/(\s+)/).forEach(tok => {
      const w = words(tok)[0], isNew = !!w && !had.has(w), gap = !w && /^\s+$/.test(tok);
      if (isNew) { if (!run) { run = mk('mark', '', ''); p.appendChild(run); } run.textContent += tok; }
      else if (gap && run) run.textContent += tok;
      else { if (run && /\s$/.test(run.textContent)) { const t = run.textContent.match(/\s+$/)[0]; run.textContent = run.textContent.trimEnd(); p.appendChild(document.createTextNode(t)); }
             run = null; p.appendChild(document.createTextNode(tok)); }
    });
  }

  async function ask(field, previous) {
    const body = { project: window.IMPROVE_PROJECT || 'scratch', mode: 'prompt', kind: field.dataset.improve || '',
                   target: field.dataset.improveTarget || '', text: field.value, previous: previous || '' };
    const r = await fetch('/api/agent/rephrase', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    let d = {}; try { d = await r.json(); } catch (e) {}
    if (!r.ok || !d.ok) throw new Error(((d.icon || '✨') + ' ' + (d.message || 'No writer could help right now — your own words work too.')).trim());
    return d;
  }

  function card(field, wrap) {
    let c = wrap.nextElementSibling;
    if (!c || !c.classList.contains('imp-card')) { const pr = wrap.parentElement && wrap.parentElement.previousElementSibling; if (pr && pr.classList.contains('imp-card')) c = pr; }
    if (!c || !c.classList.contains('imp-card')) {
      c = mk('div', 'imp-card'); c.setAttribute('role', 'region'); c.setAttribute('aria-label', 'AI improved prompt');
      /* 2026-12-14: inside a side-by-side row (Desk box + Send) the card squeezed the box to one letter → go above the row */
      const row = wrap.parentElement, cs = row && getComputedStyle(row);
      if (cs && cs.display.includes('flex') && !cs.flexDirection.startsWith('column')) row.before(c); else wrap.after(c);
    }
    c.innerHTML = ''; return c;
  }

  async function run(field, wrap, btn, previous) {
    const mine = field.value.trim();
    if (!mine) { field.placeholder = '✨ Type a few words first, then tap ✨'; field.focus(); return; }
    btn.setAttribute('aria-busy', 'true'); btn.disabled = true;
    const c = card(field, wrap); c.appendChild(mk('div', 'imp-meta', '✨ Improving your words…'));
    try {
      const d = await ask(field, previous);
      c.innerHTML = '';
      c.appendChild(mk('h4', '', '✨ Improved — pick one'));
      const cols = mk('div', 'imp-cols'), a = mk('div', 'imp-col'), b = mk('div', 'imp-col');
      if (innerWidth < 560) {                         /* phone: his own words fold away — the new version gets the room */
        const det = mk('details', 'imp-mine'); det.append(mk('summary', '', '✏ Your words (tap to compare)'), mk('p', '', mine)); a.appendChild(det);
      } else a.append(mk('b', '', '✏ Your words'), mk('p', '', mine));
      const p = mk('p'); highlight(p, mine, d.text); b.append(mk('b', '', '✨ Improved (new words marked)'), p);
      cols.append(a, b); c.appendChild(cols);
      for (const [label, xs] of [['⏸ Set aside for later (add in a make or project):', d.set_aside], ['🔞 Removed — adults only:', d.removed]]) {
        if (!xs || !xs.length) continue;
        const t = mk('div', 'imp-tags'); t.appendChild(mk('span', '', label)); xs.forEach(x => t.appendChild(mk('span', 't', x))); c.appendChild(t);
      }
      c.appendChild(mk('div', 'imp-meta', `Written by ${(d.writer || '').split('/').pop() || 'the writer'}${d.usd ? ' · $' + Number(d.usd).toFixed(3) : ''}`));
      const acts = mk('div', 'imp-acts');
      const use = mk('button', 'pri', '✅ Use this'), keep = mk('button', '', '↩ Keep mine'), again = mk('button', '', '🔁 Try again');
      use.type = keep.type = again.type = 'button';
      use.onclick = () => { field.value = d.text; field.dispatchEvent(new Event('input', { bubbles: true })); c.remove(); field.focus(); };
      keep.onclick = () => { c.remove(); field.focus(); };
      again.onclick = () => run(field, wrap, btn, d.text);
      acts.append(use, keep, again); c.appendChild(acts);
    } catch (e) {
      c.innerHTML = ''; c.appendChild(mk('div', 'imp-err', e.message));
      const k = mk('button', '', 'OK'); k.type = 'button'; k.onclick = () => c.remove(); const acts = mk('div', 'imp-acts'); acts.appendChild(k); c.appendChild(acts);
    } finally { btn.removeAttribute('aria-busy'); btn.disabled = false; }
  }

  function attach(field) {
    if (field.dataset.impOn) return; field.dataset.impOn = '1';
    const wrap = mk('span', 'imp-wrap'), cs = getComputedStyle(field);
    if (cs.flexGrow && cs.flexGrow !== '0') { wrap.style.flex = cs.flex; field.style.flex = ''; }
    field.parentNode.insertBefore(wrap, field); wrap.appendChild(field);
    const btn = mk('button', 'imp-btn', '✨'); btn.type = 'button';
    btn.title = 'AI improve — rewrite this for a better result (you choose before anything changes)';
    btn.setAttribute('aria-label', 'AI improve this prompt');
    btn.onclick = () => run(field, wrap, btn);
    wrap.appendChild(btn);
  }
  function scan(root) { (root || document).querySelectorAll('[data-improve]').forEach(attach); }
  /* attributes too: the Desk sets data-improve on its existing main box after load (boxKind) — 2026-12-08 Argus */
  new MutationObserver(ms => ms.forEach(m => {
    if (m.type === 'attributes') { if (m.target.matches && m.target.matches('[data-improve]')) attach(m.target); return; }
    m.addedNodes.forEach(n => {
      if (n.nodeType !== 1) return; if (n.matches && n.matches('[data-improve]')) attach(n); else if (n.querySelectorAll) scan(n);
    });
  })).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-improve'] });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => scan()); else scan();
  window.Improve = { attach, scan };
})();

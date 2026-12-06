/* 🖥 Desk — the Claude-Desktop-style Lab screen (Switchboard M5, 2026-12-05, D7).
 * Left: chats (chat-sidebar.js). Centre: the chat + ONE "Now doing" card above the box. Right: a side panel that opens
 * only while a result is open. ☰: every tool and every old picker (D5 overrides) — nothing deleted, one tap away.
 * Same Hermes chat engine and the same chat ids as 🧭 Guided (/api/guided/*), so any chat opens in either screen. */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const KEY = 'ailab.guided.chat', MKEY = 'ailab.desk.mode';
  const read = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const store = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const btn = (cls, text, title, on) => { const b = el('button', cls, text); b.type = 'button'; if (title) b.title = title; if (on) b.onclick = on; return b; };
  const media = p => '/api/guided/media?path=' + encodeURIComponent(p);
  const MOCK_HEAD = '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:">'
    + '<style>html,body{margin:0;background:#0d1520;color:#e8dfc8;font:15px system-ui,sans-serif}*{box-sizing:border-box}</style>';

  async function api(method, path, body) {
    const r = await fetch('/api/guided/' + path, method === 'GET' ? {} :
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
    let d = {};
    try { d = await r.json(); } catch (e) {}
    if (!r.ok || d.ok === false) throw new Error(d.error || d.message || ('HTTP ' + r.status));
    return d;
  }

  let chat = null, tiers = [], cards = [], hermes = '', pollT = 0, buildT = 0, build = null, sent = '', sideKey = '';
  const oops = e => { const b = $('err'); b.textContent = (e && e.message) || String(e); b.hidden = false; };
  const clear = () => { $('err').hidden = true; };
  const cname = () => (chat && chat.card && chat.card.name) || 'Lab';

  /* ---------- 🔨 Build / 🎨 Make — per chat, remembered on this device ---------- */
  function modes() { try { return JSON.parse(read(MKEY) || '{}') || {}; } catch (e) { return {}; } }
  function mode() { return (chat && modes()[chat.id]) || modes()._last || 'build'; }
  function setMode(m) {
    const all = modes(); if (chat) all[chat.id] = m; all._last = m; store(MKEY, JSON.stringify(all));
    drawMode(); drawStarts(); drawNow();
  }
  function drawMode() {
    const m = mode();
    $('m-build').setAttribute('aria-checked', String(m === 'build')); $('m-make').setAttribute('aria-checked', String(m === 'make'));
    $('box').placeholder = m === 'make' ? 'What should we make?' : 'What should we build or fix?';
  }
  $('m-build').onclick = () => setMode('build'); $('m-make').onclick = () => setMode('make');
  const START = {
    build: [['🧭 Plan a feature', 'Help me plan a new feature: '], ['🐞 Fix something', 'Something is broken: '],
            ['🗺 Where are we on…', 'Where are we on '], ['🔍 Review a page', 'Review this page and tell me the top 3 fixes: ']],
    make: [['🧍 Make a character', 'Make a character: '], ['👗 Dress a character', 'Dress my character in '],
           ['🖼 A picture', 'Make a picture of '], ['🏃 A motion', 'Make a motion: '], ['🎬 A short clip', 'Make a short clip of ']],
  };
  function drawStarts() {
    const s = $('starts'); s.innerHTML = '';
    const said = chat && (chat.messages || []).some(m => m.role === 'user');
    if (said) { s.hidden = true; return; }
    s.hidden = false;
    START[mode()].forEach(([lb, fill]) => s.appendChild(btn('chip', lb, 'Start the box with this', () => { const b = $('box'); b.value = fill; b.focus(); grow(); })));
  }

  /* ---------- header: privacy (M3) + spend (M4) ---------- */
  const PRIV = { open: ['🌐', 'Open — any model'], private: ['🔒', 'Private — no-retention, rented or local models only'],
                 local: ['🏠', 'Local only — never leaves gandalf'] };
  function drawHead() {
    const m = (chat && chat.privacy) || 'open', p = PRIV[m] || PRIV.open, b = $('privacy');
    b.textContent = p[0]; b.title = p[1] + (chat && chat.privacy_own ? ' (this chat) — tap to change' : ' (default) — tap to change');
    b.setAttribute('aria-label', 'Privacy: ' + p[1]);
    const sm = $('spend'), sp = chat && chat.spend;
    if (sp && sp.cap) {
      sm.hidden = false; sm.innerHTML = ''; sm.append('💵 ', el('span', 'lb', 'Licensed '), el('span', 'amt', `$${Math.round(sp.used)}/$${Math.round(sp.cap)}`), el('span', 'pc', `${Math.round(sp.pct)}%`));
      sm.className = 'spend' + (sp.over ? ' over' : sp.warn ? ' warn' : '');
      sm.title = sp.over ? 'Cap reached — the next model under cap answers until the 1st' : `Licensed spend this month: ${sp.pct}% of the cap`;
    } else sm.hidden = true;
    const s = chat && chat.session, f = chat && chat.focus;
    $('title').textContent = (s && s.title) || (f && f.project ? '🎯 ' + f.project + (f.area && f.area !== 'all' ? ' · ' + f.area : '') : 'AI Lab');
  }
  $('privacy').onclick = async () => {
    if (!chat) return;
    const order = ['open', 'private', 'local', ''], cur = chat.privacy_own || '';
    try { clear(); setChat(await api('POST', 'privacy', { id: chat.id, scope: 'chat', mode: order[(order.indexOf(cur) + 1) % order.length] })); } catch (e) { oops(e); }
  };

  /* ---------- the chat ---------- */
  function words(d, text) {                      /* coach replies: short part, then ---more--- folded */
    const [top, ...rest] = String(text || '').split(/\n?-{3}more-{3}\n?/i);
    d.appendChild(document.createTextNode(top.trim()));
    if (rest.length && rest.join('').trim()) { const det = el('details'); det.appendChild(el('summary', '', '▾ More')); const p = el('div'); p.textContent = rest.join('\n').trim(); det.appendChild(p); d.appendChild(det); }
  }
  function askCard(a) {                           /* ❓ one question, numbered options, ⭐ = the recommended one */
    const c = el('div', 'askc'); c.setAttribute('role', 'group'); c.setAttribute('aria-label', 'Question');
    c.appendChild(el('div', 'q', '❓ ' + (a.q || 'Pick one:')));
    for (const o of (a.options || [])) {
      const b = btn('opt' + (o.rec ? ' pick' : ''), null, null, () => { c.querySelectorAll('button,input').forEach(x => { x.disabled = true; }); send(`${o.n}. ${o.label}`); });
      b.append(el('span', 'k', String(o.n)), el('span', '', o.label + (o.rec ? '  ⭐' : '')));
      if (o.rec && o.why) b.appendChild(el('span', 'why', '↳ ' + o.why));
      c.appendChild(b);
    }
    const r = el('div', 'row'), inp = el('input'); inp.type = 'text'; inp.placeholder = '✏ Or your own answer…'; inp.setAttribute('aria-label', 'Your own answer'); inp.style.flex = '1';
    const go = btn('btn', 'Send', null, () => { if (inp.value.trim()) send(inp.value.trim()); });
    inp.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); go.click(); } };
    r.append(inp, go); c.appendChild(r);
    return c;
  }
  function handoffBits(m, last) {                 /* 🔓 M2: chip on every handed-off answer · ✋ + auto on the newest one */
    const w = el('div', 'acts');
    if (m.handoff) {
      w.appendChild(el('span', 'made', `🔓 ${m.handoff.model} took this step (${m.handoff.why})`));
      if (chat.handoff_lane && !chat.busy) w.appendChild(btn('btn', '↩ Back', 'Next step goes back to this chat’s own model',
        async () => { try { clear(); setChat(await api('POST', 'handoff/back', { id: chat.id })); } catch (e) { oops(e); } }));
    }
    if (last) {
      w.appendChild(btn('btn', '✋ Hand off', 'Re-run this step on the 🔓 uncensored lane',
        async () => { try { clear(); setChat(await api('POST', 'handoff', { id: chat.id, lane: 'open' })); } catch (e) { oops(e); } }));
      const on = chat.handoff_auto !== false, a = btn('chip', on ? '🔓 Auto: on' : '🔓 Auto: off', 'Hedged or refused making steps move to 🔓 on their own (this chat only)',
        async () => { try { clear(); setChat(await api('POST', 'handoff/auto', { id: chat.id, on: !on })); } catch (e) { oops(e); } });
      a.setAttribute('aria-pressed', String(on)); w.appendChild(a);
    }
    return w.childNodes.length ? w : null;
  }
  function drawThread() {
    const th = $('thread'); th.innerHTML = '';
    const msgs = (chat && chat.messages) || [];
    const talk = msgs.filter(x => x.role === 'user' || x.role === 'assistant');
    const lastA = talk.length && talk[talk.length - 1].role === 'assistant' ? talk[talk.length - 1] : null;
    for (const m of msgs) {
      if (m.role === 'panel' || m.role === 'stitch') continue;
      if (m.role === 'context' || m.role === 'term') {
        const d = el('div', 'msg notice'), det = el('details');
        det.appendChild(el('summary', '', m.role === 'term' ? '⌨️ ' + String(m.cmd || 'Terminal').slice(0, 100) + (m.rc ? ' · ✗ exit ' + m.rc : ' · ✓')
          : m.thread ? '🧵 Picked up: ' + (m.thread_name || m.thread) : '📝 Handoff from the previous chat'));
        const pre = el('pre'); pre.textContent = m.role === 'term' ? (m.out || '') : (m.content || ''); det.appendChild(pre); d.appendChild(det);
        th.appendChild(d); continue;
      }
      if (m.role === 'notice') { th.appendChild(el('div', 'msg notice', m.content || '')); continue; }
      const d = el('div', 'msg ' + m.role);
      if (m.role === 'assistant') {
        d.appendChild(el('span', 'who', `${cname()}${m.model ? ' · ' + m.model : ''}`));       /* D2 chip: which model made it */
        if (m.kind === 'buildprompt') {
          d.appendChild(document.createTextNode('🧾 Build prompt saved: ' + ((m.task_file || m.file || '').replace(/^\/home\/[^/]+\//, '~/') || 'on gandalf')));
          const a = el('div', 'acts'); a.appendChild(btn('btn', '📄 Open', null, () => openSide('bp' + m.ts, '🧾 Build prompt', b => { const p = el('pre'); p.textContent = m.content || ''; b.appendChild(p); b.appendChild(copyBtn(m.content)); })));
          d.appendChild(a);
        } else words(d, m.content);
        if (m.visual) {
          const a = el('div', 'acts'), ttl = (m.visual.kind === 'mockup' ? '👁 ' : '🗺 ') + (m.visual.title || 'The plan');
          a.appendChild(btn('btn', ttl, 'Open it beside the chat', () => openSide('v' + m.ts, ttl, b => visual(b, m.visual))));
          d.appendChild(a);
        }
        const h = handoffBits(m, m === lastA && !chat.busy && m.routed !== 'baraddur'); if (h) d.appendChild(h);
      } else d.appendChild(document.createTextNode(m.content || ''));
      if (m.files && m.files.length) {
        const row = el('div', 'thumbs');
        m.files.forEach(f => { const b = btn('', null, 'Open ' + f.name, () => openSide('f' + (f.id || f.name), '📎 ' + f.name, x => file(x, f)));
          if (f.thumb) { const i = el('img'); i.src = media(f.thumb); i.alt = f.name; i.loading = 'lazy'; b.appendChild(i); } else b.textContent = f.kind === 'video' ? '🎬' : f.kind === 'image' ? '🖼' : '📄';
          row.appendChild(b); });
        d.appendChild(row);
      }
      th.appendChild(d);
      if (m === lastA && m.ask && !chat.busy) th.appendChild(askCard(m.ask));
    }
    const lastU = msgs.filter(x => x.role === 'user').pop();
    if (chat && chat.busy && sent && (!lastU || lastU.content !== sent)) th.appendChild(el('div', 'msg user', sent));
    if (!talk.length) {
      const e = el('div', 'empty');
      e.appendChild(el('h1', '', mode() === 'make' ? '🎨 What are we making?' : '🔨 What are we building?'));
      e.appendChild(el('div', 'note', 'Type below or tap a starter. ☰ has every tool; 💬 has your chats.'));
      th.appendChild(e);
    }
  }
  const copyBtn = t => btn('btn', '📋 Copy', null, async ev => { try { await navigator.clipboard.writeText(t || ''); ev.target.textContent = '✅ Copied'; } catch (e) { ev.target.textContent = '⚠ Copy blocked'; } });

  /* ---------- the side panel: opens only while something is open ---------- */
  function openSide(key, title, fill) {
    sideKey = key; $('sidetitle').textContent = title; const b = $('sidebody'); b.innerHTML = ''; fill(b);
    $('side').hidden = false; document.body.classList.add('side-open'); $('sideclose').focus();
  }
  function closeSide() { sideKey = ''; $('side').hidden = true; document.body.classList.remove('side-open'); $('sidebody').innerHTML = ''; }
  $('sideclose').onclick = closeSide;
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('side').hidden && !$('drawer').open) closeSide(); });
  function visual(b, v) {
    if (v.kind === 'mockup') {
      const f = document.createElement('iframe'); f.setAttribute('sandbox', ''); f.setAttribute('referrerpolicy', 'no-referrer');
      f.title = 'Preview: ' + (v.title || ''); f.srcdoc = MOCK_HEAD + (v.html || ''); b.appendChild(f); return;
    }
    (v.rows || []).forEach((row, i) => { const l = el('ol'); l.start = 1; l.setAttribute('aria-label', 'Lane ' + (i + 1));
      row.forEach(n => l.appendChild(el('li', '', (n && (n.label || n.text || n.title)) || String(n)))); b.appendChild(l); });
    if (!(v.rows || []).length) { const p = el('pre'); p.textContent = JSON.stringify(v, null, 1); b.appendChild(p); }
  }
  function file(b, f) {
    if (f.kind === 'video' && f.full && /\.(mp4|webm)$/i.test(f.full)) { const v = el('video'); v.controls = true; v.playsInline = true; v.src = media(f.full); b.appendChild(v); }
    else if (f.kind === 'image' && (f.full || f.thumb)) { const i = el('img'); i.src = media(f.full || f.thumb); i.alt = f.name; b.appendChild(i); }
    else if (f.head) { const p = el('pre'); p.textContent = f.head; b.appendChild(p); }
    else b.appendChild(el('div', 'note', 'No preview for this file — open it from 🧭 Guided (☰).'));
  }

  /* ---------- ONE "Now doing" card ---------- */
  function drawNow(text, pct, onTap, idle) {
    const n = $('now'); n.innerHTML = ''; n.className = 'now' + (idle ? ' idle' : '');
    if (text == null) {
      const f = chat && chat.focus, r = chat && chat.readiness;
      if (chat && chat.busy) { text = `⏳ ${cname()} is answering…`; idle = false; }
      else if (build && !build.fin) { text = `🚀 ${build.title || 'Build'} · ${build.stage || '…'}`; pct = Math.max(0, build.pct || 0); onTap = showBuild; idle = false; }
      else if (mode() === 'build' && r) { text = `${r.pct >= 80 ? '🟢' : r.pct >= 50 ? '🟠' : '🔴'} Plan ${r.pct}% · ${r.title || 'this build'}${r.missing ? ' — needs: ' + r.missing : ''}`; pct = r.pct;
        if (r.pct >= 80) onTap = () => { location.href = '/guided?chat=' + encodeURIComponent(chat.id); }; }
      else if (f && f.project) text = `🎯 ${f.project}${f.area && f.area !== 'all' ? ' · ' + f.area : ''}${f.mode ? ' · ' + f.mode : ''}`;
      else { text = 'Nothing running'; idle = true; }
      n.className = 'now' + (idle ? ' idle' : '');
    }
    n.appendChild(el('span', 'tx', text)); n.title = text;
    if (pct != null) { const b = el('span', 'bar'), i = el('i'); i.style.width = Math.min(100, pct) + '%'; b.appendChild(i); b.setAttribute('role', 'progressbar'); b.setAttribute('aria-valuenow', String(pct)); b.setAttribute('aria-valuemin', '0'); b.setAttribute('aria-valuemax', '100'); n.appendChild(b); }
    if (onTap) n.appendChild(btn('btn', build && onTap === showBuild ? '👁 Open' : '🚀 Build it', null, onTap));
  }
  function watchBuild() {
    const b = ((chat && chat.builds) || []).slice(-1)[0];
    clearTimeout(buildT);
    if (!b) { build = null; return; }
    const poll = async () => {
      try { const p = await api('GET', 'build?bid=' + encodeURIComponent(b.id));
        build = { ...p, fin: p.state === 'built' || p.pct < 0 }; drawNow(); if (sideKey === 'build') showBuild();
        if (!build.fin) buildT = setTimeout(poll, 2500);
      } catch (e) { build = null; drawNow(); }
    };
    poll();
  }
  function showBuild() {
    if (!build) return;
    openSide('build', `🚀 ${build.title || 'Build'} · ${build.project || ''}`, b => {
      const at = (build.stages || []).indexOf(build.stage), ol = el('ol');
      (build.stages || []).forEach((s, i) => ol.appendChild(el('li', '', (i < at || build.state === 'built' ? '✅ ' : i === at ? '⏳ ' : '◻ ') + s)));
      b.appendChild(ol);
      if (build.pct < 0) b.appendChild(el('div', 'err', build.error || 'The build stopped.'));
      b.appendChild(el('a', 'btn', '🧭 Full build view in Guided')).href = '/guided?chat=' + encodeURIComponent(chat.id);
    });
  }

  /* ---------- chat lifecycle ---------- */
  function setChat(v) {
    chat = v; store(KEY, v.id);
    try { window.SIDEBAR && SIDEBAR.reload && SIDEBAR.reload(); } catch (e) {}
    drawHead(); drawMode(); drawThread(); drawStarts(); watchBuild(); drawNow();
    clearTimeout(pollT); if (v.busy) pollT = setTimeout(refresh, 2000);
    if (v.continue_chat && !v.busy) open(v.continue_chat);
  }
  async function refresh() { try { setChat(await api('GET', 'chat?id=' + encodeURIComponent(chat.id))); } catch (e) { oops(e); } }
  async function open(id) { clear(); closeSide(); chat = { id }; await refresh(); }
  async function newChat() { clear(); closeSide(); build = null; setChat(await api('POST', 'new', { face: 'lab' })); $('box').focus(); }
  async function send(text) {
    text = (text || '').trim(); if (!text || !chat) return;
    if (chat.busy) { $('box').value = text; return; }
    sent = text; clear(); $('send').disabled = true; drawNow(`⏳ ${cname()} is answering…`, null, null, false);
    try { setChat(await api('POST', 'send', { id: chat.id, text })); $('box').value = ''; grow(); }
    catch (e) { oops(e); $('box').value = text; }
    finally { $('send').disabled = false; }
  }
  $('send').onclick = () => send($('box').value);
  $('box').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && matchMedia('(pointer:fine)').matches) { e.preventDefault(); send($('box').value); } });
  const grow = () => { const b = $('box'); b.style.height = 'auto'; b.style.height = Math.min(b.scrollHeight + 2, innerHeight * 0.4) + 'px'; };
  $('box').addEventListener('input', grow);
  $('newchat').onclick = () => newChat().catch(oops);

  /* ---------- theme ---------- */
  function paintTheme() { $('theme').textContent = document.documentElement.dataset.theme === 'light' ? '🌙' : '☀️'; }
  $('theme').onclick = () => { const t = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light'; document.documentElement.dataset.theme = t; store('ailab.theme', t); paintTheme(); };
  paintTheme();

  /* ---------- 💬 chats: phone = drawer, desk = fold/unfold ---------- */
  $('chatsbtn').onclick = () => {
    if (matchMedia('(min-width: 900px)').matches) { document.body.classList.toggle('cs-fold'); store('ailab.desk.fold', document.body.classList.contains('cs-fold') ? '1' : ''); }
    else if (window.SIDEBAR) SIDEBAR.open();
  };
  if (read('ailab.desk.fold') === '1') document.body.classList.add('cs-fold');

  /* ---------- ☰ every tool — nothing deleted, moved behind one tap (D5 + D7) ---------- */
  const g = () => '/guided?chat=' + encodeURIComponent((chat && chat.id) || '');
  const TOOLS = [
    ['This chat — full 🧭 Guided screen', [
      ['🎯', 'Focus & ⭐ presets', 'Pick project, page, mode; one-tap presets', g],
      ['🗺', 'Survey', 'Where are we on a tool or page', g],
      ['🧵', 'Threads & sessions', 'Find a work session and continue it', g],
      ['🗂', 'Work tabs', 'Your open-work strip and tab sets', g],
      ['📍', 'Marks', 'Picture of a page — tap spots for the AI', g],
      ['⌨️', 'Terminal mode', 'Run gandalf commands from the chat', g],
      ['🖼', 'Show me & 🎬 Stage', 'The finished-UI preview and every picture', g],
      ['🪟', 'Hermes live', 'The real Hermes app, point at a spot', g],
      ['📎', 'Attach files', 'Pictures, video, any file', g],
      ['🧾', 'Build prompt · 💡 Park · 🔄 Consolidate', 'Chat → .md prompt, save ideas, merge chats', g],
    ]],
    ['Lab pages', [
      ['🧪', 'Workbench (bench)', 'Models side by side, runs, library', () => '/workbench'],
      ['✦', 'Make box', 'One box: picture, video, sound', () => '/make'],
      ['🔁', 'Loop', 'AI Lab ↔ Hermes ↔ ProReady', () => '/loop'],
      ['📓', 'Craft Book', 'What the Lab has learned', () => '/craft'],
      ['🛠', 'Improve', 'Improve chat', () => '/improve'],
      ['🗂', 'Projects', 'Every project, where you stopped', () => '/projects'],
      ['🪞', 'Show & change', 'Live screen on its own page', () => '/live'],
      ['⌂', 'Front door', 'The one-box home', () => '/'],
    ]],
  ];
  function drawDrawer() {
    const b = $('drawerbody'); b.innerHTML = '';
    for (const [h, items] of TOOLS) {
      b.appendChild(el('h2', '', h));
      for (const [ic, lb, s, href] of items) {
        const a = el('a', 'it'); a.href = href(); a.append(el('span', '', ic), el('span', '', lb), el('span', 's', s)); b.appendChild(a);
      }
    }
    b.appendChild(el('h2', '', 'Overrides — old pickers (the switchboard reads them as pins)'));
    const pin = (label, sel) => { const w = el('label', 'pin'); w.append(el('span', '', label), sel); b.appendChild(w); };
    const tsel = el('select'); tsel.setAttribute('aria-label', 'Tier for this chat');
    tiers.forEach(t => tsel.appendChild(new Option(`${t.icon || ''} ${t.label || t.tier}${t.model ? ' — ' + t.model : ''}`, t.tier)));
    tsel.value = (chat && chat.tier) || '';
    tsel.onchange = async () => { try { setChat(await api('POST', 'tier', { id: chat.id, tier: tsel.value })); } catch (e) { oops(e); } };
    pin('🎚 Tier for this chat', tsel);
    const csel = el('select'); csel.setAttribute('aria-label', 'Personality card');
    cards.forEach(c => csel.appendChild(new Option(`${c.icon || '🃏'} ${c.name}`, c.id)));
    csel.value = (chat && chat.card && chat.card.id) || '';
    csel.onchange = async () => { try { setChat(await api('POST', 'card', { id: chat.id, card: csel.value })); } catch (e) { oops(e); } };
    if (cards.length) pin('🃏 Personality card', csel);
    const psel = el('select'); psel.setAttribute('aria-label', 'Privacy for this chat');
    [['', 'Default (global)'], ['open', '🌐 Open'], ['private', '🔒 Private'], ['local', '🏠 Local only']].forEach(([v, t]) => psel.appendChild(new Option(t, v)));
    psel.value = (chat && chat.privacy_own) || '';
    psel.onchange = async () => { try { setChat(await api('POST', 'privacy', { id: chat.id, scope: 'chat', mode: psel.value })); } catch (e) { oops(e); } };
    pin('🔒 Privacy for this chat', psel);
    const more = [['⭐', 'Lab roster', 'Which model for what — Workbench ⭐ card', '/workbench'],
                  ['🎨', 'Make box pickers', 'Picture/video model order', '/make']];
    if (hermes) more.push(['🪜', 'Ladder pins & 🆕 Model Scout', 'In Hermes ⚙️ Settings', hermes + '/']);
    for (const [ic, lb, s, href] of more) { const a = el('a', 'it'); a.href = href; a.append(el('span', '', ic), el('span', '', lb), el('span', 's', s)); b.appendChild(a); }
  }
  $('tools').onclick = () => { drawDrawer(); $('drawer').showModal(); $('tools').setAttribute('aria-expanded', 'true'); };
  $('drawer').addEventListener('close', () => $('tools').setAttribute('aria-expanded', 'false'));
  $('drawer').addEventListener('click', e => { if (e.target === $('drawer')) $('drawer').close(); });   /* backdrop tap (closedby fallback) */

  /* ---------- boot ---------- */
  async function boot() {
    try {
      const [t, c, s] = await Promise.all([api('GET', 'tiers').catch(() => ({})), api('GET', 'cards').catch(() => ({})),
        fetch('/api/state').then(r => r.json()).catch(() => ({}))]);
      tiers = t.tiers || []; cards = c.cards || []; hermes = String(s.hermes_url || '').replace(/\/+$/, '');
      const qp = new URLSearchParams(location.search), want = qp.get('chat');
      if (qp.get('mode') === 'make' || qp.get('mode') === 'build') { const all = modes(); all._last = qp.get('mode'); store(MKEY, JSON.stringify(all)); }
      if (qp.get('new') === '1') await newChat();
      else { const id = want || read(KEY); if (id) { try { await open(id); } catch (e) { await newChat(); } } else await newChat(); }
      if (qp.get('text') && !$('box').value) { $('box').value = qp.get('text').slice(0, 20000); grow(); }
      if (location.search) history.replaceState(null, '', location.pathname);
    } catch (e) { oops(e); }
    try {
      if (window.ChatSidebar) window.SIDEBAR = ChatSidebar.mount({
        app: 'lab', get: sub => api('GET', sub), post: (sub, body) => api('POST', sub, body),
        onNew: () => newChat().catch(oops),
        onOpen: c => open(c.id).catch(oops),
      });
    } catch (e) { /* the chat still works without the list */ }
    drawMode(); drawStarts();
  }
  boot();
})();

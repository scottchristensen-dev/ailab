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
    + '<style>html,body{margin:0;background:#0d1520;color:#e8dfc8;font:.938rem system-ui,sans-serif}*{box-sizing:border-box}</style>';

  async function api(method, path, body) {
    const r = await fetch('/api/guided/' + path, method === 'GET' ? {} :
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
    let d = {};
    try { d = await r.json(); } catch (e) {}
    if (!r.ok || d.ok === false) throw new Error(d.error || d.message || ('HTTP ' + r.status));
    return d;
  }

  let chat = null, tiers = [], cards = [], hermes = '', pollT = 0, buildT = 0, build = null, sent = '', sideKey = '', mk = null, mkT = 0;
  const oops = e => { const b = $('err'); b.textContent = (e && e.message) || String(e); b.hidden = false; };
  const clear = () => { $('err').hidden = true; };
  const cname = () => (chat && chat.card && chat.card.name) || 'Lab';

  /* ---------- 🔨 Build / 🎨 Make — per chat, remembered on this device ---------- */
  function modes() { try { return JSON.parse(read(MKEY) || '{}') || {}; } catch (e) { return {}; } }
  function mode() { return (chat && chat.mode) || (chat && modes()[chat.id]) || modes()._last || 'build'; }
  async function setMode(m) {                    /* 🎨 M6: Hermes holds the mode per chat — Make lets the coach propose buttons */
    const all = modes(); if (chat) all[chat.id] = m; all._last = m; store(MKEY, JSON.stringify(all));
    if (chat && chat.mode !== m) { try { setChat(await api('POST', 'mode', { id: chat.id, mode: m })); return; } catch (e) { oops(e); } }
    drawMode(); drawStarts(); drawNow();
  }
  function drawMode() {
    const m = mode();
    $('m-build').setAttribute('aria-checked', String(m === 'build')); $('m-make').setAttribute('aria-checked', String(m === 'make'));
    $('box').placeholder = m === 'make' ? 'What should we make?' : 'What should we build or fix?';
    boxKind();
  }
  /* ✨ 2026-12-08: the main box tells the improver what it holds — build / picture / video */
  function boxKind() { const b = $('box'); b.dataset.improve = mode() !== 'make' ? 'build' : (VIDEO_RX.test(b.value) ? 'video' : 'image'); }
  $('box').addEventListener('input', () => boxKind());
  $('m-build').onclick = () => setMode('build'); $('m-make').onclick = () => setMode('make');
  const START = {
    build: [['🧭 Plan a feature', 'Help me plan a new feature: '], ['🐞 Fix something', 'Something is broken: '],
            ['🗺 Where are we on…', 'Where are we on '], ['🔍 Review a page', 'Review this page and tell me the top 3 fixes: ']],
    make: [['🧍 Make a character', () => newCharacter()], ['🩺 Medical body views', () => bodyViewsPicker()], ['👥 Batch of characters', () => batchPicker()],
           ['👗 Dress a character', () => dressPicker()],
           ['📚 Characters', () => library()], ['🖼 A picture', 'Make a picture of '], ['🏃 A motion', 'Make a motion: ']],
  };
  function drawStarts() {
    const s = $('starts'); s.innerHTML = '';
    const said = chat && (chat.messages || []).some(m => m.role === 'user');
    if (said) { s.hidden = true; return; }
    s.hidden = false;
    START[mode()].forEach(([lb, fill]) => s.appendChild(btn('chip', lb, typeof fill === 'function' ? 'Open it beside the chat' : 'Start the box with this',
      () => { if (typeof fill === 'function') return fill(); const b = $('box'); b.value = fill; b.focus(); grow(); })));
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
    drawAdult();
    $('title').textContent = (s && s.title) || (f && f.project ? '🎯 ' + f.project + (f.area && f.area !== 'all' ? ' · ' + f.area : '') : 'AI Lab');
  }
  $('privacy').onclick = async () => {
    if (!chat) return;
    const order = ['open', 'private', 'local', ''], cur = chat.privacy_own || '';
    try { clear(); setChat(await api('POST', 'privacy', { id: chat.id, scope: 'chat', mode: order[(order.indexOf(cur) + 1) % order.length] })); } catch (e) { oops(e); }
  };

  /* ---------- 🔞 N2 (2026-12-11): the adult flow switch — per chat, kept on this device ---------- */
  const adultKey = () => 'ailab.adult.' + ((chat && chat.id) || '');
  const adultOn = () => { try { return localStorage.getItem(adultKey()) === '1'; } catch (e) { return false; } };
  function drawAdult() {
    const on = adultOn(), b = $('adult');
    b.setAttribute('aria-pressed', String(on)); b.setAttribute('aria-label', '🔞 Adult flow ' + (on ? 'on' : 'off'));
  }
  async function adultPanel() {
    let d; try { d = await lab('GET', 'nsfw'); } catch (e) { return oops(e); }
    openSide('nsfw', '🔞 Adult flow — on for this chat', b => {
      b.appendChild(el('div', 'note', d.line));
      b.appendChild(el('div', 'note', 'Pictures: candidates side by side, you tap ✨ Finish on the one you like. Clips use the adult-tuned Wan 14B when it is unlocked. Private or Local only — never 🌐 Open.'));
      const row = el('div', 'acts');
      [1, 2, 4, 8].forEach(n => { const c = btn('chip', `×${n}`, `${n} candidate pictures each time`, async () => { try { await lab('POST', 'nsfw', { candidates: n }); adultPanel(); } catch (e) { oops(e); } });
        c.setAttribute('aria-pressed', String(d.settings.candidates === n)); row.appendChild(c); });
      b.appendChild(el('div', 'note', 'Candidates per picture'));
      b.appendChild(row);
      b.appendChild(btn('btn', d.settings.smooth ? '〰️ Smooth clips: on' : '〰️ Smooth clips: off', 'RIFE ×2 after each local clip (about 2½ min more)',
        async () => { try { await lab('POST', 'nsfw', { smooth: !d.settings.smooth }); adultPanel(); } catch (e) { oops(e); } }));
      /* 🎭 2026-12-11 (Scott: "option to use face+body vs Klein") — the default; every result also offers the other way */
      b.appendChild(el('div', 'note', 'With a character'));
      const rr = el('div', 'acts');
      [['facebody', '🎭 Face + body', '🔒 Venice qwen-edit with the face + body pictures (~$0.04 each); 🏠 Local: LUSTIFY, the face goes on at ✨ Finish'],
       ['klein', '🧍 Klein', 'On gandalf, $0, the face held exactly — may come out clothed']].forEach(([id, lb, tip]) => {
        const c = btn('chip', lb, tip, async () => { try { await lab('POST', 'nsfw', { char_route: id }); adultPanel(); } catch (e) { oops(e); } });
        c.setAttribute('aria-pressed', String(d.settings.char_route === id)); rr.appendChild(c); });
      b.appendChild(rr);
      b.appendChild(el('div', 'note', d.settings.char_route === 'klein' ? '🧍 Klein: on gandalf, $0, face exact, may stay clothed.'
        : '🎭 Face + body: 🔒 Venice (~$0.04 each) · 🏠 Local: LUSTIFY, then the face at ✨ Finish.'));
      /* 🔓 the 14B adult clip model — this used to live only in Workbench ⚙️ Video paths (Older screens) */
      const vp = el('div', 'acts'); b.appendChild(el('div', 'note', 'Adult clips (Wan 14B)')); b.appendChild(vp);
      fetch('/api/video_paths').then(r => r.json()).then(v => {
        const p = (v.paths || []).find(x => x.id === 'local_14b'); if (!p) return;
        const shut = p.locked && !p.unlocked;
        vp.appendChild(el('span', 'note', shut ? '🔒 locked — clips use the smaller 5B' : '🔓 unlocked — 🔞 clips use it first'));
        vp.appendChild(btn('btn' + (shut ? ' pri' : ''), shut ? '🔓 Unlock 14B' : '🔒 Lock again', 'Your 2026-11-24 rule: off until you unlock it',
          async () => { try { await fetch('/api/video_paths', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: 'local_14b', unlock: shut }) }); adultPanel(); } catch (e) { oops(e); } }));
      }).catch(() => {});
    });
  }
  $('adult').onclick = async () => {
    if (!chat) return;
    const on = !adultOn();
    try { on ? localStorage.setItem(adultKey(), '1') : localStorage.removeItem(adultKey()); } catch (e) {}
    drawAdult();
    if (on) {
      if (!chat.privacy || chat.privacy === 'open') {          /* 🔞 is never 🌐 open — the chat goes 🔒 too */
        try { setChat(await api('POST', 'privacy', { id: chat.id, scope: 'chat', mode: 'private' })); } catch (e) { oops(e); }
      }
      adultPanel();
    }
  };

  /* ---------- the chat ---------- */
  /* 🖼 2026-12-14 Scott: a reply with a page mockup in it showed as a wall of raw <div style=…> text. The HTML now opens as a
     👁 Preview beside the chat (same sandboxed frame as mockups); the code folds under 🧩 Code. */
  const HTML_RX = /```html\s*([\s\S]*?)```|(<(?:!doctype|html|div|section|svg|table|main|article)\b[\s\S]*<\/(?:html|div|section|svg|table|main|article)>)/i;
  function words(d, text) {                      /* coach replies: short part, then ---more--- folded */
    let s = String(text || '');
    const hm = s.match(HTML_RX);
    if (hm) {
      const html = (hm[1] || hm[2] || '').trim(); s = (s.slice(0, hm.index) + '\n' + s.slice(hm.index + hm[0].length)).trim();
      const a = el('div', 'acts'), ttl = '👁 Preview';
      a.appendChild(btn('btn pri', ttl, 'Open what it drew beside the chat', () => openSide('h' + html.length + html.slice(0, 40), ttl, b => visual(b, { kind: 'mockup', html, title: 'reply' }))));
      const det = el('details', 'code'); det.appendChild(el('summary', '', '🧩 Code')); const pre = el('pre'); pre.textContent = html; det.appendChild(pre); det.appendChild(copyBtn(html));
      if (s) words(d, s);
      d.appendChild(a); d.appendChild(det); return;
    }
    const [top, ...rest] = s.split(/\n?-{3}more-{3}\n?/i);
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
      w.appendChild(el('span', 'made', `🔓 ${m.handoff.model} (uncensored) answered instead — ${m.handoff.why}`));
      if (chat.handoff_lane && !chat.busy) w.appendChild(btn('btn', '↩ Back', 'Next step goes back to this chat’s own model',
        async () => { try { clear(); setChat(await api('POST', 'handoff/back', { id: chat.id })); } catch (e) { oops(e); } }));
    }
    if (last) {
      w.appendChild(btn('btn', '✋ Send to uncensored', 'Have the uncensored model redo this answer',
        async () => { try { clear(); setChat(await api('POST', 'handoff', { id: chat.id, lane: 'open' })); } catch (e) { oops(e); } }));
      const on = chat.handoff_auto !== false, a = btn('chip', on ? '🔓 Auto-switch: on' : '🔓 Auto-switch: off', 'When a model refuses or cleans up a make request, the uncensored model does it instead (this chat only)',
        async () => { try { clear(); setChat(await api('POST', 'handoff/auto', { id: chat.id, on: !on })); } catch (e) { oops(e); } });
      a.setAttribute('aria-pressed', String(on)); w.appendChild(a);
    }
    return w.childNodes.length ? w : null;
  }
  /* 📜 2026-12-14 Scott: "the ability to read and scroll needs usability improvements".
     • the reading area's bottom gap follows the real footer height (it was a fixed 210 px, so a tall footer hid replies)
     • at the bottom when a reply lands → it follows; scrolled up to read → it stays put and ⬇ Newest appears
     • ⬆ Top of reply on long answers */
  const atBottom = () => innerHeight + scrollY >= document.documentElement.scrollHeight - 140;
  let seenCount = 0;
  function fitFooter() {
    const h = document.querySelector('footer').getBoundingClientRect().height;
    document.documentElement.style.setProperty('--fh', Math.round(h) + 'px');
  }
  function jumpShow() { $('jump').hidden = atBottom(); }
  function drawThread() {
    const follow = atBottom(), before = scrollY;
    drawThread0();
    const n = ((chat && chat.messages) || []).length, grew = n > seenCount; seenCount = n;
    if (follow && grew) requestAnimationFrame(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'smooth' }));
    else scrollTo(0, before);
    $('thread').querySelectorAll('.msg.assistant').forEach(m => {
      if (m.scrollHeight > innerHeight * 1.2 && !m.querySelector('.totop')) {
        const t = btn('btn totop', '⬆ Top of this reply', null, () => m.scrollIntoView({ behavior: 'smooth', block: 'start' })); m.appendChild(t); }
    });
    requestAnimationFrame(jumpShow);
  }
  function drawThread0() {
    const th = $('thread'); th.innerHTML = '';
    const msgs = (chat && chat.messages) || [];
    const talk = msgs.filter(x => x.role === 'user' || x.role === 'assistant');
    const lastA = talk.length && talk[talk.length - 1].role === 'assistant' ? talk[talk.length - 1] : null;
    const bpAt = msgs.map(x => x.kind).lastIndexOf('buildprompt'), lastBp = bpAt >= 0 ? msgs[bpAt] : null;
    const after = bpAt >= 0 ? msgs.slice(bpAt + 1) : [], builtAfter = after.some(x => x.role === 'notice' && /^🚀 Build started|^⛔/.test(x.content || ''));
    const tail = msgs[msgs.length - 1], lastStop = tail && tail.role === 'notice' && /^⛔ Build not started/.test(tail.content || '') ? tail : null;
    for (const m of msgs) {
      if (m.role === 'panel' || m.role === 'stitch') continue;
      if (m.role === 'context' || m.role === 'term') {
        const d = el('div', 'msg notice'), det = el('details');
        det.appendChild(el('summary', '', m.role === 'term' ? '⌨️ ' + String(m.cmd || 'Terminal').slice(0, 100) + (m.rc ? ' · ✗ exit ' + m.rc : ' · ✓')
          : m.thread ? '🧵 Picked up: ' + (m.thread_name || m.thread) : '📝 Handoff from the previous chat'));
        const pre = el('pre'); pre.textContent = m.role === 'term' ? (m.out || '') : (m.content || ''); det.appendChild(pre); d.appendChild(det);
        th.appendChild(d); continue;
      }
      if (m.role === 'notice') {
        const d = el('div', 'msg notice', m.content || '');
        if (m === lastStop && !chat.busy) {                /* 🚀 2026-12-07: a ⛔ stop gets a way on, not a dead end */
          const a = el('div', 'acts'); a.appendChild(btn('btn pri', '🚀 Try again', 'Start the build with the saved build prompt', ev => { ev.currentTarget.disabled = true; buildNow(); }));
          a.appendChild(btn('btn', '✨ Rewrite it better', 'Rewrite the build prompt, then you approve it', ev => { ev.currentTarget.disabled = true; rewriteBp(); }));
          d.appendChild(a); }
        th.appendChild(d); continue; }
      const d = el('div', 'msg ' + m.role);
      if (m.role === 'assistant') {
        d.appendChild(el('span', 'who', `${cname()}${m.model ? ' · ' + m.model : ''}`));       /* D2 chip: which model made it */
        if (m.kind === 'buildprompt') {
          d.appendChild(document.createTextNode('🧾 Build prompt saved: ' + ((m.task_file || m.file || '').replace(/^\/home\/[^/]+\//, '~/') || 'on gandalf')));
          const a = el('div', 'acts');
          if (m === lastBp && !chat.busy && !builtAfter) {   /* ✅ 2026-12-07: his choice — build with it, or rewrite it first */
            a.appendChild(btn('btn pri', '🚀 Build with this prompt', 'Start the build now — own branch, nothing goes live without your ✅', ev => { ev.currentTarget.disabled = true; buildNow(); }));
            a.appendChild(btn('btn', '✨ Rewrite it better first', 'Rewrite this prompt — you approve the new one before anything runs', ev => { ev.currentTarget.disabled = true; rewriteBp(); }));
          }
          a.appendChild(btn('btn', '📄 Open', null, () => openSide('bp' + m.ts, '🧾 Build prompt', b => { const p = el('pre'); p.textContent = m.content || ''; b.appendChild(p); b.appendChild(copyBtn(m.content)); })));
          d.appendChild(a);
        } else words(d, m.content);
        if (m.visual) {
          const a = el('div', 'acts'), ttl = (m.visual.kind === 'mockup' ? '👁 ' : '🗺 ') + (m.visual.title || 'The plan');
          a.appendChild(btn('btn', ttl, 'Open it beside the chat', () => openSide('v' + m.ts, ttl, b => visual(b, m.visual))));
          d.appendChild(a);
        }
        if (m.actions && m.actions.length) {          /* 🎨 M6: proposed maker steps — tap = run */
          const a = el('div', 'acts mk');
          m.actions.forEach(x => a.appendChild(btn('btn pri', x.label, 'Run this maker step', ev => { ev.currentTarget.disabled = true; runAction(x); })));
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
    const stayTucked = key === sideKey && !$('sidetab').hidden;   /* a live refresh (build progress, Owed) never pops it back */
    sideKey = key; $('sidetitle').textContent = title; const b = $('sidebody'); b.innerHTML = ''; fill(b);
    if (stayTucked) { $('sidetabname').textContent = title; return; }
    showSide(); $('sideclose').focus();
  }
  function showSide() { $('side').hidden = false; $('sidetab').hidden = true; document.body.classList.add('side-open'); }
  /* 🖼 2026-12-14 Scott: "the preview … can be put away so I have room to type and make another" — ▾ hides the panel but
     keeps what's in it; the 🖼 tab brings it back. On a phone, tapping the message box puts it away by itself. */
  function tuckSide() {
    if ($('side').hidden || !sideKey) return;
    $('side').hidden = true; document.body.classList.remove('side-open');
    $('sidetabname').textContent = $('sidetitle').textContent || 'Result'; $('sidetab').hidden = false;
  }
  function closeSide() { sideKey = ''; $('side').hidden = true; $('sidetab').hidden = true; document.body.classList.remove('side-open'); $('sidebody').innerHTML = ''; }
  $('sideclose').onclick = closeSide;
  $('sidetuck').onclick = tuckSide;
  $('sidetab').onclick = () => { if (sideKey) showSide(); };
  $('box').addEventListener('focus', () => { if (innerWidth < 900) tuckSide(); });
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
    const auto = text == null;
    if (text == null) {
      const f = chat && chat.focus, r = chat && chat.readiness;
      const tl = chat && (chat.messages || []).slice(-1)[0];
      if (chat && chat.busy && tl && tl.role === 'notice' && /^🚀 Getting the build ready/.test(tl.content || '')) {
        text = '🚀 Getting the build ready — writing the build prompt, then 🔍 a quick review…'; pct = 10; idle = false; }
      else if (chat && chat.busy) { text = `⏳ ${cname()} is answering…`; idle = false; }
      else if (mk && mk.state === 'running') { const st = (mk.steps || []).slice(-1)[0]; text = `🎨 ${mk.label}${st ? ' · ' + st.t : ' …'}`; idle = false; }
      else if (build && !build.fin && build.state === 'waiting') { text = `⏸ ${build.title || 'Build'} · ${(build.now || '').replace(/^⏸ /, '')}`; onTap = showBuild; idle = false; }
      else if (build && !build.fin) { text = `${build.lane === 'api' ? '🔑' : build.lane === 'alt' ? '🔀' : '🚀'} ${build.title || 'Build'} · ${build.stage || '…'}${build.lane === 'api' ? ' · API key' : build.lane === 'alt' ? ` · ${(build.model || 'backup model').split('/').pop()}` : ''}`; pct = Math.max(0, build.pct || 0); onTap = showBuild; idle = false; }
      else if (mk && mk.state === 'done' && mode() === 'make') {           /* ✅ 2026-12-08: say the make finished, tap to see it */
        const n = ((mk.result || {}).views || []).length; text = `✅ Made: ${mk.label.replace(/^\S+\s/, '')}${n > 1 ? ` · ${n} views` : ''}`; onTap = () => showResult(mk); idle = false; }
      else if (mk && mk.state === 'failed' && mode() === 'make') { text = `⚠️ ${mk.label.replace(/^\S+\s/, '')} didn't finish — ${mk.error || ''}`; idle = false; }
      else if (r && mode() === 'make') { text = '🎨 Ready — type what to make, or tap a starter'; idle = true;
        onTap = goBuild; }                                  /* the build plan lives in 🔨 Build; 🛠 still reaches it */
      else if (r) { text = `${r.pct >= 80 ? '🟢' : r.pct >= 50 ? '🟠' : '🔴'} Plan ${r.pct}% · ${r.title || 'this build'}${r.missing ? ' — needs: ' + r.missing : ''}`; pct = r.pct;
        onTap = goBuild; }                                  /* 2026-12-07: shown in Build AND Make mode, starts the build here */
      else if (f && f.project) text = `🎯 ${f.project}${f.area && f.area !== 'all' ? ' · ' + f.area : ''}${f.mode ? ' · ' + f.mode : ''}`;
      else { text = 'Nothing running'; idle = true; }
      n.className = 'now' + (idle ? ' idle' : '');
    }
    n.appendChild(el('span', 'tx', text)); n.title = text;
    if (pct != null) { const b = el('span', 'bar'), i = el('i'); i.style.width = Math.min(100, pct) + '%'; b.appendChild(i); b.setAttribute('role', 'progressbar'); b.setAttribute('aria-valuenow', String(pct)); b.setAttribute('aria-valuemin', '0'); b.setAttribute('aria-valuemax', '100'); n.appendChild(b); }
    const mkm = mode() === 'make';
    /* 🎨 2026-12-07 (Scott): in Make the main button MAKES the picture/video; 🛠 stays, small, for the code build */
    if (mkm && auto && chat && !chat.busy && !(mk && mk.state === 'running')) {   /* 2026-12-07: ALWAYS the make button in 🎨 */
      const w = makeWhat() || { label: '🎨 Make it', why: 'Type what to make (a picture, or a video/clip), then tap here' };
      if (mk && mk.state === 'done' && onTap && onTap !== goBuild && onTap !== showBuild) {
        n.appendChild(btn('btn pri', '👁 See it', 'Open what was just made', onTap));
        n.appendChild(btn('btn', w.label, w.why, makeNow)); onTap = goBuild;
      } else n.appendChild(btn('btn pri', w.label, w.why, makeNow));
      if (onTap && onTap !== showBuild)
        n.appendChild(btn('btn', armed ? '🛠 Tap again' : '🛠', 'Build the tool — changes the Lab code (shows in 🗂 Builds), makes no picture', onTap));
      else if (onTap) n.appendChild(btn('btn', '👁 Open', null, onTap));
      return;
    }
    if (onTap) n.appendChild(btn('btn', build && onTap === showBuild ? '👁 Open' : armed ? '🚀 Tap again to build' : mkm ? '🛠 Build the tool' : '🚀 Build it',
      mkm && onTap !== showBuild ? 'Changes the Lab code (shows in 🗂 Builds) — it does not make a picture' : null, onTap));
  }
  /* What 🎨 Make it would run: the coach's newest proposed step, else a picture/video from the box or his last message */
  const VIDEO_RX = /\b(video|clip|animat\w*|motion|moving|footage|gif)\b/i;
  function makeWhat() {
    const msgs = (chat && chat.messages) || [];
    const box = ($('box').value || '').trim();
    if (!box) {
      for (let i = msgs.length - 1; i >= 0; i--) {
        const m = msgs[i];
        if (m.role === 'user') break;                    /* only a proposal made after his newest message */
        if (m.role === 'assistant' && m.actions && m.actions.length)
          return { action: m.actions[0], label: m.actions[0].label, why: 'Run the step the chat proposed' };
      }
    }
    const said = box || ((msgs.filter(m => m.role === 'user').slice(-1)[0] || {}).content || '').trim();
    if (!said) return null;
    const vid = VIDEO_RX.test(said), p = said.slice(0, 1200);
    return vid ? { action: { tool: 'clip_make', args: { prompt: p }, label: '🎬 ' + p.slice(0, 40) }, label: '🎬 Make the video', why: 'Makes the video now (from ' + (box ? 'the box' : 'your last message') + ')' }
               : { action: { tool: 'picture_make', args: { prompt: p }, label: '🖼 ' + p.slice(0, 40) }, label: '🎨 Make the picture', why: 'Makes the picture now (from ' + (box ? 'the box' : 'your last message') + ')' };
  }
  function makeNow() { const w = makeWhat();
    if (!w) { const b = $('box'); b.placeholder = 'Say what to make — e.g. "a 5-second video of waves at sunset"'; b.focus(); return; }
    if ($('box').value.trim()) $('box').value = ''; runAction(w.action); }
  async function buildNow() { if (!chat || chat.busy) return; if (needWriter()) return pickWriter(buildNow);
    try { setChat(await api('POST', 'build', { id: chat.id })); } catch (e) { oops(e); } }
  /* 🧠 2026-12-07: adult work — he picks who writes the build prompt before anything starts (Claude may refuse) */
  const hasBp = () => ((chat && chat.messages) || []).some(m => m.kind === 'buildprompt' || (m.role === 'context' && m.file));
  const needWriter = () => chat && chat.explicit && !chat.writer_choice && !hasBp();
  function pickWriter(then) {
    openSide('writer', '🧠 Who writes the build prompt?', b => {
      b.appendChild(el('div', 'note', 'This chat is adult work. Claude may refuse or argue — pick before it starts.'));
      [['auto', '1 ⭐ Auto (recommended) — Claude first, Venice uncensored takes over if it refuses'],
       ['venice', '2 🔓 Venice uncensored — never refuses'], ['claude', '3 🧠 Claude only']].forEach(([w, lb]) =>
        b.appendChild(btn('btn' + (w === 'auto' ? ' pri' : ''), lb, null, async ev => {
          ev.currentTarget.disabled = true;
          try { setChat(await api('POST', 'writer', { id: chat.id, writer: w })); closeSide(); then(); } catch (e) { oops(e); } })));
      b.appendChild(el('div', 'note', 'The code itself is built by Claude Code (the only builder Night Shift runs).'));
    });
  }
  async function rewriteBp() { if (!chat || chat.busy) return; try { setChat(await api('POST', 'buildprompt/better', { id: chat.id })); } catch (e) { oops(e); } }
  /* 🚀 2026-12-07: the chat kept saying "tap 🚀 Build it" with no button on the Desk. Plan ≥80% → one tap; under → two taps. */
  let armed = false, armT = 0;
  async function goBuild() {
    if (!chat || chat.busy || (build && !build.fin)) return;
    const r = chat.readiness;
    if (!(r && r.pct >= 80) && !armed) { armed = true; drawNow(); clearTimeout(armT); armT = setTimeout(() => { armed = false; drawNow(); }, 4000); return; }
    armed = false; clearTimeout(armT);
    if (needWriter()) return pickWriter(goBuild);
    try { setChat(await api('POST', 'build', { id: chat.id })); drawNow('🚀 Writing the build prompt, then starting Claude Code…', null, null, false); }
    catch (e) { oops(e); }
  }
  function watchBuild() {
    const b = ((chat && chat.builds) || []).slice(-1)[0];
    clearTimeout(buildT);
    if (!b) { build = null; return; }
    const poll = async () => {
      try { const p = await api('GET', 'build?bid=' + encodeURIComponent(b.id));
        build = { ...p, fin: p.state === 'built' || p.pct < 0 }; drawNow(); if (sideKey === 'build') showBuild();
        if (!build.fin) buildT = setTimeout(poll, build.state === 'waiting' ? 30000 : 2500);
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
      b.appendChild(el('a', 'btn', '🗂 All builds')).href = '/builds';
      b.appendChild(el('a', 'btn', '🧭 Full build view in Guided')).href = '/guided?chat=' + encodeURIComponent(chat.id);
    });
  }

  /* ---------- chat lifecycle ---------- */
  function setChat(v) {
    chat = v; store(KEY, v.id);
    try { window.SIDEBAR && SIDEBAR.reload && SIDEBAR.reload(); } catch (e) {}
    drawHead(); drawMode(); drawThread(); drawStarts(); watchBuild(); drawNow();
    clearTimeout(pollT); if (v.busy) pollT = setTimeout(refresh, 2000);
    if (v.continue_chat && !v.busy) {             /* 2026-12-07: the next chat keeps this chat's 🔨/🎨 mode */
      const all = modes(); all[v.continue_chat] = v.mode || mode(); store(MKEY, JSON.stringify(all)); open(v.continue_chat); }
  }
  async function refresh() { try { setChat(await api('GET', 'chat?id=' + encodeURIComponent(chat.id))); } catch (e) { oops(e); } }
  async function open(id) { clear(); closeSide(); chat = { id }; await refresh(); }
  async function newChat() {
    clear(); closeSide(); build = null; let v = await api('POST', 'new', { face: 'lab' });
    if (modes()._last === 'make') v = await api('POST', 'mode', { id: v.id, mode: 'make' }).catch(() => v);
    setChat(v); $('box').focus();
  }
  async function send(text) {
    text = (text || '').trim(); if (!text || !chat) return;
    if (chat.busy) { $('box').value = text; return; }
    sent = text; clear(); $('send').disabled = true; drawNow(`⏳ ${cname()} is answering…`, null, null, false);
    try { setChat(await api('POST', 'send', { id: chat.id, text })); $('box').value = ''; grow(); }
    catch (e) { oops(e); $('box').value = text; }
    finally { $('send').disabled = false; }
  }
  $('send').onclick = () => send($('box').value);
  let mkDrawT = 0; $('box').addEventListener('input', () => { if (mode() !== 'make') return; clearTimeout(mkDrawT); mkDrawT = setTimeout(() => drawNow(), 250); });   /* 🎨 label follows the box */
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
    ['🎨 Make', [
      ['📚', 'Characters', 'The shared library — layers, 🩺 checks, privacy', () => '#library'],
      ['👗', 'Wardrobe', 'Pick a character, pick clothes, render', () => '#wardrobe'],
      ['🧍', 'New character', 'Name, age, looks → 4 nude views', () => '#newchar'],
    ]],
    ['Lab pages', [
      ['🧭', 'Guided', 'Step-by-step building with the coach', () => '/guided'],
      ['📦', 'Builds library', 'Every build — review, ✅ merge, ↩ undo, ▶ next module', () => '/builds'],
      ['🎬', 'Character projects', 'Work with a character — cast, targets, genre, mood, rating, looks', () => '/charproj'],
      ['🧰', 'Owed on gandalf', 'Restarts, APK builds, cleanups builds left — one tap', () => '#owed'],
      ['🔁', 'Loop', 'AI Lab ↔ Hermes ↔ ProReady', () => '/loop'],
      ['📓', 'Craft Book', 'What the Lab has learned', () => '/craft'],
      ['🛠', 'Improve', 'Improve chat', () => '/improve'],
      ['🗂', 'Projects', 'Every project, where you stopped', () => '/projects'],
      ['🪞', 'Show & change', 'Live screen on its own page', () => '/live'],
    ]],
    ['Older screens', [
      ['✦', 'One-box home', 'The old front door', () => '/home'],
      ['✦', 'Make box', 'Picture, video, sound in one box', () => '/make'],
      ['🧪', 'Workbench', 'Models side by side, runs, library', () => '/workbench'],
    ]],
  ];
  function drawDrawer() {
    const b = $('drawerbody'); b.innerHTML = '';
    for (const [h, items] of TOOLS) {
      b.appendChild(el('h2', '', h));
      for (const [ic, lb, s, href] of items) {
        const a = el('a', 'it'); a.href = href(); a.append(el('span', '', ic), el('span', '', lb), el('span', 's', s)); b.appendChild(a);
        const go = { '#library': library, '#wardrobe': dressPicker, '#newchar': newCharacter, '#owed': owed }[a.getAttribute('href')];
        if (go) a.onclick = ev => { ev.preventDefault(); $('drawer').close(); go(); };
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

  /* ---------- 🎨 M6 makers: jobs, 📚 library, 👗 wardrobe, 🧍 new character ---------- */
  async function lab(method, path, body) {
    const r = await fetch('/api/makers/' + path, method === 'GET' ? {} :
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
    let d = {}; try { d = await r.json(); } catch (e) {}
    if (!r.ok || d.ok === false) throw new Error(((d.icon || '') + ' ' + (d.message || d.error || ('HTTP ' + r.status))).trim());
    return d;
  }
  const pic = p => '/api/makers/pic?path=' + encodeURIComponent(p || '');
  const PRIVW = { '': 'Follow the switch', open: '🌐 Open', private: '🔒 Private', local: '🏠 Local only' };
  async function runAction(a) {
    if (!chat) return;
    try {
      clear(); const d = await lab('POST', 'run', { action: { tool: a.tool, args: a.args, label: a.label }, chat: chat.id, privacy: chat.privacy || 'open', adult: adultOn() });
      mk = d.job; drawNow(); watchJob();
    } catch (e) { oops(e); }
  }
  function watchJob() {
    clearTimeout(mkT);
    if (!mk || mk.state !== 'running') return;
    mkT = setTimeout(async () => {
      try { mk = (await lab('GET', 'job?id=' + encodeURIComponent(mk.id))).job; } catch (e) { mk = { ...mk, state: 'failed', error: e.message }; }
      drawNow();
      if (mk.state === 'running') return watchJob();
      if (mk.state === 'failed') return oops(new Error(mk.error || 'That step stopped.'));
      showResult(mk);
    }, 2000);
  }
  function showResult(j) {
    const r = j.result || {};
    openSide('mk' + j.id, '🎨 ' + j.label, b => {
      if (r.video) { const v = el('video'); v.controls = true; v.playsInline = true; v.src = pic(r.path); b.appendChild(v); b.appendChild(el('div', 'note', r.path)); }
      else if ((r.views || []).length > 1) {                           /* 🧍 2026-12-08: all 4 views, in order */
        const names = ['Front', 'Right side', 'Back', 'Left side'];
        r.views.forEach((v, k) => { b.appendChild(el('div', 'note', names[k] || `View ${k + 1}`)); const i = el('img'); i.src = pic(v.path); i.alt = j.label + ' ' + (names[k] || k + 1); i.loading = 'lazy'; b.appendChild(i); });
        if ((r.failed || []).length) b.appendChild(el('div', 'note', '⚠️ Not made: ' + r.failed.join('; ')));
      }
      else if ((r.candidates || []).length > 1) {                       /* 🔞 N2: pick one → ✨ Finish (face + upscale) */
        const g = el('div', 'cands');
        r.candidates.forEach((c, k) => { const f = el('figure'), i = el('img'); i.src = pic(c.path); i.alt = `${j.label} — candidate ${k + 1}`; i.loading = 'lazy';
          f.appendChild(i); f.appendChild(btn('btn', '✨ Finish this one', 'Face fix + upscale on gandalf (about 6 min)',
            () => runAction({ tool: 'picture_finish', args: { path: c.path, prompt: r.prompt || '', id: r.id || '' }, label: '✨ Finish candidate ' + (k + 1) })));
          g.appendChild(f); });
        b.appendChild(g);
        if (r.redo) b.appendChild(btn('btn', '↻ ' + r.redo.label, r.route === 'facebody' ? 'Make them again with Klein: face exact, $0, may stay clothed'
          : 'Make them again with the face + body pictures', () => runAction(r.redo)));
      }
      else if (r.path) { const i = el('img'); i.src = pic(r.path); i.alt = j.label; b.appendChild(i);
        if (r.finish) b.appendChild(btn('btn', '✨ Finish it', 'Face fix + upscale on gandalf (about 6 min)',
          () => runAction({ tool: 'picture_finish', args: { path: r.path, prompt: r.prompt || '', id: r.id || '' }, label: '✨ Finish' }))); }
      if (r.note) b.appendChild(el('div', 'note', r.note));
      const line = [r.model ? '🧠 ' + r.model : '', r.layer ? '📁 ' + r.layer : '', r.check === 'unchecked' ? '🟡 waits for sister ✅' : ''].filter(Boolean).join(' · ');
      if (line) b.appendChild(el('div', 'note', line));
      if (r.id) b.appendChild(btn('btn', '📚 Open the character', null, () => character(r.id)));
    });
  }
  /* 🧰 2026-12-07: Owed on gandalf on the Desk — same list and one-tap runs as Iris ☰ More ▸ 🧰 Owed */
  const OW_BUSY = { now: 1, waiting: 1, running: 1 };
  const owOk = x => x.kind === 'safe' && !OW_BUSY[x.state] && x.state !== 'auto' && x.badge !== 'deletes' && x.badge !== 'fill';
  let owRun = '', owT = 0;
  async function owed() {
    let d;
    try { d = await api('GET', 'owed'); } catch (e) { return oops(e); }
    const items = (d.items || []).filter(x => x.state !== 'auto'), can = items.filter(owOk);
    openSide('owed', '🧰 Owed on gandalf', b => {
      b.appendChild(el('div', 'note', items.length ? `${can.length} Hermes can do itself · ${items.length - can.length} for you to type or check. Steps builds left in the last ${d.days || 3} days.` : 'Nothing owed. ✓'));
      if (can.length) b.appendChild(btn('btn pri', `▶ Let Hermes do all ${can.length} safe steps`, 'Goes in order, stops at the first problem. Nothing that deletes or needs a password runs', () => owGo(can.map(x => x.id))));
      if (owRun) { const p = el('pre'); p.id = 'owlog'; p.textContent = '⏳ running…'; b.appendChild(p); }
      for (const x of items) {
        const r = el('div', 'owit');
        r.appendChild(el('div', '', `${x.label || x.badge || ''} ${OW_BUSY[x.state] ? '· ⏳ running' : x.state === 'failed' ? "· ⚠ didn't work last time" : ''}`));
        r.appendChild(el('div', '', x.what || x.cmd));
        if (x.skip) r.appendChild(el('div', 'note', 'If you skip it: ' + x.skip));
        const c = el('code'); c.textContent = x.cmd; r.appendChild(c);
        if (!OW_BUSY[x.state]) {
          const a = el('div', 'acts');
          if (owOk(x)) a.appendChild(btn('btn pri', '▶ Do it', null, () => owGo([x.id])));
          else a.appendChild(copyBtn(x.cmd));
          a.appendChild(btn('btn', '✓ Already did it', null, () => owMark([x.id], 'done')));
          a.appendChild(btn('btn', '✕ Skip', null, () => owMark([x.id], 'skip')));
          r.appendChild(a);
        }
        b.appendChild(r);
      }
    });
    if (owRun) owFollow();
  }
  async function owGo(ids) { try { owRun = (await api('POST', 'owed/run', { ids })).run; owed(); } catch (e) { oops(e); } }
  async function owMark(ids, state) { try { await api('POST', 'owed/mark', { ids, state }); owed(); } catch (e) { oops(e); } }
  function owFollow() {
    clearTimeout(owT);
    owT = setTimeout(async () => {
      let p; try { p = await api('GET', 'owed/log?run=' + encodeURIComponent(owRun)); } catch (e) { return owFollow(); }   /* the receiver may be restarting */
      const l = $('owlog'); if (l) l.textContent = `${p.finished || 0} of ${p.total || 0} done${p.now_what ? ' · now: ' + p.now_what : ''}\n${(p.log || '').slice(-1500)}`;
      if (p.done) { owRun = ''; if (sideKey === 'owed') owed(); } else owFollow();
    }, 3000);
  }
  async function library() {
    try {
      const d = await lab('GET', 'character');
      openSide('lib', '📚 Characters', b => {
        const top = el('div', 'acts'); top.append(btn('btn pri', '🧍 New character', null, newCharacter), btn('btn', '👥 Batch', null, batchPicker), btn('btn', '👗 Wardrobe', null, () => dressPicker()));
        b.appendChild(top);
        if (!(d.characters || []).length) { b.appendChild(el('div', 'note', 'No characters yet — make one, or ⭐ a picture in Guided.')); return; }
        const g = el('div', 'thumbs lib');
        d.characters.forEach(c => { const t = btn('', null, 'Open ' + c.name, () => character(c.id));
          if (c.anchor_path) { const i = el('img'); i.src = pic(c.anchor_path); i.alt = c.name; i.loading = 'lazy'; t.appendChild(i); }
          t.appendChild(el('span', 'cap', (c.status === 'draft' ? '📝 ' : '') + (c.privacy === 'local' ? '🏠 ' : c.privacy === 'private' ? '🔒 ' : '') + c.name)); g.appendChild(t); });
        b.appendChild(g);
      });
    } catch (e) { oops(e); }
  }
  /* 📝 2026-12-08 (Scott: "once a character is built, i should be able to save or adjust/change") */
  function stateStrip(id, c, d) {
    const draft = (c.status || 'saved') === 'draft', v = c.version || 1, s = el('div', 'strip' + (draft ? ' draft' : ''));
    s.appendChild(el('div', 'st', (draft ? '📝 Draft — not in the library yet' : '✅ Saved in the library') + ` · v${v}`));
    const set = async (action, extra) => { try { await lab('POST', 'state', { id, action, ...(extra || {}) }); } catch (e) { oops(e); return false; } return true; };
    const a = el('div', 'acts');
    if (draft) a.appendChild(btn('btn pri', '✅ Save to library', 'Add this character to the shared library', async () => { if (await set('save')) character(id); }));
    a.appendChild(btn('btn', '🔁 Remake with changes', 'Same character, new pictures — this look is kept as a version', () =>
      newCharacter({ ...c, body_notes: (d && d.body_notes) || c.body_notes || '' })));
    if (!draft) a.appendChild(el('a', 'btn', '🎬 Work with character')).href = '/charproj?new=' + encodeURIComponent(id);   /* M2 2026-12-08 */
    if (draft) { let armed = 0; const del = btn('btn', '🗑 Discard', 'Throw this draft away', async () => {
        if (!armed) { armed = setTimeout(() => { armed = 0; del.textContent = '🗑 Discard'; }, 4000); del.textContent = '🗑 Tap again to discard'; return; }
        clearTimeout(armed); if (await set('discard')) { closeSide(); library(); } }); a.appendChild(del); }
    s.appendChild(a);
    const vs = c.versions || [];
    if (vs.length) { const det = el('details'); det.appendChild(el('summary', '', `🕘 Versions (${vs.length})`));
      const g = el('div', 'thumbs');
      vs.slice().reverse().forEach(x => { const box = el('div', 'layer');
        if (x.anchor_path) { const i = el('img'); i.src = pic(x.anchor_path); i.alt = 'v' + x.v; i.loading = 'lazy'; box.appendChild(i); }
        box.appendChild(btn('btn', `↩ Use v${x.v}`, `Bring v${x.v} back (the current look is kept too)`, async () => { if (await set('restore', { version: x.v })) character(id); }));
        g.appendChild(box); });
      det.appendChild(g); s.appendChild(det); }
    return s;
  }
  const LAYW = { body: '🧍 Body', wardrobe: '👗 Wardrobe', anatomy: '🩺 Anatomy (medical)', renders: '🖼 Renders' };
  async function character(id) {
    try {
      const d = await lab('GET', 'character?id=' + encodeURIComponent(id)), c = d.card || {};
      openSide('ch' + id, '🎭 ' + (c.name || id), b => {
        b.appendChild(stateStrip(id, c, d));                         /* 📝 / ✅ · v<n> — first thing he sees */
        if (c.anchor_path) { const i = el('img'); i.src = pic(c.anchor_path); i.alt = c.name; i.className = 'anchor'; b.appendChild(i); }
        b.appendChild(el('div', 'note', c.brief || ''));
        const ps = el('select'); ps.setAttribute('aria-label', 'This character’s privacy');
        Object.entries(PRIVW).forEach(([v, t]) => ps.appendChild(new Option(t, v))); ps.value = d.privacy || '';
        ps.onchange = async () => { try { await lab('POST', 'privacy', { id, privacy: ps.value }); } catch (e) { oops(e); } };
        const w = el('label', 'pin'); w.append(el('span', '', '🔒 Privacy for this character'), ps); b.appendChild(w);
        const cut = el('input'); cut.type = 'text'; cut.placeholder = '🩺 Cutaway, e.g. right knee, side view'; cut.setAttribute('aria-label', 'Anatomy view to make'); cut.dataset.improve = 'image';
        /* medical first, no clothing step (Scott 2026-12-05); 👗 is only for clothing modeling */
        const a = el('div', 'acts'); a.append(
          btn('btn pri', '🧍 Body views (4)', 'Front, left, back, right — no clothing — saved to 🧍 Body', () =>
            runAction({ tool: 'body_views', args: { id }, label: '🧍 ' + c.name + ': 4 body views' })),
          btn('btn', '🩺 Anatomy view', 'A medical cutaway — starts 🟡 until your sister checks it', () => {
            const what = cut.value.trim(); if (!what) { cut.focus(); return; }
            runAction({ tool: 'pose', args: { id, pose: what, anatomy: true }, label: '🩺 ' + c.name + ': ' + what });
          }),
          btn('btn', '👗 Dress (clothing modeling)', null, () => dressPicker(id)));
        b.append(a, cut);
        for (const [k, lbl] of Object.entries(LAYW)) {
          const xs = (d.layers || {})[k] || []; if (!xs.length) continue;
          b.appendChild(el('h3', '', `${lbl} · ${xs.length}`));
          const g = el('div', 'thumbs');
          xs.slice().reverse().forEach(e => {
            const box = el('div', 'layer'), i = el('img'); i.src = pic(e.abs); i.alt = (e.tags || []).join(', ') || k; i.loading = 'lazy'; box.appendChild(i);
            if (k === 'anatomy') box.appendChild(checkBits(id, e, () => character(id)));
            g.appendChild(box);
          });
          b.appendChild(g);
        }
      });
    } catch (e) { oops(e); }
  }
  function checkBits(id, e, again) {              /* 🩺 D8: usable only once checked by his sister */
    const st = (e.check || {}).state || 'unchecked', w = el('div', 'chk');
    w.appendChild(el('span', 'st', st === 'checked' ? '✅ ' + (e.check.by || '') : st === 'rejected' ? '❌ ' + (e.check.note || '') : '🟡 unchecked'));
    const note = el('input'); note.type = 'text'; note.placeholder = 'What’s wrong?'; note.setAttribute('aria-label', 'What is wrong with it');
    const go = async (verdict, by) => {
      if (verdict === 'no' && !note.value.trim()) { note.hidden = false; note.focus(); return; }
      try { await lab('POST', 'check', { id, file: e.file, verdict, by, note: note.value.trim() }); again(); } catch (x) { oops(x); }
    };
    if (st !== 'checked') w.append(btn('btn', '✅ Sister', 'She checked it', () => go('ok', 'sister')), btn('btn', '✅ For her', 'Your tap on her behalf', () => go('ok', 'scott')));
    note.hidden = true; w.append(btn('btn', '❌', 'Send back with a note', () => go('no', 'scott')), note);
    if (st === 'rejected' && e.note) w.appendChild(btn('btn pri', '🔁 Remake', 'Make it again with her note', () =>
      runAction({ tool: 'pose', args: { id, pose: `${e.note}. Fix: ${e.check.note || ''}`, anatomy: true }, label: '🩺 Remake: ' + e.note })));
    return w;
  }
  async function bodyViewsPicker() {             /* 🩺 medical: pick a character → 4 views, no clothing step */
    try {
      const cs = await lab('GET', 'character');
      openSide('bodyviews', '🩺 Medical body views', b => {
        if (!(cs.characters || []).length) { b.appendChild(el('div', 'note', 'No characters yet.')); b.appendChild(btn('btn pri', '🧍 New character', null, newCharacter)); return; }
        b.appendChild(el('div', 'note', 'Front, left, back and right — no clothing. Saved to the character’s 🧍 Body layer. Cutaways come next from the character page.'));
        const sel = el('select'); sel.setAttribute('aria-label', 'Character');
        (cs.characters || []).forEach(c => sel.appendChild(new Option(c.name, c.id)));
        const w = el('label', 'pin'); w.append(el('span', '', '1. Character'), sel); b.appendChild(w);
        b.appendChild(btn('btn pri', '🧍 2. Make the 4 views', null, () =>
          runAction({ tool: 'body_views', args: { id: sel.value }, label: '🧍 ' + sel.options[sel.selectedIndex].text + ': 4 body views' })));
      });
    } catch (e) { oops(e); }
  }
  async function dressPicker(pre) {             /* 👗 clothing modeling: garments are their own assets (Scott 2026-12-05) */
    try {
      const [cs, wd] = await Promise.all([lab('GET', 'character'), lab('GET', 'wardrobe')]);
      openSide('dress', '👗 Wardrobe', async b => {
        const chars = cs.characters || [];
        if (!chars.length) { b.appendChild(el('div', 'note', 'No characters yet.')); b.appendChild(btn('btn pri', '🧍 New character', null, newCharacter)); return; }
        b.appendChild(el('div', 'note', 'For clothing modeling. Medical work skips this — use 🧍 Body views on the character.'));
        const sel = el('select'); sel.setAttribute('aria-label', 'Character');
        chars.forEach(c => sel.appendChild(new Option(c.name, c.id))); if (pre) sel.value = pre;
        const w = el('label', 'pin'); w.append(el('span', '', '1. Character'), sel); b.appendChild(w);
        const onlyW = el('label', 'tick'), only = el('input'); only.type = 'checkbox'; onlyW.append(only, el('span', '', '⭐ Only this character’s closet'));
        b.append(el('h3', '', '2. Clothes (tick any)'), onlyW);
        const box = el('div', 'items'), picked = new Set(); let closet = new Set();
        b.appendChild(box);
        const star = async (id, on) => {
          try { const r = await lab('POST', 'wardrobe', { op: 'closet', id: sel.value, [on ? 'add' : 'drop']: [id] });
                closet = new Set((r.closet || []).map(x => x.id)); draw(); } catch (e) { oops(e); } };
        function draw() {
          box.innerHTML = ''; const by = {};
          (wd.items || []).filter(x => !only.checked || closet.has(x.id)).forEach(x => { (by[x.kind] = by[x.kind] || []).push(x); });
          Object.keys(by).sort().forEach(k => { box.appendChild(el('div', 'kind', k));
            by[k].forEach(x => {
              const l = el('div', 'tick'), cb = el('input'); cb.type = 'checkbox'; cb.checked = picked.has(x.id); cb.setAttribute('aria-label', 'Wear ' + x.name);
              cb.onchange = () => { if (cb.checked) picked.add(x.id); else picked.delete(x.id); };
              let face;
              if (x.pic_abs) { face = el('img'); face.src = pic(x.pic_abs); face.alt = x.name; face.loading = 'lazy'; face.className = 'gthumb'; }
              else face = btn('btn', '👕', 'Make this garment’s own picture (no person)', () =>
                runAction({ tool: 'garment_make', args: { id: x.id }, label: '👕 Picture of ' + x.name }));
              const s = closet.has(x.id), st = btn('btn', s ? '⭐' : '☆', s ? 'Take out of this character’s closet' : 'Add to this character’s closet', () => star(x.id, !s));
              l.append(cb, face, el('span', '', x.name), el('span', 's', x.words), st); box.appendChild(l); }); });
          if (!box.children.length) box.appendChild(el('div', 'note', only.checked ? 'Nothing ⭐ for this character yet.' : 'The wardrobe is empty — add the first item below.'));
        }
        async function loadCloset() {
          try { const d = await lab('GET', 'character?id=' + encodeURIComponent(sel.value)); closet = new Set((d.card || {}).closet || []); } catch (e) { closet = new Set(); }
          draw();
        }
        sel.onchange = loadCloset; only.onchange = draw; await loadCloset();
        const mv = el('select'); mv.setAttribute('aria-label', 'Move ticked items to');
        chars.forEach(c => mv.appendChild(new Option('→ ' + c.name, c.id)));
        const mvRow = el('div', 'acts'); mvRow.append(mv, btn('btn', '⇄ Move ticked ⭐', 'Move the ticked items from this character’s closet to the other one', async () => {
          if (!picked.size || mv.value === sel.value) return oops(new Error('⇄ Tick items and pick another character.'));
          try { await lab('POST', 'wardrobe', { op: 'closet', id: mv.value, add: [...picked], from: sel.value, move: true }); await loadCloset(); } catch (e) { oops(e); } }));
        b.appendChild(mvRow);
        const add = el('details'); add.appendChild(el('summary', '', '＋ New clothing item'));
        const n = el('input'), wds = el('input'), k = el('select'); n.type = 'text'; wds.type = 'text';
        n.placeholder = 'Name (e.g. Teal scrubs)'; wds.placeholder = 'How it looks (e.g. teal hospital scrubs, short sleeves)'; wds.dataset.improve = 'image';
        n.setAttribute('aria-label', 'Item name'); wds.setAttribute('aria-label', 'How it looks'); k.setAttribute('aria-label', 'Kind');
        (wd.kinds || ['other']).forEach(x => k.appendChild(new Option(x, x)));
        const mk = el('label', 'tick'), mkc = el('input'); mkc.type = 'checkbox'; mkc.checked = true; mk.append(mkc, el('span', '', '👕 Also make its picture'));
        add.append(n, wds, k, mk, btn('btn', 'Add', null, async () => { if (!n.value.trim()) return;
          try { const r = await lab('POST', 'wardrobe', { name: n.value, words: wds.value || n.value, kind: k.value });
                await lab('POST', 'wardrobe', { op: 'closet', id: sel.value, add: [r.item.id] });
                if (mkc.checked) runAction({ tool: 'garment_make', args: { id: r.item.id }, label: '👕 Picture of ' + r.item.name });
                dressPicker(sel.value); } catch (e) { oops(e); } }));
        b.appendChild(add);
        const look = el('input'); look.type = 'text'; look.placeholder = '✏ Or say it (optional)'; look.setAttribute('aria-label', 'Extra outfit words'); look.dataset.improve = 'image';
        b.appendChild(look);
        b.appendChild(btn('btn pri', '🎨 3. Render', 'Make the picture — it saves to the character’s 👗 layer', () => {
          if (!picked.size && !look.value.trim()) return oops(new Error('👗 Dress is for clothing modeling — tick an item. For medical work use 🧍 Body views on the character.'));
          const nm = sel.options[sel.selectedIndex].text;
          runAction({ tool: 'character_dress', args: { id: sel.value, outfits: [...picked], look: look.value.trim() }, label: '👗 Dress ' + nm });
        }));
      });
    } catch (e) { oops(e); }
  }
  function batchPicker() {                       /* 👥 many varied characters, each with its 4 body views (Scott 2026-12-05) */
    openSide('batch', '👥 Batch of characters', b => {
      b.appendChild(el('div', 'note', 'Invented adults with varied heritage, height and healthy body types. Each gets 4 nude views (front, right, back, left). Stops at the spend cap; local models cost $0.'));
      const n = el('input'); n.type = 'number'; n.min = '1'; n.max = '12'; n.value = '6'; n.inputMode = 'numeric'; n.setAttribute('aria-label', 'How many (1–12)');
      const mix = el('select'); mix.setAttribute('aria-label', 'Who');
      [['women', 'All women'], ['mostly women', 'Mostly women (1 in 10 men)'], ['any', 'Any']].forEach(([v, t]) => mix.appendChild(new Option(t, v)));
      const cap = el('input'); cap.type = 'number'; cap.min = '0.5'; cap.step = '0.5'; cap.value = '3'; cap.setAttribute('aria-label', 'Spend cap in dollars');
      const notes = el('input'); notes.type = 'text'; notes.placeholder = 'Extra words for all (optional)'; notes.setAttribute('aria-label', 'Extra words'); notes.dataset.improve = 'character';
      [['How many (1–12)', n], ['Who', mix], ['💵 Spend cap $', cap]].forEach(([t, i]) => { const w = el('label', 'pin'); w.append(el('span', '', t), i); b.appendChild(w); });
      b.appendChild(notes);
      b.appendChild(btn('btn pri', '👥 Make them', null, () => {
        const c = Math.max(1, Math.min(12, parseInt(n.value, 10) || 1));
        runAction({ tool: 'cast_batch', args: { count: c, mix: mix.value, cap: parseFloat(cap.value) || 3, notes: notes.value.trim() }, label: '👥 Make ' + c + ' characters' });
      }));
    });
  }
  /* 🧍 New character — and 🔁 Remake with changes (same character, next version). 2026-12-08 (Scott): labeled options paired
     with a live "What will be made" card; ✨ improve on the looks; add-ons (tattoos, clothes, tan lines…) wait for a project. */
  const ADDON_RX = /tan[ -]?lines?|tattoo\w*|piercings?|pierced|earrings?|nose ring|jewel\w*|necklace|bracelet|anklet|underwear|\bbra\b|panties|lingerie|thong|bikini|swimsuit|clothing|clothes|outfit|wearing|dress(ed)?\b|shoes?|socks?|stockings?|\bhat\b|glasses|accessor\w*/i;
  function newCharacter(old) {
    const re = old && old.id ? old : null;
    openSide('newchar', re ? '🔁 Remake ' + re.name : '🧍 New character', b => {
      b.appendChild(el('div', 'note', re
        ? `Same character, new pictures. The current look is kept as v${re.version || 1} (↩ you can go back to it); this becomes v${(re.version || 1) + 1}. Projects keep the version they use.`
        : 'Invented adults only. The front view is made first (it becomes the anchor), then right, back and left from it — 4 nude views on a grey background. It starts as a 📝 draft: ✅ Save adds it to the library.'));
      const f = {};
      const who = el('select'); who.setAttribute('aria-label', 'Woman or man');      /* live 12-05: a brief without it was left to the model */
      [['woman', 'Woman'], ['man', 'Man'], ['', 'Say it in the looks']].forEach(([v, t]) => who.appendChild(new Option(t, v)));
      const field = (k, label, ph) => { const w = el('label', 'fld'), i = el('input'); i.type = k === 'age' ? 'number' : 'text';
        if (k === 'age') { i.min = '18'; i.inputMode = 'numeric'; }
        i.placeholder = ph; i.setAttribute('aria-label', label); f[k] = i; w.append(el('span', 'lb', label), i); b.appendChild(w); return w; };
      if (!re) { field('name', '① Name', 'e.g. Ashley'); field('age', '② Age (18+)', 'e.g. 24'); }
      const ww = el('label', 'fld'); ww.append(el('span', 'lb', re ? '① Woman or man' : '③ Woman or man'), who); b.appendChild(ww);
      field('brief', re ? '② Looks — change what you want' : '④ Looks (hair, face, build, skin, height)', 'e.g. very short, long black hair, elfin face');
      field('body_notes', re ? '③ Body notes (optional)' : '⑤ Body notes (optional — scars, birthmarks)', 'e.g. scar on left knee');
      f.brief.dataset.improve = 'character'; f.body_notes.dataset.improve = 'character';
      if (re) { const br = String(re.brief || '').replace(/^[^:]{1,40}:\s*/, '');
        const g = (br.match(/^(woman|man)\b,?\s*/i) || [])[1]; if (g) who.value = g.toLowerCase();
        f.brief.value = br.replace(/^(woman|man)\b,?\s*/i, ''); f.body_notes.value = re.body_notes || ''; }
      const vw = el('label', 'tick'), vc = el('input'); vc.type = 'checkbox'; vc.checked = true; vw.append(vc, el('span', '', '🧍 Make all 4 nude views (untick: front only)')); b.appendChild(vw);
      /* 👁 the live card — every choice above, as it will be used */
      const live = el('div', 'live'); live.setAttribute('aria-live', 'polite'); b.appendChild(live);
      const row = (k, v, cls) => { const r = el('div', 'row' + (cls ? ' ' + cls : '')); r.append(el('span', 'k', k), el('span', 'v', v)); live.appendChild(r); };
      const draw = () => { live.innerHTML = ''; live.appendChild(el('b', '', '👁 What will be made'));
        const name = re ? re.name : (f.name.value.trim() || '—'), age = re ? re.age : parseInt(f.age.value, 10);
        row('🧍 Who', `${name} · ${age ? age : '—'} · ${who.value ? (who.value === 'woman' ? 'Woman' : 'Man') : 'from the looks'}`);
        if (!re && f.age.value && !(age >= 18)) row('🔞', 'Age must be 18 or over', 'warn');
        const parts = [f.brief.value, f.body_notes.value].join(', ').split(/[,;.]\s*/).map(x => x.trim()).filter(Boolean);
        const later = parts.filter(x => ADDON_RX.test(x)), keep = parts.filter(x => !ADDON_RX.test(x));
        row('📝 Looks', keep.join(', ') || '—');
        if (later.length) row('⏸ Later', later.join(' · ') + ' — left out now, add in a make or project', 'warn');
        row('🖼 Pictures', vc.checked ? '4 views: front → right, back, left · grey background' : 'Front view only · grey background');
        row('📂 Saves as', re ? `v${(re.version || 1) + 1} of ${re.name} (v${re.version || 1} kept)` : '📝 Draft — ✅ Save adds it to the library'); };
      [who, vc, ...Object.values(f)].forEach(x => { x.addEventListener('input', draw); x.addEventListener('change', draw); }); draw();
      b.appendChild(btn('btn pri', re ? '🔁 Remake the views' : '🎨 Make the 4 nude views', null, () => {
        const brief = [who.value, f.brief.value.trim()].filter(Boolean).join(', ');
        if (re) return runAction({ tool: 'character_make', args: { remake_of: re.id, brief, body_notes: f.body_notes.value.trim(), views: vc.checked }, label: '🔁 Remake ' + re.name });
        const age = parseInt(f.age.value, 10);
        if (!f.name.value.trim() || !(age >= 18)) return oops(new Error('🔞 A name and an age of 18 or over.'));
        runAction({ tool: 'character_make', args: { name: f.name.value.trim(), age, brief, body_notes: f.body_notes.value.trim(), views: vc.checked }, label: '🧍 Make ' + f.name.value.trim() });
      }));
      (re ? f.brief : f.name).focus();
    });
  }


  /* 📱 2026-12-08 Argus: the soft keyboard doesn't shrink a fixed panel, so the New character form's 🎨 button sat behind it
     and #sidebody had nothing to scroll. Fit the side panel to the visible part of the screen while the keyboard is up. */
  if (window.visualViewport) {
    const fitSide = () => { const s = $('side'); if (!s) return; const v = visualViewport, kb = innerHeight - (v.offsetTop + v.height);
      if (kb > 80) { s.style.top = Math.max(v.offsetTop, 0) + 'px'; s.style.bottom = Math.round(kb) + 'px'; }
      else { s.style.top = ''; s.style.bottom = ''; } };
    visualViewport.addEventListener('resize', fitSide); visualViewport.addEventListener('scroll', fitSide);
    document.addEventListener('focusin', e => { if (e.target.closest && e.target.closest('#sidebody')) setTimeout(() => e.target.scrollIntoView({ block: 'nearest' }), 300); });
  }

  if (window.ResizeObserver) new ResizeObserver(() => { fitFooter(); jumpShow(); }).observe(document.querySelector('footer'));
  fitFooter();
  addEventListener('scroll', jumpShow, { passive: true });
  $('jump').onclick = () => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'smooth' });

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

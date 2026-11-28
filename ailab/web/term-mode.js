/* ⌨️ Terminal Everywhere (2026-11-28) — a drop-in for any Hermes chat or studio that can promote code.
 *
 * Scott: "make all of my chats that help me build also become terminal entry locations — a toggle from regular text to
 * terminal text and the option to view terminal input and results." Picks: A1 shared `phone` tmux session (window `chat`),
 * B1 the chat AI sees what the terminal prints, C1 Guided / Improve / Iris web first.
 *
 * Copies: ~/ailab/ailab/web/term-mode.js (served at /term-mode.js) · ~/hermes/companion-app/www/term-mode.js
 *         (+ the APK assets copy on the next Iris rebuild). Edit one, copy all.
 *
 * HermesTerm.mount({
 *   base:    '/api/guided/term/'  (or Iris: base() + '/iris/chat/term/'),   headers: () => ({...}),
 *   box, send, row,               the page's textarea, its send button, and the row they sit in
 *   stripAt: element              optional — put the key bar / results inside this (pinned composers)
 *   chatId:  () => id | '',       an engine chat (Guided): results are saved into the chat on Hermes — the AI reads them
 *   source:  'guided' | 'improve' | 'iris' | '<studio>',
 *   ask:     text => void,        🩺 sends a question to the page's AI (optional)
 *   onDone:  rec => void,         e.g. refresh the chat (optional)
 *   key:     localStorage key for the mode
 * })  → { on(), off(), isOn(), takePending() }
 * Pages without an engine chat call takePending() when they send a normal message and put it in front of the text —
 * that is how the AI there sees the terminal (decision B1).
 * HermesTerm.bubble(m) → a mono bubble element for a saved `term` chat message. */
(function () {
  if (window.HermesTerm) return;
  var CSS = '' +
    '.ht-tog{min-width:48px;min-height:48px;font-size:20px;border-radius:12px;border:1px solid var(--line,#3a4656);background:var(--card,#16212e);color:inherit;cursor:pointer}' +
    '.ht-tog[aria-pressed="true"]{background:#2f4a3a;border-color:#7fb08f;color:#e8f3ea}' +
    '.ht-mono{font-family:ui-monospace,"DejaVu Sans Mono",Menlo,monospace!important;background:#0f1a26!important;color:#e8dfc8!important;border-color:#7fb08f!important}' +
    '.ht-strip{display:flex;flex-direction:column;gap:6px;margin:6px 0;flex-basis:100%;width:100%}' +
    '.ht-keys{display:flex;gap:6px;flex-wrap:wrap}' +
    '.ht-keys button,.ht-act{flex:0 0 auto;min-width:48px;min-height:44px;font-size:16px;border-radius:10px;border:1px solid #3a4656;background:#1b2836;color:#e8dfc8;cursor:pointer;padding:0 10px}.ht-boxon{min-width:0!important;flex:1 1 auto!important;width:auto!important;font-size:17px!important}.ht-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.ht-chip{min-height:44px;max-width:100%;border-radius:10px;border:1px solid #7fb08f;background:#16261d;color:#dcefe0;padding:6px 10px;font:15px/1.3 ui-monospace,"DejaVu Sans Mono",Menlo,monospace;text-align:left;cursor:pointer;word-break:break-all}' +
    '.ht-run,.ht-b{background:#0f1a26;color:#e8dfc8;border:1px solid #3a4656;border-radius:12px;padding:8px 10px;font-size:15px}' +
    '.ht-run pre,.ht-b pre,.ht-log pre{margin:6px 0 0;white-space:pre-wrap;word-break:break-word;max-height:40vh;overflow:auto;font:15px/1.4 ui-monospace,"DejaVu Sans Mono",Menlo,monospace;color:#e8dfc8}' +
    '.ht-cmd{font:600 15px/1.4 ui-monospace,"DejaVu Sans Mono",Menlo,monospace;color:#d9c27a;word-break:break-all}' +
    '.ht-ok{color:#9fd3a8}.ht-bad{color:#e6a0a0}.ht-wait{color:#d9c27a}' +
    '.ht-warn{background:#3a2f1c;border:1px solid #b08d4a;color:#f1e3c2;border-radius:12px;padding:8px 10px;font-size:16px}' +
    '.ht-log{background:#0f1a26;color:#e8dfc8;border:1px solid #3a4656;border-radius:12px;padding:6px 10px;max-height:55vh;overflow:auto}' +
    '.ht-log summary{min-height:44px;display:flex;align-items:center;gap:8px;cursor:pointer;font-size:15px}' +
    '.ht-row{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}' +
    '.ht-toast{position:fixed;left:50%;top:84px;transform:translate(-50%,-30px);opacity:0;transition:all .2s;background:#2f4a3a;color:#e8f3ea;border:1px solid #7fb08f;border-radius:12px;padding:10px 16px;font-size:17px;z-index:9999;pointer-events:none}' +
    '.ht-toast.on{opacity:1;transform:translate(-50%,0)}' +
    '.ht-flash{outline:2px solid #7fb08f!important;outline-offset:2px}' +
    '.ht-copyable{cursor:copy}' +
    '.ht-chipw{display:flex;gap:6px;max-width:100%;align-items:stretch}.ht-chipw .ht-chip{flex:1 1 auto}' +
    '.ht-go{flex:0 0 auto;min-width:48px;min-height:44px;border-radius:10px;border:1px solid #c9a646;background:#c9a646;color:#14202c;font-size:18px;cursor:pointer}' +
    '.ht-all{min-height:44px;border-radius:10px;border:1px solid #c9a646;background:transparent;color:#e8dfc8;padding:0 12px;font-size:16px;cursor:pointer}' +
    '.ht-mini{display:flex;align-items:center;gap:8px;flex-wrap:wrap;min-height:44px;font-size:15px}';

  function css() { if (document.getElementById('htCss')) return; var s = document.createElement('style'); s.id = 'htCss'; s.textContent = CSS; document.head.appendChild(s); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function badge(m) {
    if (m.status === 'running') return el('span', 'ht-wait', '⏳ running ' + (m.secs || 0) + 's');
    if (m.status === 'left') return el('span', 'ht-wait', '… still in the chat tab');
    return m.rc === 0 ? el('span', 'ht-ok', '✅ ok · ' + (m.secs || 0) + 's') : el('span', 'ht-bad', '❌ exit ' + m.rc + ' · ' + (m.secs || 0) + 's');
  }
  function aiText(m) {
    var out = (m.out || '').slice(-3000), st = m.rc == null ? 'still running when this was taken' : 'exit code ' + m.rc;
    return '⌨️ I ran this in my terminal on gandalf: `' + m.cmd + '` → ' + st + '.\n```\n' + (out || '(no output)') + '\n```';
  }
  function rawCopy(t) {
    try { if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(t); return true; } } catch (e) {}
    try { var ta = document.createElement('textarea'); ta.value = t; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
      document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, t.length); var ok = document.execCommand('copy'); ta.remove(); return ok; } catch (e) { return false; }
  }
  var toastT = 0;
  function toast(msg) {
    css(); var t = document.getElementById('htToast');
    if (!t) { t = el('div'); t.id = 'htToast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.textContent = msg; t.className = 'ht-toast on'; clearTimeout(toastT); toastT = setTimeout(function () { t.className = 'ht-toast'; }, 1600);
  }
  function copyText(t, what) { toast(rawCopy(t) ? '📋 Copied' + (what ? ' — ' + what : '') : '⚠ Couldn\'t copy — long-press to select'); }
  function copy(t, b) { copyText(t); if (b) { b.textContent = '✅ Copied'; setTimeout(function () { b.textContent = '📋 Copy'; }, 1500); } }
  /* 📋 tap a code / output box = copy it (Scott 2026-11-28). Skips links, buttons and a text selection in progress. */
  function autoCopy(sel) {
    css();
    document.addEventListener('click', function (e) {
      var box = e.target.closest && e.target.closest(sel);
      if (!box || e.target.closest('a,button,input,textarea,select,summary')) return;
      var s = window.getSelection && String(window.getSelection()); if (s && s.length > 1) return;
      box.classList.add('ht-flash'); setTimeout(function () { box.classList.remove('ht-flash'); }, 450);
      copyText(box.innerText.replace(/\s+$/, ''));
    });
  }

  function bubble(m, ask) {
    css();
    var d = el('div', 'ht-b');
    var top = el('div', 'ht-row'); top.style.marginTop = '0'; top.style.alignItems = 'center';
    top.appendChild(el('span', 'ht-cmd', '$ ' + (m.cmd || m.content || ''))); top.appendChild(badge(m)); d.appendChild(top);
    var pre = el('pre', 'ht-copyable'); pre.textContent = m.out || '(no output)'; pre.title = 'Tap to copy';
    pre.onclick = function () { if (!String(window.getSelection())) copyText(m.out || ''); }; d.appendChild(pre);
    var row = el('div', 'ht-row');
    var cp = el('button', 'ht-act', '📋 Copy'); cp.type = 'button'; cp.onclick = function () { copy('$ ' + m.cmd + '\n' + (m.out || ''), cp); }; row.appendChild(cp);
    if (ask && m.rc && m.status === 'done') {
      var a = el('button', 'ht-act', '🩺 Ask about this'); a.type = 'button';
      a.onclick = function () { ask('That command failed (exit ' + m.rc + '). What went wrong, and what is the fix?'); }; row.appendChild(a);
    } else if (ask && m.status === 'done' && m.rid) {
      var nx = el('button', 'ht-act', '💬 Next step?'); nx.type = 'button';
      nx.onclick = function () { ask('That ran (output above). What is the next step?'); }; row.appendChild(nx);
    }
    d.appendChild(row);
    return d;
  }

  function mount(o) {
    css();
    var key = o.key || ('hermes.term.' + (o.source || 'chat')), on = false, pending = [], live = null, armed = '';
    try { on = localStorage.getItem(key) === '1'; } catch (e) {}
    var place = o.box.getAttribute('placeholder') || '', sendText = o.send.textContent;
    o.send.setAttribute('data-ht-al', o.send.getAttribute('aria-label') || 'Send');
    var hdr = function () { var h = (o.headers && o.headers()) || {}; h['Content-Type'] = 'application/json'; return h; };

    async function call(method, path, body) {
      var r = await fetch(o.base + path, method === 'GET' ? { headers: hdr() } : { method: 'POST', headers: hdr(), body: JSON.stringify(body || {}) });
      var d = {}; try { d = await r.json(); } catch (e) {}
      if (r.status === 428 || d.needs_confirm) return d;
      if (!r.ok || d.ok === false) throw new Error(d.error || ('HTTP ' + r.status));
      return d;
    }

    var tog = el('button', 'ht-tog', '⌨️'); tog.type = 'button';
    tog.title = 'Terminal mode — Send runs the box as a command on gandalf (tmux phone · chat tab)'; tog.setAttribute('aria-label', 'Terminal mode');
    if (o.box.parentNode === o.row) o.row.insertBefore(tog, o.box); else o.row.insertBefore(tog, o.row.firstChild);
    var strip = el('div', 'ht-strip'); strip.hidden = true;
    var keys = el('div', 'ht-keys');
    [['Esc', 'esc'], ['Tab', 'tab'], ['✋ ^C', 'ctrl-c'], ['↑', 'up'], ['↓', 'down'], ['y', 'y'], ['n', 'n'], ['q', 'q'], ['^D', 'ctrl-d']].forEach(function (k) {
      var b = el('button', '', k[0]); b.type = 'button';
      b.onclick = function () { call('POST', 'keys', { key: k[1] }).then(function () { if (live) poll(); }).catch(say); };
      keys.appendChild(b);
    });
    var lineBtn = el('button', '', '⏎ Answer'); lineBtn.type = 'button'; lineBtn.title = 'Send the box as a reply to a prompt (y/n, a password…) without starting a new command';
    lineBtn.onclick = function () { var t = o.box.value; if (!t) return; call('POST', 'keys', { text: t }).then(function () { o.box.value = ''; if (live) poll(); }).catch(say); };
    keys.appendChild(lineBtn);
    var logBtn = el('button', '', '📜 Log'); logBtn.type = 'button'; logBtn.onclick = function () { toggleLog(); }; keys.appendChild(logBtn);
    var eyeBtn = el('button', '', '👀 Screen'); eyeBtn.type = 'button'; eyeBtn.title = 'What the chat tab shows right now'; eyeBtn.onclick = function () { showScreen(); }; keys.appendChild(eyeBtn);
    var msg = el('div', 'ht-warn'); msg.hidden = true;
    var runBox = el('div'); var logBox = el('div', 'ht-log'); logBox.hidden = true;
    strip.append(keys, msg, runBox, logBox);
    if (o.stripAt) o.stripAt.appendChild(strip); else o.row.parentNode.insertBefore(strip, o.row.nextSibling);

    function say(e, actions) {
      msg.hidden = false; msg.innerHTML = ''; msg.appendChild(document.createTextNode(e.message || e));
      if (actions) { var r = el('div', 'ht-row'); actions.forEach(function (a) { r.appendChild(a); }); msg.appendChild(r); }
    }
    function hush() { msg.hidden = true; armed = ''; }
    function hideList() {
      var l = typeof o.hide === 'function' ? o.hide() : o.hide;
      if (!l) l = Array.prototype.filter.call(o.row.children, function (c) { return c !== tog && c !== o.box && c !== o.send && c !== strip; });
      return l.filter(Boolean);
    }
    function paint() {
      tog.setAttribute('aria-pressed', on ? 'true' : 'false'); strip.hidden = !on;
      o.box.classList.toggle('ht-mono', on); o.box.classList.toggle('ht-boxon', on);
      hideList().forEach(function (c) {          /* ⌨️ mode = ⌨️ + box + ▶ only; everything else steps aside, then comes back */
        if (on) { if (c.dataset.htHid == null) { c.dataset.htHid = c.style.display || ''; c.style.display = 'none'; } }
        else if (c.dataset.htHid != null) { c.style.display = c.dataset.htHid; delete c.dataset.htHid; }
      });
      o.box.setAttribute('placeholder', on ? '$ command for gandalf' : place);
      o.send.textContent = on ? '▶' : sendText; o.send.setAttribute('aria-label', on ? 'Run command' : (o.send.getAttribute('data-ht-al') || 'Send'));
      o.box.setAttribute('autocapitalize', on ? 'off' : 'sentences'); o.box.setAttribute('autocorrect', on ? 'off' : 'on'); o.box.spellcheck = !on;
    }
    tog.onclick = function () { on = !on; try { localStorage.setItem(key, on ? '1' : '0'); } catch (e) {} hush(); paint(); o.box.focus(); };

    function showRun(m) {
      runBox.innerHTML = ''; if (!m) return;
      if (o.chatId && o.chatId() && m.status === 'done' && m.rid) {        /* saved in the chat ↑ — one line here */
        var line = el('div', 'ht-run ht-mini'); line.appendChild(el('span', 'ht-cmd', '$ ' + m.cmd)); line.appendChild(badge(m));
        line.appendChild(el('span', '', '· output in the chat ↑')); runBox.appendChild(line); return;
      }
      runBox.appendChild(bubble(m, o.ask));
    }
    function poll() {}                                           /* waitDone() polls now; the keys keep calling this */
    function done(m) {
      live = null;
      if (!(o.chatId && o.chatId())) pending.push(m);   /* engine chats keep it on Hermes; other pages hand it over on next send */
      if (o.onDone) try { o.onDone(m); } catch (e) {}
    }
    function waitDone(rid) {
      return new Promise(function (res) {
        (function tick() {
          call('GET', 'peek?rid=' + encodeURIComponent(rid)).then(function (m) {
            showRun(m); if (m.status === 'running') setTimeout(tick, 1000); else res(m);
          }).catch(function (e) { say(e); res(null); });
        })();
      });
    }
    /* Runs one command and resolves with the finished record (null = stopped: an error, or a risky one waiting for ⚠️). */
    async function runCmd(cmd, confirm) {
      cmd = String(cmd || '').trim(); if (!cmd) return null;
      if (live) { say(new Error('Still running: ' + live.cmd + ' — wait, or tap ✋ ^C.')); return null; }
      if (!on) { on = true; try { localStorage.setItem(key, '1'); } catch (e) {} paint(); }
      o.send.disabled = true;
      try {
        var d = await call('POST', 'run', { cmd: cmd, id: (o.chatId && o.chatId()) || '', source: o.source || 'chat', confirm: !!confirm });
        if (d.needs_confirm) {
          armed = cmd;
          var go = el('button', 'ht-act', '⚠️ Run it anyway'); go.type = 'button'; go.onclick = function () { hush(); if (o.box.value.trim() === cmd) o.box.value = ''; runCmd(cmd, true).then(function (m) { if (m && pendingQueue) pendingQueue(m); }); };
          var no = el('button', 'ht-act', '✕ Cancel'); no.type = 'button'; no.onclick = function () { hush(); pendingQueue = null; };
          say(new Error(d.error), [go, no]); return null;
        }
        hush(); showRun(d);
        var m = d;
        if (d.status === 'running') { live = d; o.send.disabled = false; m = await waitDone(d.rid); }
        if (m) done(m); else live = null;
        return m;
      } catch (e) { say(e); live = null; return null; } finally { o.send.disabled = false; }
    }
    var pendingQueue = null;
    async function runAll(cmds, btn) {
      for (var i = 0; i < cmds.length; i++) {
        if (btn) btn.textContent = '⏳ ' + (i + 1) + '/' + cmds.length;
        var m = await new Promise(function (res) {
          pendingQueue = res;                                    /* a ⚠️ second tap continues the queue */
          runCmd(cmds[i]).then(function (r) { if (r) { pendingQueue = null; res(r); } });
        });
        if (!m || m.rc !== 0) {
          var why = m ? '⛔ Run all stopped at ' + (i + 1) + '/' + cmds.length + ': ' + cmds[i].split('\n')[0] + ' (exit ' + m.rc + ')' : '⛔ Run all stopped';
          if (btn) btn.textContent = why; say(new Error(why + (m && m.rc ? ' — the rest did not run.' : ''))); return;
        }
      }
      if (btn) btn.textContent = '✅ all ' + cmds.length + ' ran'; toast('✅ All ' + cmds.length + ' commands ran');
    }
    async function run(confirm) {
      var cmd = (o.box.value || '').trim(); if (!cmd) return;
      o.box.value = ''; o.box.dispatchEvent(new Event('input'));
      var m = await runCmd(cmd, confirm);
      if (!m && armed === cmd) o.box.value = cmd;              /* kept while it waits for ⚠️ */
    }
    async function toggleLog() {
      if (!logBox.hidden) { logBox.hidden = true; return; }
      try {
        var id = (o.chatId && o.chatId()) || '', d = await call('GET', 'log?limit=40' + (id ? '&id=' + encodeURIComponent(id) : ''));
        logBox.innerHTML = '';
        logBox.appendChild(el('div', 'ht-wait', '📜 ' + (id ? 'This chat' : 'Every chat and studio') + ' — newest first'));
        if (!d.rows.length) logBox.appendChild(el('div', '', 'Nothing run yet.'));
        d.rows.forEach(function (m) {
          var det = el('details'), sum = el('summary');
          sum.appendChild(el('span', 'ht-cmd', '$ ' + m.cmd)); sum.appendChild(badge(m));
          sum.appendChild(el('span', '', ' · ' + (m.source || '') + ' · ' + new Date(m.ts * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })));
          var pre = el('pre'); pre.textContent = m.out || '(no output)'; det.append(sum, pre); logBox.appendChild(det);
        });
        logBox.hidden = false;
      } catch (e) { say(e); }
    }
    async function showScreen() {
      try {
        var d = await call('GET', 'screen?lines=80');
        showRun({ cmd: '👀 chat tab now' + (d.running ? ' · running ' + d.now : ''), out: d.text, status: 'done', rc: 0, secs: 0 });
      } catch (e) { say(e); }
    }
    /* Send / Enter: in ⌨️ mode they run the command instead of reaching the page's own handlers (capture phase). */
    document.addEventListener('click', function (e) {
      if (on && (e.target === o.send || o.send.contains(e.target))) { e.preventDefault(); e.stopPropagation(); run(false); }
    }, true);
    document.addEventListener('keydown', function (e) {
      if (on && e.target === o.box && e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); e.stopPropagation(); run(false); }
    }, true);
    paint();
    function load(cmd) {
      copyText(cmd, 'in the box, tap ▶');
      if (!on) tog.click();
      o.box.value = cmd; o.box.dispatchEvent(new Event('input')); hush();
      try { o.box.focus(); o.box.setSelectionRange(cmd.length, cmd.length); } catch (e) {}
      o.box.scrollIntoView({ block: 'nearest' });
    }
    return {
      load: load, run: runCmd, runAll: runAll,
      on: function () { if (!on) tog.click(); }, off: function () { if (on) tog.click(); }, isOn: function () { return on; },
      takePending: function () { var t = pending.map(aiText).join('\n\n'); pending = []; return t; }
    };
  }
  var CMDW = /^(sudo\s+)?(git|ls|cd|mkdir|cat|less|python3?|pip3?|uv|npm|npx|node|systemctl|journalctl|bash|sh|tmux|ollama|curl|wget|grep|rg|find|tail|head|cp|mv|chmod|touch|docker|make|pytest|ra|echo|df|du|free|nvidia-smi|ps|tree|which|code|nano|sed|awk|wc|tar|unzip|ssh|scp|rsync|apt|flatpak|adb|gradle|\.\/|~\/)\b/;
  function commands(text) {
    var out = [], seen = {}, t = String(text || '');
    function add(c) { c = c.replace(/^\s*\$\s+/, '').trim(); if (!c || c.length > 300 || c[0] === '#' || seen[c]) return; seen[c] = 1; out.push(c); }
    function addBlock(c) { c = c.split('\n').map(function (l) { return l.replace(/^\s*\$\s+/, ''); }).join('\n').trim();
      if (!c || c.length > 8000 || seen[c]) return; seen[c] = 1; out.push(c); }
    t.replace(/```([a-z]*)\n([\s\S]*?)```/gi, function (_, lang, body) {
      if (lang && !/^(bash|sh|shell|console|zsh|terminal)$/i.test(lang)) return '';
      var b = body.replace(/\s+$/, '');
      if (/<<-?\s*['"]?\w+|\\\n|^\s*(for|while|if|case)\b/m.test(b)) { if (lang || CMDW.test(b.replace(/^\s*\$\s+/, ''))) addBlock(b); return ''; }
      b.split('\n').forEach(function (l) { if (lang || CMDW.test(l.replace(/^\s*\$\s+/, ''))) add(l); }); return ''; });
    t.replace(/(^|[^`])`([^`\n]{2,300})`(?!`)/g, function (_, a, c) { if (CMDW.test(c.trim())) add(c); return ''; });
    return out.slice(0, 8);
  }
  function chips(text, inst) {
    var cs = commands(text); if (!cs.length || !inst) return null;
    css(); var d = el('div', 'ht-chips');
    cs.forEach(function (c) {
      var w = el('div', 'ht-chipw');
      var b = el('button', 'ht-chip', '⌨️ ' + (c.indexOf('\n') > -1 ? c.split('\n')[0] + '  … +' + (c.split('\n').length - 1) + ' lines' : c));
      b.type = 'button'; b.title = 'Tap: copy it and put it in the box'; b.onclick = function () { inst.load(c); };
      var g = el('button', 'ht-go', '▶'); g.type = 'button'; g.title = 'Run it now on gandalf'; g.setAttribute('aria-label', 'Run ' + c.slice(0, 60));
      g.onclick = function () { inst.run(c); };
      w.append(b, g); d.appendChild(w);
    });
    if (cs.length > 1) {
      var all = el('button', 'ht-all', '▶▶ Run all ' + cs.length + ' in order (stops on an error)'); all.type = 'button';
      all.onclick = function () { inst.runAll(cs, all); }; d.appendChild(all);
    }
    return d;
  }
  window.HermesTerm = { mount: mount, bubble: bubble, aiText: aiText, commands: commands, chips: chips, autoCopy: autoCopy, copy: copyText };
})();

/* ⌨️ Terminal Everywhere (2026-11-28) — a drop-in for any Hermes chat or studio that can promote code.
 *
 * Scott: "make all of my chats that help me build also become terminal entry locations — a toggle from regular text to
 * terminal text and the option to view terminal input and results." Picks: A1 shared `phone` tmux session (window `chat`),
 * B1 the chat AI sees what the terminal prints, C1 Guided / Improve / Iris web first.
 *
 * Copies: ~/ailab/ailab/web/term-mode.js (served at /term-mode.js) · ~/hermes/companion-app/www/term-mode.js
 *         · ~/hermes/dist/hermes-local/hermes_local/web/term-mode.js (studio ⌨️ dock, T3)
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
 * HermesTerm.bubble(m, ask, inst) → a mono bubble for a saved `term` chat message (inst = the mount → 🔧 fix chips run).
 * v5 (F1–F6): one-row key bar (⋯ swaps the rest), wrapped code, one-line ok/no-output results, reload resumes a running
 * command, 🔧 read-only fix chips on a failure, ⚠ chips whose paths don't exist on gandalf.
 * v8 (2026-11-28 screenshots): box takes the row (▶ never wraps) · a sentence typed in ⌨️ mode asks "run or ask?" ·
 * exit 127 offers 💬 Send to <AI> instead · a finished result folds to one line (tap to open; typing folds it).
 * v11 (2026-11-28 aider screenshot) — TYPE INTO WHAT'S RUNNING: while a command runs (aider, a y/n prompt, python…),
 * ▶ / Enter send the box to it as typed input instead of refusing; an empty box sends a bare Enter (takes the [default]).
 * The box and ▶ say so. A program started some other way (by hand in the tab) is caught too: the server answers `busy`
 * instead of typing a shell command into it, and the box switches to input mode until that program exits.
 * v12 (2026-11-28 `sh` screenshot) — NOTHING RUNS FOREVER: chips and Run all are watched — waiting for typing, or
 * 90 s with no new output → ^C (then ^D for a shell that ignores ^C), marked ⏱; in-order stops, keep-going moves on.
 * No chips for a bare program (`sh`, `python3`, `aider`…), a stdin reader with no file (`wc -l`), or a flag missing
 * its value (`git switch -c`). An open tab running older code than the server says 🔄 reload instead of running.
 * v16 (2026-11-30 1040 s hang): a here-doc whose end word never sits on its own line (`cat > f <<'E' … E wc -l f` flattened
 * to one line) is refused before it runs — it would wait forever. A typed run quiet 90 s says so on its badge + how to stop.
 * v17 (2026-11-30, same job at 1596 s): the SERVER now refuses those here-docs and ^Cs a shell left waiting for more
 * lines after 60 s (term.py STUCK_S) — no open page needed. A running job shows a ⏹ Stop button and a short command
 * line; wide screens get larger type.
 * v18 (2026-11-30 "what project am I in"): the ⌨️ tab is ONE terminal shared by every chat — a job started from another
 * chat now says so (↪ started in another chat) instead of looking like part of this one.
 * Copies must stay byte-identical — forge/chat/tests/test_chat_term.py fails if they drift. */
(function () {
  if (window.HermesTerm) return;
  var HT_VER = 18, HT_SRC = ((document.currentScript && document.currentScript.src) || '/term-mode.js').split('?')[0];
  var HT_SILENT_MS = 90000;                                   /* v12: a watched run quiet this long gets ^C */
  /* v12: true when the server now serves newer term-mode.js than this tab runs (a tab left open across an update). */
  function stale() {
    return fetch(HT_SRC + '?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : ''; })
      .then(function (t) { var m = /HT_VER = (\d+)/.exec(t); return !!m && +m[1] > HT_VER; }).catch(function () { return false; });
  }
  var CSS = '' +
    '.ht-tog{min-width:40px;min-height:40px;font-size:1.125rem;border-radius:12px;border:1px solid var(--line,#3a4656);background:var(--card,#16212e);color:inherit;cursor:pointer}' +
    '.ht-tog[aria-pressed="true"]{background:#2f4a3a;border-color:#7fb08f;color:#e8f3ea}' +
    '.ht-mono{font-family:ui-monospace,"DejaVu Sans Mono",Menlo,monospace!important;background:#0f1a26!important;color:#e8dfc8!important;border-color:#7fb08f!important}' +
    '.ht-strip{display:flex;flex-direction:column;gap:6px;margin:6px 0;flex-basis:100%;width:100%}.ht-strip[hidden]{display:none!important}' +
    '.ht-keys{display:flex;gap:6px;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}.ht-keys>button{flex:1 1 0!important;min-width:40px!important;padding:0 4px!important}.ht-keys::-webkit-scrollbar{display:none}.ht-keys[hidden]{display:none}' +
    '.ht-keys button,.ht-act{flex:0 0 auto;min-width:40px;min-height:36px;font-size:.938rem;border-radius:10px;border:1px solid #3a4656;background:#1b2836;color:#e8dfc8;cursor:pointer;padding:0 10px}.ht-feed{outline:2px solid #c8a85a!important;outline-offset:-2px}.ht-help{margin-top:6px;padding:10px 12px;border-radius:10px;border:1px solid #7fb08f;background:#16261d;color:#dcefe0;font-size:1rem;line-height:1.45}.ht-help p{margin:6px 0}.ht-help ul{margin:4px 0;padding-left:20px}.ht-help li{margin:3px 0}.ht-help code{font:.938rem ui-monospace,"DejaVu Sans Mono",Menlo,monospace;background:#0f1a14;padding:1px 4px;border-radius:5px;overflow-wrap:anywhere}.ht-help[hidden]{display:none}.ht-boxon{min-width:0!important;flex:1 1 0!important;width:auto!important;font-size:1.062rem!important}.ht-chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}.ht-chip{min-height:36px;max-width:100%;border-radius:10px;border:1px solid #7fb08f;background:#16261d;color:#dcefe0;padding:6px 10px;font:.938rem/1.3 ui-monospace,"DejaVu Sans Mono",Menlo,monospace;text-align:left;cursor:pointer;overflow-wrap:anywhere}' +
    '.ht-run,.ht-b{background:#0f1a26;color:#e8dfc8;border:1px solid #3a4656;border-radius:12px;padding:8px 10px;font-size:.938rem}' +
    '.ht-run pre,.ht-b pre,.ht-log pre{margin:6px 0 0;white-space:pre-wrap;word-break:break-word;max-height:40vh;overflow:auto;font:.938rem/1.4 ui-monospace,"DejaVu Sans Mono",Menlo,monospace;color:#e8dfc8}' +
    '.ht-cmd{font:600 .938rem/1.4 ui-monospace,"DejaVu Sans Mono",Menlo,monospace;color:#d9c27a;word-break:break-all}' +
    '.ht-ok{color:#9fd3a8}.ht-bad{color:#e6a0a0}.ht-wait{color:#d9c27a}' +
    '.ht-warn{background:#3a2f1c;border:1px solid #b08d4a;color:#f1e3c2;border-radius:12px;padding:8px 10px;font-size:1rem}' +
    '.ht-log{background:#0f1a26;color:#e8dfc8;border:1px solid #3a4656;border-radius:12px;padding:6px 10px;max-height:55vh;overflow:auto}' +
    '.ht-log summary{min-height:36px;display:flex;align-items:center;gap:8px;cursor:pointer;font-size:.938rem}' +
    '.ht-row{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}' +
    '.ht-toast{position:fixed;left:50%;top:84px;transform:translate(-50%,-30px);opacity:0;transition:all .2s;background:#2f4a3a;color:#e8f3ea;border:1px solid #7fb08f;border-radius:12px;padding:10px 16px;font-size:1.062rem;z-index:9999;pointer-events:none}' +
    '.ht-toast.on{opacity:1;transform:translate(-50%,0)}' +
    '.ht-flash{outline:2px solid #7fb08f!important;outline-offset:2px}' +
    '.ht-copyable{cursor:copy}' +
    '.ht-chipw{display:flex;gap:6px;max-width:100%;align-items:stretch}.ht-chipw .ht-chip{flex:1 1 auto}' +
    '.ht-go{flex:0 0 auto;min-width:40px;min-height:36px;border-radius:10px;border:1px solid #c9a646;background:#c9a646;color:#14202c;font-size:1.125rem;cursor:pointer}' +
    '.ht-all{min-height:36px;border-radius:10px;border:1px solid #c9a646;background:transparent;color:#e8dfc8;padding:0 12px;font-size:1rem;cursor:pointer}' +
    '.ht-mini{display:flex;align-items:center;gap:6px;flex-wrap:wrap;min-height:36px;font-size:.938rem}' +
    '.ht-fix{margin-top:6px;display:flex;flex-direction:column;gap:6px}.ht-fixh{font-size:.938rem;color:#d9c27a}' +
    '.ht-why{font-size:.938rem;color:#b9b09a;font-family:inherit}' +
    '.ht-miss{display:block;margin-top:4px;font:.88rem/1.3 inherit;color:#f1c98a;word-break:break-word}' +
    '.ht-chipw.ht-active{outline:2px solid #c9a646;outline-offset:2px;border-radius:12px}' +
    '.ht-chipw.ht-done .ht-go{background:#2a4a3a;border-color:#7fb08f;pointer-events:none;opacity:.6}' +
    '.ht-chipw.ht-fail .ht-go{background:#4a2a2a;border-color:#e6a0a0;pointer-events:none;opacity:.6}' +
    '.ht-badge{flex:0 0 auto;min-width:32px;min-height:36px;display:flex;align-items:center;justify-content:center;font-size:1.062rem;border-radius:10px;background:transparent;border:none;color:#e8dfc8}' +
    '.ht-chip.ht-bad{border-color:#b08d4a;background:#2a2418}' +
    '.ht-fold>summary{list-style:none;min-height:36px;display:flex;align-items:center;gap:8px;flex-wrap:wrap;cursor:pointer}.ht-fold>summary::-webkit-details-marker{display:none}.ht-fold>summary::after{content:"▾";margin-left:auto;opacity:.7}.ht-fold[open]>summary::after{content:"▴"}' +
    /* v15 compact (2026-11-28, Scott: "the screen gets too full"): one header, chip actions, folded 🔧, capped height */
    '.ht-fold .ht-b{border:none;background:none;padding:0}.ht-fold .ht-b pre{max-height:22vh}.ht-runbox{max-height:34vh;overflow:auto;border-radius:12px}' +
    '.ht-fixd>summary{list-style:none;display:inline-flex;align-items:center;min-height:36px;padding:0 10px;border-radius:10px;border:1px solid #7fb08f;background:#16261d;color:#dcefe0;font-size:.938rem;cursor:pointer}.ht-fixd>summary::-webkit-details-marker{display:none}.ht-fixd{margin-top:6px}' +
    '.ht-stop{background:#6b3a34!important;border-color:#c98f84!important;color:#fbeee9!important;font-weight:600;margin-left:auto}' +
    /* v17 wide screens: larger type, the result box uses the room */
    '@media(min-width:1000px){.ht-run,.ht-b,.ht-mini,.ht-fixh,.ht-why,.ht-hint,.ht-log summary,.ht-keys button,.ht-act,.ht-all{font-size:1.062rem}.ht-cmd,.ht-chip,.ht-run pre,.ht-b pre,.ht-log pre{font-size:1.062rem}.ht-ok,.ht-bad,.ht-wait{font-size:1.062rem}}' +
    '@media(min-width:1900px){.ht-run,.ht-b,.ht-mini,.ht-fixh,.ht-why,.ht-hint,.ht-log summary,.ht-keys button,.ht-act,.ht-all,.ht-cmd,.ht-chip,.ht-run pre,.ht-b pre,.ht-log pre,.ht-ok,.ht-bad,.ht-wait{font-size:1.188rem}.ht-boxon{font-size:1.25rem!important}}' +
    '.ht-hint{margin-top:6px;font-size:.938rem;color:#f1c98a}.ht-term-on [data-ht-tuck]{display:none!important}' +
    '@media(max-width:999px){.ht-fixd>summary{min-height:44px}}' +
    /* 📱 phone keeps 44 px touch targets; the compact 36 px sizes above are for desktop (2026-11-28) */
    '@media(max-width:999px){.ht-keys button,.ht-act,.ht-go,.ht-chip,.ht-all,.ht-badge,.ht-mini,.ht-fold>summary,.ht-log summary{min-height:44px}.ht-tog{min-width:48px;min-height:48px}}';

  function css() { if (document.getElementById('htCss')) return; var s = document.createElement('style'); s.id = 'htCss'; s.textContent = CSS; document.head.appendChild(s); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function badge(m) {
    if (m.status === 'running' && m.waiting) return el('span', 'ht-bad', '⌨️ waiting for your answer — type it + Enter (empty = Enter) · or ^C · ' + (m.secs || 0) + 's');  // Gate 2
    if (m.status === 'running' && m.quiet >= HT_SILENT_MS / 1000) return el('span', 'ht-bad', '⚠ running ' + (m.secs || 0) + 's · nothing printed for ' + m.quiet + 's — probably stuck waiting for input · tap ^C to stop');  /* v16 */
    if (m.status === 'running') return el('span', 'ht-wait', '⏳ running ' + (m.secs || 0) + 's');
    if (m.status === 'left') return el('span', 'ht-wait', '… still in the chat tab');
    return m.rc === 0 ? el('span', 'ht-ok', '✅ ok · ' + (m.secs || 0) + 's') : el('span', 'ht-bad', '❌ exit ' + m.rc + ' · ' + (m.secs || 0) + 's');
  }
  function aiText(m) {
    var out = (m.out || '').slice(-3000), st = m.rc == null ? 'still running when this was taken' : 'exit code ' + m.rc;
    return '⌨️ I ran this in my terminal on gandalf: `' + m.cmd + '` → ' + st + (m.cwd ? ' (shell now in ' + m.cwd + ')' : '') + '.\n```\n' + (out || '(no output)') + '\n```';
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
    if (!document.getElementById('htWrap')) {                 /* F2: code + output wrap on a phone, no sideways scrolling */
      var w = document.createElement('style'); w.id = 'htWrap';
      w.textContent = sel + '{white-space:pre-wrap!important;overflow-wrap:anywhere;word-break:break-word;overflow-x:hidden!important;max-width:100%}';
      document.head.appendChild(w);
    }
    document.addEventListener('click', function (e) {
      var box = e.target.closest && e.target.closest(sel);
      if (!box || e.target.closest('a,button,input,textarea,select,summary')) return;
      var s = window.getSelection && String(window.getSelection()); if (s && s.length > 1) return;
      box.classList.add('ht-flash'); setTimeout(function () { box.classList.remove('ht-flash'); }, 450);
      copyText(box.innerText.replace(/\s+$/, ''));
    });
  }

  function chipRow(c, inst, label) {
    var w = el('div', 'ht-chipw');
    var b = el('button', 'ht-chip', label || ('⌨️ ' + (c.indexOf('\n') > -1 ? c.split('\n')[0] + '  … +' + (c.split('\n').length - 1) + ' lines' : c)));
    b.type = 'button'; b.title = 'Tap: copy it and put it in the box'; b.onclick = function () { inst.load(c); };
    var g = el('button', 'ht-go', '▶'); g.type = 'button'; g.title = 'Run it now on gandalf'; g.setAttribute('aria-label', 'Run ' + c.slice(0, 60));
    g.onclick = function () {
      g.textContent = '⏳'; g.disabled = true;
      inst.run(c).then(function (m) {
        if (m) { w.classList.add(m.rc === 0 ? 'ht-done' : 'ht-fail'); bdg.textContent = m.rc === 0 ? '✅' : '❌'; g.textContent = '▶'; g.disabled = false; }
        else { g.textContent = '▶'; g.disabled = false; }
      });
    };
    var bdg = el('span', 'ht-badge'); bdg.setAttribute('aria-live', 'polite');
    w.append(b, g, bdg); w._badge = bdg; return w;
  }
  /* F5 🔧 read-only next looks Hermes worked out from the error (where is the file, what holds the port…). */
  function fixBox(m, inst) {
    if (!inst || !m.fixes || !m.fixes.length) return null;
    var d = el('details', 'ht-fixd'), f = el('div', 'ht-fix');          /* v15: folded — one chip until tapped */
    d.appendChild(el('summary', '', '🔧 Look first (' + m.fixes.length + ')'));
    f.appendChild(el('div', 'ht-fixh', 'Read-only looks:'));
    m.fixes.forEach(function (x) { var w = chipRow(x.cmd, inst); w.firstChild.appendChild(el('span', 'ht-why', '  — ' + x.why)); f.appendChild(w); });
    d.appendChild(f); return d;
  }
  function bubble(m, ask, inst, bare) {
    css();
    if (m.status === 'done' && m.rc === 0 && !String(m.out || '').trim()) {   /* F3: ok + nothing printed = one line */
      var one = el('div', 'ht-b ht-mini');
      one.appendChild(el('span', 'ht-cmd', '$ ' + (m.cmd || m.content || ''))); one.appendChild(badge(m)); one.appendChild(el('span', 'ht-why', '· no output'));
      return one;
    }
    var d = el('div', 'ht-b');
    var top = el('div', 'ht-row'); top.style.marginTop = '0'; top.style.alignItems = 'center';
    var full = String(m.cmd || m.content || ''), run = m.status === 'running', shown = run && full.length > 160 ? full.slice(0, 160) + ' …' : full;   /* v17 */
    var cs = el('span', 'ht-cmd', '$ ' + shown); if (shown !== full) cs.title = full;
    top.appendChild(cs); top.appendChild(badge(m)); if (!bare) d.appendChild(top);
    if (inst && inst.chatId && m.chat && inst.chatId() && m.chat !== inst.chatId())   /* v18 */
      d.appendChild(el('div', 'ht-hint', '↪ Started in another chat — the ⌨️ terminal is shared by all chats. It is not part of this one.'));
    if (run && inst && inst.stop) { var sb = el('button', 'ht-act ht-stop', '⏹ Stop it'); sb.type = 'button'; sb.setAttribute('aria-label', 'Stop the running command');
      sb.onclick = function () { sb.textContent = '⏹ Stopping…'; inst.stop(); }; top.appendChild(sb); }   /* v15: the fold's line is the header */
    var pre = el('pre', 'ht-copyable'); pre.textContent = m.out || '(no output)'; pre.title = 'Tap to copy';
    pre.onclick = function () { if (!String(window.getSelection())) copyText(m.out || ''); }; d.appendChild(pre);
    var row = el('div', 'ht-row');
    var cp = el('button', 'ht-act', '📋'); cp.type = 'button'; cp.setAttribute('aria-label', 'Copy'); cp.title = 'Copy'; cp.onclick = function () { copy('$ ' + m.cmd + '\n' + (m.out || ''), cp); }; row.appendChild(cp);
    if (ask && m.rc && m.status === 'done') {
      var a = el('button', 'ht-act', '🩺 Ask'); a.type = 'button'; a.setAttribute('aria-label', 'Ask about this');
      a.onclick = function () { ask('That command failed (exit ' + m.rc + ')' + (m.cwd ? ' in ' + m.cwd : '') + '. What went wrong, and what is the fix? Use paths that exist.'); }; row.appendChild(a);
    } else if (ask && m.status === 'done' && m.rid) {
      var nx = el('button', 'ht-act', '💬 Next?'); nx.type = 'button'; nx.setAttribute('aria-label', 'Next step?');
      nx.onclick = function () { ask('That ran (output above). What is the next step?'); }; row.appendChild(nx);
    }
    if (m.rc === 127 && m.status === 'done' && inst && inst.askInstead) {      /* v8: "command not found" = it was probably a request */
      var ai = el('button', 'ht-act', '💬 ' + (inst.aiName || 'AI')); ai.type = 'button'; ai.setAttribute('aria-label', 'Send to ' + (inst.aiName || 'the AI') + ' instead');
      ai.onclick = function () { inst.askInstead(m.cmd || ''); }; row.insertBefore(ai, row.firstChild);
    }
    d.appendChild(row);
    if (m.rc === 127 && m.status === 'done' && /^[\d\s+\-*\/().%^]+$/.test(String(m.cmd || '').trim()))   /* v15: `1+1` in bash */
      d.appendChild(el('div', 'ht-hint', '💡 That\u2019s math, not a command — run python3 -i first, then type it.'));
    var fx = m.rc ? fixBox(m, inst) : null; if (fx) d.appendChild(fx);
    return d;
  }

  /* the program a command line starts: `cd ~/x && export A=1 && aider --y` → aider */
  var HELP_HTML =
    '<b>⌨️ How the box works</b>' +
    '<p><b>Nothing running</b> — the box is a <b>command</b>. Type it, tap ▶.<br><code>ls ~/hermes</code> · <code>git status</code> · <code>python3 -i</code></p>' +
    '<p><b>Something running</b> (gold outline, ▶ shows ⏎) — the box <b>types to that program</b>. Type, then Enter.</p>' +
    '<ul><li><b>aider</b> (<code>diff&gt;</code>): <code>/add forge/harvest/engine.py</code> · <code>fix the timeout in grab.py</code> · <code>/exit</code></li>' +
    '<li><b>A question</b> like <code>[Yes]:</code> or <code>(y/n)</code>: type <code>y</code> or <code>n</code> + Enter — or an <b>empty Enter</b> takes the [default]</li>' +
    '<li><b>python</b> (<code>&gt;&gt;&gt;</code>): <code>1+1</code> → <code>2</code> · leave with <b>^D</b></li>' +
    '<li><b>A password</b>: type it + Enter (nothing shows — normal)</li></ul>' +
    '<p><b>Keys</b> (they are real keys, not letters):</p>' +
    '<ul><li><b>^C</b> — stop it now</li><li><b>^D</b> — quit / end input (python, a shell, <code>cat</code>)</li>' +
    '<li><b>↑ ↓</b> — earlier commands · <b>Tab</b> — finish a name · <b>Esc</b> — back out · <b>⏎</b> — send the box (empty = Enter)</li>' +
    '<li><b>⋯</b> — y · n · q · 📜 log · 👀 screen · ❓ this</li></ul>' +
    '<p>⚠️ Typing <code>c</code> or <code>d</code> in the box sends the <b>letter</b>. For Ctrl+C / Ctrl+D tap the keys.</p>' +
    '<p>Started a ▶ chip and then typed to it? The 90 s auto-stop is off for that run — it\'s yours.</p>';
  /* v16: a here-doc (<<E / <<'E' / <<-"E") needs its end word alone on a later line, or the shell waits for it forever. */
  function openHeredoc(c) {
    var s = String(c || ''), re = /<<(-?)\s*(['"]?)([A-Za-z_][\w]*)\2/g, m, lines;
    while ((m = re.exec(s))) {
      if (s.charAt(m.index + 2) === '<' || (m.index && s.charAt(m.index - 1) === '<')) continue;      /* <<< here-string */
      lines = s.slice(m.index).split('\n').slice(1);
      if (!lines.some(function (l) { return (m[1] ? l.replace(/^\t+/, '') : l).replace(/\s+$/, '') === m[3]; })) return m[3];
    }
    return '';
  }
  function progName(c) {
    var seg = String(c || '').split('\n')[0].split(/&&|;|\|\|/).map(function (s) { return s.trim(); }).filter(function (s) { return s && !/^(cd|export|source|\.)\s/.test(s); });
    var toks = (seg[seg.length - 1] || String(c || '')).split(/\s+/).filter(function (w) { return w && !/^\w+=/.test(w) && !/^(sudo|env|nohup|time|exec)$/.test(w); });
    var p = (toks[0] || 'it').split('/').pop(); return p.length > 24 ? p.slice(0, 24) : p;
  }
  function mount(o) {
    css();
    var key = o.key || ('hermes.term.' + (o.source || 'chat')), on = false, pending = [], live = null, foreign = '', armed = '', typedTo = false;
    try { on = localStorage.getItem(key) === '1'; } catch (e) {}
    var place = o.box.getAttribute('placeholder') || '', sendText = o.send.textContent;
    o.send.setAttribute('data-ht-al', o.send.getAttribute('aria-label') || 'Send');
    var hdr = function () { var h = (o.headers && o.headers()) || {}; h['Content-Type'] = 'application/json'; return h; };

    async function call(method, path, body) {
      var r = await fetch(o.base + path, method === 'GET' ? { headers: hdr() } : { method: 'POST', headers: hdr(), body: JSON.stringify(body || {}) });
      var d = {}; try { d = await r.json(); } catch (e) {}
      if (r.status === 428 || d.needs_confirm || d.busy) return d;
      if (!r.ok || d.ok === false) throw new Error(d.error || ('HTTP ' + r.status));
      return d;
    }

    var tog = el('button', 'ht-tog', '⌨️'); tog.type = 'button';
    tog.title = 'Terminal mode — Send runs the box as a command on gandalf (tmux phone · chat tab)'; tog.setAttribute('aria-label', 'Terminal mode');
    if (o.box.parentNode === o.row) o.row.insertBefore(tog, o.box); else o.row.insertBefore(tog, o.row.firstChild);
    var strip = el('div', 'ht-strip'); strip.hidden = true;
    /* F1: one row. Main keys, and ⋯ swaps in the rest (y n q ^D 📜 👀) — never a second row. */
    var keys = el('div', 'ht-keys'), more = el('div', 'ht-keys'); more.hidden = true;
    function addKey(bar, label, k, title) {
      var b = el('button', '', label); b.type = 'button'; if (title) { b.title = title; b.setAttribute('aria-label', title); }
      b.onclick = function () { call('POST', 'keys', { key: k }).then(function () { if (live) poll(); }).catch(say); };
      bar.appendChild(b); return b;
    }
    addKey(keys, '^C', 'ctrl-c', 'Stop it (Ctrl+C)'); addKey(keys, '^D', 'ctrl-d', 'Quit / end input (Ctrl+D) — leaves python, a nested shell, cat'); addKey(keys, '↑', 'up', 'Up'); addKey(keys, '↓', 'down', 'Down'); addKey(keys, 'Tab', 'tab'); addKey(keys, 'Esc', 'esc');
    var lineBtn = el('button', '', '⏎'); lineBtn.type = 'button'; lineBtn.title = 'Answer a prompt (y/n, a password…) with the box, without starting a new command';
    lineBtn.setAttribute('aria-label', 'Answer a prompt with the box');
    lineBtn.onclick = function () { sendInput(); };
    keys.appendChild(lineBtn);
    var moreBtn = el('button', '', '⋯'); moreBtn.type = 'button'; moreBtn.title = 'More keys, 📜 log, 👀 screen'; moreBtn.setAttribute('aria-label', 'More keys');
    moreBtn.onclick = function () { keys.hidden = true; more.hidden = false; }; keys.appendChild(moreBtn);
    var back = el('button', '', '←'); back.type = 'button'; back.title = 'Back to the main keys'; back.setAttribute('aria-label', 'Back to the main keys');
    back.onclick = function () { more.hidden = true; keys.hidden = false; }; more.appendChild(back);
    addKey(more, 'y', 'y'); addKey(more, 'n', 'n'); addKey(more, 'q', 'q');
    var helpBtn = el('button', '', '❓'); helpBtn.type = 'button'; helpBtn.title = 'How the box and keys work, with examples'; helpBtn.setAttribute('aria-label', 'Help');
    helpBtn.onclick = function () { help.hidden = !help.hidden; }; more.appendChild(helpBtn);
    var logBtn = el('button', '', '📜'); logBtn.type = 'button'; logBtn.title = 'Log of what ran'; logBtn.setAttribute('aria-label', 'Log of what ran'); logBtn.onclick = function () { toggleLog(); }; more.appendChild(logBtn);
    var eyeBtn = el('button', '', '👀'); eyeBtn.type = 'button'; eyeBtn.title = 'What the chat tab shows right now'; eyeBtn.setAttribute('aria-label', 'Screen now'); eyeBtn.onclick = function () { showScreen(); }; more.appendChild(eyeBtn);
    var msg = el('div', 'ht-warn'); msg.hidden = true;
    var runBox = el('div', 'ht-runbox'); var logBox = el('div', 'ht-log'); logBox.hidden = true;
    /* v14: plain-words guide with examples — ⋯ → ❓, and once by itself the first time the box types into a program */
    var help = el('div', 'ht-help'); help.hidden = true;
    help.innerHTML = HELP_HTML;
    var hx = el('button', 'ht-act', '✕ Got it'); hx.type = 'button'; hx.onclick = function () { help.hidden = true; }; help.appendChild(hx);
    strip.append(keys, more, help, msg, runBox, logBox);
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
      document.documentElement.classList.toggle('ht-term-on', on);   /* v15: pages tuck [data-ht-tuck] rows (Iris 🎯 + 💵) */
      o.box.classList.toggle('ht-mono', on); o.box.classList.toggle('ht-boxon', on);
      hideList().forEach(function (c) {          /* ⌨️ mode = ⌨️ + box + ▶ only; everything else steps aside, then comes back */
        if (on) { if (c.dataset.htHid == null) { c.dataset.htHid = c.style.display || ''; c.style.display = 'none'; } }
        else if (c.dataset.htHid != null) { c.style.display = c.dataset.htHid; delete c.dataset.htHid; }
      });
      var feed = on && !!(live || foreign), who = progName((live && live.cmd) || foreign);
      o.box.setAttribute('placeholder', feed ? '⌨️ type to ' + who + ' — Enter sends it (empty = Enter)' : on ? '$ command for gandalf' : place);
      o.send.textContent = feed ? '⏎' : on ? '▶' : sendText;
      o.send.setAttribute('aria-label', feed ? 'Send the box to ' + who : on ? 'Run command' : (o.send.getAttribute('data-ht-al') || 'Send'));
      o.box.classList.toggle('ht-feed', feed);
      if (feed && typeof help !== 'undefined') { try { if (!localStorage.getItem('hermes.term.helpSeen')) { localStorage.setItem('hermes.term.helpSeen', '1'); help.hidden = false; } } catch (e) {} }
      o.box.setAttribute('autocapitalize', on ? 'off' : 'sentences'); o.box.setAttribute('autocorrect', on ? 'off' : 'on'); o.box.spellcheck = !on;
    }
    tog.onclick = function () { on = !on; try { localStorage.setItem(key, on ? '1' : '0'); } catch (e) {} hush(); paint(); o.box.focus(); };

    function showRun(m) {
      runBox.innerHTML = ''; if (!m) return;
      if (o.chatId && o.chatId() && m.status === 'done' && m.rid) {        /* saved in the chat ↑ — one line here */
        var line = el('div', 'ht-run ht-mini'); line.appendChild(el('span', 'ht-cmd', '$ ' + m.cmd)); line.appendChild(badge(m));
        line.appendChild(el('span', '', m.rc ? '· output + 🔧 in the chat ↑' : '· output in the chat ↑')); runBox.appendChild(line); return;
      }
      var b = bubble(m, o.ask, api);
      if (m.status !== 'done' || b.classList.contains('ht-mini')) { runBox.appendChild(b); return; }
      b = bubble(m, o.ask, api, true);                                          /* v15: folded → the summary is the only header */
      var f = el('details', 'ht-fold'), sm = el('summary', 'ht-run');           /* v8: one line; tap opens; a failure starts open */
      sm.appendChild(el('span', 'ht-cmd', '$ ' + String(m.cmd || '').split('\n')[0].slice(0, 80))); sm.appendChild(badge(m));
      f.append(sm, b); f.open = !!m.rc; runBox.appendChild(f);
    }
    o.box.addEventListener('input', function () { if (on && live && o.box.value) typedTo = true;   /* v12.1: typing an answer disarms the watchdog */
      if (on && o.box.value) runBox.querySelectorAll('details.ht-fold[open]').forEach(function (d) { d.open = false; }); });
    function poll() {}                                           /* waitDone() polls now; the keys keep calling this */
    function done(m) {
      setLive(null);
      if (!(o.chatId && o.chatId())) pending.push(m);   /* engine chats keep it on Hermes; other pages hand it over on next send */
      if (o.onDone) try { o.onDone(m); } catch (e) {}
    }
    /* v12: guard = a chip / Run all run — waiting for typing, or HT_SILENT_MS with no new output → ^C, +5 s ^D, +20 s give up */
    function waitDone(rid, guard) {
      var lastOut = null, lastT = Date.now(), stopT = 0, why = '', sentD = false;
      return new Promise(function (res) {
        (function tick() {
          call('GET', 'peek?rid=' + encodeURIComponent(rid)).then(function (m) {
            if (m.status === 'running') { if (m.out !== lastOut) { lastOut = m.out; lastT = Date.now(); } if (m.quiet == null) m.quiet = Math.round((Date.now() - lastT) / 1000); }   /* v16; v17: the server's count wins */
            if (m.status !== 'running' && m.stopped && !stopT) toast('⏱ Hermes stopped it — it was never going to finish');
            showRun(m);
            if (m.status !== 'running') { if (stopT) { m.stopped = why; toast('⏱ Stopped: ' + why); } res(m); return; }
            var now = Date.now();
            if (m.out !== lastOut) { lastOut = m.out; lastT = now; }
            if (guard && !stopT && !typedTo && (m.waiting || now - lastT >= HT_SILENT_MS)) {   /* v12.1: you typed to it → it's yours, no watchdog */
              why = m.waiting ? 'it sat waiting for typing' : 'no output for ' + Math.round(HT_SILENT_MS / 1000) + ' s';
              stopT = now; call('POST', 'keys', { key: 'ctrl-c' }).catch(function () {});
              toast('⏱ ' + why + ' — sent ^C');
            } else if (stopT && !sentD && now - stopT >= 5000) {
              sentD = true; call('POST', 'keys', { key: 'ctrl-d' }).catch(function () {});   /* a nested shell ignores ^C */
            } else if (stopT && now - stopT >= 20000) {
              say(new Error('⏱ Still running after ^C and ^D (' + why + ') — tap 👀 to see it, then ^C / type exit.')); res(null); return;
            }
            setTimeout(tick, 1000);
          }).catch(function (e) { say(e); res(null); });
        })();
      });
    }
    /* Runs one command and resolves with the finished record (null = stopped: an error, or a risky one waiting for ⚠️). */
    async function runCmd(cmd, confirm, guard) {
      cmd = String(cmd || '').trim(); if (!cmd) return null;
      if (guard && await stale()) {                              /* v12: old buttons can run the wrong thing */
        var rl = el('button', 'ht-act', '🔄 Reload now'); rl.type = 'button'; rl.onclick = function () { location.reload(); };
        say(new Error('🔄 This page is older than the Lab — reload it before running buttons.'), [rl]); return null;
      }
      var hd = openHeredoc(cmd);                                 /* v16 */
      if (hd) { say(new Error('⛔ Not run — this has a here-doc (<<' + hd + ') but no line that is just ' + hd + '. The command got squashed onto one line, so it would sit waiting forever. Ask the AI to send it again as a file write, or put ' + hd + ' on its own line.')); return null; }
      if (live || foreign) { say(new Error('Still running: ' + progName((live && live.cmd) || foreign) + ' — type your answer in the box + Enter, or tap ^C to stop it.')); return null; }
      var autoOn = !on;                                          /* 🗼 bd-v2 V0: a ▶ button turns the mode on only for its own run */
      if (!on) { on = true; try { localStorage.setItem(key, '1'); } catch (e) {} paint(); }
      o.send.disabled = true;
      try {
        var d = await call('POST', 'run', { cmd: cmd, id: (o.chatId && o.chatId()) || '', source: o.source || 'chat', confirm: !!confirm });
        if (d.busy) { setForeign(d.now || 'a program'); say(new Error(d.error)); return null; }
        if (d.needs_confirm) {
          armed = cmd;
          var go = el('button', 'ht-act', '⚠️ Run it anyway'); go.type = 'button'; go.onclick = function () { hush(); if (o.box.value.trim() === cmd) o.box.value = ''; runCmd(cmd, true, guard).then(function (m) { if (m && pendingQueue) pendingQueue(m); }); };
          var no = el('button', 'ht-act', '✕ Cancel'); no.type = 'button'; no.onclick = function () { hush(); var q = pendingQueue; pendingQueue = null; if (q) q(null); };   /* v12: Run all ends instead of hanging */
          say(new Error(d.error), [go, no]); return null;
        }
        hush(); showRun(d);
        var m = d;
        if (d.status === 'running') { setLive(d); o.send.disabled = false; m = await waitDone(d.rid, guard); }
        if (m) done(m); else setLive(null);
        return m;
      } catch (e) { say(e); setLive(null); return null; } finally {
        o.send.disabled = false;
        if (autoOn && on && !live && !foreign) { on = false; try { localStorage.setItem(key, '0'); } catch (e) {} paint(); }   /* next typed words stay chat */
      }
    }
    var pendingQueue = null;
    /* v11: typed input for whatever is running. Text → typed + Enter; empty → a bare Enter (accepts a [default]). */
    function sendInput() {
      var t = o.box.value;
      if (t.indexOf('\n') >= 0) { say(new Error('One line at a time when typing into a running program.')); return; }
      var body = t ? { text: t } : { key: 'enter' }; typedTo = true;
      call('POST', 'keys', body).then(function () {
        o.box.value = ''; o.box.dispatchEvent(new Event('input')); hush(); toast(t ? '⌨️ Sent to ' + progName((live && live.cmd) || foreign) : '⏎ Enter sent');
        if (!live && foreign) setTimeout(checkForeign, 800);
      }).catch(say);
    }
    function setLive(x) { if (!x || !live || x.rid !== live.rid) typedTo = false; live = x; paint(); }
    function setForeign(p) { var was = foreign; foreign = p || ''; paint(); if (foreign && !was) setTimeout(checkForeign, 2000); }
    /* a program started some other way (typed by hand in the tab): input mode until it exits */
    function checkForeign() {
      if (live) return;
      call('GET', 'screen?lines=1').then(function (d) {
        if (d.running && !live) { setForeign(d.now); setTimeout(checkForeign, 2000); } else if (!d.running) setForeign('');
      }).catch(function () {});
    }
    async function runAll(cmds, btn, keepGoing) {
      var fails = [];                                          /* v7: keepGoing = status sweep, a non-zero exit is an answer, not a stop */
      var rows = btn && btn._rows ? btn._rows : btn && btn.parentNode ? Array.prototype.slice.call(btn.parentNode.querySelectorAll('.ht-chipw')) : [];
      for (var i = 0; i < cmds.length; i++) {
        if (btn) btn.textContent = '⏳ ' + (i + 1) + '/' + cmds.length;
        if (rows[i]) { rows[i].classList.add('ht-active'); if (rows[i]._badge) rows[i]._badge.textContent = '⏳'; }
        var m = await new Promise(function (res) {
          pendingQueue = res;                                    /* a ⚠️ second tap continues the queue */
          runCmd(cmds[i], false, true).then(function (r) { if (r) { pendingQueue = null; res(r); } else if (!armed) { pendingQueue = null; res(null); } });
        });
        if (rows[i]) { rows[i].classList.remove('ht-active'); rows[i].classList.add(m && m.rc === 0 ? 'ht-done' : 'ht-fail'); if (rows[i]._badge) rows[i]._badge.textContent = m && m.stopped ? '⏱' : m && m.rc === 0 ? '✅' : '❌'; }
        if (m && m.rc !== 0 && keepGoing) { fails.push(i + 1); continue; }
        if (!m || m.rc !== 0) {
          var why = m ? '⛔ Run all stopped at ' + (i + 1) + '/' + cmds.length + ': ' + cmds[i].split('\n')[0] + (m.stopped ? ' (⏱ ' + m.stopped + ')' : ' (exit ' + m.rc + ')') : '⛔ Run all stopped';
          if (btn) btn.textContent = why; say(new Error(why + (m && m.rc ? ' — the rest did not run.' : ''))); return;
        }
      }
      if (fails.length) {
        var sum = '✅ ran all ' + cmds.length + ' · ' + (cmds.length - fails.length) + ' ok · ⚠ non-zero: #' + fails.join(', #');
        if (btn) btn.textContent = sum; toast(sum); return;
      }
      if (btn) btn.textContent = '✅ all ' + cmds.length + ' ran'; toast('✅ All ' + cmds.length + ' commands ran');
    }
    function askInstead(text) {                                  /* v8: leave ⌨️ mode and send the words as a chat message */
      hush(); if (on) { on = false; try { localStorage.setItem(key, '0'); } catch (e) {} paint(); }
      if (o.box.value.trim() === String(text).trim()) o.box.value = '';
      if (o.ask) o.ask(text); else { o.box.value = text; o.box.focus(); }
    }
    async function run(confirm, sure) {
      if (live || foreign) { sendInput(); return; }              /* v11: something is running → the box is its keyboard */
      var cmd = (o.box.value || '').trim(); if (!cmd) return;
      if (!sure && !confirm && looksLikeRequest(cmd)) {
        var r1 = el('button', 'ht-act', '💬 Ask ' + (o.aiName || 'the AI')); r1.type = 'button'; r1.onclick = function () { askInstead(cmd); };
        var r2 = el('button', 'ht-act', '▶ Run as a command'); r2.type = 'button'; r2.onclick = function () { hush(); run(false, true); };
        say(new Error('That reads like a request, not a terminal command.'), [r1, r2]); return;
      }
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
    /* F4: a reload (or another device) picks a still-running command back up and shows how it ends. */
    function resume() {
      call('GET', 'log?limit=3').then(function (d) {
        var r = (d.rows || []).filter(function (x) { return x.status === 'running' && x.rid; })[0];
        if (!r) { checkForeign(); return; }
        if (live) return;
        if (!on) { on = true; try { localStorage.setItem(key, '1'); } catch (e) {} paint(); }
        setLive(r); showRun(r); toast('⏳ Still running: ' + String(r.cmd).split('\n')[0].slice(0, 40));
        waitDone(r.rid).then(function (m) { if (m) done(m); else setLive(null); });
      }).catch(function () {});
    }
    var api = {
      chatId: function () { return (o.chatId && o.chatId()) || ''; },
      stop: function () { call('POST', 'keys', { key: 'ctrl-c' }).then(function () { setTimeout(function () { if (live) call('POST', 'keys', { key: 'ctrl-d' }).catch(function () {}); }, 4000); }).catch(say); },   /* v17 */
      load: load, run: function (c, conf) { return runCmd(c, conf, true); }, runAll: runAll, askInstead: askInstead, aiName: o.aiName || 'the AI',
      paths: function (ps) { return call('POST', 'paths', { paths: ps }).then(function (d) { return d.rows || []; }); },
      on: function () { if (!on) tog.click(); }, off: function () { if (on) tog.click(); }, isOn: function () { return on; },
      takePending: function () { var t = pending.map(aiText).join('\n\n'); pending = []; return t; }
    };
    setTimeout(resume, 300);
    return api;
  }
  var CMDW = /^(sudo\s+)?(git|ls|cd|mkdir|cat|less|python3?|pip3?|uv|npm|npx|node|systemctl|journalctl|bash|sh|tmux|ollama|curl|wget|grep|rg|find|tail|head|cp|mv|chmod|touch|docker|make|pytest|ra|echo|df|du|free|nvidia-smi|ps|tree|which|code|nano|sed|awk|wc|tar|unzip|ssh|scp|rsync|apt|flatpak|adb|gradle|\.\/|~\/)\b/;
  /* v8: plain English typed in ⌨️ mode ("record me a demo of Hermes and email it to me") — ask before running it. */
  function looksLikeRequest(c) {
    c = String(c || '').trim(); if (!c || c.indexOf('\n') > -1 || CMDW.test(c) || /[|&;<>$`\\=*{}]|^[.~\/-]|\s-{1,2}\w/.test(c)) return false;
    var words = c.split(/\s+/);
    if (/\?$/.test(c) && words.length >= 2) return true;
    return words.length >= 4 && /\b(me|my|please|can|could|would|you|i|it|the|to|and|for|of|a|an|what|how|why)\b/i.test(c);
  }
  /* Track D (2026-11-28): mirror of forge/chat/term.py DANGER (test_chat_term checks they match). A risky command never
     gets an inline chip and never joins Run all — Steve's "`git add -A` at home = chaos" warning became a ▶ chip. */
  var DANGER_SRC = ["\\brm\\s+(-\\w*[rRf]\\w*\\s+|--recursive|--force)", "\\bsudo\\b", "\\b(mkfs|fdisk|parted|wipefs)\\b|\\bdd\\b.*\\bof=", "\\bgit\\s+push\\b.*(\\s-f\\b|--force)", "\\bgit\\s+(reset\\s+--hard|clean\\s+-\\w*f)", "\\bch(mod|own)\\s+-\\w*R", "\\b(shutdown|reboot|poweroff|halt)\\b|systemctl\\s+(reboot|poweroff|suspend)", "\\bsystemctl\\b.*\\b(stop|disable|kill|mask)\\b", "\\b(kill|pkill|killall)\\b", "erasmus|kraken|robinhood", "(curl|wget)\\b[^|]*\\|\\s*(sudo\\s+)?(ba|z)?sh\\b", ">\\s*/dev/(sd|nvme)|:\\(\\)\\s*\\{", "pywidevine|\\bmp4decrypt\\b.*--key|\\bshaka-packager\\b.*--keys|\\b(dump|extract)\\w*[ _-]*(cdm|l3|widevine)\\b|\\bkeydive\\b", "\\bgit\\s+add\\s+(-A\\b|--all\\b|\\.(\\s|$|;|&))"];  /* DANGER_SRC_END */
  var DANGER = DANGER_SRC.map(function (x) { return new RegExp(x, 'i'); });
  function risky(c) { return DANGER.some(function (rx) { return rx.test(c); }); }
  /* inline `code` in prose is a chip only when it is a whole, safe command: no … / ..., not a bare verb */
  function inlineOk(c) { return !/\u2026|\.\.\./.test(c) && /\s\S/.test(c) && !risky(c); }
  /* 2026-11-28: a bare path ("~/hermes/forge/harvest") or a lone "cd" is not a command — Scott got ▶ chips for both */
  function notCmd(c) { return /^cd\s*$/.test(c) || (/^[~\/][^\s]*\/?$/.test(c) && !/^\.?\/.+\.(sh|py)$/.test(c)) || bareProg(c); }
  /* v12: `sh` (a variable name in Steve's prose) became ▶ and opened a shell that waited forever. No chip for a bare program,
     a stdin reader with nothing to read (`wc -l`), or a flag whose value is missing (`git switch -c`). */
  function bareProg(c) {
    c = String(c).replace(/^sudo\s+/, '').trim();
    return /^(sh|bash|zsh|dash|fish|python3?|ipython3?|node|aider|bc|top|htop|less|more|vim?|nano|ssh|tmux|claude)(\s+-[a-zA-Z]+)*$/.test(c)
      || /^(wc|cat|sort|uniq|head|tail|tr|xargs|md5sum|sha256sum|base64)(\s+-[\w-]+)*$/.test(c)
      || /\s-[cbmBCoef]$/.test(c);
  }
  function commands(text) {
    var out = [], seen = {}, t = String(text || '');
    function add(c) { c = c.replace(/^\s*\$\s+/, '').trim(); if (!c || c.length > 300 || c[0] === '#' || seen[c] || notCmd(c)) return; seen[c] = 1; out.push(c); }
    function addBlock(c) { c = c.split('\n').map(function (l) { return l.replace(/^\s*\$\s+/, ''); }).join('\n').trim();
      if (!c || c.length > 8000 || seen[c]) return; seen[c] = 1; out.push(c); }
    t.replace(/```([a-z]*)\n([\s\S]*?)```/gi, function (_, lang, body) {
      if (lang && !/^(bash|sh|shell|console|zsh|terminal)$/i.test(lang)) return '';
      var b = body.replace(/\s+$/, '');
      if (/<<-?\s*['"]?\w+|\\\n|^\s*(for|while|if|case)\b/m.test(b)) { if (lang || CMDW.test(b.replace(/^\s*\$\s+/, ''))) addBlock(b); return ''; }
      b.split('\n').forEach(function (l) { if (lang || CMDW.test(l.replace(/^\s*\$\s+/, ''))) add(l); }); return ''; });
    if (!out.length)                                        /* Track D: a fenced block wins — prose spans are talk, not commands */
      t.replace(/(^|[^`])`([^`\n]{2,300})`(?!`)/g, function (_, a, c) { c = c.trim(); if (CMDW.test(c) && inlineOk(c)) add(c); return ''; });
    return out.slice(0, 8);
  }
  function chips(text, inst) {
    var cs = commands(text); if (!cs.length || !inst) return null;
    css(); var d = el('div', 'ht-chips');
    var rows = cs.map(function (c) { var w = chipRow(c, inst); d.appendChild(w); return w; });
    checkPaths(cs, rows, inst);
    var safe = [], srows = [];                               /* Track D: risky ones keep their own ⚠ chip, never a batch */
    cs.forEach(function (c, i) {
      if (!risky(c)) { safe.push(c); srows.push(rows[i]); return; }
      rows[i].firstChild.classList.add('ht-bad'); rows[i].firstChild.appendChild(el('span', 'ht-miss', '⚠ asks first — not in Run all'));
    });
    if (safe.length > 1) {
      var all = el('button', 'ht-all', '▶▶ Run all ' + safe.length + ' in order (stops on an error)'); all.type = 'button'; all._rows = srows;
      all.onclick = function () { inst.runAll(safe, all); }; d.appendChild(all);
      var keep = el('button', 'ht-all', '⏭ Run all ' + safe.length + ', keep going (status checks)'); keep.type = 'button'; keep._rows = srows;
      keep.onclick = function () { inst.runAll(safe, keep, true); }; d.appendChild(keep);
    }
    return d;
  }
  /* F6: paths a command READS (not ones it makes) — checked on gandalf; a missing one gets ⚠ + close real names. */
  var MAKES = /^(mkdir|touch|tee|cat\s*>|git\s+clone|cp|mv|ln|wget|curl|echo|printf|python3?\s+-m\s+venv|tar\s+-?c)/;
  function pathsIn(c) {
    var line = c.split('\n')[0].replace(/^\s*sudo\s+/, ''), got = [], base = '';
    function put(t) { if (base && !/^(~\/|\/)/.test(t)) t = base.replace(/\/$/, '') + '/' + t.replace(/^\.\//, ''); if (got.indexOf(t) < 0) got.push(t); }
    if (MAKES.test(line)) return got;
    line.split(/\s*(?:&&|\|\||;|\|)\s*/).forEach(function (part) {
      if (MAKES.test(part)) return;
      var cd = part.match(/^cd\s+(['"]?)((?:~|\/)[^'"\s]*)\1\s*$/);
      if (cd) { put(cd[2]); base = cd[2]; return; }
      var toks = part.match(/'[^']*'|"[^"]*"|\S+/g) || [], skip = false;
      toks.forEach(function (t, i) {
        if (skip) { skip = false; return; }
        if (/^\d?>>?$/.test(t)) { skip = true; return; }
        if (/^\d?>>?\S/.test(t) || i === 0 && !/^(\.\/|~\/|\/)/.test(t)) return;
        t = t.replace(/^['"]|['"]$/g, '');
        if (/^(~\/|\/|\.\.?\/)[^\s$*<>|]*$/.test(t) && !/^\/(dev|proc|sys)\b/.test(t) && !/^\/\//.test(t)) put(t);
        else if (/^[\w.-]+\/[\w./-]+$/.test(t) && !/:\/\//.test(t)) put(t);
      });
    });
    return got.slice(0, 4);
  }
  var PCACHE = {};
  function checkPaths(cs, rows, inst) {
    if (!inst || !inst.paths) return;
    var all = [], at = cs.map(function (c) { var ps = pathsIn(c); ps.forEach(function (p) { if (all.indexOf(p) < 0) all.push(p); }); return ps; });
    if (!all.length) return;
    var ck = all.join('\n'), hit = PCACHE[ck];                   /* replies redraw on every poll — ask gandalf once per 30 s */
    if (!hit || Date.now() - hit.t > 30000) { hit = PCACHE[ck] = { t: Date.now(), p: inst.paths(all) }; hit.p.catch(function () { delete PCACHE[ck]; }); }
    hit.p.then(function (res) {
      var by = {}; res.forEach(function (r) { by[r.p] = r; });
      at.forEach(function (ps, i) {
        var bad = ps.map(function (p) { return by[p]; }).filter(function (r) { return r && !r.ok; });
        if (!bad.length) return;
        var chip = rows[i].firstChild; chip.classList.add('ht-bad');
        var fixed = cs[i];
        bad.forEach(function (r) {
          if (r.fix) fixed = fixed.split(r.p).join(r.fix);
          chip.appendChild(el('span', 'ht-miss', '⚠ not on gandalf: ' + r.p + (r.fix ? ' — the real one is ' + r.fix
            : r.close && r.close.length ? ' — did you mean ' + r.close.join(' · ') + '?' : ' — nearest real folder ' + r.near)));
        });
        if (fixed !== cs[i] && rows[i].parentNode) {             /* 🔧 the same command with the real path — one tap to run */
          var fw = chipRow(fixed, inst, '🔧 ' + (fixed.indexOf('\n') > -1 ? fixed.split('\n')[0] + '  …' : fixed));
          rows[i].parentNode.insertBefore(fw, rows[i].nextSibling);
          var g0 = rows[i].querySelector('.ht-go'); if (g0) { g0.disabled = true; g0.title = 'Wrong path — run the 🔧 one below'; g0.style.opacity = '.45'; }
        }
      });
    }).catch(function () {});
  }
  window.HermesTerm = { progName: progName, risky: risky, looksLikeRequest: looksLikeRequest, mount: mount, bubble: bubble, aiText: aiText, commands: commands, chips: chips, autoCopy: autoCopy, copy: copyText, pathsIn: pathsIn, chipRow: chipRow, checkPaths: checkPaths };
})();

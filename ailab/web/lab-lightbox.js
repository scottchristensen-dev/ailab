/* hermes-lightbox.js (2026-12-08, Scott: "click an image, have it become larger on screen, then click left or right to move
   through images — this is how all image views should work in both AI Lab and Hermes, for images and videos").
   Spec + decisions: docs/HANDOFF_2026-12-08_lightbox.md (A1 auto on every page · B1 step through the same grid · C1 Iris later).

   AUTO: any picture or video at least 64 px big becomes tap-to-enlarge. ‹ › · swipe · ← → step through the pictures and
   videos in the same grid/section (the nearest box that holds 2+). Esc · ✕ · Back · a tap on the dark edge closes.
   A link straight to a picture/video file opens here instead of a bare browser tab.
   STEPS ASIDE (does nothing) when the media sits inside a button / link / label / [data-do] / onclick, inside an open
   viewer or dialog, when the page opened its own viewer on that tap, when a video shows its own controls, or when the
   picture is blurred (🔒 private — the privacy fold stays one deliberate tap away).
   PAGE HOOKS: data-no-lightbox (off for that box) · data-hlb (force on, even inside a button) · data-hlb-src (full-size file)
               data-hlb-kind="image|video" · data-hlb-title · data-hlb-group="name" (step through everything with that group).
   APPROVE MODE (2026-12-09, Scott: "reviews should happen while approving in a view screen"):
     data-hlb-act on a button = an approval for the item it sits with (data-hlb-act="label" overrides its text;
     data-hlb-act-kind="ok|no" colours it). The item = the nearest [data-hlb-card], else the nearest box holding both the
     button and a picture/video. In the viewer those buttons appear under the picture; a tap presses the page's own button,
     then the viewer goes to the next item still waiting (closes after the last). Pressed in the list, a tagged button opens
     the viewer on its item instead (the tick follows a look) — unless the item has no picture, or data-hlb-blind is set.
     data-hlb-set on an approval that covers a whole set: the viewer walks every picture in its card, the button under each.
     HermesLightbox.review(root) opens every waiting item under root in order.
   window.HermesLightbox: open(items, i)  items = [{src, kind:'image'|'video', title, poster, fallback}]
                          openFrom(el)    the group around one element · close() · isOpen()
   AI LAB COPY of hermes/dist/hermes-local/hermes_local/web/hermes-lightbox.js (AI Lab serves only its own folder) — edit there, copy here. */
(function(){
  if (window.HermesLightbox) return;
  var MIN = 64, V = null, BEFORE = null;
  var IMG_EXT = /\.(jpe?g|png|gif|webp|avif|bmp|svg)(\?|#|&|$)/i, VID_EXT = /\.(mp4|webm|mov|m4v|ogv)(\?|#|&|$)/i;
  var CSS = '.hlb{position:fixed;inset:0;z-index:9600;background:#0b111a;display:flex;flex-direction:column;color:#e8dfc8;font:1.062rem/1.4 system-ui,-apple-system,"Segoe UI",sans-serif;outline:none}' +
    '.hlb-top{display:flex;align-items:center;gap:8px;padding:8px 10px;padding-top:max(8px,env(safe-area-inset-top))}' +
    '.hlb-t{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:600}' +
    '.hlb-pos{font-variant-numeric:tabular-nums;color:#b8b0a0;white-space:nowrap;padding:0 4px}' +
    '.hlb-b{min-width:48px;min-height:48px;padding:0 10px;border:1px solid #2a3a4a;border-radius:12px;background:#1a2a3a;color:#e8dfc8;font-size:1.25rem;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;text-decoration:none;flex:none}' +
    '.hlb-stage{position:relative;flex:1;min-height:0;display:flex;align-items:center;justify-content:center;touch-action:pan-y pinch-zoom;overflow:hidden;padding:0 4px max(6px,env(safe-area-inset-bottom))}' +
    '.hlb-stage>img,.hlb-stage>video{max-width:100%;max-height:100%;object-fit:contain;display:block;user-select:none;-webkit-user-drag:none}' +
    '.hlb-stage>.hxv{width:min(100%,1200px);max-height:100%}.hlb-stage>.hxv video{max-height:calc(100vh - 210px)}' +
    '.hlb-nav{position:absolute;top:50%;transform:translateY(-50%);width:56px;height:96px;border:1px solid #2a3a4a;border-radius:14px;background:#1a2a3a;color:#e8dfc8;font-size:2.5rem;line-height:1;cursor:pointer;z-index:3}' +
    '.hlb-nav.l{left:6px}.hlb-nav.r{right:6px}.hlb-nav[disabled]{opacity:.22;cursor:default}' +
    '.hlb-msg{color:#b8b0a0;padding:24px;text-align:center}' +
    '.hlb-b:focus-visible,.hlb-nav:focus-visible{outline:3px solid #c8a050;outline-offset:2px}' +
    'body.hlb-lock{overflow:hidden}' +
    '.hlb-acts{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;align-items:center;padding:8px 10px;padding-bottom:max(10px,env(safe-area-inset-bottom));border-top:1px solid #2a3a4a;background:#0f1824}' +
    '.hlb-acts[hidden]{display:none}.hlb-acts .hlb-b{font-size:1rem;font-weight:600;min-width:9em}' +
    '.hlb-acts .hlb-b.ok{background:#c8a050;border-color:#c8a050;color:#0b111a}.hlb-acts .hlb-b.no{background:#3a2228;border-color:#6a3a42}' +
    '.hlb-wait{color:#b8b0a0;font-size:.9em;width:100%;text-align:center}' +
    '@media(max-width:700px){.hlb-nav{width:48px;height:80px;font-size:2.125rem}.hlb-lbl{display:none}}';

  function css(){ if (document.getElementById('hlb-css')) return; var s = document.createElement('style'); s.id = 'hlb-css'; s.textContent = CSS; (document.head || document.documentElement).appendChild(s); }
  function mk(tag, cls, txt){ var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function srcOf(el){ if (el.tagName === 'A') return el.href;
    var s = el.currentSrc || el.getAttribute('src') || ''; if (!s && el.querySelector){ var so = el.querySelector('source[src]'); if (so) s = so.src; } return s; }
  function isMediaHref(a){ if (a.hasAttribute('data-hlb-src')) return true; var h = a.getAttribute('href') || ''; if (!h || /^(javascript|mailto|tel):/i.test(h)) return false;
    try { var u = new URL(h, location.href), p = u.pathname + decodeURIComponent(u.search); return IMG_EXT.test(p) || VID_EXT.test(p); } catch (e){ return false; } }   // ?path=…png counts (AI Lab file links)
  function bigger(u){ return String(u || '').replace(/([?&])(thumb|preview)=(1|true|yes)(&|(?=#)|$)/g, function(_, a, b, c, d){ return d === '&' ? a : ''; }); }
  function nameFrom(u){ try { var p = decodeURIComponent(new URL(u, location.href).pathname.split('/').pop() || ''); return p.replace(/\.[a-z0-9]{2,5}$/i, ''); } catch (e){ return ''; } }

  /* ---------- which elements qualify ---------- */
  function closedFold(el){ var d = el.closest('details:not([open])'); return !!d && !el.closest('summary'); }   // some phone Chromes give hidden fold content a size
  function skipZone(el){ return closedFold(el) || !!el.closest('[data-no-lightbox],.hlb,.hg-v,.hxv,[contenteditable=""],[contenteditable="true"],[data-hn-overlay],dialog,[aria-modal="true"]'); }
  function interactive(el){
    for (var n = el; n && n !== document.body && n.nodeType === 1; n = n.parentElement){
      if (n.hasAttribute('data-hlb')) return false;
      var t = n.tagName;
      if (t === 'BUTTON' || t === 'LABEL' || t === 'INPUT' || t === 'SELECT' || t === 'TEXTAREA' || t === 'SUMMARY') return true;
      if (t === 'A' && n.hasAttribute('href') && !isMediaHref(n)) return true;
      var r = n.getAttribute('role');
      if (r === 'button' || r === 'link' || r === 'checkbox' || r === 'option' || n.hasAttribute('data-do') || n.hasAttribute('onclick') || typeof n.onclick === 'function') return true; }
    return false; }
  function blurred(el){ for (var n = el, k = 0; n && k < 4; n = n.parentElement, k++){ if (/blur/.test(getComputedStyle(n).filter || '')) return true; } return false; }
  function bigEnough(el){ var r = el.getBoundingClientRect(); return r.width >= MIN && r.height >= MIN; }
  function mediaLink(a){ return a.tagName === 'A' && isMediaHref(a) && !a.querySelector('img,video'); }
  function ok(el){
    if (!el || el.nodeType !== 1) return false;
    var t = el.tagName;
    if (t === 'A') return mediaLink(el) && !skipZone(el) && !el.hasAttribute('download');
    if (t !== 'IMG' && t !== 'VIDEO') return false;
    if (!srcOf(el) || skipZone(el)) return false;
    if (t === 'VIDEO' && (el.controls || el.__hxv)) return false;
    if (!el.hasAttribute('data-hlb') && interactive(el)) return false;
    return bigEnough(el) && !blurred(el); }
  function item(el){
    if (el.tagName === 'A') { var u = el.getAttribute('data-hlb-src') || el.href;
      return {src: u, kind: el.getAttribute('data-hlb-kind') || (VID_EXT.test(decodeURIComponent(u)) ? 'video' : 'image'), title: el.getAttribute('data-hlb-title') || el.textContent.trim() || nameFrom(u), el: el}; }
    var a = el.closest('a[href]'), own = srcOf(el);
    var full = el.getAttribute('data-hlb-src') || (a && isMediaHref(a) ? (a.getAttribute('data-hlb-src') || a.href) : '') || bigger(own);
    var kind = el.getAttribute('data-hlb-kind') || (el.tagName === 'VIDEO' || VID_EXT.test(decodeURIComponent(full)) ? 'video' : 'image');
    return {src: full, fallback: own !== full ? own : '', kind: kind, poster: el.tagName === 'VIDEO' ? (el.poster || '') : '',
      title: el.getAttribute('data-hlb-title') || el.getAttribute('alt') || el.getAttribute('title') || el.getAttribute('aria-label') || (a && a.title) || nameFrom(full), el: el, card: cardOf(el)}; }
  /* ---------- approve mode helpers ---------- */
  function acts(card){ if (!card || !card.isConnected) return [];
    return Array.prototype.filter.call(card.querySelectorAll('[data-hlb-act]'), function(b){
      return !b.disabled && !b.hidden && b.getAttribute('aria-disabled') !== 'true' && cardOf(b) === card && b.getClientRects().length > 0; }); }
  function cardOf(el){ if (!el || !el.closest) return null;
    var c = el.closest('[data-hlb-card]'); if (c) return c;
    var isAct = el.hasAttribute && el.hasAttribute('data-hlb-act');
    for (var n = el.parentElement, k = 0; n && n !== document.body && k < 8; n = n.parentElement, k++){
      if (isAct ? n.querySelector('[data-hlb-src],img,video') : n.querySelector('[data-hlb-act]')) return n; }
    return null; }
  function mediaOf(card){ if (!card) return null; var m = card.querySelector('[data-hlb-src],img,video'); return m; }
  function refind(it){   // the page re-drew its list after an approval: find the same picture again
    if (it.card && it.card.isConnected) return it.card;
    var k = it.key, hit = null;
    if (k) document.querySelectorAll('[data-hlb-card]').forEach(function(c){ if (!hit && c.getAttribute('data-hlb-card') === k) hit = c; });
    if (!hit) document.querySelectorAll('img,video,[data-hlb-src]').forEach(function(m){ if (hit) return; var s = m.getAttribute('data-hlb-src') || srcOf(m); if (s && (s === it.src || bigger(s) === it.src || s === it.fallback)) hit = cardOf(m); });
    it.card = hit; return hit; }
  function waiting(it){ return !it.done && acts(refind(it)).length > 0; }
  function cands(root, el){
    var seen = {}, out = [];
    Array.prototype.forEach.call(root.querySelectorAll('img,video,a[href]'), function(x){
      if (x !== el && !ok(x)) return; var it = item(x); if (seen[it.src]) return; seen[it.src] = 1; out.push(it); });
    return out; }
  function group(el){
    var gEl = el.closest('[data-hlb-group]'), g = gEl && gEl.getAttribute('data-hlb-group');
    if (g){ var seen = {}, out = [];
      document.querySelectorAll('[data-hlb-group="' + (window.CSS && CSS.escape ? CSS.escape(g) : g) + '"]').forEach(function(box){
        var inner = (box.matches('img,video,a[href]') ? [box] : []).concat(Array.prototype.slice.call(box.querySelectorAll('img,video,a[href]')));
        inner.forEach(function(x){ if (x !== el && !ok(x)) return; var it = item(x); if (!seen[it.src]){ seen[it.src] = 1; out.push(it); } }); });
      if (out.length) return out; }
    for (var n = el.parentElement; n && n !== document.documentElement; n = n.parentElement){
      var c = cands(n, el); if (c.length >= 2 || n === document.body) return c; }
    return [item(el)]; }
  function openFrom(el){ var list = group(el), i = 0; for (var k = 0; k < list.length; k++) if (list[k].el === el){ i = k; break; } open(list, i); }

  /* ---------- the viewer ---------- */
  function open(list, i, opts){
    list = (list || []).filter(function(x){ return x && x.src; }); if (!list.length) return;
    css(); close(true, true);
    var root = mk('div', 'hlb'); root.setAttribute('role', 'dialog'); root.setAttribute('aria-modal', 'true'); root.setAttribute('aria-label', 'Picture and video viewer');
    root.tabIndex = -1; root.setAttribute('data-hn-overlay', ''); root.setAttribute('data-hn-close', '#hlb-x');
    var title = mk('div', 'hlb-t'), pos = mk('div', 'hlb-pos');
    var tab = mk('a', 'hlb-b'); tab.target = '_blank'; tab.rel = 'noopener'; tab.title = 'Open in its own tab'; tab.setAttribute('aria-label', 'Open in its own tab'); tab.textContent = '⤢';
    var x = mk('button', 'hlb-b'); x.type = 'button'; x.id = 'hlb-x'; x.setAttribute('aria-label', 'Close'); x.innerHTML = '✕<span class="hlb-lbl">&nbsp;Close</span>';
    var top = mk('div', 'hlb-top'); top.appendChild(title); top.appendChild(pos); top.appendChild(tab); top.appendChild(x);
    var stage = mk('div', 'hlb-stage');
    var prev = mk('button', 'hlb-nav l', '‹'), next = mk('button', 'hlb-nav r', '›');
    prev.type = next.type = 'button'; prev.setAttribute('aria-label', 'Previous'); next.setAttribute('aria-label', 'Next');
    var bar = mk('div', 'hlb-acts'); bar.hidden = true;
    root.appendChild(top); root.appendChild(stage); root.appendChild(bar);
    list.forEach(function(it){ if (it.card === undefined) it.card = cardOf(it.el); if (it.card && !it.key) it.key = it.card.getAttribute('data-hlb-card') || ''; });
    V = {root: root, list: list, i: 0, back: document.activeElement, media: null, opts: opts || {}, hist: false};
    try { history.pushState({hlb: 1}, ''); V.hist = true; } catch (e){}   // the phone's Back button closes the viewer, not the page (Argus 2026-12-08)
    function clearMedia(){ var m = V.media; if (m && m.tagName === 'VIDEO'){ try { m.pause(); m.removeAttribute('src'); m.load(); } catch (e){} }
      Array.prototype.slice.call(stage.children).forEach(function(c){ if (c !== prev && c !== next) c.remove(); }); V.media = null; }
    function fail(){ var m = mk('div', 'hlb-msg', '⚠️ This one would not open here — try ⤢ to open it in its own tab.'); stage.insertBefore(m, prev); }
    function show(j){
      j = Math.max(0, Math.min(list.length - 1, j)); V.i = j; var it = list[j];
      clearMedia(); title.textContent = it.title || ''; title.title = it.title || '';
      pos.textContent = list.length > 1 ? (j + 1) + ' / ' + list.length : '';
      tab.href = it.src; prev.disabled = j === 0; next.disabled = j === list.length - 1;
      prev.hidden = next.hidden = list.length < 2;
      var m;
      if (it.kind === 'video'){
        m = document.createElement('video'); m.controls = true; m.playsInline = true; m.setAttribute('playsinline', ''); m.preload = 'metadata';
        if (it.poster) m.poster = it.poster;
        m.onerror = function(){ if (it.fallback && m.getAttribute('src') !== it.fallback){ m.src = it.fallback; return; } if (V && V.media === m) fail(); };
        m.src = it.src; stage.insertBefore(m, prev);
        if (window.HermesMedia && HermesMedia.attach) HermesMedia.attach(m);
        if (window.HermesViewer && HermesViewer.wrap){ try { HermesViewer.wrap(m, {item: {id: it.src, name: it.title}, lib: 'lightbox', resumeKey: 'hlb:' + it.src}); } catch (e){} }
        var p = m.play && m.play(); if (p && p.catch) p.catch(function(){});
      } else {
        m = new Image(); m.alt = it.title || ''; m.decoding = 'async'; m.draggable = false;
        m.onerror = function(){ if (it.fallback && m.getAttribute('src') !== it.fallback){ m.src = it.fallback; return; } if (V && V.media === m){ m.remove(); fail(); } };
        m.src = it.src; stage.insertBefore(m, prev); }
      V.media = m;
      drawActs(it);
      [j - 1, j + 1].forEach(function(k){ var n = list[k]; if (n && n.kind !== 'video'){ var pi = new Image(); pi.src = n.src; } }); }
    function nextWaiting(from){ for (var d = 1; d <= list.length; d++){ var k = (from + d) % list.length; if (waiting(list[k])) return k; } return -1; }
    function drawActs(it){
      bar.innerHTML = ''; var real = acts(refind(it));
      if (!real.length){ bar.hidden = !list.some(function(x){ return x.card; });
        if (!bar.hidden) bar.appendChild(mk('div', 'hlb-wait', list.some(waiting) ? 'Done with this one · ‹ › for the others' : '✅ Nothing left to approve here')); return; }
      bar.hidden = false;
      real.forEach(function(b){
        var lbl = b.getAttribute('data-hlb-act') || b.getAttribute('aria-label') || b.textContent.trim();
        var c = mk('button', 'hlb-b ' + (b.getAttribute('data-hlb-act-kind') || (/^(✕|✗|❌|👎|🗑|reject|no\b|skip|redo|discard|delete)/i.test(lbl) ? 'no' : 'ok')), lbl);
        c.type = 'button';
        c.addEventListener('click', function(e){ e.stopPropagation(); var at = V.i;
          b.__hlbPass = true; try { b.click(); } finally { b.__hlbPass = false; }
          c.disabled = true;
          list.forEach(function(x){ if (x === list[at] || (b.hasAttribute('data-hlb-set') && x.card === list[at].card)) x.done = true; });   // one decision per item (per set) per visit
          setTimeout(function(){ if (!V) return;
            var k = nextWaiting(at); if (k < 0){ close(); return; } show(k); }, 450); });
        bar.appendChild(c); });
      var left = list.filter(waiting).length;
      if (list.length > 1) bar.appendChild(mk('div', 'hlb-wait', left + ' waiting · ‹ › to look first')); }
    V.show = show;
    stage.appendChild(prev); stage.appendChild(next);
    prev.addEventListener('click', function(e){ e.stopPropagation(); show(V.i - 1); });
    next.addEventListener('click', function(e){ e.stopPropagation(); show(V.i + 1); });
    x.addEventListener('click', function(){ close(); });
    stage.addEventListener('click', function(e){ if (e.target === stage) close(); });
    var sx = null, sy = null;
    stage.addEventListener('touchstart', function(e){ if (e.touches.length !== 1 || e.target.closest('.hxv-bar,.hxv-panel')){ sx = null; return; } sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, {passive: true});
    stage.addEventListener('touchend', function(e){ if (sx === null) return; var t = e.changedTouches[0], dx = t.clientX - sx, dy = t.clientY - sy; sx = null;
      if (window.visualViewport && visualViewport.scale > 1.05) return;   // pinch-zoomed in: let the finger pan
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) show(V.i + (dx < 0 ? 1 : -1)); }, {passive: true});
    var host = null; try { host = document.querySelector('dialog:modal'); } catch (e){}   // a modal dialog sits in the top layer: open inside it
    (host || document.body).appendChild(root); document.body.classList.add('hlb-lock');
    try { root.focus({preventScroll: true}); } catch (e){ root.focus(); }
    show(i || 0); }
  function close(quiet, fromPop){
    if (!V) return; var v = V; V = null;
    if (v.hist && !fromPop){ try { if (history.state && history.state.hlb) history.back(); } catch (e){} }
    if (v.media && v.media.tagName === 'VIDEO'){ try { v.media.pause(); } catch (e){} }
    v.root.remove(); document.body.classList.remove('hlb-lock');
    if (!quiet && v.back && v.back.focus && v.back.isConnected){ try { v.back.focus({preventScroll: true}); } catch (e){} } }

  window.addEventListener('popstate', function(){ if (V) close(false, true); });
  document.addEventListener('keydown', function(e){
    if (!V) return; var t = e.target && e.target.tagName;
    if (t === 'INPUT' || t === 'TEXTAREA' || t === 'SELECT') return;
    if (e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); close(); }
    else if (e.key === 'ArrowLeft'){ e.preventDefault(); e.stopPropagation(); V.show(V.i - 1); }
    else if (e.key === 'ArrowRight'){ e.preventDefault(); e.stopPropagation(); V.show(V.i + 1); } }, true);

  /* ---------- auto: every page, every picture/video ---------- */
  function vis(n){ return !n.hidden && n.getClientRects().length > 0 && getComputedStyle(n).display !== 'none' && getComputedStyle(n).visibility !== 'hidden'; }
  function sig(){   // what the page shows besides us — if this changes on a tap, the page opened its own viewer and we step aside
    var c = 0; document.querySelectorAll('[data-hn-overlay],dialog[open],[aria-modal="true"],[role="dialog"]').forEach(function(n){ if (!n.closest('.hlb') && vis(n)) c++; });
    return c + '|' + document.body.style.overflow + '|' + document.documentElement.style.overflow + '|' + location.href; }
  function target(e){ var t = e.target; if (!t || t.nodeType !== 1) return null;
    var m = t.closest('img,video'); if (m) return m;
    var a = t.closest('a[href]'); if (a && mediaLink(a)) return a;
    return null; }
  document.addEventListener('click', function(e){ BEFORE = (V || e.button !== 0) ? null : sig(); }, true);
  document.addEventListener('click', function(e){
    if (V || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    var el = target(e); if (!el || !ok(el)) return;
    if (el.tagName === 'A'){ if (e.defaultPrevented) return; e.preventDefault(); openFrom(el); return; }
    var a = el.closest('a[href]'); if (a && isMediaHref(a)){ if (e.defaultPrevented) return; e.preventDefault(); openFrom(el); return; }
    if (e.defaultPrevented) return;
    var before = BEFORE, sel = window.getSelection && String(window.getSelection());
    if (sel) return;
    setTimeout(function(){
      if (V || before === null || sig() !== before || !el.isConnected) return;
      openFrom(el);
      var mine = V, t0 = Date.now();   // a page that opens its own viewer a moment later (after a fetch) wins: we close quietly
      (function watch(){ if (V !== mine || !V) return; if (sig() !== before){ close(true); return; } if (Date.now() - t0 < 900) setTimeout(watch, 150); })(); }, 0); });
  /* pictures that can be enlarged show it */
  document.addEventListener('pointerover', function(e){ var el = e.target; if (el && (el.tagName === 'IMG' || el.tagName === 'VIDEO') && !el.style.cursor && ok(el)) el.style.cursor = 'zoom-in'; }, {passive: true});

  /* approve mode: a tagged approval pressed outside the viewer opens the viewer on its item first */
  function itemsFor(cards){ var out = [], seen = {};
    cards.forEach(function(c){   /* SETMODE: data-hlb-set → every picture in the card, one shared approval */
      var ms = c.querySelector('[data-hlb-act][data-hlb-set]') ? Array.prototype.slice.call(c.querySelectorAll('img,video')).filter(function(m){ return !m.closest('[data-hlb-act]') && srcOf(m); }) : [mediaOf(c)];
      ms.forEach(function(m){ if (!m) return; var it = item(m); it.card = c; it.key = c.getAttribute('data-hlb-card') || '';
        if (!seen[it.src]){ seen[it.src] = 1; out.push(it); } }); }); return out; }
  function siblingsOf(card){   /* SIBLINGS2: cards in the same list = same parent (or same grandparent for wrapped cards) */
    var all = Array.prototype.map.call(document.querySelectorAll('[data-hlb-act]'), cardOf).filter(function(c, i, a){ return c && a.indexOf(c) === i; });
    var like = function(c){ return c.tagName === card.tagName && c.className === card.className; };   // same kind of card
    all = all.filter(like);
    var p = card.parentElement, sib = all.filter(function(c){ return c.parentElement === p; });
    if (sib.length > 1) return sib;
    var g = p && p.parentElement, cous = all.filter(function(c){ return c.parentElement && c.parentElement.parentElement === g && c.parentElement !== g; });
    if (g && g !== document.body && cous.length > 1) return cous;
    return [card]; }
  function review(root, startCard){
    var cards = startCard ? siblingsOf(startCard) : Array.prototype.map.call((root || document).querySelectorAll('[data-hlb-act]'), cardOf).filter(function(c, i, a){ return c && a.indexOf(c) === i; });
    var list = itemsFor(cards); if (!list.length) return false;
    var i = 0; if (startCard){ for (var k = 0; k < list.length; k++) if (list[k].card === startCard){ i = k; break; } }
    else { for (var j = 0; j < list.length; j++) if (waiting(list[j])){ i = j; break; } }
    open(list, i); return true; }
  document.addEventListener('click', function(e){
    var b = e.target && e.target.closest && e.target.closest('[data-hlb-act]');
    if (!b || b.__hlbPass || b.closest('.hlb') || b.hasAttribute('data-hlb-blind')) return;
    var card = cardOf(b); if (!card || !mediaOf(card)) return;   // nothing to look at: the button acts as before
    e.preventDefault(); e.stopImmediatePropagation(); review(null, card); }, true);

  window.HermesLightbox = {open: open, openFrom: openFrom, review: review, close: function(){ close(); }, isOpen: function(){ return !!V; }, qualifies: ok};
})();

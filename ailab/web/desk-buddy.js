/* 🎭 Desk buddy chip (Eidolon, Scott 2026-12-02): "make this creation capability one of the options when viewing a piece
   of media from any studio or connected app such as Iris or ailab. even in settings when i preview a test image".
   Loaded on every Hermes page by hermes-nav.js (and copied into the AI Lab as /desk-buddy.js). Point at, or tap, any
   picture or video big enough to be "a piece of media" → a 🎭 chip appears on its corner → a small sheet:
     ➕ Add to buddy queue  the biggest character, your words (pictures) → into the 🧵 build line (one at a time); keep
                    browsing and adding — each one goes on the desk to test when done (2026-12-03, was ⚡ Quick make)
     ✋ Pick + edit  opens Media ▸ 🎭 Desk buddy with it loaded, to tap the character / props and plan the beats
   Hermes pages send the file itself (fetched here, same sign-in). Other apps (AI Lab) pass the address and Hermes fetches
   it from this computer. Opt out on an element with data-no-buddy. window.HermesBuddy.offer(src, kind) opens the sheet. */
(function () {
  'use strict';
  if (window.HermesBuddy || /\/eidolon(\.html)?$/.test(location.pathname)) return;   // not on its own page
  var BASE = (window.HERMES_BUDDY_BASE || '').replace(/\/$/, '');            // '' = this Hermes origin
  var REMOTE = !!BASE && BASE !== location.origin;
  var MIN_W = 140, MIN_H = 100;
  var TILE_MIN = 64;   // 2026-12-02 live: album tiles are 114 px — a library tile (…?thumb= / data-buddy-src) gets the chip from 64 px
  var chip, sheet, cur = null, hideT = 0, OWNER = REMOTE;                   // partners never see the chip (the API is owner-only too)
  if (!REMOTE) fetch('/api/owner/status', { credentials: 'same-origin' }).then(function (r) { OWNER = r.ok; }, function () {});

  function css() {
    if (document.getElementById('hdb-css')) return;
    var s = document.createElement('style'); s.id = 'hdb-css';
    s.textContent =
      '#hdb-chip{position:fixed;z-index:2147483000;min-width:48px;min-height:48px;padding:0 12px;border-radius:24px;border:2px solid #c9a35a;' +
      'background:#0d1520;color:#e8dfc8;font:1.062rem/1 Georgia,serif;display:none;align-items:center;gap:6px;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.45)}' +
      '#hdb-chip:focus-visible{outline:3px solid #c9a35a;outline-offset:2px}' +
      '#hdb-sheet{border:2px solid #3a4756;border-radius:16px;background:#16202c;color:#e8dfc8;font:1.062rem/1.5 Georgia,serif;padding:16px;' +
      'width:min(460px,94vw);max-height:90vh;overflow:auto}#hdb-sheet::backdrop{background:rgba(0,0,0,.55)}' +
      '#hdb-sheet h2{margin:0 0 8px;font-size:1.312rem}#hdb-sheet img,#hdb-sheet video{max-width:100%;max-height:200px;border-radius:10px;display:block;margin:0 auto 10px;' +
      'background:repeating-conic-gradient(#2a3644 0 25%,#1e2a37 0 50%) 0 0/16px 16px}' +
      '#hdb-sheet label{display:block;margin:8px 0 4px;color:#b5ad98}#hdb-sheet textarea,#hdb-sheet input{width:100%;box-sizing:border-box;font:1.062rem Georgia,serif;' +
      'background:#0d1520;color:#e8dfc8;border:2px solid #3a4756;border-radius:10px;padding:8px}' +
      '#hdb-sheet .row{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}#hdb-sheet button{min-height:48px;padding:0 14px;border-radius:12px;font:1.062rem Georgia,serif;' +
      'border:2px solid #3a4756;background:#1e2a37;color:#e8dfc8;cursor:pointer;flex:1}#hdb-sheet button.go{background:#c9a35a;color:#14110a;border-color:#c9a35a}' +
      '#hdb-sheet .msg{margin-top:10px;min-height:1.5em;color:#b5ad98}';
    (document.head || document.documentElement).appendChild(s);
  }

  function ok(el) {
    if (!el || (el.tagName !== 'IMG' && el.tagName !== 'VIDEO')) return false;
    if (el.closest && el.closest('[data-no-buddy],#hdb-sheet,#hdb-chip')) return false;
    var r = el.getBoundingClientRect();
    var src = el.currentSrc || el.src || '';
    var tile = /[?&]thumb(nail)?=/.test(src) || !!(el.closest && el.closest('[data-buddy-src]'));
    if (tile ? (r.width < TILE_MIN || r.height < TILE_MIN) : (r.width < MIN_W || r.height < MIN_H)) return false;
    return !!src && !/\.svg(\?|$)/i.test(src) && !/^data:image\/svg/i.test(src);
  }

  function place(el) {
    css();
    if (!chip) {
      chip = document.createElement('button'); chip.id = 'hdb-chip'; chip.type = 'button';
      chip.setAttribute('data-do', 'ui.desk_buddy'); chip.setAttribute('data-ui', 'desk-buddy-chip');
      chip.setAttribute('aria-label', 'Make a desk buddy from this'); chip.innerHTML = '🎭 <span>Desk buddy</span>';
      chip.addEventListener('click', function (e) {
        e.preventDefault(); e.stopPropagation(); if (!cur) return;
        var el = cur, t = target(el);
        if (t.kind) { offer(t.src, t.kind, t.preview); return; }
        kindOf(t.src).then(function (k) { offer(t.src, k, t.preview); });   // a tile's full file: video or picture?
      });
      chip.addEventListener('pointerenter', function () { clearTimeout(hideT); });
      chip.addEventListener('pointerleave', soon);
      document.body.appendChild(chip);
    }
    cur = el;
    var r = el.getBoundingClientRect();
    chip.querySelector('span').hidden = r.width < 150;               // small tile: just the 🎭 (still a 48 px target)
    chip.style.display = 'flex';
    chip.style.top = Math.max(4, r.top + (r.width < 150 ? 4 : 8)) + 'px';
    chip.style.left = Math.max(4, Math.min(innerWidth - chip.offsetWidth - 4, r.right - chip.offsetWidth - 8)) + 'px';
    clearTimeout(hideT);
  }
  function hide() { if (chip) chip.style.display = 'none'; cur = null; }

  /* 2026-12-02 live: a Web Harvest video tile is a small preview picture (…file?id=…&thumb=1) — the chip made a still
     from the 19 KB thumbnail. Now: a page can name the real file (data-buddy-src / data-buddy-kind on the element or a
     parent), else a ?thumb= address is swapped for the full file and its type asked from the server. */
  function target(el) {
    var src = el.currentSrc || el.src || '', box = el.closest && el.closest('[data-buddy-src]');
    if (box) return { src: box.getAttribute('data-buddy-src'), kind: box.getAttribute('data-buddy-kind') || '', preview: src };
    if (el.tagName === 'VIDEO') return { src: src, kind: 'video', preview: src };
    try {
      var u = new URL(src, location.href);
      if (u.searchParams.has('thumb') || u.searchParams.has('thumbnail')) {
        u.searchParams.delete('thumb'); u.searchParams.delete('thumbnail');
        return { src: u.href, kind: '', preview: src };
      }
    } catch (e) {}
    return { src: src, kind: 'picture', preview: src };
  }
  function kindOf(src) {
    return fetch(src, { method: 'GET', headers: { Range: 'bytes=0-0' }, credentials: 'same-origin' }).then(function (r) {
      var ct = r.headers.get('content-type') || '';
      try { r.body && r.body.cancel && r.body.cancel(); } catch (e) {}
      return /^video\//.test(ct) ? 'video' : 'picture';
    }).catch(function () { return 'picture'; });
  }
  function soon(ms) { clearTimeout(hideT); hideT = setTimeout(hide, typeof ms === 'number' ? ms : 700); }

  document.addEventListener('pointerover', function (e) {
    if (e.pointerType === 'touch') return;
    var t = e.target; if (OWNER && ok(t)) place(t);
  }, true);
  document.addEventListener('pointerout', function (e) { if (e.target === cur && e.relatedTarget !== chip) soon(); }, true);
  document.addEventListener('pointerdown', function (e) {                    // phones: a tap shows the chip for 5 s
    if (e.pointerType !== 'touch') return;
    var t = e.target; if (OWNER && ok(t)) { place(t); soon(5000); }
  }, true);
  addEventListener('scroll', function () { if (cur) hide(); }, true);

  function api(path, opts) {
    return fetch((REMOTE ? BASE : '') + '/api/eidolon/' + path, Object.assign({ credentials: 'same-origin' }, opts || {}))
      .then(function (r) { return r.json().then(function (j) { if (!r.ok || !j.ok) throw new Error(j.error || ('HTTP ' + r.status)); return j; }); });
  }
  function nameOf(src) { try { return decodeURIComponent(new URL(src, location.href).pathname.split('/').pop()) || 'media'; } catch (e) { return 'media'; } }

  function importIt(src, kind) {
    var u = new URL(src, location.href), abs = u.href;
    if (REMOTE) return Promise.reject(new Error('remote'));
    /* 2026-12-03 "work with these larger files": a file Hermes serves is picked up by Hermes itself, by its path —
       no download into the browser and back, no 400 MB limit. The old way stays as the fallback. */
    var json = { method: 'POST', headers: { 'Content-Type': 'application/json' } };
    if (u.origin === location.origin && !/^blob:/.test(src))
      return api('import_url', Object.assign({ body: JSON.stringify({ hermes_path: u.pathname + u.search, name: nameOf(abs), source: location.pathname }) }, json))
        .catch(function () { return viaBrowser(abs, kind); });
    return viaBrowser(abs, kind);
  }
  function viaBrowser(abs, kind) {
    return fetch(abs, { credentials: 'same-origin' }).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); })
      .then(function (b) {
        var n = nameOf(abs); if (!/\.\w{2,4}$/.test(n)) n += (kind === 'video' ? '.mp4' : '.png');
        return api('import?name=' + encodeURIComponent(n) + '&source=' + encodeURIComponent(location.pathname), { method: 'POST', body: b });
      })
      .catch(function () {                                                    // cross-origin media: Hermes fetches it on this computer
        return api('import_url', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: abs, source: location.pathname }) });
      });
  }
  function studioUrl(q) { return (REMOTE ? BASE : '') + '/studio/media?tool=buddy&' + q; }

  function offer(src, kind, preview) {
    if (!src) return;
    preview = preview || src;
    css(); hide();
    if (!sheet) {
      sheet = document.createElement('dialog'); sheet.id = 'hdb-sheet'; sheet.setAttribute('closedby', 'any'); sheet.setAttribute('aria-labelledby', 'hdb-t');
      document.body.appendChild(sheet);
      if (!('closedBy' in HTMLDialogElement.prototype)) sheet.addEventListener('click', function (e) {
        if (e.target !== sheet) return; var r = sheet.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) sheet.close();
      });
    }
    var pic = kind !== 'video';
    sheet.innerHTML = '<h2 id="hdb-t">🎭 Desk buddy</h2>' +
      (pic || preview !== src ? '<img alt="" src="' + preview.replace(/"/g, '&quot;') + '">' : '<video muted autoplay loop playsinline src="' + src.replace(/"/g, '&quot;') + '"></video>') +
      (pic ? '' : '<p style="margin:0 0 6px">🎬 <b>Video</b> — the character acts out the clip itself (up to 5 min).</p>') +
      '<p style="margin:0">A looping, see-through character for your screen.</p>' +
      (pic ? '<label for="hdb-w">What should it do? (empty = a still buddy)</label><textarea id="hdb-w" rows="2" maxlength="600" placeholder="e.g. munches the carrot, then tips his hat and takes it off"></textarea>' +
             '<label for="hdb-p">Things it holds or wears (comma)</label><input id="hdb-p" placeholder="e.g. carrot, hat, shirt">' : '') +
      '<label for="hdb-c">Characters, if more than one (comma — they interact)</label><input id="hdb-c" placeholder="e.g. Rabbit, Duck, Hunter">' +
      '<div class="row"><button type="button" class="go" data-do="ui.desk_buddy_quick" data-k="quick">➕ Add to buddy queue</button>' +
      '<button type="button" data-do="ui.desk_buddy_edit" data-k="edit">✋ Pick + edit</button>' +
      '<button type="button" data-do="ui.desk_buddy_close" data-k="close">Close</button></div><div class="msg" role="status"></div>';
    var msg = sheet.querySelector('.msg');
    sheet.querySelector('.row').onclick = function (e) {
      var k = e.target && e.target.getAttribute('data-k'); if (!k) return;
      if (k === 'close') { sheet.close(); return; }
      var words = pic ? sheet.querySelector('#hdb-w').value.trim() : '';
      var props = pic ? sheet.querySelector('#hdb-p').value.split(',').map(function (x) { return x.trim(); }).filter(Boolean) : [];
      var cast = sheet.querySelector('#hdb-c').value.split(',').map(function (x) { return x.trim(); }).filter(Boolean);
      if (REMOTE) { open(studioUrl('src=' + encodeURIComponent(new URL(src, location.href).href) + (k === 'quick' ? '&quick=1&prompt=' + encodeURIComponent(words) + '&props=' + encodeURIComponent(props.join(',')) + '&cast=' + encodeURIComponent(cast.join(',')) : '')), '_blank'); sheet.close(); return; }
      msg.textContent = '⏳ Sending…';
      importIt(src, kind).then(function (j) {
        var id = j.buddy.id;
        if (k === 'edit') { (window.top || window).location.href = studioUrl('buddy=' + id); return; }
        if (j.existing && (j.buddy.state === 'ready' || j.buddy.locked)) {   // already made → nothing to build again
          msg.innerHTML = '✅ You already have this one (“' + j.buddy.name.replace(/</g, '&lt;') + '”). <a href="' + studioUrl('buddy=' + id) + '" target="_top" style="color:#c9a35a">Open it</a>'; return;
        }
        var body = { id: id, prompt: words, cast: cast, props: props.map(function (n) { return { name: n }; }) };
        return api('save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
          .then(function () { return api('queue', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: id }) }); })
          .then(function (q) {
            var L = q.line || {}, pos = (L.next || []).map(function (b) { return b.id; }).indexOf(id);
            msg.innerHTML = (L.now && L.now.id === id ? '⏳ Building it now' : '🧵 In the build line' + (pos >= 0 ? ' (#' + (pos + 1) + ')' : '')) +
              ' — keep browsing; it goes on your desk to test when done. <a href="' + studioUrl('buddy=' + id) + '" target="_top" style="color:#c9a35a">Build line</a>';
          });
      }).catch(function (e) { msg.textContent = '⚠ ' + (e.message || e); });
    };
    sheet.showModal();
  }

  window.HermesBuddy = { offer: offer, target: target };
})();

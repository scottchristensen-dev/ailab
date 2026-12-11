/* 📥 hermes-upnext.js — right-click any video or song → ▶ Add to Up Next in Agora (Scott 2026-12-10).
   "I need right click capabilities built into Hermes and the AI Lab, etc so I can right click and add to que from any
   of those systems like Drive."

   One file, two homes: Hermes loads it from hermes-nav.js (posts to /api/drive/upnext), the AI Lab from lab-nav.js
   (posts to its own /api/agora/upnext, which calls the same Hermes code). It finds what was right-clicked:
     data-upnext="<path>" or data-path="<path>" on a card (a folder too, with data-upnext-folder)
     a <video>/<audio> under the pointer (even under an overlay)
     a link to a media file or a Hermes file route (/api/drive/file, /api/harvest/lib/file, ?path=…)
   …and shows a small menu. Pages that draw their own right-click menu keep it — they can add ours with
   HermesUpNext.items(el) → [[label, fn], …]. Shift+right-click always gives the browser's own menu. */
(function(){
  if (window.HermesUpNext) return;
  var me = document.currentScript;
  var EP = (me && me.dataset.ep) || '/api/drive/upnext';
  var SRC = (me && me.dataset.src) || (EP.indexOf('/api/agora/') === 0 ? 'ailab' : 'hermes');
  var MX = /\.(mp4|m4v|mkv|webm|mov|avi|wmv|flv|ts|m2ts|mpe?g|3gp|ogv|mp3|m4a|flac|ogg|opus|wav|aac)$/i;
  var ROUTES = /^\/api\/(drive\/(file|mfile)|harvest\/lib\/file)$/;

  function rel(u){ try { var x = new URL(u, location.href); return x.origin === location.origin ? x.pathname + x.search : ''; } catch(e) { return ''; } }
  function qv(u){ try { var x = new URL(u, location.href), p = ['path', 'p', 'f', 'file'];
    for (var i = 0; i < p.length; i++) { var v = x.searchParams.get(p[i]); if (v) return v; } } catch(e) {} return ''; }
  function mediaUrl(u){
    var r = rel(u); if (!r) return '';
    var path = r.split('?')[0], v = qv(u);
    if (MX.test(path) || (v && MX.test(v)) || ROUTES.test(path)) return r;
    return '';
  }
  function fromEl(t){
    if (!t || !t.closest) return null;
    var c = t.closest('[data-upnext],[data-path]');
    if (c) {
      var p = c.getAttribute('data-upnext') || c.getAttribute('data-path') || '';
      if (/^[\/~]/.test(p) && (MX.test(p) || c.hasAttribute('data-upnext-folder'))) return {paths: [p], name: c.getAttribute('data-name') || ''};
    }
    var m = t.closest('video,audio');
    if (m) {
      var s = m.currentSrc || m.getAttribute('src') || (m.querySelector('source') || {}).src || '';
      var r = s && !/^(blob|data):/.test(s) ? rel(s) : '';
      if (r) return {urls: [r]};
    }
    var a = t.closest('a[href]');
    if (a) { var u = mediaUrl(a.getAttribute('href')); if (u) return {urls: [u]}; }
    return null;
  }
  function find(e){
    var hit = fromEl(e.target);
    if (hit || !document.elementsFromPoint) return hit;
    var all = document.elementsFromPoint(e.clientX, e.clientY);        // a video under a play overlay / caption
    for (var i = 0; i < all.length && i < 8; i++) { if (/^(VIDEO|AUDIO)$/.test(all[i].tagName)) { hit = fromEl(all[i]); if (hit) return hit; } }
    return null;
  }

  // ---- send
  function send(what, first){
    var body = {first: !!first, src: SRC};
    if (what.paths) body.paths = what.paths;
    if (what.urls) body.urls = what.urls;
    if (what.ids) body.ids = what.ids;
    return fetch(EP, {method: 'POST', credentials: 'same-origin', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)})
      .then(function(r){ return r.json().catch(function(){ return {ok: false, error: 'HTTP ' + r.status}; }); })
      .then(function(d){
        if (!d || d.ok === false) { say('⚠ ' + ((d && d.error) || 'Agora could not take that')); return d; }
        var n = d.n || 0;
        say((first ? '⏭ ' : '＋ ') + n + (n === 1 ? ' video' : ' videos') + (first ? ' play next in Agora' : ' went in Agora’s ▶ Up Next') +
            (d.agora === false ? ' — they go in when Agora opens' : ''));
        return d;
      }).catch(function(e){ say('⚠ ' + (e && e.message || e)); });
  }

  // ---- look (follows the page's own colours when it has them)
  var css = document.createElement('style');
  css.textContent = '#hupMenu{position:fixed;z-index:2147483000;min-width:240px;background:var(--card,var(--bg2,#17212c));color:var(--text,var(--fg,#e8dfc8));' +
    'border:1px solid var(--line,#3a4a5a);border-radius:12px;padding:6px;box-shadow:0 8px 28px rgba(0,0,0,.35);font:17px/1.3 system-ui,sans-serif}' +
    '#hupMenu button{display:block;width:100%;min-height:44px;text-align:left;background:none;border:0;border-radius:8px;color:inherit;font:inherit;padding:8px 12px;cursor:pointer}' +
    '#hupMenu button:hover,#hupMenu button:focus{background:var(--hover,rgba(194,162,78,.18));outline:none}' +
    '#hupMenu .hint{font-size:14px;opacity:.7;padding:4px 12px 2px}' +
    '#hupToast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:2147483001;max-width:92vw;background:var(--card,#17212c);' +
    'color:var(--text,#e8dfc8);border:1px solid var(--line,#3a4a5a);border-radius:12px;padding:12px 16px;font:17px/1.3 system-ui,sans-serif;box-shadow:0 8px 28px rgba(0,0,0,.35)}';
  (document.head || document.documentElement).appendChild(css);

  var toastT = 0;
  function say(t){
    var el = document.getElementById('hupToast');
    if (!el) { el = document.createElement('div'); el.id = 'hupToast'; el.setAttribute('role', 'status'); document.body.appendChild(el); }
    el.textContent = t; el.style.display = 'block';
    clearTimeout(toastT); toastT = setTimeout(function(){ el.style.display = 'none'; }, 4500);
  }
  function close(){ var m = document.getElementById('hupMenu'); if (m) m.remove(); }
  function items(what){
    return [['▶ Add to Up Next (Agora)', function(){ send(what, false); }],
            ['⏭ Play next in Agora', function(){ send(what, true); }]];
  }
  function menu(x, y, what){
    close();
    var m = document.createElement('div'); m.id = 'hupMenu'; m.setAttribute('role', 'menu');
    items(what).forEach(function(it){
      var b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'menuitem'); b.textContent = it[0];
      b.onclick = function(){ close(); it[1](); }; m.appendChild(b);
    });
    var h = document.createElement('div'); h.className = 'hint'; h.textContent = 'Shift + right-click = the normal menu'; m.appendChild(h);
    document.body.appendChild(m);
    m.style.left = Math.max(4, Math.min(x, innerWidth - m.offsetWidth - 8)) + 'px';
    m.style.top = Math.max(4, Math.min(y, innerHeight - m.offsetHeight - 8)) + 'px';
    var f = m.querySelector('button'); if (f) f.focus();
  }

  document.addEventListener('contextmenu', function(e){
    if (e.shiftKey || e.defaultPrevented) return;           // the browser's menu, or the page's own
    var what = find(e);
    if (!what) return;
    e.preventDefault();
    menu(e.clientX, e.clientY, what);
  });
  document.addEventListener('click', function(e){ if (!e.target.closest || !e.target.closest('#hupMenu')) close(); }, true);
  document.addEventListener('keydown', function(e){ if (e.key === 'Escape') close(); });
  addEventListener('scroll', close, true);
  addEventListener('resize', close);

  window.HermesUpNext = {
    send: send,                                            // HermesUpNext.send({paths|urls|ids}, first)
    find: function(el){ return fromEl(el); },
    items: function(el){ var w = fromEl(el); return w ? items(w) : []; }   // for pages with their own menu
  };
})();

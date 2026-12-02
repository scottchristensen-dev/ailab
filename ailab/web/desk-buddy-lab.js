/* 🎭 Desk buddy chip in the AI Lab (Scott 2026-12-02: "make this creation capability one of the options when viewing a
   piece of media from any studio or connected app such as Iris or ailab"). Connected mode only: reads hermes_url from
   /api/state, then loads the same chip Hermes uses (/desk-buddy.js — a copy of hermes/.../web/desk-buddy.js) pointed at
   Hermes. The chip opens Hermes ▸ Media ▸ 🎭 Desk buddy with the picture's address; Hermes fetches it from this computer. */
(function () {
  if (window.HermesBuddy || document.getElementById('hdb-js')) return;
  fetch('/api/state', { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (j) {
    if (!j || !j.hermes_url) return;
    window.HERMES_BUDDY_BASE = String(j.hermes_url).replace(/\/$/, '');
    var s = document.createElement('script'); s.id = 'hdb-js'; s.src = '/desk-buddy.js'; s.defer = true;
    (document.head || document.documentElement).appendChild(s);
  }).catch(function () {});
})();

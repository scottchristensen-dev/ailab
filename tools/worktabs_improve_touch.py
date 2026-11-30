#!/usr/bin/env python3
"""🗂 Work tabs on 🛠 Improve — Argus touch test (TOUCH_TEST_STANDARD, 2026-11-30). $0 — no model is called.

Waits for the phone (Argus lease), opens /improve in the phone's Chrome with 2 of your Improve chats + 1 Guided chat as
open tabs (seeded on gandalf, your own tabs put back at the end), then: the strip shows right under the header, tabs ≥ 44 px,
17 px text, no sideways scroll, 📚 reachable → tap an Improve tab = that chat opens in place → tap the Guided tab = the
phone goes to /guided?chat=… → no console errors.
Run on gandalf:   python3 ~/ailab/tools/worktabs_improve_touch.py      Pictures: ~/hermes-data/_tmp/touch-worktabs-improve/"""
from __future__ import annotations

import atexit
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import worktabs_touch as WT                          # noqa: E402  (lease wait + screen-dump fallback)

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-worktabs-improve"
URL = GT.URL.replace("/guided", "/improve")
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GT.tap
POST = "fetch('/api/guided/worktabs',{method:'POST',headers:{'Content-Type':'application/json'},body:%s}).then(r=>r.json())"


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    if not WT.wait_for_phone():
        check("phone free", False, "busy for 2 h")
        return GT.report()
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    if not check("phone answers", GT.TG._argus_up()):
        return GT.report()
    GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", URL, "com.android.chrome", timeout=20)
    time.sleep(6)
    for i in range(6):
        try:
            GT.forward(); GT.cdp.goto(URL, url_hint="8850"); break
        except OSError:
            if i == 5:
                raise
            time.sleep(5)
    time.sleep(3)
    if not check("Improve open", wait_for("location.pathname==='/improve' && !!document.getElementById('msgin')", 30), ev("location.href")):
        return GT.report()
    try:
        check("page area found on screen", WT._top() > 0, WT._TOP[0])
    except RuntimeError as e:
        check("page area found on screen", False, str(e))
        return GT.report()
    if not check("work-tabs.js loaded", wait_for("!!window.WorkTabs && !!window.WTABS", 15)):
        return GT.report()

    idx = ev("fetch('/api/guided/index').then(r=>r.json()).then(d=>d.chats.map(c=>[c.id,c.store,c.at]))")
    rows = sorted([r for r in (idx or []) if isinstance(r, list)], key=lambda r: -float(r[2] or 0))
    imp = [r[0] for r in rows if r[1] in ("labchat", "improve")][:2]
    gid = [r[0] for r in rows if r[1] == "lab"][:1]
    if not check("2 Improve chats + 1 Guided chat", len(imp) == 2 and len(gid) == 1, (imp, gid)):
        return GT.report()
    srv0 = ev("fetch('/api/guided/worktabs').then(r=>r.json())")
    saved = ev("[localStorage.getItem('ailab.worktabs'), localStorage.getItem('chat.id')]")
    if isinstance(srv0, dict) and srv0.get("rev") is not None:
        lab0 = [t for t in srv0.get("tabs", []) if t.get("store") != "rchat"]
        atexit.register(lambda: ev((POST % json.dumps(json.dumps({"app": "lab", "tabs": lab0, "sets": srv0.get("sets", [])})))
                                   + ".then(()=>{location.href='about:blank'; return 1})"))   # restore, then leave the Lab page
    if isinstance(saved, list):                         # (atexit runs last-in first: local list first, gandalf + leave after)
        atexit.register(lambda: ev("localStorage.setItem('ailab.worktabs', " + json.dumps(saved[0] or "[]") + "), 1"))
    tabs = [{"id": imp[0], "store": "labchat"}, {"id": imp[1], "store": "labchat"}, {"id": gid[0], "store": "lab"}]
    ev(POST % json.dumps(json.dumps({"app": "lab", "tabs": tabs})))
    ev("localStorage.setItem('ailab.worktabs', " + json.dumps(json.dumps([dict(t, seen=time.time()) for t in tabs])) + "); location.reload(); 1")
    time.sleep(2)
    if not check("strip shows", wait_for("!!window.WTABS && !document.getElementById('wt-strip').hidden && document.querySelectorAll('.wt-tab').length>=3", 30),
                 ev("document.querySelectorAll('.wt-tab').length")):
        shot("00-nostrip")
        return GT.report()
    ev("window.__errs=[]; addEventListener('error',e=>__errs.push(String(e.message))); addEventListener('unhandledrejection',e=>__errs.push(String(e.reason))); 1")
    shot("01-strip")
    lay = ev("""(()=>{const s=document.getElementById('wt-strip'), b=s.getBoundingClientRect();
      const small=[...s.querySelectorAll('.wt-tab,.wt-x,.wt-sets')].filter(e=>{const r=e.getBoundingClientRect();return r.height<44||r.width<44}).map(e=>e.className);
      return {top: Math.round(b.top + scrollY), hdr: Math.round(document.querySelector('header').getBoundingClientRect().height),
              w: innerWidth, sw: document.documentElement.scrollWidth, small, sets: !!s.querySelector('.wt-sets'),
              font: parseFloat(getComputedStyle(s.querySelector('.wt-tab')).fontSize)}})()""")
    ok = isinstance(lay, dict)
    check("strip right under the header", ok and lay["top"] <= lay["hdr"] + 4, lay)
    check("no sideways page scroll", ok and lay["sw"] <= lay["w"] + 1, lay)
    check("targets ≥ 44 px", ok and not lay["small"], (lay or {}).get("small") if ok else lay)
    check("tab text ≥ 17 px", ok and lay["font"] >= 17, (lay or {}).get("font") if ok else lay)
    check("📚 reachable", ok and lay["sets"], "")

    # tap the other Improve tab → opens in place
    k = ev(f"[...document.querySelectorAll('.wt-tab')].findIndex(t=>t.dataset.id==={json.dumps(imp[1])} && !t.classList.contains('on'))")
    if not (isinstance(k, int) and k >= 0):
        k = ev(f"[...document.querySelectorAll('.wt-tab')].findIndex(t=>t.dataset.id==={json.dumps(imp[0])} && !t.classList.contains('on'))")
    want = ev(f"document.querySelectorAll('.wt-tab')[{k}].dataset.id") if isinstance(k, int) and k >= 0 else None
    if want:
        tap(".wt-tab .wt-t", k, "an Improve tab")
        check("Improve tab opens in place", wait_for(f"location.pathname==='/improve' && document.querySelector('.wt-tab.on') && document.querySelector('.wt-tab.on').dataset.id==={json.dumps(want)}", 20),
              ev("[location.pathname, (document.querySelector('.wt-tab.on')||{dataset:{}}).dataset.id]"))
        shot("02-improve-switched")
    errs = ev("window.__errs || []")
    check("no console errors", errs == [], errs)

    # tap the Guided tab → goes to /guided?chat=
    g = ev(f"[...document.querySelectorAll('.wt-tab')].findIndex(t=>t.dataset.id==={json.dumps(gid[0])})")
    if isinstance(g, int) and g >= 0:
        tap(".wt-tab .wt-t", g, "the Guided tab")
        check("Guided tab goes to 🧭 Guided", wait_for("location.pathname==='/guided'", 25), ev("location.href"))
        time.sleep(3)
        shot("03-guided")
    return GT.report()


if __name__ == "__main__":
    sys.exit(main())

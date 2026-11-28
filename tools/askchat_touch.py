#!/usr/bin/env python3
"""🚨 Touch test of "Ask 💬 chat about this" on the Argus phone (TOUCH_TEST_STANDARD, 2026-11-27).

Opens a real failed 🤖 Make run in the phone's Chrome, measures both 🚨 buttons (final area + red step in 🔎),
taps the top one with `adb shell input tap`, then checks /improve: error typed in, hash cleared, nothing sent, and a
reload does not re-run the hand-off. Read-only: no run is started, no chat is sent, nothing is paid.
Run on gandalf:   python3 ~/ailab/tools/askchat_touch.py [project run_id]
Pictures land in ~/hermes-data/_tmp/touch-askchat/."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as G                             # noqa: E402  (same phone helpers: ev, tap, forward, shot)
from guided_touch import TG, phone, cdp, check, ev, tap, wait_for   # noqa: E402

PID, RUN = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("ai-lab", "92aef405e8")
BASE = "http://10.0.2.2:8850/"
G.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-askchat"

MEASURE = """(i => { const e = document.querySelectorAll('.askchat')[i]; if (!e) return null;
  e.scrollIntoView({block:'center', behavior:'instant'}); const b = e.getBoundingClientRect();
  const at = document.elementFromPoint(b.x + b.width/2, b.y + b.height/2);
  const bars = [...document.querySelectorAll('header, nav, .bar, [class*=sticky]')].filter(x => {
    const s = getComputedStyle(x); return (s.position === 'sticky' || s.position === 'fixed') && x.offsetParent !== null; })
    .map(x => x.getBoundingClientRect()).filter(r => r.bottom > b.top && r.top < b.bottom).length;
  return {w: b.width, h: b.height, top: b.top, free: !!at && (at === e || e.contains(at)), overlap: bars,
          vw: innerWidth, sw: document.documentElement.scrollWidth}; })(%d)"""


def main() -> int:
    G.OUT.mkdir(parents=True, exist_ok=True)
    if not TG._argus_up():
        phone.boot(G.Ctl())
    if not check("phone answers", TG._argus_up()):
        return G.report()
    TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", BASE, "com.android.chrome", timeout=20)
    time.sleep(6)
    G.forward()
    cdp.goto(BASE, url_hint="8850")
    time.sleep(4)
    if not check("Lab page open", wait_for("!!document.querySelector('#back') && typeof go === 'function'", 30), ev("location.href")):
        return G.report()
    # open the failed run in the Make pane (same keys the page itself writes when you pick a run chip)
    # freshgo=0 first: a left-over 🚪 clean-slate flag makes render() press 🆕 New, which clears agrun.<pid> (live 2026-11-27)
    ev(f"""(() => {{ store.set('freshgo', 0); store.set('project', {json.dumps(PID)}); store.set('wbtab', 'agent'); store.set('steplog', true);
        store.set('agrun.' + {json.dumps(PID)}, {json.dumps(RUN)}); trail = []; view = 'start'; render(); return 1; }})()""")
    n = wait_for("document.querySelectorAll('.askchat').length", 30)
    G.shot("01-run")
    if not check("🚨 buttons show on the failed run", isinstance(n, int) and n >= 2, f"{n} found (want final + red step) · " + json.dumps(
            ev(f"({{view, agrun: store.get('agrun.' + {json.dumps(PID)}), status: (document.getElementById('agstatus') || {{}}).textContent, "
               "steps: document.querySelectorAll('.step').length})"), ensure_ascii=False)):
        return G.report()
    for i, name in ((0, "final area"), (n - 1, "red step in 🔎")):
        m = ev(MEASURE % i)
        ok = isinstance(m, dict)
        check(f"{name}: ≥44 px tall", ok and m["h"] >= 44, m)
        check(f"{name}: not covered by sticky bars", ok and m["free"] and not m["overlap"], m)
        check(f"{name}: no sideways scroll at {m.get('vw') if ok else '?'} px", ok and m["sw"] <= m["vw"] + 1, m)
        G.shot(f"02-btn-{i}")
    want = ev("askChatText(curProject(), {id:'x'}, null).length > 0")   # page helper reachable (sanity only)
    check("askChatText reachable", want is True, want)
    ev("document.querySelectorAll('.askchat')[0].scrollIntoView({block:'center',behavior:'instant'}), 1")
    tap(".askchat", 0, "🚨 Ask 💬 chat about this")
    if not check("lands on 💬 chat (/improve)", wait_for("location.pathname === '/improve' && !!document.getElementById('msgin')", 20),
                 ev("location.href")):
        return G.report()
    time.sleep(3)
    G.shot("03-chat")
    box = ev("document.getElementById('msgin').value") or ""
    check("error typed into the box", isinstance(box, str) and RUN in box and "AI Lab" in box, (box or "")[:140])
    check("#ask= hash cleared", ev("location.hash") == "", ev("location.hash"))
    check("nothing sent (no chat opened)", ev("C.id === '' && store.get('chat.id', '') === ''") is True, ev("C.id"))
    ev("location.reload(), 1")
    time.sleep(5)
    G.forward()
    wait_for("!!document.getElementById('msgin')", 20)
    box2 = ev("document.getElementById('msgin').value") or ""
    check("reload: hand-off not re-run (box = same draft, not doubled)",
          isinstance(box2, str) and box2.count("A 🤖 Make run went wrong") <= 1 and ev("location.hash") == "", (box2 or "")[:80])
    check("reload: still nothing sent", ev("C.id === ''") is True, ev("C.id"))
    G.shot("04-reload")
    return G.report()


if __name__ == "__main__":
    sys.exit(main())

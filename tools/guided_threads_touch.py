#!/usr/bin/env python3
"""🗂 Guided Sessions (one list: chats + 🧵 threads) touch test on the Argus phone (TOUCH_TEST_STANDARD, 2026-11-29).
$0 — no model is called.

Opens Guided in the phone's Chrome and taps for real (adb input tap): ☰ → the Sessions list → cards drawn, nothing wider
than the screen, every button and filter chip ≥ 44 px, ☰ not covering ＋ New → ⏳ Waiting on you chip filters and
un-filters → 🧵 Threads chip → tap a name = its timeline opens (no sideways scroll) → ▶ Continue on the first card (a chat opens with the
🧵 Picked up note, the phrase in the box, no ↩ Pick up card) → ☰ → 🗺 on the first card (the Survey box opens and
fits the screen) → ✕ closes it. Leaves one new chat behind (no messages from Scott).
Run on gandalf:   python3 ~/ailab/tools/guided_threads_touch.py      Pictures: ~/hermes-data/_tmp/touch-threads/"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-threads"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap

DRAWER_LAYOUT = """(()=>{const side=document.getElementById('cs-side'); const s=[...side.querySelectorAll('.cs-card button,.cs-filt .cs-chip,details>summary,.cs-more,.cs-card[data-sid] .cs-nm,.cs-top button,#cs-q')]
  .filter(e=>e.offsetParent); const tog=document.getElementById('cs-tog').getBoundingClientRect(),
  neu=side.querySelector('.cs-top .cs-btn').getBoundingClientRect();
  return {sw:side.scrollWidth, w:side.clientWidth, cards:side.querySelectorAll('.cs-card').length,
  small:s.filter(e=>{const b=e.getBoundingClientRect();return b.height<44||b.width<44}).map(e=>(e.textContent||e.id).trim().slice(0,14)+':'+Math.round(e.getBoundingClientRect().height)),
  overlap: tog.right > neu.left && tog.bottom > neu.top}})()"""


def open_drawer() -> bool:
    if ev("document.getElementById('cs-side').classList.contains('cs-show')"):
        return True
    tap("#cs-tog", 0, "☰")
    return wait_for("document.getElementById('cs-side').classList.contains('cs-show')", 6)


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    if not check("phone answers", GT.TG._argus_up()):
        return GT.report()
    GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", GT.URL, "com.android.chrome", timeout=20)
    time.sleep(6)
    for i in range(6):
        try:
            GT.forward(); GT.cdp.goto(GT.URL, url_hint="8850"); break
        except OSError:
            if i == 5: raise
            time.sleep(5)
    time.sleep(3)
    ev("localStorage.setItem('ailab.cs.tab.lab','threads'); localStorage.setItem('ailab.cs.project.lab',''); location.reload(); 1")
    if not check("Guided open", wait_for("!!document.getElementById('cs-tog') && !!window.SIDEBAR", 30)):
        return GT.report()

    check("☰ opens the drawer", open_drawer())
    check("one list, no tabs", wait_for("document.querySelectorAll('#cs-side .cs-card[data-sid]').length>0", 20)
          and ev("document.querySelectorAll('#cs-side .cs-tab').length") == 0, ev("document.querySelectorAll('#cs-side .cs-card').length"))
    chips = "#cs-side .cs-filt .cs-chip"
    idx = lambda word: ev(f"[...document.querySelectorAll('{chips}')].findIndex(e=>e.textContent.includes('{word}'))")  # noqa: E731
    n_all = ev("document.querySelectorAll('#cs-side .cs-card').length")
    tap(chips, idx("Waiting on you"), "⏳ Waiting on you chip")
    check("status chip filters", wait_for("(()=>{const p=[...document.querySelectorAll('#cs-side .cs-card .cs-pill')];"
          "return !!document.querySelector('#cs-side .cs-filt .cs-chip.on') && p.every(e=>e.textContent.includes('Waiting on you'))})()", 10))
    tap(chips, idx("Waiting on you"), "⏳ chip off")
    check("chip off shows all again", wait_for(f"document.querySelectorAll('#cs-side .cs-card').length>={n_all}", 10))
    tap(chips, idx("Threads"), "🧵 Threads chip")
    check("🧵 chip shows only threads", wait_for("(()=>{const c=[...document.querySelectorAll('#cs-side .cs-card')];"
          "return c.length>0 && c.every(e=>e.dataset.kind==='thread')})()", 15))
    tap("#cs-side .cs-card .cs-nm", 0, "name (first card) → timeline")
    check("timeline opens", wait_for("document.querySelectorAll('#cs-side .cs-card .cs-ev').length>0", 15),
          ev("document.querySelectorAll('#cs-side .cs-card .cs-ev').length"))
    shot("00-timeline")
    lay = ev(DRAWER_LAYOUT)
    shot("01-threads")
    check("drawer: no sideways scroll", isinstance(lay, dict) and lay["sw"] <= lay["w"] + 1, lay)
    check("drawer: buttons ≥ 44 px", isinstance(lay, dict) and not lay["small"], lay)
    check("☰ does not cover ＋ New", isinstance(lay, dict) and not lay["overlap"], lay)

    name = ev("document.querySelector('#cs-side .cs-card .cs-nm span').textContent")
    tap("#cs-side .cs-card .cs-acts .cs-btn.pri", 0, "▶ Continue (first card)")
    check("chat shows 🧵 Picked up", wait_for("[...document.querySelectorAll('.msg.context .who')].some(e=>e.textContent.startsWith('🧵 Picked up'))", 20), name)
    check("continue phrase in the box", wait_for("document.getElementById('box').value.startsWith('continue')", 5),
          ev("document.getElementById('box').value.slice(0,60)"))
    check("no ↩ Pick up card", ev("document.getElementById('pick').hidden"))
    check("drawer closed after Continue", wait_for("!document.getElementById('cs-side').classList.contains('cs-show')", 5))
    shot("02-continued")

    check("☰ opens again", open_drawer())
    wait_for("document.querySelectorAll('#cs-side .cs-card').length>0", 15)
    tap("#cs-side .cs-card .cs-acts .cs-btn", 2, "🗺 Check (first card)")
    check("Survey box opens", wait_for("document.getElementById('survey').open", 8))
    box = ev("(()=>{const d=document.getElementById('survey'), b=d.getBoundingClientRect(); return {w:b.width, iw:innerWidth, sw:d.scrollWidth, cw:d.clientWidth}})()")
    check("Survey box fits the screen", isinstance(box, dict) and 0 < box["w"] <= box["iw"] and box["sw"] <= box["cw"] + 1, box)
    check("Survey runs by itself", wait_for("document.getElementById('svphase').textContent.trim().length>0", 8),
          ev("document.getElementById('svphase').textContent.slice(0,60)"))
    shot("03-check")
    tap("#survey form[method=dialog] button", 0, "✕ Close")
    check("Survey box closes", wait_for("!document.getElementById('survey').open", 6))
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then:\n"
              "   adb forward tcp:9333 localabstract:chrome_devtools_remote\n   and run this again.")
        sys.exit(2)

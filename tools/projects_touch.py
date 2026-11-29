#!/usr/bin/env python3
"""🗂 Build #3 M1 — Projects touch test on the Argus phone (TOUCH_TEST_STANDARD). $0 — no model is called.

Opens /projects in the phone's Chrome and taps for real (adb input tap): the wall draws cards with pictures, nothing
wider than the screen, every target ≥ 44 px, text ≥ 17 px → tap the first card → the project page opens with ↩ Resume
here first, sub-projects and the 🏁 Finish line (layout checked again) → 🖥 live view card (picture loads and fits) → tap "Whole project" → ← goes back to the wall
→ 🔎 search 'harvest' (results, chips, layout) → 🧾 decisions (layout; no card is decided) → Guided's header shows 🗂 and still fits a 393 px phone. Writes nothing (no project, finish step or picture is added).
Run on gandalf:   python3 ~/ailab/tools/projects_touch.py      Pictures: ~/hermes-data/_tmp/touch-projects/"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-projects"
URL = GT.URL.rsplit("/", 1)[0] + "/projects"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap
PICS = "[...document.querySelectorAll('img')].filter(i=>i.offsetParent).every(i=>i.complete&&i.naturalWidth>0)"


def layout(name: str) -> None:
    lay = ev(GF.LAYOUT)
    check(f"{name}: no sideways scroll", isinstance(lay, dict) and lay["sw"] <= lay["w"] + 1, lay)
    check(f"{name}: targets ≥ 44 px", isinstance(lay, dict) and not lay["small"], lay)
    check(f"{name}: text ≥ 17 px", isinstance(lay, dict) and lay["font"] >= 17, lay)


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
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
            if i == 5: raise
            time.sleep(5)
    if not check("wall draws cards", wait_for("document.querySelectorAll('#cards .pc:not(.new)').length>0", 45),
                 ev("document.getElementById('err').textContent")):
        return GT.report()
    check("every card has its picture", wait_for(PICS, 15))
    check("stalled ones first", ev("(()=>{const c=[...document.querySelectorAll('#cards .pc:not(.new)')].map(e=>e.classList.contains('stalled'));"
                                   "return c.indexOf(false)<0||c.slice(c.indexOf(false)).every(x=>!x)})()"))
    shot("00-wall")
    layout("wall")

    check("🎨 Make box on the wall", wait_for("!!document.querySelector('#mkbox textarea') && "
                                            "document.querySelectorAll('#mkbox .lad span').length===3", 20))   # nothing is made: $0
    name = ev("document.querySelector('#cards .pc .nm').textContent")
    tap("#cards .pc", 0, "first project card")
    check("project page opens", wait_for("!document.getElementById('page').classList.contains('hide') && !!document.querySelector('#right .resume')", 30), name)
    check("↩ Resume here is above the work on a phone",
          ev("document.querySelector('#right .resume').getBoundingClientRect().top < document.getElementById('centre').getBoundingClientRect().top"))
    check("sub-projects listed", ev("document.querySelectorAll('#subs .subrow').length") >= 1)
    check("🏁 Finish line shown", ev("[...document.querySelectorAll('#right h2')].some(h=>h.textContent.includes('Finish line'))"))
    wait_for(PICS, 10)
    shot("01-project")
    layout("project page")

    check("🖥 live view card", wait_for("!!document.getElementById('lvcard') && !document.getElementById('lvcard').textContent.includes('Loading')", 30),
          ev("document.getElementById('lvcard') && document.getElementById('lvcard').innerText.slice(0,120)"))
    if ev("!!document.querySelector('#lvcard img')"):
        check("live picture loads", wait_for("(()=>{const i=document.querySelector('#lvcard img');return i&&i.complete&&i.naturalWidth>0})()", 60))
        lay2 = ev("(()=>{const i=document.querySelector('#lvcard img').getBoundingClientRect();return {w:i.width, iw:innerWidth}})()")
        check("live picture fits the screen", isinstance(lay2, dict) and lay2["w"] <= lay2["iw"], lay2)
    shot("01b-live")
    tap("#subs .subrow", 0, "Whole project")
    check("whole project selected", wait_for("document.querySelector('#subs .subrow').classList.contains('on')", 10))
    tap("#back", 0, "← back to the wall")
    check("← goes back to the wall", wait_for("!document.getElementById('wall').classList.contains('hide')", 10))

    ev("location.hash='find=harvest'; 1")                       # 🔎 M3 search everything (Enter in the box does the same)
    check("search finds work", wait_for("!document.getElementById('findv').classList.contains('hide') && "
                                        "document.querySelectorAll('#findv .card').length>0", 60),
          ev("document.querySelector('#findv h2') && document.querySelector('#findv h2').textContent"))
    wait_for(PICS, 15)
    shot("02-search")
    layout("search")
    if ev("document.querySelectorAll('#findv .fchip').length") > 1:
        tap("#findv .fchip", 1, "first project chip")
        check("chip narrows to one project", wait_for("document.querySelectorAll('#findv .fchip.on').length===1 && "
                                                      "!document.querySelectorAll('#findv .fchip')[0].classList.contains('on')", 45))
    tap("#back", 0, "← back from search")
    check("← leaves search", wait_for("document.getElementById('findv').classList.contains('hide')", 10))

    ev("location.hash='decide'; 1")                             # 🧾 M5 decision cards
    check("decisions open", wait_for("!document.getElementById('decv').classList.contains('hide') && "
                                     "document.querySelectorAll('#decv .card').length>0", 60),
          ev("document.querySelector('#decv .big') && document.querySelector('#decv .big').textContent"))
    shot("02b-decide")
    layout("decisions")
    tap("#back", 0, "← back from decisions")
    check("← leaves decisions", wait_for("document.getElementById('decv').classList.contains('hide')", 10))

    ev("location.href=" + json.dumps(GT.URL) + "; 1")          # cdp.goto skips when an 8850 tab is already open
    check("Guided has the 🗂 door", wait_for("!!document.querySelector('header a[href=\"/projects\"]')", 30))
    hd = ev("(()=>{const h=document.querySelector('header'), a=h.querySelector('a[href=\"/projects\"]').getBoundingClientRect(), t=document.getElementById('theme').getBoundingClientRect();"
            "return {sw:h.scrollWidth, cw:h.clientWidth, door:a.width, theme_right:t.right, iw:innerWidth}})()")
    check("Guided header fits (☀️ still on screen)", isinstance(hd, dict) and "sw" in hd and hd["sw"] <= hd["cw"] + 1 and hd["theme_right"] <= hd["iw"] and hd["door"] >= 44, hd)
    shot("03-guided-header")
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then:\n"
              "   adb forward tcp:9333 localabstract:chrome_devtools_remote\n   and run this again.")
        sys.exit(2)

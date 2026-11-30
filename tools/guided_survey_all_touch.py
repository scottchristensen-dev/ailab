#!/usr/bin/env python3
"""🌐 Guided "Survey everything" touch test on the Argus phone (TOUCH_TEST_STANDARD, MASTER P2 2026-11-29).
$0 — no model is called (the everything-survey only reads handoffs; ▶ Begin building is NOT tapped).

Opens Guided in the phone's Chrome and taps for real: ☰ → 🗺 on the first card (the Survey box opens) → 🌐 Survey
everything → the counts, the 🔁 since-last line and the build plan draw → nothing wider than the screen, every button
and project row ≥ 44 px → a project row opens → 💬 Talk first closes the box and fills the chat box (nothing is sent).
Run on gandalf:   python3 ~/ailab/tools/guided_survey_all_touch.py      Pictures: ~/hermes-data/_tmp/touch-survey-all/"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-survey-all"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap

LAYOUT = """(()=>{const d=document.getElementById('survey'), o=document.getElementById('svout');
  const s=[...o.querySelectorAll('button,summary'), document.getElementById('svall')].filter(e=>e.offsetParent);
  return {sw:d.scrollWidth, cw:d.clientWidth, w:Math.round(d.getBoundingClientRect().width), iw:innerWidth,
  steps:o.querySelectorAll('.svstep').length, projects:o.querySelectorAll('.svproj').length,
  counts:o.querySelectorAll('.svcount div').length, font:parseFloat(getComputedStyle(o).fontSize),
  small:s.filter(e=>{const b=e.getBoundingClientRect();return b.height<44||b.width<44}).map(e=>e.textContent.trim().slice(0,14)+':'+Math.round(e.getBoundingClientRect().height))}})()"""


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
    if not check("Guided open", wait_for("!!document.getElementById('cs-tog') && !!window.SIDEBAR && !!window.svEverything", 30)):
        return GT.report()

    tap("#cs-tog", 0, "☰")
    check("☰ opens the drawer", wait_for("document.getElementById('cs-side').classList.contains('cs-show')", 6))
    check("cards drawn", wait_for("document.querySelectorAll('#cs-side .cs-card').length>0", 20))
    tap("#cs-side .cs-card .cs-acts .cs-btn", 2, "🗺 Check (first card)")
    check("Survey box opens", wait_for("document.getElementById('survey').open", 8))
    wait_for("!document.getElementById('svrun').disabled", 90)        # the card's own one-subject survey finishes first
    ev("document.getElementById('svall').scrollIntoView({block:'center'}); 1")
    time.sleep(1)
    tap("#svall", 0, "🌐 Survey everything")
    check("🌐 starts", wait_for("document.getElementById('svall').disabled || document.querySelectorAll('#svout .svcount div').length===4", 8),
          ev("document.getElementById('svphase').textContent.slice(0,60)"))
    check("🌐 finishes with a plan", wait_for("!document.getElementById('svout').hidden && document.querySelectorAll('#svout .svcount div').length===4"
          " && !!document.querySelector('#svout .svplan')", 180), ev("document.getElementById('svphase').textContent.slice(0,80)"))
    lay = ev(LAYOUT)
    shot("00-everything")
    ok = isinstance(lay, dict)
    check("four counts shown", ok and lay["counts"] == 4, lay)
    check("build plan has steps", ok and lay["steps"] > 0, lay)
    check("projects listed", ok and lay["projects"] > 0, lay)
    check("box: no sideways scroll", ok and lay["sw"] <= lay["cw"] + 1 and lay["w"] <= lay["iw"], lay)
    check("box: targets ≥ 44 px", ok and not lay["small"], lay)
    check("box: text ≥ 17 px", ok and lay["font"] >= 17, lay)
    check("🔁 since-last line", ev("[...document.querySelectorAll('#svout .note')].some(e=>e.textContent.startsWith('🔁'))"))
    check("steps name project › module", ev("[...document.querySelectorAll('#svout .svstep .note')].every(e=>e.textContent.includes('›'))"))

    ev("document.querySelector('#svout .svproj summary').scrollIntoView({block:'center'}); 1")
    time.sleep(1)
    tap("#svout .svproj summary", 0, "first project row")
    check("project row opens", wait_for("document.querySelector('#svout .svproj').open", 5))
    lay2 = ev(LAYOUT)
    shot("01-project-open")
    check("open project: no sideways scroll", isinstance(lay2, dict) and lay2["sw"] <= lay2["cw"] + 1, lay2)

    step = ev("document.querySelector('#svout .svstep div').textContent.slice(0,50)")
    ev("document.querySelector('#svout .svstep .btn:not(.pri)').scrollIntoView({block:'center'}); 1")
    time.sleep(1)
    tap("#svout .svstep .btn:not(.pri)", 0, "💬 Talk first (step 1)")
    check("box closes", wait_for("!document.getElementById('survey').open", 6))
    check("step is in the chat box, not sent", ev("document.getElementById('box').value.startsWith(\"Let's talk about survey step\")"), step)
    shot("02-talk-first")
    ev("document.getElementById('box').value=''; 1")
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"⚠ phone link: {e}")
        sys.exit(2)

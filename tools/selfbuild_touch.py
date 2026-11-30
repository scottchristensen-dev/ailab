#!/usr/bin/env python3
"""🔁 MASTER P5 — Self-build loop page touch test on the Argus phone (TOUCH_TEST_STANDARD). $0 — no model is called.

Opens Hermes /selfbuild in the phone's Chrome and taps for real (adb input tap): status lines draw (lessons, 💵, 🪜),
✋ Waiting on you lists the teach / combine cards, nothing wider than the screen, targets ≥ 44 px, text ≥ 17 px →
🔁 Run a round (spine + teach scan + routed plan — builds nothing, $0) → the round's steps show with a route badge →
📚 lessons on a step open → 📚 Lesson stores (private fold) opens → 🌙/☀️ theme flips and back.
Never taps ▶ Begin building, ✅ Make it reusable, 🧩 Merge or ⏭ (those are Scott's decisions).
Run on gandalf:   python3 ~/ailab/tools/selfbuild_touch.py      Pictures: ~/hermes-data/_tmp/touch-selfbuild/"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402
import hx_touch as HX                                # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-selfbuild"
URL = "http://10.0.2.2:8780/selfbuild"
GT.HINT = "8780"                                     # Hermes page, not the Lab — ev/shot must find this tab
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap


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
            GT.forward(); GT.cdp.goto(URL, url_hint="8780"); break
        except OSError:
            if i == 5: raise
            time.sleep(5)
    shot("00-first-paint")                           # taken before any check, so a stuck page still leaves a picture
    if not check("page loads its status", wait_for("document.querySelectorAll('#lines .line').length>=2", 45),
                 ev("document.getElementById('msg').textContent || document.getElementById('lines').innerText")):
        return GT.report()
    check("📚 lessons line", ev("document.getElementById('lines').innerText.includes('lessons')"))
    check("🪜 ladder line", ev("document.getElementById('lines').innerText.includes('Rung 12')"))
    check("✋ Waiting on you drawn", wait_for("!document.getElementById('asked').textContent.includes('Loading')", 15))
    check("teach cards say what they become", ev("[...document.querySelectorAll('#asked .row.ask')].every(r=>/skill|Craft Book|bundle|Merge/.test(r.textContent))"))
    shot("00-top")
    layout("top")

    # hermes-nav lifts the page's top buttons into its bar (#hnav .hn-sl) and hides the originals — tap the bar copy
    i = ev("[...document.querySelectorAll('#hnav button')].findIndex(b=>b.offsetParent&&b.textContent.includes('Run a round'))")
    if isinstance(i, int) and i >= 0:
        tap("#hnav button", i, "🔁 Run a round")
    else:                                            # phone width: it sits in ⋯ More — open it like a person would
        tap("#hnav-more", 0, "⋯ More (for 🔁 Run a round)")
        wait_for("!!document.querySelector('#hn-menu.hn-open')", 5)
        j = ev("[...document.querySelectorAll('#hn-menu button')].findIndex(b=>b.offsetParent&&b.textContent.includes('Run a round'))")
        tap("#hn-menu button", j if isinstance(j, int) and j >= 0 else 0, "🔁 Run a round (in ⋯ More)")
    check("round finishes ($0, builds nothing)", wait_for("document.getElementById('msg').textContent.includes('Round done')", 90),
          ev("document.getElementById('msg').textContent"))
    check("round steps drawn", wait_for("document.querySelectorAll('#steps .row').length>0", 20))
    check("every step has a route badge", ev("[...document.querySelectorAll('#steps .row')].every(r=>!!r.querySelector('.badge'))"))
    check("✋ steps have no ▶ Begin building", ev("[...document.querySelectorAll('#steps .row')].filter(r=>r.innerText.includes('✋ Yours')).every(r=>!r.querySelector('[data-n]'))"))
    shot("01-round")
    layout("round")

    if ev("!!document.querySelector('#steps details summary')"):
        tap("#steps details summary", 0, "📚 lessons on a step")
        check("step lessons open", wait_for("document.querySelector('#steps details').open", 5))
    tap("details[data-private] summary", 0, "📚 Lesson stores")
    check("lesson stores open", wait_for("document.querySelector('details[data-private]').open && document.getElementById('stores').innerText.includes('loop')", 5))
    shot("02-stores")
    layout("stores open")

    HX.flip_theme("theme")
    shot("03-theme")
    HX.flip_theme("theme back")
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then:\n"
              "   adb forward tcp:9333 localabstract:chrome_devtools_remote\n   and run this again.")
        sys.exit(2)

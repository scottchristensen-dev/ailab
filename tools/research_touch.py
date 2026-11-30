#!/usr/bin/env python3
"""🔭 MASTER P6 — Research bots page touch test on the Argus phone (TOUCH_TEST_STANDARD). $0 — no model is called.

Opens Hermes /research: bot cards draw (or the 🌱 start button when none), nothing wider than the screen, targets ≥ 44 px,
text ≥ 17 px → opens the first bot's report → donut + legend + per-question confidence/verdict bars → opens one
"⚖️ For and against" and one "🔗 claims" fold → ➕ Add a question fold opens (nothing typed) → ← All bots → theme flips.
Never taps 🔁 Research now, 🆕 Look for new questions, ✖ Drop, 🌱 Start or 🔭 Start researching (they cost or change things).
Run on gandalf:   python3 ~/ailab/tools/research_touch.py      Pictures: ~/hermes-data/_tmp/touch-research/"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402
import hx_touch as HX                                # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-research"
URL = "http://10.0.2.2:8780/research"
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
    time.sleep(8)
    for i in range(6):
        try:
            GT.forward(); GT.cdp.goto(URL, url_hint="8780"); break
        except OSError:
            if i == 5: raise
            time.sleep(5)
    shot("00-first-paint")                           # taken before any check, so a stuck page still leaves a picture
    if not check("list draws", wait_for("!document.getElementById('bots').textContent.includes('Loading')", 45),
                 ev("document.getElementById('msg').textContent")):
        return GT.report()
    open_ok = HX.open_private("bots", "bot list")
    layout("list")
    n_bots = ev("document.querySelectorAll('#bots a.btn').length") if open_ok else 0
    if not check("at least one bot", isinstance(n_bots, int) and n_bots > 0,
                 f"{n_bots} bots" if isinstance(n_bots, int) and n_bots > 0 else "none yet — run: python3 -m forge.lifebots seed"):
        return GT.report()
    tap("#bots a.btn", 0, "Open report")
    check("report view opens", wait_for("!document.getElementById('bot-view').hidden", 30))
    for el, name in (("top", "summary"), ("qs", "questions"), ("extra", "extra")):
        HX.open_private(el, name)
    check("report opens", wait_for("document.querySelectorAll('#qs .row').length>0", 30))
    check("donut + legend", ev("!!document.querySelector('#top svg') && !!document.querySelector('#top .legend')"))
    check("every active question has a confidence line", ev("[...document.querySelectorAll('#qs .row')].filter(r=>!r.style.opacity).every(r=>r.innerText.includes('confidence'))"))
    shot("01-report")
    layout("report")
    if ev("!!document.querySelector('#qs details summary')"):
        tap("#qs details summary", 0, "first fold")
        check("fold opens", wait_for("document.querySelector('#qs details').open", 5))
    tap("#addq summary", 0, "➕ Add a question")
    check("add fold opens (nothing typed)", wait_for("document.getElementById('addq').open", 5))
    shot("02-folds")
    layout("folds open")
    HX.tap_slot("All bots", "#back", "← All bots")              # hermes-nav lifts #back into its bar / ⋯ More
    check("back to the list", wait_for("location.search==='' && !document.getElementById('list-view').hidden", 15))
    HX.flip_theme("theme")
    HX.flip_theme("theme back")
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then:\n"
              "   adb forward tcp:9333 localabstract:chrome_devtools_remote\n   and run this again.")
        sys.exit(2)

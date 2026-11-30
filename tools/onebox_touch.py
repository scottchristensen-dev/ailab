#!/usr/bin/env python3
"""✦ MASTER P7 M2 — One Box /make touch test on the Argus phone (TOUCH_TEST_STANDARD). $0 — nothing is made or approved.

Opens AI Lab /make: chips + box + ⚡/🧠 pill draw, nothing wider than the screen, targets ≥ 44 px, text ≥ 17 px → taps 🎨 chip
on/off → ⚡/🧠 pill flips and back → puts a 5-line plan in the box and taps ↑ → 📋 plan card with one row per line, each with
its kind icon and one ✅ button → layout again → ◐ theme flips and back.
Never taps a ✅ (they make pictures, open Guided or approve a build card).
Run on gandalf:   python3 ~/ailab/tools/onebox_touch.py      Pictures: ~/hermes-data/_tmp/touch-onebox/"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-onebox"
URL = "http://10.0.2.2:8850/make"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap
PLAN = "# Iris\n- Fix the call screen mic line\n- Make a poster for the garage sale\n- What does the S24+ need for restricted settings?\n## Art\n1. Draw a fox in the snow\n2. Make a short video of waves at sunset"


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
            GT.forward(); GT.cdp.goto(URL, url_hint="8850"); break
        except OSError:
            if i == 5: raise
            time.sleep(5)
    shot("00-first-paint")
    if not check("page draws", wait_for("document.querySelectorAll('.chip').length===4 && !!document.getElementById('box')", 30)):
        return GT.report()
    layout("start")
    tap(".chip[data-k=picture]", 0, "🎨 chip")
    check("🎨 chip on", wait_for("document.querySelector('.chip[data-k=picture]').classList.contains('on')", 5))
    tap(".chip[data-k=picture]", 0, "🎨 chip off")
    check("🎨 chip off", wait_for("!document.querySelector('.chip[data-k=picture]').classList.contains('on')", 5))
    was = ev("document.getElementById('mode').textContent")
    tap("#mode", 0, "⚡/🧠 pill")
    check("pill flips", wait_for(f"document.getElementById('mode').textContent!=={json.dumps(was)}", 5))
    tap("#mode", 0, "pill back")
    check("pill back", wait_for(f"document.getElementById('mode').textContent==={json.dumps(was)}", 5))
    ev(f"(()=>{{const b=document.getElementById('box'); b.value={json.dumps(PLAN)}; b.dispatchEvent(new Event('input')); return 1}})()")
    tap("#send", 0, "↑ send the plan")
    if check("📋 plan card", wait_for("!!document.querySelector('.card.plan')", 30)):
        check("one row per line (5)", ev("document.querySelectorAll('.card.plan .pitem').length===5"),
              ev("document.querySelectorAll('.card.plan .pitem').length"))
        check("kinds: build · picture · ask · picture · video",
              ev("[...document.querySelectorAll('.card.plan .pitem')].map(r=>r.dataset.kind).join(',')==='build,picture,ask,picture,video'"),
              ev("[...document.querySelectorAll('.card.plan .pitem')].map(r=>r.dataset.kind).join(',')"))
        check("every row has one ✅", ev("[...document.querySelectorAll('.card.plan .pitem')].every(r=>r.querySelectorAll('.pgo').length===1)"))
        shot("01-plan")
        layout("plan")
    t0 = ev("document.documentElement.dataset.theme")
    tap("#themeBtn", 0, "◐ theme")
    check("theme flips", wait_for(f"document.documentElement.dataset.theme!=={json.dumps(t0)}", 5))
    shot("02-theme")
    tap("#themeBtn", 0, "◐ theme back")
    check("theme back", wait_for(f"document.documentElement.dataset.theme==={json.dumps(t0)}", 5))
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then:\n"
              "   adb forward tcp:9333 localabstract:chrome_devtools_remote\n   and run this again.")
        sys.exit(2)

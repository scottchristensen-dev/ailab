#!/usr/bin/env python3
"""🎯 Guided Focus touch test on the Argus phone (TOUCH_TEST_STANDARD, guided focus 2026-11-27).

Real touch (adb input tap) on the Focus bar, area list, mode chip, Set focus, starter chip, 📸 Take picture, the picture
(tap-to-mark), 📍 Mark, 💡 Park and 🎯 Change. Nothing is sent to a model and nothing is paid.
Run on gandalf:   python3 ~/ailab/tools/guided_focus_touch.py      Pictures: ~/hermes-data/_tmp/touch-focus/"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402 — same phone helpers as the G5b test

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-focus"
ev, tap, check, wait_for, shot = GT.ev, GT.tap, GT.check, GT.wait_for, GT.shot

LAYOUT = """(()=>{const s=[...document.querySelectorAll('button,select,textarea,input,a.ib,label.btn')].filter(e=>e.offsetParent);
  const small=s.filter(e=>{const b=e.getBoundingClientRect();return b.height<44||b.width<44}).map(e=>(e.id||e.textContent||'').trim().slice(0,20));
  return {w:innerWidth, sw:document.documentElement.scrollWidth, font:parseFloat(getComputedStyle(document.body).fontSize), small}})()"""


def layout(tag: str) -> None:
    lay = ev(LAYOUT)
    ok = isinstance(lay, dict)
    check(f"{tag}: no sideways scroll", ok and lay.get("sw", 9e9) <= lay.get("w", 0) + 1, lay if not ok else f"{lay['sw']}/{lay['w']}")
    check(f"{tag}: body text ≥ 17 px", ok and lay.get("font", 0) >= 17, lay.get("font") if ok else lay)
    check(f"{tag}: tap targets ≥ 44 px", ok and not lay.get("small"), lay.get("small") if ok else lay)


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    check("phone answers", GT.TG._argus_up())
    GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", GT.URL, "com.android.chrome", timeout=20)
    time.sleep(6)
    GT.forward()
    GT.cdp.goto(GT.URL, url_hint="8850")
    time.sleep(4)
    if not check("Guided page open", wait_for("!!document.getElementById('fproj')", 30), ev("location.href")):
        return GT.report()
    ev("localStorage.removeItem('ailab.guided.focus'), document.getElementById('newchat').click(), 1")   # clean chat, no focus
    time.sleep(4)
    check("focus picker shows on a new chat", wait_for("!document.getElementById('fedit').hidden", 10), "")
    shot("01-picker")
    layout("picker")

    ev("(()=>{const s=document.getElementById('fproj'); s.value='ailab'; s.dispatchEvent(new Event('change')); return 1})()")
    check("AI Lab areas load", wait_for("[...document.querySelectorAll('#flist button')].length>1", 30), "")
    tap("#fsearch", label="🔎 search box")
    check("search takes focus on touch", ev("document.activeElement && document.activeElement.id") == "fsearch", "")
    ev("(()=>{const b=document.getElementById('fsearch'); b.value='guided'; b.dispatchEvent(new Event('input')); return 1})()")
    GT.TG._adb("shell", "input", "keyevent", "111", timeout=10)
    time.sleep(1)
    idx = ev("[...document.querySelectorAll('#flist button')].findIndex(b=>b.textContent.includes('guided'))")
    tap("#flist button", idx if isinstance(idx, int) and idx >= 0 else 0, "📄 guided")
    check("area picked", ev("document.querySelector('#flist button[aria-pressed=\"true\"]')?.textContent||''") == "📄 guided", "")
    mi = ev("[...document.querySelectorAll('#fmodes button')].findIndex(b=>b.textContent.includes('Explain'))")
    tap("#fmodes button", mi if isinstance(mi, int) and mi >= 0 else 0, "🔍 Explain")
    tap("#fgo", label="🎯 Set focus")
    lab = wait_for("!document.getElementById('fsum').hidden && document.getElementById('flabel').textContent", 30)
    check("focus set", isinstance(lab, str) and "guided" in lab and "Explain" in lab, lab)
    check("tier moved to Indie for Explain", "Indie" in str(ev("document.getElementById('tier').selectedOptions[0].textContent")), "")
    check("💵 meter shows", wait_for("document.getElementById('meter').textContent.includes('tokens')", 15),
          ev("document.getElementById('meter').textContent"))
    shot("02-focus")

    tap("#starts button", 0, "starter chip")
    check("starter fills the box", len(str(ev("document.getElementById('box').value"))) > 5, ev("document.getElementById('box').value"))
    GT.TG._adb("shell", "input", "keyevent", "111", timeout=10)

    tap("#wshot", label="📸 Take picture")
    check("page picture arrives", wait_for("!document.getElementById('wwrap').hidden && document.getElementById('wimg').naturalWidth>0", 60), "")
    shot("03-picture")
    tap("#wimg", label="the picture")
    check("mark note opens on touch", wait_for("!document.getElementById('wnote').hidden", 5), "")
    tap("#wnoteok", label="📍 Mark")
    check("mark listed + dot drawn", wait_for("document.querySelectorAll('#wmarks div').length===1 && document.querySelectorAll('.dot').length===1", 10),
          ev("document.getElementById('wmarks').innerText"))
    shot("04-mark")
    layout("focus set")

    ev("(()=>{const b=document.getElementById('box'); b.value='touch-test parked idea'; return 1})()")
    tap("#parkbtn", label="💡 Park")
    check("idea parked", wait_for("document.getElementById('thread').innerText.includes('Parked for later')", 10), "")
    tap("#fchange", label="🎯 Change")
    check("picker opens again", wait_for("!document.getElementById('fedit').hidden", 5), "")
    shot("05-change")
    return GT.report()


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""🚀 Guided build-coach touch test on the Argus phone (TOUCH_TEST_STANDARD, 2026-11-28). $0 — nothing is paid.

Seeds one test chat on gandalf (Underground tier = local model; a ❓ card with a ⭐ pick + why; 🚦 gates; a 📎 picture),
opens it in the phone's Chrome and taps for real (adb input tap): 🖼 thumbnail → viewer → ✕ Close · 💬 chat only on/off ·
plan line shrink/open · 🚀 first tap asks for a second (never taps it twice — no build starts) · ✏ write-in box takes
focus · ⭐ option tap sends the answer (to the local model) and the card locks.
Run on gandalf:   python3 ~/ailab/tools/guided_coach_touch.py      Pictures: ~/hermes-data/_tmp/touch-coach/"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402 — same phone helpers as the G5b test
import guided_focus_touch as GF                      # noqa: E402 — its tap waits for Chrome's toolbar to settle

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-coach"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap


def seed() -> str:
    """A chat that already shows everything the screen draws — no model call needed to get there."""
    from forge.chat import engine as E                # noqa: PLC0415
    from PIL import Image                             # noqa: PLC0415
    c = E.new("lab", tier="underground")
    c["focus"] = {"project": "ailab", "area": "all", "mode": ""}
    c["test"] = True                                   # 🧪 stays out of the 🗂 Sessions list
    d = Path.home() / "hermes-data" / "chat" / "attach" / c["id"]
    d.mkdir(parents=True, exist_ok=True)
    pic, th = d / "touch-shot.png", d / "touch-shot.png.thumb.jpg"
    Image.new("RGB", (900, 600), (90, 120, 160)).save(pic)
    Image.new("RGB", (300, 200), (90, 120, 160)).save(th, "JPEG")
    c["messages"] += [
        {"role": "user", "content": "add a clear-chat button to the Guided header", "ts": time.time(),
         "files": [{"name": "touch-shot.png", "kind": "image", "size": 4000, "state": "done", "thumb": str(th), "full": str(pic), "head": ""}]},
        {"role": "assistant", "content": "Small and safe — one button, one confirm.", "model": "touch-test", "ts": time.time(),
         "ask": {"q": "Where should the 🧹 button go?", "options": [
             {"n": 1, "label": "Header, next to ＋", "rec": True, "why": "where your eye already looks for chat actions"},
             {"n": 2, "label": "Under the message box", "rec": False}, {"n": 3, "label": "In the ⋯ menu", "rec": False}]}}]
    c["readiness"] = {"pct": 60, "title": "Clear chat button", "missing": "what done looks like",
                      "gates": {"goal": "ok", "done": "part", "module": "no", "risks": "ok"}, "ts": time.time()}
    E.save(c)
    return c["id"]


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    if not check("phone answers", GT.TG._argus_up()):
        return GT.report()
    cid = seed()
    check("test chat seeded", bool(cid), cid)
    GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", GT.URL, "com.android.chrome", timeout=20)
    time.sleep(6)
    for i in range(6):                     # cold boot: Chrome's DevTools socket answers a few seconds after Chrome starts
        try:
            GT.forward(); GT.cdp.goto(GT.URL, url_hint="8850"); break
        except OSError:
            if i == 5: raise
            time.sleep(5)
    time.sleep(3)
    term_was = ev("localStorage.getItem('ailab.guided.term')")          # ⌨️ terminal mode hides the plan panel — off for the test, put back after
    ev(f"localStorage.setItem('ailab.guided.chat', {json.dumps(cid)}); localStorage.setItem('ailab.guided.term','0'); localStorage.setItem('ailab.guided.chatonly','0'); "
       "localStorage.setItem('ailab.guided.mini','0'); location.reload(); 1")
    if not check("seeded chat open", wait_for(f"document.querySelector('.askc') && localStorage.getItem('ailab.guided.chat')==={json.dumps(cid)}", 30)):
        return GT.report()
    shot("01-open")
    lay = ev("""(()=>{const s=[...document.querySelectorAll('.askc button,.askc input,#gobuild,#chatonly,#readylbl,.fthumbs img')].filter(e=>e.offsetParent);
      return {sw:document.documentElement.scrollWidth, w:innerWidth, small:s.filter(e=>{const b=e.getBoundingClientRect();return b.height<44||b.width<44})
      .map(e=>(e.id||e.className||e.tagName)+':'+Math.round(e.getBoundingClientRect().height))}})()""")
    check("no sideways scroll", isinstance(lay, dict) and lay["sw"] <= lay["w"] + 1, lay)
    check("coach tap targets ≥ 44 px", isinstance(lay, dict) and not lay["small"], lay)
    check("⭐ pick marked with its why", wait_for("!!document.querySelector('.askc .opt.pick .why')", 10))
    check("gate chips drawn", wait_for("document.querySelectorAll('#gates .gate').length===5", 10), ev("document.querySelectorAll('#gates .gate').length"))

    tap(".fthumbs img", 0, "🖼 thumbnail")
    check("viewer opens", wait_for("document.getElementById('lightbox').open", 6))
    shot("02-viewer")
    tap("#lbclose", 0, "✕ Close")
    check("viewer closes", wait_for("!document.getElementById('lightbox').open", 6))

    tap("#chatonly", 0, "💬 chat only")
    check("side cards hidden", wait_for("document.body.classList.contains('chatonly') && document.getElementById('focus').offsetParent===null", 6))   # the whole side column hides, not the card itself
    shot("03-chatonly")
    tap("#chatonly", 0, "💬 back")
    check("side cards back", wait_for("!document.body.classList.contains('chatonly') && document.getElementById('focus').offsetParent!==null", 6))

    tap("#readylbl", 0, "plan line")
    check("plan panel shrinks", wait_for("document.getElementById('ready').classList.contains('mini')", 6))
    tap("#readylbl", 0, "plan line again")
    if not check("plan panel opens", wait_for("!document.getElementById('ready').classList.contains('mini')", 6),
                 ev("[document.getElementById('ready').className, localStorage.getItem('ailab.guided.mini')]")):
        shot("fail-plan-open")                                           # 2026-11-29: failed once on the phone — keep the picture

    tap("#gobuild", 0, "🚀 first tap")
    check("🚀 asks for a second tap (60% plan)", wait_for("/Tap again/.test(document.getElementById('gobuild').textContent)", 4),
          ev("document.getElementById('gobuild').textContent"))
    shot("04-armed")
    check("🚀 un-arms by itself", wait_for("!/Tap again/.test(document.getElementById('gobuild').textContent)", 8))

    tap(".askc .wr input", 0, "✏ write-in box")
    check("write-in takes focus", ev("document.activeElement && document.activeElement.matches('.askc .wr input')"))
    check("⭐ not sent by the write-in tap", ev("![...document.querySelectorAll('.msg.user')].some(m=>m.textContent.includes('1. Header'))"))
    time.sleep(0.6)                                                       # the fold waits for the tap to finish
    check("plan panel folds while in the card (phone)", ev("document.body.classList.contains('incard') && getComputedStyle(document.getElementById('gates')).display==='none'"),
          ev("[document.body.className, innerWidth]"))
    shot("04b-writein")
    # no Esc keyevent (2026-11-29: ⭐ tap then landed on the 🧵 drawer) — blur hides the keyboard; the drawer is shut on purpose
    ev("document.activeElement && document.activeElement.blur(); 1")
    time.sleep(1.5)
    if ev("!!document.querySelector('#cs-side.cs-show')"):
        ev("document.getElementById('cs-back').click(); 1")
        time.sleep(0.8)
    check("🧵 drawer shut before ⭐ tap", ev("!document.querySelector('#cs-side.cs-show')"))
    tap(".askc .opt.pick", 0, "⭐ option")
    check("answer sent as a message", wait_for("[...document.querySelectorAll('.msg.user')].some(m=>m.textContent.includes('1. Header'))", 15))
    shot("05-answered")
    if term_was is not None:
        ev(f"localStorage.setItem('ailab.guided.term', {json.dumps(term_was)}); 1")
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:                              # URLError is an OSError
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then:\n"
              "   adb forward tcp:9333 localabstract:chrome_devtools_remote\n   and run this again.")
        sys.exit(2)

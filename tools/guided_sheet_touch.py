#!/usr/bin/env python3
"""🗂 Session sheet tag-box touch test on the Argus phone (TOUCH_TEST_STANDARD, 2026-11-29). $0 — no model is called.

Seeds one named test chat on gandalf, opens it in the phone's Chrome and uses real taps + real typing (adb input):
✏ on the session chip → the sheet opens and fits the phone, tap targets ≥ 44 px · type a tag and tap another field
(leaving the box keeps the tag) · type two tags with a comma and tap 💾 Save WITHOUT Enter → the sheet closes and the
chip + gandalf both have all the tags. The test chat is archived at the end.
Run on gandalf:   python3 ~/ailab/tools/guided_sheet_touch.py      Pictures: ~/hermes-data/_tmp/touch-sheet/"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-sheet"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap
ADD = ".ssheet input[placeholder^='＋']"
TAGS = "[...document.querySelectorAll('.ssheet .stag')].map(b=>b.textContent.replace(' ✕','').trim())"


def seed() -> str:
    from forge.chat import engine as E                # noqa: PLC0415
    from forge.chat import index as IX                # noqa: PLC0415
    c = E.new("lab", tier="underground")
    c["test"] = True
    c["focus"] = {"project": "ailab", "area": "all", "mode": ""}
    c["messages"] += [{"role": "user", "content": "TEST touch: session sheet tag box", "ts": time.time()},
                      {"role": "assistant", "content": "Ready.", "model": "touch-test", "ts": time.time()}]
    E.save(c)
    IX.set_meta(c["id"], title="TEST touch: sheet tags", project="ailab", tags=["one"], status="Planning")
    return c["id"]


def type_text(text: str) -> None:
    """Real key presses into the focused field."""
    GT.TG._adb("shell", "input", "text", text.replace(" ", "%s"), timeout=20)
    time.sleep(1.0)


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    if not check("phone answers", GT.TG._argus_up()):
        return GT.report()
    cid = seed()
    check("named test chat seeded", bool(cid), cid)
    try:
        GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", GT.URL, "com.android.chrome", timeout=20)
        time.sleep(6)
        for i in range(6):
            try:
                GT.forward(); GT.cdp.goto(GT.URL, url_hint="8850"); break
            except OSError:
                if i == 5: raise
                time.sleep(5)
        time.sleep(3)
        ev(f"localStorage.setItem('ailab.guided.chat', {json.dumps(cid)}); localStorage.setItem('ailab.guided.term','0'); location.reload(); 1")
        if not check("seeded chat open with its chip", wait_for(f"!!document.querySelector('.schip .ib') && localStorage.getItem('ailab.guided.chat')==={json.dumps(cid)}", 30)):
            return GT.report()
        if ev("!!document.querySelector('#cs-side.cs-show')"):
            ev("document.getElementById('cs-back').click(); 1")

        tap(".schip .ib", 0, "✏ edit session")
        check("sheet opens", wait_for("!!document.querySelector('.ssheet') && /Edit this session/.test(document.querySelector('.ssheet h2').textContent)", 6))
        lay = ev("""(()=>{const s=document.querySelector('.ssheet'), c=s.querySelector('.card'); const els=[...s.querySelectorAll('button,input,select')].filter(e=>e.offsetParent);
          return {sw:c.scrollWidth, cw:c.clientWidth, right:Math.round(c.getBoundingClientRect().right), iw:innerWidth,
          small:els.filter(e=>{const b=e.getBoundingClientRect();return b.height<44||b.width<44}).map(e=>(e.textContent||e.placeholder||e.tagName).trim().slice(0,16)+':'+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height))}})()""")
        shot("01-sheet")
        ok = isinstance(lay, dict)
        check("sheet fits the phone", ok and lay["sw"] <= lay["cw"] + 1 and lay["right"] <= lay["iw"] + 1, lay)
        check("sheet tap targets ≥ 44 px", ok and not lay["small"], lay)
        check("its saved tag is shown", ev(TAGS) == ["#one"], ev(TAGS))

        tap(ADD, 0, "＋ add a tag box")
        check("tag box takes focus", ev(f"document.activeElement===document.querySelector({json.dumps(ADD)})"))
        type_text("alpha")
        check("typing lands in the box", ev(f"document.querySelector({json.dumps(ADD)}).value") == "alpha", ev(f"document.querySelector({json.dumps(ADD)}).value"))
        tap(".ssheet input[type=text]", 0, "name field (leaves the tag box)")
        check("leaving the box keeps the tag", wait_for(f"{TAGS}.includes('#alpha')", 5), ev(TAGS))

        tap(ADD, 0, "＋ add a tag box again")
        type_text("beta,gamma")
        shot("02-typed")
        before = ev(f"[document.querySelector({json.dumps(ADD)}).value, {TAGS}]")
        tap(".ssheet .row .btn.pri", 0, "💾 Save — no Enter pressed")
        check("sheet closes on Save", wait_for("!document.querySelector('.ssheet')", 8), before)
        chip = ev("document.querySelector('.schip') ? document.querySelector('.schip').textContent : ''")
        check("chip shows every tag", all(("#" + t) in str(chip) for t in ("one", "alpha", "beta", "gamma")), chip)
        saved = ev(f"fetch('/api/guided/chat?id='+encodeURIComponent({json.dumps(cid)})).then(r=>r.json()).then(v=>(v.session||{{}}).tags||[])")
        check("gandalf saved every tag", isinstance(saved, list) and {"one", "alpha", "beta", "gamma"} <= set(saved), saved)
        shot("03-saved")
    finally:
        try:
            from forge.chat import index as IX        # noqa: PLC0415
            IX.set_meta(cid, archived=True)
        except Exception as e:                        # noqa: BLE001
            print("   (test chat not archived:", e, ")")
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then:\n"
              "   adb forward tcp:9333 localabstract:chrome_devtools_remote\n   and run this again.")
        sys.exit(2)

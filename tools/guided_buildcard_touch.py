#!/usr/bin/env python3
"""🖼 Show me M5 — build-card pictures + reply picture touch test on the Argus phone (TOUCH_TEST_STANDARD, 2026-11-29).
$0 — no model is called and NO build runs.

Seeds on gandalf: one test chat (marked test → not in the 🗂 Sessions list) whose reply has a 🗺 picture, and one FAKE
finished build `touch-m5-pictures` with 5 steps (flow + ✅ tests · Before|After pictures · a new page · flow + ❌ tests ·
a picture that failed). The fake build has no branch, so ✅ Merge on it answers "nothing to merge" — it can't change code.
Then taps for real: reply picture → full screen → ✕ · build card shows the newest 3 steps, pictures loaded, nothing
wider than the screen, tap targets ≥ 44 px · "Show 2 earlier changes" → 5 · Before/After picture → full screen (2
pictures) → ✕.
Run on gandalf:   python3 ~/ailab/tools/guided_buildcard_touch.py      Pictures: ~/hermes-data/_tmp/touch-m5/"""
from __future__ import annotations

import json
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-m5"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap
BID = "touch-m5-pictures"
SHAS = ["a1b2c3d", "b2c3d4e", "c3d4e5f", "d4e5f6a", "e5f6a7b"]


def _png(path: Path, colour, words: str) -> None:
    from PIL import Image, ImageDraw                  # noqa: PLC0415
    im = Image.new("RGB", (412, 915), colour)
    d = ImageDraw.Draw(im)
    d.rectangle([24, 120, 388, 220], outline=(212, 166, 74), width=4)
    d.text((40, 150), words, fill=(232, 223, 200))
    im.save(path)


def seed() -> str:
    """A chat + a finished fake build that already has every kind of step — nothing is built, nothing is paid."""
    from forge.chat import engine as E                # noqa: PLC0415
    from forge.chat import buildrun as BR             # noqa: PLC0415
    from forge.chat import visual as V                # noqa: PLC0415
    now = time.time()
    c = E.new("lab", tier="underground")
    c["test"] = True                                  # 🧪 stays out of the 🗂 Sessions list
    c["messages"] += [
        {"role": "user", "content": "TEST touch M5: show me the build card pictures", "ts": now},
        {"role": "assistant", "content": "Here is the plan as a picture.", "model": "touch-test", "ts": now,
         "visual": V.from_steps(["Write the page", "Take the pictures", "Draw the card"], hot=2, title="Touch test flow")}]
    c["builds"] = [{"id": BID, "title": "Touch test: build card pictures", "project": "ailab", "started": now - 600}]
    E.save(c)
    d = BR.root() / BID
    shots = d / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    _png(shots / f"{SHAS[1]}_before.png", (20, 30, 45), "BEFORE - old header")
    _png(shots / f"{SHAS[1]}_after.png", (28, 46, 66), "AFTER - new button")
    _png(shots / f"{SHAS[2]}_after.png", (40, 58, 44), "NEW PAGE")
    steps = [
        {"sha": SHAS[0], "subject": "Read the plan -> write the helper -> test it", "files": ["forge/x.py", "forge/tests/test_x.py"],
         "visual": V.from_steps(["Read the plan", "Write the helper", "Test it"], title="Read the plan -> write the helper"),
         "tests": {"passed": 12, "failed": 0}},
        {"sha": SHAS[1], "subject": "Header gets a clear-chat button", "files": ["ailab/web/guided.html"],
         "shots": {"before": f"{SHAS[1]}_before.png", "after": f"{SHAS[1]}_after.png", "page": "ailab/web/guided.html"}},
        {"sha": SHAS[2], "subject": "New help page", "files": ["ailab/web/help.html"],
         "shots": {"before": None, "after": f"{SHAS[2]}_after.png", "page": "ailab/web/help.html"}},
        {"sha": SHAS[3], "subject": "Save the setting; 2 files changed", "files": ["ailab/store.py", "tests/test_store.py"],
         "visual": V.from_steps(["Save the setting", "2 files changed"], title="Save the setting"),
         "tests": {"passed": 48, "failed": 2}},
        {"sha": SHAS[4], "subject": "Restyle the footer", "files": ["ailab/web/site.css", "ailab/guided.py"],
         "shot_error": "the page did not load in 15 s",
         "visual": V.from_steps(["Restyle the footer", "2 files changed"], title="Restyle the footer")},
    ]
    (d / "steps.json").write_text(json.dumps(steps))
    (d / "order.json").write_text(json.dumps({"repo_path": str(Path.home() / "ailab"), "test": True}))
    (d / "stage_times.json").write_text(json.dumps({"plan": now - 600, "build": now - 540, "test": now - 200,
                                                     "handoff": now - 80, "ok": now - 60}))
    (d / "build.json").write_text(json.dumps({
        "id": BID, "chat": c["id"], "title": "Touch test: build card pictures", "project": "ailab", "slug": "",
        "order_file": "order.json", "state": "built", "started": now - 600, "finished": now - 60,
        "night": date.today().isoformat(), "pid": 0, "note": "", "test": True}))
    return c["id"]


LAYOUT = """(()=>{const box=document.getElementById('brsteps'); const s=[...box.querySelectorAll('button')].filter(e=>e.offsetParent);
  const im=[...box.querySelectorAll('.ba img')];
  return {sw:document.documentElement.scrollWidth, w:innerWidth, steps:box.querySelectorAll('.bstep').length,
  imgs:im.length, loaded:im.filter(i=>i.complete&&i.naturalWidth>0).length,
  wide:[...box.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>innerWidth+1).length,
  small:s.filter(e=>{const b=e.getBoundingClientRect();return b.height<44||b.width<44}).map(e=>(e.getAttribute('aria-label')||e.textContent).slice(0,18)+':'+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height)),
  ok:box.querySelectorAll('.tile.ok').length, bad:box.querySelectorAll('.tile.bad').length, flows:box.querySelectorAll('.vis .node').length,
  err:[...box.querySelectorAll('.note')].filter(e=>/No picture of the page/.test(e.textContent)).length}})()"""


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    if not check("phone answers", GT.TG._argus_up()):
        return GT.report()
    cid = seed()
    check("test chat + fake build seeded", bool(cid), cid)
    GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", GT.URL, "com.android.chrome", timeout=20)
    time.sleep(6)
    for i in range(6):
        try:
            GT.forward(); GT.cdp.goto(GT.URL, url_hint="8850"); break
        except OSError:
            if i == 5: raise
            time.sleep(5)
    time.sleep(3)
    term_was = ev("localStorage.getItem('ailab.guided.term')")
    ev(f"localStorage.setItem('ailab.guided.chat', {json.dumps(cid)}); localStorage.setItem('ailab.guided.term','0'); "
       "localStorage.setItem('ailab.guided.chatonly','0'); localStorage.setItem('ailab.guided.mini','1'); location.reload(); 1")
    try:
        if not check("seeded chat open", wait_for(f"!!document.querySelector('.msg .vis') && localStorage.getItem('ailab.guided.chat')==={json.dumps(cid)}", 30)):
            return GT.report()
        if ev("!!document.querySelector('#cs-side.cs-show')"):
            ev("document.getElementById('cs-back').click(); 1")

        # ── the reply's picture: tap → full screen → ✕ ──
        tap(".msg .vis", 0, "🗺 reply picture")
        check("reply picture opens full screen", wait_for("!!document.querySelector('.visov .vis.big')", 6))
        shot("01-reply-big")
        tap(".visov .x", 0, "✕ Close")
        check("full screen closes", wait_for("!document.querySelector('.visov')", 6))

        # ── the build card ──
        check("build card shows steps", wait_for("document.querySelectorAll('#brsteps .bstep').length===3", 30),
              ev("document.querySelectorAll('#brsteps .bstep').length"))
        ev("document.getElementById('brsteps').scrollIntoView({block:'start',behavior:'instant'}); 1")
        wait_for("(()=>{const im=[...document.querySelectorAll('#brsteps .ba img')]; return im.length>0 && im.every(i=>i.complete&&i.naturalWidth>0)})()", 15)
        lay = ev(LAYOUT)
        shot("02-card-newest3")
        ok = isinstance(lay, dict)
        check("newest 3 steps drawn", ok and lay["steps"] == 3, lay)
        check("pictures loaded", ok and lay["imgs"] >= 1 and lay["loaded"] == lay["imgs"], lay)
        check("no sideways scroll", ok and lay["sw"] <= lay["w"] + 1 and not lay["wide"], lay)
        check("card tap targets ≥ 44 px", ok and not lay["small"], lay)
        check("❌ failed + ✅ passed tiles", ok and lay["bad"] >= 1, lay)
        check("failed-picture note in plain words", ok and lay["err"] == 1, lay)
        check("flow drawn for back-end steps", ok and lay["flows"] >= 2, lay)
        check("a flow has no second title", ev("document.querySelectorAll('#brsteps .vis h3').length") == 0)

        tap("#brsteps > button.btn", 0, "Show 2 earlier changes")
        check("all 5 steps shown", wait_for("document.querySelectorAll('#brsteps .bstep').length===5", 8),
              ev("document.querySelectorAll('#brsteps .bstep').length"))
        wait_for("(()=>{const im=[...document.querySelectorAll('#brsteps .ba img')]; return im.length===3 && im.every(i=>i.complete&&i.naturalWidth>0)})()", 15)
        lay = ev(LAYOUT)
        shot("03-card-all5")
        ok = isinstance(lay, dict)
        check("3 pictures loaded (Before, After, New page)", ok and lay["imgs"] == 3 and lay["loaded"] == 3, lay)
        check("✅ all-passed tile", ok and lay["ok"] >= 1, lay)
        check("still no sideways scroll", ok and lay["sw"] <= lay["w"] + 1 and not lay["wide"], lay)

        tap("#brsteps .ba button", 0, "Before picture")
        check("Before | After opens full screen", wait_for("document.querySelectorAll('.visov .ba img').length===2", 6),
              ev("document.querySelectorAll('.visov .ba img').length"))
        big = ev("(()=>{const o=document.querySelector('.visov'); return {sw:o.scrollWidth, cw:o.clientWidth}})()")
        check("full screen fits the phone", isinstance(big, dict) and big["sw"] <= big["cw"] + 1, big)
        shot("04-before-after-big")
        tap(".visov .x", 0, "✕ Close")
        check("full screen closes again", wait_for("!document.querySelector('.visov')", 6))
        merge = ev("[...document.querySelectorAll('#brafter button')].map(b=>b.textContent).join(' | ')")
        check("nothing merged, nothing started", "Undo" not in str(merge), merge)
    finally:
        if term_was is not None:
            ev(f"localStorage.setItem('ailab.guided.term', {json.dumps(term_was)}); 1")
        ev("localStorage.setItem('ailab.guided.mini','0'); 1")
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then:\n"
              "   adb forward tcp:9333 localabstract:chrome_devtools_remote\n   and run this again.")
        sys.exit(2)

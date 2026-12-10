#!/usr/bin/env python3
"""🎨✍ Design sprint touch test on the Argus phone (TOUCH_TEST_STANDARD). $0 — no picture is made, nothing is filed.

Covers what the 2026-12-10 design-sprint handoff left outstanding, plus Stage 5's ✍ words:

  the picker   ✏️ Edit on the "Design sprint" recipe → 🎯 pick chips, the group filter, kind chips, the ✍ Words box
               appearing only for a kind that leaves room for a headline, ✋ "ones I tick" and its target list
               scrolling INSIDE its own box, and the live "N pictures = …" line following the taps
  the standards no sideways scroll · every tap target ≥ 44 px · main text ≥ 17 px (his UI standard)
  the approve  🏷 on a design take → the view screen, the 48/96/192 px icon previews, the ✍ row, and whether the
  screen      buttons still clear the phone keyboard with the headline box focused

Never taps ▶ Run (it spends time and the card), 💾 Save recipe (it would rewrite his recipe), ✍ Set the words,
🏷 Use this one, 🔁 Redo or 🗑 Delete. The approve-screen half needs one finished design run to exist; with none
it is reported as not checked, never as a pass.

Run on gandalf:   python3 ~/ailab/tools/design_sprint_touch.py        Pictures: ~/hermes-data/_tmp/touch-design/
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-design"
GT.HINT = "8780"
URL = "http://10.0.2.2:8780/studio/media?tool=productions#recipes"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap

LAYOUT = """(()=>{const big=e=>{const b=e.getBoundingClientRect();return b.height>=44&&b.width>=44};
  const vis=[...document.querySelectorAll('button,select,summary,input:not([type=hidden])')].filter(e=>e.offsetParent);
  const small=vis.filter(e=>!big(e)).map(e=>(e.id||e.textContent||e.placeholder||'').trim().slice(0,24));
  const main=[...document.querySelectorAll('.sub,.rcard b,label,#rcAim')].filter(e=>e.offsetParent)
    .map(e=>parseFloat(getComputedStyle(e).fontSize));
  const wide=[...document.querySelectorAll('*')].filter(e=>e.offsetParent&&e.getBoundingClientRect().right>innerWidth+1)
    .map(e=>e.id||e.className||e.tagName).slice(0,5);
  return {w:innerWidth, sw:document.documentElement.scrollWidth, small, wide,
          mainMin: main.length?Math.min(...main):0}})()"""


def layout(name: str) -> None:
    lay = ev(LAYOUT)
    ok = isinstance(lay, dict)
    check(f"{name}: no sideways scroll", ok and lay["sw"] <= lay["w"] + 1 and not lay["wide"], lay)
    check(f"{name}: tap targets ≥ 44 px", ok and not lay["small"], lay.get("small") if ok else lay)
    check(f"{name}: text ≥ 17 px", ok and lay["mainMin"] >= 17, lay.get("mainMin") if ok else lay)


def kind_chip(kind: str, label: str) -> bool:
    """Tap one 🎨 kind chip by its id, whatever its position in the row."""
    got = ev(f"(()=>{{const b=document.querySelector('#rcKinds [data-kind={kind!r}]');"
             " if(!b) return 0; b.id='dsk'; return 1})()")
    return bool(got) and tap("#dsk", 0, label)


def open_picker() -> bool:
    ev("(()=>{const d=document.querySelector('[data-rid=\"design-sprint\"] details'); if(d) d.open=true;"
       " const b=document.querySelector('[data-rid=\"design-sprint\"][data-r=\"edit\"]'); if(b) b.id='dsedit';"
       " return !!b})()")
    if not check("the Design sprint recipe is listed", ev("!!document.getElementById('dsedit')")):
        return False
    tap("#dsedit", 0, "✏️ Edit on Design sprint")
    return check("the design picker opens", wait_for("!document.getElementById('rcDesign').classList.contains('hide')"
                                                    " && document.querySelectorAll('#rcKinds [data-kind]').length>=9", 15),
                 ev("document.querySelectorAll('#rcKinds [data-kind]').length"))


def main() -> int:                                   # noqa: C901 — one straight path through the screen, read top down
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
            if i == 5:
                raise
            time.sleep(5)
    ev(f"location.href={URL!r}")                     # another session may have left a different 8780 page in this tab
    time.sleep(4)
    ev("(()=>{const b=document.getElementById('rcBox'); if(b){b.open=true; b.scrollIntoView()} return 1})()")
    time.sleep(2)
    shot("00-recipes")
    if not check("🧾 Recipes list painted", wait_for("document.querySelectorAll('#rcList .rcard').length>0", 30),
                 ev("(document.getElementById('rcList')||{}).textContent")):
        return GT.report()
    if not open_picker():
        return GT.report()
    shot("01-picker")
    layout("picker")

    # 🎯 the pick chips — four of them, and the ticked-targets box only shows for ✋ ones I tick
    check("🎯 four pick chips", ev("document.querySelectorAll('#rcPick [data-pick]').length") == 4,
          ev("document.querySelectorAll('#rcPick [data-pick]').length"))
    check("target list hidden until ✋", ev("document.getElementById('rcTgtBox').classList.contains('hide')"))
    ev("(()=>{const b=document.querySelector('#rcPick [data-pick=\"hand\"]'); if(b) b.id='dshand'; return !!b})()")
    tap("#dshand", 0, "✋ Ones I tick")
    if check("✋ opens the target list", wait_for("!document.getElementById('rcTgtBox').classList.contains('hide')"
                                                " && document.querySelectorAll('#rcTgts [data-tid]').length>0", 20),
             ev("document.querySelectorAll('#rcTgts [data-tid]').length")):
        box = ev("(()=>{const d=document.getElementById('rcTgts'); const b=d.getBoundingClientRect();"
                 " return {ch:d.clientHeight, sh:d.scrollHeight, h:Math.round(b.height), vh:innerHeight,"
                 " right:Math.round(b.right), rows:d.querySelectorAll('[data-tid]').length}})()")
        ok = isinstance(box, dict)
        check("the target list scrolls inside its own box",
              ok and box["sh"] > box["ch"] + 4 and box["h"] <= box["vh"] * 0.75, box)
        check("the status dots are drawn", ev("document.querySelectorAll('#rcTgts .dot').length") > 0)
        ev("(()=>{const c=document.querySelector('#rcTgts [data-tid]'); if(c){c.id='dstgt'; return c.getAttribute('data-tid')} return ''})()")
        tap("#dstgt", 0, "tick the first system")
        check("a ticked system reaches the aim line", wait_for("/match your pick|pictures =/.test(document.getElementById('rcAim').textContent)", 10),
              ev("document.getElementById('rcAim').textContent"))
        layout("target list open")
        shot("02-targets")

    # ✍ Stage 5: the Words box belongs to the kinds that leave room for a headline — and to no others
    ev("(()=>{[...document.querySelectorAll('#rcKinds [data-kind][aria-pressed=\"true\"]')].forEach(b=>b.click()); return 1})()")
    time.sleep(1)
    check("✍ Words box hidden with nothing ticked", ev("document.getElementById('rcWordsBox').classList.contains('hide')"))
    if kind_chip("icon", "🔳 App icon"):
        check("✍ Words box stays away for an icon", wait_for("document.getElementById('rcWordsBox').classList.contains('hide')", 6),
              ev("document.getElementById('rcWordsBox').className"))
    if kind_chip("hero", "🖼 Website hero"):
        check("✍ Words box appears for a hero", wait_for("!document.getElementById('rcWordsBox').classList.contains('hide')", 8),
              ev("document.getElementById('rcWordsBox').className"))
        tap("#rcWords", 0, "✍ Words box")
        check("the headline box takes focus on touch", ev("(document.activeElement||{}).id") == "rcWords",
              ev("(document.activeElement||{}).id"))
        GT.TG._adb("shell", "input", "keyevent", "111", timeout=10)      # hide the keyboard (Esc)
        time.sleep(1)
        layout("words box open")
        shot("03-words")
    if kind_chip("hero", "🖼 Website hero (untick)"):
        check("unticking the last headline kind hides the box again",
              wait_for("document.getElementById('rcWordsBox').classList.contains('hide')", 8))

    # 🏷 the approve screen — needs one finished design run; with none, say so instead of passing
    runs = ev("""(async()=>{const r=await fetch('/api/productions');const d=await r.json();
      for(const p of (d.items||[])){const q=await (await fetch('/api/productions/'+encodeURIComponent(p.id))).json();
        const pt=((q.production||{}).parts||[]).find(x=>(x.meta||{}).design&&(x.takes||[]).some(t=>t.ok&&t.path));
        if(pt) return {pid:p.id, part:pt.id, design:pt.meta.design}}
      return null})()""", t=40)
    if not (isinstance(runs, dict) and runs.get("pid")):      # ev() hands back {_err: …} when the link hiccups
        check("🏷 approve screen checked", False, "NOT CHECKED — no finished design run on this box yet; "
                                                 "run a 12-picture `needs` sprint, then run this test again")
        return GT.report()
    ev(f"location.hash='#p={runs['pid']}'")
    time.sleep(4)
    ev(f"window.hxApprove({runs['part']!r},0)")
    if not check("🏷 the approve view screen opens", wait_for("!document.getElementById('apv').classList.contains('hide')"
                                                            " && !!document.getElementById('apvPic').src", 20)):
        return GT.report()
    time.sleep(2)
    shot("04-approve")
    layout("approve screen")
    check("the picture is not taller than the screen",
          ev("(()=>{const b=document.getElementById('apvPic').getBoundingClientRect(); return b.height<=innerHeight*0.6})()"))
    if ev("document.getElementById('apvRole').value") == "icon":
        check("the 48 px icon preview is drawn",
              ev("(()=>{const f=document.querySelectorAll('#apvSizes img'); return f.length>=3 &&"
                 " [...f].every(i=>i.complete && i.naturalWidth>0)})()"),
              ev("document.querySelectorAll('#apvSizes img').length"))
    wordy = ev("!document.getElementById('apvWordsBox').classList.contains('hide')")
    check(f"✍ row shown for a {runs['design']} take", bool(wordy) == (runs["design"] in ("keyart", "feature", "hero", "ad")),
          {"design": runs["design"], "words_row": bool(wordy)})
    if wordy:
        tap("#apvWords", 0, "✍ Headline box")
        time.sleep(2)                                # let the keyboard come up before measuring what it covers
        clear = ev("(()=>{const b=document.getElementById('apvType').getBoundingClientRect();"
                   " return {top:Math.round(b.top), bottom:Math.round(b.bottom), vh:innerHeight}})()")
        check("✍ Set the words clears the keyboard", isinstance(clear, dict) and clear["bottom"] <= clear["vh"], clear)
        shot("05-keyboard")
        GT.TG._adb("shell", "input", "keyevent", "111", timeout=10)
        time.sleep(1)
    check("← → version buttons are there", ev("!!document.getElementById('apvPrev') && !!document.getElementById('apvNext')"))
    ev("document.getElementById('apvBack').click()")
    check("← Back closes the view screen", wait_for("document.getElementById('apv').classList.contains('hide')", 8))
    return GT.report()


if __name__ == "__main__":
    sys.exit(main())

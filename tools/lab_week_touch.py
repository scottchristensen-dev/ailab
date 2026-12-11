#!/usr/bin/env python3
"""🧪 AI Lab week touch test (12-05 → 12-11 backlog) on the Argus phone (TOUCH_TEST_STANDARD). $0.

Covers every Lab screen the week's handoffs left "Argus owed":
  Desk          🎨 Make mode chip, ✨ improve/rewrite buttons, 🔒 privacy cycle, the 🔞 adult switch (2026-12-11)
  /charproj     ① ② ③ step bar, ▶ Next line, the 🧬 Character LoRA box (12-09 L1: dataset doctor + outfit mode)
  /builds       tabs + list
  /projects /craft /improve   the 12-09 audit pages, re-checked after this week's merges
Each page: no sideways scroll · tap targets ≥ 44 px · main text ≥ 17 px · a screenshot.

Never taps ▶ Send, ▶ train, ✅ approve, 🧺 make set, or anything that spends money, sends a message or writes his data.
Run on gandalf:   python3 ~/ailab/tools/lab_week_touch.py        Pictures: ~/hermes-data/_tmp/touch-labweek/
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-labweek"
GT.HINT = "8850"
BASE = "http://10.0.2.2:8850"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap

LAYOUT = """(()=>{const big=e=>{const b=e.getBoundingClientRect();return b.height>=44&&b.width>=44};
  const vis=[...document.querySelectorAll('button,select,summary,a.btn,input:not([type=hidden]):not([type=file]):not([type=radio]):not([type=checkbox])')]
    .filter(e=>e.offsetParent&&getComputedStyle(e).visibility!=='hidden');
  const small=vis.filter(e=>!big(e)).map(e=>(e.id||e.textContent||e.placeholder||'').trim().slice(0,24));
  const main=[...document.querySelectorAll('p,li,label,.note,.t,main div')].filter(e=>e.offsetParent&&e.childNodes.length
    &&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim().length>8)).map(e=>parseFloat(getComputedStyle(e).fontSize));
  const wide=[...document.querySelectorAll('body *')].filter(e=>e.offsetParent&&e.getBoundingClientRect().right>innerWidth+1
    &&!e.closest('[data-scroll-x],.worktabs,.chips,.sugg')).map(e=>e.id||String(e.className).slice(0,30)||e.tagName).slice(0,5);
  return {w:innerWidth, sw:document.documentElement.scrollWidth, small:small.slice(0,8), nsmall:small.length, wide,
          mainMin: main.length?Math.min(...main):0}})()"""


def _webview_box() -> tuple[int, int] | None:
    import re
    xml = GT.TG._ui_dump() or ""
    for pat in (r'class="android\.webkit\.WebView"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',
                r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"[^>]*class="android\.webkit\.WebView"'):
        m = re.search(pat, xml)
        if m:
            return int(m.group(2)), int(m.group(4))
    return None


def tap_top(sel: str, label: str) -> bool:
    """Header buttons (2026-12-11 Owed run: 🎨 at css y≈20 landed on Chrome's address bar). At the page top Chrome's
    toolbar is shown and the WebView's TOP is true, so measure from the top. Address bar opened anyway → Back, fail."""
    ev("window.scrollTo(0,0)")
    time.sleep(1.5)
    r = ev(f"(()=>{{const e=document.querySelector({sel!r}); if(!e) return null; const b=e.getBoundingClientRect();"
           " return [b.x,b.y,b.width,b.height,devicePixelRatio]})()")
    box = _webview_box()
    if not isinstance(r, list) or not box:
        return check(f"tap {label}", False, {"rect": r, "webview": box})
    x, y, w, h, dpr = r
    xd, yd = round((x + w / 2) * dpr), round(box[0] + (y + h / 2) * dpr)
    GT.TG._adb("shell", "input", "tap", str(xd), str(yd), timeout=10)
    time.sleep(1.5)
    if not _webview_box():                                   # the address bar / tab grid took the tap
        GT.TG._adb("shell", "input", "keyevent", "4", timeout=10)
        time.sleep(1.5)
        return check(f"tap {label}", False, f"hit Chrome's toolbar at ({xd},{yd}) — pressed Back")
    return check(f"tap {label}", True, f"{round(w)}×{round(h)} css px at ({xd},{yd})")


def layout(name: str) -> None:
    lay = ev(LAYOUT)
    ok = isinstance(lay, dict)
    check(f"{name}: no sideways scroll", ok and lay["sw"] <= lay["w"] + 1 and not lay["wide"], lay)
    check(f"{name}: tap targets ≥ 44 px", ok and not lay["nsmall"], lay.get("small") if ok else lay)
    check(f"{name}: text ≥ 17 px", ok and lay["mainMin"] >= 17, lay.get("mainMin") if ok else lay)


def open_page(path: str, ready: str, name: str, t: float = 30) -> bool:
    ev(f"location.href={BASE + path!r}")
    time.sleep(4)
    ok = check(f"{name} loads", wait_for(ready, t), ev("document.title"))
    time.sleep(1)
    return ok


def by_text(sel: str, rx: str, tag: str) -> bool:
    """Give the first visible element matching sel whose text matches rx the id `tag` (for GF.tap)."""
    return bool(ev(f"(()=>{{const e=[...document.querySelectorAll({sel!r})].find(x=>x.offsetParent&&/{rx}/.test(x.textContent));"
                   f" if(!e) return 0; e.id={tag!r}; e.scrollIntoView({{block:'center'}}); return 1}})()"))


def desk() -> None:
    if not open_page("/", "!!document.getElementById('box') && !!document.getElementById('m-make')", "🖥 Desk"):
        return
    shot("00-desk")
    layout("Desk")
    tap_top("#m-make", "🎨 Make chip")
    check("🎨 Make chip turns on", wait_for("document.getElementById('m-make').getAttribute('aria-checked')==='true'", 6))
    p0 = ev("document.getElementById('privacy').textContent")
    tap_top("#privacy", "🔒 privacy")
    check("🔒 privacy cycles", wait_for(f"document.getElementById('privacy').textContent!=={p0!r}", 6), p0)
    for _ in range(4):                                   # back to where it was — this is his setting, not the test's
        if ev("document.getElementById('privacy').textContent") == p0:
            break
        tap_top("#privacy", "🔒 privacy (restore)")
        time.sleep(1)
    check("🔒 privacy restored", ev("document.getElementById('privacy').textContent") == p0)
    adult = ev("!!document.getElementById('adult')")
    if check("🔞 adult switch on the Desk", adult):
        a0 = ev("document.getElementById('adult').getAttribute('aria-pressed')")
        tap_top("#adult", "🔞 adult")
        check("🔞 shows its plan line", wait_for("document.getElementById('adult').getAttribute('aria-pressed')!==" + repr(a0), 6))
        shot("01-adult")
        layout("Desk with 🔞")
        tap_top("#adult", "🔞 adult (restore)")
        time.sleep(1)
        for _ in range(4):                               # 🔞 on moved a 🌐 chat to 🔒 — put his privacy back
            if ev("document.getElementById('privacy').textContent") == p0:
                break
            tap_top("#privacy", "🔒 privacy (restore after 🔞)")
        check("🔒 privacy restored after 🔞", ev("document.getElementById('privacy').textContent") == p0)
    if by_text("button", "✨", "lwImp"):
        check("✨ improve button is big enough", ev("(()=>{const b=document.getElementById('lwImp').getBoundingClientRect();"
                                                   "return b.width>=44&&b.height>=44})()"))


def charproj() -> None:
    pid = ev("(async()=>{const d=await (await fetch('/api/charproj')).json(); return ((d.projects||[])[0]||{}).id||''})()", t=20)
    if not open_page("/charproj" + (f"?id={pid}" if pid else ""), "document.querySelectorAll('#main > *').length>0", "🎬 /charproj"):
        return
    if not pid:
        check("/charproj project view", False, "NOT CHECKED — no character project on this box yet")
        layout("/charproj list")
        return
    if not check("① ② ③ step bar", wait_for("document.querySelectorAll('nav.steps .step').length===3", 15),
                 ev("document.querySelectorAll('nav.steps .step').length")):
        return
    check("▶ Next line", ev("!!document.querySelector('.nextl')"))
    shot("02-charproj")
    layout("/charproj step")
    for i in range(3):
        ev(f"document.querySelectorAll('nav.steps .step')[{i}].id='lwStep'")
        tap("#lwStep", 0, f"step {i + 1}")
        check(f"step {i + 1} opens", wait_for(f"document.querySelectorAll('nav.steps .step')[{i}].getAttribute('aria-current')==='step'", 8))
        layout(f"/charproj step {i + 1}")
        shot(f"03-step{i + 1}")
        if ev("[...document.querySelectorAll('b')].some(b=>/🧬 Character LoRA/.test(b.textContent))"):
            ev("[...document.querySelectorAll('b')].find(b=>/🧬 Character LoRA/.test(b.textContent)).scrollIntoView({block:'start'})")
            time.sleep(1)
            shot("04-lora-box")
            check("🧬 LoRA box shows its state", True, ev("[...document.querySelectorAll('b')].find(b=>/🧬/.test(b.textContent)).textContent"))


def simple(path: str, ready: str, name: str, n: str) -> None:
    if open_page(path, ready, name):
        shot(n)
        layout(name)


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    if not check("phone answers", GT.TG._argus_up()):
        return GT.report()
    GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", BASE + "/", "com.android.chrome", timeout=20)
    time.sleep(8)
    for i in range(6):
        try:
            GT.forward(); GT.cdp.goto(BASE + "/", url_hint=GT.HINT); break
        except OSError:
            if i == 5:
                raise
            time.sleep(5)
    for part in (desk, charproj):                       # one screen breaking doesn't hide the others' results
        try:
            part()
        except RuntimeError as e:
            check(f"{part.__name__} finished", False, str(e)[:200])
            GT.TG._adb("shell", "input", "keyevent", "4", timeout=10)
    simple("/builds", "!!document.getElementById('list')", "🗂 /builds", "05-builds")
    simple("/projects", "document.body.textContent.length>200", "/projects", "06-projects")
    simple("/craft", "document.body.textContent.length>200", "/craft", "07-craft")
    simple("/improve", "document.body.textContent.length>200", "/improve", "08-improve")
    return GT.report()


if __name__ == "__main__":
    sys.exit(main())

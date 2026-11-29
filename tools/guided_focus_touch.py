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
ev, check, wait_for, shot = GT.ev, GT.check, GT.wait_for, GT.shot
import json                                          # noqa: E402


POPUP_NO = ("No thanks", "No Thanks", "Not now", "Dismiss", "Block", "Don\u2019t allow", "Don't allow")


def dismiss_popup(xml: str) -> bool:
    """Tap the safe 'no' button of a Chrome / Android prompt (notifications, sign-in, translate) that hides the page."""
    import re
    for label in POPUP_NO:
        for pat in (rf'<node[^>]*text="{re.escape(label)}"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',
                    rf'<node[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"[^>]*text="{re.escape(label)}"'):
            m = re.search(pat, xml)
            if m:
                x1, y1, x2, y2 = map(int, m.groups())
                GT.TG._adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2), timeout=10)
                print(f"   (closed a phone prompt: tapped “{label}”)")
                return True
    return False


def webview_bottom() -> int:
    """Bottom of Chrome's page area in device px. Android keeps reporting the WebView's old TOP when Chrome hides its
    toolbar (Argus 2026-11-27: taps landed ~105 css px low), but the bottom stays put — so measure from the bottom."""
    import re
    import time
    xml = ""
    for _ in range(4):                       # a dump taken mid-animation / just after a cold boot can miss the WebView
        xml = GT.TG._ui_dump() or ""
        for pat in (r'<node[^>]*class="android\.webkit\.WebView"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',
                    r'<node[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"[^>]*class="android\.webkit\.WebView"'):
            for m in re.finditer(pat, xml):
                return int(m.group(4))
        dismiss_popup(xml)                   # Chrome's own prompts cover the page (2026-11-29: "notifications … No thanks")
        time.sleep(2)
    try:
        GT.OUT.mkdir(parents=True, exist_ok=True); (GT.OUT / "ui-dump-no-webview.xml").write_text(xml)
    except Exception:
        pass
    raise RuntimeError(f"Can't find Chrome's page area on the phone screen (screen dump saved: {GT.OUT}/ui-dump-no-webview.xml)")


def tap(sel: str, i: int = 0, label: str = "") -> bool:
    """Like guided_touch.tap, but waits until the element and Chrome's toolbar stop moving before measuring."""
    q = f"document.querySelectorAll({json.dumps(sel)})[{i}]"
    ev(f"(()=>{{const e={q}; if(e) e.scrollIntoView({{block:'center',behavior:'instant'}}); return 1}})()")
    # center can still sit under a tall fixed footer (2026-11-29: plan panel open = ~45 % of the phone) — lift it clear
    ev(f"(()=>{{const e={q}, ft=document.querySelector('footer'); if(!e||!ft||getComputedStyle(ft).position!=='fixed'||e.closest('footer')||e.closest('dialog[open]')) return 0;"
       f" const b=e.getBoundingClientRect(), top=ft.getBoundingClientRect().y; const d=b.y+b.height+12-top; if(d>0) window.scrollBy(0,d); return d}})()")
    rect = f"(()=>{{const e={q}; if(!e) return null; const b=e.getBoundingClientRect(); return [b.x,b.y,b.width,b.height,devicePixelRatio,innerHeight]}})()"
    last, top = None, None
    for _ in range(6):
        time.sleep(0.6)
        r, t = ev(rect), webview_bottom()
        if r == last and t == top:
            break
        last, top = r, t
    if not isinstance(last, list):
        return check(f"tap {label or sel}", False, "not on screen")
    x, y, w, h, dpr, ih = last
    if w < 1 or h < 1:
        return check(f"tap {label or sel}", False, "not on screen (no size)")
    hidden = ev(f"(()=>{{const e={q}, b=e.getBoundingClientRect(), ft=document.querySelector('footer');"
                f" const top=document.elementFromPoint(b.x+b.width/2, b.y+b.height/2); if (top && (top===e || e.contains(top))) return false;"
                f" if (!ft || e.closest('footer') || e.closest('dialog[open]') || getComputedStyle(ft).position !== 'fixed') return false;"
                f" return b.y + b.height/2 > ft.getBoundingClientRect().y}})()")
    # dialog[open] = showModal top layer: nothing in the page can cover it (2026-11-28: lightbox ✕ Close false alarm)
    hidden = hidden is True                                  # an eval error is not "hidden" (2026-11-28: Improve has no footer)
    if hidden:
        return check(f"tap {label or sel}", False, "hidden behind the bottom bar")
    xd, yd = round((x + w / 2) * dpr), round(top - (ih - (y + h / 2)) * dpr)          # top = WebView bottom here
    hit = ev(f"(()=>{{const e=document.elementFromPoint({x + w / 2},{y + h / 2}); return e ? (e.id || e.tagName.toLowerCase()) + ' ' + (e.textContent || '').trim().slice(0, 24) : ''}})()")
    GT.TG._adb("shell", "input", "tap", str(xd), str(yd), timeout=10)
    time.sleep(1.5)
    return check(f"tap {label or sel}", True, f"{w:.0f}×{h:.0f} css px at ({xd},{yd}) → {hit}")


def tap_until(sel: str, i: int, label: str, done: str) -> bool:
    """Tap, confirm with `done` (JS); one retry if the phone dropped the tap (seen on Argus mid-scroll)."""
    tap(sel, i, label)
    if ev(done):
        return True
    time.sleep(1)
    tap(sel, i, label + " (again)")
    return bool(ev(done))

LAYOUT = """(()=>{const s=[...document.querySelectorAll('button,select,textarea,input,a.ib,label.btn')].filter(e=>e.offsetParent);
  const big=e=>{const b=e.getBoundingClientRect();return b.height>=44&&b.width>=44};
  const small=s.filter(e=>!big(e)&&!(/^(radio|checkbox)$/.test(e.type)&&e.closest('label')&&big(e.closest('label')))).map(e=>(e.id||e.textContent||'').trim().slice(0,20));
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
    mi = mi if isinstance(mi, int) and mi >= 0 else 0
    check("🔍 Explain selected", tap_until("#fmodes button", mi, "🔍 Explain",
          f"document.querySelectorAll('#fmodes button')[{mi}].getAttribute('aria-pressed')==='true'"), "")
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
    check("no keyboard pop-up on a finger tap", ev("document.activeElement && document.activeElement.id") != "wnotetext",
          ev("document.activeElement && document.activeElement.id"))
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

#!/usr/bin/env python3
"""🧭 Guided touch test on the Argus phone (TOUCH_TEST_STANDARD, G5b/G5c, 2026-11-27).

Real touch: `adb shell input tap` at element centres measured in the phone's Chrome (DevTools). Pictures of each step
land in ~/hermes-data/_tmp/touch-guided/. Run on gandalf:   python3 ~/ailab/tools/guided_touch.py [--spend]
Without --spend it stops at the ✋ spend card and taps "No" (nothing is paid). With --spend it taps OK (a few cents)."""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path

HOME = Path.home()
sys.path[:0] = [str(HOME / "hermes"), str(HOME / "hermes" / "dist" / "hermes-local")]
from forge.labcapture import targets as TG          # noqa: E402
from forge.labcapture import phone                  # noqa: E402
from hermes_local.argus import cdp                  # noqa: E402

URL = "http://10.0.2.2:8850/guided"
OUT = HOME / "hermes-data" / "_tmp" / "touch-guided"
HINT = "8850"   # which phone tab ev()/shot() talk to — Hermes pages (8780) set GT.HINT = "8780" (2026-11-29)
SPEND = "--spend" in sys.argv
RES: list[tuple[str, bool, str]] = []

# 📱 2026-12-02 (Scott, "my machine is limited"): a touch test that STARTED the Argus phone stops it again in report()
# (~5 GB of RAM + swap back). A phone that was already running is left alone. HERMES_TOUCH_KEEP_PHONE=1 keeps it
# (back-to-back tests: set it for all but the last). Every *_touch.py boots through GT.phone.boot and ends in report().
BOOTED = {"by_us": False}
_phone_boot = phone.boot


def _boot_and_mark(*a, **k):
    if not BOOTED["by_us"]:
        import atexit                                         # noqa: PLC0415
        atexit.register(release_phone)    # 12-02: a test that ends early (📵 busy → SystemExit, a crash) never reaches report()
    BOOTED["by_us"] = True
    return _phone_boot(*a, **k)


phone.boot = _boot_and_mark


def release_phone() -> bool:
    if not BOOTED["by_us"] or os.environ.get("HERMES_TOUCH_KEEP_PHONE"):
        return False
    BOOTED["by_us"] = False
    try:
        TG._adb("emu", "kill", timeout=20)
    except Exception:  # noqa: BLE001 — never fail a test run over cleanup
        pass
    time.sleep(6)
    try:                                   # `emu kill` can leave a stuck qemu holding ~5 GB (seen 12-02) — end it too
        if phone.end_wedged() if not TG._argus_up() else False:
            print("   📱 (the emulator ignored 'emu kill' — ended it)", flush=True)
    except Exception:  # noqa: BLE001
        pass
    print("   📱 test phone stopped (this test started it) — HERMES_TOUCH_KEEP_PHONE=1 keeps it on", flush=True)
    return True


class Ctl:
    cancelled = threading.Event()
    stopped = threading.Event()

    def phase(self, s):
        print("  ", s, flush=True)


def check(name, ok, info=""):
    RES.append((name, bool(ok), str(info)))
    print(f"{'✅' if ok else '❌'} {name}{' — ' + str(info) if info else ''}", flush=True)
    return ok


_LINK = ("socket", "closed", "connect", "refused", "reset", "handshake", "remote end")


def _dropped(e) -> bool:
    return any(k in str(e).lower() for k in _LINK)


_OWNER = f"touch:{Path(sys.argv[0]).stem}:{__import__('os').getpid()}"
_HELD = [False]


def _hold() -> None:
    """📱 One tester on the phone at a time (forge/broker/phone.py, 2026-11-29): take the lease on the first eval
    (wait up to 10 min for another session's test), refresh it on every eval, give it back at exit."""
    try:
        from forge.broker import phone as PH                    # noqa: PLC0415
    except Exception:                                           # noqa: BLE001 — older hermes: no lease, test as before
        return
    if _HELD[0]:
        PH.beat(_OWNER)
        return
    r = PH.take(_OWNER, wait_s=600, say=print)
    if not r["ok"]:
        print(f"📵 The phone is still busy — {r['owner']} has been testing since "
              f"{time.strftime('%H:%M', time.localtime(r['since']))}. Run this again when it's done.")
        raise SystemExit(3)
    _HELD[0] = True
    import atexit                                               # noqa: PLC0415
    atexit.register(PH.end, _OWNER)


def ev(expr, t=20):
    """One JS eval on the phone. The DevTools link drops now and then (2026-11-29: twice ~2 min into a run) —
    re-forward the socket and try again, up to 2 times, before giving up."""
    _hold()
    for n in range(3):
        try:
            r = cdp.evaluate(expr, url_hint=HINT, timeout=t)
        except OSError as e:                         # URLError / RemoteDisconnected / ConnectionError
            if n == 2 or not _dropped(e):
                raise
            r = {"ok": False, "error": str(e)}
        if r.get("ok"):
            return r.get("value")
        if n == 2 or not _dropped(r.get("error")):
            return {"_err": r.get("error")}
        print(f"   🔌 phone link dropped ({str(r.get('error'))[:60]}) — reconnecting")
        time.sleep(2)
        try:
            forward()
        except Exception:                            # noqa: BLE001 — next eval says whether it worked
            pass
        time.sleep(1)


def shot(n):
    try:
        (OUT / f"{n}.png").write_bytes(cdp.screenshot(url_hint=HINT))
    except Exception as e:                           # noqa: BLE001
        print("   (no picture:", e, ")")


def forward():
    out = (TG._adb("shell", "cat", "/proc/net/unix", timeout=10).stdout or b"").decode("utf-8", "replace")
    socks = sorted({ln.split("@", 1)[1].strip() for ln in out.splitlines() if "@" in ln and "devtools_remote" in ln})
    name = "chrome_devtools_remote" if not socks or "chrome_devtools_remote" in socks else socks[0]
    TG._adb("forward", "--remove", f"tcp:{cdp.PORT}", timeout=10)
    TG._adb("forward", f"tcp:{cdp.PORT}", f"localabstract:{name}", timeout=15)


def webview_top() -> int:
    """Top of Chrome's page area in device px — re-read every tap (the toolbar shows and hides; TOUCH_TEST_STANDARD)."""
    import re
    xml = TG._ui_dump()
    for m in re.finditer(r'<node[^>]*class="android\.webkit\.WebView"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
        return int(m.group(2))
    for m in re.finditer(r'<node[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"[^>]*class="android\.webkit\.WebView"', xml):
        return int(m.group(2))
    raise RuntimeError("Can't find Chrome's page area on the phone screen")


def tap(sel: str, i: int = 0, label: str = "") -> bool:
    q = f"document.querySelectorAll({json.dumps(sel)})[{i}]"
    ev(f"(()=>{{const e={q}; if(e) e.scrollIntoView({{block:'center',behavior:'instant'}}); return 1}})()")
    time.sleep(0.8)
    r = ev(f"(()=>{{const e={q}; if(!e) return null; const b=e.getBoundingClientRect(); return [b.x,b.y,b.width,b.height,devicePixelRatio]}})()")
    if not isinstance(r, list):
        return check(f"tap {label or sel}", False, "not on screen")
    x, y, w, h, dpr = r
    top = webview_top()
    xd, yd = round((x + w / 2) * dpr), round(top + (y + h / 2) * dpr)
    TG._adb("shell", "input", "tap", str(xd), str(yd), timeout=10)
    time.sleep(1.5)
    return check(f"tap {label or sel}", True, f"{w:.0f}×{h:.0f} css px at ({xd},{yd})")


def wait_for(expr, secs, step=2.0):
    t0 = time.time()
    while time.time() - t0 < secs:
        v = ev(expr)
        if v and not (isinstance(v, dict) and v.get("_err")):
            return v
        time.sleep(step)
    return None


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    print("📱 Argus up?", flush=True)
    if not TG._argus_up():
        phone.boot(Ctl())
    check("phone answers", TG._argus_up())
    TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", URL, "com.android.chrome", timeout=20)
    time.sleep(6)
    forward()
    cdp.goto(URL, url_hint="8850")
    time.sleep(4)
    if not check("Guided page open", wait_for("location.pathname==='/guided' && !!document.getElementById('box')", 30),
                 ev("location.href")):
        return report()
    ev("document.getElementById('newchat').click(), 1")       # a clean chat (button press, not the test itself)
    time.sleep(3)
    shot("01-open")
    lay = ev("""(()=>{const s=[...document.querySelectorAll('button,select,textarea,a.ib')].filter(e=>e.offsetParent);
      const small=s.filter(e=>{const b=e.getBoundingClientRect();return b.height<44||b.width<44}).map(e=>(e.id||e.textContent||'').trim().slice(0,20));
      return {w:innerWidth, sw:document.documentElement.scrollWidth, font:parseFloat(getComputedStyle(document.body).fontSize), small}})()""")
    check("no sideways scroll", isinstance(lay, dict) and lay.get("sw", 9e9) <= lay.get("w", 0) + 1, lay)
    check("body text ≥ 17 px", isinstance(lay, dict) and lay.get("font", 0) >= 17, lay.get("font") if isinstance(lay, dict) else lay)
    check("tap targets ≥ 44 px", isinstance(lay, dict) and not lay.get("small"), (lay or {}).get("small") if isinstance(lay, dict) else lay)

    tap("#box", label="message box")
    kb = ev("document.activeElement && document.activeElement.id")
    check("box takes focus on touch", kb == "box", kb)
    ev("(()=>{const b=document.getElementById('box'); b.value='a red fox sleeping in snow at dawn, three takes'; return 1})()")
    TG._adb("shell", "input", "keyevent", "111", timeout=10)    # hide the keyboard (Esc)
    time.sleep(1)
    tap("#send", label="Send")
    # 2026-11-30: a new chat now opens 🗂 "Name this session" on the first Send — fill it like Scott would, then ▶ Start.
    # A picture belongs to ◆ content: picking ailab turned it into a build chat whose planning dock hid the picture guide.
    if wait_for("!!document.querySelector('.ssheet')", 15):
        ev("""(()=>{const sh=document.querySelector('.ssheet'); const n=sh.querySelector('input[type=text]');
          if(n && !n.value.trim()) n.value='touch test'; const p=sh.querySelector('select');
          if(p){const o=[...p.options].find(o=>o.value==='content')||[...p.options].find(o=>/content/i.test(o.textContent))||[...p.options].find(o=>o.value); if(o){p.value=o.value; p.dispatchEvent(new Event('input'));}}
          return 1})()""")
        TG._adb("shell", "input", "keyevent", "111", timeout=10)
        time.sleep(1)
        tap(".ssheet .btn.pri", label="▶ Start session")
        check("session sheet closed", wait_for("!document.querySelector('.ssheet')", 20), "")
    check("Steve answered", wait_for("!document.querySelector('.msg.notice')?.textContent.includes('answering') && "
                                     "document.querySelectorAll('.msg.assistant, .msg.notice').length > 0", 120), "")
    shot("02-answer")
    if not check("recipe offer shows", wait_for("!document.getElementById('offer').hidden", 20), ""):
        return report()
    tap("#offergo", label="▶ Start it")
    if not check("guide card shows", wait_for("!document.getElementById('guide').hidden", 60), ev("document.getElementById('gname').textContent")):
        return report()
    shot("03-guide")
    ex = ev("[...document.querySelectorAll('#gstep .card .btn')].map(b=>b.textContent)")
    check("➕ extras offered", isinstance(ex, list) and any("third" in x for x in ex), ex)
    if wait_for("[...document.querySelectorAll('#gstep .btn')].some(b=>b.textContent.includes('⭐') && b.textContent.includes('wide'))", 10):
        idx = ev("[...document.querySelectorAll('#gstep .btn')].findIndex(b=>b.textContent.includes('wide'))")
        tap("#gstep .btn", idx, "wide ⭐")
    wait_for("[...document.querySelectorAll('#gstep .btn')].some(b=>b.textContent.includes('third') && b.offsetParent)", 10)
    third = ev("[...document.querySelectorAll('#gstep .btn')].findIndex(b=>b.textContent.includes('third') && b.offsetParent)")
    if isinstance(third, int) and third >= 0:
        tap("#gstep .btn", third, "➕ A third take")
        check("third take added to the rail", wait_for("[...document.querySelectorAll('#rail span')].some(s=>s.textContent.includes('Picture 3'))", 10), "")
    gate = wait_for("[...document.querySelectorAll('#gstep .btn')].findIndex(b=>b.textContent.includes(" + json.dumps("OK, go" if SPEND else "✋ No") + "))+1", 20)
    shot("04-gate")
    if not check("✋ spend card shows", gate, ""):
        return report()
    tap("#gstep .btn", gate - 1, "✋ OK, go" if SPEND else "✋ No")
    if SPEND:
        check("pictures arrive", wait_for("document.querySelectorAll('#gstep .pics img').length>=3", 240), "")
        shot("05-done")
    else:
        check("run stops on No", wait_for("/stopped|done/.test(document.getElementById('gname').textContent)", 20),
              ev("document.getElementById('gname').textContent"))
        shot("05-stopped")
    return report()


def report() -> int:
    bad = [r for r in RES if not r[1]]
    print(f"\n🧭 Guided touch test: {len(RES) - len(bad)}/{len(RES)} pass · pictures in {OUT}")
    release_phone()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""🆕 Model Scout card touch test on the Argus phone (TOUCH_TEST_STANDARD). $0 — no model is called.

Opens Hermes Settings (#p/system/settings) → the 🆕 Model Scout card loads (no "Loading…"), nothing wider than the
screen, every button in the card ≥ 44 px, main text ≥ 17 px → 🔎 Check now (research only, never applies — auto-apply
runs only from the weekly unit) finishes and lists any "Sources that failed" → 🖼 Weekly test pictures fold opens, the
grid fits the screen → /#key-artificial_analysis opens the key card and its "How to get this key" steps show.
Never taps ✅ Apply all, per-row Apply, ⏪ Undo, 🤖 Auto-apply, ✕ or ▶ Make this week's now (they change or cost).
Run on gandalf:   python3 ~/ailab/tools/modelscout_touch.py      Pictures: ~/hermes-data/_tmp/touch-modelscout/"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-modelscout"
URL = "http://10.0.2.2:8780/#p/system/settings"
GT.HINT = "8780"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GF.tap

CARD = """(()=>{const c=document.getElementById('mscout'); if(!c) return null;
  const big=e=>{const b=e.getBoundingClientRect();return b.height>=44&&b.width>=44};
  const btn=[...c.querySelectorAll('button,summary,select,input:not([type=checkbox])')].filter(e=>e.offsetParent);
  const small=btn.filter(e=>!big(e)&&e.tagName!=='SUMMARY').map(e=>(e.id||e.textContent||'').trim().slice(0,24));
  const sumSmall=btn.filter(e=>e.tagName==='SUMMARY'&&e.getBoundingClientRect().height<44).map(e=>e.textContent.trim().slice(0,24));
  const main=[...c.querySelectorAll('.ms-sum b,.ms-row,.ms-auto,.ms-busy,.ms-big')].filter(e=>e.offsetParent)
    .map(e=>parseFloat(getComputedStyle(e).fontSize));
  const wide=[...c.querySelectorAll('*')].filter(e=>e.offsetParent&&e.getBoundingClientRect().right>innerWidth+1).map(e=>e.className||e.tagName).slice(0,5);
  return {w:innerWidth, sw:document.documentElement.scrollWidth, small, sumSmall, mainMin: main.length?Math.min(...main):0, wide}})()"""


def layout(name: str) -> None:
    lay = ev(CARD)
    ok = isinstance(lay, dict)
    check(f"{name}: no sideways scroll", ok and lay["sw"] <= lay["w"] + 1 and not lay["wide"], lay)
    check(f"{name}: buttons ≥ 44 px", ok and not lay["small"], lay.get("small") if ok else lay)
    check(f"{name}: main text ≥ 17 px", ok and lay["mainMin"] >= 17, lay.get("mainMin") if ok else lay)
    if ok and lay["sumSmall"]:
        print(f"   ℹ fold titles under 44 px tall (info): {lay['sumSmall']}")


def guard_pin(slot: str) -> None:
    """🏆 The test pins a real slot, then taps ↺ back. 12-02: the phone dropped out between the two and the pin stayed
    on "Claude · default" — so remember the slot's own pin now and put it back at exit, whatever happens."""
    if not slot:
        return
    import atexit  # noqa: PLC0415
    sys.path.insert(0, str(Path.home() / "hermes"))
    try:
        from forge.modelscout import ladder as LD  # noqa: PLC0415
        before = (LD.load().get(slot) or {}).get("pinned", {}).get("top")
    except Exception as e:  # noqa: BLE001
        print(f"   ⚠ can't read the ladder ({e}) — the 🏆 pin is undone only by the ↺ tap")
        return

    def put_back() -> None:
        try:
            now = (LD.load().get(slot) or {}).get("pinned", {}).get("top")
            if now != before:
                LD.pin(slot, "top", before)
                print(f"   ↺ put {slot}'s 🏆 pin back ({before or 'none'}) — the ↺ tap didn't")
        except Exception as e:  # noqa: BLE001
            print(f"   ⚠ couldn't put {slot}'s 🏆 pin back: {e} — clear it in Settings → 🏅 Ranking")
    atexit.register(put_back)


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
    # another session may have left a different 8780 page in this tab (2026-12-01: Web Harvest) — a hash-only goto keeps it
    ev(f"location.href={URL!r}"); time.sleep(4)
    ev("(()=>{const s=document.getElementById('s-settings'); if(!(s&&s.getClientRects().length)&&window.navTo) window.navTo('settings'); return location.pathname+location.hash})()")
    time.sleep(3)
    shot("00-first-paint")
    if not check("🆕 Model Scout card loads", wait_for("!!document.getElementById('ms-body') && "
                 "!!document.querySelector('#ms-body .ms-sum') && !!document.getElementById('ms-run')", 45),
                 ev("(document.getElementById('ms-body')||{}).textContent")):
        return GT.report()
    ev("document.getElementById('mscout').scrollIntoView({block:'start',behavior:'instant'})")
    check("card is above API Keys", ev("(()=>{const a=document.getElementById('mscout'), k=document.getElementById('aik-list');"
                                       " return !k || !!(a.compareDocumentPosition(k) & Node.DOCUMENT_POSITION_FOLLOWING)})()"))
    shot("01-card")
    layout("card")

    if ev("document.getElementById('ms-run').disabled"):
        check("🔎 Check now ready (not busy)", wait_for("!document.getElementById('ms-run').disabled", 240))
    ev("(window.__msSum=document.querySelector('#ms-body .ms-sum').innerText)")
    tap("#ms-run", 0, "🔎 Check now")
    # a fast run (~2 s) can finish between polls, so "started" = busy seen OR the summary line changed
    check("research starts", wait_for("/Researching/.test(document.getElementById('ms-body').textContent+document.getElementById('ms-msg').textContent) || "
                                      "(document.querySelector('#ms-body .ms-sum')||{}).innerText!==window.__msSum", 30))
    check("🔎 Check now completes", wait_for("!!document.getElementById('ms-run') && !document.getElementById('ms-run').disabled && "
                                           "!/Researching new models/.test(document.getElementById('ms-body').textContent)", 300))
    check("summary says last check is recent", ev("/Last check (\\d+ min ago)/.test(document.getElementById('ms-body').textContent)"),
          ev("document.querySelector('#ms-body .ms-sum').innerText"))
    fails = ev("[...document.querySelectorAll('#ms-body .ms-info summary')].map(s=>s.textContent).filter(t=>/Sources that failed/.test(t))")
    if fails:
        ev("(()=>{const s=[...document.querySelectorAll('#ms-body .ms-info summary')].find(s=>/Sources that failed/.test(s.textContent)); s.id='ms-failsum'; return 1})()")
        tap("#ms-failsum", 0, "Sources that failed")
        print("   ℹ failed sources:", ev("document.getElementById('ms-failsum').parentElement.innerText"))
    check("no sources failed", not fails, fails)
    shot("02-after-check")
    layout("after check")

    ev("document.querySelector('#ms-gal > summary').id='ms-galsum'")
    if not ev("document.getElementById('ms-gal').open"):
        tap("#ms-galsum", 0, "🖼 Weekly test pictures")
    check("🖼 gallery opens", wait_for("document.getElementById('ms-gal').open && !/Loading/.test(document.getElementById('ms-gal-body').textContent)", 20))
    n = ev("document.querySelectorAll('#ms-gal-body figure').length")
    check("test pictures listed", isinstance(n, int) and n > 0, n)
    wait_for("[...document.querySelectorAll('#ms-gal-body img')].slice(0,6).every(i=>i.complete)", 15)
    check("grid fits the screen", ev("(()=>{const g=document.querySelector('#ms-gal-body .ms-grid'); return !g || g.getBoundingClientRect().right<=innerWidth+1})()"))
    shot("03-gallery")
    layout("gallery open")

    # 🏅🖼 2026-12-02: 👍 a test picture → pressed; tap again clears it; 🏅 art-type ranking fold opens with rows + 🤖 toggle
    if check("👍/👎 under the pictures", ev("!!document.querySelector('#ms-gal-body .ms-thumbs [data-ms-rate]')")):
        ev("(()=>{const b=document.querySelector('#ms-gal-body .ms-thumbs [data-ms-rate]'); b.id='ms-up1';"
           " window.__msf=b.getAttribute('data-ms-rate').split('|')[0]; return 1})()")
        tap("#ms-up1", 0, "👍 first picture")
        check("👍 sticks", wait_for("(()=>{const b=document.querySelector('#ms-gal-body [data-ms-rate^=\"'+window.__msf+'|\"]');"
                                   " return b && b.getAttribute('aria-pressed')==='true'})()", 15))
        ev("(()=>{const b=document.querySelector('#ms-gal-body [data-ms-rate^=\"'+window.__msf+'|\"]'); b.id='ms-up1'; return 1})()")
        tap("#ms-up1", 0, "👍 again (clear)")
        check("tapping again clears it", wait_for("(()=>{const b=document.querySelector('#ms-gal-body [data-ms-rate^=\"'+window.__msf+'|\"]');"
                                                 " return b && b.getAttribute('aria-pressed')==='false'})()", 15))
    if check("🏅 picture ranking fold", ev("!!document.querySelector('#ms-picrank > summary')")):
        ev("document.querySelector('#ms-picrank > summary').id='ms-prsum'")
        tap("#ms-prsum", 0, "🏅 Picture models by art type")
        check("ranking rows shown", wait_for("document.getElementById('ms-picrank').open && document.querySelectorAll('#ms-picrank .ms-rank').length>=3", 5))
        check("🤖 Make-box toggle there", ev("!!document.getElementById('ms-picrank-on')"))
        layout("picture ranking open")
        ev("document.getElementById('ms-picrank').open=false")

    # 🎞 2026-12-02: weekly test clips fold — money-plan line, ▶ button (not tapped: it spends), players fit, 👍 on a clip
    ev("(()=>{const d=document.getElementById('ms-gal'); if(d) d.open=false; const s=document.querySelector('#ms-clips > summary'); if(s) s.id='ms-clipsum'; return !!s})()")
    if check("🎞 test clips fold is there", ev("!!document.getElementById('ms-clipsum')")):
        tap("#ms-clipsum", 0, "🎞 Weekly test clips")
        check("🎞 clips fold opens", wait_for("document.getElementById('ms-clips').open && !/Loading/.test(document.getElementById('ms-clips-body').textContent)", 20))
        check("money plan shown", ev("/(All 3 prompts|One prompt a week).*\\$\\d/.test(document.getElementById('ms-clips-body').innerText)"),
              ev("document.getElementById('ms-clips-body').innerText.slice(0,160)"))
        check("▶ make clips button", ev("!!document.getElementById('ms-clips-make')"))
        if ev("!!document.querySelector('#ms-clips-body video')"):
            check("clips fit the screen", ev("[...document.querySelectorAll('#ms-clips-body video')].every(v=>v.getBoundingClientRect().right<=innerWidth+1 && v.getBoundingClientRect().height<=innerHeight)"))
            ev("(()=>{const b=document.querySelector('#ms-clips-body [data-ms-crate]'); b.id='ms-cup1'; window.__mcf=b.getAttribute('data-ms-crate').split('|')[0]; return 1})()")
            tap("#ms-cup1", 0, "👍 first clip")
            check("clip 👍 sticks", wait_for("(()=>{const b=document.querySelector('#ms-clips-body [data-ms-crate^=\\\"'+window.__mcf+'|\\\"]'); return b && b.getAttribute('aria-pressed')==='true'})()", 15))
            ev("(()=>{const b=document.querySelector('#ms-clips-body [data-ms-crate^=\\\"'+window.__mcf+'|\\\"]'); b.id='ms-cup1'; return 1})()")
            tap("#ms-cup1", 0, "👍 clip again (clear)")
            check("clip 👍 clears", wait_for("(()=>{const b=document.querySelector('#ms-clips-body [data-ms-crate^=\\\"'+window.__mcf+'|\\\"]'); return b && b.getAttribute('aria-pressed')==='false'})()", 15))
        layout("clips open")
        ev("document.getElementById('ms-clips').open=false")

    # 🏅🔼 2026-12-02: ranking + step-up ladder fold — opens, fits, a ranking opens, pin → 📌 shows → ↺ back undoes it
    ev("(()=>{const d=document.getElementById('ms-gal'); if(d) d.open=false; const l=document.querySelector('#ms-lad > summary'); if(l) l.id='ms-ladsum'; return !!l})()")
    if check("🏅 ranking fold is there", ev("!!document.getElementById('ms-ladsum')")):
        tap("#ms-ladsum", 0, "🏅 Ranking & 🔼 step-ups")
        check("🏅 fold opens", wait_for("document.getElementById('ms-lad').open", 5))
        check("slots listed with ⭐ default", ev("document.querySelectorAll('#ms-lad > .ms-row').length") >= 3,
              ev("document.querySelectorAll('#ms-lad > .ms-row').length"))
        check("a 🔼 step-up is shown", ev("/🔼 step-up/.test(document.getElementById('ms-lad').innerText)"))
        layout("ranking fold")
        ev("(()=>{const r=[...document.querySelectorAll('#ms-lad > .ms-row')].find(x=>x.querySelector('details.ms-info [data-ms-pin]'));"
           " if(!r) return 0; r.id='ms-lad-row'; r.querySelector('details.ms-info > summary').id='ms-rank-sum'; return 1})()")
        if ev("!!document.getElementById('ms-rank-sum')"):
            tap("#ms-rank-sum", 0, "🏅 ranking list")
            check("ranking list opens", wait_for("document.getElementById('ms-rank-sum').parentElement.open", 5))
            layout("ranking list open")
            pin = ev("(()=>{const b=document.querySelector('#ms-lad-row [data-ms-pin*=\"|top|\"]'); if(!b) return '';"
                     " b.id='ms-pin-top'; return b.getAttribute('data-ms-pin')})()") or ""
            guard_pin(str(pin).split("|")[0])          # 12-02: put the pin back even if the phone drops out mid-test
            tap("#ms-pin-top", 0, "🏆 Make top")
            check("📌 your pick shows", wait_for("/📌 your pick/.test((document.querySelector('#ms-lad')||{}).innerText||'')", 15))
            ev("(()=>{const b=document.querySelector('[data-ms-unpin]'); if(b) b.id='ms-unpin'; return !!b})()")
            if ev("!!document.getElementById('ms-unpin')"):
                tap("#ms-unpin", 0, "↺ Back to Scout's picks")
                check("↺ back undoes the pin", wait_for("!/📌 your pick/.test((document.querySelector('#ms-lad')||{}).innerText||'')", 15))
        shot("03b-ladder")

    ev("location.hash='#key-artificial_analysis'")
    check("🔑 Artificial Analysis key card opens", wait_for("(()=>{const r=document.getElementById('key-artificial_analysis'); if(!r) return false;"
                                                         " const b=r.getBoundingClientRect(); return b.top<innerHeight && b.bottom>0})()", 20))
    ev("(()=>{const s=document.querySelector('#key-artificial_analysis details.how > summary'); if(s) s.id='aa-how'; return !!s})()")
    if ev("!!document.getElementById('aa-how')"):
        time.sleep(2.0)                        # the key jump re-scrolls at 0.5 s / 1.5 s — let it settle before measuring
        if not tap("#aa-how", 0, "How to get this key"):
            GT.RES.pop()                       # one retry: a late scroll moved it between measure and tap (12-02 flake)
            time.sleep(1.0)
            tap("#aa-how", 0, "How to get this key (again)")
        check("how-to steps visible", wait_for("[...document.querySelectorAll('#key-artificial_analysis details.how li')].some(l=>l.offsetParent)", 5),
              ev("document.querySelectorAll('#key-artificial_analysis details.how li').length"))
    else:
        check("how-to steps on the key card", False, "no details.how")
    shot("04-key")
    layout("after key jump")
    return GT.report()


if __name__ == "__main__":
    sys.exit(main())

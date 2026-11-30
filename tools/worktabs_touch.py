#!/usr/bin/env python3
"""🗂 Work tabs touch test on the Argus phone (TOUCH_TEST_STANDARD, 2026-11-30). $0 — no model is called.

Waits for the phone (the Argus lease, up to 2 h) so it never cuts into another session's test, then opens 🧭 Guided in
the phone's Chrome and taps for real (adb): the strip shows with 3 of your real Lab chats, sits above the chat, tabs are
≥ 44 px, no sideways page scroll → tap a tab switches chat → a sideways swipe on the strip scrolls it, opens nothing →
long-press a tab = the 🗂 Move menu, fits the screen, a tap outside closes it (nothing is moved) → × closes a tab only →
nothing moves after load → no console errors. Your own open-tab list is put back at the end.
Run on gandalf:   python3 ~/ailab/tools/worktabs_touch.py      Pictures + result: ~/hermes-data/_tmp/touch-worktabs/"""
from __future__ import annotations

import atexit
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-worktabs"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, GT.tap
WAIT_S = 2 * 3600
_TOP = [None]
_raw_top = GT.webview_top


def _top() -> int:
    """The screen dump misses Chrome's WebView now and then (runs 3 + 4, 2026-11-30): retry, then the last good value."""
    for n in range(8):
        try:
            _TOP[0] = _raw_top()
            return _TOP[0]
        except RuntimeError:
            time.sleep(2)
    if _TOP[0] is None:
        raise RuntimeError("Can't find Chrome's page area on the phone screen")
    print(f"   (screen dump missed the page — using the last top {_TOP[0]})")
    return _TOP[0]


GT.webview_top = _top                                   # GT.tap uses it too


def wait_for_phone() -> bool:
    """Take the one-tester lease before anything touches the phone — wait while another session tests."""
    try:
        from forge.broker import phone as PH            # noqa: PLC0415
    except Exception:                                   # noqa: BLE001 — no lease on this hermes: test as before
        return True
    print("📱 Waiting for the Argus phone to be free…", flush=True)
    r = PH.take(GT._OWNER, wait_s=WAIT_S, say=print)
    if not r["ok"]:
        print(f"📵 Still busy after {WAIT_S // 60} min — {r.get('owner')} holds it.")
        return False
    GT._HELD[0] = True
    atexit.register(PH.end, GT._OWNER)
    return True


def xy(sel: str, i: int = 0):
    q = f"document.querySelectorAll({json.dumps(sel)})[{i}]"
    ev(f"(()=>{{const e={q}; if(e) e.scrollIntoView({{block:'center',inline:'nearest',behavior:'instant'}}); return 1}})()")
    time.sleep(0.6)
    r = ev(f"(()=>{{const e={q}; if(!e) return null; const b=e.getBoundingClientRect(); return [b.x,b.y,b.width,b.height,devicePixelRatio]}})()")
    if not isinstance(r, list):
        return None
    x, y, w, h, dpr = r
    top = GT.webview_top()
    return round((x + w / 2) * dpr), round(top + (y + h / 2) * dpr), dpr, top


def swipe(x1, y1, x2, y2, ms):
    GT.TG._adb("shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(ms), timeout=15)
    time.sleep(1.5)


def write_result(rc: int) -> None:
    bad = [r for r in GT.RES if not r[1]]
    GT.OUT.mkdir(parents=True, exist_ok=True)
    (GT.OUT / "result.json").write_text(json.dumps({"at": time.time(), "rc": rc, "pass": len(GT.RES) - len(bad),
                                                    "total": len(GT.RES), "checks": GT.RES}, ensure_ascii=False, indent=1))


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    (GT.OUT / "result.json").unlink(missing_ok=True)
    if not wait_for_phone():
        check("phone free", False, "busy for 2 h")
        return GT.report()
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    if not check("phone answers", GT.TG._argus_up()):
        return GT.report()
    GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", GT.URL, "com.android.chrome", timeout=20)
    time.sleep(6)
    for i in range(6):
        try:
            GT.forward(); GT.cdp.goto(GT.URL, url_hint="8850"); break
        except OSError:
            if i == 5:
                raise
            time.sleep(5)
    time.sleep(3)
    if not check("Guided open", wait_for("location.pathname==='/guided' && !!document.getElementById('box')", 30), ev("location.href")):
        return GT.report()
    try:
        check("page area found on screen", _top() > 0, _TOP[0])          # a first good reading for the fallback
    except RuntimeError as e:
        check("page area found on screen", False, str(e))
        return GT.report()
    if not check("work-tabs.js loaded", wait_for("!!window.WorkTabs && !!window.WTABS", 15) or (print("   → systemctl --user restart ailab"), False)[1],
                 ""):
        return GT.report()

    # 3 real Lab chats as open tabs (two projects if there are), the strip needs 2+
    if not wait_for("Object.keys(WorkTabs._t.rows()).length > 0", 30):
        check("chat index read", False, "index empty")
        return GT.report()
    saved = ev("[localStorage.getItem('ailab.worktabs'), localStorage.getItem('ailab.guided.chat'), localStorage.getItem('ailab.worktabs.sets')]")
    if isinstance(saved, list):                         # put Scott's own tabs + last chat back at the end
        atexit.register(lambda: ev("(()=>{const s=" + json.dumps(saved) + "; localStorage.setItem('ailab.worktabs', s[0]||'[]');"
                                   " if(s[1]) localStorage.setItem('ailab.guided.chat', s[1]); localStorage.setItem('ailab.worktabs.sets', s[2]||'[]'); return 1})()"))
    ids = ev("""(()=>{const r=Object.values(WorkTabs._t.rows()).filter(c=>c.store==='lab').sort((a,b)=>b.at-a.at);
      const out=[], ps=new Set(); for(const c of r){ if(out.length<3 && (!ps.has(c.project)||r.length<6)){out.push(c.id); ps.add(c.project);} }
      for(const c of r){ if(out.length>=3) break; if(!out.includes(c.id)) out.push(c.id); }
      localStorage.setItem('ailab.worktabs', JSON.stringify(out.map(id=>({id, store:'lab', seen:Date.now()/1000}))));
      localStorage.setItem('ailab.guided.chat', out[0]); return out})()""")
    # 🗂 W4: the open tabs live on gandalf now — seed them there too, and put Scott's list back at the end
    srv0 = ev("fetch('/api/guided/worktabs').then(r=>r.json())")
    if isinstance(srv0, dict) and srv0.get("rev") is not None:
        def _restore_srv():
            lab = [t for t in srv0.get("tabs", []) if t.get("store") != "rchat"]
            ph = [t for t in srv0.get("tabs", []) if t.get("store") == "rchat"]
            ev("Promise.all([" + ",".join(
                "fetch('/api/guided/worktabs',{method:'POST',headers:{'Content-Type':'application/json'},body:" + json.dumps(json.dumps(b)) + "})"
                for b in ({"app": "lab", "tabs": lab, "sets": srv0.get("sets", [])}, {"app": "iris", "tabs": ph}))
               + "]).then(()=>{location.href='about:blank'; return 1})")   # leave: an open Lab page would sync its test chat back in
        atexit.register(_restore_srv)
        if isinstance(ids, list):
            ev("fetch('/api/guided/worktabs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({app:'lab',tabs:"
               + json.dumps([{"id": i, "store": "lab"} for i in ids]) + "})}).then(r=>r.json()).then(d=>d.rev)")
    if not check("3 Lab chats to open", isinstance(ids, list) and len(ids) >= 2, ids):
        return GT.report()
    ev("location.reload(), 1")
    time.sleep(1)
    if not check("strip shows", wait_for("!!window.WTABS && !document.getElementById('wt-strip').hidden && document.querySelectorAll('.wt-tab').length>=2", 30),
                 ev("document.querySelectorAll('.wt-tab').length")):
        shot("00-nostrip")
        return GT.report()
    ev("window.__errs=[]; addEventListener('error',e=>__errs.push(String(e.message))); addEventListener('unhandledrejection',e=>__errs.push(String(e.reason))); 1")
    LOW = "Math.round(document.getElementById('thread').getBoundingClientRect().top + scrollY)"
    y1 = ev(LOW); time.sleep(9); y2 = ev(LOW)              # house rule no_late_shift: ~1 s vs ~10 s
    check("nothing moves after load", isinstance(y1, (int, float)) and isinstance(y2, (int, float)) and abs(y2 - y1) <= 4, f"{y1}→{y2} px")
    shot("01-strip")

    lay = ev("""(()=>{const s=document.getElementById('wt-strip'), th=document.getElementById('thread'), b=s.getBoundingClientRect();
      const small=[...s.querySelectorAll('.wt-tab,.wt-x')].filter(e=>{const r=e.getBoundingClientRect();return r.height<44||r.width<44}).map(e=>e.className+':'+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height));
      return {above: b.bottom <= th.getBoundingClientRect().top + 1, nearTop: Math.round(b.top + scrollY), hdr: Math.round(document.querySelector('header').getBoundingClientRect().height), h: Math.round(b.height), w: innerWidth, sw: document.documentElement.scrollWidth,
              tabs: s.querySelectorAll('.wt-tab').length, groups: [...s.querySelectorAll('.wt-g')].map(g=>g.title), small,
              font: parseFloat(getComputedStyle(s.querySelector('.wt-tab')).fontSize)}})()""")
    check("strip right under the header", isinstance(lay, dict) and lay.get("nearTop", 9e9) <= lay.get("hdr", 0) + 4, lay)
    check("no sideways page scroll", isinstance(lay, dict) and lay.get("sw", 9e9) <= lay.get("w", 0) + 1, lay)
    check("tab targets ≥ 44 px", isinstance(lay, dict) and not lay.get("small"), (lay or {}).get("small") if isinstance(lay, dict) else lay)
    check("tab text ≥ 17 px", isinstance(lay, dict) and lay.get("font", 0) >= 17, (lay or {}).get("font") if isinstance(lay, dict) else lay)

    # tap a tab that isn't the current one → that chat opens
    i = ev("[...document.querySelectorAll('.wt-tab')].findIndex(t=>!t.classList.contains('on'))")
    want = ev(f"document.querySelectorAll('.wt-tab')[{i}].dataset.id") if isinstance(i, int) and i >= 0 else None
    if want:
        tap(".wt-tab .wt-t", i, "a tab")
        check("tap switches the chat", wait_for(f"document.querySelector('.wt-tab.on') && document.querySelector('.wt-tab.on').dataset.id==={json.dumps(want)}", 15),
              ev("(document.querySelector('.wt-tab.on')||{}).dataset"))
        shot("02-switched")

    # sideways swipe on the strip: scrolls it (if it overflows), opens nothing
    ov = ev("(()=>{const s=document.getElementById('wt-strip'); s.scrollLeft=0; return s.scrollWidth - s.clientWidth})()")
    cur = ev("document.querySelector('.wt-tab.on').dataset.id")
    p = xy("#wt-strip")
    if p and isinstance(ov, (int, float)) and ov > 8:
        x, y, dpr, _ = p
        swipe(x + int(140 * dpr), y, x - int(140 * dpr), y, 350)
        sl = ev("document.getElementById('wt-strip').scrollLeft")
        check("swipe scrolls the strip", isinstance(sl, (int, float)) and sl > 20, sl)
        check("swipe opens nothing", ev("document.querySelector('.wt-tab.on').dataset.id") == cur and not ev("!!document.getElementById('wt-menu')"), "")
        ev("document.getElementById('wt-strip').scrollLeft=0, 1")
    else:
        check("strip fits without scrolling", True, f"overflow {ov}")

    # long-press → 🗂 Move menu (nothing is moved)
    p = xy(".wt-tab .wt-t", 0)
    if p:
        x, y, *_ = p
        swipe(x, y, x, y, 900)
        m = ev("""(()=>{const m=document.getElementById('wt-menu'); if(!m) return null; const b=m.getBoundingClientRect();
          return {items:[...m.querySelectorAll('button')].map(b=>b.textContent), fits: b.left>=0 && b.right<=innerWidth+1 && b.bottom<=innerHeight+1,
                  small:[...m.querySelectorAll('button')].filter(b=>b.getBoundingClientRect().height<44).length}})()""")
        shot("03-menu")
        check("long-press opens 🗂 Move", isinstance(m, dict) and any("Close this tab" in t for t in m.get("items", [])), m)
        check("menu fits the screen", isinstance(m, dict) and m.get("fits") and not m.get("small"), m)
        check("long-press didn't switch chat", ev("document.querySelector('.wt-tab.on').dataset.id") == cur, "")
        tap(".wt-g", 0, "outside the menu (a project pill)")
        time.sleep(0.5)
        check("tap outside closes the menu", ev("!document.getElementById('wt-menu')") is True, "")

    # × on a tab that isn't current → tab gone, chat unchanged
    n0 = ev("document.querySelectorAll('.wt-tab').length")
    j = ev("[...document.querySelectorAll('.wt-tab')].findIndex(t=>!t.classList.contains('on'))")
    if isinstance(j, int) and j >= 0:
        gone = ev(f"document.querySelectorAll('.wt-tab')[{j}].dataset.id")
        tap(".wt-tab .wt-x", j, "× on a tab")
        n1 = ev("document.querySelectorAll('.wt-tab').length")
        left = ev("WorkTabs._t.list().map(x=>x.id)")
        check("× closes the tab only", isinstance(left, list) and gone not in left and ev("document.querySelector('.wt-tab.on') ? document.querySelector('.wt-tab.on').dataset.id : (WTABS.list()[0]||{}).id") == cur,
              f"{n0}→{n1} tabs (strip hides under 2)")
        shot("04-closed")

    # 📚 W3 tab sets: save the open tabs, close one, reopen the set, forget it (prompt answered by the test)
    ev("window.prompt = () => 'touch test set'; 1")
    before = ev("WorkTabs._t.list().map(x=>x.id)")
    tap(".wt-sets", 0, "📚 Tab sets")
    m = ev("document.getElementById('wt-menu') ? [...document.querySelectorAll('#wt-menu button')].map(b=>b.textContent) : null")
    check("📚 opens the sets menu", isinstance(m, list) and any(t.startswith("💾 Save") for t in m), m)
    if isinstance(m, list):
        tap("#wt-menu button", next(i for i, t in enumerate(m) if t.startswith("💾")), "💾 Save these tabs")
        st = ev("WorkTabs._t.sets().map(s=>[s.name, s.tabs.length])")
        check("set saved", isinstance(st, list) and ["touch test set", len(before or [])] in st, st)
        k = ev("[...document.querySelectorAll('.wt-tab')].findIndex(t=>!t.classList.contains('on'))")
        if isinstance(k, int) and k >= 0:
            tap(".wt-tab .wt-x", k, "× one tab")
        tap(".wt-sets", 0, "📚 again")
        m = ev("[...document.querySelectorAll('#wt-menu button')].map(b=>b.textContent)") or []
        j = next((i for i, t in enumerate(m) if t.startswith("▶ touch test set")), -1)
        if check("saved set listed", j >= 0, m):
            tap("#wt-menu button", j, "▶ the set")
            back = ev("WorkTabs._t.list().map(x=>x.id)")
            check("set reopens its tabs", isinstance(back, list) and sorted(back) == sorted(before or []), back)
            wait_for("location.pathname==='/guided' && !!window.WTABS", 20)
            shot("05-set-open")
        tap(".wt-sets", 0, "📚 to forget")
        m = ev("[...document.querySelectorAll('#wt-menu button')].map(b=>b.textContent)") or []
        f = next((i for i, t in enumerate(m) if t.startswith("🗑")), -1)
        if f >= 0:
            tap("#wt-menu button", f, "🗑 Forget a set")
            m2 = ev("[...document.querySelectorAll('#wt-menu button')].map(b=>b.textContent)") or []
            g = next((i for i, t in enumerate(m2) if "touch test set" in t), -1)
            if g >= 0:
                tap("#wt-menu button", g, "🗑 touch test set")
        check("set forgotten", not any(x[0] == "touch test set" for x in (ev("WorkTabs._t.sets().map(s=>[s.name])") or [])), "")
        sm = ev("[...document.querySelectorAll('.wt-sets')].map(b=>{const r=b.getBoundingClientRect();return [r.width,r.height]})")
        check("📚 button ≥ 44 px", isinstance(sm, list) and sm and sm[0][0] >= 44 and sm[0][1] >= 44, sm)

    # 🗂 W4 sync: a phone (Iris) tab shows as 📱 N on phone; the × above reached gandalf
    srv = ev("fetch('/api/guided/worktabs').then(r=>r.json())")
    lab_now = sorted(t["id"] for t in (srv or {}).get("tabs", []) if t.get("store") != "rchat") if isinstance(srv, dict) else None
    check("tab changes reach gandalf", lab_now == sorted(ev("WorkTabs._t.list().map(x=>x.id)") or []), lab_now)
    ph = [t for t in (srv or {}).get("tabs", []) if t.get("store") == "rchat"] if isinstance(srv, dict) else []
    ev("fetch('/api/guided/worktabs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({app:'iris',tabs:"
       + json.dumps([{"id": "touch-test-phone", "store": "rchat", "t": "touch test phone chat"}] + ph) + "})}).then(()=>WTABS.reload()).then(()=>1)")
    if check("📱 on-phone chip shows", wait_for("!!document.querySelector('.wt-phone')", 25), ev("(document.querySelector('.wt-phone')||{}).textContent")):
        tap(".wt-phone", 0, "📱 on phone")
        m = ev("document.getElementById('wt-menu') ? document.getElementById('wt-menu').textContent : ''")
        check("📱 lists the phone chat", isinstance(m, str) and "touch test phone chat" in m, m)
        shot("06-phone-chip")
        tap(".wt-g", 0, "outside the menu")
        sz = ev("(()=>{const r=document.querySelector('.wt-phone').getBoundingClientRect();return [r.width,r.height]})()")
        check("📱 chip ≥ 44 px", isinstance(sz, list) and sz[0] >= 44 and sz[1] >= 44, sz)

    errs = ev("window.__errs || []")
    check("no console errors", errs == [], errs)
    return GT.report()


if __name__ == "__main__":
    rc = 1
    try:
        rc = main()
    finally:
        write_result(rc)
    sys.exit(rc)

#!/usr/bin/env python3
"""🛠 Improve touch test on the Argus phone (TOUCH_TEST_STANDARD, G6 + 📎 2026-11-28).

Real touch on the 🎯 Focus card (search, area, mode, Set focus, starter, Change) and on a 📎 file chip (✗ removes it).
Nothing is sent to a model and nothing is paid. Run on gandalf:   python3 ~/ailab/tools/improve_focus_touch.py
Pictures: ~/hermes-data/_tmp/touch-improve/"""
from __future__ import annotations

import base64
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as FT                      # noqa: E402 — the steady tap (WebView bottom, still rect)

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-improve"
URL = "http://10.0.2.2:8850/improve"
ev, check, wait_for, shot, tap = GT.ev, GT.check, GT.wait_for, GT.shot, FT.tap


def main() -> int:
    GT.OUT.mkdir(parents=True, exist_ok=True)
    if not GT.TG._argus_up():
        GT.phone.boot(GT.Ctl())
    check("phone answers", GT.TG._argus_up())
    GT.TG._adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", URL, "com.android.chrome", timeout=20)
    time.sleep(6)
    GT.forward()
    GT.cdp.goto(URL, url_hint="8850")
    time.sleep(4)
    if not check("Improve page open", wait_for("!!document.getElementById('focuscard')", 30), ev("location.href")):
        return GT.report()
    ev("localStorage.removeItem('ailab.improve.focus'), localStorage.removeItem('ailab.chat.id'), location.reload(), 1")
    time.sleep(5)                                           # no open chat: an open chat shows its own focus (correct)
    ev("(()=>{const b=[...document.querySelectorAll('#focuscard .fb-btn')].find(x=>x.textContent.includes('Change'));"
       " if (b) b.click(); return 1})()")
    check("focus picker shows", wait_for("!!document.querySelector('#focuscard select')", 20), "")
    shot("01-picker")
    FT.layout("picker")
    ev("(()=>{const s=document.querySelector('#focuscard select'); s.value='ailab'; s.dispatchEvent(new Event('change')); return 1})()")
    check("AI Lab areas load", wait_for("document.querySelectorAll('#focuscard .fb-list button').length>1", 30), "")
    tap("#focuscard input[type=search]", label="🔎 search box")
    ev("(()=>{const b=document.querySelector('#focuscard input[type=search]'); b.value='improve'; b.dispatchEvent(new Event('input')); return 1})()")
    GT.TG._adb("shell", "input", "keyevent", "111", timeout=10)
    time.sleep(1)
    ai = ev("[...document.querySelectorAll('#focuscard .fb-list button')].findIndex(b=>b.textContent.includes('improve'))")
    ai = ai if isinstance(ai, int) and ai >= 0 else 0
    check("📄 improve picked", FT.tap_until("#focuscard .fb-list button", ai, "📄 improve",
          f"document.querySelectorAll('#focuscard .fb-list button')[{ai}].getAttribute('aria-pressed')==='true'"), "")
    mi = ev("[...document.querySelectorAll('#focuscard .fb-chip')].findIndex(b=>b.textContent.includes('Fix'))")
    mi = mi if isinstance(mi, int) and mi >= 0 else 0
    check("🐛 Fix selected", FT.tap_until("#focuscard .fb-chip", mi, "🐛 Fix",
          f"document.querySelectorAll('#focuscard .fb-chip')[{mi}].getAttribute('aria-pressed')==='true'"), "")
    gi = ev("[...document.querySelectorAll('#focuscard .fb-btn')].findIndex(b=>b.textContent.includes('Set focus'))")
    tap("#focuscard .fb-btn", gi if isinstance(gi, int) and gi >= 0 else 0, "🎯 Set focus")
    lab = wait_for("document.querySelector('#focuscard .fb-sum b') && document.querySelector('#focuscard .fb-sum b').textContent", 10)
    check("focus set", isinstance(lab, str) and "improve" in lab and "Fix" in lab, lab)
    shot("02-focus")
    tap("#fstarts .fb-chip", 0, "starter chip")
    check("starter fills the box", len(str(ev("document.getElementById('msgin').value"))) > 5, ev("document.getElementById('msgin').value"))
    GT.TG._adb("shell", "input", "keyevent", "111", timeout=10)

    ev("(async()=>{const r=await api('/api/guided/xattach/list',{key:C.akey}); for (const f of (r.pending||[]))"
       " await api('/api/guided/xattach/remove',{key:C.akey,aid:f.id}); C.docs=[]; paintDocs(); return 1})()", t=30)   # start empty
    md = base64.b64encode("# touch test\nhello".encode()).decode()      # a file chip, added the way 📎 adds it
    ev(f"(async()=>{{const r=await api('/api/guided/xattach',{{key:C.akey,name:'touch.md',mime:'text/markdown',data_b64:'{md}'}});"
       f" C.docs=r.pending; paintDocs(); return 1}})()", t=40)
    check("📎 chip shows ✅", wait_for("(document.getElementById('attachdocs')||{}).textContent && document.getElementById('attachdocs').textContent.includes('✅ touch.md')", 30),
          ev("(document.getElementById('attachdocs')||{}).textContent||''"))
    shot("03-chip")
    tap("#attachdocs button", 0, "✗ remove file")
    check("✗ removes the file", wait_for("!document.querySelector('#attachdocs button')", 10), "")
    FT.layout("focus set")
    ci = ev("[...document.querySelectorAll('#focuscard .fb-btn')].findIndex(b=>b.textContent.includes('Change'))")
    tap("#focuscard .fb-btn", ci if isinstance(ci, int) and ci >= 0 else 0, "🎯 Change")
    check("picker opens again", wait_for("!!document.querySelector('#focuscard select')", 5), "")
    shot("04-change")
    return GT.report()


if __name__ == "__main__":
    sys.exit(main())

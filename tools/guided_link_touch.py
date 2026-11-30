#!/usr/bin/env python3
"""🧭 MASTER P7 M3 — Guided ?project=&text= link test on the Argus phone. $0 — nothing is sent.

Opens /guided?project=hermes&text=<words> (what ▶ Continue, One Box 💬/🛠 and Iris 🛠 Build app send): a new chat opens,
the words are in the box (not sent), the address is cleaned, the project is aimed when it exists, layout rules hold.
Run on gandalf:   python3 ~/ailab/tools/guided_link_touch.py      Pictures: ~/hermes-data/_tmp/touch-guided-link/"""
from __future__ import annotations

import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guided_touch as GT                            # noqa: E402
import guided_focus_touch as GF                      # noqa: E402

GT.OUT = Path.home() / "hermes-data" / "_tmp" / "touch-guided-link"
WORDS = "Build an app: touch test words, do not send"
URL = "http://10.0.2.2:8850/guided?" + urllib.parse.urlencode({"project": "hermes", "text": WORDS})
ev, check, wait_for, shot = GT.ev, GT.check, GT.wait_for, GT.shot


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
            GT.forward(); GT.cdp.goto(URL, url_hint="8850"); break
        except OSError:
            if i == 5: raise
            time.sleep(5)
    try:
        GT.cdp.prune_frozen()                        # only the live tab is left (older 8850 tabs answered evals before)
    except Exception:                                # noqa: BLE001
        pass
    ev(f"(()=>{{location.href={URL!r}; return 1}})()")   # load the link in the very tab every check reads
    time.sleep(8)
    shot("00-first-paint")
    check("words land in the box", wait_for(f"document.getElementById('box').value==={WORDS!r}", 45), ev("document.getElementById('box').value"))
    check("nothing sent", ev(f"!document.getElementById('thread').innerText.includes({WORDS!r})"))
    check("address cleaned", wait_for("location.search===''", 10), ev("location.search"))
    check("project aimed", wait_for("/hermes/i.test((document.getElementById('proj')||{}).value||document.body.innerText.slice(0,4000))", 15))
    lay = ev(GF.LAYOUT)
    check("no sideways scroll", isinstance(lay, dict) and lay["sw"] <= lay["w"] + 1, lay)
    check("text ≥ 17 px", isinstance(lay, dict) and lay["font"] >= 17, lay)
    shot("01-box")
    ev("(()=>{const b=document.getElementById('box'); b.value=''; b.dispatchEvent(new Event('input')); return 1})()")   # leave nothing behind
    return GT.report()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ConnectionError) as e:
        print(f"📵 Lost the phone link ({e}). Wake/unlock the phone, then rerun.")
        sys.exit(2)

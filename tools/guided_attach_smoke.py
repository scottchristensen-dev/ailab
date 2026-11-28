#!/usr/bin/env python3
"""📎 Guided attachments live check (guided G6, 2026-11-27) — run on gandalf after restarting iris-receiver + the Lab.

Makes a picture with words on it, a .txt and a .md, attaches them through the Lab's own /api/guided/attach (the same door
the 📎 button and a pasted screenshot use), waits for Hermes to read them, and prints what it read. Nothing goes to a
paid model — no Send. Run:   python3 ~/ailab/tools/guided_attach_smoke.py [http://127.0.0.1:<lab port>]"""
from __future__ import annotations

import base64
import io
import json
import sys
import time
import urllib.request

LAB = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8850").rstrip("/")
OP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api(method: str, sub: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(f"{LAB}/api/guided/{sub}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "Origin": LAB})
    with OP.open(req, timeout=180) as r:
        return json.loads(r.read())


def picture() -> bytes:
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (900, 300), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, 880, 280], outline="red", width=6)
    d.text((60, 120), "ERROR 42: Save failed - disk full", fill="black")
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def main() -> int:
    c = api("POST", "new", {"face": "iris"})
    files = [("pasted-shot.png", "image/png", picture()), ("notes.txt", "text/plain", "buy milk\nfix the 📎 button".encode()),
             ("plan.md", "text/markdown", b"# Plan\n- step one")]
    for name, mime, raw in files:
        api("POST", "attach", {"id": c["id"], "name": name, "mime": mime,
                               "data_b64": f"data:{mime};base64," + base64.b64encode(raw).decode()})
    t0 = time.time()
    while time.time() - t0 < 300:
        p = api("GET", f"chat?id={c['id']}")["pending"]
        if all(x["state"] != "reading" for x in p):
            break
        time.sleep(3)
    ok = True
    for x in p:
        print(f"{'✅' if x['state'] == 'done' else '⚠'} {x['name']} ({x['kind']}): {(x['preview'] or x.get('error') or '')[:200]!r}")
        ok &= x["state"] == "done"
    pic = next((x for x in p if x["kind"] == "image"), {})
    if "42" not in (pic.get("preview") or ""):
        print("⚠ the vision model didn't copy the picture's words (look for 'ERROR 42')")
        ok = False
    print("PASS" if ok else "FAIL", f"— chat {c['id']} ({time.time() - t0:.0f} s)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

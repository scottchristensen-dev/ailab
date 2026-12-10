"""📥 Right-click a video in the AI Lab → ▶ Add to Up Next in Agora (Scott 2026-12-10).

One backend (standing rule 2026-12-09): the checks and the hand-in are Hermes's forge/library/upnext.py; this file
only turns what the Lab's pages point at (absolute paths, ?path= links) into a list for it.

  POST /api/agora/upnext {paths?:[…], urls?:[…], first?}  →  {ok, n, skipped, agora}
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

KEYS = ("path", "p", "f", "file")


def _hermes():
    hp = os.environ.get("HERMES_ROOT") or str(Path.home() / "hermes")
    if hp not in sys.path:
        sys.path.insert(0, hp)
    from forge.library import upnext as U  # noqa: PLC0415
    return U


def paths_of(b: dict) -> list[str]:
    out = [str(p) for p in (b.get("paths") or [])[:500] if isinstance(p, str)]
    for u in (b.get("urls") or [])[:500]:
        try:
            q = parse_qs(urlparse(str(u)).query)
        except ValueError:
            continue
        for k in KEYS:
            v = (q.get(k) or [""])[0]
            if v.startswith(("/", "~")):
                out.append(v)
                break
    return out


def handle(b: dict, hermes=None) -> tuple[int, dict]:
    try:
        U = hermes or _hermes()
    except Exception as e:  # noqa: BLE001
        return 503, {"ok": False, "error": f"Hermes isn't on this computer ({e})"}
    asked = paths_of(b if isinstance(b, dict) else {})
    items = []
    for p in asked:
        rp = U.path_ok(p)
        if rp:
            items.append({"path": str(rp)})
    if not items:
        return 200, {"ok": False, "error": "Nothing there Agora can play", "skipped": len(asked)}
    U.send(items, bool(b.get("first")), "ailab")
    return 200, {"ok": True, "n": len(items), "skipped": len(asked) - len(items), "agora": U.agora_open()}

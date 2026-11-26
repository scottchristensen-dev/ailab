"""🧭 Capture recipes in the AI Lab (Lab capture C4, 2026-11-25) — thin glue over Hermes capture_recipes / capture_recipe /
capture_use. The recipes themselves (portfolio refresh, demo clip) live in Hermes so Night Shift can run them too.

  GET  /api/capture/recipes        → recipes + what the portfolio refresh would take now (run / desktop / unknown)
  POST /api/capture/recipe {recipe, app?, url?, title?} → {key}   (a job in Hermes — poll /api/capture/job)
  GET  /api/capture/job?key=…      → the job (state, phase, result)
  POST /api/capture/use {path, shot} → copied into the portfolio inbox (never published)
"""
from __future__ import annotations

from pathlib import Path

from .mcp_client import HermesRefused
from .transport import HttpError


def _err(msg: str, fix: str = "", code: str = "failed", status: int = 400) -> tuple[int, dict]:
    return status, {"ok": False, "code": code, "icon": "🧭", "message": msg, "fix": fix}


def _call(app, tool: str, args: dict) -> tuple[int, dict]:
    if app.cfg.get("mode") != "connected" or not getattr(app.lab, "mcp", None):
        return _err("🧭 Recipes run through Hermes.", "Switch the Lab to connected mode.", "not_connected")
    try:
        return 200, {"ok": True, **app.lab.mcp.call(tool, args)}
    except HermesRefused as e:
        return _err(e.message, e.fix or "", e.code or "refused")
    except HttpError as e:
        return _err(f"Hermes didn't answer: {e.body}", "Check hermes-mcp is running, then try again.", "no_hermes", 502)


def listing(app, q: dict) -> tuple[int, dict]:
    code, out = _call(app, "capture_recipes", {})
    if code == 200:
        c2, apps = _call(app, "capture_apps", {})
        out["apps"] = apps.get("apps") if c2 == 200 else None
        out["apps_note"] = "" if c2 == 200 else apps.get("message", "")
    return code, out


def run(app, b: dict) -> tuple[int, dict]:
    rid = str(b.get("recipe") or "")
    args = {"recipe": rid}
    for k in ("app", "url", "title", "project"):
        if b.get(k):
            args[k] = str(b[k])[:200]
    return _call(app, "capture_recipe", args)


def job(app, q: dict) -> tuple[int, dict]:
    key = str((q.get("key") or [""])[0])
    if not key.startswith("cap:"):
        return _err("No such recipe run.", "", "bad_args")
    return _call(app, "job_wait", {"key": key, "max_s": 1})


def use(app, b: dict) -> tuple[int, dict]:
    return _call(app, "capture_use", {"path": str(b.get("path") or ""), "shot": str(b.get("shot") or "")})


def thumb_bytes(q: dict) -> bytes | None:
    """📸 A capture's thumbnail for the recipe grid — only files under ~/hermes-data/captures, only .thumb.jpg / .ba.jpg."""
    from pathlib import Path
    from . import config
    root = (config.files_home().parent / "captures").resolve()
    p = Path(str((q.get("path") or [""])[0])).expanduser()
    p = p.with_suffix(".thumb.jpg") if p.suffix in (".png", ".mp4") else p
    try:
        p = p.resolve()
    except OSError:
        return None
    if root not in p.parents or not p.name.endswith((".thumb.jpg", ".ba.jpg")) or not p.is_file():
        return None
    return p.read_bytes()


# ---------------------------------------------------------------- 👉 live-test walk (#yours=labtest, 2026-11-26)

RESTART = Path.home() / "hermes" / "scripts" / "safe_restart.sh"


def selfcheck(app, q: dict) -> tuple[int, dict]:
    """Is everything the live test needs loaded? The Lab answering this at all = the Lab has the new code; Hermes is
    probed by asking capture_assemble for an empty reel (new Hermes refuses in its own words, old Hermes has no such tool)."""
    out = {"ok": True, "lab": True, "connected": app.cfg.get("mode") == "connected" and bool(getattr(app.lab, "mcp", None)),
           "hermes": False, "hermes_up": False, "note": ""}
    if not out["connected"]:
        out["note"] = "The Lab isn't in connected mode."
        return 200, out
    try:
        app.lab.mcp.call("capture_assemble", {"items": []})
        out["hermes"] = out["hermes_up"] = True
    except HermesRefused as e:
        out["hermes_up"] = True
        out["hermes"] = "reel" in (e.message or "").lower()
        out["note"] = "" if out["hermes"] else "Hermes's tool service is running the old code."
    except HttpError as e:
        out["note"] = f"Hermes didn't answer: {str(e.body)[:120]}"
    return 200, out


def restart_hermes(app, b: dict, run=None) -> tuple[int, dict]:
    """🔄 One fixed command — safe_restart.sh hermes-mcp (waits for running work, never kills it). No arguments from the page."""
    import subprocess                                             # noqa: PLC0415
    run = run or subprocess.run
    if not RESTART.is_file():
        return _err("The restart script isn't where it should be.", f"Look for {RESTART}.", "missing")
    try:
        r = run(["bash", str(RESTART), "--wait", "120", "hermes-mcp"], capture_output=True, text=True, timeout=200)
    except subprocess.TimeoutExpired:
        return _err("The restart is still waiting for running work to finish.",
                    "Let the running job end, then tap 🔄 again.", "busy", 409)
    tail = ((r.stdout or "") + (r.stderr or "")).strip()[-400:]
    if r.returncode != 0:
        return _err("The restart didn't go through.", tail or "Run ~/hermes/scripts/safe_restart.sh hermes-mcp in a terminal.",
                    "failed", 500)
    return 200, {"ok": True, "said": tail}


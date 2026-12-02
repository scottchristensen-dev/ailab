"""🎮 Game lane (Lab upgrade U4, 2026-12-01): the builder tests Godot games with the real engine while it builds.

Hermes owns the pinned Godot 4.7.2 (forge.gaming.godot); the Lab has no engine by design. These helpers pack the
project's Godot folder, call the Hermes godot_* tools over MCP, wait for the job and turn the answer into a short
result the model can read:
  godot_check / godot_run / godot_shot / godot_play   (job → waited here, ≤ WAIT_S)
  godot_api                                           (instant, passed straight through)
Frames from godot_shot land in <project>/lab-shots/ (a .gdignore keeps them out of the game) and show as pictures.
starter() copies a phone-first Godot project (ailab/godot_starter) into an empty folder. robot() is the 🤖 play test
for a Godot build: Web export + the Hermes play-test robot, used when the build changed .gd/.tscn and no web page."""
from __future__ import annotations

import base64
import shutil
import time
from pathlib import Path

from . import ship

JOB_TOOLS = ("godot_check", "godot_run", "godot_shot", "godot_play")
TOOLS = JOB_TOOLS + ("godot_api",)
SHOTS = "lab-shots"
STARTER = Path(__file__).with_name("godot_starter")
WAIT_S = 420                    # a first web export + play test can take a few minutes
GODOT_EXT = (".gd", ".tscn", ".tres", ".godot", ".gdshader")


def find(root: Path) -> list[str]:
    """Folders (relative, "" = top) that hold a project.godot — the Lab's shots and repos/ copies left out."""
    out = []
    for pg in sorted(root.rglob("project.godot")):
        rel = pg.parent.relative_to(root).as_posix()
        parts = [] if rel == "." else rel.split("/")
        if any(p.startswith(".") or p in (SHOTS, "repos", "node_modules") for p in parts):
            continue
        out.append("" if rel == "." else rel)
    return out


def pick(root: Path, folder: str = "") -> tuple[str, str]:
    """→ (folder, error). A named folder must hold project.godot; otherwise the only / first one found."""
    if folder:
        base = (root / folder).resolve()
        if not base.is_relative_to(root.resolve()) or not (base / "project.godot").is_file():
            return "", f"No project.godot in {folder!r}. Godot folders here: {find(root) or 'none'}"
        return folder.strip("/"), ""
    found = find(root)
    if not found:
        return "", ("No Godot project in this folder (no project.godot). Start one with "
                    "{\"action\":\"starter\",\"folder\":\"game\"} or write project.godot first.")
    return found[0], ""


def files(root: Path, folder: str) -> dict:
    base = root / folder if folder else root
    got, _ = ship.collect(base)
    return {k: v for k, v in got.items() if not k.startswith(SHOTS + "/")}


def _wait(mcp, res: dict) -> dict:
    key = res.get("key")
    if not key:
        return res
    end = time.monotonic() + WAIT_S
    w: dict = {}
    while time.monotonic() < end:
        w = mcp.call("job_wait", {"key": key, "max_s": 45})
        if w.get("finished") or w.get("state") in ("done", "failed", "cancelled"):
            break
    if not (w.get("finished") or w.get("state") in ("done", "failed", "cancelled")):
        return {"error": f"Godot is still busy after {WAIT_S} s (job {key}). Try again with fewer seconds."}
    if w.get("state") != "done":
        e = w.get("error") or {}
        return {"error": f"Godot job {w.get('state')}: {e.get('message') or e}"}
    return w.get("result") if isinstance(w.get("result"), dict) else {"error": "Godot gave no result"}


def save_shots(agent, out: dict) -> dict:
    """png_b64 → files in lab-shots/ (never through the model); each one listed as a picture of the run."""
    shots = out.get("shots")
    if not isinstance(shots, list):
        return out
    d = agent.root / SHOTS
    d.mkdir(exist_ok=True)
    (d / ".gdignore").touch()
    stamp, kept = time.strftime("%Y%m%d-%H%M%S"), []
    for s in shots:
        if not isinstance(s, dict) or not s.get("png_b64"):
            continue
        rel = f"{SHOTS}/{stamp}-{str(s.get('at', 0)).replace('.', '_')}s.png"
        (agent.root / rel).write_bytes(base64.b64decode(s["png_b64"]))
        pics = getattr(agent, "pictures", None)
        if isinstance(pics, list):
            pics.append({"path": rel, "prompt": f"🎮 Godot frame at {s.get('at')} s", "model": "godot 4.7.2", "usd": 0.0,
                         "library": ""})
        kept.append({k: v for k, v in s.items() if k != "png_b64"} | {"saved_as": rel})
    return {**out, "shots": kept}


def call(agent, tool: str, args: dict) -> dict:
    """One godot_* action from the builder → a readable result (or {"error"})."""
    mcp = agent.lab.mcp
    if tool == "godot_api":
        return mcp.call(tool, {k: v for k, v in args.items() if k in ("class", "member")})
    folder, err = pick(agent.root, str(args.get("folder") or ""))
    if err:
        return {"error": err}
    try:
        payload = files(agent.root, folder)
    except Exception as e:                                       # noqa: BLE001 — too big / a key in a file
        return {"error": str(e)}
    extra = {k: v for k, v in args.items() if k in ("seconds", "at", "size", "points", "genre")}
    res = _wait(mcp, mcp.call(tool, {"files": payload, **extra}))
    if tool == "godot_shot" and not res.get("error"):
        res = save_shots(agent, res)
    return {"folder": folder or "(top)", **res}


def starter(root: Path, folder: str) -> dict:
    """Copy the phone-first Godot starter into an empty (or new) folder."""
    folder = folder.strip("/") or "game"
    if any(x in ("", ".", "..") or x.startswith(".") for x in folder.split("/")):
        return {"error": "folder must be a plain name like \"game\""}
    d = root / folder
    if (d / "project.godot").exists():
        return {"error": f"{folder}/ already holds a Godot project — change it instead."}
    if d.exists() and any(d.iterdir()):
        return {"error": f"{folder}/ isn't empty — pick a new folder name."}
    d.mkdir(parents=True, exist_ok=True)
    made = []
    for f in sorted(STARTER.iterdir()):
        if f.is_file() and not f.name.startswith("."):
            shutil.copyfile(f, d / f.name)
            made.append(f"{folder}/{f.name}")
    return {"made": made, "next": "Change main.gd (_game_step / _draw_game) into the real game, then hermes godot_check → "
                                  "godot_run → godot_shot. Phone portrait 720×1280, touch buttons + swipe, long-press = ⚙."}


def changed_godot(agent) -> bool:
    return any(str(st.get("path", "")).endswith(GODOT_EXT) for st in agent.steps if st.get("diff") and not st.get("undone"))


def robot(agent) -> dict | None:
    """🤖 The play test for a Godot build (U4.3). None = not a Godot build / no Hermes."""
    if not getattr(agent, "connected", False) or not changed_godot(agent):
        return None
    folder, err = pick(agent.root)
    if err:
        return None
    try:
        r = call(agent, "godot_play", {"folder": folder, "seconds": 15})
    except Exception as e:                                       # noqa: BLE001 — Hermes down = yellow, never green
        return {"ran": False, "ok": False, "level": "yellow", "good": [], "shots": [],
                "why": [f"🤖 Godot play test did not run: {str(e)[:200]}"]}
    if r.get("error"):
        return {"ran": False, "ok": False, "level": "yellow", "good": [], "shots": [], "why": [f"🤖 {r['error'][:240]}"]}
    checks = r.get("checks") or {}
    good = [f"✅ {k.replace('_', ' ')}" for k, v in checks.items() if v]
    bad = [f"❌ {k.replace('_', ' ')}" for k, v in checks.items() if v is False]
    if r.get("ok") is True:
        return {"ran": True, "ok": True, "level": "green", "good": good, "shots": [], "godot": True,
                "why": ["🤖 Godot play test passed (Web export, played in Chrome on gandalf)."]}
    if r.get("ok") is None:
        return {"ran": False, "ok": False, "level": "yellow", "good": good, "shots": [], "godot": True,
                "why": ["🤖 Godot play test couldn't decide: " + "; ".join(str(n) for n in (r.get("notes") or []))[:240]]}
    if checks.get("no_console_errors") is not False and checks.get("no_stall") is not False:
        # 2026-12-01 U4.5 live: Starfall opens on its "what's new" settings screen and draws its title on the canvas, so the
        # robot never "reached start" — no errors and no freeze is not proof of a broken build. Yellow: check it by hand.
        return {"ran": True, "ok": False, "level": "yellow", "good": good, "shots": [], "godot": True,
                "why": ["🤖 Godot play test: the robot couldn't get into the game (" + " · ".join(bad) + ") but saw no errors "
                        "and no freeze — an opening screen or a drawn title can stop it. Play it on the phone to be sure."]}
    return {"ran": True, "ok": False, "level": "red", "good": good, "shots": [], "godot": True,
            "why": [f"🤖 Godot play test: {r.get('verdict')}. " + " · ".join(bad) + " " +
                    "; ".join(str(n) for n in (r.get("notes") or []))[:200]]}

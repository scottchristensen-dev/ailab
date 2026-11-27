"""🦴 Copy a pose from any picture (mage lessons M4, Scott 2026-11-27 — claude/OUTLINE_2026-11-27_mage-M4-pose.md).

A picture set to 🦴 Pose in 📥 Source (or by the 🦴 Copy pose button) → Hermes motion_pull on that one still ($0, on
gandalf, cached by Hermes) → its skeleton guides the picture on a local SDXL model (Hermes image_make pose_image).
The pose source is never sent as a reference picture. A pose and character pictures can't ride one Hermes call, so the
pose wins for that run and the Steps line says so; @names still add their look words.
"""
from __future__ import annotations

from pathlib import Path

PULL_WAIT_S = 240


def source(run) -> str:
    """The 🦴 pose source (project-relative) for this run, or ""."""
    try:
        from . import refs
        return refs.pose_source(Path(run.root))
    except Exception:                                            # noqa: BLE001 — a bonus, never a blocker
        return ""


def skeleton(run, rel: str) -> tuple[str, str]:
    """(absolute skeleton path, "") or ("", why not). Never raises for a missing pose — the run goes on with words."""
    from . import makers, picture
    src = Path(run.root) / rel
    if not src.is_file():
        return "", "the pose picture isn't in this project any more"
    picture.stage(run, "🦴", "Finding the pose in your picture (on this computer, $0)")
    try:
        st = run.lab.mcp.call("motion_pull", {"path": str(src), "moments": 1})
    except Exception as x:                                       # noqa: BLE001
        if type(x).__name__ in ("Stopped", "SpendBlocked", "PrivacyRefused"):
            raise
        return "", f"Hermes couldn't look for the pose ({getattr(x, 'message', str(x))[:120]})"
    res = {"state": "done", "result": st.get("result")} if st.get("state") == "done" else \
        makers.wait_job(run, st["key"], "🦴", "Finding the pose", 0.0, "about 1 min", PULL_WAIT_S)
    pull = res.get("result") or {}
    if res.get("state") != "done":
        return "", "finding the pose stopped: " + ((res.get("error") or {}).get("message") or "no answer")
    sk = next((f.get("skeleton_path") for f in pull.get("frames") or [] if f.get("skeleton_path")), "")
    if not sk or not Path(sk).is_file():
        return "", pull.get("poses_note") or "no person found in that picture"
    return sk, ""

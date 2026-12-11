"""🔞 NSFW flow (N2, 2026-12-11) — the one place that says what 🔞 changes. Design: docs/OUTLINE_2026-11-26_nsfw-flow.md.

Scott's gate picks (2026-11-26): A1 a 🔞 switch per project / chat · B2 a failed local step may offer Venice (no-retention)
with a price, never silently · C1 Wan 2.2 14B adult-tuned for clips · D1 LUSTIFY SDXL for pictures (+ D2 a Klein LoRA slot)
· E up to 8 candidates, 4 by default. N0 proof on gandalf (2026-11-27): LUSTIFY ×4 + face + 2× ≈ 6 min each, 5.7 GB card
peak; Wan 14B clip OK; RIFE ×2 153 s.

When 🔞 is on:
  privacy   never 🌐 open — at least 🔒 private (local models; Venice no-retention only as the priced fallback)
  pictures  no reference picture → local/lustify-sdxl first (Klein can't draw nudity, D2 finding); with a character's
            reference → local Klein keeps the face, LUSTIFY next. N candidates (settings), Scott picks one.
  finish    ✨ on the picked one: FaceDetailer + Ultimate SD Upscale (Hermes image_make finish_image) — one tap, not
            automatic (≈ 6 min on the 6 GB card).
  clips     the adult-tuned 14B first when it is installed, up and unlocked; then any local model. smooth = RIFE ×2.
  writer    an abliterated local model first (open-models core set), then Venice uncensored; never a refusing model.
The 🟢 / 🟡 project guard (charproj.brief_for) is untouched: 🔞 only ever applies to 🔞 Adult projects or a chat
Scott switched himself. Invented adults only (makers_chat.adult_only) still runs on every brief.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

PHOTO = "local/lustify-sdxl"
CLOUD_REF = "venice/qwen-edit-uncensored"   # 🎭 Mage's way (2026-12-11): an uncensored multi-reference editor, face + body
CLOUD_REF_USD = 0.04                        # Hermes price row (UNVERIFIED live price)
REF_WORDS = ("Keep the face of the person in picture 1 exactly; keep the body shape and proportions of picture 2. "
             "New pose, setting and lighting as described.")
KLEIN = "local/flux2-klein-4b"
VIDEO_FIRST = ("local/wan22-14b-rapid-q4",)
WRITERS = [("ollama", "huihui_ai/qwen3-abliterated:8b"), ("venice", "venice-uncensored-1-2"),
           ("openrouter", "venice/uncensored"), ("aimlapi", "aimlapi/qwen4-35b-a3b-uncensored")]
DEFAULTS = {"candidates": 4, "upscale": 2, "smooth": True, "char_route": "facebody"}
ROUTES = {"facebody": "🎭 Face + body", "klein": "🧍 Klein"}      # Scott 2026-12-11: "option to use face+body vs Klein"
LIMITS = {"candidates": (1, 8), "upscale": (1, 4)}
STEPS = ("✍️ uncensored writer", "🎨 LUSTIFY ×{n} on gandalf", "👆 you pick one", "✨ 🎭 character face + face fix + {up}× upscale",
         "🎞 Wan 14B adult clip", "〰️ smooth ×2 (RIFE)", "🏠 nothing leaves gandalf")


def _file() -> Path:
    return Path(os.environ.get("HERMES_DATA", str(Path.home() / "hermes-data"))).expanduser() / "settings" / "nsfw.json"


def settings() -> dict:
    try:
        d = json.loads(_file().read_text())
    except (OSError, ValueError):
        d = {}
    out = dict(DEFAULTS)
    for k, (lo, hi) in LIMITS.items():
        try:
            out[k] = max(lo, min(hi, int(d.get(k, out[k]))))
        except (TypeError, ValueError):
            pass
    if "smooth" in d:
        out["smooth"] = bool(d["smooth"])
    if d.get("char_route") in ROUTES:
        out["char_route"] = d["char_route"]
    return out


def save(b: dict) -> dict:
    cur = settings()
    for k in ("candidates", "upscale"):
        if k in b:
            cur[k] = int(b[k])
    if "smooth" in b:
        cur["smooth"] = b["smooth"] in (True, 1, "1", "true", "on", "yes")
    if b.get("char_route") in ROUTES:
        cur["char_route"] = b["char_route"]
    f = _file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(cur, indent=1))
    return settings()


def on(rating: str = "", flag=None) -> bool:
    """🔞 applies to a 🔞 Adult project, or a chat whose switch Scott turned on."""
    return rating == "adult" or flag in (True, 1, "1", "true", "on", "yes")


def privacy(mode: str) -> str:
    """🔞 is never 🌐 open."""
    return mode if mode in ("private", "local") else "private"


def route(asked: str = "") -> str:
    return asked if asked in ROUTES else settings()["char_route"]


def picture_models(refs: bool, mode: str = "private", how: str = "facebody") -> list[str]:
    """🎭 2026-12-11 (mage.space research, Scott pick 1): with a character —
    🔒 private: Venice's uncensored qwen-edit takes face + body pictures (no-retention, ~$0.04 each), then local;
    🏠 local: LUSTIFY draws the body, ✨ Finish swaps the character's face in (Hermes finish_face_ref); Klein last."""
    if not refs:
        return [PHOTO, KLEIN]
    if how == "klein":                                            # 🧍 face held exactly, on gandalf; may stay clothed
        return [KLEIN, PHOTO]
    return [CLOUD_REF, PHOTO, KLEIN] if mode == "private" else [PHOTO, KLEIN]


def unlocked_models() -> set[str]:
    """Models Scott 🔓 unlocked in the Lab's video paths. Hermes marks the 14B locked in code and never clears it —
    the Lab's own unlock is the real switch (2026-12-11 bug: 14B could never be picked)."""
    try:
        from . import video as V
        return {str(p.get("model") or "") for p in V.all_paths() if p.get("locked") and p.get("unlocked")}
    except Exception:                                             # noqa: BLE001
        return set()


def video_pick(rows: list[dict]) -> str:
    """The first local video model that is installed, up and unlocked — the adult-tuned 14B before the rest."""
    free = unlocked_models()
    ok = [r["id"] for r in rows if str(r.get("id", "")).startswith("local/") and r.get("installed") and r.get("up")
          and (not r.get("locked") or r["id"] in free)]
    for want in VIDEO_FIRST:
        if want in ok:
            return want
    return ok[0] if ok else ""


def writers(available: set | None = None) -> list[tuple[str, str]]:
    return [w for w in WRITERS if available is None or w[0] in available]


def finish_args(path: str, prompt: str = "", s: dict | None = None, face: str = "") -> dict:
    s = s or settings()
    up = int(s["upscale"])
    return {**({"finish_face_ref": face} if face else {}),"finish_image": path, "finish_face": True, "finish_upscale": up if up in (1, 2, 4) else 2, "model": PHOTO,
            "prompt": (prompt or "same picture, sharper face and detail")[:1500], "task": "lab-art:nsfw-finish", "name": "finished"}


def plan(s: dict | None = None) -> dict:
    s = s or settings()
    steps = [t.format(n=s["candidates"], up=s["upscale"]) for t in STEPS if s["smooth"] or "RIFE" not in t]
    return {"on": True, "settings": s, "steps": steps, "line": " → ".join(steps)}

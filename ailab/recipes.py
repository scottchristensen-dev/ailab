"""🧾 Recipes as forms (Lab upgrade U5.2, 2026-12-01).

A recipe = a filled-in media form saved under a name, so the next one is a tap, not a chat:
  📖 story   {form, clips, narrate}                       → the 📖 Story form
  🎬 rebuild {mode, level, audio, voice, clips}           → the 🎬 Rebuild form
  🎞 clip    {length, shape, path}                        → the new 🎬 One clip form (no chat questions)
One file, <lab home>/recipes.json — the shared format Creator Studio (Hermes) can read too:
  {"version": 1, "recipes": [{"id", "kind", "name", "icon", "values": {...}, "at"}]}
Only the form's own keys are kept (each value a short string / number / bool). The idea words are never saved.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path

from . import config

KINDS = {
    "story": {"icon": "📖", "keys": {"form": str, "clips": str, "narrate": bool}},
    "rebuild": {"icon": "🎬", "keys": {"mode": str, "level": int, "audio": str, "voice": str, "clips": str}},
    "clip": {"icon": "🎞", "keys": {"length": str, "shape": str, "path": str}},
}
MAX = 60


class RecipeError(ValueError):
    pass


def _file() -> Path:
    return config.home() / "recipes.json"


def _read() -> list[dict]:
    try:
        d = json.loads(_file().read_text()) if _file().is_file() else {}
    except (OSError, ValueError):
        return []
    return [r for r in (d.get("recipes") or []) if isinstance(r, dict) and r.get("kind") in KINDS]


def _write(rows: list[dict]) -> None:
    _file().parent.mkdir(parents=True, exist_ok=True)
    tmp = _file().with_suffix(".tmp")
    tmp.write_text(json.dumps({"version": 1, "recipes": rows}, indent=2, ensure_ascii=False))
    tmp.replace(_file())


def clean(kind: str, values) -> dict:
    if kind not in KINDS:
        raise RecipeError("No such recipe kind.")
    if not isinstance(values, dict):
        raise RecipeError("values must be the form's settings")
    out = {}
    for k, t in KINDS[kind]["keys"].items():
        if k not in values:
            continue
        v = values[k]
        try:
            out[k] = bool(v) if t is bool else int(v) if t is int else re.sub(r"\s+", " ", str(v)).strip()[:120]
        except (TypeError, ValueError):
            continue
    if not out:
        raise RecipeError("Nothing to save — the form is empty.")
    return out


def listing(kind: str = "") -> list[dict]:
    rows = _read()
    return [r for r in rows if not kind or r["kind"] == kind]


def save(kind: str, name: str, values) -> dict:
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:60]
    if not name:
        raise RecipeError("Give the recipe a short name.")
    vals = clean(kind, values)
    rows = _read()
    same = next((r for r in rows if r["kind"] == kind and r["name"].lower() == name.lower()), None)
    if same:                                                       # same name = update it (no duplicates)
        same.update(values=vals, at=time.time())
        row = same
    else:
        if len(rows) >= MAX:
            raise RecipeError(f"{MAX} recipes saved — delete one first.")
        row = {"id": uuid.uuid4().hex[:8], "kind": kind, "name": name, "icon": KINDS[kind]["icon"], "values": vals, "at": time.time()}
        rows.append(row)
    _write(rows)
    return row


def delete(rid: str) -> bool:
    rows = _read()
    keep = [r for r in rows if r.get("id") != rid]
    if len(keep) == len(rows):
        return False
    _write(keep)
    return True


def clip_answers(values: dict, paths: list[dict]) -> dict:
    """🎞 One clip: the form's picks → the 🎬 video run's stored answer, so it never stops to ask them again.
    Start from is only in the answer when the run will ask it (more than one path on)."""
    from . import video                                            # noqa: PLC0415
    v = clean("clip", values)
    qs = dict((q, c) for q, c in video.QUESTIONS)
    length = v.get("length") or next(c for c in qs["Length?"] if "⭐" in c).replace(" ⭐", "")
    shape = v.get("shape") or next(c for c in qs["Shape?"] if "⭐" in c).replace(" ⭐", "")
    parts = [f"Length? → {length}", f"Shape? → {shape}"]
    on = [p for p in paths if p["on"]]
    if len(on) > 1:
        pick = next((p for p in on if p["id"] == v.get("path")), None) or next((p for p in on if p["star"]), on[0])
        parts.append(f"Start from? → {pick['label']}")
    return {"video": " · ".join(parts)}

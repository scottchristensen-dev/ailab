"""🎭 Character model lists (Nude 4-view M1, Scott 2026-12-07: "allow for multiple models, or models that change as we
find them").

<hermes-data>/settings/character_models.json holds two ordered lists of uncensored cloud picture models:
  front   the anchor / front view (text → picture)            default [venice/lustify-v8, venice/chroma]
  angles  side / back views that take the front as reference  default [venice/qwen-edit-uncensored]
Read on EVERY call (same loader shape as Hermes mcp_images.ref_flags for image_ref_flags.json), so a saved new order
takes effect on the next character. Bad entries (not a "venice/<name>" string) are logged and skipped; a missing,
unreadable or empty file/list = the defaults. Model Scout (one model per slot) is deliberately not used.
Cloud only: 🔒 Private / 🏠 Local only and 🧸 Kids never get these — the callers keep those rules.
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path

DEFAULTS = {"front": ["venice/lustify-v8", "venice/chroma"], "angles": ["venice/qwen-edit-uncensored"]}
SLOTS = tuple(DEFAULTS)
GOOD = re.compile(r"venice/[a-z0-9][a-z0-9._-]{0,80}")
log = logging.getLogger("ailab.character_models")


def path() -> Path:
    return Path(os.environ.get("HERMES_DATA", str(Path.home() / "hermes-data"))).expanduser() / "settings" / "character_models.json"


def _raw() -> dict:
    try:
        d = json.loads(path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except Exception as e:                                       # noqa: BLE001 — bad file = defaults, said once per read
        log.warning("character_models.json unreadable (%s) — using the defaults", e)
        return {}
    if not isinstance(d, dict):
        log.warning("character_models.json is not an object — using the defaults")
        return {}
    return d


def models(slot: str, bad: list | None = None) -> list[str]:
    """Ordered, de-duplicated model ids for 'front' or 'angles'. Each skipped entry is logged and, when `bad` is given,
    appended to it as plain words (so a job can show it on screen)."""
    if slot not in DEFAULTS:
        raise ValueError(f"slot is one of {SLOTS}")
    want = _raw().get(slot)
    if want is None:
        return list(DEFAULTS[slot])
    if not isinstance(want, list):
        want = [want]
    out = []
    for m in want:
        if isinstance(m, str) and GOOD.fullmatch(m.strip()):
            if m.strip() not in out:
                out.append(m.strip())
            continue
        why = f"character_models.json {slot}: skipped bad entry {str(m)[:60]!r} (needs venice/<model>)"
        log.warning(why)
        if bad is not None:
            bad.append(why)
    if not out:
        log.warning("character_models.json %s: no usable entry — using the defaults", slot)
        return list(DEFAULTS[slot])
    return out


def ensure() -> Path:
    """Write the starting file if there is none (never overwrites Scott's order)."""
    p = path()
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(DEFAULTS, indent=2) + "\n", encoding="utf-8")
    return p

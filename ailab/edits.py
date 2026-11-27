"""✏️ Edit a picture (mage lessons M2, Scott 2026-11-27 — claude/OUTLINE_2026-11-27_mage-lessons.md).

On any picture the Lab made: ✏️ Edit → say what it should become →
- 🔁 Refine (no paint): the whole picture is redrawn from itself; the slider says how much may change.
- 🖌 Paint the part to change (inpaint / outfit swap): only the painted part is redrawn, the rest stays pixel-exact.
The mask is saved as <project>/.shelf/masks/mask-<stamp>.png (white = redo, black = keep) and the run is a 🖼 picture run
whose batch carries {"edit": {"src", "mask", "strength"}}. Hermes image_make does the work on a LOCAL SDXL model
(edit_image / edit_mask / edit_strength) — $0; with no local SDXL running the Lab says so and spends nothing.
"""
from __future__ import annotations

import base64
import re
import time
from pathlib import Path

PIC = (".png", ".jpg", ".jpeg", ".webp")
MAX_MASK = 8_000_000
MIN_S, MAX_S = 0.15, 1.0
WORDS = {"refine": "🔁 Refine — the whole picture redrawn from itself", "paint": "🖌 Only the painted part redrawn",
         "finish": "✨ Enhance"}
UPSCALES = (1, 2, 4)        # ✨ M3: 1 = faces only · 2 = detailed · 4 = fast (RealESRGAN ×4)


def _inside(root: Path, rel: str, folder_ok=None) -> Path | None:
    rel = str(rel or "").strip().lstrip("/")
    if not rel or ".." in Path(rel).parts:
        return None
    p = (Path(root) / rel).resolve()
    try:
        p.relative_to(Path(root).resolve())
    except ValueError:
        return None
    return p if p.is_file() and p.suffix.lower() in PIC else None


def norm(e) -> dict | None:
    """The edit part of a batch request, cleaned. None = not an edit."""
    if not isinstance(e, dict) or not str(e.get("src") or "").strip():
        return None
    out = {"src": str(e["src"]).strip().lstrip("/"), "mask": str(e.get("mask") or "").strip().lstrip("/")}
    try:
        s = float(e.get("strength")) if e.get("strength") not in (None, "") else None
    except (TypeError, ValueError):
        s = None
    out["strength"] = None if s is None else round(max(MIN_S, min(MAX_S, s)), 2)
    if ".." in Path(out["src"]).parts or ".." in Path(out["mask"]).parts:
        return None
    f = e.get("finish")
    if isinstance(f, dict):                                    # ✨ M3 Enhance: no mask, no strength
        try:
            up = int(f.get("upscale", 2))
        except (TypeError, ValueError):
            up = 2
        out.update(mask="", strength=None, finish={"face": f.get("face", True) not in (False, 0, "0", "false"),
                                                   "upscale": up if up in UPSCALES else 2})
        if out["finish"]["upscale"] == 1 and not out["finish"]["face"]:
            return None
    return out


def save_mask(root, data_url: str) -> dict:
    """The page's painted mask (PNG data URL, white on black) → <project>/.shelf/masks/. Returns {ok, path} or a message."""
    m = re.fullmatch(r"data:image/png;base64,([A-Za-z0-9+/=]+)", str(data_url or ""))
    if not m:
        return {"ok": False, "icon": "🖌", "message": "The painted mask didn't arrive as a picture — paint again."}
    raw = base64.b64decode(m.group(1))
    if not raw.startswith(b"\x89PNG\r\n\x1a\n") or len(raw) > MAX_MASK:
        return {"ok": False, "icon": "🖌", "message": "The mask is too big or not a PNG."}
    d = Path(root) / ".shelf" / "masks"
    d.mkdir(parents=True, exist_ok=True)
    stem, n = time.strftime("mask-%Y%m%d-%H%M%S"), 2
    f = d / f"{stem}.png"
    while f.exists():
        f, n = d / f"{stem}-{n}.png", n + 1
    f.write_bytes(raw)
    return {"ok": True, "path": f".shelf/masks/{f.name}"}


def of(run) -> dict | None:
    """{'src': abs, 'mask': abs|'', 'strength', 'mode'} for this run, or None (not an edit / files gone)."""
    e = (getattr(run, "batch", None) or {}).get("edit")
    if not isinstance(e, dict):
        return None
    root = Path(run.root)
    src = _inside(root, e.get("src", ""))
    if not src:
        return {"error": f"🖼 The picture to edit ({e.get('src')}) isn't in this project any more."}
    mask = _inside(root, e.get("mask", "")) if e.get("mask") else None
    if e.get("mask") and not mask:
        return {"error": "🖌 The painted mask is missing — paint the part again."}
    if isinstance(e.get("finish"), dict):
        return {"src": str(src), "mask": "", "strength": None, "mode": "finish", "src_rel": e["src"], "finish": e["finish"]}
    return {"src": str(src), "mask": str(mask or ""), "strength": e.get("strength"), "mode": "paint" if mask else "refine",
            "src_rel": e["src"]}


def finish_words(f: dict) -> str:
    """✨ the Steps line: what Enhance does."""
    up = {1: "", 2: "⬆ 2× detailed", 4: "⬆ 4× fast"}[f["upscale"]]
    return " + ".join(x for x in ("🙂 faces" if f["face"] else "", up) if x)


def args_for(ed: dict) -> dict:
    if ed.get("finish"):                                       # ✨ M3: Hermes image_make finish_image
        return {"finish_image": ed["src"], "finish_face": bool(ed["finish"]["face"]),
                "finish_upscale": int(ed["finish"]["upscale"])}
    a = {"edit_image": ed["src"]}
    if ed.get("mask"):
        a["edit_mask"] = ed["mask"]
    if ed.get("strength") is not None:
        a["edit_strength"] = ed["strength"]
    return a


# ✏️ edit with the model that made the picture (live 2026-11-27: an anime picture was edited on Juggernaut because the
# dialog sends no Look line). ComfyUI writes its graph into the PNG's "prompt" text chunk — read the checkpoint name.
_CKPTS = {"illustrious": "local/illustrious-xl-v0.1", "ponydiffusion": "local/pony-v6-xl", "juggernaut": "local/juggernaut-xl-v9",
          "lustify": "local/lustify-sdxl", "sd_xl_base": "local/sdxl-base-1.0"}


def made_with(path: str) -> str:
    """'local/<sdxl id>' the picture was made with, or '' (not a ComfyUI SDXL picture, or unreadable)."""
    try:
        raw = Path(path).read_bytes()[:400_000]
    except OSError:
        return ""
    if not raw.startswith(b"\x89PNG"):
        return ""
    m = re.search(rb'"ckpt_name":\s*"([^"]+)"', raw)
    name = m.group(1).decode("utf-8", "replace").lower() if m else ""
    return next((mid for key, mid in _CKPTS.items() if key in name), "")

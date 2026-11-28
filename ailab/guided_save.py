"""📁 Save it for me (Scott 2026-11-28: Guided kept telling him to `mkdir` and save the .md himself before a build).

Scott taps 📁 on a Guided message → the Lab makes the folder and writes the file. Allowed places only:
  ~/hermes-forge/tasks/…   (where build commands `cat` their prompt from)
  any folder shared ✏️ read + write in ⚙️ → 📂 Folder access
Text files only (.md .txt .json .yaml .yml), ≤ 1 MB, no dot-folders, no links, nothing that looks like a key.
An existing file is kept as a backup copy first (30 days, same as 📋 Review). Every save is in the 🧾 access log.
"""
from __future__ import annotations

import re
import shutil
import time
from pathlib import Path

from . import access, config, secretscan

EXT_RX = re.compile(r"(?i)\.(md|txt|json|ya?ml)$")
MAX_BYTES = 1_000_000


class SaveError(Exception):
    pass


def roots() -> list[Path]:
    home = Path.home().resolve()
    out = [home / "hermes-forge" / "tasks"]
    out += [Path(g["path"]) for g in access.grants() if access.mode_of(g["name"]) == "readwrite"]
    return out


def resolve(raw: str) -> Path:
    raw = str(raw or "").strip().strip("`'\"")
    home = Path.home().resolve()
    if not raw:
        raise SaveError("No file path given.")
    p = home / raw[2:] if raw.startswith("~/") else Path(raw)
    if not p.is_absolute() or ".." in p.parts:
        raise SaveError(f"{raw}: give a full path like ~/hermes-forge/tasks/plan.md.")
    if not EXT_RX.search(p.name):
        raise SaveError(f"{p.name}: only text files (.md .txt .json .yaml).")
    try:
        parts = p.relative_to(home).parts
    except ValueError:
        raise SaveError("Only inside your home folder.") from None
    if any(s.startswith(".") for s in parts):
        raise SaveError("Never into dot-folders (settings, keys).")
    root = next((r for r in roots() if p == r or r in p.parents), None)
    if root is None:
        raise SaveError(f"{raw}: not an allowed place. Allowed: ~/hermes-forge/tasks/ or a folder shared ✏️ in ⚙️ → 📂 Folder access.")
    probe = home
    for s in parts:
        probe = probe / s
        if probe.is_symlink():
            raise SaveError(f"{raw}: goes through a link — not saved.")
    if p.exists() and not p.is_file():
        raise SaveError(f"{raw}: something that isn't a file is already there.")
    return p


def save(raw_path: str, content: str) -> dict:
    content = str(content or "")
    if not content.strip():
        raise SaveError("Nothing to save — the text is empty.")
    if len(content.encode()) > MAX_BYTES:
        raise SaveError("Too big (over 1 MB).")
    if secretscan.has_secret(content):
        raise SaveError("The text holds something that looks like a key or password — not saved.")
    p = resolve(raw_path)
    backup = ""
    if p.is_file():
        if p.read_text(errors="replace") == content:
            return {"ok": True, "path": str(p), "same": True, "message": f"✅ Already saved: {p}"}
        b = config.home() / "approvals" / "backups" / f"{time.strftime('%Y%m%d-%H%M%S')}-guided-{p.name}"
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, b)
        backup = str(b)
    made = not p.parent.exists()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.ailab-save")
    tmp.write_text(content)
    tmp.replace(p)
    if p.read_text() != content:
        raise SaveError("Written but it doesn't read back the same — check it by hand.")
    access.log("guided_save", "guided", str(p), bytes=len(content.encode()), backup=backup)
    return {"ok": True, "path": str(p), "made_folder": made, "backup": backup,
            "message": f"✅ Saved {p}" + (" (made the folder)" if made else "") + (" — old copy kept 30 days" if backup else "")}

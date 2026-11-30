"""📂 Folder access (Scott 2026-11-28: "I need to be able to grant ailab access to folders and files").

Scott picks folders in ⚙️ Settings → 📂 Folder access and sets each to:
  👁 read        — the agent may find / list / pull (copy into the project). Never writes.
  ✏️ readwrite   — also writes NEW files straight in. Changing or deleting an EXISTING file is held for Scott's ✅
                   (📋 Review — the same tap card as code proposals; overwrites keep a backup, deletes go to a trash folder).
Granted folders join the 🔗 linked folders (repos.py), so every read rule there applies (no dotfiles, keys, databases,
links out, secrets). The grants file lives in ~/.config/ailab (a dot-folder the agent's tools can never write) and is
changed only by the Settings panel — there is no agent action for it.
Always refused: the home folder itself, dot-folders, the 🛡 Guard, the Lab/Hermes code (those are guarded code links).
Always read-only: ERASMUS + BTC bot folders (Scott's rule: bot configs read-only).
"""
from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

from . import config

MODES = ("read", "readwrite")
FORCE_READ_RX = re.compile(r"(?i)erasmus|btc_ai")
NAME_RX = re.compile(r"[a-z0-9][a-z0-9_-]{0,29}")
KEEP_DAYS = 30


class AccessError(Exception):
    pass


def _file() -> Path:
    return config.home() / "access.json"


def _log_file() -> Path:
    return config.home() / "access_log.jsonl"


def trash_dir() -> Path:
    return config.home() / "approvals" / "trash"


def grants() -> list[dict]:
    try:
        rows = json.loads(_file().read_text())
    except (OSError, ValueError):
        return []
    return [r for r in rows if isinstance(r, dict) and r.get("name") and r.get("path") and r.get("mode") in MODES]


def _save(rows: list[dict]) -> None:
    f = _file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=1))
    tmp.replace(f)


def mode_of(name: str) -> str:
    """'read' | 'readwrite' for a granted folder · '' when it isn't a grant (a code link: read + propose)."""
    g = next((r for r in grants() if r["name"] == name), None)
    if not g:
        return ""
    return "read" if FORCE_READ_RX.search(g["path"]) else g["mode"]


def check_path(raw: str, cfg: dict | None = None) -> Path:
    from . import guardlink                                     # noqa: PLC0415
    raw = str(raw or "").strip()
    if not raw:
        raise AccessError("Type a folder path, like ~/Pictures/art.")
    home = Path.home().resolve()
    p = home / raw[2:] if raw.startswith("~/") else home if raw == "~" else Path(raw)
    if not p.is_absolute():
        p = home / p
    probe = Path(p.anchor)
    for s in p.parts[1:]:
        probe = probe / s
        if probe.is_symlink():
            raise AccessError(f"{raw}: goes through a link — pick the real folder.")
    rp = p.resolve()
    try:
        parts = rp.relative_to(home).parts
    except ValueError:
        raise AccessError("Only folders inside your home folder.") from None
    if not parts:
        raise AccessError("Not the whole home folder — pick the folders the Lab needs.")
    if any(s.startswith(".") for s in parts):
        raise AccessError("Dot-folders (settings, keys) are never shared.")
    if not rp.is_dir():
        raise AccessError(f"{raw}: no such folder.")
    if guardlink.is_guard_path(rp):
        raise AccessError("The 🛡 Guard's folder is never shared.")
    if guardlink.program_of(cfg or config.load(), rp):
        raise AccessError("That's Lab/Hermes code — it's already linked and changes go through the 🛡 Guard.")
    return rp


def finance_verdict(p: Path) -> str:
    """🧱 Hermes finance wall (Hardening B2 P2.1, 2026-11-30): '' · 'allow' · 'warn' (this week) · 'refuse'.
    Same rule as Hermes' own scanners (hermes_local/exclusions.py + config/finance_wall.json). If Hermes can't be
    reached, the Lab's older rule stands: ERASMUS / bot folders read-only."""
    try:
        import sys                                             # noqa: PLC0415
        hl = str(Path.home() / "hermes" / "dist" / "hermes-local")
        if hl not in sys.path:
            sys.path.insert(0, hl)
        from hermes_local import exclusions as X               # noqa: PLC0415
        v = X.finance_wall(p)
        if v in ("warn", "refuse"):
            X._fw_log(str(p), v)
        return v
    except Exception:                                          # noqa: BLE001
        return "warn" if FORCE_READ_RX.search(str(p)) else ""


def _slug(p: Path, taken: set) -> str:
    base = re.sub(r"[^a-z0-9_-]+", "-", p.name.lower()).strip("-_")[:24] or "folder"
    if not base[0].isalnum():
        base = "f" + base
    name, i = base, 2
    while name in taken:
        name, i = f"{base}-{i}", i + 1
    return name


def add(raw_path: str, mode: str = "read", cfg: dict | None = None) -> dict:
    cfg = cfg or config.load()
    if mode not in MODES:
        raise AccessError("Pick 👁 read or ✏️ read + write.")
    rp = check_path(raw_path, cfg)
    rows = grants()
    if any(Path(r["path"]) == rp for r in rows):
        raise AccessError("That folder is already shared — change its mode instead.")
    taken = {r["name"] for r in rows} | set((cfg.get("repos") or {}).keys())
    fw = finance_verdict(rp)
    if fw == "refuse":
        raise AccessError("🧱 That folder is behind the finance wall — Hermes and the Lab only see file names there.")
    forced = bool(FORCE_READ_RX.search(str(rp))) or bool(fw)
    row = {"name": _slug(rp, taken), "path": str(rp), "mode": "read" if forced else mode, "added": int(time.time())}
    _save(rows + [row])
    log("grant", row["name"], "", mode=row["mode"], path=str(rp), **({"finance_wall": fw} if fw else {}))
    note = ("🧱 Finance wall: reads here are logged this week, then refused." if fw == "warn"
            else "ERASMUS / bot folders stay 👁 read only." if forced and mode != "read" else "")
    return {**row, **({"note": note} if note else {})}


def set_mode(name: str, mode: str) -> dict:
    if mode not in MODES:
        raise AccessError("Pick 👁 read or ✏️ read + write.")
    rows = grants()
    row = next((r for r in rows if r["name"] == name), None)
    if not row:
        raise AccessError(f"No shared folder called {name!r}.")
    if mode == "readwrite" and FORCE_READ_RX.search(row["path"]):
        raise AccessError("ERASMUS / bot folders stay 👁 read only.")
    row["mode"] = mode
    _save(rows)
    log("mode", name, "", mode=mode)
    return row


def remove(name: str) -> dict:
    rows = grants()
    keep = [r for r in rows if r["name"] != name]
    if len(keep) == len(rows):
        raise AccessError(f"No shared folder called {name!r}.")
    _save(keep)
    log("revoke", name, "")
    return {"removed": name}


def log(action: str, name: str, rel: str, **extra) -> None:
    try:
        f = _log_file()
        f.parent.mkdir(parents=True, exist_ok=True)
        with open(f, "a") as fh:
            fh.write(json.dumps({"at": int(time.time()), "action": action, "folder": name, "path": rel, **extra}) + "\n")
    except OSError:
        pass


def recent(n: int = 40) -> list[dict]:
    try:
        lines = _log_file().read_text().splitlines()[-n:]
    except OSError:
        return []
    out = []
    for line in reversed(lines):
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def write_new(root: Path, name: str, rel: str, text: str) -> dict:
    """✏️ readwrite only: a NEW file goes straight in (the caller already passed repos.safe)."""
    from . import repos                                         # noqa: PLC0415
    t = repos.safe(root, rel)
    if t.exists():
        raise AccessError("exists")
    t.parent.mkdir(parents=True, exist_ok=True)
    tmp = t.with_name(f".{t.name}.ailab-new")
    tmp.write_text(text)
    tmp.replace(t)
    log("write_new", name, rel, bytes=len(text.encode()))
    return {"path": rel, "written": True}


def to_trash(t: Path, aid: str) -> str:
    d = trash_dir()
    d.mkdir(parents=True, exist_ok=True)
    dst = d / f"{aid}-{t.name}"
    shutil.move(str(t), str(dst))
    return str(dst)


def prune(now: float | None = None) -> int:
    """Trash and overwrite backups older than 30 days go (Scott: undo for 30 days)."""
    cut, gone = (now or time.time()) - KEEP_DAYS * 86400, 0
    for d in (trash_dir(), config.home() / "approvals" / "backups"):
        if not d.is_dir():
            continue
        for f in d.iterdir():
            try:
                if f.is_file() and f.stat().st_mtime < cut:
                    f.unlink()
                    gone += 1
            except OSError:
                continue
    return gone

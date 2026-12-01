"""⏪ Save points (Lab upgrade U3.1, 2026-12-01): every agent change is a commit in a hidden git kept OUTSIDE the project.

The git folder is <AILAB_HOME>/projects/<id>/savepoints.git with the project folder as its work tree, so the project's own
.git (if any) is never read or touched, and nothing new appears in the project. Linked code (repos/), .git, node_modules
and the Lab's own dot-folders are left out. Too big (> SIZE_MAX) → no save points; the run never waits on this.

save(root, pid, msg)  → short sha, or "" (nothing changed / skipped / git missing)
points(pid, n)        → newest first: [{sha, msg, at}]
go_back(root, pid, sha) → saves the current state first ("before going back"), then makes the folder match `sha`:
                         files changed since come back, files added since are removed (tracked ones only)."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from . import config

SIZE_MAX = 300 * 1024 * 1024            # a project bigger than this gets no save points (git would be slow)
EXCLUDE = "repos/\n.git/\nnode_modules/\n.lab-*/\n__pycache__/\n*.pyc\n.*.undone\n.*.agent\n"
ENV = {"GIT_AUTHOR_NAME": "AI Lab", "GIT_AUTHOR_EMAIL": "lab@localhost", "GIT_COMMITTER_NAME": "AI Lab",
       "GIT_COMMITTER_EMAIL": "lab@localhost", "GIT_TERMINAL_PROMPT": "0"}


def gitdir(pid: str) -> Path:
    return config.home() / "projects" / pid / "savepoints.git"


def _git(root: Path, pid: str, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", f"--git-dir={gitdir(pid)}", f"--work-tree={root}", *args], capture_output=True, text=True,
                       errors="replace", stdin=subprocess.DEVNULL, timeout=60, env={**os.environ, **ENV}, cwd=str(root))
    if check and r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])
    return r.stdout


def _size(root: Path) -> int:
    n = 0
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ("repos", ".git", "node_modules") and not d.startswith(".lab-")]
        for f in fns:
            try:
                n += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
        if n > SIZE_MAX:
            break
    return n


def _ready(root: Path, pid: str) -> bool:
    if not shutil.which("git") or not root.is_dir() or _size(root) > SIZE_MAX:
        return False
    g = gitdir(pid)
    if not (g / "HEAD").is_file():
        g.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", "--bare", str(g)], capture_output=True, timeout=30, env={**os.environ, **ENV})
        _git(root, pid, "config", "core.bare", "false")
        _git(root, pid, "config", "gc.auto", "0")
    (g / "info").mkdir(exist_ok=True)
    (g / "info" / "exclude").write_text(EXCLUDE)
    return True


def save(root, pid: str, msg: str) -> str:
    """A save point of the folder as it is now. Never raises — a save point is a help, never a blocker."""
    try:
        root = Path(root)
        if not _ready(root, pid):
            return ""
        _git(root, pid, "add", "-A", ".")
        has_head = _git(root, pid, "rev-parse", "--verify", "-q", "HEAD", check=False).strip()
        if has_head and not _git(root, pid, "status", "--porcelain").strip():
            return has_head[:12]                                 # nothing changed: the last point already is this state
        _git(root, pid, "commit", "-q", "--allow-empty", "-m", (msg or "save point")[:200])
        return _git(root, pid, "rev-parse", "HEAD").strip()[:12]
    except Exception:                                            # noqa: BLE001
        return ""


def points(pid: str, n: int = 40) -> list[dict]:
    g = gitdir(pid)
    if not (g / "HEAD").is_file():
        return []
    r = subprocess.run(["git", f"--git-dir={g}", "log", f"-{int(n)}", "--format=%h%x09%ct%x09%s"], capture_output=True,
                       text=True, errors="replace", timeout=30)
    out = []
    for line in r.stdout.splitlines():
        sha, at, msg = (line.split("\t", 2) + ["", ""])[:3]
        if sha:
            out.append({"sha": sha, "at": int(at or 0), "msg": msg})
    return out


def go_back(root, pid: str, sha: str) -> dict:
    root = Path(root)
    if not sha or not all(c in "0123456789abcdef" for c in sha) or len(sha) < 7:
        raise ValueError("That save point isn't a real one.")
    if not (gitdir(pid) / "HEAD").is_file():
        raise ValueError("This project has no save points yet.")
    if _git(root, pid, "cat-file", "-t", sha, check=False).strip() != "commit":
        raise ValueError("That save point isn't in this project.")
    was = save(root, pid, f"⏪ before going back to {sha[:7]}")
    _git(root, pid, "read-tree", "-u", "--reset", sha)          # the folder now matches the save point (tracked files)
    _git(root, pid, "commit", "-q", "--allow-empty", "-m", f"⏪ went back to {sha[:7]}")
    return {"ok": True, "sha": sha[:12], "undo_with": was}


def diff(root, pid: str, since: str, cap: int = 14000) -> str:
    """What changed in the folder since a save point (for the 🔍 second look). "" when there is nothing to show."""
    try:
        root = Path(root)
        if not since or not (gitdir(pid) / "HEAD").is_file():
            return ""
        save(root, pid, "🔍 state for the second look")
        out = _git(root, pid, "diff", "--stat", "--patch", "--no-color", "-U2", since, "HEAD", check=False)
        return out if len(out) <= cap else out[:cap] + "\n… (cut)"
    except Exception:                                            # noqa: BLE001
        return ""

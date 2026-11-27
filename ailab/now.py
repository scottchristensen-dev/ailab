"""🕒 Now (shared Mind M3, Scott 2026-11-27): what is happening right now, shared by every chat.

Dated observations, newest last, in config.home()/mind/now.jsonl:
    {"id", "at", "where", "kind": "picture"|"note", "text", "state": "looking"|"done"|"failed", "file"?}

A picture Scott attaches (📎 in Lab chat first — his pick B1) is kept in ~/hermes-data/mind/now/ (visible, 0600) and a
local vision model on gandalf (Hermes vision_check, $0, nothing leaves gandalf) writes 2–3 plain lines about what is on
the screen. Those lines are what other chats (Iris, Claude over MCP) see — never the picture itself.

Rules: nothing here becomes a rule or a memory line; a line the sensitive filter flags is never shown to a hosted model;
✗ forget removes a line and its picture; lines older than KEEP_DAYS and rows past KEEP_ROWS roll off.
"""
from __future__ import annotations

import base64
import fcntl
import json
import os
import re
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from . import config, memory

KEEP_DAYS = 7
KEEP_ROWS = 400
MAX_PIC = 8 * 1024 * 1024
MAX_TEXT = 600
WAIT_S = 20
MAX_WAIT_S = 300
SCREEN_Q = ("This is a screenshot from Scott's phone or computer. In two or three short plain sentences say: which app or "
            "page it is, what is on the screen (titles, buttons, numbers, any error or warning shown word for word), "
            "and what he seems to be doing. Say only what you can see.")
NOW_RX = re.compile(r"\b(now|right now|currently|working on|latest|just|today|screen ?shot|picture|photo|screen|status|"
                    r"where (are|were) we|what (are|were) we|this|that)\b", re.I)


def root() -> Path:
    d = config.mind_home() / "mind"
    d.mkdir(parents=True, exist_ok=True)
    return d


def pics() -> Path:
    d = Path(os.environ.get("AILAB_NOW_PICS") or Path.home() / "hermes-data" / "mind" / "now")
    d.mkdir(parents=True, exist_ok=True)
    return d


def _file() -> Path:
    return root() / "now.jsonl"


@contextmanager
def _lock():
    with open(root() / ".now.lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _read() -> list[dict]:
    try:
        rows = [json.loads(x) for x in _file().read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []
    return [r for r in rows if isinstance(r, dict) and r.get("id")]


def _archive(rows: list[dict]) -> None:
    """🌙 M5: rows leaving Now (rolled off or condensed) keep their text in now-archive.jsonl — pictures still go."""
    if not rows:
        return
    with open(root() / "now-archive.jsonl", "a") as fh:
        for r in rows:
            fh.write(json.dumps({k: r[k] for k in ("id", "at", "where", "kind", "text") if k in r}, ensure_ascii=False) + "\n")


def _save(rows: list[dict]) -> None:
    cut = time.time() - KEEP_DAYS * 86400
    keep = [r for r in rows if r.get("at", 0) >= cut][-KEEP_ROWS:]
    _archive([r for r in rows if r not in keep and r.get("text") and r.get("kind") != "summary"])
    for r in rows:
        if r not in keep and r.get("file"):
            try:
                (pics() / r["file"]).unlink()
            except OSError:
                pass
    tmp = _file().with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep))
    tmp.replace(_file())


def _update(rid: str, **kw) -> dict | None:
    with _lock():
        rows = _read()
        for r in rows:
            if r["id"] == rid:
                r.update(kw)
                _save(rows)
                return r
    return None


def add(text: str, where: str = "", kind: str = "note", **extra) -> dict:
    row = {"id": uuid.uuid4().hex[:10], "at": time.time(), "where": str(where or "")[:40], "kind": kind,
           "text": re.sub(r"\s+", " ", str(text or "")).strip()[:MAX_TEXT], "state": extra.pop("state", "done"), **extra}
    with _lock():
        rows = _read()
        rows.append(row)
        _save(rows)
    return row


def _settle(r: dict) -> dict:
    """A row still 'looking' long after the look's own time limit was cut off (Lab restarted mid-look) → failed."""
    if r.get("state") == "looking" and time.time() - r.get("at", 0) > MAX_WAIT_S + 120:
        return {**r, "state": "failed", "why": "the Lab restarted while gandalf was looking — 📎 it again"}
    return r


def recent(hours: float = 24, limit: int = 30) -> list[dict]:
    cut = time.time() - hours * 3600
    return [_settle(r) for r in _read() if r.get("at", 0) >= cut][-limit:]


def get(rid: str) -> dict | None:
    r = next((r for r in _read() if r["id"] == rid), None)
    return _settle(r) if r else None


def forget(rid: str) -> dict:
    with _lock():
        rows = _read()
        r = next((x for x in rows if x["id"] == rid), None)
        if not r:
            return {"ok": False, "code": "gone", "message": "Already gone."}
        rows.remove(r)
        if r.get("file"):
            try:
                (pics() / r["file"]).unlink()
            except OSError:
                pass
        _save(rows)
    return {"ok": True}


def condense(ids: list[str], text: str, where: str = "reflector") -> dict:
    """🌙 M5 (Scott's ✅ on a Reflector proposal): several Now lines → one summary line. The originals move to
    now-archive.jsonl and ride inside the summary row so ↶ (uncondense) can put them back. Pictures are kept."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()[:MAX_TEXT]
    with _lock():
        rows = _read()
        pick = [r for r in rows if r["id"] in set(ids)]
        if len(pick) != len(set(ids)) or not text:
            return {"ok": False, "code": "stale", "message": "Some of those Now lines are already gone — nothing changed."}
        _archive(pick)
        row = {"id": uuid.uuid4().hex[:10], "at": max(float(r.get("at", 0)) for r in pick), "where": str(where)[:40],
               "kind": "summary", "text": text, "state": "done", "merged": pick}
        rest = [r for r in rows if r not in pick]
        rest.append(row)
        rest.sort(key=lambda r: float(r.get("at", 0)))
        _save(rest)
    return {"ok": True, "id": row["id"]}


def uncondense(sid: str) -> dict:
    with _lock():
        rows = _read()
        s = next((r for r in rows if r["id"] == sid and r.get("kind") == "summary"), None)
        if not s:
            return {"ok": False, "code": "gone", "message": "That summary is gone."}
        rows.remove(s)
        rows += s.get("merged") or []
        rows.sort(key=lambda r: float(r.get("at", 0)))
        _save(rows)
    return {"ok": True}


def pic_path(r: dict) -> Path | None:
    p = pics() / str(r.get("file") or "")
    return p if r.get("file") and p.is_file() else None


def _line(r: dict) -> str:
    when = time.strftime("%a %H:%M", time.localtime(r["at"]))
    icon = {"picture": "📸", "summary": "🌙"}.get(r["kind"], "📝")
    body = r["text"] or ("(still looking at it)" if r.get("state") == "looking" else "(no description)")
    return f"- {when} {icon} {r['where']}: {body}"


def block(ask: str = "", aud: str = "cloud", limit: int = 8, hours: float = 24) -> str:
    """The Now lines for a model. Local: the newest few. Hosted: only when the ask is about now / this screen, or the
    line fits the ask — and never a line the sensitive filter flags."""
    rows = [r for r in recent(hours, 60) if r.get("text") or r.get("state") == "looking"]
    if aud != "local":
        rows = [r for r in rows if not memory.sensitive(r["text"])]
        if not NOW_RX.search(ask or ""):
            words = memory.task_words(ask)
            rows = [r for r in rows if sum(memory._has(w, r["text"].lower()) for w in words) >= 2]
    rows = rows[-limit:]
    return ("## 🕒 now — what Scott has been doing (newest last)\n" + "\n".join(_line(r) for r in rows)) if rows else ""


# ---- 📸 the Observer: a picture → 2–3 plain lines, looked at on gandalf ------------------------------------------
def _ext(raw: bytes) -> str:
    return ".png" if raw[:4] == b"\x89PNG" else ".webp" if raw[8:12] == b"WEBP" else ".jpg"


def decode(data: str) -> bytes:
    s = str(data or "")
    if s.startswith("data:"):
        s = s.split(",", 1)[-1]
    try:
        raw = base64.b64decode(s, validate=False)
    except Exception as e:                                       # noqa: BLE001
        raise ValueError("That isn't a picture.") from e
    if len(raw) < 64 or not (raw[:4] == b"\x89PNG" or raw[:3] == b"\xff\xd8\xff" or raw[8:12] == b"WEBP"):
        raise ValueError("Only PNG, JPEG or WebP pictures.")
    if len(raw) > MAX_PIC:
        raise ValueError(f"The picture is over {MAX_PIC // 1_000_000} MB.")
    return raw


def observe(app, raw: bytes, where: str = "lab-chat", note: str = "", wait: bool = False) -> dict:
    """Save the picture, add a 'looking' row, describe it in the background (or now, wait=True)."""
    rid = uuid.uuid4().hex[:10]
    name = f"{time.strftime('%Y-%m-%d_%H%M%S')}_{rid}{_ext(raw)}"
    p = pics() / name
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(raw)
    row = {"id": rid, "at": time.time(), "where": str(where or "")[:40], "kind": "picture", "text": "", "state": "looking",
           "file": name, "note": re.sub(r"\s+", " ", str(note or "")).strip()[:300]}
    with _lock():
        rows = _read()
        rows.append(row)
        _save(rows)
    if wait:
        _describe(app, rid, raw)
        return get(rid) or row
    threading.Thread(target=_describe, args=(app, rid, raw), daemon=True, name=f"now-{rid}").start()
    return row


def _describe(app, rid: str, raw: bytes) -> None:
    mcp = getattr(getattr(app, "lab", None), "mcp", None)
    if not mcp:
        _update(rid, state="failed", why="standalone Lab — no Hermes vision", text="")
        return
    t0 = time.time()
    try:
        st = mcp.call("vision_check", {"image_b64": base64.b64encode(raw).decode(), "caption": True, "question": SCREEN_Q})
        key = (st or {}).get("key")
        if not key:
            raise RuntimeError("Hermes didn't start the look.")
        while True:
            res = mcp.call("job_wait", {"key": key, "max_s": WAIT_S})
            if res.get("finished") or res.get("state") in ("done", "failed", "cancelled"):
                break
            if time.time() - t0 > MAX_WAIT_S:
                raise RuntimeError(f"no answer after {MAX_WAIT_S} s")
        out = res.get("result") or {}
        cap = str(out.get("caption") or "").strip()
        if res.get("state") != "done" or not cap or out.get("refused"):
            raise RuntimeError(str((res.get("error") or {}).get("message") or "the vision model gave no description")[:200])
        _update(rid, state="done", text=re.sub(r"\s+", " ", cap)[:MAX_TEXT], seconds=int(time.time() - t0),
                model=str(out.get("model") or ""))
    except Exception as e:                                       # noqa: BLE001 — a failed look leaves the picture + note
        _update(rid, state="failed", why=str(getattr(e, "message", "") or e)[:200])


def view(limit: int = 30) -> list[dict]:
    out = []
    for r in reversed(recent(KEEP_DAYS * 24, limit)):
        out.append({k: r.get(k) for k in ("id", "at", "where", "kind", "text", "state", "note", "why", "seconds")}
                   | {"pic": bool(pic_path(r))})
    return out

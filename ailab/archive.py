"""🗄 Archive search (shared Mind M4, Scott 2026-11-27): find what was said or decided before.

One SQLite full-text index (FTS5, config.home()/mind/archive.db) over:
  docs   — handoffs, outlines, audits, plans and build prompts in ~/hermes/docs, ~/hermes/prompts, ~/ailab/docs
           (never docs/archive/ — superseded). Split at headings into short pieces.
  chats  — Iris Research chats (~/hermes-data/research_chat/chats) and Lab chats (config.home()/chats):
           what Scott said and what came back, one piece per exchange.

The index updates itself on each search (only files whose size/mtime changed are re-read, so it costs a stat per file).
Read-only on every source. Who sees what (Scott's pick C1):
  local  → docs + chats
  hosted → docs only, and never a piece the sensitive filter flags.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
import time
from pathlib import Path

from . import config, memory

MAX_FILE = 400_000
PIECE = 1400
SNIP = 360
_LOCK = threading.Lock()
WORD_RX = re.compile(r"[A-Za-z0-9][A-Za-z0-9+._-]{1,}")


def _home() -> Path:
    return Path(os.environ.get("AILAB_ARCHIVE_ROOT") or Path.home())


def sources() -> list[tuple[str, Path, str]]:
    """(kind, folder, glob) — what gets indexed."""
    h = _home()
    return [("docs", h / "hermes/docs", "*.md"), ("docs", h / "hermes/prompts", "*.md"), ("docs", h / "ailab/docs", "*.md"),
            ("iris-chat", h / "hermes-data/research_chat/chats", "*.json"), ("lab-chat", config.home() / "chats", "*/chat.json")]


def _db() -> sqlite3.Connection:
    d = config.mind_home() / "mind"
    d.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(d / "archive.db", timeout=10)
    c.execute("create table if not exists files(path text primary key, sig text, kind text)")
    c.execute("create virtual table if not exists pieces using fts5(text, title unindexed, path unindexed, kind unindexed, "
              "at unindexed, tokenize='porter unicode61')")
    return c


def _sig(p: Path) -> str:
    st = p.stat()
    return f"{st.st_size}:{int(st.st_mtime)}"


def _doc_pieces(p: Path) -> list[tuple[str, str]]:
    text = p.read_text(errors="replace")[:MAX_FILE]
    out, head, buf = [], p.stem, []
    for line in text.splitlines():
        if re.match(r"^#{1,3} ", line) and buf:
            out.append((head, "\n".join(buf)))
            buf = []
        if re.match(r"^#{1,3} ", line):
            head = f"{p.stem} › {line.lstrip('#').strip()[:80]}"
        buf.append(line)
    if buf:
        out.append((head, "\n".join(buf)))
    small = []
    for h, body in out:                                   # long sections → PIECE-size parts
        for i in range(0, max(1, len(body)), PIECE):
            part = body[i:i + PIECE].strip()
            if part:
                small.append((h, part))
    return small


def _chat_pieces(p: Path, kind: str) -> list[tuple[str, str]]:
    try:
        d = json.loads(p.read_text(errors="replace")[:MAX_FILE * 4])
    except ValueError:
        return []
    title = str(d.get("title") or p.parent.name if kind == "lab-chat" else d.get("title") or p.stem)[:80]
    out = []
    if kind == "iris-chat":
        msgs = [m for m in d.get("messages") or [] if m.get("role") in ("user", "assistant") and m.get("content")]
        for i, m in enumerate(msgs):
            if m["role"] != "user":
                continue
            reply = next((x["content"] for x in msgs[i + 1:i + 2] if x["role"] == "assistant"), "")
            out.append((title, f"Scott: {m['content']}\nAnswer: {reply}"[:PIECE]))
    else:
        for t in d.get("turns") or []:
            out.append((title, f"Scott: {t.get('user', '')}\nAnswer: {t.get('text', '')}"[:PIECE]))
    return out


def refresh() -> dict:
    """Bring the index up to date. Returns counts."""
    added = removed = 0
    with _LOCK:
        c = _db()
        try:
            known = dict(c.execute("select path, sig from files"))
            seen = set()
            for kind, folder, pat in sources():
                if not folder.is_dir():
                    continue
                for p in folder.glob(pat):
                    if "archive" in p.relative_to(folder).parts[:-1] or not p.is_file():
                        continue
                    key, sig = str(p), _sig(p)
                    seen.add(key)
                    if known.get(key) == sig:
                        continue
                    pieces = _doc_pieces(p) if kind == "docs" else _chat_pieces(p, kind)
                    c.execute("delete from pieces where path = ?", (key,))
                    at = p.stat().st_mtime
                    c.executemany("insert into pieces(text, title, path, kind, at) values (?,?,?,?,?)",
                                  [(body, title, key, kind, at) for title, body in pieces])
                    c.execute("insert or replace into files values (?,?,?)", (key, sig, kind))
                    added += 1
            for key in set(known) - seen:
                c.execute("delete from pieces where path = ?", (key,))
                c.execute("delete from files where path = ?", (key,))
                removed += 1
            c.commit()
            total = c.execute("select count(*) from files").fetchone()[0]
        finally:
            c.close()
    return {"changed": added, "removed": removed, "files": total}


def _match(q: str) -> str:
    words = [w for w in WORD_RX.findall(q or "") if w.lower() not in memory.STOP and w.lower() not in memory.STOP3][:10]
    return " OR ".join('"' + w.replace('"', "") + '"' for w in words)


def search(q: str, aud: str = "cloud", limit: int = 6, kinds: tuple = ()) -> list[dict]:
    """Best pieces for `q`, newest first among equals. Hosted → docs only, sensitive pieces dropped."""
    m = _match(q)
    if not m:
        return []
    try:
        refresh()
    except (OSError, sqlite3.Error):
        pass
    allowed = set(kinds) if kinds else ({"docs", "iris-chat", "lab-chat"} if aud == "local" else {"docs"})
    if aud != "local":
        allowed &= {"docs"}
    c = _db()
    try:
        rows = c.execute("select title, path, kind, at, snippet(pieces, 0, '«', '»', ' … ', 40), text, bm25(pieces) "
                         "from pieces where pieces match ? order by bm25(pieces) limit 60", (m,)).fetchall()
    except sqlite3.Error:
        rows = []
    finally:
        c.close()
    out, per_file = [], {}
    for title, path, kind, at, snip, text, score in rows:
        if kind not in allowed or (aud != "local" and memory.sensitive(text)):
            continue
        if per_file.get(path, 0) >= 2:
            continue
        per_file[path] = per_file.get(path, 0) + 1
        out.append({"title": title, "file": Path(path).name, "kind": kind,
                    "date": time.strftime("%Y-%m-%d", time.localtime(at)), "snippet": re.sub(r"\s+", " ", snip)[:SNIP]})
        if len(out) >= limit:
            break
    return out


def block(q: str, aud: str = "cloud", limit: int = 4) -> str:
    hits = search(q, aud, limit)
    return ("## 🗄 from earlier work (search)\n" + "\n".join(f"- {h['date']} {h['file']}: {h['snippet']}" for h in hits)) if hits else ""

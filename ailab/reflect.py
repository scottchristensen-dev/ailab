"""🌙 Reflector card (shared Mind M5, Scott 2026-11-27): the Lab side of Hermes' nightly Reflector.

Hermes `forge/mind/reflector.py` writes proposals into <mind store>/mind/proposals/YYYY-MM-DD.json and never edits
anything. This module is where Scott's tap turns a proposal into a change — the Lab stays the only writer:
  remove   ✅ → the line goes (same path as a review apply, so ↶ undo works) · ✗ → never proposed again
  conflict keep A / keep B → the other line goes · both → never asked again
  add      ✅ → a mined rule becomes his [scott] line in `mined-rules` · ✗ → never proposed again
  now      ✅ → the lines become one summary line; originals move to now-archive.jsonl (↶ puts them back)
A proposal whose line changed since the night (edited, moved) is marked stale and nothing is written.
Gate B1 (week 1): nothing here runs without a tap.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import config, memory, now


def _dir() -> Path:
    d = config.mind_home() / "mind" / "proposals"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _latest() -> Path | None:
    files = sorted(p for p in _dir().glob("20*.json"))
    return files[-1] if files else None


def _load(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def _save(p: Path, d: dict) -> None:
    tmp = p.with_name(f".{p.name}.tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    os.replace(tmp, p)


def _reject(k: str) -> None:
    f = _dir() / "rejected.json"
    try:
        keys = json.loads(f.read_text())
    except (OSError, ValueError):
        keys = []
    if k and k not in keys:
        keys.append(k)
        f.write_text(json.dumps(keys[-2000:]))


def _line_now(subject: str, n: int) -> str | None:
    try:
        lines = memory.read(subject)["lines"]
    except memory.MemError:
        return None
    return lines[n - 1]["text"] if 1 <= n <= len(lines) else None


def listing() -> dict:
    p = _latest()
    if not p:
        return {"date": "", "items": [], "waiting": 0, "summary": "No Reflector pass yet — it runs after the Night window."}
    d = _load(p)
    items = d.get("items") or []
    for x in items:                                 # mark stale on read so the card never offers a wrong line
        if x.get("state") == "waiting" and x["kind"] == "remove" and _line_now(x["subject"], x["n"]) != x["before"]:
            x["state"] = "stale"
    return {"date": d.get("date", ""), "model": d.get("model", ""), "counts": d.get("counts", {}), "items": items,
            "waiting": sum(1 for x in items if x.get("state") == "waiting")}


def _remove_line(subject: str, n: int, before: str) -> dict:
    if _line_now(subject, n) != before:
        return {"ok": False, "code": "stale", "message": "That line changed since last night — nothing written."}
    w = memory.apply_answers(f"- ({subject}#{n}) [remove] {before}\n")
    return {"ok": True, "undo": w.get("undo") or [], "kind": "memory"}


def decide(rid: str, choice: str) -> dict:
    """choice: ok | no (remove, now) · keep_a | keep_b | both (conflict)."""
    p = _latest()
    if not p:
        return {"ok": False, "code": "none", "message": "No proposals."}
    d = _load(p)
    x = next((i for i in d.get("items") or [] if i.get("id") == rid), None)
    if not x:
        return {"ok": False, "code": "gone", "message": "No such proposal."}
    if x.get("state") != "waiting":
        return {"ok": False, "code": "done", "message": f"Already {x.get('state')}."}
    res: dict = {"ok": True}
    if choice in ("no", "both"):
        _reject(x.get("key", ""))
        x["state"] = "kept" if choice == "both" else "rejected"
    elif x["kind"] == "remove" and choice == "ok":
        res = _remove_line(x["subject"], x["n"], x["before"])
    elif x["kind"] == "conflict" and choice in ("keep_a", "keep_b"):
        drop = x["b"] if choice == "keep_a" else x["a"]
        res = _remove_line(drop["subject"], drop["n"], drop["text"])
    elif x["kind"] == "add" and choice == "ok":          # a mined rule (Scott 17:22) → his own line in mined-rules
        try:
            have = {l["text"].lower() for l in memory.read(x["subject"])["lines"]}
        except memory.MemError:
            have = set()
        if x["text"].lower() in have:
            res = {"ok": False, "code": "stale", "message": "That rule is already in memory."}
        else:
            w = memory.apply_answers(f"- ({x['subject']}#new) [add] {x['text']}\n")
            res = {"ok": bool(w.get("applied")), "undo": w.get("undo") or [], "kind": "memory"}
    elif x["kind"] == "now" and choice == "ok":
        r = now.condense(x["rows"], x["text"], where=x.get("where") or "reflector")
        res = {"ok": r["ok"], "undo": r.get("id"), "kind": "now", **({} if r["ok"] else r)}
    else:
        return {"ok": False, "code": "bad_choice", "message": "That choice does not fit this proposal."}
    if res.get("ok") and x.get("state") == "waiting":
        x["state"] = "applied"
        x["undo"] = res.get("undo")
    elif res.get("code") == "stale":
        x["state"] = "stale"
    _save(p, d)
    return {**res, "state": x["state"]}


def undo(rid: str) -> dict:
    p = _latest()
    d = _load(p) if p else {}
    x = next((i for i in d.get("items") or [] if i.get("id") == rid), None)
    if not x or x.get("state") != "applied":
        return {"ok": False, "code": "not_applied", "message": "Nothing to undo."}
    r = now.uncondense(x["undo"]) if x["kind"] == "now" else memory.undo_ids(list(x.get("undo") or []))
    if r.get("ok", True):
        x["state"] = "waiting"
        x.pop("undo", None)
        _save(p, d)
    return {"ok": bool(r.get("ok", True)), **({} if r.get("ok", True) else r)}


def questions(limit: int = 20) -> list[dict]:
    """For the 🎙️ voice review: duplicates first, worded so a plain "remove" answer maps to (subject#n) [remove]."""
    out = []
    for x in listing()["items"]:
        if x.get("state") == "waiting" and x["kind"] == "remove":
            out.append({"id": f"{x['subject']}#{x['n']}", "reflector": x["id"],
                        "ask": f"Duplicate in {x['subject'].replace('-', ' ')}: “{x['before']}” — it is also in "
                               f"{x['keep']['subject'].replace('-', ' ')}. Remove this copy?"})
        if len(out) >= limit:
            break
    return out

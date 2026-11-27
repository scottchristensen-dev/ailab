"""🏷 @name characters (mage lessons M1, Scott 2026-11-27 — claude/OUTLINE_2026-11-27_mage-lessons.md).

Type `@Mara` anywhere in a picture or video prompt → the Lab finds Mara in Hermes's global cast (MCP cast_list), sends
her anchor picture as a reference (first, ahead of the project's 📌 strip) and adds her card's look words after Scott's
own words, so the face and clothes hold even on a model that ignores references. The `@` is dropped from the words the
picture model sees ("@Mara on a beach" → "Mara on a beach"). An @name with no card is said once on the Steps line and
otherwise ignored. Never a blocker: no Hermes / no match = the old path.
"""
from __future__ import annotations

import re
from pathlib import Path

MAX_CALLS = 3                                   # same cap as 🎬 Production leads — refs are 1–4 pictures
HANDLE_RX = re.compile(r"(?<![\w@.])@([A-Za-z][A-Za-z0-9_-]{0,39})\b")
PASS = ("Stopped", "SpendBlocked", "PrivacyRefused")


def find(words: str) -> list[str]:
    """@names in the order typed, each once (case kept as typed). E-mail addresses don't count."""
    out: list[str] = []
    for m in HANDLE_RX.finditer(words or ""):
        n = m.group(1)
        if n.lower() not in {x.lower() for x in out}:
            out.append(n)
    return out


def plain(words: str) -> str:
    """The words with every @ handle turned into the bare name."""
    return HANDLE_RX.sub(lambda m: m.group(1), words or "")


def _key(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def resolve(run, words: str) -> tuple[list[dict], list[str]]:
    """([{id, name, brief, anchor_path}], [@names with no card]). Cached on the run; [] when not connected."""
    got = getattr(run, "_handles", None)
    if got is not None:
        return got
    names = find(words)
    found: list[dict] = []
    missing: list[str] = []
    if names and getattr(run, "connected", False):
        try:
            chars = run.lab.mcp.call("cast_list", {}).get("characters", []) or []
        except Exception as e:                                   # noqa: BLE001
            if type(e).__name__ in PASS:
                raise
            chars = None
        if chars is None:
            missing = []                                         # Hermes didn't answer — say nothing, old path
        else:
            by = {}
            for c in chars:
                k = _key(str(c.get("name", "")))
                if k and k not in by:                            # first card wins on a shared name
                    by[k] = c
            for n in names:
                c = by.get(_key(n))
                if not c:
                    missing.append(n)
                    continue
                if len(found) >= MAX_CALLS:
                    continue
                cid = str(c.get("id", ""))
                info = dict(c)
                if cid and not (info.get("brief") and info.get("anchor_path")):
                    try:
                        info.update(run.lab.mcp.call("cast_get", {"id": cid}) or {})
                    except Exception as e:                       # noqa: BLE001
                        if type(e).__name__ in PASS:
                            raise
                found.append({"id": cid, "name": str(info.get("name") or n), "typed": n,
                              "brief": str(info.get("brief", "")), "anchor_path": str(info.get("anchor_path", ""))})
    run._handles = (found, missing)
    return run._handles


def refs(run, words: str) -> list[str]:
    """Anchor pictures of the @named characters that exist on disk."""
    return [c["anchor_path"] for c in resolve(run, words)[0] if c["anchor_path"] and Path(c["anchor_path"]).is_file()]


def who_line(chars: list[dict]) -> str:
    """'Mara: a 30-year-old woman, … Jun: …' from the cards; the name: prefix is added when a brief lacks it."""
    out = []
    for c in chars:
        b = re.sub(r"\s+", " ", c.get("brief", "")).strip().rstrip(".")
        if not b or b.lower().startswith("copied from"):        # a 📌-import card has no look words
            continue
        out.append(b if b.lower().startswith(c["name"].lower() + ":") else f"{c['name']}: {b}")
    return ". ".join(out) + "." if out else ""


def apply(run, prompt: str, mine: str, words: str) -> tuple[str, str, dict]:
    """(prompt, mine) with @ dropped + the cards' look words right after his words; info for the Steps line ({} = none)."""
    if not find(words):
        return prompt, mine, {}
    chars, missing = resolve(run, words)
    p2, m2 = plain(prompt), plain(mine)
    line = who_line(chars)
    if line and line.lower() not in p2.lower():
        p2 = (f"{m2.rstrip('.')}. {line} {p2[len(m2):].lstrip(' .')}" if p2.startswith(m2)
              else f"{p2.rstrip('.')}. {line}").strip()
    info = {"called": [c["name"] for c in chars], "missing": missing,
            "refs": [Path(x).name for x in refs(run, words)], "who": line}
    return p2, m2, info


def why(info: dict) -> str:
    bits = []
    if info.get("called"):
        bits.append("🏷 " + ", ".join("@" + n for n in info["called"]) + " — their character pictures lead the references")
    if info.get("missing"):
        bits.append("no saved character called " + ", ".join("@" + n for n in info["missing"])
                    + " (⭐ Make a character first)")
    return " · ".join(bits)

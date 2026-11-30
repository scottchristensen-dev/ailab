"""🔧 Tool knowledge for the Lab (✦ Ask everywhere M6, Scott 2026-11-30: "make sure the AI Lab has full understanding of
the decompiler"). One Markdown file per Hermes tool in ailab/toolknow/ with a front-matter `words:` line. When a chat's
words name the tool, mind.context adds that file to the task block (never to the cached always block). Plain files in
the repo — not memory: nothing here is about Scott, so it's safe for local and cloud brains alike."""
from __future__ import annotations

import re
from pathlib import Path

DIR = Path(__file__).resolve().parent / "toolknow"
MAX_CHARS = 5000


def _load() -> list[dict]:
    out = []
    for f in sorted(DIR.glob("*.md")):
        t = f.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S)
        if not m:
            continue
        head, body = m.group(1), m.group(2).strip()
        meta = dict(re.findall(r"^(\w+):\s*(.*)$", head, re.M))
        words = re.findall(r'"([^"]+)"|(\S+)', meta.get("words", ""))
        out.append({"tool": meta.get("tool", f.stem), "page": meta.get("page", ""),
                    "words": [a or b for a, b in words], "body": body})
    return out


def for_ask(text: str, limit: int = 2) -> str:
    low = " " + re.sub(r"\s+", " ", str(text or "").lower()) + " "
    hits = []
    for k in _load():
        score = sum(1 for w in k["words"] if (" " + w.lower() + " ") in low or (len(w) > 6 and w.lower() in low))
        if score:
            hits.append((score, k))
    hits.sort(key=lambda x: -x[0])
    return "\n\n".join(k["body"] for _, k in hits[:limit])[:MAX_CHARS]


def catalog() -> list[dict]:
    return [{"tool": k["tool"], "page": k["page"]} for k in _load()]

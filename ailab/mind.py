"""🧠 Mind (shared Mind M1, Scott 2026-11-27 — outline ~/hermes/docs/OUTLINE_2026-11-27_shared-mind.md).

One call for every place Scott talks to an AI:  mind.context(portal, ask, project, aud)  →  two blocks

  always  — the same bytes all session (so a provider can cache it):
            📜 constitution (his hard rules — only Scott adds a line) · how he wants things · standing rules ·
            🗂 index: one line per other subject = what the Lab knows it knows, opened on demand
  task    — only what fits this ask (project rules, his earlier picks, single lines from other subjects, craft lessons)

Who is asking (Scott's pick C1, 2026-11-27):
  local  (a model on gandalf)  → everything, and it may open any subject whole
  cloud  (a hosted model)      → constitution + preferences + standing rules + only the lines that fit the ask.
                                 No profile, no index, no whole subjects, and never a line the sensitive filter flags.

Nothing here writes memory by itself. Constitution lines are PROPOSED from his existing rules; a line only becomes
constitution when Scott taps ✅ (saved as his own [scott] line, undo-able like any memory write).
"""
from __future__ import annotations

import json
import re
import uuid

from . import archive, config, memory, now

CONSTITUTION = "constitution"
CONST_DESC = "Scott's hard rules — loaded first everywhere; only Scott adds or changes a line"
ALWAYS_LOCAL = (CONSTITUTION, "claude-profile", "claude-preferences", "claude-standing-rules")
ALWAYS_CLOUD = (CONSTITUTION, "claude-preferences", "claude-standing-rules")
ALWAYS_CHARS = 9000                   # the always block never grows past this (index lines are dropped first)
INDEX_MAX = 80
PROPOSE_FROM = ("claude-preferences", "claude-standing-rules", "claude-design-rules", "claude-ai-lab", memory.LEARNED)
RULE_RX = re.compile(r"\b(never|always|must|only (?:when|after|if|scott)|not? .{0,30}without)\b", re.I)
OPEN_HINT = ('To read one whole: {"action":"memory","open":"NAME"} · to search earlier handoffs, plans and chats: '
             '{"action":"memory","search":"WORDS"}')


def audience(local: bool) -> str:
    return "local" if local else "cloud"


def _aud(aud: str) -> str:
    return "local" if aud == "local" else "cloud"       # anything unknown gets the smaller, safer block


def _texts(name: str, aud: str) -> list[str]:
    try:
        lines = [l["text"] for l in memory.read(name)["lines"]]
    except memory.MemError:
        return []
    return lines if aud == "local" else [t for t in lines if not memory.sensitive(t)]


def index() -> list[dict]:
    """One row per subject that is NOT always loaded — the meta knowledge."""
    return [{"name": s["name"], "description": s["description"], "count": s["count"]}
            for s in memory.subjects() if s["name"] not in ALWAYS_LOCAL and s["count"]][:INDEX_MAX]


def always_block(aud: str = "cloud", tool: bool = False) -> tuple[str, list[str]]:
    """The fixed prefix. Same store → same bytes, whatever is asked."""
    aud = _aud(aud)
    out, used = [], []
    for n in (ALWAYS_LOCAL if aud == "local" else ALWAYS_CLOUD):
        t = _texts(n, aud)
        if t:
            head = "📜 constitution — Scott's hard rules. These win over everything below" if n == CONSTITUTION else n
            out.append(f"## {head}\n" + "\n".join(f"- {x}" for x in t))
            used.append(n)
    text = "\n\n".join(out)
    if aud == "local":
        rows = [f"- {r['name']} — {(r['description'] or '').strip()[:90]} ({r['count']})" for r in index()]
        head = "## 🗂 index — what else you know about Scott (name — what it holds (lines))" + (f". {OPEN_HINT}" if tool else "")
        while rows and len(text) + len(head) + sum(len(r) + 1 for r in rows) > ALWAYS_CHARS:
            rows.pop()
        if rows:
            text += ("\n\n" if text else "") + head + "\n" + "\n".join(rows)
            used.append("index")
    return (("What you know about Scott (his Mind — always the same):\n" + text[:ALWAYS_CHARS]) if text else ""), used


def _task_cloud(project: str, ask: str, budget: int) -> tuple[str, list[str]]:
    names = [s["name"] for s in memory.subjects()]
    out, used = [], []
    for w in re.findall(r"[a-z0-9-]+", (project or "").lower()):          # that program's own rules (CLAUDE.md) — not personal
        n = f"rules-{w}"
        if n in names and n not in used:
            t = _texts(n, "cloud")
            if t:
                out.append(f"## {n}\n" + "\n".join(f"- {x}" for x in t))
                used.append(n)
    words = memory.task_words(f"{project} {ask}")
    fit = [(nm, t) for nm, t in memory._fitting_lines([n for n in names if n not in ALWAYS_CLOUD and n not in used], words, 16)
           if not memory.sensitive(t)]
    if fit:
        out.append("## lines that fit this task\n" + "\n".join(f"- {t} ({nm})" for nm, t in fit))
        used += sorted({nm for nm, _ in fit})
    try:
        from . import craft                               # noqa: PLC0415
        rows = craft.pick("build", f"{project} {ask}", limit=4) if craft.settings(config.load()).get("on") else []
        rows = [n for n in rows if n["when"]]
        if rows:
            out.append("## craft-book (lessons from earlier builds — follow them)\n" + "\n".join(f"- {n['do']}" for n in rows))
            used.append("craft-book")
    except Exception:                                     # noqa: BLE001 — craft never blocks memory
        pass
    return "\n\n".join(out)[:budget], used


def context(portal: str, ask: str = "", project: str = "", aud: str = "cloud", budget_chars: int = 6000,
            tool: bool = False) -> dict:
    """{"always", "task", "text", "used", "audience", "portal"}. `tool` = this portal can open a subject (the agent)."""
    aud = _aud(aud)
    always, used = always_block(aud, tool)
    if aud == "local":
        task, tused = memory.for_context(project, ask, budget_chars=budget_chars, skip=ALWAYS_LOCAL)
        task = task.replace("What you know about Scott (from his Lab memory):", "What fits this task:", 1)
    else:
        body, tused = _task_cloud(project, ask, budget_chars)
        task = ("What fits this task:\n" + body) if body else ""
    try:                                                  # 🕒 M3: what Scott has been doing (never in the cached always block)
        nb = now.block(ask, aud)
    except Exception:                                     # noqa: BLE001 — now is a help, never a blocker
        nb = ""
    if nb:
        body = task.replace("What fits this task:\n", "", 1) if task else ""   # now first: portals cut the task block short
        task = "What fits this task:\n" + nb + (("\n\n" + body) if body else "")
        used = used + ["now"]
    try:                                                  # 🔧 M6 (2026-11-30): what a named Hermes tool is and how to use it
        from . import toolknow                            # noqa: PLC0415
        tk = toolknow.for_ask(ask)
    except Exception:                                     # noqa: BLE001 — a help, never a blocker
        tk = ""
    if tk:
        task = (task + "\n\n" if task else "What fits this task:\n") + "Hermes tool guide:\n" + tk
        used = used + ["toolknow"]
    return {"always": always, "task": task, "text": "\n\n".join(x for x in (always, task) if x),
            "used": used + [u for u in tused if u not in used], "audience": aud, "portal": str(portal or "")[:40]}


def search(q: str, aud: str = "cloud", limit: int = 6) -> dict:
    """🗄 M4: earlier handoffs / plans / chats that match. Hosted → docs only, never a sensitive piece."""
    aud = _aud(aud)
    try:
        return {"query": str(q)[:200], "hits": archive.search(str(q)[:500], aud, limit), "audience": aud}
    except Exception as e:                                # noqa: BLE001 — search is a help, never a blocker
        return {"query": str(q)[:200], "hits": [], "audience": aud, "error": str(e)[:160]}


def open_subject(name: str, aud: str = "cloud", ask: str = "") -> dict:
    """Local: the whole subject. Cloud: only its lines that fit `ask` (never sensitive ones)."""
    aud, name = _aud(aud), memory.slug(name)
    try:
        sub = memory.read(name)
    except memory.MemError:
        return {"error": f"No subject called {name!r}. Names are in the index."}
    if aud == "local":
        return {"name": name, "description": sub["description"], "lines": [l["text"] for l in sub["lines"]][:200], "whole": True}
    fit = [t for _, t in memory._fitting_lines([name], memory.task_words(ask), 20) if not memory.sensitive(t)]
    return {"name": name, "description": sub["description"], "lines": fit, "whole": False,
            "note": "A hosted model only gets the lines that fit the task."}


# ---- 📜 constitution: proposed from his existing rules, his tap makes it real ------------------------------------
def _pfile():
    d = config.mind_home() / "mind"
    d.mkdir(parents=True, exist_ok=True)
    return d / "constitution_proposed.json"


def _pload() -> list[dict]:
    try:
        d = json.loads(_pfile().read_text())
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _psave(rows: list[dict]) -> None:
    tmp = _pfile().with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    tmp.replace(_pfile())


def constitution() -> list[str]:
    return _texts(CONSTITUTION, "local")


def propose(limit: int = 30) -> dict:
    """Find never/always/must lines in his rules → proposals. A line he already accepted or refused is not asked again."""
    rows = _pload()
    known = {r["text"].lower() for r in rows} | {t.lower() for t in constitution()}
    added = 0
    for n in PROPOSE_FROM:
        for t in _texts(n, "cloud"):                       # cloud filter = never propose a sensitive line
            if added >= limit:
                break
            if RULE_RX.search(t) and t.lower() not in known:
                rows.append({"id": uuid.uuid4().hex[:10], "text": t, "from": n, "state": "new"})
                known.add(t.lower())
                added += 1
    _psave(rows)
    return {"added": added, "waiting": sum(r["state"] == "new" for r in rows)}


def proposals() -> list[dict]:
    return [r for r in _pload() if r["state"] == "new"]


def decide(pid: str, ok: bool, text: str = "") -> dict:
    rows = _pload()
    r = next((x for x in rows if x["id"] == pid and x["state"] == "new"), None)
    if not r:
        return {"ok": False, "code": "gone", "message": "That line was already answered."}
    saved = {}
    if ok:
        saved = memory.add_fact(CONSTITUTION, (text or r["text"]).strip(), "scott", CONST_DESC)
        if not saved.get("saved") and saved.get("why") != "already known":
            return {"ok": False, "code": "not_saved", "message": f"Not saved ({saved.get('why')})."}
    r["state"] = "accepted" if ok else "refused"
    _psave(rows)
    return {"ok": True, "state": r["state"], "waiting": sum(x["state"] == "new" for x in rows)}


def view(ask: str = "", project: str = "", aud: str = "cloud", portal: str = "view") -> dict:
    c = context(portal, ask, project, aud)
    return {**c, "always_chars": len(c["always"]), "task_chars": len(c["task"]), "index": index() if c["audience"] == "local" else [],
            "constitution": constitution() if c["audience"] == "local" else [], "proposals": proposals() if c["audience"] == "local" else []}


def snapshot(hours: float = 24) -> dict:
    """📱 Mind C3 (Scott 17:46, A1): the copy Iris keeps for when gandalf can't be reached — the hosted-size always
    block (rules + preferences), the subject index, the last `hours` of Now, and how many 🌙 proposals wait.
    Nothing the sensitive filter flags is included (the phone is not gandalf)."""
    from . import now as _now, reflect  # noqa: PLC0415
    always, _ = always_block("cloud")
    idx = [{"name": i["name"], "description": i["description"]} for i in index()
           if not memory.sensitive(f"{i['name']} {i['description']}")]
    rows = [{"at": r["at"], "where": r.get("where", ""), "kind": r.get("kind", "note"), "text": r["text"]}
            for r in _now.recent(hours, 40) if r.get("text") and not memory.sensitive(r["text"])]
    try:
        waiting = reflect.listing()["waiting"]
    except Exception:  # noqa: BLE001
        waiting = 0
    import time as _t  # noqa: PLC0415
    return {"made": _t.time(), "always": always, "index": idx, "now": rows, "waiting": waiting}

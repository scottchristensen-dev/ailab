"""🛠 Improve the Lab (Scott 2026-11-26): one tap starts a build session on the Lab's own code, like a Cowork session.

Scott picks who does the work, per session:
  lab     — the Lab's own model (cheap, inside the daily cap). Code changes go through the 🛡 Guard + his ✅ (Review).
  screen  — Claude Code opens in a terminal on gandalf's screen in ~/ailab, starter prompt already typed in.
  night   — Night Shift tonight: looks first (audit, no commits) and proposes the build for his morning OK.
  copy    — the starter prompt to paste into a Cowork / Claude session anywhere.

Every session gets a starter prompt that carries the Lab's current state (latest handoff, recent commits, uncommitted
files, Craft Book) and the house rules (permission gate, safe_restart.sh, named-path commits, handoff with night +
craft tails + the continue line). The 🛠 page shows done / doing / left and the continue line when it finishes.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
import uuid
from pathlib import Path

from . import config

WHO = {
    "lab": ("🧪", "The Lab's own model", "cheap, inside today's cap — every code change waits for your ✅ in Review"),
    "screen": ("🖥", "Claude Code on gandalf's screen", "best for big changes — opens a terminal in ~/ailab, you talk to it there"),
    "night": ("🌙", "Night Shift tonight", "looks first (no changes), proposes the build for your morning OK"),
    "copy": ("📋", "Copy for Cowork", "paste the starter into a Cowork / Claude session on any device"),
}
PROJECT_NAME = "🛠 Improve the Lab"
MAX_ASK = 4000
HANDOFF_HEAD = 2500
CONTINUE_RE = re.compile(r"^\s*(?:[-*>]\s*)?(?:\*\*)?continue(?:\*\*)?\s*[:：]?\s*[`\"“]?(continue\s.+?)[`\"”]?\s*$", re.I | re.M)


class ImproveError(ValueError):
    pass


def sdir() -> Path:
    d = config.home() / "improve"
    d.mkdir(parents=True, exist_ok=True)
    return d


def repo() -> Path:
    return config.REPO


def _git(*a: str) -> str:
    try:
        r = subprocess.run(["git", "--no-optional-locks", *a], cwd=repo(), capture_output=True, text=True, timeout=15,
                           env={"GIT_OPTIONAL_LOCKS": "0", "PATH": "/usr/bin:/bin"})
        return r.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def handoffs(since: float = 0.0) -> list[Path]:
    hs = [p for p in (repo() / "docs").glob("HANDOFF_*.md") if p.stat().st_mtime >= since - 2]   # 2 s slack: coarse file clocks
    return sorted(hs, key=lambda p: p.stat().st_mtime)


def continue_line(text: str) -> str:
    """The exact phrase a handoff tells Scott to paste next — last one wins."""
    m = CONTINUE_RE.findall(text or "")
    if m:
        return m[-1].strip().rstrip("`").strip()
    m2 = re.findall(r"`(continue [^`]{4,200})`", text or "")
    return m2[-1].strip() if m2 else ""


def craft_summary() -> dict:
    try:
        from . import craft
        rows = craft.notes()
    except Exception:                                    # noqa: BLE001 — the brief never fails on the Craft Book
        return {"live": 0, "proposed": 0, "build": []}
    live = [n for n in rows if n.get("status") == "live"]
    return {"live": len(live), "proposed": sum(1 for n in rows if n.get("status") == "proposed"),
            "build": [str(n.get("do") or "")[:200] for n in live if n.get("kind") in ("build", "any")][:8]}


def state() -> dict:
    """What a new session needs to know about the Lab right now."""
    hs = handoffs()
    last = hs[-1] if hs else None
    text = last.read_text(errors="replace") if last else ""
    dirty = [ln[3:] for ln in _git("status", "--short").splitlines() if ln.strip()]
    return {"handoff": str(last) if last else "", "handoff_name": last.name if last else "",
            "handoff_head": text[:HANDOFF_HEAD], "handoff_continue": continue_line(text),
            "commits": _git("log", "--oneline", "-8").splitlines(), "dirty": dirty[:30], "dirty_n": len(dirty),
            "craft": craft_summary()}


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return ("-".join(s.split("-")[:5]) or "session")[:40]


def starter(ask: str, who: str, st: dict | None = None, sid: str = "") -> str:
    st = st or state()
    day = time.strftime("%Y-%m-%d")
    top = slug(ask) if ask.strip() else "lab-improve"
    want = ask.strip() or ("Scott didn't say yet. Ask him what to improve in the Lab — a numbered single-digit menu "
                           "of 3–5 ideas from the latest handoff and Craft Book, one marked (recommended).")
    commits = "\n".join(f"- {c}" for c in st["commits"]) or "- (none read)"
    dirty = ("\n".join(f"- {d}" for d in st["dirty"]) + (f"\n- … and {st['dirty_n'] - 30} more" if st["dirty_n"] > 30 else "")) \
        if st["dirty"] else "- none"
    craft = st["craft"]
    cb = "\n".join(f"- {d}" for d in craft["build"]) or "- (no live build notes)"
    tools = {
        "lab": "You are the Lab's own agent. Read and change the Lab only with repo actions on \"ailab\" (pull → edit the "
               "copy → check with run → propose). Every proposal goes to Review; Scott taps ✅ and the 🛡 Guard proves, "
               "saves a copy and applies it. Never claim a change is live before his ✅.",
        "screen": "You are Claude Code in ~/ailab on gandalf. Edit the repo directly. Restart the Lab ONLY with "
                  "`~/hermes/scripts/safe_restart.sh ailab` (never bare systemctl).",
        "night": "You are a Night Shift run. Follow the night rules; this first module is an audit (no commits).",
        "chat": "You run in the background from the Lab's 💬 chat (no terminal; Scott sees your replies on his phone). "
                "Edit ~/ailab directly. Don't restart the Lab — say \"🔄 restart needed\" and Scott taps 🔄.",
        "copy": "You may be in Cowork with gandalf linked (device shell) or in Claude Code. The Lab lives in ~/ailab. "
                "Restart it ONLY with `~/hermes/scripts/safe_restart.sh ailab` (from a gandalf terminal).",
    }[who]
    return f"""# 🛠 Improve the AI Lab — {day}{f' · session {sid}' if sid else ''}

Started from the Lab's 🛠 Improve card. Who works: {WHO.get(who, ('💬', 'the Lab 💬 chat', ''))[1]}.

## What Scott wants
{want}

## Module 0 — Start here
1. Follow `~/ailab/CLAUDE.md` first actions (task inbox `~/hermes-forge/tasks/ailab/`, then `~/hermes/SESSION-LEDGER.md`,
   `~/hermes/HERMES_IRIS_MIND.md` by section only).
2. Latest handoff: `{st['handoff'] or 'none found'}`{f" — its continue line: `{st['handoff_continue']}`" if st['handoff_continue'] else ''}
3. Recent commits:
{commits}
4. Uncommitted right now (other sessions' work — leave it alone unless it is yours):
{dirty}
5. Craft Book: {craft['live']} live notes, {craft['proposed']} waiting for Scott. Live build notes:
{cb}

## How to work
- {tools}
- Brief understanding + outline (or Module 1) first, then ask: "Would you like me to proceed with the final build based on this outline?"
- Scott reads on his phone: blunt, short paragraphs, bold key terms, choices as a numbered single-digit menu with one (recommended).
- Visuals first — show him the page/result, not code. Phone UI changes get the Argus touch test.
- Commits: named paths only, one category per commit, never `git add -A`.

## Finish (every session, even a short one)
Write `docs/HANDOFF_{day}_{top}.md` with: what changed (commit hashes), what is proven live, what is left, then
- a fenced `night` block naming ONE next module (only if modules are left),
- a fenced `craft` block for anything learned about making the work come out right,
- the last line exactly: `continue: continue {top} from the {day} handoff`
The Lab's 🛠 page picks the handoff up and shows Scott the continue line.
"""


QUICK_CHARS = 400


def chat_starter(ask: str, st: dict | None = None) -> str:
    """💬 Lab chat's first message to Claude Code (2026-11-27). Lean: pointers, not pasted lists — Claude reads what it needs.
    A quick job (one small change Scott spelled out) skips the inbox/ledger reads and the handoff; that's where a
    one-line commit's $0.28 went."""
    st = st or state()
    day = time.strftime("%Y-%m-%d")
    top = slug(ask) if ask.strip() else "lab-improve"
    want = ask.strip() or "Scott didn't say yet. Ask what to improve — a numbered single-digit menu of 3–5 ideas, one ⭐."
    looks = "This looks like a **quick job**." if ask.strip() and len(ask) <= QUICK_CHARS else ""
    return f"""# 🛠 Improve the AI Lab — {day} (💬 Lab chat, background — Scott reads on his phone)

## What Scott wants
{want}

## Pick the size first {looks}
- ⚡ **Quick job** = one small change he spelled out (a word, a line, one file). Skip the task inbox / ledger reads and the
  handoff. Do it, run the check that covers it, commit (named paths), reply in ≤3 short lines with the hash.
- 🛠 **Real work** = anything else. First follow `~/ailab/CLAUDE.md` first actions (task inbox, then
  `~/hermes/SESSION-LEDGER.md`; `~/hermes/HERMES_IRIS_MIND.md` by section only), then outline + ask
  "Would you like me to proceed with the final build based on this outline?"
- Latest handoff: `{st['handoff'] or 'none found'}` · `git log --oneline -8` and `git status --short` show the rest —
  other sessions' uncommitted files are not yours. Craft Book: {st['craft']['live']} live notes (the 📓 /craft page).

## Rules
- Edit ~/ailab directly. Never restart the Lab — say "🔄 restart needed" (Scott taps 🔄).
- Commits: named paths only, one category per commit, never `git add -A`. Visuals first; phone UI changes get the Argus touch test.
- Real work finishes with `docs/HANDOFF_{day}_{top}.md` (commits, proven, left, `night` + `craft` blocks) and the last line
  `continue: continue {top} from the {day} handoff`.
"""


# ── sessions ────────────────────────────────────────────────────────────────────────────────────────────────────────
def _f(sid: str) -> Path:
    if not re.fullmatch(r"[a-z0-9]{6,16}", sid or ""):
        raise ImproveError("No such session.")
    return sdir() / f"{sid}.json"


def save(s: dict) -> dict:
    f = _f(s["id"])
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=1))
    tmp.replace(f)
    return s


def get(sid: str) -> dict:
    f = _f(sid)
    if not f.exists():
        raise ImproveError("No such session.")
    return json.loads(f.read_text())


def listing(limit: int = 20) -> list[dict]:
    rows = []
    for f in sorted(sdir().glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
        try:
            rows.append(json.loads(f.read_text()))
        except ValueError:
            continue
    return rows


def prompt_file(s: dict) -> Path:
    d = sdir() / "prompts"
    d.mkdir(exist_ok=True)
    return d / f"IMPROVE_{time.strftime('%Y-%m-%d')}_{s['id']}_{slug(s['ask'])}.md"


def new(ask: str, who: str) -> dict:
    ask = (ask or "").strip()
    if len(ask) > MAX_ASK:
        raise ImproveError(f"That's over {MAX_ASK} letters — say the main idea; the session can ask for the rest.")
    if who not in WHO:
        raise ImproveError("Pick who does the work: " + ", ".join(WHO))
    sid = uuid.uuid4().hex[:10]
    st = state()
    s = {"id": sid, "ask": ask, "who": who, "created": time.time(), "status": "ready", "run": "", "order": "",
         "launch": "", "head": _git("rev-parse", "HEAD"), "note": ""}
    s["prompt"] = starter(ask, who, st, sid)
    pf = prompt_file(s)
    pf.write_text(s["prompt"])
    s["prompt_file"] = str(pf)
    return save(s)


def project_id() -> str:
    from . import store
    for p in store.projects():
        if p.get("name") == PROJECT_NAME:
            return p["id"]
    return store.save_project(PROJECT_NAME)["id"]


# ── who does the work ───────────────────────────────────────────────────────────────────────────────────────────────
def launch_screen(pf: Path, runner=subprocess.Popen) -> tuple[bool, str]:
    """Open Claude Code on gandalf's screen through tools/ailab-session.sh (it finds the desktop + a terminal)."""
    sh = repo() / "tools" / "ailab-session.sh"
    if not sh.exists():
        return False, "tools/ailab-session.sh is missing."
    log = config.home() / "improve.log"
    try:
        with open(log, "a") as lf:
            p = runner(["bash", str(sh), str(pf)], stdout=lf, stderr=lf, stdin=subprocess.DEVNULL, start_new_session=True)
        try:
            code = p.wait(timeout=6)
        except subprocess.TimeoutExpired:
            return True, "Opening on gandalf's screen."
    except OSError as e:
        return False, f"Couldn't start the terminal helper: {e}"
    return (code == 0), {0: "Opened on gandalf's screen.", 3: "Claude Code isn't installed where the Lab can find it.",
                         4: "No desktop to open on — is Scott signed in on gandalf's screen?",
                         5: "No terminal program found on gandalf."}.get(code, f"The helper stopped (code {code}) — see {log}")


def queue_night(s: dict) -> tuple[bool, str, str]:
    from . import promptbuilder as PB
    r = PB.queue_for_claude(Path(s["prompt_file"]), "ailab", str(repo()))
    if r.get("refused"):
        return False, "Night Shift said no: " + "; ".join(map(str, r["refused"])), ""
    return True, "Queued for tonight — Night Shift looks first and proposes the build in your morning brief.", r.get("order") or ""


# ── live view + wrap-up ─────────────────────────────────────────────────────────────────────────────────────────────
def progress(s: dict, run_view: dict | None = None) -> dict:
    """✅ done / 🔨 doing / ⏳ left, plus a finished handoff and its continue line when one appears."""
    out = {"done": [], "doing": [], "left": [], "handoff": "", "continue": "", "stage": ""}
    if run_view:
        for m in run_view.get("plan") or []:
            out.get(m.get("status") if m.get("status") in ("done", "doing", "left") else "left", out["left"]).append(
                str(m.get("name") or m.get("title") or m.get("module") or "step"))
        stg = run_view.get("stage") or {}
        out["stage"] = f"{stg.get('icon', '')} {stg.get('text', '')}".strip()
        if not out["done"] and not out["doing"] and run_view.get("state") == "running":
            out["doing"].append(out["stage"] or "Working")
    head = s.get("head") or ""
    if head and s.get("who") in ("screen", "copy", "night"):
        new_c = _git("log", "--oneline", f"{head}..HEAD").splitlines()
        out["done"] += [f"Commit {c}" for c in reversed(new_c)][:20]
    hs = handoffs(s.get("created", 0))
    if hs and s.get("who") != "lab":
        h = hs[-1]
        out["handoff"], out["continue"] = str(h), continue_line(h.read_text(errors="replace"))
    if s.get("handoff"):
        out["handoff"] = s["handoff"]
        out["continue"] = s.get("continue") or out["continue"]
    return out


def wrap_lab(s: dict, run_view: dict) -> dict:
    """Lab-model sessions: the Lab writes the handoff itself (night + craft tail skeletons, continue line)."""
    day = time.strftime("%Y-%m-%d")
    top = slug(s["ask"]) if s["ask"].strip() else "lab-improve"
    pr = progress(s, run_view)
    f = repo() / "docs" / f"HANDOFF_{day}_{top}-{s['id'][:4]}.md"
    left = pr["left"] + pr["doing"]
    lines = [f"# Handoff — 🛠 Improve the Lab: {s['ask'][:80] or 'Lab improvements'} ({day})", "",
             f"Session {s['id']} · worked by the Lab's own model ({run_view.get('provider', '')} {run_view.get('model', '')}) · "
             f"${run_view.get('usd', 0):.2f} · state **{run_view.get('state', '?')}**", "",
             "## Done", *([f"- ✅ {x}" for x in pr["done"]] or ["- nothing finished"]), "",
             "## Left", *([f"- ⏳ {x}" for x in left] or ["- nothing"]), "",
             "## Changes", "- Proposed code waits in the Lab's Review list; it goes live only after Scott's ✅ through the 🛡 Guard.", ""]
    if left:
        lines += ["```night", json.dumps({"module": "M1", "prompt_file": s["prompt_file"], "prompt_anchor": "## What Scott wants",
                                         "kind": "audit", "acceptance": []}, indent=2), "```", ""]
    lines += [f"continue: continue {top} from the {day} handoff", ""]
    f.write_text("\n".join(lines))
    s.update(handoff=str(f), **{"continue": f"continue {top} from the {day} handoff"}, status="wrapped")
    return save(s)

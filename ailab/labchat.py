"""💬 Lab chat (Scott 2026-11-26): edit and add features to the AI Lab from inside the Lab, the way he uses Cowork.

One thread per chat, kept on disk (config.home()/chats/<id>/). Each message is a turn run by the chosen 🧠 brain:
  cc  — Claude Code in the background (`claude -p … --output-format stream-json`, plan login), real edits + commits in
        ~/ailab. Started in its own systemd scope so a Lab restart doesn't cut it off; output goes to a file the Lab reads.
        Tools outside the allow-list come back as 🔓 Allow buttons — never silently allowed.
  lab — a Lab model talks it through; 🔨 Build starts a Lab agent run whose changes wait for ✅ Review + 🛡 Guard.
Every turn: 📸 before | after picture of the page Scott is watching, commits with ↩ Undo, the continue line when given.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import threading
import time
import uuid
from pathlib import Path

from . import config, improve, mind

RULES = """You are working on Scott's AI Lab (~/ailab) from the Lab's 💬 chat — he reads on his phone.
- Icons, symbols and short lines first; words are a bonus. Short paragraphs, bold key terms.
- When Scott must choose, end the message with a numbered list (1–5, single digits), one marked ⭐ (recommended).
- Fewer questions (Scott 2026-11-30): a FACT about his machine or code is yours to find, never his to answer — look it
  up with your tools and say what you found. Never tell him to run or paste a read-only command. Ask only when the
  choice is really his (what he wants, a trade-off, his OK before spending, sending, deleting or building), and never
  ask what the chat already answers. Otherwise say what you are doing next and do it.
- A message starting with ↩ is Scott steering: say in one line what you now understand, drop the old plan without
  defending it, and go the new way.
- Brief understanding + outline first for anything bigger than a small fix, then ask:
  "Would you like me to proceed with the final build based on this outline?"
- Commit each finished change on its own (named paths, never `git add -A`, no `-q`) so Scott can ↩ Undo it from the chat.
- Never restart the Lab yourself (it would cut this chat off). Say "🔄 restart needed" — Scott taps 🔄 in the chat.
- Run the tests that cover what you changed (python3 -m unittest …). Never claim live what you only wrote.
- When Scott says wrap up: write docs/HANDOFF_<date>_<topic>.md (commits, proven, left, `night` + `craft` blocks)
  and end with the line: continue: continue <topic> from the <date> handoff"""

ALLOW = ["Read", "Edit", "Write", "MultiEdit", "Glob", "Grep", "TodoWrite", "WebSearch", "WebFetch",
         "Bash(python3 -m unittest:*)", "Bash(python3 -m pytest:*)", "Bash(python3 -m py_compile:*)", "Bash(python3 -m ailab:*)",
         "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)", "Bash(git add:*)",
         "Bash(git commit:*)", "Bash(git revert:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(grep:*)", "Bash(rg:*)",
         "Bash(head:*)", "Bash(tail:*)", "Bash(wc:*)", "Bash(sed -n:*)", "Bash(node --check:*)", "Bash(bash -n:*)",
         "Bash(find:*)", "Bash(git --no-optional-locks:*)", "Bash(GIT_OPTIONAL_LOCKS=0 git:*)",
         "Bash(test:*)", "Bash(git -C:*)",
         "Bash(cd:*)", "Bash(mkdir:*)", "Bash(pwd:*)", "Bash(echo:*)"]   # 04:42 phone shot: a wall of 🔓 cd / mkdir                     # 2026-11-26 Undo test: both came back as 🔓 denials
TOOL_ICON = {"Read": "📖", "Edit": "✏️", "MultiEdit": "✏️", "Write": "✍️", "Bash": "🧪", "Grep": "🔎", "Glob": "🔎",
             "TodoWrite": "🗒", "WebSearch": "🌐", "WebFetch": "🌐", "Task": "🤝"}
PAGES = {"/": "🏠", "/improve": "🛠", "/craft": "📓", "/loop": "🔁", "none": "🚫"}   # 🚫 = no 📸 (Hermes work)
MAX_MSG = 8000
HISTORY = 12


class ChatError(ValueError):
    pass


def root() -> Path:
    d = config.home() / "chats"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _dir(cid: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{10}", cid or ""):
        raise ChatError("No such chat.")
    return root() / cid


def load(cid: str) -> dict:
    f = _dir(cid) / "chat.json"
    if not f.exists():
        raise ChatError("No such chat.")
    return json.loads(f.read_text())


_save_lock = threading.Lock()


def save(c: dict) -> dict:
    d = _dir(c["id"])
    d.mkdir(parents=True, exist_ok=True)
    with _save_lock:
        tmp = d / "chat.tmp"
        tmp.write_text(json.dumps(c, indent=1))
        tmp.replace(d / "chat.json")
    return c


def listing(limit: int = 30) -> list[dict]:
    rows = []
    for f in sorted(root().glob("*/chat.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
        try:
            c = json.loads(f.read_text())
        except ValueError:
            continue
        rows.append({"id": c["id"], "title": c.get("title", ""), "brain": c.get("brain", {}), "turns": len(c.get("turns", [])),
                     "at": f.stat().st_mtime})
    return rows


def new(brain: dict, page: str = "/") -> dict:
    c = {"id": uuid.uuid4().hex[:10], "created": time.time(), "title": "", "brain": _brain_row(brain),
         "cc_session": "", "allow_extra": [], "page": page if page in PAGES else "/", "turns": []}
    return save(c)


def _brain_row(b: dict) -> dict:
    return {k: b.get(k) for k in ("id", "engine", "provider", "model", "name", "type", "strength", "where", "code", "cost")}


def _git(*a: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=improve.repo(), capture_output=True, text=True, timeout=60, check=check)


def head() -> str:
    try:
        return _git("rev-parse", "HEAD").stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def busy(c: dict) -> bool:
    return bool(c["turns"]) and c["turns"][-1].get("state") == "running"


# 🌳 Session lock, next gate (MASTER v2 Phase 7 M4, Scott 2026-11-28): each Lab chat works in its own git worktree
# (wt.py kind "lab", name chat-<id>) for ~/ailab AND ~/hermes, so two chats never edit the shared folders at once.
# Before a turn: open (once) + fast-forward to master. After it: one --no-ff merge per repo (wt.merge, the same merge lane
# Cowork uses) so the Lab, ↩ Undo and 🔄 restart see the work exactly as before. Off when flags.chat_worktree is False, or
# when the Lab's repo isn't ~/ailab (tests). Any worktree trouble → the old shared-folder behaviour, said in the turn.
CHAT_WT_KIND = "lab"


def _W():
    import sys                                                 # noqa: PLC0415
    hp = str(Path.home() / "hermes")
    if hp not in sys.path:
        sys.path.insert(0, hp)
    from forge.common import worktree as W                     # noqa: PLC0415, N812
    return W


def wt_name(cid: str) -> str:
    return "chat-" + re.sub(r"[^a-z0-9-]+", "-", str(cid).lower()).strip("-")[:40]


def trees_on(app) -> bool:
    if ((getattr(app, "cfg", None) or {}).get("flags") or {}).get("chat_worktree") is False:
        return False
    try:
        return Path(improve.repo()).resolve() == _W().repo_path("ailab").resolve()
    except Exception:                                          # noqa: BLE001
        return False


def chat_trees(app, c: dict, W=None) -> dict:
    """→ {"ailab": path, "hermes": path, "errors": [...]} — {} when off. Opens once, then catches up with master."""
    if W is None:
        if not trees_on(app):
            return {}
        W = _W()
    out: dict = {}
    for repo in ("ailab", "hermes"):
        try:
            p = W.open_(repo, wt_name(c["id"]), CHAT_WT_KIND)
            W.git(repo, wt_name(c["id"]), ["merge", "--ff-only", "--quiet", W.MAIN_BRANCH], CHAT_WT_KIND, timeout=60)
            out[repo] = str(p)
        except Exception as e:                                 # noqa: BLE001
            out.setdefault("errors", []).append(f"{repo}: {str(e)[:200]}")
    if "ailab" not in out:                                     # no own ailab folder → the old way for this turn
        return {"errors": out.get("errors", [])}
    return out


def merge_trees(c: dict, trees: dict, W=None) -> list[str]:
    """After a turn: merge each repo's chat branch into master. → short notes for the turn ('' when nothing changed)."""
    W = W or _W()
    notes = []
    for repo in ("ailab", "hermes"):
        if repo not in trees:
            continue
        try:
            r = W.merge(repo, wt_name(c["id"]), CHAT_WT_KIND)
            notes.append(f"🔀 {repo}: {r.get('files', '?')} file(s) merged into master")
        except Exception as e:                                 # noqa: BLE001
            m = str(e)
            if "Nothing to merge" in m:
                continue
            notes.append(f"⚠ {repo}: not merged — {m[:300]} (the work is safe on {W.branch_of(wt_name(c['id']), CHAT_WT_KIND)})")
    return notes


def trees_rule(trees: dict) -> str:
    if "ailab" not in trees:
        return ""
    h = f"; Hermes = {trees['hermes']}" if trees.get("hermes") else ""
    return ("\n- 🌳 You work in this chat's own git worktree: AI Lab = " + trees["ailab"] + " (your cwd)" + h +
            ". Edit and commit there, never in ~/ailab or ~/hermes (shared folders, they stay on master). "
            "After your reply the Lab merges your commits into master — don't merge yourself.")


# ── reading a Claude Code stream ─────────────────────────────────────────────────────────────────────────────────────
def parse_stream(raw: str) -> dict:
    out = {"session": "", "text": "", "tools": [], "todos": [], "cost": 0.0, "denials": [], "done": False, "error": ""}
    texts: list[str] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        t = ev.get("type")
        if ev.get("session_id"):
            out["session"] = ev["session_id"]
        if t == "assistant":
            for b in (ev.get("message") or {}).get("content") or []:
                if b.get("type") == "text" and b.get("text", "").strip():
                    texts.append(b["text"].strip())
                elif b.get("type") == "tool_use":
                    name, inp = str(b.get("name") or ""), b.get("input") or {}
                    if name == "TodoWrite" and isinstance(inp.get("todos"), list):
                        out["todos"] = [{"text": str(x.get("content") or x.get("activeForm") or "")[:120],
                                         "status": str(x.get("status") or "pending")} for x in inp["todos"]]
                    out["tools"].append({"icon": TOOL_ICON.get(name, "🔧"), "name": name, "what": _what(name, inp)})
        elif t == "result":
            out["done"] = True
            out["cost"] = float(ev.get("total_cost_usd") or 0)
            if ev.get("is_error"):
                out["error"] = str(ev.get("result") or ev.get("subtype") or "error")[:400]
            elif ev.get("result") and not texts:
                texts.append(str(ev["result"]).strip())
            for d in ev.get("permission_denials") or []:
                out["denials"].append({"tool": str(d.get("tool_name") or ""), "input": d.get("tool_input") or {},
                                       "allow": allow_pattern(str(d.get("tool_name") or ""), d.get("tool_input") or {})})
    out["text"] = texts[-1] if texts else ""
    out["all_text"] = "\n\n".join(texts)
    return out


def _what(name: str, inp: dict) -> str:
    if name in ("Read", "Edit", "Write", "MultiEdit"):
        return Path(str(inp.get("file_path") or "")).name
    if name == "Bash":
        return str(inp.get("command") or "")[:70]
    if name in ("Grep", "Glob"):
        return str(inp.get("pattern") or "")[:50]
    if name in ("WebSearch", "WebFetch"):
        return str(inp.get("query") or inp.get("url") or "")[:60]
    return ""


def allow_pattern(tool: str, inp: dict) -> str:
    if tool == "Bash":
        words = str(inp.get("command") or "").split()
        if not words:
            return ""
        return f"Bash({' '.join(words[:2]) if words[0] in ('git', 'python3', 'npm', 'node', 'systemctl') else words[0]}:*)"
    return tool


# ── one turn ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _transcript(c: dict, upto: int) -> str:
    rows = []
    for t in c["turns"][max(0, upto - HISTORY):upto]:
        rows.append(f"Scott: {t.get('user', '')}")
        if t.get("text"):
            rows.append(f"Lab ({t.get('brain_name', '')}): {t['text'][:1500]}")
    return "\n".join(rows)


def _focus_key(c: dict) -> str:
    f = c.get("focus") or {}
    return f"{f.get('project')}|{f.get('area')}|{f.get('mode')}" if f.get("project") else ""


def _focus_text(c: dict, tier: str) -> str:
    """🎯 G6: the Focus Pack for this chat (from Hermes); "" when no focus or Hermes is away."""
    if not c.get("focus"):
        return ""
    try:
        from . import guided as GD
        return GD.focus_pack(c["focus"], tier)
    except Exception:                                          # noqa: BLE001 — focus helps, never blocks
        return ""


def set_focus(cid: str, focus: dict | None) -> dict:
    c = load(cid)
    if busy(c):
        raise ChatError("⏳ Wait for this message to finish first.")
    c["focus"] = focus or None
    return save(c)


def cc_prompt(c: dict, text: str) -> str:
    key = _focus_key(c)
    fresh = key and c.get("focus_sent") != key                 # 🎯 G6: Claude Code gets the pack once per focus
    pack = _focus_text(c, "licensed") if fresh else ""
    if pack:
        c["focus_sent"] = key
    if c.get("cc_session"):
        return (f"## 🎯 Focus changed\n{pack}\n\n## Scott now\n{text}") if pack else text
    first = not c["turns"][:-1]
    starter = improve.chat_starter(text if first else "")      # lean (2026-11-27): a one-line job cost $0.28 on the full one
    if pack:
        starter += "\n\n" + pack
    if c.get("context"):                                       # 🔄 consolidated / handed-off chat: already read
        starter += "\n\n## Where things stand (already read — build on it)\n" + c["context"][:12000]
    if first:
        return starter
    return starter + "\n\n## Conversation so far (another brain)\n" + _transcript(c, len(c["turns"]) - 1) + f"\n\n## Scott now\n{text}"


def cc_cmd(c: dict, prompt: str, claude: str, trees: dict | None = None) -> list[str]:
    trees = trees or {}
    cmd = [claude, "-p", prompt, "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
           "--allowedTools", ",".join(ALLOW + [a for a in c.get("allow_extra", []) if a]), "--append-system-prompt",
           RULES + trees_rule(trees)]
    from . import now                                    # noqa: PLC0415 — 🕒 M3: so it can Read an attached picture
    hermes = Path(trees["hermes"]) if trees.get("hermes") else (None if "ailab" in trees else Path.home() / "hermes")
    for d in (hermes, Path.home() / "hermes-forge", now.pics()):
        if d is None:
            continue
        if d.is_dir():
            cmd += ["--add-dir", str(d)]
    if c.get("cc_session"):
        cmd += ["--resume", c["cc_session"]]
    return cmd


def _scoped(cmd: list[str], unit: str) -> list[str]:
    """Own systemd scope: restarting ailab.service doesn't kill the chat's Claude (or the restart helper)."""
    sr = subprocess.run(["which", "systemd-run"], capture_output=True, text=True).stdout.strip()
    return [sr, "--user", "--scope", "--quiet", "--collect", f"--unit={unit}", "--", *cmd] if sr else cmd


def alive(pid: int) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def _pics_note(ids: list, cc: bool) -> str:
    """🕒 M3: pictures Scott attached to this message → what the model is told (Claude Code reads the file itself)."""
    from . import now                                    # noqa: PLC0415
    out = []
    for i in ids[:4]:
        r = now.get(str(i))
        if not r:
            continue
        p = now.pic_path(r)
        if cc and p:
            out.append(f"- picture: {p} (Read it — it is a screenshot Scott just took)")
        else:
            out.append(f"- picture: {r.get('text') or 'still being looked at — ask Scott what it shows if it matters'}")
    return ("\n\n📸 Scott attached:\n" + "\n".join(out)) if out else ""


def send(app, cid: str, text: str, shooter=None, launcher=subprocess.Popen, pics: list | None = None, akey: str = "",
         take=None) -> dict:
    from . import brains
    text = (text or "").strip()
    block, files = "", []
    if akey:                                                  # 📎 2026-11-28: docs/videos/pictures read on gandalf ($0)
        if take is None:
            from . import guided as GD
            take = GD.take_files
        try:
            block, files = take(akey)
        except ValueError as e:
            raise ChatError(str(e)) from None
        if not text and files:
            text = "📎 " + ", ".join(f.get("name", "file") for f in files)
    if not text and pics:
        text = "📸 (see the picture)"
    if not text:
        raise ChatError("Type or say something first.")
    if len(text) > MAX_MSG:
        raise ChatError(f"That's over {MAX_MSG} letters — send it in parts.")
    c = load(cid)
    refresh(app, c)
    if busy(c):
        raise ChatError("⏳ Still working on the last message — wait, or 🛑 Stop it.")
    b = c["brain"]
    n = len(c["turns"]) + 1
    t = {"n": n, "user": text, "at": time.time(), "brain_id": b["id"], "brain_name": b["name"], "engine": b["engine"],
         "state": "running", "pid": 0, "start_head": head(), "text": "", "tools": [], "todos": [], "cost": 0.0,
         "denials": [], "commits": [], "run": "", "error": "", "shots": {}, "page": c.get("page", "/"),
         "pics": [str(i)[:12] for i in (pics or [])][:4],
         "files": [f.get("name", "file") for f in files], "attach": block}
    c["turns"].append(t)
    if not c["title"]:
        c["title"] = text[:80]
    save(c)
    if SURVEY_ALL.match(text):                                 # 🌐 MASTER P2: the Lab runs the consolidation itself
        threading.Thread(target=_survey_turn, args=(cid, n), daemon=True).start()
        return c
    if LIFEBOT.match(text):                                    # 🔭 MASTER P6: "research bot: sleep" starts a standing researcher
        threading.Thread(target=_lifebot_turn, args=(cid, n, LIFEBOT.match(text).group(2)), daemon=True).start()
        return c
    if LOOP.match(text):                                       # 🔁 MASTER P5: one self-build loop round from the chat
        threading.Thread(target=_loop_turn, args=(cid, n), daemon=True).start()
        return c
    d = _dir(cid)
    shoot = shooter or _shoot
    if b["engine"] == "cc":
        claude = brains.claude_bin()
        if not claude:
            t.update(state="failed", error="Claude Code isn't installed where the Lab can find it.")
            return save(c)
        shoot(app, c, t, "before")
        out, err = d / f"turn-{n}.jsonl", d / f"turn-{n}.err"
        env = {**os.environ, "PATH": os.pathsep.join([str(Path.home() / ".npm-global/bin"), str(Path.home() / ".local/bin"),
                                                       "/usr/local/bin", "/usr/bin", "/bin"])}
        trees = chat_trees(app, c)                              # 🌳 M4: this chat's own worktrees (or {} = shared folders)
        cwd = trees.get("ailab") or str(improve.repo())
        if c.get("cc_session") and c.get("cc_cwd", str(improve.repo())) != cwd:
            c["cc_session"] = ""                                # Claude Code sessions belong to a folder — start fresh, with the transcript
        c["cc_cwd"] = cwd
        t["trees"] = {k: v for k, v in trees.items() if k in ("ailab", "hermes")}
        if trees.get("errors"):
            t["tree_note"] = "🌳 own worktree not ready — shared folder this turn: " + "; ".join(trees["errors"])[:400]
        prompt = cc_prompt(c, text) + _pics_note(t["pics"], True) + (("\n\n" + block) if block else "")
        save(c)                                                 # keeps focus_sent
        with open(out, "w") as fo, open(err, "w") as fe:
            p = launcher(_scoped(cc_cmd(c, prompt, claude, trees), f"ailab-chat-{cid}-{n}"),
                         cwd=cwd,
                         stdout=fo, stderr=fe, stdin=subprocess.DEVNULL, env=env, start_new_session=True)
        t["pid"] = p.pid
        save(c)
        threading.Thread(target=_wait_cc, args=(app, cid, n, p), daemon=True).start()
    else:
        threading.Thread(target=_lab_turn, args=(app, cid, n, shoot), daemon=True).start()
    return c


LIFEBOT = re.compile(r"^\s*(🔭\s*)?research bot\s*[:\-–]\s*(.{3,200})$", re.I | re.S)


def _lifebot_turn(cid: str, n: int, topic: str, call=None) -> None:
    """🔭 one standing research bot on Hermes (forge/lifebots) — no model here; the bot drafts its questions locally."""
    if call is None:
        from . import guided as GD
        call = GD.call
    text, err = "", ""
    topic = " ".join(topic.split())
    name = topic.split(".")[0][:60]
    try:
        st, d = call("POST", "lifebot", body={"op": "create", "name": name, "brief": topic})
        if st != 200 or not d.get("ok"):
            raise ChatError(d.get("error") or f"Hermes answered {st}")
        text = (f"🔭 **{name}** is researching now — standing, re-checked every night, inside the R&D $1/day cap.\n\n"
                + "\n".join(f"{i + 1}. {q}" for i, q in enumerate(d.get("questions") or []))
                + f"\n\nReport: Hermes ▸ 🔬 Study ▸ 🔭 Research bots (/research?bot={d.get('bot')}). It adds 🆕 questions as it learns.")
    except Exception as e:                                     # noqa: BLE001
        err = f"🔭 Research bot: {e}"
    c = load(cid)
    for t in c["turns"]:
        if t["n"] == n:
            t.update(state="failed" if err else "done", text=text, error=err, ended=time.time())
    save(c)


LOOP = re.compile(r"^\s*(🔁\s*)?(run (a |the )?)?(loop|self[- ]build)( round| loop)?\s*[.!]?\s*$", re.I)


def _loop_turn(cid: str, n: int, call=None) -> None:
    """🔁 one round (spine → teach scan → routed Survey plan). Taps (▶ Begin building, ✅ teach, 🧩 merge) live on
    Hermes ▸ 🔁 Self-build loop; the chat only reports."""
    if call is None:
        from . import guided as GD
        call = GD.call
    text, err = "", ""
    try:
        st, d = call("POST", "loop", body={"op": "round"})
        if st != 200 or not d.get("ok"):
            raise ChatError(d.get("error") or f"Hermes answered {st}")
        st, s = call("POST", "loop", body={"op": "summary"})
        text = (d.get("text") or "🔁 Round done.") + ("\n\n" + s["line"] if st == 200 and s.get("ok") else "") + \
            "\n\nTaps (▶ Begin building · ✅ make reusable · 🧩 merge): Hermes ▸ 🔁 Self-build loop."
    except Exception as e:                                     # noqa: BLE001
        err = f"🔁 Loop: {e}"
    c = load(cid)
    for t in c["turns"]:
        if t["n"] == n:
            t.update(state="failed" if err else "done", text=text, error=err, ended=time.time())
    save(c)


SURVEY_ALL = re.compile(r"^\s*(🌐\s*)?(survey|consolidate) (everything|all( projects)?)\b", re.I)


def survey_text(out: dict) -> str:
    """🌐 everything-survey → the chat reply (markdown). ▶ Begin building lives on the Guided 🗺 screen."""
    c, ch = out.get("counts") or {}, out.get("changes") or {}
    L = [f"🌐 **Survey of everything** ({out.get('at', '')}, last {out.get('days', 7)} days)",
         f"🐛 {c.get('fix', 0)} · 🔧 {c.get('in_progress', 0)} · 📝 {c.get('left', 0)} · ✋ {c.get('decide', 0)} waiting on you"]
    if ch and not ch.get("first"):
        L.append(f"🔁 Since {ch.get('since')}: 🆕 {len(ch.get('new', []))} · ➡ {len(ch.get('moved', []))} · ✔ {len(ch.get('gone', []))}")
    for p in out.get("projects", []):
        pc = p.get("counts") or {}
        mods = [m["name"] for m in p.get("modules", []) if any((m.get("counts") or {}).values())][:6]
        if mods:
            L.append(f"- **{p['label']}** (🐛{pc.get('fix', 0)} 🔧{pc.get('in_progress', 0)} 📝{pc.get('left', 0)}): " + ", ".join(mods))
    if out.get("waiting"):
        L += ["", "**✋ Waiting on you**"] + [f"- {w['project'] or '?'} › {w['module']}: {w['text'][:140]}" for w in out["waiting"][:6]]
    L += ["", "**➡️ Build plan**"] + [f"{s['n']}. {s['text'][:140]} — {s['project']} › {s['module_name']}"
                                      for s in out.get("plan", [])[:10]]
    L += ["", "▶ Begin building on a step: Guided → 🗺 → 🌐 Survey everything (opens the build prompt → 🔍 review → 🚀 flow)."]
    return "\n".join(L)


def _survey_turn(cid: str, n: int, call=None, wait_s: float = 30.0) -> None:
    if call is None:
        from . import guided as GD
        call = GD.call
    text, err = "", ""
    try:
        st, d = call("POST", "survey", body={"everything": True})
        if st != 200 or not d.get("ok"):
            raise ChatError(d.get("error") or f"Hermes answered {st}")
        end = time.time() + wait_s
        while time.time() < end:
            st, j = call("GET", "survey/status", query={"job": d["job"]})
            if j.get("state") == "done":
                text = survey_text(j.get("out") or {})
                break
            if j.get("state") == "error" or st != 200:
                raise ChatError(j.get("error") or "the survey failed")
            time.sleep(0.5)
        else:
            raise ChatError("the survey is still running — ask again in a minute")
    except Exception as e:                                     # noqa: BLE001
        err = f"🌐 Survey: {e}"
    c = load(cid)
    for t in c["turns"]:
        if t["n"] == n:
            t.update(state="failed" if err else "done", text=text, error=err, ended=time.time(), survey=not err)
    save(c)


def _wait_cc(app, cid: str, n: int, p) -> None:
    try:
        p.wait()
    except Exception:                                          # noqa: BLE001
        pass
    try:
        c = load(cid)
        finish(app, c, n)
    except Exception:                                          # noqa: BLE001 — refresh() picks it up later
        pass


LOOK_ROUNDS = 2
LAB_LOOK = ("\n\nNeed to see something on the machine? Put READ-ONLY commands (ls, cat, head, grep, find, stat, git status / "
            "log / diff / show / config --get, systemctl status) in ONE ```bash block, one per line, and stop there — the Lab "
            "runs read-only commands itself at once and hands you the output in this same turn.")


def _autolook():
    """🔎 forge/chat/autolook.py from ~/hermes (one whitelist for every chat) — None when Hermes isn't on this machine."""
    try:
        import sys                                             # noqa: PLC0415
        hp = str(Path.home() / "hermes")
        if hp not in sys.path:
            sys.path.insert(0, hp)
        from forge.chat import autolook as AL                  # noqa: PLC0415, N814
        return AL
    except Exception:                                          # noqa: BLE001 — without it the chips simply stay chips
        return None


def _lab_turn(app, cid: str, n: int, shoot) -> None:
    c = load(cid)
    t = c["turns"][n - 1]
    b = c["brain"]
    try:
        shoot(app, c, t, "before")
        sys_msg = RULES + "\n\nYou can't edit files yourself. Talk it through; when Scott agrees on a plan, tell him to tap " \
                          "🔨 Build — a Lab agent run then makes the change and it waits for his ✅ in Review." + \
                  LAB_LOOK + "\n\n" + improve.starter("", "chat")
        prov0 = getattr(app.lab, "providers", {}).get(b.get("provider"))
        fp = _focus_text(c, "underground" if getattr(prov0, "local", False) else "indie")   # 🎯 G6
        if fp:
            sys_msg += "\n\n" + fp
        if c.get("context"):                                   # 🔄 consolidated chat: the merged state, already read
            sys_msg += "\n\n## Where things stand (already read — build on it)\n" + c["context"][:12000]
        if (app.cfg.get("flags") or {}).get("memory"):         # 🧠 Mind M1 (2026-11-27): Lab chat knows Scott too
            try:
                prov = getattr(app.lab, "providers", {}).get(b.get("provider"))
                mc = mind.context("lab-chat", t["user"], improve.PROJECT_NAME, mind.audience(bool(getattr(prov, "local", False))),
                                  budget_chars=3000)
                if mc["text"]:
                    sys_msg += "\n\n" + mc["text"]
                    c["turns"][n - 1]["memory_used"] = mc["used"]
            except Exception:                                  # noqa: BLE001 — memory never blocks a chat
                pass
        msgs = [{"role": "system", "content": sys_msg}]
        for old in c["turns"][max(0, n - 1 - HISTORY):n - 1]:
            msgs.append({"role": "user", "content": old["user"]})
            if old.get("text"):
                msgs.append({"role": "assistant", "content": old["text"]})
        msgs.append({"role": "user", "content": t["user"] + _pics_note(t.get("pics") or [], False)
                     + (("\n\n" + t["attach"]) if t.get("attach") else "")})
        r = app.lab.chat({"id": "improve", "name": improve.PROJECT_NAME}, b["provider"], b["model"], msgs, 2048,
                         task="lab:improve-chat")
        cost, looks, AL = float(r.usd or 0), [], _autolook()
        for _ in range(LOOK_ROUNDS):                           # 🔎 2026-11-30: read-only checks run here, the brain goes on
            cmds = AL.pick(r.text or "") if AL else []
            if not cmds:
                break
            try:
                recs = AL.run_all(cmds, str(improve.repo()))
                more = msgs + [{"role": "assistant", "content": r.text}, {"role": "user", "content": AL.as_text(recs)}]
                r2 = app.lab.chat({"id": "improve", "name": improve.PROJECT_NAME}, b["provider"], b["model"], more, 2048,
                                  task="lab:improve-chat")
            except Exception:                                  # noqa: BLE001 — a failed look keeps the first answer (its ▶ chips)
                break
            looks += [{"cmd": x["cmd"], "rc": x["rc"], "out": (x.get("out") or "")[-2000:]} for x in recs]
            msgs, r = more, r2
            cost += float(r.usd or 0)
        c = load(cid)
        c["turns"][n - 1].update(text=r.text, cost=round(cost, 5), state="done", looks=looks)
    except Exception as e:                                     # noqa: BLE001 — the turn shows the problem
        c = load(cid)
        c["turns"][n - 1].update(state="failed", error=f"{type(e).__name__}: {e}"[:400])
    save(c)


CONSOL_SYS = """You are untangling several of Scott's Lab chats on ONE project into a single source of truth.
He has overlapping, half-finished and out-of-order work across chats — some hit errors, some were rebuilt elsewhere.
From the chat digests given (id, time, what he asked, commits, continue lines, errors), produce Markdown:

# WHERE THINGS STAND — <project>
## What this is (2-3 lines)
## Timeline (oldest to newest; one line each: date — what happened — which chat)
## Decisions that stick (only what Scott actually chose; drop superseded ones, note what replaced them)
## Phases (numbered; DONE / IN PROGRESS / NOT STARTED — fold duplicates together)
## Open problems (unresolved errors or dead-ends, which chat)
## ➡️ Next step (the ONE thing to do next, concrete)

Rules: never invent decisions, commits or files. If two chats disagree, keep the newer and say so. Compact. Mark unsure "(check)"."""


def _chat_digest(c: dict) -> str:
    """🔄 A compact digest of one Lab chat: Scott's asks, commits, continue lines, failures."""
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(c.get("created", 0)))
    lines = [f"### chat {c['id']} ({when}) {c.get('title', '')}".rstrip()]
    if c.get("context"):
        lines.append("[was seeded from] " + c["context"][:300].replace("\n", " "))
    for t in c.get("turns", []):
        if t.get("user"):
            lines.append(f"Scott: {t['user'][:400]}")
        for cm in (t.get("commits") or [])[:6]:
            lines.append(f"[commit] {cm.get('hash', '')[:8]} {cm.get('subject', '')[:120]}")
        cl = improve.continue_line(t.get("text", ""))
        if cl:
            lines.append(f"[continue] {cl[:160]}")
        if t.get("state") == "failed" or t.get("error"):
            lines.append(f"[problem] {(t.get('error') or 'failed')[:200]}")
        elif t.get("text"):
            lines.append(f"Lab: {t['text'][:300]}")
    return "\n".join(lines[:60])


def _merge_brain(app, brain: dict) -> dict:
    """The model that does the merge: the chat's own Lab brain, else the first picked Lab brain (Claude Code can't be called inline)."""
    if brain.get("engine") == "lab":
        return brain
    from . import brains as BR
    for row in BR.catalog(app.lab)["slots"].values():
        for slot in row.values():
            if slot["pick"] and slot["pick"].get("engine") == "lab":
                return slot["pick"]
    raise ChatError("No Lab model is available to do the merge — pick one in 🧠 Brains.")


def consolidate(app, project: str, brain: dict, page: str = "/") -> dict:
    """🔄 Read every Lab chat on a project (oldest→newest), merge them, open ONE fresh chat seeded with the result."""
    project = (project or "").strip()
    if not project:
        raise ChatError("🔄 Set a project focus first — Consolidate needs to know which project to gather.")
    chats = []
    for f in root().glob("*/chat.json"):
        try:
            c = json.loads(f.read_text())
        except ValueError:
            continue
        if (c.get("focus") or {}).get("project") == project and (c.get("turns") or c.get("context")):
            chats.append(c)
    if not chats:
        raise ChatError(f"🔄 No Lab chats on {project} to consolidate.")
    chats.sort(key=lambda c: c.get("created", 0))
    mb = _merge_brain(app, brain)
    digests = "\n\n".join(_chat_digest(c) for c in chats)[-28000:]
    msgs = [{"role": "system", "content": CONSOL_SYS.replace("<project>", project) + f"\nToday is {time.strftime('%Y-%m-%d')}."},
            {"role": "user", "content": f"{len(chats)} chats on {project}:\n\n{digests}"}]
    r = app.lab.chat({"id": "improve", "name": improve.PROJECT_NAME}, mb["provider"], mb["model"], msgs, 3000,
                     task="lab:improve-consolidate")
    md = (r.text or "").strip()
    if not md:
        raise ChatError(f"🔄 {mb.get('name', mb.get('model'))} sent back nothing — try again or switch brain.")
    nc = new(brain, page)
    nxt = re.search(r"➡️\s*Next step\s*\n+(.+)", md)
    nc.update(title=f"🔄 {project} — where things stand", focus=chats[-1].get("focus"), context=md,
              context_note=f"🔄 Consolidated from {len(chats)} chats on {project} — already read",
              continue_phrase=(nxt.group(1).strip()[:200] if nxt else f"continue {project}"),
              consolidated_from=[c["id"] for c in chats], cost0=round(float(r.usd or 0), 5))
    return save(nc)


def continue_from(cid: str, n: int) -> dict:
    """➡️ 2026-11-28: a turn that ended with a continue line → a fresh chat with that turn as pre-read context."""
    c = load(cid)
    t = next((x for x in c["turns"] if x.get("n") == n), None)
    if not t or not t.get("text"):
        raise ChatError("Nothing to continue from on that message.")
    if t.get("state") == "running":
        raise ChatError("⏳ Wait for this message to finish first.")
    phrase = improve.continue_line(t["text"]) or ""
    nc = new(c["brain"], c.get("page") or "/")
    nc.update(title=("➡️ " + phrase)[:80] if phrase else "➡️ continued", focus=c.get("focus"),
              context=f"Scott asked: {t.get('user', '')[:1500]}\n\nThe last chat ended with:\n{t['text'][:10000]}",
              context_note=f"📝 Handoff from chat {cid} — already read", continue_phrase=phrase, continued_from=cid)
    return save(nc)


_finish_lock = threading.Lock()


def finish(app, c: dict, n: int, shooter=None) -> dict:
    with _finish_lock:
        c = load(c["id"])
        if c["turns"][n - 1]["state"] != "running":
            return c
        t = c["turns"][n - 1]
        if (t.get("trees") or {}).get("ailab") and "merge_notes" not in t:   # 🌳 M4: merge first, so the commits are found
            try:
                t["merge_notes"] = merge_trees(c, t["trees"])
            except Exception as e:                             # noqa: BLE001
                t["merge_notes"] = [f"⚠ merge skipped: {str(e)[:200]}"]
            save(c)
        return _finish(app, c, n, shooter)


def _finish(app, c: dict, n: int, shooter=None) -> dict:
    t = c["turns"][n - 1]
    d = _dir(c["id"])
    raw = (d / f"turn-{n}.jsonl").read_text(errors="replace") if (d / f"turn-{n}.jsonl").exists() else ""
    s = parse_stream(raw)
    err = (d / f"turn-{n}.err").read_text(errors="replace")[-600:] if (d / f"turn-{n}.err").exists() else ""
    if s["session"]:
        c["cc_session"] = s["session"]
    t.update(text=s["text"], tools=s["tools"][-60:], todos=s["todos"], cost=s["cost"], denials=s["denials"],
             state="stopped" if t.get("stopping") else ("failed" if (s["error"] or not s["done"]) else "done"),
             error=s["error"] or ("" if s["done"] else (err.strip() or "It stopped without an answer.")))
    t["commits"] = own_commits(t.get("start_head", ""), raw, s["text"])
    t["end_head"] = head()
    save(c)
    if t["commits"]:                                         # 📸 after only when something changed
        (shooter or _shoot)(app, c, t, "after")
    return save(c)


COMMIT_RX = re.compile(r"\[[\w./-]+(?: \(root-commit\))? ([0-9a-f]{7,40})\]")


HASH_RX = re.compile(r"(?<![0-9a-f])([0-9a-f]{7,40})(?![0-9a-f])")


def own_commits(start: str, raw: str, said: str = "") -> list[dict]:
    """Commits made by THIS turn — `git commit` prints "[branch abc1234] …" into the stream. Other sessions' commits
    in the same minutes are never listed (↩ Undo must not revert someone else's work).
    said = Claude's own reply: `git commit -q` prints nothing, so a new commit whose hash Claude names counts too
    (2026-11-27 quick-job test: 71477c7 was made with -q and ↩ Undo didn't see it). Tool output (git log) never counts."""
    mine = set(COMMIT_RX.findall(raw or "")) | set(HASH_RX.findall(said or ""))
    return [x for x in commits_since(start) if any(x["hash"].startswith(m[:7]) or m.startswith(x["hash"]) for m in mine)]


def commits_since(start: str) -> list[dict]:
    if not start:
        return []
    try:
        rows = _git("log", "--format=%h\x1f%s", f"{start}..HEAD").stdout.splitlines()
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [{"hash": h, "subject": s[:140]} for h, s in (r.split("\x1f", 1) for r in rows if "\x1f" in r)]


def refresh(app, c: dict) -> dict:
    """Live view of a running Claude turn (reads its stream file); finishes a turn whose process is gone."""
    if not busy(c):
        return c
    t = c["turns"][-1]
    if t["engine"] != "cc":
        return c
    if t.get("pid") and not alive(t["pid"]):
        return finish(app, c, t["n"])
    f = _dir(c["id"]) / f"turn-{t['n']}.jsonl"
    raw = f.read_text(errors="replace") if f.exists() else ""
    if raw:
        s = parse_stream(raw)
        t.update(text=s["text"], tools=s["tools"][-60:], todos=s["todos"])
        if s["session"] and not c.get("cc_session"):
            c["cc_session"] = s["session"]
    t["commits"] = own_commits(t.get("start_head", ""), raw)
    return c


def stop(cid: str) -> dict:
    c = load(cid)
    if not busy(c):
        return c
    t = c["turns"][-1]
    t["stopping"] = True
    if t.get("pid"):
        try:
            os.killpg(int(t["pid"]), signal.SIGTERM)
        except (OSError, ValueError):
            try:
                os.kill(int(t["pid"]), signal.SIGTERM)
            except (OSError, ValueError):
                pass
    if t["engine"] != "cc":
        t["state"] = "stopped"
    return save(c)


PAUSE_WARN_S = 300          # UNVERIFIED how long Claude's connection survives a SIGSTOP — warn after 5 min


def pause(app, cid: str) -> dict:
    """⏸ (Scott 2026-11-27): Claude Code is frozen where it is (SIGSTOP to its process group); a 🔨 Build run holds
    before its next step. ▶ resume() carries on. A Lab-model chat turn is one model call — nothing to pause."""
    c = load(cid)
    if not busy(c) and not _build_run(app, c):
        raise ChatError("Nothing is working right now.")
    t = c["turns"][-1]
    run = _build_run(app, c)
    if run:
        run.pause()
    elif t.get("pid"):
        _signal(t["pid"], signal.SIGSTOP)
    else:
        raise ChatError("That reply is one quick model call — it can't pause; 🛑 stops it.")
    t["paused_at"] = time.time()
    return save(c)


def resume(app, cid: str) -> dict:
    c = load(cid)
    t = c["turns"][-1] if c["turns"] else {}
    if not t.get("paused_at"):
        raise ChatError("It isn't paused.")
    run = _build_run(app, c)
    if run:
        run.resume_hold()
    if t.get("pid"):
        _signal(t["pid"], signal.SIGCONT)
    t.pop("paused_at", None)
    return save(c)


def _signal(pid, sig) -> None:
    try:
        os.killpg(int(pid), sig)
    except (OSError, ValueError):
        try:
            os.kill(int(pid), sig)
        except (OSError, ValueError):
            pass


def _build_run(app, c: dict):
    """The 🔨 Build run of the last turn, while it is still working."""
    t = c["turns"][-1] if c.get("turns") else {}
    if not t.get("run") or app is None:
        return None
    try:
        r = app.agents.get(t["run"])
    except Exception:                                          # noqa: BLE001
        return None
    return r if r.state == "running" else None


_FENCE = re.compile(r"```.*?```", re.S)
_TABLE = re.compile(r"^\s*\|.*\|\s*$", re.M)


SAY_ICON = {"🔊": "read-aloud", "📞": "calls", "⏸": "pause", "▶": "resume", "🛑": "stop", "🔨": "build", "📸": "pictures",
            "✅": "review", "↩": "undo", "🔄": "restart", "🏁": "wrap-up", "📓": "the Craft Book", "🧪": "test"}


def spoken(text: str, limit: int = 700) -> str:
    """What to SAY of a reply (🔊 playback + 📞 Iris calls): no code, paths shortened, the choices read as options."""
    t = _FENCE.sub(" (code on screen) ", text or "")
    t = _TABLE.sub("", t)
    t = re.sub(r"`([^`]{0,40})`", r"\1", t)
    t = re.sub(r"`[^`]*`", "", t)
    t = re.sub(r"https?://\S+", "a link", t)
    t = re.sub(r"(?:~|/)?(?:[\w.-]+/){2,}([\w.-]+)", r"\1", t)        # long paths → file name
    t = re.sub(r"[*#>]+|(?<![A-Za-z0-9])_+|_+(?![A-Za-z0-9])", "", t)    # keep chat_starter's underscore (live 05:06)
    t = re.sub(r"(?<=\w )(" + "|".join(map(re.escape, SAY_ICON)) + r")\ufe0f?", lambda m: SAY_ICON[m.group(1)], t)  # "for 🔊 and 📞"
    t = re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]", "", t)   # other icons aren't read out
    t = re.sub(r"^\s*(\d)[.)]\s+", r"Option \1: ", t, flags=re.M)
    t = re.sub(r"^\s*[-•]\s+", "", t, flags=re.M)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t).strip()
    if len(t) > limit:                                          # keep the end too: that's where the choices are
        tail = t[t.rfind("Option 1:"):] if "Option 1:" in t else ""
        head = t[:max(200, limit - len(tail) - 40)].rsplit(" ", 1)[0]
        t = head + " … more on screen. " + tail if tail and len(tail) < limit else head + " … more on screen."
    return t


VOICE_PICK = re.compile(r"^\s*(?:option|number|pick|choose|go with)?\s*(?:#\s*)?(1|2|3|4|5|6|7|8|9|one|two|three|four|five|six|seven|eight|nine)\b[.!]?\s*$", re.I)
_WORDNUM = {w: str(i) for i, w in enumerate("one two three four five six seven eight nine".split(), 1)}


def voice_choice(said: str, text: str) -> str:
    """"one" / "option two" / "the star one" / "the recommended one" → the digit, when the last reply had choices."""
    s = (said or "").strip()
    m = VOICE_PICK.match(s)
    if m:
        d = m.group(1).lower()
        return _WORDNUM.get(d, d)
    if re.search(r"\b(?:star(?:red)?|recommended|your pick|the best one)\b", s, re.I):
        for line in (text or "").splitlines():
            mm = re.match(r"^\s*(\d)[.)]\s+.*(?:⭐|recommended)", line, re.I)
            if mm:
                return mm.group(1)
    return ""


def undo(cid: str, n: int) -> dict:
    """↩ Undo a turn: revert its commits, newest first. Refuses when later commits sit on top of them."""
    c = load(cid)
    t = c["turns"][int(n) - 1]
    hs = [x["hash"] for x in t.get("commits") or []]
    if not hs:
        raise ChatError("Nothing to undo — that message made no commits.")
    if t.get("undone"):
        raise ChatError("Already undone.")
    cur = commits_since(t["start_head"])
    newer = [x["hash"] for x in cur[:cur.index(next(x for x in cur if x["hash"] == hs[0]))]] if any(x["hash"] == hs[0] for x in cur) else None
    if newer is None:
        raise ChatError("Those commits aren't on this branch any more.")
    touched = set(_git("diff", "--name-only", f"{hs[-1]}^", hs[0]).stdout.split())
    if newer and touched & set(_git("diff", "--name-only", hs[0], "HEAD").stdout.split()):
        raise ChatError("Newer changes touch the same files — ask the chat to undo it instead.")
    r = _git("revert", "--no-edit", *hs)
    if r.returncode:
        _git("revert", "--abort")
        raise ChatError("Couldn't undo cleanly — files changed since. Ask the chat to undo it. " + (r.stderr or "")[-200:])
    t["undone"] = True
    t["undo_commits"] = commits_since(cur[0]["hash"]) if cur else []
    return save(c)


def allow(cid: str, pattern: str) -> dict:
    c = load(cid)
    if not re.fullmatch(r"[A-Za-z]+(\([^()\n]{1,80}\))?", pattern or ""):
        raise ChatError("That isn't a tool I can allow.")
    if pattern not in c["allow_extra"]:
        c["allow_extra"].append(pattern)
    return save(c)


def set_brain(cid: str, brain: dict) -> dict:
    c = load(cid)
    if busy(c):
        raise ChatError("⏳ Wait for this message to finish first.")
    c["brain"] = _brain_row(brain)
    return save(c)


def set_page(cid: str, page: str) -> dict:
    c = load(cid)
    if page not in PAGES:
        raise ChatError("Pick one of the Lab pages.")
    c["page"] = page
    return save(c)


def restart_lab(launcher=subprocess.Popen) -> str:
    sh = Path.home() / "hermes" / "scripts" / "safe_restart.sh"
    if not sh.exists():
        raise ChatError("safe_restart.sh is missing.")
    log = config.home() / "chat-restart.log"
    with open(log, "a") as lf:
        launcher(_scoped(["bash", str(sh), "ailab"], f"ailab-restart-{int(time.time())}"), stdout=lf, stderr=lf,
                 stdin=subprocess.DEVNULL, start_new_session=True)
    return "🔄 Restarting when nothing is running — this page comes back by itself."


# ── 📸 before | after ────────────────────────────────────────────────────────────────────────────────────────────────
def _shoot(app, c: dict, t: dict, side: str) -> None:
    if t.get("page", "/") not in PAGES or t.get("page") == "none":
        return                                                  # 🚫 no picture (the work isn't on a Lab page)
    try:
        from . import chatshots
        port = getattr(app, "bind_port", 0) or app.cfg.get("port", 8850)
        f = _dir(c["id"]) / "shots" / f"turn-{t['n']}-{side}.png"
        ok = chatshots.take(f"http://127.0.0.1:{port}{t.get('page', '/')}", f, app.cfg)
        if ok:
            t.setdefault("shots", {})[side] = f.name
    except Exception:                                          # noqa: BLE001 — a missing picture never stops a turn
        pass


def shot_file(cid: str, name: str) -> Path | None:
    if not re.fullmatch(r"turn-\d{1,4}-(before|after)\.png", name or ""):
        return None
    f = _dir(cid) / "shots" / name
    return f if f.is_file() else None


def view(app, c: dict) -> dict:
    c = refresh(app, c)
    rows = []
    for t in c["turns"]:
        rv = None
        if t.get("run"):
            try:
                rv = app.agents.get(t["run"]).view()
            except Exception:                                  # noqa: BLE001
                rv = None
        rows.append({**{k: v for k, v in t.items() if k not in ("pid", "attach")}, "continue": improve.continue_line(t.get("text", "")),
                     "spoken": spoken(t.get("text", "")) if t.get("state") != "running" and t.get("text") else "",
                     "paused_s": int(time.time() - t["paused_at"]) if t.get("paused_at") else 0,
                     "run_view": {k: rv.get(k) for k in ("state", "plan", "stage", "usd", "proved")} if rv else None})
    return {**c, "turns": rows, "busy": busy(c), "pause_warn_s": PAUSE_WARN_S}

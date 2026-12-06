"""Agent loop (flag `agent`): plan → write → run in the sandbox → read the output → repeat.

The model answers with ONE JSON action per step. Limits: step cap, a per-run $ cap (on top of the Lab's
daily cap), the ⏹ Stop button, and — connected mode — Hermes's STOP_SHIFTS kill switch, checked before
every step. Writes land only inside the project folder; any other write becomes an approval item for Scott.
Commands run under srt with no network, writing only inside the project folder.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path

from . import access, config, memory, picture, preview, repos, secretscan, store, creation
from . import stepup                                   # 🔼 12-02 step-up ladder
from . import content as artsplit, docrun, video as videomod   # 🎭 🎬 📝 art in every form (2026-11-24)
from . import batch as batchmod
from . import mind                        # 🧠 shared Mind M1 (2026-11-27)
from . import checkpoint                  # ⏪ save points (Lab upgrade U3.1)
from . import godot_lane                  # 🎮 game lane: the real Godot while building (Lab upgrade U4)
from . import codecheck                   # 🔍 plan file + second look (U3.2/U3.3)
from .mcp_client import HermesRefused
from .transport import HttpError
from .privacy import PrivacyRefused
from .spend import SpendBlocked

# Hermes tools the agent may call (connected mode). Studio jobs show up in the Hermes ⏳ Running list.
AGENT_TOOLS = ("jobs_list", "job_get", "job_wait", "addon_build", "print3d_submit", "capabilities_list",
               "recipes_search", "lessons_search",
               # 2026-11-22 goal tools: a fresh Mario-type level, and a Linux app through Linux App Studio
               "mario_level_spec", "mario_level_check", "mario_level_make",
               "linux_app_describe", "linux_app_change", "linux_app_get", "linux_app_build", "linux_app_package",
               # 2026-11-22 game work: pull Pidima's source into the project, change + test it here, send it back as a proposal
               "pidima_status", "pidima_source", "pidima_propose",
               # 2026-11-24 🖼 real pictures through Hermes (OpenRouter Image API)
               "image_make", "image_models")
AGENT_TOOLS += godot_lane.TOOLS           # 🎮 U4 (2026-12-01): godot_check/run/shot/play/api through Hermes
MAX_OUT = 4000
RUN_TIMEOUT_S = 60
RESTORE_WITHIN_S = 24 * 3600   # 2026-11-24 touch test: runs saved to disk come back after a Lab restart for a day
UNDO_SAVE_MAX = 2_000_000      # undo texts kept on disk per run (bigger ones lose ↩ Undo after a restart)
STUCK_AFTER_S = 600        # 2026-11-23 fix 5: no new step for this long = stuck (cfg "stuck_after_s")
# Hermes tool results that prove the work (fix 5). Anything else is not a check.
PROOF_TOOLS = {"mario_level_check": lambda r: r.get("playable") is True,
               "mario_level_make": lambda r: not r.get("error") and r.get("ok", True) is not False,
               "linux_app_build": lambda r: str(r.get("verdict")) == "pass",
               # 🎮 U4: the real engine said clean / ran clean / the play robot passed
               "godot_check": lambda r: r.get("ok") is True, "godot_run": lambda r: r.get("ok") is True,
               "godot_play": lambda r: r.get("ok") is True}
CHANGE_ACTIONS = ("write", "edit")
# 🛠 Lab upgrade U3.4 (2026-12-01): models that can, get the action as ONE forced tool call — the reply is always clean
# JSON (no prose around it, no broken quotes). The rules above still describe every action; the schema stays loose.
ACT_TOOL = {"name": "act", "description": "Your ONE next action, exactly as the rules describe (read, list, write, edit, run, "
            "ask, plan, repo, memory, hermes, done …). Put every field of the action in this object.",
            "input_schema": {"type": "object", "properties": {"action": {"type": "string"}}, "required": ["action"],
                             "additionalProperties": True}}
# a provider ("claude") or one model ("openrouter/<model id>"); cfg "native_tools" overrides. Add a model only after
# /api/agent/toolprobe says works:true for it. Probed 2026-12-01: these three ✅ (forced tool), Claude 5.5 ✅ (auto).
NATIVE_TOOLS = ("claude", "openrouter/deepseek/deepseek-v4.1-flash", "openrouter/minimax/minimax-m3.1-flash",
                "openrouter/z-ai/glm-5.3")
SYSTEM = """You are the AI Lab agent. You work on ONE small web project folder. Reply with exactly ONE JSON
object per turn and nothing else. Actions:
{"action":"list"}
{"action":"read","path":"index.html"}      (big file: add "start":LINE,"lines":N — e.g. around a line "find" gave you)
{"action":"write","path":"index.html","content":"<full file text>"}      (new or small files)
{"action":"edit","path":"game.js","find":"<exact text now in the file, found once>","replace":"<new text>"}   (big files: change one spot)
{"action":"run","cmd":"grep -c footer index.html"}      (sh, inside the folder, no network, 60 s)
{"action":"hermes","tool":"addon_build","args":{"template":"hello"}}   (connected mode only)
{"action":"ask","questions":[{"q":"Which look?","choices":["Classic","Neon","Wood"],"best":0,"why":"matches your other pages"}]}
      (1-3 questions, 2-4 short choices each. "best" = the number of the choice YOU recommend, "why" = a few plain words. Waits for Scott.)
{"action":"plan","steps":["Page layout","Game rules","Controls","Test it"]}   (3-7 short plain steps. Scott sees the list and presses Go. After Go, add "module":"1","2",... = the step you are on.
      Name each step by what Scott will SEE when it is done — "Start screen with a Play button", "Score shows at the top" —
      never file names, code words or "check the file". Testing is not a step: you always test.)
{"action":"done","summary":"what changed and how you checked it"}
Add "why" (one short line) to every action. Following a build prompt? Add "module":"M1" (the module you are on). Paths are relative to the project folder. Check your work with
"run" before "done". "done" is refused until a check you ran AFTER your last change exited 0.
Long files: a reply that is too long is CUT OFF and wasted. Put at most about 150 lines in one action — "write" the first
part ending with a marker comment line, then "edit" that marker into the next part.
The page runs in a locked-down preview: localStorage, sessionStorage and cookies THROW there. Wrap every use in try/catch
with a fallback, or the whole script dies. fetch()/XHR of the project's own files (content/*.md, *.json) is BLOCKED there too
— copy the text you need from content/ into the JS or HTML (word for word), never load it at run time. A robot opens the finished page and presses its start button — page errors fail it.
PHONE AND DESKTOP, always (Scott's rule): everything you build must work on a phone (390×844, touch, portrait) and a desktop
(mouse + keyboard, wide window). No sideways scrolling. A game shows its play area AND its controls on ONE phone screen with
no scrolling: size the board from the screen height (e.g. min(…vh, …vw)), put big touch buttons (≥48 px) under or beside it,
fold extras (next/hold/stats) into a slim row. Keyboard keys still work on desktop. The robot checks the phone size too.
Godot projects: in GDScript give types explicitly (var x: int = …) — `:=` fails when the type can't be inferred.
In connected mode test with the real engine (hermes godot_check / godot_run / godot_shot — see the Hermes tools); a
plain "run" here has no Godot. New Godot game: {"action":"starter","folder":"game"} gives a phone-first project to change."""
# 2026-11-24 (Tetris test run): Scott picks first — questions with choices + a recommended pick, then a plan he OKs.
ASK_FIRST = """
Scott chooses before you build. If the task builds something new, or leaves real choices open (look, rules, size, name):
FIRST "ask", THEN "plan", and only then write. Never ask what his memory below already answers — use it. A small exact
change (one spot, nothing to choose) needs neither."""
GATE_NUDGE = ("Scott wants to choose first. If this builds something new or leaves real choices open: \"ask\" (1-3 questions, "
              "choices, your recommended pick), then \"plan\". If it is a small exact change with nothing to choose, send this action again.")
CUT_TIP = ("Your reply was cut off because it was too long. Your next reply gets more room, but parts are still safer: "
           "write the first ~150 lines ending with a marker comment, then use \"edit\" to turn the marker into the next part.")
JSON_TIP = "Reply with ONE JSON object only — no words before or after it."
BAD_ROW_MAX = 3            # this many unreadable replies in a row = the model can't do the job; stop, don't burn money
SNAP_MAX = 20_000_000      # ↔ Before copy of the project page (bytes); bigger projects get no Before picture
SNAP_KEEP = 3
# Added to the system prompt in connected mode only (standalone has no Hermes tools).
HERMES_GUIDE = """
Hermes studio tools (use with {"action":"hermes","tool":...,"args":{...}}):
Mario-type level (for Pidima, Scott's own run-and-jump game): mario_level_spec {} -> rules, squares, example map.
mario_level_check {"rows":[13 strings]} -> playable + problems. mario_level_make {"name":"...","rows":[...]} -> adds the level to
the game after a test bot finishes it (or {"name","seed","length","difficulty"} to have Hermes make one). Design your own map,
check it, fix the problems it lists, then make it.
Linux app: linux_app_describe {"text":"what the app does","name":"..."} -> id. linux_app_change {"id","text":"add a button
called Save"} (plain words, one change per call). linux_app_build {"id"} -> verdict + problems (takes minutes).
linux_app_package {"id"} -> the .deb, only after verdict "pass". Installing is Scott's step, never yours.
Pidima game code: pidima_source {} copies engine.js, game.js, index.html, levels.js and bot.js into this project folder (you get
the file names back, not the text — read what you need). Change the files with "edit". Test with run "node --check game.js" and
run "node bot.js --js 10" (exit 0 = the test bot finished 10 fresh levels on your engine). When the tests pass:
pidima_propose {"files":["engine.js","game.js"],"note":"what changed"} sends those files from this folder to Scott as a proposal.
He applies it; you never do. pidima_status {} -> version, levels, proposals waiting.
Godot games (the real Godot 4.7.2 on gandalf, $0). The Lab sends the Godot folder for you; "folder" only if there are two:
godot_api {"class":"Input","member":"is_action_pressed"} -> the real signature, or did_you_mean. Look up any call you are
  not sure of BEFORE writing it — Godot 3 names (KinematicBody2D, yield, rand_range…) don't exist in 4.
godot_check {} -> every .gd parsed + imported: ok, bad[{script, errors}]. Run it after each change to a .gd / .tscn.
godot_run {"seconds":5} -> runs the game with no window: errors while it runs (file:line), crash/hang, last print() lines.
  Print what you need to see (print("score ", score)). The game gets --lab-run: skip a title screen when you see it.
godot_shot {"at":[1,4],"points":["Is the board fully on screen?","Are the buttons below the board?"]} -> real frames
  (phone 390x844 unless project.godot sets a size) saved to lab-shots/, plus a local vision model's yes/no answers.
godot_play {"seconds":15} -> Web export + a robot plays it in Chrome: verdict pass / weak / fail (takes a few minutes).
A Godot build is done when godot_check AND godot_run are ok after your last change; use godot_shot for anything you
changed on screen. The robot runs godot_play by itself at the end."""


# Added to the system prompt only when Scott has linked code folders (python3 -m ailab link <name> <folder>).
REPO_GUIDE = """
Real code folders (linked by Scott): {names}. You can read them and PROPOSE changes; you never write them.
{{"action":"repo","do":"find","repo":"NAME","pattern":"def complete_task","glob":"*.py"}}   -> paths + matching lines ("dir" narrows it)
{{"action":"repo","do":"list","repo":"NAME","dir":"forge/ailab"}}
{{"action":"repo","do":"pull","repo":"NAME","paths":["forge/ailab/card.py"]}}   -> copies into this project as repos/NAME/forge/ailab/card.py
{{"action":"repo","do":"propose","repo":"NAME","paths":["forge/ailab/card.py"],"note":"what changed and why","plain":{{"what":"what Scott will notice, in everyday words","where":"which screen / button / feature","risk":"look only | how it works | data"}}}}
Way of working: find the code, pull only the files you need, read them, change your copy with "edit" (one spot at a
time), check it with "run" (python3 -m py_compile repos/NAME/x.py, or node --check), then propose the files you
changed. Scott sees each with your "plain" words and Before | After pictures and applies it himself — he does not read
code, so "plain" is required: no code words, say what he will see or what will work differently. Keep changes small."""

# 📂 Folders Scott shared in ⚙️ Settings (2026-11-28). Added when any are shared.
SHARED_GUIDE = """
Folders Scott shared with you (same find / list / pull as above): {rows}.
👁 read = look and copy only — "propose" is refused there.
✏️ read + write = put your file at repos/NAME/<path> in this project, then
{{"action":"repo","do":"write","repo":"NAME","paths":["notes/plan.md"]}}   -> a NEW file is written straight in; a file that
already exists is held for Scott's ✅ like a proposal (add "plain").
{{"action":"repo","do":"delete","repo":"NAME","paths":["old.txt"],"plain":{{"what":"...","where":"...","risk":"data"}}}}   -> held for
Scott's ✅; the file goes to a trash folder for 30 days, never gone at once."""


def _shared_guide() -> str:
    rows = [f"{g['name']} ({'✏️ read + write' if access.mode_of(g['name']) == 'readwrite' else '👁 read'})" for g in access.grants()]
    return SHARED_GUIDE.format(rows=", ".join(rows)) if rows else ""


def _short(x, n):
    """Trim to n chars at a word break with … — never cut mid-word (2026-11-24 Argus touch test)."""
    t = " ".join(str(x).split())
    if len(t) <= n:
        return t
    cut = t[:n - 1].rsplit(" ", 1)[0] if " " in t[:n - 1] else t[:n - 1]
    return cut.rstrip(" ,;:-") + "…"


class Stopped(Exception):
    pass


def _approvals() -> Path:
    d = config.home() / "approvals"
    d.mkdir(parents=True, exist_ok=True)
    return d


def hold_for_approval(pid: str, run_id: str, path: str, content: str, note: str = "", plain: dict | None = None,
                      base: str | None = None, kind: str = "write_outside_project") -> dict:
    """A write outside the project folder: kept, not applied. Scott decides (📋 Review, M6).
    plain = {what, where, risk} in everyday words (2026-11-25); base = sha256 of the real file when it was proposed —
    apply refuses if the real file changed since (a whole-file write would undo someone else's edit)."""
    aid = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    (_approvals() / f"{aid}.txt").write_text(content)
    item = {"id": aid, "at": time.time(), "kind": kind, "project": pid, "run": run_id,
            "path": path[:300], "bytes": len(content.encode()), "state": "waiting", **({"note": note[:300]} if note else {}),
            **({"plain": {k: str(plain.get(k) or "")[:300] for k in ("what", "where", "risk")}} if plain else {}),
            **({"base": base} if base else {})}
    with open(_approvals() / "items.jsonl", "a") as fh:
        fh.write(json.dumps(item) + "\n")
    return item


def approvals(state: str | None = "waiting") -> list[dict]:
    """Latest record per item (M6: Apply / Reject append a new state line; nothing is rewritten)."""
    f = _approvals() / "items.jsonl"
    merged: dict[str, dict] = {}
    if f.exists():
        for line in f.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("id"):
                merged[r["id"]] = {**merged.get(r["id"], {}), **r}
    rows = [r for r in merged.values() if not state or r.get("state") == state]
    return rows[-200:]


def set_approval_state(aid: str, state: str, **extra) -> None:
    with open(_approvals() / "items.jsonl", "a") as fh:
        fh.write(json.dumps({"id": aid, "state": state, "decided_at": time.time(), **extra}) + "\n")
    if state == "applied":
        _prove_builder(aid)


def _prove_builder(aid: str) -> None:
    """2026-11-27: Scott ✅'d a change a model made → that model's 🔨 badge turns ✔ (brains proof "<provider>:<model>")."""
    try:
        item = next((r for r in approvals(None) if r.get("id") == aid), None)
        if not item or not item.get("run") or not item.get("project"):
            return
        meta = config.home() / "projects" / str(item["project"]) / "agent" / f"{item['run']}.meta.json"
        m = json.loads(meta.read_text())
        if m.get("provider") and m.get("model"):
            from . import brains                                    # noqa: PLC0415 — brains imports the Lab, not agent
            brains.prove(f"{m['provider']}:{m['model']}", True, f"✅ {Path(str(item.get('path') or '')).name} applied")
    except Exception:                                               # noqa: BLE001 — a badge never blocks an apply
        pass


def make_diff(name: str, before: str | None, after: str, cap: int = 12000) -> str:
    """Unified diff for the workbench's Changes list. before=None means a new file. Never sent to the model."""
    d = "\n".join(difflib.unified_diff((before or "").splitlines(), after.splitlines(),
                                       "/dev/null" if before is None else f"a/{name}", f"b/{name}", lineterm="", n=3))
    return d if len(d) <= cap else d[:cap] + "\n… (diff cut — open the file to see the rest)"


def parse_action(text: str) -> dict:
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    i = t.find("{")
    if i < 0:
        raise ValueError("no JSON object")
    obj, _ = json.JSONDecoder().raw_decode(t[i:])
    if not isinstance(obj, dict) or "action" not in obj:
        raise ValueError("JSON has no \"action\"")
    return obj


def run_in_sandbox(root: Path, cmd: str, timeout: int = RUN_TIMEOUT_S) -> dict:
    kind = preview.sandbox_kind()
    if kind == "missing":
        raise preview.PreviewError("The sandbox (srt) isn't installed, so nothing was run.", "no_sandbox", "🧱")
    scratch = Path(tempfile.mkdtemp(prefix="ailab-run-", dir="/tmp"))
    argv = ["sh", "-c", cmd]
    if kind == "srt":
        s = preview.srt_settings(root, scratch)
        s["filesystem"]["allowWrite"].append(str(root))         # the agent may build inside its folder
        s["filesystem"]["denyWrite"] = []
        cfg = scratch / "srt.json"
        cfg.write_text(json.dumps(s))
        argv = ["srt", "-s", str(cfg), *argv]
    try:
        r = subprocess.run(argv, cwd=root, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, start_new_session=True)
        out = (r.stdout + ("\n[stderr]\n" + r.stderr if r.stderr.strip() else ""))
        return {"exit": r.returncode, "output": out[-MAX_OUT:]}
    except subprocess.TimeoutExpired:
        return {"exit": None, "output": f"⏱ stopped after {timeout} s"}


READ_CHARS = 20000


def read_range(text: str, start=None, lines=None) -> dict:
    """read: whole file when it fits; otherwise a line range. A cut-off read always says so (2026-11-22: 49 Hermes
    web pages are over 20 KB — a silent cut made the agent edit blind)."""
    all_lines = text.splitlines(keepends=True)
    total = len(all_lines)
    try:
        s = max(1, int(start)) if start is not None else 1
        n = max(1, int(lines)) if lines is not None else total
    except (TypeError, ValueError):
        return {"error": "\"start\" and \"lines\" must be whole numbers."}
    if s > max(total, 1):
        return {"error": f"The file has {total} lines; start {s} is past the end."}
    chunk = "".join(all_lines[s - 1:s - 1 + n])
    cut = len(chunk) > READ_CHARS
    chunk = chunk[:READ_CHARS]
    shown = chunk.count("\n") + (0 if chunk.endswith("\n") or not chunk else 1)
    end = s + shown - 1
    out = {"text": chunk}
    if start is not None or lines is not None or cut:
        out.update(start=s, end=end, total_lines=total)
    if cut or end < total and (start is not None or lines is not None or cut):
        out["truncated"] = cut
        if cut:
            out["tip"] = (f"Only lines {s}–{end} of {total} fit. Use \"find\"/\"run\" grep -n to get a line number, "
                          "then read with \"start\" and \"lines\" (e.g. 150).")
    return out


class Run:
    def _picture_args(self, args: dict) -> dict:
        return _agent_picture_args(self, args)

    def __init__(self, lab, cfg: dict, project: dict, provider: str, model: str, task: str,
                 root: Path | None = None, log_dir: Path | None = None, cap_usd: float | None = None,
                 autosave_field: str = "agent-last", step_cap: int | None = None, ask_first: bool = False,
                 selftest=None, ctypes=None, batch=None, answers: dict | None = None):
        """root/log_dir/cap_usd: ⚖️ Compare (M8) runs one lane in its own copy of the project.
        answers: 🧾 U5.2 a recipe form's picks, keyed like makers.ask keys — those questions are never asked."""
        self.id = uuid.uuid4().hex[:10]
        if isinstance(answers, dict) and answers:
            self._kind_answers = {str(k)[:40]: str(v)[:500] for k, v in list(answers.items())[:8]}
        self.lab, self.cfg, self.project = lab, cfg, project
        self.provider, self.model, self.task = provider, model, task.strip()[:4000]
        # 🧩 creation types Scott picked (chips above the task box, 2026-11-24) — steer the agent, robot test and ship
        self.ctypes = [t["id"] for t in creation.pick(ctypes)]
        self.art_routed = False               # 🎨 an art idea with no chip → the uncensored art run (creation.art_route)
        if not self.ctypes and root is None:
            routed = creation.art_route(picture.picture_words(self.task), [])
            if routed:
                self.ctypes, self.art_routed = routed, True
        # 🖼 picture runs (2026-11-24): only the Image chip → ask style/shape → prompt → Hermes image_make → picture
        self.picture = creation.picture_mode(self.ctypes)
        self.pictures: list[dict] = []
        # 🎬 video runs + 📝 document runs (2026-11-24, Scott: "my art in video, document, game, and software forms")
        # 🎥 capture runs (Lab capture C2, 2026-11-25): screenshots + clips through Hermes capture tools
        self.capture = creation.capture_mode(self.ctypes)
        self.video = creation.video_mode(self.ctypes) and not self.capture
        self.docmode = creation.doc_mode(self.ctypes) and not self.video and not self.capture
        self.videos: list[dict] = []
        self.split: dict | None = None        # 🎭 art/code split result (content.py) for game/site/app runs
        # 🎛 Batch create (2026-11-24 Module 3): N pictures or docs, the dial sets how different each one is
        self.batch = batchmod.norm(batch, self.ctypes) if root is None else None
        if self.batch and isinstance(batch.get("earlier"), list):
            self.batch["earlier"] = [x for x in batch["earlier"] if isinstance(x, dict)][:96]
        self.docs: list[dict] = []
        self.stage: dict | None = None        # 📣 what is happening right now, in plain words (shown big on screen)
        self.started = time.time()
        self.root = (root or preview.ensure_site(project["id"])).resolve()
        self.step_cap = int(step_cap or cfg.get("agent_step_cap", 12))
        self.cap_usd = float(cfg.get("agent_cap_usd", 0.50) if cap_usd is None else cap_usd)
        self.usd, self.steps, self.state, self.why = 0.0, [], "running", ""
        self.tokens_in = self.tokens_out = 0
        self.autosave_field = autosave_field
        self.is_lane = root is not None        # ⚖️ Compare lanes work on copies: they may read linked code, never propose
        self.undo: dict[int, tuple] = {}       # step n -> (path, text before | None, text after); memory only
        self._change = None
        self.stop_flag = threading.Event()
        self.log = (log_dir or config.home() / "projects" / project["id"] / "agent") / f"{self.id}.jsonl"
        self.log.parent.mkdir(parents=True, exist_ok=True)
        # M6: 📋 Review lists the models used from these
        self.log.with_suffix(".meta.json").write_text(json.dumps({"provider": provider, "model": model, "at": time.time(), "ctypes": self.ctypes}))
        self.connected = cfg.get("mode") == "connected"
        # fix 5 (2026-11-23): "done" needs proof — a passing check after the last change
        self.changed = 0                      # step number of the last write/edit (0 = none yet)
        self.proved = 0                       # step number of the last passing check
        self.refused_done = 0
        self.stuck_after = float(cfg.get("stuck_after_s", STUCK_AFTER_S))
        self.last_progress = time.time()
        self.memory_used: list[str] = []      # 🧠 M2: memory subjects given to the model (shown as "used: …")
        self.memory_saved: list[str] = []     # 🧠 M2: things Scott stated in the task, saved to memory
        # M5 (2026-11-24): plain progress list from the prompt's "## Module N" headings + on-screen questions
        heads = list(re.finditer(r"^##\s*Module\s+([0-9A-Za-z]+)[ \t]*[—:–.-]*[ \t]*(.*)$", self.task, re.M))[:12]
        if self.picture or self.batch or self.video or self.docmode or self.capture:   # 2026-11-24 live: a 🖼 run from a build prompt showed "▶ Go on to 1 · Build it"
            heads = []                        # — a picture run makes one picture; it has no modules or gates
        self.plan = [m.group(1) for m in heads]
        self.prompt_plan = bool(heads)        # modules came from a build prompt (not the agent's own plan)
        self.plan_text: dict[str, str] = {    # 2026-11-24: each module's heading + body (for the empty-module guard)
            m.group(1): self.task[m.start(): heads[i + 1].start() if i + 1 < len(heads) else len(self.task)][:3000]
            for i, m in enumerate(heads)}
        self.empty_tries = 0
        self.empty_module = ""                # set when a make-module ended with nothing made (⚠️, no ▶ Go on)
        self.module_now = ""
        self.question: dict | None = None
        self._answer = None
        self._answered = threading.Event()
        # 2026-11-24 workflow build (Tetris test run): no dead ends, questions first, plan gate, before/after, robot play-test
        self.ask_first = bool(ask_first) and not self.is_lane
        self.plan_names: dict[str, str] = {m.group(1): f"{m.group(1)} · {m.group(2).strip()[:60]}"
                                           for m in heads if m.group(2).strip()}   # number -> plain name
        self.asked = False
        self.plan_ok = bool(self.plan)        # a build prompt's modules are already the plan
        self.gate_nudged = False
        self.bad = self.bad_row = 0           # unreadable replies: never count against the step limit
        self.long_next = False                # a reply was cut off → the next one may be long (Hermes job)
        self.long_used = 0
        self.cap_kind = ""                    # "steps" → ▶ Continue is possible
        self.msgs: list[dict] | None = None   # kept so ▶ Continue picks up where the run stopped
        self.selftest = None if self.is_lane else selftest
        self.robot: dict | None = None
        self.robot_tries = 0
        self.proof_kind = ""                  # "tool" = a Hermes studio test proved it (e.g. Linux build pass)
        self.before = "" if self.is_lane else self._snapshot()
        self.save_start = ""                 # ⏪ U3.1: the save point taken when the run first starts working
        self.review: dict | None = None      # 🔍 U3.3: the second look at a finished build
        self.native_off = False              # 🛠 U3.4: Hermes/provider refused the tool once → plain JSON for this run
        self.native_used = 0                 # replies that came back as a real tool call
        # 2026-11-24 touch test finding 4: a Lab restart dropped the run ("No such run" on ▶ Go) → saved to disk as it goes
        self.pending_action: dict | None = None   # the action being carried out right now (replayed after a restart)
        self._replay: dict | None = None
        self.restored = False
        self.live = False                         # a loop thread is working on this run in this Lab process
        self.shutting_down = False

    # ---- public view ----
    def _step_up_to(self) -> str:
        """🔼 the model a 'Try a smarter model' tap would switch to ('' = none higher on the ladder)."""
        try:
            return stepup.next_model(self.provider, self.model)
        except Exception:  # noqa: BLE001
            return ""

    def view(self) -> dict:
        return {"id": self.id, "state": self.state, "why": self.why, "task": self.task, "steps": self.steps,
                "step_cap": self.step_cap, "usd": round(self.usd, 6), "cap_usd": self.cap_usd,
                "tokens_in": self.tokens_in, "tokens_out": self.tokens_out,
                "project": self.project["id"], "provider": self.provider, "model": self.model,
                "climbs": getattr(self, "climb_log", None) or [], "step_up_to": self._step_up_to(),
                "proved": self.proof_ok(), "changed": bool(self.changed), **self.stuck_info(), "art": art_run(self),
                "memory_used": self.memory_used, "memory_saved": self.memory_saved,
                "plan": self.plan_view(), "question": self.question,
                "real_steps": len(self.steps) - self.bad, "long_replies": self.long_used, "bad": self.bad, "robot": self.robot, "before": bool(self.before),
                "can_continue": self.state == "capped" and self.cap_kind == "steps" and self.msgs is not None,
                "can_resume": self.state == "interrupted" and self.msgs is not None, "restored": self.restored,
                **self.type_view(), "picture": getattr(self, "picture", False), "pictures": getattr(self, "pictures", []),
                "videos": getattr(self, "videos", []), "split": getattr(self, "split", None),
                "video": getattr(self, "video", False), "docmode": getattr(self, "docmode", False),
                "stage": self.stage_view(), "elapsed_s": int(time.time() - getattr(self, "started", time.time())),
                "made": self.made_view(), "gate": self.gate_info(), "folder": str(self.root), "batch": batchmod.view(self),
                "save_start": getattr(self, "save_start", ""),   # ⏪ U3.1
                "godot": godot_lane.changed_godot(self),         # 🎮 U4.4: a Godot build → 📱 Try on phone
                "review": self._review_view(), "plan_file": str(codecheck.plan_file(self)),   # 🔍 U3.3 · 📄 U3.2
                "native": {"used": getattr(self, "native_used", 0), "off": getattr(self, "native_off", False),
                           "on": self._act_tool() is not None}}                                  # 🛠 U3.4

    def _review_view(self):
        rv = getattr(self, "review", None)
        if rv and rv.get("state") == "checking" and time.time() - rv.get("since", 0) > 240:
            return {"state": "skipped"}                     # the Lab restarted mid-look, or the reviewer hung
        return rv

    # 📣 M3 (2026-11-24, "I need to know what is going on"): one plain line for what the run is doing right now
    STAGE_WORDS = {"list": ("📂", "Looking at the files"), "read": ("📖", "Reading {path}"), "write": ("✍️", "Writing {path}"),
                   "edit": ("✏️", "Changing {path}"), "run": ("🧪", "Checking that it works"), "repo": ("🔎", "Looking in your code"), "memory": ("🧠", "Reading what it knows about you"),
                   "hermes": ("🔌", "Using Hermes: {tool}"), "ask": ("❓", "Waiting for your choice"), "plan": ("🗺", "Waiting for you to OK the plan"),
                   "bad_reply": ("↻", "Asking the model again"), "prompt": ("✍️", "Wrote the picture prompt"), "picture": ("🎨", "Made the picture"),
                   "video": ("🎬", "Made the video"), "doc": ("📝", "Wrote it"), "art": ("🎭", "Wrote your art"),
                   "split": ("🎭", "Split your art from the code")}

    def stage_view(self) -> dict:
        st = getattr(self, "stage", None)
        g = self.gate_info() if self.state != "running" else None
        if g:
            return {"icon": "⏸", "text": f"{g['done_name']} is done — check it, then go on to {g['next_name']}", "busy": False}
        if self.state != "running":
            done = {"done": ("✅", "Done"), "unproven": ("⚠️", "Finished — not proven, look before you keep it"),
                    "capped": ("⏸", "Stopped at the step or money limit"), "stopped": ("⏹", "Stopped"),
                    "failed": ("❌", "Something went wrong"), "refused": ("🔒", "Not allowed for this project"),
                    "interrupted": ("⏸", "Paused — the Lab restarted")}.get(self.state, ("•", self.state))
            return {"icon": done[0], "text": done[1], "busy": False}
        if getattr(self, "hold", False):
            return {"icon": "⏸", "text": "Paused — tap ▶ to carry on", "busy": False}
        if self.question:
            q = self.question
            return {"icon": "🗺" if q.get("kind") == "plan" else "❓", "busy": False,
                    "text": "Waiting for you to OK the plan" if q.get("kind") == "plan" else "Waiting for your choice"}
        if st and time.time() - st.get("at", 0) < 600:
            return {"icon": st["icon"], "text": batchmod.stage_prefix(self) + st["text"], "busy": True}
        last = self.steps[-1] if self.steps else None
        if not last:
            return {"icon": "🧠", "text": f"Thinking with {self.model.split('/')[-1]}", "busy": True}
        ic, words = self.STAGE_WORDS.get(str(last.get("action")), ("🧠", "Working"))
        try:
            words = words.format(path=last.get("path") or "a file", tool=last.get("tool") or "a tool")
        except (KeyError, IndexError):
            pass
        return {"icon": "🧠", "text": f"Thinking about the next step (last: {ic} {words})", "busy": True}

    def type_view(self) -> dict:
        """🧩 What was picked, and what to offer when it is done: 📦 ship targets, 🖼/🎬 Hermes hand-offs."""
        ids = getattr(self, "ctypes", []) or []
        return {"ctypes": ids, "ship": creation.ship_targets(ids), "handoffs": creation.handoffs(ids),
                "robot_mode": creation.robot_mode(ids)}

    GATE_RX = re.compile(r"^Follow this build prompt\.\s*(?:Modules already done: [^.]*\.\s*)?Do Module (\S+?) (?:first|next) and stop at its gate\.")

    def gate_info(self) -> dict | None:
        """A build-prompt run told to stop at a module gate, now finished: which module is done, which comes next."""
        m = self.GATE_RX.match(self.task or "")
        if not m or self.state not in ("done", "unproven") or not self.plan or self.empty_module:
            return None
        done = self.module_now or m.group(1)
        idx = self.plan.index(done) if done in self.plan else -1
        nxt = self.plan[idx + 1] if 0 <= idx < len(self.plan) - 1 else None
        if not nxt:
            return None
        body = self.GATE_RX.sub("", self.task, count=1).lstrip()
        before = [x for x in self.plan[:idx + 1]]
        return {"done": done, "done_name": self.plan_names.get(done) or f"Module {done}", "next": nxt,
                "next_name": self.plan_names.get(nxt) or f"Module {nxt}",
                "next_task": (f"Follow this build prompt. Modules already done: {', '.join(before)}. "
                              f"Do Module {nxt} next and stop at its gate.\n\n" + body)[:4000]}

    # 📦 What was made (2026-11-24, Scott: "I need the output more available and obvious")
    KIND_EXT = {"picture": ("png", "jpg", "jpeg", "webp", "gif", "svg"), "page": ("html", "htm"),
                "doc": ("md", "txt", "docx", "pdf"), "video": ("mp4", "webm", "mov")}

    def made_view(self) -> list[dict]:
        out: dict[str, dict] = {}
        for st in self.steps:
            path = str(st.get("path") or "")
            if not path or st.get("undone"):
                continue
            res = st.get("result") if isinstance(st.get("result"), dict) else {}
            if st.get("action") in CHANGE_ACTIONS and st.get("diff") and not res.get("error") and not res.get("held"):
                new = path not in out and "--- /dev/null" in str(st.get("diff"))[:200]
            elif st.get("action") == "picture" and not res.get("error"):
                new = True
            else:
                continue
            ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
            kind = next((k for k, exts in self.KIND_EXT.items() if ext in exts), "code")
            out[path] = {"path": path, "kind": kind, "new": out.get(path, {}).get("new", new), "step": st.get("n")}
        for pic in getattr(self, "pictures", []) or []:
            out.setdefault(pic["path"], {"path": pic["path"], "kind": "picture", "new": True, "step": None})
        for d in getattr(self, "docs", []) or []:                 # 🎛 batch docs · 📝 doc runs · 🎭 art files
            ext = d["path"].rsplit(".", 1)[-1].lower()
            out.setdefault(d["path"], {"path": d["path"], "kind": "doc" if ext in self.KIND_EXT["doc"] else "code",
                                       "new": True, "step": None})
        for v in getattr(self, "videos", []) or []:               # 🎬 video runs
            out.setdefault(v["path"], {"path": v["path"], "kind": "video", "new": True, "step": None})
        return list(out.values())

    def plan_view(self) -> list[dict]:
        """✅ done / 🔨 doing / ⏳ left for each module of the build prompt."""
        if not self.plan:
            return []
        now = self.plan.index(self.module_now) if self.module_now in self.plan else (0 if self.steps else -1)
        out = []
        gated = self.gate_info()                              # stopped at a module check-in: later modules are NOT done
        for i, m in enumerate(self.plan):
            if gated and i > now:
                st = "left"
            elif i < now or self.state == "done":
                st = "done"
            elif i == now and self.state == "running":
                st = "doing"
            else:
                st = "left"
            out.append({"module": self.plan_names.get(m) or f"Module {m}", "state": st})
        return out

    def _snapshot(self) -> str:
        """↔ Before: a copy of the project page as it was when this run started (shown beside the page now)."""
        try:
            files = [x for x in preview.list_root(self.root) if not x["path"].startswith("repos/")]
            if not files or sum(x["bytes"] for x in files) > SNAP_MAX:
                return ""
            base = self.log.parent / "before"
            dst = base / self.id
            for x in files:
                t = dst / x["path"]
                t.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.root / x["path"], t)
            for old in sorted((d for d in base.iterdir() if d.is_dir()), key=lambda d: d.stat().st_mtime)[:-SNAP_KEEP]:
                shutil.rmtree(old, ignore_errors=True)
            return str(dst)
        except OSError:                                               # a picture is a help, never a blocker
            return ""

    def _wait(self) -> str:
        """Block until Scott answers the on-screen card. Waiting for him is not "stuck"."""
        self.save()                                                   # the card comes back after a restart
        try:
            while not self._answered.wait(1.0):
                self._check_stop()
                self.last_progress = time.time()
        finally:
            self.question = None
            self._answered.clear()
        self.last_progress = time.time()
        return str(self._answer or "")

    def _selftest(self) -> dict | None:
        """🤖 The robot opens the finished page, presses its main button and some keys. None = nothing to test."""
        if not self.selftest or not self.changed:
            return None
        if creation.robot_mode(getattr(self, "ctypes", [])) == "none":   # 📝 text / 🖼 image / 🎬 video brief: no page to play
            return None
        page = [st.get("path", "") for st in self.steps if st.get("diff") and not st.get("undone")]
        if not any("/" not in p and p.rsplit(".", 1)[-1].lower() in ("html", "htm", "js", "mjs", "css") for p in page):
            gr = godot_lane.robot(self)                   # 🎮 U4.3: a Godot build → Web export + the play robot
            if gr is not None:
                self.robot_tries += 1
                self.robot = gr
                self.last_progress = time.time()
                return self.robot
            if self.proof_kind == "tool":                 # a Hermes studio test already ran it for real
                return None
            self.robot = {"ran": False, "ok": False, "level": "yellow", "good": [], "shots": [], "skipped": True,
                          "why": ["🤖 This build isn't the project's web page, so the robot couldn't play it — "
                                  "nothing here proves it runs. Test it where it runs (phone / its own engine)."]}
            return self.robot
        self.robot_tries += 1
        try:
            self.robot = self.selftest(self)
        except Exception as e:                                        # noqa: BLE001 — can't run = yellow, never green
            self.robot = {"ran": False, "ok": False, "level": "yellow",
                          "why": [f"🤖 Robot play-test did not run: {str(e).splitlines()[0][:200] if str(e) else type(e).__name__}"]}
        self.last_progress = time.time()
        return self.robot

    def _robot_words(self) -> str:
        r = self.robot or {}
        return " ".join(str(x) for x in (r.get("why") or []))[:300]

    def more(self, n: int | None = None) -> None:
        """▶ Continue after the step limit: more steps, same conversation."""
        if not (self.state == "capped" and self.cap_kind == "steps" and self.msgs is not None):
            raise ValueError("This run can't be continued. Start a new one.")
        self.step_cap += max(1, int(n or self.cfg.get("agent_more_steps", 12)))
        note = "Scott pressed Continue: you have more steps. Finish the task, run your check, then say done."
        if self.msgs and self.msgs[-1]["role"] == "user":
            self.msgs[-1]["content"] += "\n" + note
        else:
            self.msgs.append({"role": "user", "content": note})
        self.state, self.why, self.cap_kind = "running", "", ""
        self.stop_flag.clear()
        self.last_progress = time.time()

    def step_up(self) -> bool:
        """🔼 Scott tapped 'Try a smarter model'. Running → the next turn uses the stronger model. Ended → the stronger
        model picks the same conversation up. → True when the caller must start the loop again."""
        if self.msgs is None:
            raise ValueError("This run hasn't started talking yet — try again in a moment.")
        new = stepup.climb(self, "you tapped 🔼 Try a smarter model", by_scott=True)
        if not new:
            raise ValueError("No stronger model on this job's ladder yet — Model Scout fills 🔼 step-up / 🏆 top weekly "
                             "(Settings → 🆕 Model Scout → 🏅 Ranking), or pin one there.")
        self.bad_row, self.refused_done, self.long_next = 0, 0, False
        if self.state == "running":
            return False
        note = ("Scott tapped 🔼 Try a smarter model: you are a stronger model taking over this run. Read what was done, "
                "finish the task (or improve it), run a check that exits 0, then say done.")
        if self.msgs and self.msgs[-1]["role"] == "user":
            self.msgs[-1]["content"] += "\n" + note
        else:
            self.msgs.append({"role": "user", "content": note})
        if self.state == "capped" and self.cap_kind == "steps":
            self.step_cap += max(1, int(self.cfg.get("agent_more_steps", 12)))
        self.state, self.why, self.cap_kind = "running", "", ""
        self.stop_flag.clear()
        self.last_progress = time.time()
        return True

    def answer(self, text: str) -> None:
        """Scott answered the on-screen question."""
        if not self.question:
            raise ValueError("The agent is not asking anything right now.")
        self._answer = str(text or "").strip()[:500] or "(no answer)"
        self._answered.set()

    MAKE_RX = re.compile(r"\b(create|creates|generate|build|builds|make|makes|write|writes|draw|render|design|implement|add|produce)\b", re.I)
    READ_RX = re.compile(r"\b(audit|read-only|read only|review|verify|verification|plan only|inspect|survey)\b", re.I)
    FILE_RX = re.compile(r"[\w./-]+\.(?:md|html?|css|js|ts|py|json|txt|svg|png|jpe?g|webp|gif|kt|xml|sh|toml|ya?ml)\b", re.I)

    def empty_module_claim(self) -> str:
        """2026-11-24 (Scott: a run said '1 · Generate base image' was done with no files): the module this run is on
        is meant to MAKE something, yet this run changed no file and made no picture. '' = nothing wrong."""
        if not self.prompt_plan or self.changed or getattr(self, "pictures", None):
            return ""
        g = self.GATE_RX.match(self.task or "")
        mod = self.module_now or (g.group(1) if g else "")
        text = self.plan_text.get(mod, "")
        if not mod or not text:
            return ""
        head = text.splitlines()[0] if text else ""
        if self.READ_RX.search(head) or not self.MAKE_RX.search(text):
            return ""
        for name in self.FILE_RX.findall(text):            # a file it names is already there → "already in place" is honest
            name = name.strip("./")
            try:
                if name and ((self.root / name).exists() or next(self.root.rglob(Path(name).name), None)):
                    return ""
            except (OSError, ValueError):
                pass
        return self.plan_names.get(mod) or f"Module {mod}"

    def proof_ok(self) -> bool:
        """True when nothing was changed, or a check passed after the last change."""
        return not self.changed or self.proved > self.changed

    def stuck_info(self) -> dict:
        quiet = max(0.0, time.time() - self.last_progress)
        return {"quiet_s": round(quiet), "stuck": self.state == "running" and not self.question and quiet >= self.stuck_after,
                "stuck_after_s": round(self.stuck_after)}

    def undo_step(self, n: int) -> dict:
        """↩ Undo one write/edit step (workbench Changes). Only if the file still holds exactly what that step wrote.
        A new file is renamed to .<name>.undone (hidden), never deleted."""
        if self.state == "running":
            raise ValueError("The agent is still working. Stop it first, then undo.")
        ch = self.undo.get(n)
        if not ch:
            raise ValueError("That step can't be undone any more (the Lab was restarted, or it wasn't a file change).")
        rel, before, after = ch
        p = self._inside(rel)
        if not p or not p.is_file() or p.read_text(errors="replace") != after:
            raise ValueError("The file changed after this step — not undone. Open it and fix it by hand.")
        if before is None:
            p.replace(p.with_name(f".{p.name}.undone"))
        else:
            tmp = p.with_name(f".{p.name}.agent")
            tmp.write_text(before)
            tmp.replace(p)
        self.steps[n - 1]["undone"] = True
        del self.undo[n]
        return {"path": rel, "new_file": before is None}

    def pause(self) -> None:
        """⏸ Hold before the next step (the step under way finishes first). ▶ resume() carries on."""
        self.hold = True

    def resume_hold(self) -> None:
        self.hold = False

    def stop(self, why: str = "⏹ Stopped by you") -> None:
        self.why = why
        self.stop_flag.set()
        if not self.live and self.state in ("running", "interrupted"):    # restored run, nothing working on it
            self.state, self.question = "stopped", None
            self.save()

    # ---- survive a Lab restart (2026-11-24 touch test finding 4) ----
    TRANSIENT = ("lab", "cfg", "project", "root", "log", "stop_flag", "_answered", "selftest", "_change", "undo",
                 "live", "shutting_down", "_replay")

    def state_file(self) -> Path:
        return self.log.with_suffix(".state.json")

    def save(self) -> None:
        """Everything needed to pick the run up again, written whole or not at all. ⚖️ Compare lanes are not kept."""
        if self.is_lane or self.shutting_down:
            return
        try:
            d = {k: v for k, v in vars(self).items() if k not in self.TRANSIENT}
            d.update(project_id=self.project["id"], root=str(self.root), log=str(self.log), saved_at=time.time())
            undo, room = {}, UNDO_SAVE_MAX
            for n in sorted(self.undo, reverse=True):                 # newest first; old big ones drop off
                rel, before, after = self.undo[n]
                size = len(before or "") + len(after)
                if size <= room:
                    undo[str(n)], room = [rel, before, after], room - size
            d["undo"] = undo
            f = self.state_file()
            tmp = f.with_name(f".{f.name}.tmp")
            tmp.write_text(json.dumps(d, default=str))
            os.replace(tmp, f)
        except Exception:                                             # noqa: BLE001 — saving is a help, never a blocker
            pass

    @classmethod
    def restore(cls, lab, cfg: dict, f: Path, selftest=None) -> "Run | None":
        """Bring a saved run back. Waiting on a card → still waiting. Caught mid-step → interrupted (▶ Resume).
        Never starts working by itself."""
        try:
            d = json.loads(f.read_text())
            project = store.project(d["project_id"])
            if not project:
                return None
            r = cls.__new__(cls)
            for k, v in d.items():
                if k not in ("project_id", "saved_at"):
                    setattr(r, k, v)
            r.lab, r.cfg, r.project, r.selftest = lab, cfg, project, selftest
            r.root, r.log = Path(d["root"]), Path(d["log"])
            r.undo = {int(n): tuple(v) for n, v in (d.get("undo") or {}).items()}
            r.stop_flag, r._answered, r._change, r._replay = threading.Event(), threading.Event(), None, None
            r.live = r.shutting_down = False
            r.restored = True
            r.connected = cfg.get("mode") == "connected"
            r.last_progress = time.time()
            if r.state == "running":
                if r.question:
                    r.why = "🔄 The Lab restarted — your answer carries the run on."
                else:
                    r.state, r.why = "interrupted", "🔄 The Lab restarted while this run was working. Tap ▶ Resume to carry on."
            return r
        except Exception:                                             # noqa: BLE001 — a bad file is skipped, not fatal
            return None

    def prepare_resume(self) -> None:
        """After a restart: replay a pending question/plan; any other half-done step is told to the model."""
        a = self.pending_action
        if a and a.get("action") in ("ask", "plan"):
            self._replay = a
        elif self.msgs and self.msgs[-1]["role"] == "assistant":
            self.pending_action = None
            note = {"error": "The Lab restarted during this step, so it may or may not have happened. "
                             "Check the files (list/read), then carry on."}
            self.msgs.append({"role": "user", "content": "RESULT: " + json.dumps(note)})
        self.state, self.why = "running", ""
        self.stop_flag.clear()
        self.last_progress = time.time()

    # ---- loop ----
    def _check_stop(self) -> None:
        if self.stop_flag.is_set():
            raise Stopped(self.why or "⏹ Stopped")
        while getattr(self, "hold", False) and not self.stop_flag.is_set():   # ⏸ (2026-11-27): wait between steps
            time.sleep(0.5)
        if self.stop_flag.is_set():
            raise Stopped(self.why or "⏹ Stopped")
        if self.connected:
            try:
                r = self.lab.mcp.call("shifts_stopped")
            except HermesRefused as e:                                # can't see the kill switch → don't run
                raise Stopped(f"🔌 Can't check Hermes STOP_SHIFTS ({e.code}) — stopped to be safe.") from None
            if r.get("stopped"):
                raise Stopped("🛑 Hermes STOP_SHIFTS is on — agent stopped.")

    def _record(self, step: dict) -> None:
        step["n"], step["at"] = len(self.steps) + 1, time.time()
        self.last_progress = step["at"]
        res = step.get("result") if isinstance(step.get("result"), dict) else {}
        if step.get("action") in CHANGE_ACTIONS and not res.get("error") and not res.get("held"):
            self.changed = step["n"]
        elif step.get("action") == "run" and res.get("exit") == 0:
            self.proved, self.proof_kind = step["n"], "run"
        elif step.get("action") == "hermes" and step.get("tool") in PROOF_TOOLS and not res.get("error"):
            try:
                if PROOF_TOOLS[step["tool"]](res):
                    self.proved, self.proof_kind = step["n"], "tool"
            except Exception:                                        # noqa: BLE001 — odd result = no proof
                pass
        self.steps.append(step)
        self.pending_action = None
        with open(self.log, "a") as fh:
            fh.write(json.dumps(step, default=str) + "\n")
        self.save()                                                   # restart copy first (12-05: a shutdown in the
        if not self.is_lane:                                          # plan-file write lost the step)
            codecheck.write_plan(self)                               # 📄 U3.2: the run's plan file, kept current

    def _inside(self, rel: str) -> Path | None:
        if not rel or rel.startswith(("/", "~")) or "\\" in rel:
            return None
        p = (self.root / rel)
        try:
            p.parent.resolve().relative_to(self.root)
        except ValueError:
            return None
        if p.is_symlink() or any(s.startswith(".") for s in Path(rel).parts):
            return None
        return p

    def _repo(self, a: dict) -> dict:
        """🔗 linked code folders: find / list / pull are read-only; propose only HOLDS changes for Scott."""
        try:
            name, do = str(a.get("repo") or ""), str(a.get("do") or "")
            root = repos.root_of(self.cfg, name)
            amode = access.mode_of(name)                        # '' = code link · read · readwrite (📂 2026-11-28)
            if amode and do in ("find", "list", "pull"):
                access.log(do, name, str(a.get("pattern") or a.get("dir") or ",".join(map(str, a.get("paths") or [])))[:200])
            if do == "find":
                res = repos.find(root, str(a.get("pattern") or ""), str(a.get("glob") or ""), str(a.get("dir") or ""))
                if not res.get("matches"):                    # point the model at the program's other folders
                    others = [f for m in repos.programs(self.cfg).values() if name in m for f in m if f != name]
                    if others:
                        res["tip"] = f"Nothing in {name!r}. The same program also has: {', '.join(dict.fromkeys(others))} — try find there."
                return res
            if do == "list":
                return repos.ls(root, str(a.get("dir") or ""))
            if do == "pull":
                return repos.pull(root, name, a.get("paths"), self.root)
            if do not in ("propose", "write", "delete"):
                return {"error": "repo \"do\" must be find, list, pull, propose, write or delete."}
            if self.is_lane:
                return {"error": "Proposing is off in ⚖️ Compare — run the task in the workbench to propose."}
            if amode == "read" and do != "find":
                return {"error": f"{name!r} is shared 👁 read only — you can look and copy, not change. Ask Scott to set it to ✏️ read + write in ⚙️ Settings."}
            if do in ("write", "delete") and amode != "readwrite":
                return {"error": f"\"{do}\" works only in folders Scott shared ✏️ read + write. Use \"propose\" for {name!r}."}
            paths = a.get("paths") if isinstance(a.get("paths"), list) else []
            if not paths:
                return {"error": "paths must be a list of the files you changed (paths inside the linked folder)."}
            note, proposed, skipped = str(a.get("note") or "")[:300], [], []
            plain = a.get("plain") if isinstance(a.get("plain"), dict) else {}
            written: list = []
            if do == "delete":
                if not str(plain.get("what") or "").strip():
                    plain = {"what": f"Delete {len(paths)} file(s) from your {name} folder", "where": name, "risk": "data"}
                for rel in [str(x) for x in paths][:repos.MAX_PULL]:
                    try:
                        target = repos.safe(root, rel)
                    except repos.RepoError as e:
                        skipped.append(str(e))
                        continue
                    if not target.is_file():
                        skipped.append(f"{rel}: no such file.")
                        continue
                    item = hold_for_approval(self.project["id"], self.id, str(target), "", note=f"{name}: delete {rel}",
                                             plain=plain, base=hashlib.sha256(target.read_bytes()).hexdigest(), kind="delete")
                    access.log("delete_asked", name, rel, approval=item["id"])
                    proposed.append({"path": rel, "approval": item["id"]})
                return {"held": proposed, "skipped": skipped,
                        "note": "Held for Scott's ✅. Nothing was deleted yet — when he taps it goes to a trash folder for 30 days."}
            if do == "write":
                rest = []
                for rel in [str(x) for x in paths][:repos.MAX_PULL]:
                    rel = rel.removeprefix(f"repos/{name}/")
                    mine = self._inside(f"repos/{name}/{rel}")
                    try:
                        target = repos.safe(root, rel)
                    except repos.RepoError as e:
                        skipped.append(str(e))
                        continue
                    if target.exists():
                        rest.append(rel)
                        continue
                    if not mine or not mine.is_file():
                        skipped.append(f"{rel}: write it in this project first at repos/{name}/{rel}.")
                        continue
                    text = mine.read_text(errors="replace")
                    if len(text.encode()) > preview.MAX_EDIT or secretscan.has_secret(text):
                        skipped.append(f"{rel}: too big, or it holds something that looks like a key — not written.")
                        continue
                    written.append(access.write_new(root, name, rel, text))
                if not rest:
                    return {"written": written, "skipped": skipped, "note": "New files written straight into Scott's folder."}
                paths = rest
                if not str(plain.get("what") or "").strip():
                    plain = {"what": f"Change {len(rest)} existing file(s) in your {name} folder", "where": name, "risk": "data"}
                    plain["where"] = plain["where"] or name
            if not str(plain.get("what") or "").strip() or not str(plain.get("where") or "").strip():
                return {"error": 'Add "plain": {"what": "what Scott will notice, in everyday words", "where": "which '
                                 'screen or feature", "risk": "look only | how it works | data"} — Scott does not read code.'}
            waiting = approvals()
            for rel in [str(x) for x in paths][:repos.MAX_PULL]:
                rel = rel.removeprefix(f"repos/{name}/")
                try:
                    target = repos.safe(root, rel)
                except repos.RepoError as e:
                    skipped.append(str(e))
                    continue
                mine = self._inside(f"repos/{name}/{rel}")
                if not mine or not mine.is_file():
                    skipped.append(f"{rel}: no copy in this project (repos/{name}/{rel}) — pull it or write it there first.")
                    continue
                text = mine.read_text(errors="replace")
                if len(text.encode()) > preview.MAX_EDIT or secretscan.has_secret(text):
                    skipped.append(f"{rel}: too big, or it holds something that looks like a key — not proposed.")
                    continue
                if target.is_file() and target.read_text(errors="replace") == text:
                    skipped.append(f"{rel}: same as the real file — nothing to propose.")
                    continue
                for old in waiting:                               # a newer proposal for the same file replaces the waiting one
                    if old.get("path") == str(target) and old.get("project") == self.project["id"]:
                        set_approval_state(old["id"], "superseded")
                cur = target.read_bytes() if target.is_file() else b""
                item = hold_for_approval(self.project["id"], self.id, str(target), text, note=f"{name}: {note}" if note else name,
                                         plain=plain, base=hashlib.sha256(cur).hexdigest())
                proposed.append({"path": rel, "approval": item["id"]})
            if amode:
                for x in proposed:
                    access.log("change_asked", name, x["path"], approval=x["approval"])
            return {"proposed": proposed, "skipped": skipped, **({"written": written} if written else {}),
                    "note": "Held for Scott — he sees each as a diff and applies it himself. Nothing was written to the real folder."}
        except repos.RepoError as e:
            return {"error": str(e)}

    def act(self, a: dict) -> dict:
        kind = str(a.get("action"))
        m = str(a.get("module") or "").strip().upper().replace("MODULE", "").strip().lstrip("M")
        if m and m in [x.upper() for x in self.plan]:
            self.module_now = next(x for x in self.plan if x.upper() == m)
        if kind == "ask":                                    # question cards: choices + the model's recommended pick
            raw = a.get("questions") if isinstance(a.get("questions"), list) else \
                [{"q": a.get("question"), "choices": a.get("choices"), "best": a.get("best"), "why": a.get("best_why")}]
            items = []
            for it in raw[:3]:
                if not isinstance(it, dict):
                    continue
                q = str(it.get("q") or it.get("question") or "").strip()[:300]
                ch = [str(c)[:160] for c in (it.get("choices") or []) if str(c).strip()][:4]
                if not q:
                    continue
                try:
                    best = int(it.get("best"))
                except (TypeError, ValueError):
                    best = -1                                        # no pick given → no ⭐ (never invent one)
                items.append({"q": q, "choices": ch, "best": best if 0 <= best < len(ch) else -1,
                              "why": str(it.get("why") or "").strip()[:160]})
            if not items:
                return {"error": "ask needs a question."}
            self.asked = True
            if self.is_lane:
                return {"answer": "(nobody is here to answer — go with the choice you recommend)"}
            self.question = {"kind": "ask", "text": items[0]["q"], "choices": items[0]["choices"], "items": items}
            ans = self._wait()
            self._save_picks(items, ans)
            return {"answer": ans}
        if kind == "plan":                                   # plan gate: Scott sees done / doing / left and presses Go
            steps = [_short(x, 160) for x in (a.get("steps") or []) if str(x).strip()][:8]   # 2026-11-24 touch test: [:80] cut "Reset butto"
            if self.prompt_plan:
                return {"note": "The build prompt already lists its modules — follow those."}
            if len(steps) < 2:
                return {"error": "plan needs 2-8 short plain steps."}
            self.plan = [str(n + 1) for n in range(len(steps))]
            self.plan_names = dict(zip(self.plan, steps))
            self.module_now, self.plan_ok = "", False
            go = "Go. Put \"module\":\"1\" (the number of the step you are on) in every action from now on."
            if self.is_lane:
                self.plan_ok = True
                return {"answer": go}
            self.question = {"kind": "plan", "text": "Here is the plan. Go?", "choices": ["▶ Go", "✏️ Change it"], "plan": steps}
            ans = self._wait()
            if re.sub(r"[^a-z]", "", ans.lower()).startswith("go"):
                self.plan_ok = True
                return {"answer": go}
            self.plan, self.plan_names = [], {}
            return {"answer": ans, "note": "Scott wants the plan changed — send a new plan that fits what he said."}
        if kind in CHANGE_ACTIONS + ("starter",) and self.ask_first and not (self.asked or self.plan_ok or self.gate_nudged):
            self.gate_nudged = True                          # once only: a small exact change goes through on the retry
            return {"error": GATE_NUDGE}
        if kind == "starter":                                 # 🎮 U4.2: a phone-first Godot project to change
            return godot_lane.starter(self.root, str(a.get("folder") or "game"))
        if kind == "list":
            return {"files": [f["path"] for f in preview.list_root(self.root)]}
        if kind == "read":
            p = self._inside(str(a.get("path") or ""))
            if not p or not p.is_file():
                return {"error": "No such file inside the project."}
            return read_range(p.read_text(errors="replace"), a.get("start"), a.get("lines"))
        if kind == "write":
            rel, content = str(a.get("path") or ""), str(a.get("content") or "")
            p = self._inside(rel)
            if not p:
                item = hold_for_approval(self.project["id"], self.id, rel, content)
                return {"held": True, "approval": item["id"],
                        "note": "Outside the project folder — held for Scott's approval, not written."}
            if len(content.encode()) > preview.MAX_EDIT:
                return {"error": "File too big."}
            p.parent.mkdir(parents=True, exist_ok=True)
            self._change = (rel, p.read_text(errors="replace") if p.is_file() else None, content)
            tmp = p.with_name(f".{p.name}.agent")
            tmp.write_text(content)
            tmp.replace(p)
            return {"wrote": rel, "bytes": len(content.encode())}
        if kind == "edit":
            p = self._inside(str(a.get("path") or ""))
            find, rep = str(a.get("find") or ""), str(a.get("replace") or "")
            if not p or not p.is_file():
                return {"error": "No such file inside the project."}
            text = p.read_text(errors="replace")
            n = text.count(find) if find else 0
            if n != 1:
                return {"error": f"\"find\" must match exactly once; it matched {n} times. Read the file and copy the exact text."}
            before, text = text, text.replace(find, rep)
            if len(text.encode()) > preview.MAX_EDIT:
                return {"error": "File too big."}
            self._change = (str(a.get("path")), before, text)
            tmp = p.with_name(f".{p.name}.agent")
            tmp.write_text(text)
            tmp.replace(p)
            return {"edited": str(a.get("path")), "bytes": len(text.encode())}
        if kind == "repo":
            return self._repo(a)
        if kind == "memory":                                  # 🧠 Mind M1: open one subject named in the index
            if not (self.cfg.get("flags") or {}).get("memory"):
                return {"error": "Memory is switched off."}
            if a.get("search"):                               # 🗄 M4: search earlier handoffs, plans, chats
                return mind.search(str(a.get("search")), getattr(self, "mind_aud", "cloud"))
            return mind.open_subject(str(a.get("open") or ""), getattr(self, "mind_aud", "cloud"), self.task)
        if kind == "run":
            return run_in_sandbox(self.root, str(a.get("cmd") or "true")[:2000])
        if kind == "hermes":
            if not self.connected:
                return {"error": "Hermes tools need connected mode (🔌). This Lab is standalone."}
            tool = str(a.get("tool") or "")
            if tool not in AGENT_TOOLS:
                return {"error": f"{tool!r} isn't on the agent's Hermes list: {', '.join(AGENT_TOOLS)}"}
            args = a.get("args") if isinstance(a.get("args"), dict) else {}
            try:
                if tool in godot_lane.TOOLS:                  # 🎮 U4: the Lab packs the Godot folder, waits for the job
                    return godot_lane.call(self, tool, args)
                if tool == "pidima_propose":                  # file NAMES in, file text read from the project folder
                    names = args.get("files") if isinstance(args.get("files"), list) else []
                    paths = {str(n): self._inside(str(n)) for n in names}
                    missing = [n for n, p in paths.items() if not p or not p.is_file()]
                    if not names or missing:
                        return {"error": "files must be a list of file names in this project" + (f"; not found: {missing}" if missing else "")}
                    args = {"files": {n: p.read_text(errors="replace") for n, p in paths.items()}, "note": str(args.get("note") or "")}
                if isinstance(args, dict):                    # 🧭 P3: spend approvals come from Scott's taps, never from model-written args
                    args = {k: v for k, v in args.items() if k not in ("owner_tap", "spend_ok", "spend_quiet")}
                if tool == "image_make":                      # 🏠 M2 check 2026-11-27: local first, labelled, paid only if allowed
                    args = self._picture_args(args)
                    if args.get("error"):
                        return args
                res = self.lab.mcp.call(tool, args)
                if tool == "pidima_source" and isinstance(res.get("files"), dict):    # text goes to disk, not through the model
                    wrote = []
                    for n, text in res["files"].items():
                        p = self._inside(str(n))
                        if p and isinstance(text, str) and len(text.encode()) <= preview.MAX_EDIT:
                            p.write_text(text)
                            wrote.append(n)
                    res = {**{k: v for k, v in res.items() if k != "files"}, "wrote": wrote}
                out = res.get("result") if isinstance(res.get("result"), dict) else None
                if tool in ("job_wait", "job_get") and out and out.get("b64"):   # 🖼 picture bytes → a file, never the model
                    import base64 as _b64                                        # noqa: PLC0415
                    ext = ".jpg" if "jpeg" in str(out.get("media_type") or "") else ".png"
                    rel = f"pictures/{time.strftime('%Y%m%d-%H%M%S')}{ext}"
                    f = self.root / rel
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(_b64.b64decode(out["b64"]))
                    self.usd += float(out.get("usd") or 0)
                    self.pictures.append({"path": rel, "prompt": out.get("prompt", ""), "model": out.get("model", ""),
                                          "usd": round(float(out.get("usd") or 0), 4), "library": out.get("library") or ""})
                    res = {**res, "result": {**{k: v for k, v in out.items() if k != "b64"}, "saved_as": rel}}
                return res
            except HermesRefused as e:
                return {"error": f"Hermes refused ({e.code}): {e.message}"}
        if kind == "done":
            return {"done": True}
        return {"error": f"Unknown action {kind!r}."}

    def _save_picks(self, items: list[dict], ans: str) -> None:
        """2026-11-24: what Scott picks on a ❓ card goes to Lab memory (lab-picks), so it isn't asked again."""
        if self.is_lane or not (self.cfg.get("flags") or {}).get("memory"):
            return
        try:
            for q, a in memory.split_answer(items, ans):
                r = memory.save_pick(q, a, self.project.get("id", ""))
                if r.get("saved"):
                    self.memory_saved.append(r["text"])
        except Exception:                                     # noqa: BLE001 — memory is a help, never a blocker
            pass

    def _start_msgs(self) -> list[dict]:
        linked = sorted(repos.linked(self.cfg))
        mem = ""
        if (self.cfg.get("flags") or {}).get("memory"):          # 🧠 M2 — what the Lab knows about Scott
            try:
                if not self.is_lane:
                    if not self.plan:                             # a build prompt's own rules are not Scott's words
                        self.memory_saved = memory.learn(self.task, "an agent task")
                prov = getattr(self.lab, "providers", {}).get(self.provider)     # 🧠 Mind M1: local model = all, hosted = what fits
                c = mind.context("lab-agent", self.task, " ".join([self.project.get("name", "")] + linked),
                                 mind.audience(bool(getattr(prov, "local", False))), tool=True)
                mem, self.memory_used, self.mind_aud = c["text"], c["used"], c["audience"]
            except Exception:                                     # noqa: BLE001 — memory is a help, never a blocker
                mem = ""
        return [{"role": "system", "content": SYSTEM + (ASK_FIRST if self.ask_first else "") + creation.brief(getattr(self, "ctypes", []), self.ask_first)
                 + (HERMES_GUIDE if self.connected else "")
                 + (REPO_GUIDE.format(names=", ".join(linked)) if linked else "")
                 + _shared_guide()
                 + (("\n\n" + mem + "\nUse it to match how Scott likes things; the task still wins — except over a 📜 constitution line.") if mem else "")},
                {"role": "user", "content": f"Task: {self.task}\nFiles: "
                 + ", ".join(f["path"] for f in preview.list_root(self.root))}]

    def _cap_finish(self, limit: str) -> bool:
        """A limit ended the run. If the last change already passed its checks, finish it (→ ✅ Review) like a done run."""
        try:
            return bool(self.changed and self.proof_ok() and self._finish(
                f"✅ Finished — its checks passed. ({limit} ended the run before it could say so.)"))
        except Exception:                                           # noqa: BLE001 — fall back to plain "capped"
            return False

    def _finish(self, words: str) -> bool:
        """Checks passed → the robot plays the page → ✅ done. False = robot red and the model gets one more go."""
        rb = self._selftest()
        if rb and rb.get("level") == "red":
            if self.robot_tries < 2 and len(self.steps) - self.bad < self.step_cap:
                return False
            self.state = "unproven"
            self.why = ("🔴 The code checks passed, but the robot opened the page and it did not work: " + self._robot_words())[:600]
            return True
        if rb and rb.get("skipped"):                       # 2026-11-24 Android Tetris: a bracket count is not "it runs"
            self.state = "unproven"
            self.why = ("⚠️ Built, not run — nothing here could start it, so this is not a ✅. " + words)[:1800]
            return True
        self.state = "done"
        self.why = words
        if rb and rb.get("level") == "yellow":
            self.why = (self.why + " · 🟡 " + self._robot_words())[:700]
        self._start_review()
        return True

    def _start_review(self) -> None:
        """🔍 U3.3: a different model reads plan + changes once the build says done. Never holds the build up."""
        if (self.is_lane or not self.changed or not getattr(self, "save_start", "") or self.cfg.get("review_off")
                or os.environ.get("AILAB_REVIEW_OFF")):            # tests: scripted fakes share one reply list
            return
        self.review = {"state": "checking", "since": time.time()}
        def go():
            res = codecheck.look(self)
            self.review = {"state": ("clear" if res["ok"] else "gaps") if res else "skipped", **(res or {})}
            codecheck.write_plan(self)
            self.save()
        threading.Thread(target=go, daemon=True, name=f"look-{self.id}").start()

    def review_fix(self) -> None:
        """⭐ Fix these: the builder gets the reviewer's gaps and more steps, same conversation."""
        rv = self.review or {}
        if self.state not in ("done", "unproven") or not rv.get("gaps") or self.msgs is None:
            raise ValueError("There is nothing from the second look to fix.")
        note = ("A second reviewer read your changes against the plan and found:\n- " + "\n- ".join(rv["gaps"]) +
                "\nFix these, run a check after your last change, then say done.")
        if self.msgs and self.msgs[-1]["role"] == "user":
            self.msgs[-1]["content"] += "\n" + note
        else:
            self.msgs.append({"role": "user", "content": note})
        self.step_cap = max(self.step_cap, len(self.steps) - self.bad) + int(self.cfg.get("agent_more_steps", 12))
        self.review = {"state": "fixing", "gaps": rv["gaps"]}
        self.state, self.why, self.cap_kind = "running", "", ""
        self.stop_flag.clear()
        self.last_progress = time.time()

    def review_accept(self) -> None:
        if (self.review or {}).get("state") != "gaps":
            raise ValueError("There is nothing from the second look to accept.")
        self.review["state"] = "accepted"
        codecheck.write_plan(self)
        self.save()

    def _act_tool(self):
        """🛠 U3.4: the forced "act" tool for this run, or None (plain JSON in the reply, as before)."""
        if getattr(self, "native_off", False):
            return None
        on = tuple(self.cfg.get("native_tools", NATIVE_TOOLS))
        return ACT_TOOL if self.provider in on or f"{self.provider}/{self.model}" in on else None

    def _chat(self, msgs: list[dict], n: int, left: float, task: str):
        tool = self._act_tool()
        if tool:
            try:
                r = self.lab.chat(self.project, self.provider, self.model, msgs, n, cap_usd=left, task=task, tool=tool)
                if (getattr(r, "raw", None) or {}).get("tool_used"):
                    self.native_used = getattr(self, "native_used", 0) + 1
                return r
            except HermesRefused as e:
                if e.code not in ("bad_args", "provider_error"):
                    raise
                self.native_off = True                              # Hermes before its restart, or a model without tools
            except HttpError as e:
                if e.status not in (400, 422):                              # only "it didn't understand the tool"
                    raise
                self.native_off = True
        return self.lab.chat(self.project, self.provider, self.model, msgs, n, cap_usd=left, task=task)

    def _ask(self, msgs: list[dict], left: float):
        """One model reply. After a cut-off: one try with room for a long reply; if that can't run, the normal size."""
        base = int(self.cfg.get("agent_max_tokens", 4096))
        big = int(self.cfg.get("agent_long_max_tokens", 16384) or 0)
        task = f"lab-agent:{self.project['id']}"
        if self.long_next and big > base:
            self.long_next = False
            try:
                r = self._chat(msgs, big, left, task)
                self.long_used += 1
                return r
            except (HermesRefused, HttpError, SpendBlocked):              # model can't do that size, or $ est too high
                pass
        return self._chat(msgs, base, left, task)

    def _next_action(self, msgs: list[dict]):
        """One model reply → (action, reply). (None, None) = a limit ended the run (state set) or an unreadable reply."""
        if len(self.steps) - self.bad >= self.step_cap:
            # the Tetris run: every check had passed, the limit hit one step before it could say "done"
            if self._cap_finish("The step limit"):
                return None, None
            self.state, self.why, self.cap_kind = "capped", f"🔢 Step limit reached ({self.step_cap}).", "steps"
            return None, None
        left = self.cap_usd - self.usd
        if left <= 0:
            if not self._cap_finish("The money limit"):
                self.state, self.why = "capped", f"💲 Run cap reached (${self.cap_usd:.2f})."
            return None, None
        r = self._ask(msgs, left)
        self.usd += float(r.usd or 0)
        self.tokens_in += int(r.tokens_in or 0)
        self.tokens_out += int(r.tokens_out or 0)
        self._check_stop()                                    # Stop pressed while the model thought
        msgs.append({"role": "assistant", "content": r.text})
        try:
            a = parse_action(r.text)
        except ValueError as e:
            cut = "no JSON object" not in str(e) and "no \"action\"" not in str(e)
            self.long_next = cut
            res = {"error": f"Reply was not one JSON action ({e}).", "tip": CUT_TIP if cut else JSON_TIP, "cut": cut}
            self.bad += 1
            self.bad_row += 1
            self._record({"action": "bad_reply", "why": "", "result": res, "usd": r.usd})
            msgs.append({"role": "user", "content": "RESULT: " + json.dumps(res)})
            if self.bad_row >= BAD_ROW_MAX and stepup.climb(self, f"{BAD_ROW_MAX} replies in a row the Lab can't read"):
                self.bad_row = 0                                      # 🔼 12-02: a stronger model gets the next turn
                return None, None
            if self.bad_row >= BAD_ROW_MAX:
                self.state = "failed"
                self.why = (f"⚠️ This model sent {BAD_ROW_MAX} replies in a row the Lab can't read"
                            + (" (too long, cut off)" if cut else "") + ". Try another model.")
                return None, None
            return None, None
        return a, r

    def loop(self) -> None:
        if self.msgs is None:
            self.msgs = self._start_msgs()
        msgs = self.msgs
        self.live = True
        if not self.is_lane and not getattr(self, "save_start", ""):   # ⏪ U3.1 — once per run, also after a restore
            self.save_start = checkpoint.save(self.root, self.project["id"], f"▶ before run {self.id}: {self.task[:70]}")
        try:
            if getattr(self, "art_routed", False) and not self.steps:
                kind = {"video": "🎬 video", "image": "🖼 picture", "text": "📝 writing"}.get(self.ctypes[0], "art")
                self._record({"action": "route", "why": f"🎨 Art idea with no chip picked → made as {kind} with the uncensored "
                              "writer + art models (not the coding agent)", "result": {"ctypes": self.ctypes}, "usd": 0.0})
            if getattr(self, "batch", None):                # 🎛 batch: N pictures / docs, its own short path
                if self.batch["kind"] == "story":           # 📖 M3 Story chapter (2026-11-25)
                    from . import story as storymod
                    storymod.run(self)
                    return
                if self.batch["kind"] == "rebuild":         # 🎬 R3 Video Rebuild (2026-11-25)
                    from . import rebuild as rebuildmod
                    rebuildmod.run(self)
                    return
                if self.batch["kind"] in ("motion", "motionfill"):   # 🏃 Motion Presets (2026-11-25)
                    from . import motion_fill as fillmod, motion_make as makemod
                    (makemod if self.batch["kind"] == "motion" else fillmod).run(self)
                    return
                if self.batch["kind"] == "cast":            # 🎲 R1 Design a cast (2026-11-25)
                    from . import cast as castmod
                    castmod.run(self)
                    return
                (batchmod.pictures if self.batch["kind"] == "picture" else batchmod.docs)(self)
                return
            if getattr(self, "capture", False):             # 🎥 capture run (Lab capture C2, 2026-11-25)
                from . import capturerun
                capturerun.run(self)
                return
            if getattr(self, "picture", False):             # 🖼 picture run: its own short path, same safety handling
                picture.run(self)
                return
            if getattr(self, "video", False):               # 🎬 video run (2026-11-24)
                videomod.run(self)
                return
            if getattr(self, "docmode", False):             # 📝 document run (2026-11-24)
                docrun.run(self)
                return
            if not self.steps and artsplit.wanted(self):    # 🎭 game/site/app: art first, the coder gets a plain brief
                artsplit.prepare(self)
                if getattr(self, "split", None) and self.split.get("ok"):
                    self.msgs = msgs = self._start_msgs()
            self._coding = True
            while True:
                self._check_stop()
                a, r = self._replay, None
                self._replay = None
                if a is None:
                    a, r = self._next_action(msgs)
                    if a is None:
                        if self.state != "running":
                            return
                        continue
                self.pending_action = a
                self.bad_row = 0
                self.long_next = False
                res = self.act(a)
                usd = float(r.usd or 0) if r else 0.0
                shown = {k: (v if k not in ("find", "replace") else str(v)[:300]) for k, v in a.items() if k != "content"}
                if "content" in a:
                    shown["bytes"] = len(str(a["content"]).encode())
                step = {**shown, "result": res, "usd": usd}
                ch, self._change = self._change, None
                if ch:                                                # shown to Scott as a diff; ↩ Undo puts `before` back
                    step["diff"] = make_diff(ch[0], ch[1], ch[2])
                    self.undo[len(self.steps) + 1] = ch
                    if not self.is_lane:                      # ⏪ U3.1: a save point after every change step
                        step["save"] = checkpoint.save(self.root, self.project["id"],
                                                       f"step {len(self.steps) + 1} · {a.get('action')} {ch[0]} · run {self.id}")
                self._record(step)
                if res.get("done"):
                    summary = str(a.get("summary") or "")[:1500]   # 2026-11-24: was cut mid-sentence at 500
                    empty = self.empty_module_claim()
                    if empty and self.empty_tries >= 1:              # asked once already: say so plainly, never ✅
                        self.state, self.empty_module = "unproven", empty
                        self.why = (f"⚠️ {empty} was meant to make something, but nothing was made — not counted as done. "
                                    "Its words: " + summary)[:700]
                        return
                    if empty:
                        self.empty_tries += 1
                        res = {"error": f"Not accepted: {empty} is meant to make something, but this run made no file and "
                                        "no picture. Make it now (and check it), or say plainly why it can't be made — "
                                        "then say done."}
                        step["result"] = res
                        msgs.append({"role": "user", "content": "RESULT: " + json.dumps(res, default=str)})
                        continue
                    if self.proof_ok():
                        if self._finish((summary or "✅ Done") if self.changed else ("ℹ️ No files changed. " + summary)[:600]):
                            return
                        res = {"error": "Not accepted: the robot opened the page and it did not work — " + self._robot_words()
                                        + " Fix it, run a check, then say done."}
                        step["result"] = res
                        msgs.append({"role": "user", "content": "RESULT: " + json.dumps(res, default=str)})
                        continue
                    self.refused_done += 1
                    if self.refused_done >= 2 and stepup.climb(self, "said done twice with no passing check"):
                        self.refused_done = 0                        # 🔼 12-02: a stronger model takes over the same work
                        res = {"error": "Not accepted: no check passed after the last change (step "
                                        f"{self.changed}). You are a stronger model taking over this run — read what was "
                                        "done, run a check that exits 0, fix what fails, then say done."}
                        step["result"] = res
                        msgs.append({"role": "user", "content": "RESULT: " + json.dumps(res, default=str)})
                        continue
                    if self.refused_done >= 2:                       # asked twice without a passing check: say so, never ✅
                        self.state = "unproven"
                        self.why = ("⚠️ The model says it finished, but no check passed after its last change. "
                                    "Look before you keep it. Its words: " + summary)[:600]
                        return
                    res = {"error": "Not accepted: no check passed after your last change (step "
                                    f"{self.changed}). Run a check that exits 0 (node --check, python3 -m py_compile, "
                                    "a grep, the test bot), fix what fails, then say done."}
                    step["result"] = res                             # the step card shows the refusal, not "done"
                left_steps = self.step_cap - (len(self.steps) - self.bad)
                msgs.append({"role": "user", "content": "RESULT: " + json.dumps(res, default=str)[:MAX_OUT + 500]
                             + (f"\nNOTE: {left_steps} steps left — run your check now, then say done." if left_steps == 2 else "")})
        except Stopped as e:
            self.state, self.why = "stopped", str(e)
        except SpendBlocked as e:
            # 2026-11-26 run 58e8e0b480: a proven change was left stranded when the money limit (not the step limit) hit
            if not self._cap_finish("The money limit"):
                self.state, self.why = "capped", f"💲 {e}"
        except PrivacyRefused as e:
            self.state, self.why = "refused", f"🔒 {e}"
        except preview.PreviewError as e:
            self.state, self.why = "failed", f"{e.icon} {e.message}"
        except Exception as e:                                        # noqa: BLE001 — report, never crash the Lab
            from . import guide                                       # noqa: PLC0415
            self.state, self.why = "failed", guide.explain(e, where=f"run {self.id} · {self.project.get('name', '')}")
        finally:
            self.live = False
            if getattr(self, "_coding", False) and self.state in ("done", "failed", "unproven"):   # 🏅 Hermes' own record
                stepup.record(self.model, self.state == "done")
            self.save()
            store.autosave(self.project["id"], self.autosave_field, json.dumps(self.view())[:100_000])


BUSY = "A build is already running on this project. Art runs (🖼 🎬 📝) can go alongside — stop the build to start another build."


def art_run(r) -> bool:
    """🖼 picture · 🎬 video · 📝 writing · 🎛 batch of those = an art run. Art runs share a project with anything
    (Scott 2026-11-24: "make pictures while a video renders"); build/code runs stay one at a time per project."""
    return bool(getattr(r, "picture", False) or getattr(r, "video", False) or getattr(r, "docmode", False)
                or getattr(r, "capture", False)
                or getattr(r, "batch", None))


def art_request(task: str, ctypes, batch) -> bool:
    """Same answer as art_run, worked out before a Run exists (no files made)."""
    ids = [t["id"] for t in creation.pick(ctypes)]
    if not ids:
        ids = creation.art_route(picture.picture_words(task), [])
    if creation.picture_mode(ids) or creation.video_mode(ids) or creation.doc_mode(ids) or creation.capture_mode(ids):
        return True
    return bool(batchmod.norm(batch, ids))


def _agent_picture_args(agent, args: dict) -> dict:
    """The agent's own image_make (M2 check 2026-11-27: three unlabelled OpenRouter pictures, $0.027, came from here).
    Local on gandalf first; a paid model only when cfg agent_paid_pictures is on; every call carries lab-agent:<id>."""
    from . import picture_route as R                         # noqa: PLC0415
    args = {**args, "task": f"lab-agent:{agent.project['id']}"}
    paid_ok = bool(agent.cfg.get("agent_paid_pictures"))
    model = str(args.get("model") or "")
    if model.startswith("local/"):
        return args
    if model and paid_ok:
        return args
    ready = R.ready(agent)
    pick = next((m for k in ("plain", "photo", "drawn", "anime") for m in R.ROUTES[k] if m in ready), "")
    if pick:
        return {**args, "model": pick}
    if paid_ok:
        return args
    return {"error": "🏠 The local picture service on gandalf isn't running, and paid pictures for the agent are off "
                     "(agent_paid_pictures). Nothing was sent and nothing was spent."}


class Agents:
    def __init__(self):
        self.runs: dict[str, Run] = {}
        self.lock = threading.Lock()

    def start(self, lab, cfg, project, provider, model, task, step_cap: int | None = None, ask_first: bool = False,
              selftest=None, ctypes=None, batch=None, answers: dict | None = None) -> Run:
        if not task.strip():
            raise ValueError("Tell the agent what to do.")
        with self.lock:
            if not art_request(task, ctypes, batch) and self._build_busy(project["id"]):
                raise ValueError(BUSY)
            run = Run(lab, cfg, project, provider, model, task, step_cap=step_cap, ask_first=ask_first, selftest=selftest,
                      ctypes=ctypes, batch=batch, answers=answers)
            self.runs[run.id] = run
        threading.Thread(target=run.loop, daemon=True, name=f"agent-{run.id}").start()
        return run

    def live(self, pid: str) -> list[dict]:
        """🏃 Every run working on this project right now (art runs can be several), newest first."""
        with self.lock:
            rs = [r for r in self.runs.values() if r.project["id"] == pid and r.state == "running"]
        out = []
        for r in sorted(rs, key=lambda x: getattr(x, "started", 0), reverse=True):
            try:
                sv = r.stage_view()
            except Exception:                                         # noqa: BLE001 — a list row must never fail
                sv = {}
            ids = getattr(r, "ctypes", []) or []
            icon = ("🎛" if getattr(r, "batch", None) else "🎬" if getattr(r, "video", False) else
                    "🖼" if getattr(r, "picture", False) else "📝" if getattr(r, "docmode", False) else "🛠")
            out.append({"id": r.id, "icon": icon, "art": art_run(r), "task": r.task[:70], "ctypes": ids,
                        "stage": f"{sv.get('icon', '')} {sv.get('text', '')}".strip()[:90], "waiting": bool(getattr(r, "question", None)),
                        "usd": round(r.usd, 4), "started": getattr(r, "started", 0)})
        return out

    def _build_busy(self, pid: str, but: str = "") -> bool:
        """A build/code run is running on this project (art runs never count)."""
        return any(x.state == "running" and x.project["id"] == pid and x.id != but and not art_run(x)
                   for x in self.runs.values())

    def more(self, rid: str, n: int | None = None) -> Run:
        """▶ Continue a run that hit its step limit."""
        r = self.get(rid)
        with self.lock:
            if not art_run(r) and self._build_busy(r.project["id"], but=r.id):
                raise ValueError(BUSY)
            r.more(n)
        threading.Thread(target=r.loop, daemon=True, name=f"agent-{r.id}").start()
        return r

    def step_up(self, rid: str) -> Run:
        """🔼 Try a smarter model (Scott, 2026-12-02)."""
        r = self.get(rid)
        with self.lock:
            if r.state != "running" and not art_run(r) and self._build_busy(r.project["id"], but=r.id):
                raise ValueError(BUSY)
            again = r.step_up()
        if again:
            threading.Thread(target=r.loop, daemon=True, name=f"agent-{r.id}").start()
        return r

    def review_fix(self, rid: str) -> Run:
        """🔍 ⭐ Fix these — like ▶ Continue, with the reviewer's gaps as the next message."""
        r = self.get(rid)
        with self.lock:
            if self._build_busy(r.project["id"], but=r.id):
                raise ValueError(BUSY)
            r.review_fix()
        threading.Thread(target=r.loop, daemon=True, name=f"agent-{r.id}").start()
        return r

    def answer(self, rid: str, text: str) -> Run:
        r = self.get(rid)
        r.answer(text)
        if not r.live:                                   # restored after a restart: the answer starts it again
            r.prepare_resume()
            threading.Thread(target=r.loop, daemon=True, name=f"agent-{r.id}").start()
        return r

    def resume(self, rid: str) -> Run:
        """▶ Resume a run the Lab restart caught mid-step."""
        r = self.get(rid)
        with self.lock:
            if r.state != "interrupted" or r.live or r.msgs is None:
                raise ValueError("This run can't be resumed. Start a new one.")
            if not art_run(r) and self._build_busy(r.project["id"], but=r.id):
                raise ValueError(BUSY)
            r.prepare_resume()
        threading.Thread(target=r.loop, daemon=True, name=f"agent-{r.id}").start()
        return r

    def restore(self, lab, cfg: dict, selftest=None) -> int:
        """At Lab start: runs saved in the last day come back (oldest first, so the newest are listed last)."""
        cut = time.time() - RESTORE_WITHIN_S
        files = []
        for f in (config.home() / "projects").glob("*/agent/*.state.json"):
            try:
                if f.stat().st_mtime >= cut:
                    files.append((f.stat().st_mtime, f))
            except OSError:
                pass
        n = 0
        for _, f in sorted(files):
            r = Run.restore(lab, cfg, f, selftest)
            if r and r.id not in self.runs:
                self.runs[r.id] = r
                n += 1
        return n

    def get(self, rid: str) -> Run:
        r = self.runs.get(rid)
        if not r:
            raise KeyError("No such run.")
        return r

    def stop_all(self) -> None:
        for r in self.runs.values():
            r.shutting_down = True                       # keep the saved copy as it was → it comes back next start
            r.stop("⏹ Lab shutting down")

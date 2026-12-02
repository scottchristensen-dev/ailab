"""🧪 Weekly proof (Lab upgrade U6, 2026-12-01 — Scott: "I approve as recommended": Sunday 3 am, $0.50 a week, local first,
🆓 clip only).

Six small jobs, one per lane, run one after another in a fresh project each week, so a break shows up before he needs
that lane. Each has its own pass rule — read from the finished run, never from the model's own words:
  🌐 web      a tiny tap game          → done + 🤖 robot green
  🎮 godot    starter → blue player    → done (godot_check + godot_run ok after the last change; robot not red)
  🖼 picture  lighthouse at sunset     → a picture + 👁 ≥ 80 %
  🎞 clip     🆓 pan-and-zoom of it     → an .mp4 (no AI motion, no GPU wait)
  📖 story    ⚡ Short, stills only     → ≥ 5 of 6 shot pictures
  📝 doc      a one-page basil how-to  → a document file
Results: ~/hermes-data/ailab/_proof/history.jsonl (one row per proof per week) + latest.json (this week vs last).
A proof that passed last week and fails now is a regression: one 📱 ping, a proposed 📓 Craft Book note, and Hermes's
decide collector (ailab_proof) shows it as a ✋ card until it passes again.
Tidy (2026-12-02): after each weekly set, proof projects older than 4 weeks move to <files>/_to_delete/proof/.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import threading
import time
from pathlib import Path

from . import config, store

PROOFS = [
    # live 19:54: the 🎭 art split made two 3 MB sprites and the coder spent its steps keying them → builder proofs skip
    # the art split (they test the builder; 🖼 picture and 📖 story test the art side) and get 30 steps
    {"id": "web", "icon": "🌐", "label": "Web app", "ctypes": ["game"], "rule": "robot", "art": False, "steps": 30,
     "task": "A tiny tap game on one page: a big Start button, then a round dot moves around; tap the dot to score. "
             "Score at the top. Works on a phone and with a mouse. Plain coloured shapes, no pictures. Keep it small."},
    # live 2026-12-01 19:20: the loose wording ran out of 24 steps before any check → exact steps + 30 steps
    {"id": "godot", "icon": "🎮", "label": "Godot game", "ctypes": ["game"], "rule": "godot", "steps": 30, "art": False,
     "task": "Godot game, exact steps, no questions: 1) {\"action\":\"starter\",\"folder\":\"game\"} (if game/project.godot "
             "already exists, use it). 2) In game/main.gd, in _draw_game, change the circle colour to Color(0.2, 0.5, 1.0) "
             "(blue) with one edit. 3) hermes godot_check {}. 4) hermes godot_run {\"seconds\": 3}. 5) hermes godot_shot "
             "{\"at\": [1]}. 6) done. Change nothing else."},
    {"id": "picture", "icon": "🖼", "label": "Picture", "ctypes": ["image"], "rule": "eyes",
     "task": "A lighthouse on a rocky coast at sunset, painted"},
    {"id": "clip", "icon": "🎞", "label": "Clip (🆓 pan-and-zoom)", "ctypes": ["video"], "rule": "video",
     "task": "a slow drift across the lighthouse at sunset", "clip": {"length": "5 seconds", "shape": "Wide (screen)", "path": "free"}},
    {"id": "story", "icon": "📖", "label": "Story (stills)", "ctypes": ["image"], "rule": "stills",
     "task": "a paper boat sails down a rain gutter all the way to the sea",
     "batch": {"story": {"form": "short", "clips": "none", "narrate": False, "new": True}}},
    {"id": "doc", "icon": "📝", "label": "Document", "ctypes": ["text"], "rule": "doc",
     "task": "A one-page how-to: caring for a basil plant on a windowsill. Plain words, short steps."},
]
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DEFAULTS = {"on": True, "day": "sun", "hour": 3, "cap_usd": 0.50, "provider": "openrouter", "model": "deepseek/deepseek-v4.1-flash"}
EYES_MIN = 80
TICK_S = 600
KEEP_WEEKS = 4             # 2026-12-02 (Scott "3"): proof projects older than this move to _to_delete — never rm
_LOCK = threading.Lock()


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **((cfg or {}).get("proof") or {})}


def root() -> Path:
    d = config.files_home() / "_proof"
    d.mkdir(parents=True, exist_ok=True)
    return d


def week_id(now: float | None = None) -> str:
    y, w, _ = dt.date.fromtimestamp(now or time.time()).isocalendar()
    return f"{y}-w{w:02d}"


def history() -> list[dict]:
    f = root() / "history.jsonl"
    out = []
    if f.is_file():
        for ln in f.read_text().splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def _eyes_best(run) -> int | None:
    best = None
    for s in run.steps:
        sc = (s.get("result") or {}).get("score") if s.get("action") == "eyes" else None
        if isinstance(sc, (int, float)):
            best = sc if best is None else max(best, sc)
    for p in getattr(run, "pictures", None) or []:
        sc = (p.get("eyes") or {}).get("score")
        if isinstance(sc, (int, float)):
            best = sc if best is None else max(best, sc)
    return best


def judge(p: dict, run) -> tuple[bool, str]:
    """→ (passed, plain why). Reads the finished run — files, robot, checks — never the model's own words."""
    st, rb = run.state, (run.robot or {})
    rule = p["rule"]
    if rule == "robot":
        ok = st == "done" and rb.get("level") == "green"
        robot_why = " ".join(str(x) for x in (rb.get("why") or []))[:160]
        return ok, ("🤖 robot green" if ok else f"{st} · 🤖 {rb.get('level') or 'did not run'}" + (f" — {robot_why}" if robot_why else ""))
    if rule == "godot":
        tools = {s.get("tool"): (s.get("result") or {}).get("ok") for s in run.steps if s.get("action") == "hermes"}
        ok = st == "done" and tools.get("godot_check") is True and tools.get("godot_run") is True and rb.get("level") != "red"
        return ok, ("godot check + run ok" if ok else f"{st} · check {tools.get('godot_check')} · run {tools.get('godot_run')} · 🤖 {rb.get('level') or '—'}")
    if rule == "eyes":
        sc = _eyes_best(run)
        ok = bool(getattr(run, "pictures", None)) and sc is not None and sc >= EYES_MIN
        return ok, (f"👁 {sc}%" if sc is not None else f"{st} · no 👁 score") + ("" if ok else f" (needs {EYES_MIN})")
    if rule == "video":
        ok = bool(getattr(run, "videos", None))
        return ok, ("clip made" if ok else f"{st} · no clip — {str(run.why)[:120]}")
    if rule == "stills":
        b = getattr(run, "batch", None) or {}
        n = sum(1 for i in b.get("items") or [] if i.get("path"))
        return n >= 5, f"{n} of 6 shot pictures"
    if rule == "doc":
        ok = bool(getattr(run, "docs", None)) or any(str(s.get("path", "")).endswith((".md", ".docx", ".pdf")) and s.get("diff")
                                                    for s in run.steps)
        return ok, ("document made" if ok else f"{st} · no document")
    return False, "unknown rule"


def run_all(app, why: str = "by hand", only: list[str] | None = None, provider: str = "", model: str = "") -> dict:
    """The whole set, one job after another (no GPU fights). Returns this week's rows.
    provider/model (U6.4 Model Scout): try a candidate model instead — rows go to model_checks.jsonl, never into the
    weekly scorecard, and nothing is told (Model Scout decides from the answer)."""
    from . import agent                                              # noqa: PLC0415
    if not _LOCK.acquire(blocking=False):
        return {"ok": False, "message": "A proof run is already going."}
    try:
        s = settings(app.cfg)
        if app.cfg.get("mode") != "connected":
            return {"ok": False, "message": "🔌 The weekly proof needs connected mode (Hermes makes the pictures and checks)."}
        wk = week_id()
        # a clean project every run (live 2026-12-01: a re-run inherited the first run's half-edited game/main.gd and
        # spent its steps on that file's parse error instead of the proof)
        stamp = time.strftime("%a-%H%M").lower()
        trial = bool(model)
        if trial:
            s = {**s, "provider": provider or s["provider"], "model": model}
        pid = f"proof-{wk}-{'model-' if trial else ''}{stamp}"
        project = store.ensure(pid, f"🧪 {'Model check' if trial else 'Weekly proof'} {wk} {stamp}")
        left, rows = float(s["cap_usd"]), []
        for p in PROOFS:
            if only and p["id"] not in only:
                continue
            t0 = time.time()
            row = {"week": wk, "id": p["id"], "icon": p["icon"], "label": p["label"], "at": t0, "why_run": why, "project": pid}
            if left < 0.02:
                rows.append({**row, "ok": None, "why": f"skipped — the ${s['cap_usd']:.2f} weekly cap is used up", "usd": 0.0, "secs": 0})
                continue
            try:
                answers = None
                if p.get("clip"):
                    from . import recipes, video                         # noqa: PLC0415
                    answers = recipes.clip_answers(p["clip"], video.all_paths())
                r = agent.Run(app.lab, app.cfg, project, s["provider"], s["model"], p["task"], ctypes=p["ctypes"],
                              batch=_batch(p, app), answers=answers, selftest=getattr(app, "_play_test", None),
                              cap_usd=round(left, 4), step_cap=p.get("steps"))
                r.is_proof = True
                if p.get("art") is False:                           # 🎭 no art split: plain shapes, the builder alone
                    r.split = {"ok": False, "why": "weekly proof — builder only, no art split"}
                r.loop()
                ok, why_ = judge(p, r)
                left -= float(r.usd or 0)
                rows.append({**row, "ok": ok, "why": why_, "usd": round(float(r.usd or 0), 4), "secs": int(time.time() - t0),
                             "run": r.id, "state": r.state, "model": f"{s['provider']}/{s['model']}",
                             # a failure carries its last steps, so the scorecard says what happened (no log digging)
                             **({} if ok else {"tail": [f"{x.get('action')}{(' ' + str(x.get('tool') or x.get('path') or '')).rstrip()}: "
                                                         f"{str(x.get('why') or '')[:90]}"
                                                         + (f" ✗ {str((x.get('result') or {}).get('error'))[:90]}" if (x.get('result') or {}).get('error') else "")
                                                         for x in r.steps[-6:]]})})
            except Exception as e:                                       # noqa: BLE001 — one broken lane never stops the rest
                rows.append({**row, "ok": False, "why": f"crashed: {type(e).__name__}: {str(e)[:160]}", "usd": 0.0,
                             "secs": int(time.time() - t0)})
        if trial:
            with open(root() / "model_checks.jsonl", "a") as fh:
                for r in rows:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            return {"ok": True, "week": wk, "rows": rows, "model": f"{s['provider']}/{s['model']}",
                    "passed": all(r.get("ok") is True for r in rows)}
        _save(rows)
        return {"ok": True, "week": wk, "rows": rows, **summary()}
    finally:
        _LOCK.release()


def _batch(p: dict, app):
    if not p.get("batch"):
        return None
    from . import batch as B                                            # noqa: PLC0415
    return B.norm(p["batch"], p["ctypes"])


def _save(rows: list[dict]) -> None:
    with open(root() / "history.jsonl", "a") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    s = summary()
    (root() / "latest.json").write_text(json.dumps(s, indent=2, ensure_ascii=False))
    reg = s.get("regressions") or []
    if reg:
        _tell(reg, s["week"])


def summary() -> dict:
    """This week vs last week, per proof: ✅ / ❌ / ⏭, and the regressions (passed last time, fails now)."""
    rows = history()
    weeks = sorted({r["week"] for r in rows})
    by = {}
    for r in rows:                                                      # last row of a proof in a week wins (a re-run)
        by[(r["week"], r["id"])] = r
    cur = weeks[-1] if weeks else ""
    prev = weeks[-2] if len(weeks) > 1 else ""
    table, regressions = [], []
    for p in PROOFS:
        now, before = by.get((cur, p["id"])), by.get((prev, p["id"]))
        hist = [by.get((w, p["id"]), {}).get("ok") for w in weeks[-8:]]
        table.append({"id": p["id"], "icon": p["icon"], "label": p["label"], "now": now, "before": before, "last8": hist})
        if now and now.get("ok") is False and before and before.get("ok") is True:
            regressions.append({"id": p["id"], "label": p["label"], "why": now.get("why", ""), "was": before.get("why", "")})
    return {"week": cur, "previous": prev, "table": table, "regressions": regressions,
            "usd_week": round(sum(float(r.get("usd") or 0) for r in rows if r["week"] == cur), 4), "weeks": weeks[-8:]}


def _tell(reg: list[dict], wk: str) -> None:
    """📱 one ping + a proposed 📓 note per regression (the ✋ card comes from Hermes's decide collector)."""
    try:
        from . import notify                                             # noqa: PLC0415
        notify.send("🧪 Weekly proof: something broke", f"{wk}: " + " · ".join(f"{x['label']} — {x['why']}" for x in reg)[:400])
    except Exception:                                                    # noqa: BLE001
        pass
    try:
        from . import craft                                              # noqa: PLC0415
        kinds = {"web": "build", "godot": "build", "picture": "picture", "clip": "video", "story": "story", "doc": "doc"}
        for x in reg:
            craft.add({"kind": kinds.get(x["id"], "any"), "do": f"Find why the weekly {x['label']} proof broke: {x['why']}"[:300],
                       "why": f"weekly proof {wk}: passed before ({x['was']}), fails now"}, source="proof", status="proposed")
    except Exception:                                                    # noqa: BLE001
        pass


def due(cfg: dict, now: float | None = None) -> bool:
    s = settings(cfg)
    if not s.get("on"):
        return False
    t = dt.datetime.fromtimestamp(now or time.time())
    if DAYS[t.weekday()] != str(s["day"])[:3].lower() or not (int(s["hour"]) <= t.hour < int(s["hour"]) + 2):
        return False
    wk = week_id(now)
    return not any(r.get("week") == wk and r.get("why_run") == "weekly" for r in history())


def tidy(now: float | None = None, keep_weeks: int = KEEP_WEEKS) -> list[str]:
    """Move proof projects (proof-<YYYY>-w<NN>…) older than keep_weeks into <files>/_to_delete/proof/ and drop them
    from the projects list. Nothing is deleted — Scott empties _to_delete himself. Returns the moved ids."""
    today = dt.date.fromtimestamp(now or time.time())
    home, moved = config.files_home(), []
    ids = {p["id"] for p in store.projects()} | ({d.name for d in home.iterdir() if d.is_dir()} if home.is_dir() else set())
    for pid in sorted(ids):
        m = re.fullmatch(r"proof-(\d{4})-w(\d{2})(?:-.*)?", pid)
        if not m:
            continue
        try:
            start = dt.date.fromisocalendar(int(m[1]), int(m[2]), 1)
        except ValueError:
            continue
        if (today - start).days < keep_weeks * 7:
            continue
        src = home / pid
        if src.is_dir():
            dst = home / "_to_delete" / "proof" / pid
            if dst.exists():
                dst = dst.with_name(f"{pid}-{int(time.time())}")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
        moved.append(pid)
    store.forget(set(moved))
    return moved


class Weekly(threading.Thread):
    """Checks every 10 minutes; runs the set once in the chosen 2-hour window. Waits while one of Scott's runs is live."""

    def __init__(self, app):
        super().__init__(daemon=True, name="weekly-proof")
        self.app = app

    def run(self) -> None:
        while True:
            try:
                busy = any(getattr(r, "live", False) and r.state == "running" for r in list(self.app.agents.runs.values()))
                if not busy and due(self.app.cfg):
                    run_all(self.app, why="weekly")
                    tidy()                                                # once a week, right after the set
            except Exception:                                             # noqa: BLE001 — never kill the Lab
                pass
            time.sleep(TICK_S)

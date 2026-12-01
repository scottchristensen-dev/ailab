"""🔍 Second look (Lab upgrade U3.3, 2026-12-01): when a build says done, a different model reads the plan + what changed.

One local call (qwen3.5:9b on gandalf, $0). Clear → "no gaps". Gaps → the run shows them with ⭐ Fix these / ✓ Accept anyway.
Down, unsure, nothing changed → None: a build is never held up by the reviewer.
Also writes the run's plan file (<run>.plan.md beside its log): goal, modules ✅/🔨/⏳, changes, last proof — kept per run."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import checkpoint

MODEL = "qwen3.5:9b"
ASK = ("You check a finished software build for Scott. You get the plan (what was asked) and the diff (what changed).\n"
       "List only REAL problems: a part of the plan that is missing, code that is clearly broken or unfinished, or a change that "
       "contradicts the task. Not style, not nice-to-haves. At most 4, each one short plain sentence a non-coder understands.\n"
       'Reply with JSON only: {"ok": true, "gaps": []} or {"ok": false, "gaps": ["..."]}')
ICON = {"done": "✅", "doing": "🔨", "left": "⏳"}


def plan_file(run) -> Path:
    return Path(run.log).with_suffix(".plan.md")


def write_plan(run) -> str:
    """The run's plan as a small markdown file — rewritten whole on every step, never raises."""
    try:
        lines = [f"# Plan — run {run.id}", "", "## Goal", run.task[:3000], ""]
        pv = run.plan_view()
        if pv:
            lines += ["## Modules"] + [f"- {ICON.get(m['state'], '⏳')} {m['module']}" for m in pv] + [""]
        ch = [s for s in run.steps if s.get("action") in ("write", "edit") and s.get("diff")]
        if ch:
            lines += ["## Changes"] + [f"- step {s['n']}: {s['action']} {s.get('path', '')}" + (" (undone)" if s.get("undone") else "")
                                       for s in ch] + [""]
        lines += ["## State", f"{run.state} — {str(run.why or '')[:400]}",
                  f"Proof: {'a check passed after the last change' if run.proof_ok() else 'no passing check after the last change'}"]
        rv = getattr(run, "review", None)
        if rv and rv.get("gaps"):
            lines += ["", "## Second look found"] + [f"- {g}" for g in rv["gaps"]]
        text = "\n".join(lines) + "\n"
        plan_file(run).write_text(text)
        return text
    except Exception:                                            # noqa: BLE001
        return ""


def _parse(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None
    gaps = [str(g).strip()[:240] for g in (d.get("gaps") or []) if str(g).strip()][:4]
    if not isinstance(d.get("ok"), bool):
        return None
    return {"ok": bool(d["ok"]) and not gaps, "gaps": gaps}


def look(run, model: str = "") -> dict | None:
    """→ {ok, gaps, model, at} or None (nothing to look at, reviewer down, reply unreadable)."""
    d = checkpoint.diff(run.root, run.project["id"], getattr(run, "save_start", ""))
    if not d.strip() or " changed" not in d:
        return None
    plan = write_plan(run) or run.task
    model = model or run.cfg.get("review_model") or MODEL
    try:
        r = run.lab.chat(run.project, "ollama", model, [{"role": "system", "content": ASK},
                                                        {"role": "user", "content": f"PLAN\n{plan[:6000]}\n\nDIFF\n{d}"}], 600,
                         task="second look")
    except Exception:                                            # noqa: BLE001 — reviewer down → the build is not held up
        return None
    out = _parse(getattr(r, "text", "") or "")
    if out is None:
        return None
    return {**out, "model": model, "at": time.time()}

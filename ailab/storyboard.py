"""🎞 Storyboard before money (Lab upgrade U5.1, 2026-12-01).

Every video run shows its pictures first and waits for a tap before any clip is made — clips are the slow (🏠 up to an
hour each) or paid (Venice / ☁️) part. One card: ✅ make the clips ⭐ · 🔁 remake one shot · 🖼 stop at the pictures.
Used by 📖 Story (all shots) and 🎬 video runs (the first frame). Asked only when ❓ Ask me first is on (the page's
default) and cfg "storyboard" isn't false; Night/Day lanes never stop here. Answers are kept per round, so a Lab restart
never asks the same round twice.
"""
from __future__ import annotations

from typing import Callable

GO, STOP = "✅ Make the clips", "🖼 Stop at the pictures"
GO_ONE, AGAIN, KEEP = "✅ Bring it to life", "🔁 Make another first picture", "🖼 Keep the picture only"
MAX_ROUNDS = 6
MAX_REDO_CHOICES = 8


def wanted(run) -> bool:
    return bool(getattr(run, "ask_first", False)) and (getattr(run, "cfg", None) or {}).get("storyboard", True) is not False \
        and not getattr(run, "is_lane", False)


def gate(run, key: str, shots, redo: Callable[[int], None]) -> bool:
    """shots: [{k, still (rel path or "")}] or a function giving that list now (it changes after a remake)
    → True = make the clips, False = stop at the pictures. redo(k) remakes shot k's picture, then the board is asked again."""
    from . import makers, picture                                   # noqa: PLC0415
    now = shots if callable(shots) else (lambda: shots)
    if not wanted(run) or not now():
        return True
    for rnd in range(MAX_ROUNDS):
        shots = now()
        have = [s for s in shots if s.get("still")]
        if not have:
            return False
        redo_choices = [f"🔁 Remake shot {s['k'] + 1}" for s in shots][:MAX_REDO_CHOICES]
        picture.stage(run, "🎞", f"Storyboard ready — {len(have)} of {len(shots)} pictures. Your tap before any clip is made")
        q = (f"🎞 Storyboard: {len(have)} picture(s). Clips are the slow / paid part — make them from these?"
             + ("" if len(have) == len(shots) else f" ({len(shots) - len(have)} shot(s) have no picture and are left out.)"))
        ans = makers.ask(run, f"{key}-board-{rnd}", [{"q": q, "choices": [GO, *redo_choices, STOP], "best": 0,
                                                      "why": "look at the pictures first — nothing is spent before this",
                                                      "pics": [{"path": s["still"], "label": f"shot {s['k'] + 1}"} for s in have][:MAX_REDO_CHOICES]}],
                         always=True)
        pick = next(iter(ans.values()), GO)
        if pick == STOP:
            run._record({"action": "board", "why": "🎞 Storyboard: you stopped at the pictures — no clips made", "result": {}, "usd": 0.0})
            return False
        if pick.startswith("🔁 Remake shot "):
            k = int(pick.rsplit(" ", 1)[1]) - 1
            run._record({"action": "board", "why": f"🎞 Storyboard: remaking shot {k + 1}", "result": {"redo": k}, "usd": 0.0})
            redo(k)
            continue
        run._record({"action": "board", "why": f"🎞 Storyboard approved — {len(have)} clip(s) next", "result": {}, "usd": 0.0})
        return True
    return True


def first_frame(run, key: str, make: Callable[[], str]) -> str:
    """🎬 single-clip runs: make() → rel path of a first picture ("" = failed). Shows it, waits for ✅ / 🔁 / 🖼.
    → the rel path to bring to life, or "" when Scott stops at the picture."""
    from . import makers, picture                                   # noqa: PLC0415
    rel = make()
    if not rel or not wanted(run):
        return rel
    for rnd in range(MAX_ROUNDS):
        picture.stage(run, "🎞", "First frame ready — your tap before the clip is made")
        ans = makers.ask(run, f"{key}-frame-{rnd}", [{"q": "🎞 The first frame — bring it to life?",
                                                      "choices": [GO_ONE, AGAIN, KEEP], "best": 0,
                                                      "why": "the clip is the slow / paid part — check the picture first",
                                                      "pics": [{"path": rel, "label": "first frame"}]}],
                         always=True)
        pick = next(iter(ans.values()), GO_ONE)
        if pick in (KEEP, STOP):
            run._record({"action": "board", "why": "🎞 You kept the picture only — no clip made", "result": {"path": rel}, "usd": 0.0})
            return ""
        if pick == AGAIN:
            run._record({"action": "board", "why": "🎞 Making another first picture", "result": {"was": rel}, "usd": 0.0})
            new = make()
            rel = new or rel
            continue
        run._record({"action": "board", "why": "🎞 First frame approved — making the clip", "result": {"path": rel}, "usd": 0.0})
        return rel
    return rel

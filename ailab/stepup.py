"""🔼 Step-up for Lab runs (Scott 2026-12-02: "a way to push to more expensive models when needed").

A run starts on its model (⭐ default). When it needs more it climbs one step on Hermes' ladder (forge/modelscout/ladder.py,
filled weekly by Model Scout): 🔼 step-up, then 🏆 top. Climbs happen when the model sends BAD_ROW_MAX unreadable replies,
or says "done" twice with no passing check, or Scott taps 🔼 Try a smarter model. At most MAX_CLIMBS per run; the run's
own $ cap still applies. Each finished coding run feeds Hermes' own record (passed / failed) that the ranking uses.
No Hermes on the path → no ladder: runs behave exactly as before."""
from __future__ import annotations

MAX_CLIMBS = 2


def _ld():
    import os  # noqa: PLC0415
    if os.environ.get("AILAB_NO_LADDER"):                     # the test suite (conftest) — never Scott's real record
        return None
    import sys  # noqa: PLC0415
    from pathlib import Path  # noqa: PLC0415
    hp = os.environ.get("HERMES_DIR") or str(Path.home() / "hermes")   # the Lab service has no ~/hermes on its path (12-02 live)
    if Path(hp, "forge").is_dir() and hp not in sys.path:
        sys.path.insert(0, hp)
    try:
        from forge.modelscout import ladder as LD  # noqa: PLC0415
        return LD
    except Exception:  # noqa: BLE001
        return None


def short(m: str) -> str:
    return str(m or "").split("/")[-1]


def steps(provider: str, model: str) -> tuple[str, list[str]]:
    LD = _ld()
    if LD is None:
        return "", [model]
    try:
        return LD.find(provider, model)
    except Exception:  # noqa: BLE001
        return "", [model]


def next_model(provider: str, model: str) -> str:
    _sid, st = steps(provider, model)
    i = st.index(model) if model in st else 0
    return st[i + 1] if i + 1 < len(st) else ""


def climb(run, why: str, by_scott: bool = False) -> str:
    """Move the run one step up. → the new model, or '' when there is no higher step / climbs are used up."""
    if not by_scott and getattr(run, "climbs", 0) >= MAX_CLIMBS:
        return ""
    sid, st = steps(run.provider, run.model)
    i = st.index(run.model) if run.model in st else 0
    if i + 1 >= len(st):
        return ""
    old, new = run.model, st[i + 1]
    run.model = new
    run.climbs = getattr(run, "climbs", 0) + 1
    run.climb_log = (getattr(run, "climb_log", None) or []) + [{"from": old, "to": new, "why": why, "step": i + 1}]
    LD = _ld()
    try:
        if LD is not None:
            LD.log_climb(sid or f"{run.provider}:{old}", old, new, i + 1, why, usd=getattr(run, "usd", None))
    except Exception:  # noqa: BLE001
        pass
    icon = "🏆" if i + 1 >= 2 else "🔼"
    try:
        run._record({"action": "climb", "why": f"{icon} {why} — trying a stronger model: {short(old)} → {short(new)}",
                     "result": {"from": old, "to": new, "step": i + 1}, "usd": 0.0})
    except Exception:  # noqa: BLE001
        pass
    return new


def record(model: str, ok: bool) -> None:
    LD = _ld()
    if LD is None or not model:
        return
    try:
        LD.record(model, ok)
    except Exception:  # noqa: BLE001
        pass

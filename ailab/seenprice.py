"""💲 Seen prices (2026-11-26): what a model has REALLY cost per token, learned from priced replies.

A model with no price on file is estimated at the provider fallback ($15/$75 per Mtok — Opus level). For a Venice
model that is ~24× its real cost, so a 🔓 build hit its $0.50 run cap after $0.02 of real spend (run 58e8e0b480).
When a model has a seen rate, the estimate uses it × MARGIN instead. Nothing is guessed: no seen rate = fallback."""
from __future__ import annotations

import json
import threading

from . import config

MARGIN = 4.0          # the seen rate is a blend of in + out; output can cost ~4× input, so this covers an all-output call
MIN_TOKENS = 1000     # one tiny reply isn't a rate yet
_lock = threading.Lock()


def _f():
    return config.home() / "seen_prices.json"


def _load() -> dict:
    try:
        return json.loads(_f().read_text())
    except (OSError, ValueError):
        return {}


def record(provider: str, model: str, usd: float, tokens_in: int, tokens_out: int) -> None:
    tok = int(tokens_in or 0) + int(tokens_out or 0)
    if not usd or usd <= 0 or tok <= 0:
        return
    with _lock:
        d = _load()
        e = d.setdefault(f"{provider}:{model}", {"usd": 0.0, "tok": 0, "n": 0})
        if e["n"] >= 50:                                   # keep it recent: halve the old weight
            e["usd"], e["tok"], e["n"] = e["usd"] / 2, e["tok"] // 2, e["n"] // 2
        e["usd"] = round(e["usd"] + float(usd), 8)
        e["tok"] += tok
        e["n"] += 1
        config.home().mkdir(parents=True, exist_ok=True)
        _f().write_text(json.dumps(d, indent=1))


def rate(provider: str, model: str) -> float | None:
    """USD per token (blended), or None when this model hasn't been seen enough."""
    e = _load().get(f"{provider}:{model}")
    if not e or e.get("tok", 0) < MIN_TOKENS or e.get("usd", 0) <= 0:
        return None
    return e["usd"] / e["tok"]


def estimate(provider: str, model: str, messages: list[dict], max_tokens: int) -> float | None:
    r = rate(provider, model)
    if r is None:
        return None
    chars = sum(len(str(m.get("content", ""))) for m in messages)
    return round((chars / 3.5 + max_tokens) * r * MARGIN, 6)

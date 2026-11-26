"""🧠 Brains for the 💬 Lab chat (Scott 2026-11-26): pick the TYPE first, then the STRENGTH.

  🔒 controlled   — Claude / Grok / Llama (the maker's limits stay on)
  🔓 uncontrolled — abliterated Qwen Coder / DeepSeek, Venice, Dolphin, abliterated Llama / Mistral variants

Each type has ⚡ quick · 💪 strong · 🧠 strongest. A slot lists candidates in order; the first one that is really there
(key + model id on the live list, or the program on gandalf) is used, the rest are swaps. Model ids are matched by
pattern against the LIVE lists, never trusted from this file — ids drift.

Perchance AI has no public API (website-only generator), so it can't be a chat brain — left out on purpose.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
from pathlib import Path

from . import config

TYPES = {"controlled": ("🔒", "Controlled"), "uncontrolled": ("🔓", "Uncontrolled")}
STRENGTHS = {"quick": ("⚡", "Quick"), "strong": ("💪", "Strong"), "strongest": ("🧠", "Strongest")}

# engine "cc" = Claude Code in the background (plan login, real edits in ~/ailab). engine "lab" = a Lab model: it talks,
# and builds through a Lab agent run whose changes wait for ✅ Review + 🛡 Guard.
SLOTS: dict[tuple[str, str], list[dict]] = {
    ("controlled", "quick"): [
        {"engine": "lab", "provider": "ollama", "match": r"^llama3(\.\d)?:", "name": "Llama 3 (gandalf)"},
        {"engine": "lab", "provider": "openrouter", "match": r"^meta-llama/llama-3\.3-70b-instruct$", "name": "Llama 3.3 70B"},
        {"engine": "lab", "provider": "openrouter", "match": r"^meta-llama/llama-4", "name": "Llama 4"},
        {"engine": "lab", "provider": "ollama", "match": r"^qwen3(\.\d)?:\d+b", "name": "Qwen 3.5 (gandalf)"},
    ],
    ("controlled", "strong"): [
        {"engine": "lab", "provider": "openrouter", "match": r"^x-ai/grok-code", "name": "Grok Code"},
        {"engine": "lab", "provider": "openrouter", "match": r"^x-ai/grok-4", "name": "Grok 4"},
        {"engine": "lab", "provider": "openrouter", "match": r"^x-ai/grok-", "name": "Grok"},
        {"engine": "lab", "provider": "openrouter", "match": r"^qwen/qwen3\.\d+-max", "name": "Qwen Max"},
        {"engine": "lab", "provider": "openrouter", "match": r"^deepseek/deepseek-v4", "name": "DeepSeek v4"},
    ],
    ("controlled", "strongest"): [
        {"engine": "cc", "provider": "claude-code", "match": "", "name": "Claude Code"},
    ],
    ("uncontrolled", "quick"): [
        {"engine": "lab", "provider": "ollama", "match": r"^dolphin3", "name": "Dolphin 3 (gandalf)"},
        {"engine": "lab", "provider": "venice", "match": r"^olafangensan-glm-4\.7-flash-heretic$", "name": "GLM Heretic"},
        {"engine": "lab", "provider": "venice", "match": r"^glm-5-3-flash-uncensored$", "name": "GLM 5.3 Flash uncensored"},
    ],
    ("uncontrolled", "strong"): [
        {"engine": "lab", "provider": "ollama", "match": r"(qwen.*coder.*abliterat|abliterat.*qwen.*coder)", "name": "Qwen Coder abliterated (gandalf)"},
        {"engine": "lab", "provider": "venice", "match": r"^deepseek-v4-1-flash-uncensored$", "name": "DeepSeek v4.1 uncensored"},
        {"engine": "lab", "provider": "openrouter", "match": r"dolphin.*mistral|mistral.*dolphin", "name": "Dolphin Mistral"},
    ],
    ("uncontrolled", "strongest"): [
        {"engine": "lab", "provider": "venice", "match": r"^qwen-3-6-plus$", "name": "Qwen 3.6 Plus uncensored"},
        {"engine": "lab", "provider": "venice", "match": r"^abliteration-abliterated-model-large-flash$", "name": "Large abliterated"},
        {"engine": "lab", "provider": "ollama", "match": r"abliterat.*(llama|mistral)|(llama|mistral).*abliterat", "name": "Abliterated Llama/Mistral (gandalf)"},
    ],
}
NO_TOOLS_RX = re.compile(r"^venice/uncensored$|^venice-uncensored(-1-2)?$|role-play")   # roster: "NO tool calling"
CACHE_S = 600
_cache: dict = {"at": 0.0, "lists": {}}
_lock = threading.Lock()


def claude_bin() -> str:
    path = os.pathsep.join([str(Path.home() / ".npm-global/bin"), str(Path.home() / ".local/bin"), "/usr/local/bin",
                            os.environ.get("PATH", "")])
    return shutil.which("claude", path=path) or ""


def _proofs_f() -> Path:
    return config.home() / "brain_proofs.json"


def proofs() -> dict:
    try:
        return json.loads(_proofs_f().read_text())
    except (OSError, ValueError):
        return {}


def prove(key: str, ok: bool, note: str = "") -> dict:
    d = proofs()
    d[key] = {"ok": bool(ok), "note": note[:200], "at": time.strftime("%Y-%m-%d %H:%M")}
    config.home().mkdir(parents=True, exist_ok=True)
    _proofs_f().write_text(json.dumps(d, indent=1))
    return d[key]


def _ids(lab, provider: str, lists: dict) -> list[str] | None:
    """Live model ids for a provider, or None when the provider isn't usable (no key / off / not running)."""
    if provider in lists:
        return lists[provider]
    try:
        from . import roster
        try:                                                  # gandalf's own models: always the fresh list (cheap, local)
            r = lab.list_models(provider, {}, refresh=True) if provider == "ollama" else lab.list_models(provider, {})
        except TypeError:
            r = lab.list_models(provider, {})
        raw = [str(m.get("id")) for m in r.get("models", []) if m.get("id")]
        # the same list the Lab's model picker offers (live ids + the roster's checked ones + config extras)
        ids = roster.arrange(provider, raw, r.get("source") != "hermes",
                             ((getattr(lab, "cfg", None) or {}).get("extra_models") or {}).get(provider))[0]
        if r.get("has_key") is False:
            ids = None
    except Exception:                                         # noqa: BLE001 — a dead provider = that slot falls through
        ids = None
    lists[provider] = ids
    return ids


def _badges(c: dict, mid: str) -> dict:
    local = c["provider"] in ("ollama", "claude-code")
    key = f"{c['provider']}:{mid}"
    pf = proofs()
    pr = pf.get(key)                                  # 🔨 build proof (a real code change landed)
    tk = pf.get(key + ":talk")                         # 🧪 probe proof — the server writes "<id>:talk" (fix 2026-11-26)
    talk = "✔" if c["engine"] == "cc" else ("✔" if tk["ok"] else "✖") if tk else "❔"
    if c["engine"] == "cc":
        code = "✔"
    elif NO_TOOLS_RX.search(mid):
        code = "✖"
    elif pr:
        code = "✔" if pr["ok"] else "✖"
    else:
        code = "❔"
    cost = "plan" if c["provider"] == "claude-code" else "free" if c["provider"] == "ollama" else "$"
    return {"where": "🏠" if local else "🌐", "code": code, "cost": cost, "proof": pr, "talk": talk, "talk_proof": tk}


def catalog(lab, refresh: bool = False) -> dict:
    """{type: {strength: {pick, swaps[], missing[]}}} — only brains that are really there are pickable."""
    with _lock:
        if refresh or time.time() - _cache["at"] > CACHE_S:
            _cache["lists"], _cache["at"] = {}, time.time()
        lists = _cache["lists"]
    out: dict = {}
    for (ty, st), cands in SLOTS.items():
        found, missing = [], []
        for c in cands:
            if c["engine"] == "cc":
                b = claude_bin()
                (found if b else missing).append({**c, "model": "claude-code", "id": "cc", **_badges(c, "claude-code")}
                                                 if b else {"name": c["name"], "why": "claude isn't installed where the Lab looks"})
                continue
            ids = _ids(lab, c["provider"], lists)
            if ids is None:
                missing.append({"name": c["name"], "why": f"{c['provider']} isn't set up (key or program)"})
                continue
            hit = next((i for i in ids if re.search(c["match"], i, re.I)), "")
            if not hit:
                missing.append({"name": c["name"], "why": f"not on {c['provider']}'s live list"})
                continue
            found.append({**c, "model": hit, "id": f"{c['provider']}:{hit}", **_badges(c, hit)})
        out.setdefault(ty, {})[st] = {"pick": found[0] if found else None, "swaps": found[1:], "missing": missing}
    return {"types": TYPES, "strengths": STRENGTHS, "slots": out}


def find(lab, bid: str) -> dict:
    """A brain by id ("cc" or "provider:model") — must still be on the catalog."""
    for ty, row in catalog(lab)["slots"].items():
        for st, slot in row.items():
            for b in ([slot["pick"]] if slot["pick"] else []) + slot["swaps"]:
                if b["id"] == bid:
                    return {**b, "type": ty, "strength": st}
    raise ValueError("That brain isn't available right now — pick another.")

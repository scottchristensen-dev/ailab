"""🧭 One media router (Creator Studio P3, 2026-12-02 — decisions 9 + 10, Gate 2 passed).

The AI Lab owns this file; Hermes imports it from ~/ailab (same machine, plain function calls — no HTTP round trip,
so a Lab → Hermes image_make call can't deadlock waiting for itself). Pure Python, no Lab or Hermes imports at the top.

What it decides, for pictures · video · sound:
  * catalog rows → one shape: {id, kind, provider, side, content, usd, fits, name}
  * plan()      → auto pick + alternates + a recommendation (cost, why); content rules are a hard filter
  * allowed()   → the content rules (provider AUPs + folders)
  * check()     → spend tiers: ≤ $1 a job runs straight through; more → ask. A Production (until P4: the project /
                  session key) may spend $5 counting its queue (queued + running + done); past that → ask.
                  A model with no live price is `unknown` → never runs without an ask. Scott alone raises a limit.

Content rules (Scott's outline, decision 9):
  fal = SFW only · Venice = permissive · OpenRouter / Hugging Face / xAI = mainstream (their AUP) · local = anything.
  🧸 Kids folder → never an uncensored provider or model (refused, not asked).
  🔒 Private folder → local or a permissive provider only (mainstream clouds keep logs and enforce their AUP).

Files: $HERMES_DATA/router/spend.json (ledger, limits, used approvals)."""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

JOB_USD = 1.00            # decision 10: over this per job → ask
PRODUCTION_USD = 5.00     # decision 10: over this per Production (queue counted) → ask
KEEP_S = 30 * 86400       # ledger rows older than this drop out of the Production total
PROVIDERS = {             # provider → content class (its own AUP)
    "local": "any", "localmusic": "any", "venice": "permissive", "aimlapi": "permissive",   # aimlapi 2026-12-06: uncensored Qwen4 trial
    "fal": "sfw", "openrouter": "sfw", "hf": "sfw", "xai": "sfw", "grok": "sfw",
}
UNCENSORED = ("any", "permissive")
_LOCK = threading.Lock()


class RouterError(ValueError):
    pass


# ── catalog ─────────────────────────────────────────────────────────────────────────────────────────────────────
def provider_of(model: str) -> str:
    m = str(model or "").lower()
    head = m.split("/", 1)[0] if "/" in m else ""
    if head in PROVIDERS:
        return head
    if head in ("x-ai",):
        return "xai"
    return "openrouter"                                   # OpenRouter ids are vendor/model


def row(r: dict, kind: str = "picture") -> dict:
    """Any caller's model row → the router's shape. usd None = unknown (never a guessed price)."""
    mid = str(r.get("id") or r.get("model") or "")
    prov = str(r.get("provider") or provider_of(mid))
    usd = r.get("usd")
    if usd is None:
        usd = r.get("usd_per_image", r.get("usd_per_clip", r.get("usd_per_second")))
    try:
        usd = None if usd is None else round(float(usd), 4)
    except (TypeError, ValueError):
        usd = None
    side = "local" if prov in ("local", "localmusic") else "cloud"
    if side == "local":
        usd = 0.0
    elif usd == 0:                                       # cloud is never free here (:free is filtered out) — a $0 is a
        usd = None                                       # price guess that rounded away → unknown → ask, never auto-spend
    content = "permissive" if r.get("uncensored") and prov not in ("local", "localmusic") else PROVIDERS.get(prov, "sfw")
    if side == "local":
        content = "any"
    return {"id": mid, "kind": str(r.get("kind") or kind), "provider": prov, "side": side, "content": content,
            "usd": usd, "fits": bool(r.get("fits", True)), "name": str(r.get("name") or mid.split("/")[-1])[:80],
            "has_key": r.get("has_key", True)}


# ── content rules ───────────────────────────────────────────────────────────────────────────────────────────────
def folder_flag(folder: str) -> str:
    """'kids' / 'private' / 'tests' / '' from a Content tree path like 'kids/drawings' or a flag word."""
    top = str(folder or "").strip().strip("/").lower().split("/", 1)[0]
    return top if top in ("kids", "private", "tests") else ""


def allowed(r: dict, folder: str = "") -> tuple[bool, str]:
    r = r if "content" in r else row(r)
    f = folder_flag(folder)
    if f == "kids" and r["content"] in UNCENSORED:
        return False, f"🧸 Kids folder: {r['name']} is an uncensored {'local model' if r['side'] == 'local' else 'provider'} — never used for kids."
    if f == "private" and r["side"] == "cloud" and r["content"] == "sfw":
        return False, f"🔒 Private folder: {r['provider']} is a mainstream cloud (keeps logs, enforces its rules) — local or Venice only."
    return True, ""


def sfw_only(r: dict) -> bool:
    """True when the provider takes SFW work only (fal) — callers send no adult wording there."""
    return (r if "provider" in r else row(r))["provider"] == "fal"


# ── plan ────────────────────────────────────────────────────────────────────────────────────────────────────────
def plan(kind: str, rows: list[dict], *, folder: str = "", first: str = "local", prefer: list[str] | None = None,
         production: str = "", pinned: str = "") -> dict:
    """→ {pick, alternates[], recommendation{usd, why}, refused[{id, why}], kind}. `prefer` = ids in the caller's own
    order (a Look's ladder); `pinned` = Scott's manual pick (still content-checked, never spend-skipped)."""
    rs, refused = [], []
    for r in (row(x, kind) for x in rows or []):
        if not r["id"] or not r["fits"] or r.get("has_key") is False:
            continue
        ok, why = allowed(r, folder)
        (rs if ok else refused).append(r if ok else {"id": r["id"], "why": why})
    if pinned:
        p = next((r for r in rs if r["id"] == pinned), None)
        if p is None:
            why = next((x["why"] for x in refused if x["id"] == pinned), f"{pinned} isn't available right now.")
            return {"kind": kind, "pick": None, "alternates": [], "refused": refused, "recommendation": {"usd": None, "why": why}}
        return {"kind": kind, "pick": p, "alternates": [r for r in rs if r["id"] != pinned][:4], "refused": refused,
                "recommendation": {"usd": p["usd"], "why": "Your pick. " + _cost_words(p)}}
    order = {m: i for i, m in enumerate(prefer or [])}

    def key(r: dict):
        loc = 0 if (r["side"] == "local") == (first != "venice") else 1
        return (order.get(r["id"], 999), loc, r["usd"] is None, r["usd"] or 0, r["id"])
    rs.sort(key=key)
    if not rs:
        why = refused[0]["why"] if refused else f"No {kind} model is available right now."
        return {"kind": kind, "pick": None, "alternates": [], "refused": refused, "recommendation": {"usd": None, "why": why}}
    pick = rs[0]
    alt = rs[1:5]
    why = _cost_words(pick)
    cheap = next((r for r in alt if r["usd"] is not None and (pick["usd"] is None or r["usd"] < pick["usd"])), None)
    if cheap:
        why += f" Cheaper: {cheap['name']} {_usd(cheap['usd'])}."
    if folder_flag(folder):
        why += f" ({folder_flag(folder)} folder rules applied)"
    return {"kind": kind, "pick": pick, "alternates": alt, "refused": refused, "recommendation": {"usd": pick["usd"], "why": why}}


def _usd(v) -> str:
    return "price unknown" if v is None else ("free" if not v else f"${v:.2f}")


def _cost_words(r: dict) -> str:
    where = "on gandalf" if r["side"] == "local" else f"via {r['provider']}"
    return f"{r['name']} · {where} · {_usd(r['usd'])}."


# ── spend tiers ─────────────────────────────────────────────────────────────────────────────────────────────────
def _file() -> Path:
    d = Path(os.environ.get("HERMES_DATA", str(Path.home() / "hermes-data"))).expanduser() / "router"
    d.mkdir(parents=True, exist_ok=True)
    return d / "spend.json"


def _load() -> dict:
    try:
        d = json.loads(_file().read_text())
        if isinstance(d, dict):
            return {"productions": d.get("productions") or {}, "used": d.get("used") or []}
    except (OSError, ValueError):
        pass
    return {"productions": {}, "used": []}


def _save(d: dict) -> None:
    tmp = _file().with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1))
    tmp.replace(_file())


def _prod(d: dict, production: str) -> dict:
    p = d["productions"].setdefault(production or "-", {"limit": PRODUCTION_USD, "jobs": {}})
    now = time.time()
    p["jobs"] = {k: j for k, j in p["jobs"].items() if now - float(j.get("at") or 0) < KEEP_S or j.get("state") in ("queued", "running")}
    return p


def total(production: str) -> dict:
    with _LOCK:
        p = _prod(_load(), production)
    used = sum(float(j.get("usd") or 0) for j in p["jobs"].values() if j.get("state") in ("queued", "running", "done"))
    return {"production": production or "-", "spent": round(used, 4), "limit": float(p.get("limit") or PRODUCTION_USD),
            "jobs": len(p["jobs"])}


def check(usd: float | None, production: str = "", *, approval: dict | None = None) -> dict:
    """→ {run: bool, ask: bool, why, spent, limit}. `approval` = an approved ask row ({id, state, value, page}) that
    covers this exact job; used once."""
    t = total(production)
    if approval and approval.get("state") == "approved" and str(approval.get("page") or "") == (production or "-"):
        with _LOCK:
            d = _load()
            if approval["id"] not in d["used"]:
                d["used"] = (d["used"] + [approval["id"]])[-500:]
                _save(d)
                return {**t, "run": True, "ask": False, "why": f"✓ Scott approved this ({approval['id']})."}
        return {**t, "run": False, "ask": True, "why": "That approval was already used — ask again."}
    if usd is None:
        return {**t, "run": False, "ask": True, "why": "The price isn't listed live — Scott OKs it before it runs."}
    if usd > JOB_USD:
        return {**t, "run": False, "ask": True, "why": f"{_usd(usd)} is over the ${JOB_USD:.0f} a job limit."}
    if t["spent"] + usd > t["limit"] + 1e-9:
        return {**t, "run": False, "ask": True,
                "why": f"This Production has used {_usd(t['spent'])} of {_usd(t['limit'])} (queue counted); {_usd(usd)} more needs Scott's OK."}
    return {**t, "run": True, "ask": False, "why": ""}


def record(production: str, job: str, usd: float | None, state: str = "running") -> None:
    """Count a job against its Production: queued / running / done / failed (failed and cancelled don't count)."""
    with _LOCK:
        d = _load()
        p = _prod(d, production)
        j = p["jobs"].setdefault(job, {"usd": 0.0, "at": time.time()})
        if usd is not None:
            j["usd"] = round(float(usd), 4)
        j["state"] = state
        _save(d)


def raise_limit(production: str, usd: float, actor: str) -> dict:
    """Only Scott (actor == 'owner') raises a Production's limit."""
    if actor != "owner":
        raise RouterError("Only Scott can raise a Production's spend limit.")
    if not (0 < float(usd) <= 100):
        raise RouterError("A Production limit is between $0 and $100.")
    with _LOCK:
        d = _load()
        p = _prod(d, production)
        p["limit"] = round(float(usd), 2)
        p.setdefault("raised", []).append({"usd": p["limit"], "by": actor, "at": int(time.time())})
        _save(d)
    return total(production)


# ── catalog from Hermes (the Lab passes its MCP call; Hermes passes its own functions) ─────────────────────────────
SOUND_ROWS = [  # no live sound list exists yet: fal's price isn't listed → unknown → asks; local MusicGen is free
    {"id": "fal/fal-ai/stable-audio-25/text-to-audio", "kind": "sound", "provider": "fal", "name": "Stable Audio 2.5 (fal)"},
    {"id": "localmusic/musicgen-small", "kind": "sound", "provider": "localmusic", "name": "MusicGen small (gandalf)"},
]


def catalog(call, kind: str = "picture") -> list[dict]:
    """`call(tool, args)` = an MCP call into Hermes. Any error = that list is empty (off is a normal state)."""
    if kind == "sound":
        return [row(r, "sound") for r in SOUND_ROWS]
    tool = {"picture": "image_models", "video": "video_models"}.get(kind)
    if not tool:
        raise RouterError("kind must be picture, video or sound")
    try:
        rs = (call(tool, {}) or {}).get("models") or []
    except Exception:                                    # noqa: BLE001
        rs = []
    return [row(r, kind) for r in rs if isinstance(r, dict)]


def folder_of(key: str) -> str:
    """The Content tree folder an item is filed in ('kids/…', 'private', '' when unfiled) — read-only, from Hermes'
    content.json (forge/chat/content.py owns the file)."""
    try:
        p = Path(os.environ.get("HERMES_DATA", str(Path.home() / "hermes-data"))).expanduser() / "chat" / "projects" / "content.json"
        items = (json.loads(p.read_text()) or {}).get("items") or {}
        v = str(items.get(key) or "")
        return "" if v.startswith("@") else v
    except (OSError, ValueError, AttributeError):
        return ""

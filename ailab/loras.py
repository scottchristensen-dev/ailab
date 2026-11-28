"""🧩 LoRA shelf (mage lessons M5, Scott 2026-11-27 — claude/OUTLINE_2026-11-27_mage-M5-lora-shelf.md, picks 1 + 2).

Per project: up to 3 LoRAs, each with a strength (0–1.5). Saved in <project>/.shelf/loras.json.
On a 🖼 picture run Hermes lora_list says what each file is for (base model + trigger words):
- the run goes to the local SDXL model that fits the LoRAs (Illustrious LoRA → Illustrious, Pony → Pony, SDXL → Juggernaut);
- a LoRA made for another family than the model that runs is left out, and the Steps line says so;
- trigger words go after his words (never instead of them); character pictures can't ride with LoRAs in one Hermes
  call, so picked LoRAs win for that run and the Steps line names what wasn't sent (same rule as 🦴 pose).
Getting LoRAs: a CivitAI / Hugging Face link → Hermes lora_fetch preview → his ⬇ tap downloads it. $0.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

MAX = 3
S_MIN, S_MAX, S_DEFAULT = -3.0, 3.0, 0.8        # Hermes clamps each LoRA to its own kind's range (detail −3…3, others 0…1.5)
FOR_BASE = {"illustrious": ["local/illustrious-xl-v0.1"], "pony": ["local/pony-v6-xl"],
            "sdxl": ["local/juggernaut-xl-v9", "local/sdxl-base-1.0", "local/lustify-sdxl"]}
SDXL_IDS = ("illustrious", "pony", "juggernaut", "sdxl-base", "lustify")


def _file(root) -> Path:
    return Path(root) / ".shelf" / "loras.json"


def picks(root) -> list[dict]:
    try:
        d = json.loads(_file(root).read_text())
    except (OSError, ValueError):
        return []
    return [x for x in (d.get("picks") or []) if isinstance(x, dict) and x.get("name")][:MAX]


def _strength(v) -> float:
    try:
        return round(max(S_MIN, min(S_MAX, float(v))), 2)
    except (TypeError, ValueError):
        return S_DEFAULT


def set_picks(root, raw) -> dict:
    if not isinstance(raw, list):
        return {"ok": False, "icon": "🧩", "message": "picks is a list of {name, strength}."}
    if len(raw) > MAX:
        return {"ok": False, "icon": "🧩", "message": f"Up to {MAX} LoRAs at once — take one off first."}
    out, seen = [], set()
    for x in raw:
        name = str((x or {}).get("name") or "").strip() if isinstance(x, dict) else ""
        if not name or name in seen or "/" in name or ".." in name or not name.endswith(".safetensors"):
            continue
        seen.add(name)
        out.append({"name": name, "strength": _strength((x or {}).get("strength", S_DEFAULT))})
    f = _file(root)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"picks": out, "at": time.time()}))
    tmp.replace(f)
    return {"ok": True, "picks": out}


def family(model: str) -> str:
    m = model.lower()
    return "illustrious" if "illustrious" in m else "pony" if "pony" in m else "sdxl" if any(k in m for k in SDXL_IDS) else ""


def fits(base: str, model: str) -> bool:
    """unknown base → allowed (said in Steps); otherwise the LoRA's family must be the model's."""
    if base in ("", "unknown", "other"):
        return True
    return base == family(model)


def for_run(run) -> list[dict]:
    """The picked LoRAs that are on gandalf, with base + trigger words from Hermes. [] = none (or Hermes can't say)."""
    mine = picks(run.root)
    if not mine:
        return []
    try:
        rows = {r["name"]: r for r in (run.lab.mcp.call("lora_list", {}).get("loras") or [])}
    except Exception as x:                                       # noqa: BLE001 — LoRAs are a bonus, never a blocker
        if type(x).__name__ in ("Stopped", "SpendBlocked", "PrivacyRefused"):
            raise
        return []
    return [{**p, "base": rows[p["name"]].get("base") or "unknown", "triggers": list(rows[p["name"]].get("triggers") or [])[:4]}
            for p in mine if p["name"] in rows]


def model_for(rows: list[dict], ready: set[str]) -> str:
    """The running local SDXL model most of the LoRAs were made for ('' = no preference)."""
    count: dict[str, int] = {}
    for r in rows:
        if r["base"] in FOR_BASE:
            count[r["base"]] = count.get(r["base"], 0) + 1
    for base, _n in sorted(count.items(), key=lambda kv: -kv[1]):
        m = next((x for x in FOR_BASE[base] if x in ready), "")
        if m:
            return m
    return ""


def add_triggers(prompt: str, rows: list[dict]) -> tuple[str, list[str]]:
    low, add = prompt.lower(), []
    for r in rows:
        for t in r.get("triggers") or []:
            t = str(t).strip().strip(",")
            if t and t.lower() not in low and t not in add:
                add.append(t)
    return (prompt.rstrip().rstrip(",") + ", " + ", ".join(add)) if add else prompt, add


def why(rows: list[dict], model: str, left_out: list[dict], added: list[str]) -> str:
    s = "🧩 LoRAs: " + ", ".join(f"{r['name'].rsplit('.', 1)[0]} {r['strength']:g}" for r in rows) + f" → {model.split('/')[-1]}"
    if added:
        s += f" · trigger words added: {', '.join(added)}"
    if left_out:
        s += " · left out (made for another model family): " + ", ".join(f"{r['name']} ({r['base']})" for r in left_out)
    if any(r["base"] in ("", "unknown", "other") for r in rows):
        s += " · ⚠️ base unknown for " + ", ".join(r["name"] for r in rows if r["base"] in ("", "unknown", "other"))
    return s

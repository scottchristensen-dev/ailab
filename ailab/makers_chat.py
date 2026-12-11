"""🎨 Makers as chat actions + character library (Switchboard M6, Scott 2026-12-05 — BUILD_PROMPT …switchboard-clean-lab).

A Make-mode reply carries buttons (Hermes forge/chat/makeract.py). Scott's tap → POST /api/makers/run → one job here:
  character_make   new invented adult → anchor picture → Hermes cast_make (+ 'body' layer)
  character_dress  the character (reference picture) wearing wardrobe items → 'wardrobe' layer, tagged with item ids
  garment_make     a wardrobe item's own picture (the garment alone) → Hermes wardrobe_pic; Dress then hands it to the
                   picture model as a reference, so clothing is an asset that moves between characters (Scott 2026-12-05)
  cast_batch       N varied invented adults at once (mostly women, varied ethnicity/height/build, all healthy), each with
                   its anchor + 4 body views; stops at a spend cap (Scott 2026-12-05 "3": batch + auto-chain)
  body_views       medical base set (Scott 2026-12-05): no clothing, 4 views front/left/back/right → 'body' layer;
                   clothing is added later, only for clothing modeling (👗 Dress)
  pose             the character in a pose → 'renders' (anatomy:true → 'anatomy', 🟡 unchecked until sister ✅)
  motion           the character's newest picture brought to life (Hermes video_make) — Venice in 🌐 Open,
                   gandalf's local Wan model in 🔒 Private / 🏠 Local only
  clip_make        any short video from words (Scott 2026-12-07: 🎨 Make's main button makes the thing itself) — first
                   character's picture as the start frame if ids given; Venice in 🌐 Open, gandalf's Wan in 🔒/🏠
  picture_make     any picture, with characters as reference pictures → their 'renders' layer (else the makers folder)
  asset_save       a picture already made → a character layer
Library = Hermes's global cast store (<hermes-data>/assets/c-*/, mcp_cast + mcp_wardrobe) — the same folder Image Studio
reads. Privacy (D3): the strictest of the chat's switch and each character's own toggle decides the models —
🌐 Open: local first (Scott's picture route) then Venice · 🔒 Private / 🏠 Local only: gandalf models only (Venice image
privacy flags are UNVERIFIED, so Private stays on the card until read on Venice's pages).
"""
from __future__ import annotations

import base64
import os
import re
import secrets
import threading
import time
from pathlib import Path

from . import cast, character_models, picture, picture_route
from . import nsfw as NS
from .mcp_client import HermesRefused

TOOLS = ("character_make", "character_dress", "body_views", "garment_make", "cast_batch", "pose", "motion", "picture_make", "clip_make", "asset_save",
         "picture_finish")   # 🔞 N2 2026-12-11: ✨ face + upscale on the one Scott picked
STRICT = {"open": 0, "private": 1, "local": 2}
REF_LOCAL, REF_CLOUD = "local/flux2-klein-4b", "venice/qwen-edit-uncensored"
ANATOMY_LOCAL = "local/juggernaut-xl-v9"          # draws écorché detail when asked (picture_route STUDY_ROUTES note)
WAIT_FINISH = 20 * 60                              # 🔞 ✨ face + 2× on the 6 GB card ≈ 6 min (N0 proof); room for a queue
WAIT_PIC, WAIT_VID, WAIT_LOCAL_VID = 10 * 60, 20 * 60, 60 * 60   # a local clip can take long on a 6 GB card
BACKDROP = "plain light-grey background, even soft light, realistic photo"
VIEWS = {"front": "front view, facing the camera", "left": "left side view, full profile facing left",
         "back": "back view, facing away from the camera", "right": "right side view, full profile facing right"}
# 2026-12-08 (Cynthia test): the right AND left views both faced the picture's right — say the direction in picture terms
NUDE_VIEW_WORDS = {"right": "exact side profile: the right shoulder is nearest the camera and the nose points to the RIGHT edge of the picture",
                   "back": "seen from directly behind: the back faces the camera, face not visible",
                   "left": "exact side profile: the left shoulder is nearest the camera and the nose points to the LEFT edge of the picture"}
NUDE_VIEWS = (("right", "side"), ("back", "back"), ("left", "side-left"))   # fixed order after the front (M2, 2026-12-07)
_JOBS: dict[str, dict] = {}
_LOCK = threading.Lock()


class MakerError(Exception):
    def __init__(self, message: str, icon: str = "🎨"):
        super().__init__(message)
        self.message, self.icon = message, icon


def hdata() -> Path:
    return Path(os.environ.get("HERMES_DATA", str(Path.home() / "hermes-data"))).expanduser()


def out_dir() -> Path:
    return hdata() / "ailab" / "makers"


def strictest(*modes: str) -> str:
    ms = [m for m in modes if m in STRICT] or ["open"]
    return max(ms, key=STRICT.get)


def models_for(mode: str, refs: bool, anatomy: bool = False, first: str | None = None, nude: bool = False,
               bad: list | None = None, adult: bool = False, how: str = "facebody") -> list[str]:
    """Picture models allowed under the privacy mode, in the order to try. nude=True (new characters + their views,
    Nude 4-view M1 2026-12-07): the cloud side is the editable character_models.json list ('front', or 'angles' with
    refs) and in 🌐 Open it goes FIRST (uncensored Venice before local flux2-klein). 🔒 Private / 🏠 Local only never
    leave the local models."""
    if adult and not anatomy:                                    # 🔞 N2: LUSTIFY (Klein can't draw nudity) — local only
        return NS.picture_models(refs, mode, how)
    if anatomy:
        local = [ANATOMY_LOCAL, REF_LOCAL]
    else:
        local = [REF_LOCAL]
    if mode in ("private", "local"):
        return local
    if nude:
        return character_models.models("angles" if refs else "front", bad) + local
    cloud = [REF_CLOUD] if refs else [picture.venice_art()]
    first = first or picture_route.first()
    return local + cloud if first == "local" else cloud + local


def nude_models(j: dict, mode: str, refs: bool) -> list[str]:
    """models_for(nude=True), with each skipped character_models.json entry shown on the job's screen."""
    bad: list[str] = []
    ms = models_for(mode, refs, nude=True, bad=bad)
    for b in bad:
        _step(j, f"⚠️ {b}")
    return ms


def no_outfit(brief: str) -> str:
    return re.sub(r",?\s*wearing [^,.]*", "", brief or "").strip(" ,")


# 2026-12-08: invented ADULTS only — never words that push a character toward a childlike look (improve + creation)
YOUTH_RX = (r"\b(?:child\w*|kids?|kiddie|teen\w*|young[- ]looking|youthful(?:ly)?|girlish|boyish|school ?girl|school ?boy|"
            r"loli\w*|shota\w*|baby[- ]?face\w*|under ?age\w*|minors?|little (?:girl|boy)|barely legal|jail ?bait|"
            r"pre[- ]?pubescent|flat[- ]chested child)\b")


def adult_only(text: str) -> tuple[str, list[str]]:
    """Drop any clause with a youth word → (clean text, the removed clauses)."""
    keep, gone = [], []
    for part in re.split(r"[,;.]\s*", text or ""):
        part = part.strip()
        if part:
            (gone if re.search(YOUTH_RX, part, re.I) else keep).append(part)
    return ", ".join(keep), gone


def split_add_ons(text: str) -> tuple[str, list[str]]:
    """2026-12-08 (Scott): pull tan lines, tattoos, piercings, underwear, clothing and accessories out of a first-creation
    brief (they're later add-ons) → (clean brief, the parts set aside). Scars/birthmarks/moles/freckles stay."""
    keep, later = [], []
    for clause in re.split(r"[,;.]\s*", no_outfit(text or "")):
        bits = re.split(r"(\s+(?:with|and|plus)\s+)", clause.strip())
        out, carry = "", ""
        for k in range(0, len(bits), 2):
            piece, joint = bits[k].strip(), (bits[k - 1] if k else "")
            if not piece:
                continue
            if re.search(cast.ADD_ON_RX, piece, re.I):
                later.append(piece)
                carry = carry or joint                  # "man with a watch and green eyes" → "man with green eyes"
            else:
                out += ((carry or joint) if out else "") + piece
                carry = ""
        if out:
            keep.append(out)
    return ", ".join(keep), later


# ---------------------------------------------------------------- jobs
def run(mcp, action: dict, privacy: str = "open", chat: str = "", sync: bool = False, adult: bool = False) -> dict:
    tool = str((action or {}).get("tool") or "")
    if tool not in TOOLS:
        raise MakerError("That isn't a maker button.", "❓")
    args = action.get("args") if isinstance(action.get("args"), dict) else {}
    jid = f"mk-{secrets.token_hex(4)}"
    job = {"id": jid, "tool": tool, "args": args, "label": str(action.get("label") or tool)[:80], "chat": chat,
           "privacy": privacy if privacy in STRICT else "open", "state": "running", "steps": [], "at": time.time(),
           "adult": bool(adult)}
    if adult:                                                    # 🔞 never 🌐 open
        job["privacy"] = NS.privacy(job["privacy"])
    with _LOCK:
        _JOBS[jid] = job
    if sync:
        _go(mcp, job)
    else:
        threading.Thread(target=_go, args=(mcp, job), daemon=True).start()
    return view(job)


def job(jid: str) -> dict:
    j = _JOBS.get(jid)
    if not j:
        raise MakerError("That job is gone (the Lab restarted).", "⏳")
    return view(j)


def jobs(chat: str = "") -> list[dict]:
    return [view(j) for j in sorted(_JOBS.values(), key=lambda j: -j["at"]) if not chat or j["chat"] == chat][:20]


def view(j: dict) -> dict:
    return {k: j.get(k) for k in ("id", "tool", "label", "chat", "privacy", "state", "steps", "result", "error", "at", "adult")}


def _step(j: dict, text: str) -> None:
    j["steps"].append({"t": text, "at": time.time()})


def _go(mcp, j: dict) -> None:
    try:
        j["result"] = globals()["_" + j["tool"]](mcp, j, j["args"])
        j["state"] = "done"
        _step(j, "✅ Done")
    except MakerError as e:
        j["state"], j["error"] = "failed", f"{e.icon} {e.message}"
    except HermesRefused as e:
        j["state"], j["error"] = "failed", f"⛔ {e.message}" + (f" — {e.fix}" if e.fix else "")
    except Exception as e:                                       # noqa: BLE001 — the screen shows plain words
        j["state"], j["error"] = "failed", f"⚠️ {str(e)[:200]}"


# ---------------------------------------------------------------- pieces
def _card(mcp, cid: str) -> dict:
    if not re.fullmatch(r"c-[a-z0-9-]{1,60}", str(cid or "")):
        raise MakerError("Pick a character first.", "🎭")
    return mcp.call("cast_get", {"id": cid})


def _mode(j: dict, *cards: dict) -> str:
    m = strictest(j["privacy"], *[c.get("privacy") or "" for c in cards])
    if m != j["privacy"]:
        _step(j, f"🔒 {m.title()} — a character's own privacy is stricter than the chat's")
    j["used_privacy"] = m
    return m


def _ref(mcp, c: dict, outfits: list | None = None) -> str:
    """Best reference picture: newest wardrobe picture with these outfits, else newest body, else the anchor."""
    try:
        lay = mcp.call("cast_layers", {"id": c["id"]}).get("layers") or {}
    except HermesRefused:
        lay = {}
    if outfits:
        hit = [e for e in lay.get("wardrobe", []) if set(outfits) <= set(e.get("outfits") or [])]
        if hit:
            return hit[-1]["abs"]
    body = lay.get("body") or []
    front = [e for e in body if "view-front" in (e.get("tags") or [])]     # a side/back view is a weak identity ref
    if front or body:
        return (front or body)[-1]["abs"]
    return c.get("anchor_path") or ""


def _words(c: dict, outfit: str = "") -> str:
    base = no_outfit(c.get("brief") or c.get("name", "")) if outfit else (c.get("brief") or c.get("name", ""))
    notes = c.get("body_notes") or ""
    return base + (f". {notes}" if notes else "") + (f". Wearing {outfit}" if outfit else "")


def _items(mcp, ids: list) -> list[dict]:
    items = {w["id"]: w for w in (mcp.call("wardrobe_list", {}).get("items") or [])}
    return [items[i] for i in ids if i in items]


def _wardrobe(mcp, ids: list) -> tuple[str, list[str], list[str]]:
    got = _items(mcp, ids)
    return ", ".join(w["words"] for w in got), [w["id"] for w in got], sorted({w.get("kind", "") for w in got} - {""})


def _wait(mcp, key: str, limit: int) -> dict:
    t0 = time.time()
    while True:
        try:
            res = mcp.call("job_wait", {"key": key, "max_s": 20})
        except HermesRefused as e:
            return {"state": "failed", "error": {"message": e.message}}
        if res.get("finished") or res.get("state") in ("done", "failed", "cancelled"):
            return res
        if time.time() - t0 > limit:
            return {"state": "failed", "error": {"message": f"nothing came back after {limit // 60} minutes"}}


def make_picture(mcp, j: dict, prompt: str, models: list[str], refs: list[str], name: str, shape: str = "",
                 bare: bool = False, negative: str = "", loras: list | None = None) -> dict:
    """Try each allowed model until a picture comes back → {b64, media_type, model, usd, library}.
    negative = extra negative words (e.g. charstory's "extra people" for a one-person beat)."""
    last = "no model fits this privacy mode"
    for m in models:
        neg = (cast.NUDE_NEGATIVE + ", " + picture.NO_TEXT) if bare else picture.NO_TEXT
        args = {"prompt": prompt[:1500], "model": m, "name": name[:40], "task": "lab-art:makers",
                "negative_prompt": (negative + ", " + neg) if negative else neg}
        if refs and (m in (REF_LOCAL, REF_CLOUD) or m in character_models.models("angles")):
            args["reference_images"] = [r for r in refs if r][:4]
        if m.startswith("local/"):
            args["speed"] = "full" if args.get("reference_images") else "fast"
        if loras and m == REF_LOCAL:                             # 🧬 character LoRAs ride only on local Klein (2026-12-08)
            args["loras"] = loras[:3]
        if shape:
            args["aspect_ratio"] = shape
        _step(j, f"🎨 {m.split('/')[-1]} …")
        try:
            start = mcp.call("image_make", args)
        except HermesRefused as e:
            last = e.message
            _step(j, f"↪️ {m.split('/')[-1]}: {last[:120]} — next model")       # missing/refused entry is logged
            continue
        res = _wait(mcp, start["key"], WAIT_PIC)
        out = res.get("result") or {}
        if res.get("state") == "done" and out.get("b64"):
            j["usd"] = round(float(j.get("usd") or 0) + float(out.get("usd") or 0), 4)
            return {**out, "model": out.get("model") or m}
        last = (res.get("error") or {}).get("message") or "no picture came back"
        _step(j, f"↪️ {m.split('/')[-1]}: {last[:120]} — next model")
    raise MakerError(f"No picture: {last}", "🖼")


def _save(mcp, cid: str, layer: str, pic: dict, *, name: str, prompt: str, tags=(), outfits=(), note: str = "") -> dict:
    e = mcp.call("cast_layer_add", {"id": cid, "layer": layer, "b64": pic["b64"], "name": name, "prompt": prompt[:1500], "note": note,
                                    "model": pic.get("model", ""), "tags": list(tags), "outfits": list(outfits)})
    return {"path": e["abs"], "file": e["file"], "layer": layer, "id": cid, "model": pic.get("model", ""),
            "check": (e.get("check") or {}).get("state", ""), "usable": e.get("usable", True)}


def _loose(pic: dict, name: str) -> dict:
    d = out_dir() / time.strftime("%Y-%m-%d")
    d.mkdir(parents=True, exist_ok=True)
    ext = ".jpg" if "jpeg" in str(pic.get("media_type") or "") else ".png"
    p = d / f"{time.strftime('%H%M%S')}-{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:30] or 'picture'}{ext}"
    p.write_bytes(base64.b64decode(pic["b64"]))
    return {"path": str(p), "model": pic.get("model", "")}


# ---------------------------------------------------------------- the six tools
def _character_make(mcp, j: dict, a: dict) -> dict:
    remake = str(a.get("remake_of") or "")                       # 🔁 2026-12-08: same character, new version
    old = _card(mcp, remake) if remake else {}
    name = " ".join(str(a.get("name") or old.get("name") or "").split())[:40]
    try:
        age = int(a.get("age") or old.get("age"))
    except (TypeError, ValueError):
        raise MakerError("Every character needs an age — 18 or over.", "🔞") from None
    if not name or age < 18:
        raise MakerError("Characters are named adults — age 18 or over.", "🔞")
    brief, gone = adult_only(" ".join(str(a.get("brief") or "").split())[:500])
    if gone:
        _step(j, "🔞 Removed (adults only): " + "; ".join(gone)[:200])
    brief, later = split_add_ons(brief)                                     # M2: nude; 12-08: bare body only
    brief = brief or name
    notes0, later_n = split_add_ons(str(a.get("body_notes") or ""))
    later += later_n
    if later:
        _step(j, "⏸ Left out for now (add later in a make or project): " + "; ".join(later)[:200])
    mode = _mode(j)
    prompt = f"{name}, a {age}-year-old {brief}. {cast.NUDE_PICTURE_WORDS}"
    _step(j, "🧍 front view (anchor) …")
    pic = make_picture(mcp, j, prompt, nude_models(j, mode, refs=False), [], name, shape="9:16", bare=True)
    if remake:                                                   # keep the current look as v<n>, this one is v<n+1>
        st = mcp.call("cast_state", {"id": remake, "action": "snapshot"})
        made = mcp.call("cast_make", {"id": remake, "brief": f"{name}: {brief}"[:600], "anchor_b64": pic["b64"]})
        _step(j, f"🕘 v{st.get('version', 2) - 1} kept — this is v{st.get('version', 2)}")
    else:                                                        # 📝 new characters start as drafts (✅ Save adds them)
        made = mcp.call("cast_make", {"name": name, "age": age, "brief": f"{name}: {brief}"[:600], "anchor_b64": pic["b64"],
                                      "source": f"ailab makers:{j.get('chat', '')}"[:200], "status": "draft"})
    if notes0 or remake:
        mcp.call("cast_set", {"id": made["id"], "body_notes": notes0})
    if mode != "open":
        mcp.call("cast_set", {"id": made["id"], "privacy": mode})       # made in private → stays private
    out = _save(mcp, made["id"], "body", pic, name=f"{name}-front", prompt=prompt, tags=["front"], note="front view")
    out = {**out, "name": made["name"]}
    views, failed, sheet = [out], [], [pic["b64"]]
    if a.get("views", True):                 # M2 (Scott 2026-12-07): front → right, back, left from the front; no dress step
        notes = notes0
        for v, tag in NUDE_VIEWS:
            vp = (f"The same person as the reference picture — {name}, a {age}-year-old {brief}{'. ' + notes if notes else ''}. "
                  f"Nude, no clothing, full body head to feet, {NUDE_VIEW_WORDS[v]}. Standing straight, arms down at the "
                  f"sides, neutral reference pose. {cast.CLEAN_SKIN_WORDS}. {BACKDROP}")
            _step(j, f"🧍 {v} view …")
            try:
                vpic = make_picture(mcp, j, vp, nude_models(j, mode, refs=True), [out["path"]], f"{name} {v}", shape="9:16",
                                    bare=True)
            except MakerError as e:
                failed.append(f"{v}: {e.message}")
                continue
            views.append(_save(mcp, made["id"], "body", vpic, name=f"{name}-{v}", prompt=vp, tags=[tag], note=f"{v} view"))
            sheet.append(vpic["b64"])
        try:
            mcp.call("cast_make", {"id": made["id"], "sheet_b64": sheet})   # the card's sheet: front, right, back, left
        except HermesRefused as e:
            failed.append(f"sheet: {e}")
    return {**out, "views": views, "failed": failed, "status": "saved" if remake and old.get("status") != "draft" else "draft",
            **({"later": later} if later else {}), **({"remake_of": remake} if remake else {})}


def _character_dress(mcp, j: dict, a: dict) -> dict:
    c = _card(mcp, a.get("id"))
    words, ids, kinds = _wardrobe(mcp, a.get("outfits") or [])
    look = " ".join(str(a.get("look") or "").split())[:200]
    outfit = ", ".join(x for x in (words, look) if x)
    if not outfit:
        raise MakerError("Pick at least one outfit item (or say what they wear).", "👗")
    mode = _mode(j, c)
    pose = " ".join(str(a.get("pose") or "").split())[:120] or "full body, standing, facing the camera"
    garments = [w["pic_abs"] for w in _items(mcp, ids) if w.get("pic_abs")][:3]     # 👕 the garment's own picture
    see = " — clothing exactly as in the other reference pictures" if garments else ""
    prompt = f"The same person as the first reference picture — {_words(c, outfit)}{see}. {pose}. {BACKDROP}"
    pic = make_picture(mcp, j, prompt, models_for(mode, refs=True), [_ref(mcp, c)] + garments, f"{c['name']} {outfit}")
    return _save(mcp, c["id"], "wardrobe", pic, name=f"{c['name']}-{(ids or ['look'])[0]}", prompt=prompt,
                 tags=kinds, outfits=ids)


def _body_views(mcp, j: dict, a: dict) -> dict:
    """🧍 Medical base set: the character with no clothing, standing, in 4 views → 'body' layer (Scott 2026-12-05:
    skip the wardrobe for medical work; clothing comes later as its own step). A failed view doesn't lose the rest."""
    c = _card(mcp, a.get("id"))
    want = [v for v in (a.get("views") or list(VIEWS)) if v in VIEWS] or list(VIEWS)
    mode = _mode(j, c)
    ref = _ref(mcp, c)
    body = no_outfit(c.get("brief") or c.get("name", ""))
    notes = c.get("body_notes") or ""
    made, failed = [], []
    for v in want:
        prompt = (f"The same person as the reference picture, unclothed, for a medical anatomy reference — {body}"
                  f"{'. ' + notes if notes else ''}. Full body head to feet, {VIEWS[v]}, standing upright in a neutral "
                  f"anatomical pose, arms slightly away from the body. Clinical, neutral, non-sexual. {BACKDROP}")
        _step(j, f"🧍 {v} view …")
        try:
            pic = make_picture(mcp, j, prompt, (nude_models(j, mode, refs=True) if a.get("nude") else models_for(mode, refs=True)), [ref], f"{c['name']} {v}", shape="9:16", bare=True)   # 🩺 standalone clinical views stay off the nude list (Scott 2026-12-07)
        except MakerError as e:
            failed.append(f"{v}: {e.message}")
            continue
        made.append(_save(mcp, c["id"], "body", pic, name=f"{c['name']}-{v}", prompt=prompt,
                          tags=["medical", f"view-{v}"], note=f"{v} view"))
    if not made:
        raise MakerError("No view came back — " + "; ".join(failed), "🧍")
    return {**made[0], "views": made, "failed": failed, "name": c["name"]}


def _garment_make(mcp, j: dict, a: dict) -> dict:
    """👕 A wardrobe item's own picture: the garment alone, no person → Hermes wardrobe_pic (shared by every character)."""
    got = _items(mcp, [str(a.get("id") or "")])
    if not got:
        raise MakerError("Pick a wardrobe item first.", "👕")
    w = got[0]
    prompt = (f"Product photo of {w['words']}, the garment alone shown flat and fully visible, front view, no person, "
              f"no body, no mannequin, no text. {BACKDROP}")
    pic = make_picture(mcp, j, prompt, models_for(_mode(j), refs=False), [], w["name"], shape="1:1")
    it = mcp.call("wardrobe_pic", {"id": w["id"], "b64": pic["b64"], "model": pic.get("model", "")})
    return {"path": it.get("pic_abs", ""), "item": w["id"], "name": w["name"], "layer": "", "model": pic.get("model", "")}


# 👥 batch of varied invented adults (Scott 2026-12-05: mostly women for ultrasound + fashion; varied, all healthy)
FIRST_W = ("Ava", "Mei", "Zara", "Lucia", "Amara", "Ingrid", "Priya", "Sofia", "Naomi", "Leila", "Hana", "Camila", "Freya",
           "Imani", "Yuki", "Elena", "Noor", "Talia", "Rosa", "Keira", "Anya", "Maya", "Ines", "Chloe", "Esi", "Lina",
           "Valeria", "Sakura", "Aisha", "Greta", "Daniela", "Thandi", "Mira", "Jade", "Olga", "Paloma", "Rin", "Selin")
FIRST_M = ("Marcus", "Kenji", "Omar", "Lucas", "Tariq", "Anders", "Diego", "Kwame", "Ravi", "Mateo", "Jonah", "Arjun")
ORIGIN = ("East Asian", "South Asian", "Southeast Asian", "West African", "East African", "Black American", "Afro-Caribbean",
          "Latina", "Middle Eastern", "Northern European", "Southern European", "Eastern European", "Pacific Islander",
          "Indigenous American", "mixed-heritage")
HEIGHT = ("petite, about 5'0\"", "short, about 5'3\"", "average height, about 5'5\"", "tall, about 5'9\"",
          "very tall, about 6'0\"")
BUILD = ("slim build", "athletic build", "average build", "curvy build", "full-figured build", "soft plus-size build",
         "muscular build", "pear-shaped figure", "hourglass figure", "straight, narrow-hipped figure")
HAIR = ("short black hair", "long straight dark hair", "curly brown hair", "a blonde bob", "long red hair", "braided hair",
        "shoulder-length auburn hair", "a natural afro", "a dark pixie cut", "wavy light-brown hair", "long black braids")


def _brief(rng, man: bool) -> tuple[str, int, str]:
    age = rng.randint(21, 55)
    brief = (f"{'man' if man else 'woman'}, {rng.choice(ORIGIN)}, {rng.choice(HEIGHT)}, {rng.choice(BUILD)}, "
             f"{rng.choice(HAIR)}, healthy")
    return brief, age, rng.choice(FIRST_M if man else FIRST_W)


def _cast_batch(mcp, j: dict, a: dict) -> dict:
    import random                                                   # noqa: PLC0415
    n = max(1, min(12, int(a.get("count") or 1)))
    mix = str(a.get("mix") or "women")
    cap = float(a.get("cap") or 3.0)                                # $ — local models cost $0, so 🏠 never hits it
    notes = " ".join(str(a.get("notes") or "").split())[:200]
    rng = random.Random(a.get("seed"))
    try:
        taken = {str(c.get("name", "")).lower() for c in mcp.call("cast_list", {}).get("characters") or []}
    except HermesRefused:
        taken = set()
    made, failed = [], []
    for i in range(n):
        if float(j.get("usd") or 0) >= cap:
            _step(j, f"💵 Stopped at ${cap:.2f} — {len(made)} of {n} made")
            break
        man = mix == "any" and rng.random() < 0.5 or mix == "mostly women" and rng.random() < 0.1
        brief, age, name = _brief(rng, man)
        if name.lower() in taken:
            name = f"{name} {chr(65 + i)}"
        taken.add(name.lower())
        _step(j, f"👥 {i + 1}/{n}: {name} …")
        try:
            r = _character_make(mcp, j, {"name": name, "age": age, "brief": brief + (f", {notes}" if notes else ""),
                                         "views": a.get("views", True)})
            made.append({"id": r["id"], "name": r["name"], "path": r["path"], "views": len(r.get("views") or [])})
        except MakerError as e:
            failed.append(f"{name}: {e.message}")
    if not made:
        raise MakerError("No character came back — " + "; ".join(failed or ["spend cap reached"]), "👥")
    return {"path": made[0]["path"], "layer": "body", "id": made[0]["id"], "made": made, "failed": failed}


def _pose(mcp, j: dict, a: dict) -> dict:
    c = _card(mcp, a.get("id"))
    pose = " ".join(str(a.get("pose") or "").split())[:200]
    if not pose:
        raise MakerError("Say the pose.", "🧍")
    mode = _mode(j, c)
    anatomy = bool(a.get("anatomy"))
    words, ids, _ = _wardrobe(mcp, a.get("outfits") or [])
    if anatomy:
        prompt = (f"Medical anatomical illustration, cutaway view: {pose}. Body: {no_outfit(c.get('brief', ''))}. "
                  "Accurate anatomy, clean educational style, plain white background, no text, no labels")
    else:
        prompt = f"The same person as the reference picture — {_words(c, words)}. Pose: {pose}. {BACKDROP}"
    pic = make_picture(mcp, j, prompt, models_for(mode, refs=not anatomy, anatomy=anatomy),
                       [] if anatomy else [_ref(mcp, c, ids)], f"{c['name']} {pose}")
    return _save(mcp, c["id"], "anatomy" if anatomy else "renders", pic, name=pose[:30], prompt=prompt,
                 tags=["anatomy"] if anatomy else ["pose"], outfits=ids, note=pose)


def _motion(mcp, j: dict, a: dict) -> dict:
    c = _card(mcp, a.get("id"))
    motion = " ".join(str(a.get("motion") or "").split())[:300]
    if not motion:
        raise MakerError("Say what they do.", "🏃")
    mode = _mode(j, c)
    still = _ref(mcp, c, a.get("outfits") or [])
    if not still or not Path(still).is_file():
        raise MakerError("This character has no picture to bring to life yet.", "🖼")
    secs = max(3, min(8, int(a.get("seconds") or 5)))
    model = ""
    if mode != "open":                                          # 🔒/🏠 → gandalf's own card (Wan, $0, never leaves)
        model = local_video(mcp, adult=bool(j.get("adult")))
        if not model:
            raise MakerError("No local video model is ready on gandalf, so 🔒 Private / 🏠 Local only can't make motion. "
                             "Install one (☰ → Motion → video paths) or switch this chat to 🌐 Open.", "🔒")
    _step(j, f"🏃 {'🏠 ' + model.split('/')[-1] + ' on gandalf' if model else 'Venice clip'} …")
    args = {"prompt": f"{_words(c)}. {motion}"[:1500], "duration": f"{secs}s", "name": f"{c['name']} {motion}"[:40],
            "task": "lab-video:makers", "image_b64": base64.b64encode(Path(still).read_bytes()).decode()}
    if model:
        args["model"] = model
        if j.get("adult") and NS.settings()["smooth"]:          # 🔞 N2: RIFE ×2 after the clip (Hermes N1)
            args["smooth"] = True
            _step(j, "〰️ then smoothed ×2 (RIFE)")
    start = mcp.call("video_make", args)
    res = _wait(mcp, start["key"], WAIT_LOCAL_VID if model else WAIT_VID)
    out = res.get("result") or {}
    if res.get("state") != "done" or not out.get("path"):
        raise MakerError((res.get("error") or {}).get("message") or "no clip came back", "🏃")
    return {"path": out["path"], "id": c["id"], "layer": "", "model": out.get("model", ""), "video": True}


def local_video(mcp, adult: bool = False) -> str:
    """The first local video model that is downloaded and whose service is up ('' = none). 🔞 → the adult-tuned 14B first."""
    try:
        rows = mcp.call("video_models", {}).get("models") or []
    except HermesRefused:
        return ""
    if adult:
        return NS.video_pick(rows)
    ok = [r for r in rows if str(r.get("id", "")).startswith("local/") and r.get("installed") and r.get("up")
          and not r.get("locked")]
    return ok[0]["id"] if ok else ""


def _picture_make(mcp, j: dict, a: dict) -> dict:
    prompt = " ".join(str(a.get("prompt") or "").split())[:1200]
    if not prompt:
        raise MakerError("Say what to make.", "🖼")
    cards = [_card(mcp, i) for i in (a.get("ids") or [])[:4]]
    mode = _mode(j, *cards)
    look = " ".join(str(a.get("look") or "").split())[:200]
    if cards:
        who = "; ".join(f"{c['name']}: {_words(c)}" for c in cards)
        prompt = f"{prompt}. The people match the reference pictures — {who}"
    if look:
        prompt += f". Look: {look}"
    if j.get("adult"):
        return _adult_pictures(mcp, j, a, prompt, cards, mode)
    pic = make_picture(mcp, j, prompt, models_for(mode, refs=bool(cards)), [_ref(mcp, c) for c in cards],
                       prompt[:40], str(a.get("shape") or ""))
    if cards:
        return _save(mcp, cards[0]["id"], "renders", pic, name=prompt[:30], prompt=prompt, tags=["picture"])
    return _loose(pic, prompt[:30])


def _clip_make(mcp, j: dict, a: dict) -> dict:
    prompt = " ".join(str(a.get("prompt") or "").split())[:1200]
    if not prompt:
        raise MakerError("Say what happens in the video.", "🎬")
    cards = [_card(mcp, i) for i in (a.get("ids") or [])[:4]]
    mode = _mode(j, *cards)
    if cards:
        prompt = f"{prompt}. " + "; ".join(f"{c['name']}: {_words(c)}" for c in cards)
    secs = max(3, min(8, int(a.get("seconds") or 5)))
    model = ""
    if mode != "open":                                          # 🔒/🏠 → gandalf's own card, never leaves
        model = local_video(mcp, adult=bool(j.get("adult")))
        if not model:
            raise MakerError("No local video model is ready on gandalf, so 🔒 Private / 🏠 Local only can't make a video. "
                             "Install one (☰ → Motion → video paths) or switch this chat to 🌐 Open.", "🔒")
    _step(j, f"🎬 {'🏠 ' + model.split('/')[-1] + ' on gandalf' if model else 'Venice clip'} …")
    args = {"prompt": prompt[:1500], "duration": f"{secs}s", "name": prompt[:40], "task": "lab-video:makers"}
    still = _ref(mcp, cards[0]) if cards else ""
    if still and Path(still).is_file():
        args["image_b64"] = base64.b64encode(Path(still).read_bytes()).decode()
    if model:
        args["model"] = model
        if j.get("adult") and NS.settings()["smooth"]:          # 🔞 N2: RIFE ×2 after the clip (Hermes N1)
            args["smooth"] = True
            _step(j, "〰️ then smoothed ×2 (RIFE)")
    start = mcp.call("video_make", args)
    res = _wait(mcp, start["key"], WAIT_LOCAL_VID if model else WAIT_VID)
    out = res.get("result") or {}
    if res.get("state") != "done" or not out.get("path"):
        raise MakerError((res.get("error") or {}).get("message") or "no clip came back", "🎬")
    return {"path": out["path"], "id": cards[0]["id"] if cards else "", "layer": "", "model": out.get("model", ""),
            "video": True}


def _adult_pictures(mcp, j: dict, a: dict, prompt: str, cards: list, mode: str) -> dict:
    """🔞 N2: N candidates on LUSTIFY (Klein with a character's reference) — Scott picks one, then ✨ finishes it."""
    st = NS.settings()
    try:
        n = max(1, min(8, int(a.get("n") or st["candidates"])))
    except (TypeError, ValueError):
        n = st["candidates"]
    _step(j, "🔞 " + NS.plan(st)["line"])
    how = NS.route(str(a.get("route") or ""))
    models = models_for(mode, refs=bool(cards), adult=True, how=how)
    refs = (_adult_refs(mcp, cards) if how == "facebody" else [_ref(mcp, c) for c in cards])
    if cards:
        _step(j, f"{NS.ROUTES[how]} for {', '.join(c['name'] for c in cards)}")
    if cards and how == "facebody":
        prompt = f"{prompt}. {NS.REF_WORDS}"
        if NS.CLOUD_REF in models:
            _step(j, f"🎭 face + body pictures → Venice qwen-edit (🔒 no-retention, about ${NS.CLOUD_REF_USD:.2f} each), local if it refuses")
    made, last = [], ""
    for k in range(n):
        _step(j, f"🎨 candidate {k + 1} of {n}")
        try:
            pic = make_picture(mcp, j, prompt, models, refs, f"{prompt[:30]} {k + 1}", str(a.get("shape") or ""),
                               negative=str(a.get("negative") or ""))
        except MakerError as e:
            last = e.message
            _step(j, f"↪️ candidate {k + 1}: {last[:120]}")
            if not made:                                         # every local model failed on the first one: stop, say why
                break
            continue
        made.append(_save(mcp, cards[0]["id"], "renders", pic, name=prompt[:30], prompt=prompt, tags=["picture", "adult"])
                    if cards else _loose(pic, f"{prompt[:26]}-{k + 1}"))
    if not made:
        raise MakerError((last or "no picture came back") + " — the 🔞 models run on gandalf only (LUSTIFY: "
                         "bash ~/hermes/forge/studios/comfy/install_nsfw.sh).", "🔞")
    other = "klein" if how == "facebody" else "facebody"
    return {**made[0], "candidates": [{"path": m["path"], "model": m.get("model", "")} for m in made], "prompt": prompt,
            "finish": True, "route": how if cards else "",
            "redo": {"tool": "picture_make", "args": {**a, "route": other}, "label": f"{NS.ROUTES[other]} instead"} if cards else None}


def _adult_refs(mcp, cards: list) -> list[str]:
    """🎭 Mage's split (2026-12-11): picture 1 = the face (anchor portrait), picture 2 = the body (front body view)."""
    out: list[str] = []
    for c in cards[:2]:
        face = c.get("anchor_path") or ""
        try:
            body = [e for e in (mcp.call("cast_layers", {"id": c["id"]}).get("layers") or {}).get("body", [])
                    if "view-front" in (e.get("tags") or [])]
        except HermesRefused:
            body = []
        for p in (face, body[-1]["abs"] if body else ""):
            if p and p not in out:
                out.append(p)
    return out or [_ref(mcp, c) for c in cards]


def _picture_finish(mcp, j: dict, a: dict) -> dict:
    """✨ FaceDetailer + Ultimate SD Upscale on the picture Scott picked (local SDXL only, ≈ 6 min on the 6 GB card)."""
    path = str(a.get("path") or "")
    if not path or not Path(path).is_file():
        raise MakerError("Pick the picture to finish.", "✨")
    j["privacy"] = NS.privacy(j["privacy"])
    s = NS.settings()
    _step(j, f"✨ face fix + {s['upscale']}× upscale on gandalf (about 6 minutes)")
    cid0, face = str(a.get("id") or ""), ""
    if re.fullmatch(r"c-[a-z0-9-]{1,60}", cid0):                 # 🎭 the character's own face goes on (Hermes checks it is
        face = _card(mcp, cid0).get("anchor_path") or ""         # a library picture, never an outside photo)
        if face:
            _step(j, "🎭 putting the character's face on first")
    start = mcp.call("image_make", NS.finish_args(path, str(a.get("prompt") or ""), s, face))
    res = _wait(mcp, start["key"], WAIT_FINISH)
    out = res.get("result") or {}
    if res.get("state") != "done" or not out.get("b64"):
        raise MakerError((res.get("error") or {}).get("message") or "no finished picture came back", "✨")
    if out.get("finish_note"):
        _step(j, out["finish_note"])
    cid = str(a.get("id") or "")
    if re.fullmatch(r"c-[a-z0-9-]{1,60}", cid):
        res = _save(mcp, cid, "renders", out, name="finished", prompt=str(a.get("prompt") or ""), tags=["picture", "adult", "finished"])
    else:
        res = _loose(out, Path(path).stem[:24] + "-finished")
    return {**res, **({"note": out["finish_note"]} if out.get("finish_note") else {})}


def _asset_save(mcp, j: dict, a: dict) -> dict:
    c = _card(mcp, a.get("id"))
    layer = str(a.get("layer") or "renders")
    e = mcp.call("cast_layer_add", {"id": c["id"], "layer": layer, "path": str(a.get("path") or ""),
                                    "tags": a.get("tags") or [], "outfits": a.get("outfits") or []})
    return {"path": e["abs"], "file": e["file"], "layer": layer, "id": c["id"],
            "check": (e.get("check") or {}).get("state", ""), "usable": e.get("usable", True)}


# ---------------------------------------------------------------- library pictures for the page
def pic(path: str) -> tuple[bytes, str]:
    """A library / makers picture for the page — only inside <hermes-data>/assets or the makers folder."""
    try:
        rp = Path(path).resolve(strict=True)
    except (OSError, ValueError):
        return b"", ""
    ok = any(r in rp.parents for r in ((hdata() / "assets").resolve(), out_dir().resolve()) if r.exists())
    ct = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".mp4": "video/mp4"}
    if not ok or rp.suffix.lower() not in ct or not rp.is_file():
        return b"", ""
    return rp.read_bytes(), ct[rp.suffix.lower()]

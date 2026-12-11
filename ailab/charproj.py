"""🎬 Character projects — "work with character" (M2 of BUILD_PROMPT_2026-12-08_character-projects.md).

Scott 2026-12-08: once a character is saved, work with it in a project of its own — add other characters, pick what the
work is for, its genre / mood / rating, and give each character a project look (closet add-ons). Standing UI rule:
labelled menus, each beside a live display of the current choices. This module is the store + the rules; the page
is web/charproj.html. Spends nothing — pictures come in M3+ (storyboard before money).

Files: ~/hermes-data/ailab/character-projects/<id>/project.json (files_home — visible, one folder per project).
"""
from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path

from . import config

TARGETS = {                                # what the work is for → frame + where it may go
    "desk":    {"label": "🎭 Desk buddy",      "frame": "loop, see-through, 1:1",  "out": "Eidolon loop"},
    "game":    {"label": "🎮 Game",            "frame": "sprite sheet",            "out": "Godot pack"},
    "youtube": {"label": "▶️ YouTube",         "frame": "16:9",                    "out": "video"},
    "social":  {"label": "📱 Social",          "frame": "9:16",                    "out": "short video"},
}
GENRES = ["slice of life", "comedy", "romance", "drama", "action", "fantasy", "sci-fi", "horror", "mystery", "music video",
          "tutorial / explainer", "fitness", "fashion", "art piece"]
MOODS = ["calm", "playful", "warm", "dreamy", "tense", "dark", "epic", "silly", "sensual", "melancholy", "eerie", "bright"]
RATINGS = {                                # rating routes models, privacy and where it may be published
    "all":    {"label": "🟢 All ages",  "privacy": "open",    "models": "licensed",    "publish": ["youtube", "social", "store", "desk", "game"],
               "says": "Any model · 🌐 open · may be published anywhere"},
    "mature": {"label": "🟡 Mature 17+", "privacy": "private", "models": "indie",       "publish": ["youtube", "social", "desk", "game"],
               "says": "Indie / uncensored writers · 🔒 private · YouTube / social with an age gate, no stores"},
    "adult":  {"label": "🔞 Adult 18+",  "privacy": "private", "models": "underground", "publish": ["desk", "game"],
               "says": "Uncensored models only · 🔒 private · never published to YouTube, social or stores"},
}
ADD_ONS = ("clothes", "tattoos", "piercings", "accessories", "tan_lines")      # the later add-ons (bare-body rule)
ADD_ON_LABELS = {"clothes": "👗 Clothes", "tattoos": "🖋 Tattoos", "piercings": "💍 Piercings", "accessories": "👜 Accessories",
                 "tan_lines": "☀️ Tan lines"}
MAX_CAST = 8


class ProjError(Exception):
    def __init__(self, code: str, icon: str, message: str):
        super().__init__(message)
        self.code, self.icon, self.message = code, icon, message


def root() -> Path:
    return config.files_home() / "character-projects"


def _dir(pid: str) -> Path:
    if not re.fullmatch(r"cp-[a-z0-9-]{3,40}", pid or ""):
        raise ProjError("bad_id", "❓", "That is not a character project id.")
    return root() / pid


def _write(p: Path, data: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def load(pid: str) -> dict:
    f = _dir(pid) / "project.json"
    if not f.exists():
        raise ProjError("not_found", "🎬", "No such character project.")
    return json.loads(f.read_text(encoding="utf-8"))


def save(p: dict) -> dict:
    p["updated"] = time.time()
    p["summary"] = summary(p)
    _write(_dir(p["id"]) / "project.json", p)
    return p


def listing() -> list[dict]:
    out = []
    if root().exists():
        for f in sorted(root().glob("cp-*/project.json"), key=lambda x: -x.stat().st_mtime):
            try:
                p = json.loads(f.read_text(encoding="utf-8"))
            except Exception:                                   # noqa: BLE001 — one bad file never hides the rest
                continue
            out.append({k: p.get(k) for k in ("id", "title", "rating", "targets", "genre", "mood", "updated", "summary")}
                       | {"cast": [{"id": c["id"], "name": c.get("name"), "version": c.get("version"),
                                    "anchor_path": c.get("anchor_path")} for c in p.get("cast", [])]})
    return out


def slug(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")[:24] or "project"
    return f"cp-{s}-{uuid.uuid4().hex[:4]}"


def rules(rating: str) -> dict:
    r = RATINGS.get(rating) or RATINGS["adult"]                  # unknown → the strictest
    return {"rating": rating if rating in RATINGS else "adult", **r}


SEX_RX = re.compile(r"\b(breasts?|boobs?|bust(y)?|cleavage|nipples?|areolae?|ass|butt|booty|buttocks|vagina|vulva|pussy|labia|"
                    r"penis|cock|genitals?|crotch|groin|pubic|shaved|nude|naked|sexy|seductive|sensual|voluptuous|"
                    r"\d{2}\s?[a-h]{1,3}\b|[a-h]{1,3}[- ]?cups?)", re.I)


def brief_for(c: dict, rating: str) -> str:
    """The character brief as it may go into words for this rating. 🔞 adult: as written. 🟢/🟡: parts naming sexual body
    features are dropped (hair, face, height, build stay). 12-08: Coffee run (🟢, bound for Publishing) carried cup sizes and
    genital words from the brief into every picture prompt."""
    b = str(c.get("brief") or "")
    if rules(rating)["rating"] == "adult":
        return b
    parts = [x.strip() for x in re.split(r"[,;]", b)]
    return ", ".join(x for x in parts if x and not SEX_RX.search(x))


def cast_entry(card: dict) -> dict:
    """One character pinned at its current version (Scott: version-pinned cast)."""
    return {"id": card["id"], "name": card.get("name") or card["id"], "version": int(card.get("version") or 1),
            "anchor_path": card.get("anchor_path") or "", "brief": card.get("brief") or "",
            "look": {"notes": "", "closet": [], "add_ons": {k: [] for k in ADD_ONS}}}


def new(title: str, cards: list[dict], rating: str = "adult") -> dict:
    if not (title or "").strip():
        raise ProjError("bad_args", "✏️", "Give the project a name.")
    if not cards:
        raise ProjError("bad_args", "🎭", "A character project starts with at least one character.")
    p = {"id": slug(title), "title": title.strip()[:80], "created": time.time(), "rating": rules(rating)["rating"],
         "targets": [], "genre": "", "mood": "", "notes": "", "cast": [cast_entry(c) for c in cards[:MAX_CAST]],
         "stage": "setup"}
    return save(p)


def set_fields(p: dict, b: dict) -> dict:
    if "title" in b and str(b["title"]).strip():
        p["title"] = str(b["title"]).strip()[:80]
    if "rating" in b:
        p["rating"] = rules(str(b["rating"]))["rating"]
    if "targets" in b:
        p["targets"] = [t for t in (b["targets"] or []) if t in TARGETS]
    if "genre" in b:
        p["genre"] = str(b["genre"] or "")[:40]
    if "mood" in b:
        p["mood"] = str(b["mood"] or "")[:40]
    if "notes" in b:
        p["notes"] = str(b["notes"] or "")[:2000]
    if b.get("pic_route") in ("klein", "facebody"):             # 🔞 storyboards: 🧍 Klein (default) or 🎭 face + body
        p["pic_route"] = b["pic_route"]
    return save(p)


def cast_add(p: dict, cards: list[dict]) -> dict:
    have = {c["id"] for c in p["cast"]}
    for c in cards:
        if c["id"] in have:
            continue
        if len(p["cast"]) >= MAX_CAST:
            raise ProjError("full", "🎭", f"A project holds {MAX_CAST} characters at most.")
        p["cast"].append(cast_entry(c))
        have.add(c["id"])
    return save(p)


def cast_drop(p: dict, cid: str) -> dict:
    if len(p["cast"]) <= 1:
        raise ProjError("last", "🎭", "A project keeps at least one character — discard the project instead.")
    p["cast"] = [c for c in p["cast"] if c["id"] != cid]
    return save(p)


def cast_pin(p: dict, cid: str, version: int) -> dict:
    for c in p["cast"]:
        if c["id"] == cid:
            c["version"] = max(1, int(version))
            return save(p)
    raise ProjError("not_found", "🎭", "That character is not in this project.")


def look_set(p: dict, cid: str, b: dict) -> dict:
    """Per-character project look: notes, ⭐ closet item ids, add-on lists (tattoos carry a placement: 'what @ where')."""
    for c in p["cast"]:
        if c["id"] != cid:
            continue
        lk = c.setdefault("look", {"notes": "", "closet": [], "add_ons": {k: [] for k in ADD_ONS}})
        if "notes" in b:
            lk["notes"] = str(b["notes"] or "")[:1000]
        if "closet" in b and isinstance(b["closet"], list):
            lk["closet"] = [str(x) for x in b["closet"]][:30]
        ao = b.get("add_ons")
        if isinstance(ao, dict):
            for k in ADD_ONS:
                if k in ao and isinstance(ao[k], list):
                    lk["add_ons"][k] = [str(x).strip()[:80] for x in ao[k] if str(x).strip()][:12]
        return save(p)
    raise ProjError("not_found", "🎭", "That character is not in this project.")


def continuity(c: dict, wardrobe: dict | None = None) -> str:
    """The continuity sheet line for one character — what every later picture / clip of them in this project must keep."""
    lk = c.get("look") or {}
    bits = [f"{c.get('name')} (v{c.get('version', 1)})"]
    names = []
    for i in lk.get("closet") or []:
        w = (wardrobe or {}).get(i)
        names.append(w["name"] if w else i)
    if names:
        bits.append("wears " + ", ".join(names))
    for k in ADD_ONS:
        xs = (lk.get("add_ons") or {}).get(k) or []
        if xs:
            bits.append(f"{k.replace('_', ' ')}: " + ", ".join(xs))
    if not names and not any((lk.get("add_ons") or {}).get(k) for k in ADD_ONS):
        bits.append("bare body as created")
    if lk.get("notes"):
        bits.append(lk["notes"])
    return " · ".join(bits)


def summary(p: dict) -> str:
    """One line for cards and the live panel's headline."""
    r = rules(p.get("rating", "adult"))
    tg = ", ".join(TARGETS[t]["label"] for t in p.get("targets", []) if t in TARGETS) or "no target yet"
    who = ", ".join(c.get("name") or c["id"] for c in p.get("cast", []))
    gm = " / ".join(x for x in (p.get("genre"), p.get("mood")) if x) or "genre + mood not picked"
    return f"{who} · {tg} · {gm} · {r['label']}"


def view(p: dict, wardrobe: dict | None = None) -> dict:
    """The page's picture of a project: the project + rules + menus + per-character continuity lines."""
    r = rules(p.get("rating", "adult"))
    return {**p, "rules": r, "continuity": {c["id"]: continuity(c, wardrobe) for c in p.get("cast", [])},
            "ready": bool(p.get("targets")) and bool(p.get("genre")) and bool(p.get("mood")),
            "menus": menus()}


def menus() -> dict:
    return {"targets": [{"id": k, **v} for k, v in TARGETS.items()], "genres": GENRES, "moods": MOODS,
            "ratings": [{"id": k, **v} for k, v in RATINGS.items()], "add_ons": [{"id": k, "label": ADD_ON_LABELS[k]} for k in ADD_ONS]}

"""🎨 Picture Looks (2026-11-24, Scott: "checkboxes for style/theme/mood/etc., broad and organized, must not take the
whole screen").

A Look is a short list of chip names from looks.json (Medium · Style · Theme · Mood · Light · Colour · Camera · Era ·
Finish). It travels in the task text as one line — `Look: Oil painting · Moody · Golden hour` — so 🔁 Make another and
✏️ Change it carry it the same way they carry Style:/Shape:.

Prompt order (research: subject first, then medium/style, then mood/light/colour/composition):
  Scott's exact words → medium + style + theme → the writer's added detail → mood, light, colour, camera, era, finish.
The writer detail is the only part ever shortened to fit the picture model's prompt limit; Scott's words never are.

Limits: Medium 1, every other tab its `max` (3), 8 in all. Clashes (Photo + Watercolor …) are a soft note, never a block.
Saved Looks (named) and the last Look used live in <lab home>/saved_looks.json.
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path

from . import config

DEFAULT = Path(__file__).with_name("looks.json")
HEAD_TABS = ("medium", "style", "theme")                  # before the writer's detail
TAIL_TABS = ("mood", "light", "colour", "camera", "era", "finish")
PROMPT_MAX = 1500        # Venice lustify prompt limit (Venice model list, 2026-11-24 — UNVERIFIED live)
SEP = " · "
LINE_RX = re.compile(r"^Look:\s*(.*)$", re.M)
_lock = threading.Lock()


def catalog() -> dict:
    """looks.json, with <lab home>/looks.json on top (a tab with the same id replaces it; max_total/clash replace)."""
    cat = json.loads(DEFAULT.read_text(encoding="utf-8"))
    over = config.home() / "looks.json"
    try:
        extra = json.loads(over.read_text(encoding="utf-8")) if over.is_file() else {}
    except (OSError, ValueError):
        extra = {}
    if extra:
        tabs = {t["id"]: t for t in cat["tabs"]}
        for t in extra.get("tabs") or []:
            if isinstance(t, dict) and t.get("id"):
                if t.get("off"):
                    tabs.pop(t["id"], None)
                else:
                    tabs[t["id"]] = t
        cat["tabs"] = list(tabs.values())
        for k in ("max_total", "clash"):
            if k in extra:
                cat[k] = extra[k]
    return cat


def _index(cat: dict) -> dict[str, tuple[str, dict]]:
    return {it["n"].lower(): (t["id"], it) for t in cat["tabs"] for it in t.get("items", [])}


def split(text: str) -> list[str]:
    """`Oil painting · Moody, Golden hour` → names (· , ; | all separate). Duplicates dropped, order kept."""
    out = []
    for n in re.split(r"\s*[·;|,]\s*", text or ""):
        n = n.strip(" .")
        if n and n.lower() not in [o.lower() for o in out]:
            out.append(n)
    return out


def from_task(words: str) -> list[str]:
    """The Look named in a task's `Look:` line(s); [] when there is none."""
    names: list[str] = []
    for m in LINE_RX.findall(words or ""):
        names += [n for n in split(m) if n.lower() not in [x.lower() for x in names]]
    return names


def strip_line(words: str) -> str:
    return re.sub(r"^Look:.*(?:\n|$)", "", words or "", flags=re.M).strip()


def line(names: list[str]) -> str:
    return f"Look: {SEP.join(names)}" if names else ""


def normalize(names: list[str], cat: dict | None = None) -> tuple[list[str], list[str]]:
    """Apply the limits. Returns (kept names in catalog spelling, notes about anything dropped).
    Names not in the catalog (typed by hand) are kept as plain words and count toward the total."""
    cat = cat or catalog()
    idx, per = _index(cat), {t["id"]: int(t.get("max") or 3) for t in cat["tabs"]}
    total = int(cat.get("max_total") or 8)
    kept, notes, count = [], [], {}
    for n in names:
        tab, it = idx.get(n.lower(), (None, None))
        name = it["n"] if it else n
        if len(kept) >= total:
            notes.append(f"{name} left out — {total} picks at most")
            continue
        if tab:
            if count.get(tab, 0) >= per.get(tab, 3):
                label = next((t["label"] for t in cat["tabs"] if t["id"] == tab), tab)
                notes.append(f"{name} left out — {per[tab]} {label} pick{'s' if per[tab] > 1 else ''} at most")
                continue
            count[tab] = count.get(tab, 0) + 1
        kept.append(name)
    return kept, notes


def clashes(names: list[str], cat: dict | None = None) -> list[str]:
    """Soft notes like 'Photo + Watercolor may fight each other'. Never blocks a picture."""
    cat = cat or catalog()
    low = {n.lower(): n for n in names}
    out = []
    for a, bs in cat.get("clash") or []:
        if a.lower() in low:
            for b in bs.split("|"):
                if b.lower() in low:
                    out.append(f"{low[a.lower()]} + {low[b.lower()]}")
    return out


def parts(names: list[str], cat: dict | None = None) -> tuple[list[str], list[str]]:
    """(head words, tail words) for the prompt, in tab order. Unknown names go in the head (Scott typed them)."""
    cat = cat or catalog()
    idx = _index(cat)
    head, tail, extra = {t: [] for t in HEAD_TABS}, {t: [] for t in TAIL_TABS}, []
    for n in names:
        tab, it = idx.get(n.lower(), (None, None))
        words = ((it.get("p") or it["n"]) if it else n).strip()
        if it and it.get("ph") and photo(names):          # 🦴 photo-only words (2026-11-25 run 4: briefs leaked into atlas plates)
            words = f"{words}, {it['ph']}"
        if tab in head:
            head[tab].append(words)
        elif tab in tail:
            tail[tab].append(words)
        else:
            extra.append(words)
    return [w for t in HEAD_TABS for w in head[t]] + extra, [w for t in TAIL_TABS for w in tail[t]]


def assemble(mine: str, names: list[str], add: str = "", limit: int = PROMPT_MAX, cat: dict | None = None) -> str:
    """Scott's words → medium/style/theme → writer detail → mood, light, colour, camera, era, finish.
    Only the writer detail is cut to fit `limit` (whole words); then tail words; Scott's words and the head never."""
    head, tail = parts(names, cat)
    mine = (mine or "").strip().rstrip(".")
    add = (add or "").strip().strip(".")
    lower = add.lower()                                    # don't say a Look word twice if the writer already did
    head = [w for w in head if w.lower() not in lower]
    tail = [w for w in tail if w.lower() not in lower]

    def build(a: str, t: list[str]) -> str:
        bits = [mine] + ([", ".join(head)] if head else []) + ([a] if a else []) + ([", ".join(t)] if t else [])
        return ". ".join(b for b in bits if b) + "."

    out = build(add, tail)
    while len(out) > limit and add:
        cut = add[: max(0, len(add) - (len(out) - limit) - 1)]
        add = cut.rsplit(" ", 1)[0].rstrip(" ,;:") if " " in cut else ""
        out = build(add, tail)
    while len(out) > limit and tail:
        tail = tail[:-1]
        out = build(add, tail)
    return out


NOT_PHOTO = "photograph, photo, photorealistic, realistic photo, 3d render"
# 2026-11-24 M4 live: Lustify v8 (photo-trained) drew "watercolor" as a photo and "comic book" as a cinematic still.


STUDY_NEG = ("child, teen, minor, young-looking, youthful face, school uniform, "
             "extra fingers, extra toes, missing fingers, extra limbs, deformed anatomy, cropped body part, blurry, "
             "asymmetric face, distorted face, warped features, mixed-sex anatomy, sexual pose, explicit, "
             "lingerie, lace, thong, sheer fabric, glamour, boudoir, pin-up")
STUDY_PHOTO_NEG = "flayed, ecorche, exposed muscle, skeleton, skull, mannequin, statue, plastic, bandage, tape, brace"
STUDY_DRAWN_NEG = "full body, full skeleton, multiple views, sketch sheet"
# M3 run (2026-11-25 10:28): 'biceps' made Juggernaut flex; knees got kinesiology tape; soles drew foot tops. M3c (14:27): global fixes failed → per-part 'nx'.
# 2026-11-25 run 1: Juggernaut drew skinned/écorché bodies and a mannequin for photos; SDXL base drew whole skeletons
# and skull sheets for single parts; run 2-3: Female figure drifted to lingerie on Juggernaut — negatives alone didn't stop it, so lower-body presets ask for plain briefs; Lustify (Venice) sexualised hips/thighs/stomach — Study never goes to Venice.
# 2026-11-25 anatomy study (Scott): every 🦴 Study pick carries an adult-only guard and the usual anatomy failures.


def study(names: list[str], cat: dict | None = None) -> bool:
    idx = _index(cat or catalog())
    return any(idx.get(n.lower(), ("",))[0] == "study" for n in names)


def negative(names: list[str], base: str, cat: dict | None = None) -> str:
    """The no-text negative, plus NOT_PHOTO when the Look picks a non-photo medium or a drawn style,
    plus STUDY_NEG when a 🦴 Study pick is in the Look."""
    cat = cat or catalog()
    idx = _index(cat)
    drawn = any(idx.get(n.lower(), ("",))[0] in ("medium", "style") and n.lower() not in ("photo", "realism", "3d render")
                for n in names)
    out = f"{base}, {NOT_PHOTO}" if drawn and not photo(names) else base
    if not study(names, cat):
        return out
    extra = STUDY_PHOTO_NEG if photo(names) or not drawn else STUDY_DRAWN_NEG
    if drawn and not photo(names) and not any(n.lower() == "face study" for n in names):
        extra += ", skull"
    # 🦴 per-part negatives (2026-11-25 M3c: neck drew faces, knees got tape, soles drew foot tops — global negatives can't say "no face" for one part)
    own = [it["nx"] for n in names for _t, it in [idx.get(n.lower(), (None, None))] if it and it.get("nx")]
    if own:
        extra += ", " + ", ".join(own)
    return f"{out}, {STUDY_NEG}, {extra}"


def photo(names: list[str]) -> bool:
    return any(n.lower() in ("photo", "35mm film", "polaroid") for n in names)


def has_look_style(names: list[str], cat: dict | None = None) -> bool:
    """True when the Look already says the medium or style — the ❓ Style question is then skipped."""
    idx = _index(cat or catalog())
    return any(idx.get(n.lower(), ("",))[0] in ("medium", "style") for n in names)


def drawn_medium(names: list[str], cat: dict | None = None) -> str:
    """The Look's drawn/painted medium words ("charcoal drawing") — "" for a photo Look or none (2026-11-26)."""
    if not names or photo(names) or not has_look_style(names, cat):
        return ""
    head = parts(names, cat)[0]
    return head[0].split(",")[0].strip() if head else ""


PHOTO_WORDS = re.compile(r"\b(photo-?realistic|hyper-?realistic|ultra-?realistic|photorealism|realistic photo(?:graph)?|photograph(?:y|ic)?|"
                         r"photo|dslr|35 ?mm|50 ?mm|85 ?mm|f/ ?\d+(?:\.\d+)?|bokeh|shot on [\w\- ]+?(?=[,.;]|$)|"
                         r"cinematic still|film still|raw photo|8k uhd|canon|nikon|sony a\d+|lens)\b", re.I)


def strip_photo_words(text: str) -> str:
    """A drawn Look: the writer's photo phrases ("shot on 35mm, bokeh, photorealistic") fought the medium — live 2026-11-26,
    Charcoal came out photo-like twice. Whole phrases with a photo word are dropped from the writer's detail only, never
    from his words."""
    out = []
    for sent in re.split(r"(?<=[.;])\s+", (text or "").strip()):
        end = sent[-1] if sent[-1:] in ".;" else ""
        keep = [ph.strip() for ph in re.split(r",", sent.rstrip(".;")) if ph.strip() and not PHOTO_WORDS.search(ph)]
        if keep:
            out.append(", ".join(keep) + end)
    return " ".join(out).strip()


# ---------- saved Looks + last Look ----------
def _file() -> Path:
    return config.home() / "saved_looks.json"


def _read() -> dict:
    try:
        d = json.loads(_file().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(d: dict) -> None:
    f = _file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(f)


def saved() -> dict:
    d = _read()
    return {"saved": [s for s in d.get("saved") or [] if isinstance(s, dict) and s.get("name")], "last": d.get("last") or []}


def save(name: str, names: list[str]) -> dict:
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:40]
    kept, _ = normalize([str(n) for n in names or []])
    if not name:
        return {"ok": False, "icon": "✏️", "message": "Give the Look a name first."}
    if not kept:
        return {"ok": False, "icon": "🎨", "message": "Pick at least one chip to save."}
    with _lock:
        d = _read()
        rest = [s for s in d.get("saved") or [] if isinstance(s, dict) and str(s.get("name", "")).lower() != name.lower()]
        d["saved"] = [{"name": name, "look": kept}] + rest[:39]
        _write(d)
    return {"ok": True, **saved()}


def delete(name: str) -> dict:
    with _lock:
        d = _read()
        d["saved"] = [s for s in d.get("saved") or [] if str(s.get("name", "")).lower() != str(name or "").lower()]
        _write(d)
    return {"ok": True, **saved()}


def remember_last(names: list[str]) -> None:
    if not names:
        return
    with _lock:
        d = _read()
        d["last"] = list(names)
        _write(d)


def public() -> dict:
    """What the 🎨 Look dialog needs: the catalog plus saved Looks and the last one used."""
    cat = catalog()
    return {"ok": True, "tabs": cat["tabs"], "max_total": int(cat.get("max_total") or 8), "clash": cat.get("clash") or [],
            **saved()}


# 🖌 mage M5 (2026-11-28): the anime (tag) model needs the medium as a booru tag — `watercolor \(medium\)` alone gave most of
# the look in the 2026-11-27 Illustrious A/B; a plain "watercolor" phrase did much less. Parentheses escaped: ComfyUI reads
# bare ( ) as weights. Tag names are Danbooru's; unverified ones are left out rather than guessed.
MEDIUM_TAGS = {
    "oil painting": "oil painting \\(medium\\)", "watercolor": "watercolor \\(medium\\)",
    "acrylic": "acrylic paint \\(medium\\)", "gouache": "gouache \\(medium\\)", "charcoal": "charcoal \\(medium\\)",
    "pencil sketch": "graphite \\(medium\\)", "colored pencil": "colored pencil \\(medium\\)",
    "soft pastel": "pastel \\(medium\\)", "ink wash": "ink wash painting", "impressionism": "impressionism",
}
_MEDIUM_WORDS = ((r"\bwater ?colou?r", "watercolor"), (r"\boil[- ]paint|\bimpasto\b", "oil painting"), (r"\bgouache\b", "gouache"),
                 (r"\bcharcoal\b", "charcoal"), (r"\bink wash\b|\bsumi-?e\b", "ink wash"))
TRAD = ("oil painting", "watercolor", "acrylic", "gouache", "charcoal", "pencil sketch", "colored pencil", "soft pastel", "ink wash")


def medium_tags(names: list[str], words: str = "") -> list[str]:
    """Booru medium tags for the Look's painting/drawing chips and his own words ("watercolour", "impasto"), plus
    `traditional media` once. [] for a photo / digital / no-medium picture."""
    import re as _re
    keys = [n.lower() for n in names or [] if n.lower() in MEDIUM_TAGS]
    low = (words or "").lower()
    keys += [k for pat, k in _MEDIUM_WORDS if _re.search(pat, low) and k not in keys]
    out = list(dict.fromkeys(MEDIUM_TAGS[k] for k in keys))
    if any(k in TRAD for k in keys):
        out.append("traditional media")
    return out


def with_medium(prompt: str, tags: list[str]) -> tuple[str, list[str]]:
    """Put the medium tags missing from a tag prompt at its front. (prompt, added)."""
    low = (prompt or "").lower().replace("\\", "")
    add = [t for t in tags if t.lower().replace("\\", "") not in low]
    return ((", ".join(add) + ", " + prompt) if add and prompt else prompt), add

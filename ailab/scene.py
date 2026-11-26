"""🎬 Production (2026-11-26, Scott: "organizing a cast for a hollywood film … interviewed by the crew … setting the scene").

Casting = the project's cast (leads, 🎭 global cast) plus 0–4 extras the Lab designs itself (a description from Scott
is optional). The crew interview asks one thing at a time — subject, action, setting, time, weather, shot, angle, lens,
depth of field, composition, negative space, camera motion, reference style, sound, what to keep out — with ready
answers, a write-in, or "crew decides".

Clean with 🎨 Look: lighting, mood, medium, style, colour and texture questions SHOW the Look's own tabs and their
answers land in the Look line. Nothing here repeats a Look chip name (tested).

It rides in the task like Look does, right after Scott's words:
    Scene: shot=Close-up shot · angle=Looking up at them · setting=an abandoned mall
    Extras: 3 · a tired courier · a street musician
Prompt order: Scott's words → subject/action/setting → (Look head → writer detail → Look tail) → extras → scene tail.
"Keep out" goes to the negative prompt; sound words only reach a video prompt.
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path

from . import config

DEFAULT = Path(__file__).with_name("scene.json")
SEP = " · "
SCENE_RX = re.compile(r"^Scene:\s*(.*)$", re.M)
EXTRAS_RX = re.compile(r"^Extras:\s*(.*)$", re.M)
LINES_RX = re.compile(r"^(?:Scene|Extras):.*(?:\n|$)", re.M)
PROMPT_MAX = 1500
VALUE_MAX = 120
_lock = threading.Lock()


def catalog() -> dict:
    cat = json.loads(DEFAULT.read_text(encoding="utf-8"))
    over = config.home() / "scene.json"
    try:
        extra = json.loads(over.read_text(encoding="utf-8")) if over.is_file() else {}
    except (OSError, ValueError):
        extra = {}
    if extra:
        qs = {q["id"]: q for q in cat["questions"]}
        for q in extra.get("questions") or []:
            if isinstance(q, dict) and q.get("id"):
                if q.get("off"):
                    qs.pop(q["id"], None)
                else:
                    qs[q["id"]] = q
        cat["questions"] = list(qs.values())
        if "max_extras" in extra:
            cat["max_extras"] = extra["max_extras"]
    return cat


def clean(v) -> str:
    """A write-in as one safe line piece: no line breaks, no separators, no lab-line look."""
    v = re.sub(r"[\r\n·|]+", " ", str(v or ""))
    return re.sub(r"\s+", " ", v).strip(" .;,")[:VALUE_MAX]


def from_task(words: str) -> list[tuple[str, str]]:
    """[(question id, answer)] from the task's Scene: line(s). A piece with no `id=` is kept under "note"."""
    out: list[tuple[str, str]] = []
    for m in SCENE_RX.findall(words or ""):
        for piece in re.split(r"\s*[·|]\s*", m):
            q, eq, v = piece.partition("=")
            q, v = (q.strip().lower(), clean(v)) if eq else ("note", clean(piece))
            if v and (q, v.lower()) not in [(a, b.lower()) for a, b in out]:
                out.append((q, v))
    return out


def extras_from(words: str, cat: dict | None = None) -> tuple[int, list[str]]:
    """(how many extras, the descriptions Scott gave — may be fewer than the count)."""
    m = EXTRAS_RX.search(words or "")
    if not m:
        return 0, []
    bits = [b.strip() for b in re.split(r"\s*[·|]\s*", m.group(1))]
    n = int(bits[0]) if bits and bits[0].isdigit() else 0
    top = int((cat or catalog()).get("max_extras") or 4)
    n = max(0, min(top, n))
    return n, [clean(b) for b in bits[1:] if clean(b)][:n]


def line(pairs: list[tuple[str, str]]) -> str:
    return "Scene: " + SEP.join(f"{q}={clean(v)}" for q, v in pairs if clean(v)) if pairs else ""


def extras_line(n: int, descs: list[str] | None = None) -> str:
    return SEP.join([f"Extras: {int(n)}"] + [clean(d) for d in descs or [] if clean(d)]) if n else ""


def strip_lines(words: str) -> str:
    return LINES_RX.sub("", words or "").strip()


def parts(pairs: list[tuple[str, str]], kind: str = "picture", cat: dict | None = None) -> dict[str, list[str]]:
    """Answers → prompt words by place: front · tail · neg · sound. A chip sends its `p` words; a write-in its own words.
    Video-only questions are left out of a picture; questions owned by the 🎨 Look are not ours to send."""
    cat = cat or catalog()
    qs = {q["id"]: q for q in cat["questions"]}
    out: dict[str, list[str]] = {"front": [], "tail": [], "neg": [], "sound": []}
    for qid, v in pairs:
        q = qs.get(qid) or {}
        if q.get("look") or (q.get("kinds") and kind not in q["kinds"]):
            continue
        item = next((i for i in q.get("items") or [] if i["n"].lower() == v.lower()), None)
        words = (item.get("p") or item["n"]) if item else v
        if qid == "reference" and not item and not re.match(r"(?i)^(in the style of|like|inspired by)\b", words):
            words = f"in the style of {words}"
        if qid == "setting" and not item and not re.match(r"(?i)^(set|in|on|at|inside|under|by)\b", words):
            words = f"setting: {words}"
        place = q.get("to") or "tail"
        if words and words.lower() not in [w.lower() for w in out[place]]:
            out[place].append(words)
    return out


def is_production(words: str) -> bool:
    return bool(SCENE_RX.search(words or "") or EXTRAS_RX.search(words or ""))


def leads(run, words: str) -> list[dict]:
    """🎭 The leads of a 🎬 Production run: the project's chosen cast — those named in his words, else all (3 at most).
    Live 2026-11-26: a tapped lead changed nothing, a plain picture never looked at the cast. Never a blocker."""
    if not is_production(words) or not getattr(run, "connected", False):
        return []
    got = getattr(run, "_scene_leads", None)
    if got is not None:
        return got
    out: list[dict] = []
    try:
        from . import cast
        for cid in cast.chosen(run.root)["ids"]:
            c = run.lab.mcp.call("cast_get", {"id": cid})
            out.append({"id": cid, "name": str(c.get("name", "")), "brief": str(c.get("brief", "")), "anchor_path": str(c.get("anchor_path", ""))})
    except Exception as e:                                       # noqa: BLE001
        if type(e).__name__ in ("Stopped", "SpendBlocked", "PrivacyRefused"):
            raise
    low = strip_lines(words).lower()
    named = [c for c in out if c["name"] and re.search(rf"\b{re.escape(c['name'].lower())}\b", low)]
    run._scene_leads = (named or out)[:3]
    return run._scene_leads


def lead_refs(run, words: str) -> list[str]:
    return [c["anchor_path"] for c in leads(run, words) if c["anchor_path"] and Path(c["anchor_path"]).is_file()]


def extras_words(n: int, descs: list[str], seed: int | None = None, avoid: str = "") -> tuple[str, list[str]]:
    """The extras sentence + every extra's description (Scott's first, the rest designed to differ from each other
    and — `avoid` = the leads' briefs — never sharing a lead's hair or outfit colour: live, the lead took an extra's orange)."""
    if n <= 0:
        return "", []
    from . import cast
    made = list(descs[:n])
    if len(made) < n:
        av, pool = avoid.lower(), []
        for k in range(4):                                       # a few designs → enough people who differ from the leads
            pool += cast.design(cast.MAX_N, None if seed is None else seed + k)
        pool.sort(key=lambda b: (b["traits"]["hair_colour"].lower() in av) + (b["traits"]["outfit_colour"].lower() in av))
        seen: set[str] = set()
        for b in pool:
            t = b["traits"]
            if len(made) >= n:
                break
            if t["hair_colour"] in seen or t["outfit_colour"] in seen:
                continue
            seen |= {t["hair_colour"], t["outfit_colour"]}
            art = "an" if t["outfit_colour"][:1].lower() in "aeiou" else "a"
            made.append(f"a {b.get('who', 'person')} with {t['hair_colour']} hair in {art} {t['outfit_colour']} outfit")
    who = "one extra" if n == 1 else f"{n} extras"
    return (f"Far behind the main subject, small and out of focus, {who}: {'; '.join(made)}"
            f"{'' if n == 1 else ' — each a different person'}"), made


def apply(prompt: str, mine: str, words: str, kind: str = "picture", limit: int = PROMPT_MAX, seed: int | None = None,
          avoid: str = "") -> tuple[str, dict]:
    """The prompt with the scene in it. Scott's words stay first and whole; front answers + extras follow them; tail
    answers close the prompt (dropped from the end only if the model's limit is hit). Returns (prompt, what was added)."""
    pairs = from_task(words)
    n, descs = extras_from(words)
    if not pairs and not n:
        return prompt, {}
    p = parts(pairs, kind)
    ex, made = extras_words(n, descs, seed, avoid)
    low = prompt.lower()
    front = [w for w in p["front"] if w.lower() not in low]
    tail = [w for w in p["tail"] if w.lower() not in low]
    sound = p["sound"] if kind == "video" else []
    mine = (mine or "").strip().rstrip(".")
    body = prompt.strip().rstrip(".")
    if front:
        f = ", ".join(front)
        if mine and body.startswith(mine):
            rest = body[len(mine):].lstrip(" .")
            body = ". ".join(x for x in (mine, f, rest) if x)
        else:
            body = f"{body}. {f}"
    if ex:                                                   # live 2026-11-26: right after his words the extras became the subject
        body = f"{body}. {ex}"                               # (a "street musician" extra replaced the lead) — they go after the detail

    def build(t: list[str]) -> str:
        return body + (". " + ", ".join(t) if t else "") + ("." if not sound else ". Sound: " + ", ".join(sound) + ".")

    out = build(tail)
    while len(out) > limit and tail:
        tail = tail[:-1]
        out = build(tail)
    return out, {"scene": [list(x) for x in pairs], "front": p["front"], "tail": tail, "keep_out": p["neg"], "sound": sound,
                 "extras": made, "prompt_chars": len(out)}


def for_writer(words: str) -> str:
    """The task as the writer model sees it: no Extras line (live 2026-11-26: the writer gave an extra a whole sentence
    and the picture model made him the subject). Scene answers stay — they are choices, like the Look."""
    return EXTRAS_RX.sub("", words or "").replace("\n\n", "\n").strip()


def tag_words(words: str, kind: str = "picture") -> list[str]:
    """Front + tail words for the anime tag prompt (extras ride in the detail there)."""
    p = parts(from_task(words), kind)
    return p["front"] + p["tail"]


def negative(words: str, base: str) -> str:
    neg = parts(from_task(words))["neg"]
    return f"{base}, {', '.join(neg)}" if neg else base


def summary(words: str) -> str:
    pairs, (n, _d) = from_task(words), extras_from(words)
    bits = [v for _q, v in pairs] + ([f"+{n} extra{'s' if n != 1 else ''}"] if n else [])
    return SEP.join(bits)


# ---------- saved Scenes (a Scene = interview answers + extras + the Look that went with it) ----------
def _file() -> Path:
    return config.home() / "saved_scenes.json"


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


def saved() -> list[dict]:
    return [s for s in _read().get("saved") or [] if isinstance(s, dict) and s.get("name")]


def save(name: str, b: dict) -> dict:
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:40]
    pairs = [(str(x[0]).lower()[:24], clean(x[1])) for x in (b.get("scene") or []) if isinstance(x, (list, tuple)) and len(x) == 2 and clean(x[1])][:40]
    ex = b.get("extras") if isinstance(b.get("extras"), dict) else {}
    n = max(0, min(int(catalog().get("max_extras") or 4), int(ex.get("n") or 0)))
    look = [clean(x) for x in (b.get("look") or []) if clean(x)][:12]
    if not name:
        return {"ok": False, "icon": "✏️", "message": "Give the Scene a name first."}
    if not pairs and not n and not look:
        return {"ok": False, "icon": "🎬", "message": "Answer at least one question to save a Scene."}
    with _lock:
        d = _read()
        rest = [s for s in d.get("saved") or [] if isinstance(s, dict) and str(s.get("name", "")).lower() != name.lower()]
        d["saved"] = [{"name": name, "scene": [list(p) for p in pairs], "look": look,
                       "extras": {"n": n, "descs": [clean(x) for x in (ex.get("descs") or [])][:n]}}] + rest[:39]
        _write(d)
    return {"ok": True, "saved": saved()}


def delete(name: str) -> dict:
    with _lock:
        d = _read()
        d["saved"] = [s for s in d.get("saved") or [] if str(s.get("name", "")).lower() != str(name or "").lower()]
        _write(d)
    return {"ok": True, "saved": saved()}


# ---------- 🎞 Lens test wall: one base picture re-made once per answer (files only here; filled by tools/lens_wall.py) ----------
def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")


def samples_dir() -> Path:
    return config.home() / "scene_samples"


def sample_name(qid: str, answer: str) -> str:
    """File stem for one answer's sample. Look-owned questions use the Look tab id (`look-mood__moody`)."""
    return f"{slug(qid)}__{slug(answer)}"


def samples() -> dict:
    d = samples_dir()
    try:
        files = sorted(f.name for f in d.iterdir() if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    except OSError:
        files = []
    have = {f.rsplit(".", 1)[0]: f for f in files}
    return {"base": have.pop("base", ""), "have": have}


def sample_file(name: str) -> Path | None:
    f = samples_dir() / Path(str(name or "")).name
    return f if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") else None


def public() -> dict:
    cat = catalog()
    return {"ok": True, "crew": cat["crew"], "questions": cat["questions"], "max_extras": int(cat.get("max_extras") or 4),
            "saved": saved(), "samples": samples()}

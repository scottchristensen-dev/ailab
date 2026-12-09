"""🧬 Character LoRA (character projects M6, Scott 2026-12-08 pick 1 — docs/RESEARCH_2026-12-08_character-lora.md).

One LoRA per character VERSION (a 🔁 Remake to v2 needs its own). Steps, each one Scott's tap:
  1 🧺 Picture set ($0, gandalf)  the card's body views + anchor + solo storyboard pictures of this version, topped up to
                                  TARGET with local Klein pictures from the front view (new angles, plain backdrop).
                                  Each picture gets a caption that starts with the character's trigger word.
  2 ✅ Approve                    he looks at the set (✕ drops a bad picture) — nothing leaves gandalf before this.
  3 ▶ Train (two taps, money)     Hermes lora_train → a rented SaladCloud card (≈ $0.2–0.5, capped) → char-<name>-v<n>.safetensors
  4 🧪 A/B                        up to 4 storyboard beats re-made with the LoRA, shown beside the originals.
  5 ✅ Use it in this project     storyboard pictures of beats with this character then ride with the LoRA + trigger word.
Files: ~/hermes-data/ailab/character-loras/<cid>-v<n>/ (state.json, NNN.jpg + NNN.txt, set.zip, ab/, ckpt/).

L1 (2026-12-09, docs/RESEARCH_2026-12-09_lora-system-audit.md §4): captions are built from parts
`<trigger> <class>, <framing>, <pose>, <expression>, <outfit>, <backdrop>, <light>` with the character's name and fixed
looks (hair / eye / skin / body words from the card) stripped, so those stay in the LoRA and not in the words. Outfit mode
"body" (default) describes clothing (or "bare") so it stays promptable; "signature" leaves it out so it fuses. Each picture
keeps src (yours = human-approved, made = Klein top-ups); the zip has yours/ + made/ (Hermes gives yours 2 repeats).
Storyboard pictures made WITH a character LoRA are skipped (lineage rule). doctor() checks the set; ✅ waits on its blocks.
"""
from __future__ import annotations

import base64
import io
import json
import re
import time
import zipfile
from pathlib import Path

from . import charproj as CP
from . import config

TARGET = 24
MIN_SET = 15
SHORT_SIDE_MIN = 768
DUPE_BITS = 6                     # dHash (64 bit) Hamming distance at or under this = near-duplicate
BLUR_Z = 3.0                      # robust z-score (median / MAD) below the set's own sharpness = blur outlier
MADE_MAX = 0.7
OUTFITS = ("body", "signature")
LONG_SIDE = 1024
STRENGTH = 0.9
AB_MAX = 4
BACKDROP = "plain light grey studio backdrop, soft even light"
# Top-up shots (L1): 12 plain-backdrop angles + 6 varied scene/light + 6 expressions, interleaved so a short run covers all three.
_GREY, _EVEN = "plain light grey studio backdrop", "soft even light"
TOPUP = [{"framing": f, "pose": p, "expression": e, "backdrop": _GREY, "light": _EVEN} for f, p, e in [
    ("close-up portrait of the face", "looking at the camera", "calm"),
    ("head and shoulders, three-quarter view", "looking to the left", ""),
    ("head and shoulders, three-quarter view", "looking to the right", "slight smile"),
    ("upper body, facing the camera", "arms relaxed", ""),
    ("full body", "walking toward the camera", ""),
    ("full body", "sitting on a plain stool, hands on knees", ""),
    ("full body from behind", "looking back over the shoulder", ""),
    ("close-up of the face in profile", "looking right", ""),
    ("upper body", "arms raised, stretching", ""),
    ("full body, low camera angle", "standing tall", ""),
    ("head and shoulders, high camera angle", "looking up at the camera", ""),
    ("full body", "standing, weight on one leg, hand on hip", ""),
]]
TOPUP_SCENE = [{"framing": f, "pose": p, "backdrop": b, "light": li} for f, p, b, li in [
    ("upper body", "standing by a window", "bright room", "soft window light"),
    ("full body", "standing outdoors", "open field at dusk", "warm dusk light"),
    ("upper body", "sitting in an armchair", "cosy living room", "warm lamp light"),
    ("full body", "walking", "city street", "overcast daylight"),
    ("upper body, three-quarter view", "standing", "dark studio", "studio rim light"),
    ("full body", "sitting on the floor", "sunlit room", "bright sunlight"),
]]
TOPUP_FACE = [{"framing": "close-up portrait of the face", "pose": "looking at the camera", "expression": e,
               "backdrop": _GREY, "light": _EVEN} for e in ("neutral", "smiling", "laughing", "surprised", "serious", "thinking")]


def topups() -> list[dict]:
    """Angles · scenes · faces round-robin, then the rest of the angles."""
    out, lists = [], [TOPUP, TOPUP_SCENE, TOPUP_FACE]
    for i in range(max(len(x) for x in lists)):
        out += [x[i] for x in lists if i < len(x)]
    return out


VIEW_WORDS = {"view-front": "full body, front view", "view-side": "full body, side view",
              "view-back": "full body, back view", "view-side-left": "full body, left side view"}
PART_ORDER = ("framing", "pose", "expression", "outfit", "backdrop", "light")
LOOK_NOUN = r"(?:hair|eyes?|skin|complexion|freckles|build|figure|frame|physique|body)"
BODY_WORDS = {"tall", "short", "petite", "slim", "slender", "thin", "skinny", "curvy", "voluptuous", "muscular", "athletic",
              "toned", "stocky", "plump", "chubby", "heavyset", "lanky", "busty", "pale", "tanned", "freckled", "broad-shouldered"}
CLOTHES = r"(?:skirt|dress|shorts|sleeves?|jacket|coat|top|shirt|boots|trousers|pants|hair)"
TRAIT_STRIP = ("hair_colour", "hair_length", "skin_tone", "build", "height")


class LoraError(CP.ProjError):
    pass


def cls_for(card: dict) -> str:
    """The class word: woman / man / person (default). Never a childlike word."""
    g = str(card.get("gender") or card.get("sex") or (card.get("traits") or {}).get("gender") or "").lower()
    if g in ("f", "female", "woman"):
        return "woman"
    if g in ("m", "male", "man"):
        return "man"
    return "person"


def identity(card: dict, c: dict | None = None) -> dict:
    """What the LoRA must learn and the captions must NOT say: {names, desc (words before hair/eyes/skin…), body}."""
    name = str((card or {}).get("name") or (c or {}).get("name") or "").strip()
    names = {n.lower() for n in [name, *re.split(r"[\s-]+", name)] if len(n) >= 2}      # full name, first name, surname
    desc, body = set(), set()
    tr = (card or {}).get("traits") or {}
    for k in TRAIT_STRIP:
        v = str(tr.get(k) or "").strip().lower()
        if not v:
            continue
        (desc if k in ("hair_colour", "hair_length", "skin_tone") else body).update(w for w in re.split(r"[\s,]+", v) if len(w) > 1)
    text = " , ".join([str((card or {}).get("brief") or ""), str(((c or {}).get("look") or {}).get("notes") or "")]).lower()
    for chunk in re.split(r"[,;.]|\band\b|\bwith\b", text):
        ws = re.findall(r"[a-z][a-z-]*", chunk)
        if not ws:
            continue
        if re.search(r"\b" + LOOK_NOUN + r"\b", chunk):
            desc.update(w for w in ws if not re.fullmatch(LOOK_NOUN, w) and w not in ("a", "an", "the", "her", "his", "their", "of"))
        body.update(w for w in ws if w in BODY_WORDS)
    return {"names": sorted(names), "desc": sorted(desc), "body": sorted(body - desc)}


def strip(text: str, ident: dict) -> str:
    """Take the name and the fixed looks out of caption words; keep the rest readable ("her dark hair" → "her hair")."""
    t = " " + str(text or "") + " "
    for n in sorted(ident.get("names") or [], key=len, reverse=True):
        t = re.sub(r"\b" + re.escape(n) + r"(?:'s|’s)?\b", " ", t, flags=re.I)
    for w in sorted(ident.get("desc") or [], key=len, reverse=True):     # descriptor right before hair/eyes/skin (chains too)
        for _ in range(3):
            t = re.sub(r"\b" + re.escape(w) + r"[\s,-]+(?=(?:[a-z-]+[\s,-]+){0,2}" + LOOK_NOUN + r"\b)", " ", t, flags=re.I)
    for w in sorted(ident.get("body") or [], key=len, reverse=True):
        t = re.sub(r"\b" + re.escape(w) + r"\b(?![\s-]+" + CLOTHES + r"\b)", " ", t, flags=re.I)
    t = re.sub(r"\b(with|and)\s+(?=[,.]|$)", " ", t.strip(), flags=re.I)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s*,(\s*,)+", ",", t)
    t = re.sub(r"\s+([,.])", r"\1", t)
    return t.strip(" ,.;")


def caption(trig: str, cls: str, parts: dict, ident: dict | None = None) -> str:
    """<trigger> <class>, <framing>, <pose>, <expression>, <outfit>, <backdrop>, <light> — empty parts dropped."""
    bits = [strip(str((parts or {}).get(k) or ""), ident or {}) for k in PART_ORDER]
    return ", ".join([f"{trig} {cls or 'person'}".strip()] + [b for b in bits if b])


def root() -> Path:
    return config.files_home() / "character-loras"


def _key(cid: str, ver: int) -> str:
    if not re.fullmatch(r"[a-z0-9-]{3,60}", cid or ""):
        raise LoraError("bad_id", "❓", "That is not a character id.")
    return f"{cid}-v{int(ver)}"


def set_dir(cid: str, ver: int) -> Path:
    return root() / _key(cid, ver)


def trigger_for(name: str) -> str:
    w = re.sub(r"[^a-z]", "", (name or "").lower())[:20] or "person"
    return (w + "chr") if len(w) >= 1 else "personchr"


def lora_name(c: dict) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (c.get("name") or c["id"]).lower()).strip("-")[:40] or "char"
    return f"{slug}-v{int(c.get('version') or 1)}"


def load(cid: str, ver: int) -> dict:
    try:
        return json.loads((set_dir(cid, ver) / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"state": "none", "pics": []}


def save(cid: str, ver: int, st: dict) -> dict:
    d = set_dir(cid, ver)
    d.mkdir(parents=True, exist_ok=True)
    st["updated"] = time.time()
    tmp = d / "state.tmp"
    tmp.write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(d / "state.json")
    return st


def _cast(p: dict, cid: str) -> dict:
    c = next((x for x in p.get("cast", []) if x["id"] == cid), None)
    if not c:
        raise LoraError("not_found", "🎭", "That character isn't in this project.")
    return c


def lane(p: dict) -> str:
    """Anything not 🟢 all-ages is sent as lane B (adult art switch on SaladCloud)."""
    return "A" if p.get("rating") == "all" else "B"


def _jpeg(b: bytes) -> bytes:
    from PIL import Image                                        # noqa: PLC0415
    im = Image.open(io.BytesIO(b)).convert("RGB")
    im.thumbnail((LONG_SIDE, LONG_SIDE))
    out = io.BytesIO()
    im.save(out, "JPEG", quality=92)
    return out.getvalue()


def _closet_words(c: dict, mcp) -> str:
    ids = (c.get("look") or {}).get("closet") or []
    if not ids:
        return ""
    try:
        items = {w["id"]: w for w in mcp.call("wardrobe_list", {}).get("items", [])}
    except Exception:                                            # noqa: BLE001 — no wardrobe: the ids stand in
        items = {}
    return ", ".join(str((items.get(i) or {}).get("words") or (items.get(i) or {}).get("name") or i) for i in ids)[:160]


def _lora_board(b: dict, trig: str) -> list[str]:
    """The character LoRAs a storyboard picture rode with (L1 lineage rule). Older boards: the trigger word in its prompt."""
    hit = [x for x in b.get("loras") or [] if str(x).startswith("char-")]
    if not hit and trig and re.search(r"\b" + re.escape(trig) + r"\b", str(b.get("prompt") or "")):
        hit = [f"{trig} (trigger in the prompt)"]
    return hit


def sources(p: dict, c: dict, mcp, skipped: list | None = None) -> list[tuple[str, dict]]:
    """(absolute picture path, caption parts) the set starts from: body views, anchor, solo storyboards of this exact
    version from every project. A storyboard made with a character LoRA is skipped (would teach its own mistakes)."""
    out: list[tuple[str, dict]] = []
    trig = trigger_for(c.get("name") or "")
    try:
        lay = mcp.call("cast_layers", {"id": c["id"]}).get("layers") or {}
    except Exception:                                            # noqa: BLE001
        lay = {}
    for e in lay.get("body") or []:
        tag = next((t for t in e.get("tags") or [] if t in VIEW_WORDS), "")
        if e.get("abs"):
            out.append((e["abs"], {"framing": VIEW_WORDS.get(tag, "full body"), "pose": "standing", "_bare": True}))
    if c.get("anchor_path"):
        out.append((c["anchor_path"], {"framing": "full body, front view", "pose": "standing", "_bare": True}))
    from . import charstory as CS                                # noqa: PLC0415
    for row in CP.listing():
        try:
            q = CP.load(row["id"])
        except CP.ProjError:
            continue
        me = next((x for x in q.get("cast", []) if x["id"] == c["id"] and int(x.get("version") or 1) == int(c.get("version") or 1)), None)
        if not me:
            continue
        for s in (q.get("story") or {}).get("beats") or []:
            b = s.get("board") or {}
            if b.get("file") and not b.get("stale") and (s.get("who") or []) == [me.get("name")]:
                lor = _lora_board(b, trig)
                if lor:
                    if skipped is not None:
                        skipped.append({"pid": q["id"], "k": s.get("k"), "loras": lor})
                    continue
                out.append((str(CS.board_dir(q["id"]) / b["file"]),
                            {"pose": (s.get("action") or "")[:160], "_bare": CS.bare_beat(q, s)}))
    seen, uniq = set(), []
    for path, parts in out:
        if path not in seen and Path(path).is_file():
            seen.add(path)
            uniq.append((path, parts))
    return uniq


def _outfit(parts: dict, mode: str, closet: str) -> str:
    if mode == "signature":
        return ""
    return "bare" if parts.get("_bare", True) or not closet else closet


def _cap_for(st: dict, x: dict, ident: dict) -> str:
    parts = {k: v for k, v in (x.get("parts") or {}).items() if not k.startswith("_")}
    parts["outfit"] = _outfit(x.get("parts") or {}, st.get("outfit") or "body", st.get("closet") or "")
    return caption(st["trigger"], st.get("cls") or "person", parts, ident)


def build(p: dict, cid: str, mcp, note) -> dict:
    """🧺 Make the picture set (blocking — run in a job). Local Klein only ($0)."""
    from . import makers_chat as MK                              # noqa: PLC0415
    c = _cast(p, cid)
    ver, trig = int(c.get("version") or 1), trigger_for(c.get("name") or "")
    try:
        card = mcp.call("cast_get", {"id": cid}) or {}
    except Exception:                                            # noqa: BLE001
        card = {}
    ident = identity({**card, "name": card.get("name") or c.get("name")}, c)
    old = load(cid, ver)
    st = {"state": "building", "version": ver, "trigger": trig, "name": lora_name(c), "pics": [], "at": time.time(),
          "outfit": old.get("outfit") if old.get("outfit") in OUTFITS else "body", "cls": cls_for(card),
          "closet": _closet_words(c, mcp), "ident": ident, "skipped": []}
    d = set_dir(cid, ver)
    d.mkdir(parents=True, exist_ok=True)
    for f in list(d.glob("[0-9][0-9][0-9].*")):
        f.unlink()
    pics: list[dict] = []

    def add(b: bytes, parts: dict, src: str) -> None:
        n = f"{len(pics):03d}"
        (d / f"{n}.jpg").write_bytes(_jpeg(b))
        x = {"n": n, "src": src, "parts": parts}
        x["caption"] = _cap_for(st, x, ident)
        (d / f"{n}.txt").write_text(x["caption"], encoding="utf-8")
        pics.append(x)

    for path, parts in sources(p, c, mcp, st["skipped"])[:TARGET]:
        try:
            add(Path(path).read_bytes(), parts, "yours")
        except Exception:                                        # noqa: BLE001 — an unreadable picture is skipped
            continue
    note(f"🧺 {len(pics)} pictures from the card and storyboards" + (f" · {len(st['skipped'])} skipped (made with a LoRA)" if st["skipped"] else ""))
    ref = MK._ref(mcp, c)
    bare = not (c.get("look") or {}).get("closet")
    j = {"privacy": "", "steps": [], "usd": 0.0}
    shots = topups()
    i = 0
    while len(pics) < TARGET and i < len(shots) and ref:
        shot = shots[i]
        i += 1
        words = ", ".join(v for k, v in shot.items() if v)
        note(f"🎨 Extra picture {len(pics) + 1} of {TARGET}: {words[:80]}")
        prompt = f"The same person as in the reference picture. {words}. Photo-real, sharp focus."
        try:
            r = MK.make_picture(mcp, j, prompt, [MK.REF_LOCAL], [ref], f"lora set {len(pics) + 1}", "3:4", bare=bare)
        except MK.MakerError as e:
            note(f"⚠️ {e.message[:100]}")
            continue
        add(base64.b64decode(r["b64"]), {**shot, "_bare": bare}, "made")
    if len(pics) < MIN_SET:
        raise LoraError("too_few", "🧺", f"Only {len(pics)} pictures — at least {MIN_SET} are needed. Is gandalf's picture service up?")
    st.update(state="ready", pics=pics)
    _zip(d, pics)
    st["doctor"] = doctor(d, st)
    return save(cid, ver, st)


def _zip(d: Path, pics: list[dict]) -> Path:
    z = d / "set.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:      # yours/ + made/ (Hermes gives yours 2 repeats, L2)
        for i, x in enumerate(pics):
            sub = "made" if x.get("src") == "made" else "yours"
            zf.write(d / f"{x['n']}.jpg", f"{sub}/{i:03d}.jpg")
            zf.write(d / f"{x['n']}.txt", f"{sub}/{i:03d}.txt")
    return z


# ---------------------------------------------------------------- 🩺 dataset doctor (L1; face checks are L3)
def _dhash(im) -> int:
    g = im.convert("L").resize((9, 8))
    px = g.tobytes()
    v = 0
    for r in range(8):
        for col in range(8):
            v = (v << 1) | (px[r * 9 + col] > px[r * 9 + col + 1])
    return v


def _sharp(im) -> float:
    from PIL import ImageFilter, ImageStat                       # noqa: PLC0415
    g = im.convert("L")
    g.thumbnail((512, 512))
    return float(ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).stddev[0])


def doctor(d: Path, st: dict) -> dict:
    """{ok, block[], warn[], per_pic{n: [flags]}, face: None, counts} — ✅ Approve waits while any block stands."""
    from PIL import Image                                        # noqa: PLC0415
    pics = st.get("pics") or []
    trig = st.get("trigger") or ""
    block, warn, per = [], [], {x["n"]: [] for x in pics}
    if len(pics) < MIN_SET:
        block.append(f"Only {len(pics)} pictures — at least {MIN_SET}.")
    caps = {}
    for x in pics:
        try:
            cap = (d / f"{x['n']}.txt").read_text(encoding="utf-8").strip()
        except OSError:
            cap = ""
        caps[x["n"]] = cap
        if not trig or not re.search(r"\b" + re.escape(trig) + r"\b", cap):
            per[x["n"]].append("no trigger word")
    miss = [n for n, f in per.items() if "no trigger word" in f]
    if miss:
        block.append(f"Trigger word \"{trig}\" missing from {len(miss)} caption{'s' if len(miss) > 1 else ''}.")
    same: dict[str, list] = {}
    for n, cap in caps.items():
        same.setdefault(cap.lower(), []).append(n)
    for cap, ns in same.items():
        if len(ns) > 3:
            block.append(f"{len(ns)} pictures share one caption — vary them or ✕ some.")
            for n in ns:
                per[n].append("same caption")
    hashes, sharp = {}, {}
    for x in pics:
        try:
            with Image.open(d / f"{x['n']}.jpg") as im:
                im.load()
                if min(im.size) < SHORT_SIDE_MIN:
                    per[x["n"]].append(f"small ({min(im.size)} px)")
                hashes[x["n"]] = _dhash(im)
                sharp[x["n"]] = _sharp(im)
        except OSError:
            per[x["n"]].append("unreadable")
    ns = list(hashes)
    for i, a in enumerate(ns):
        for b in ns[:i]:
            if bin(hashes[a] ^ hashes[b]).count("1") <= DUPE_BITS:
                per[a].append(f"near-copy of {b}")
                break
    if len(sharp) >= 5:
        vals = sorted(sharp.values())
        med = vals[len(vals) // 2]
        mad = sorted(abs(v - med) for v in vals)[len(vals) // 2] or 1e-6
        for n, v in sharp.items():
            if (med - v) / (1.4826 * mad) > BLUR_Z:
                per[n].append("blurry")
    made = sum(1 for x in pics if x.get("src") == "made")
    if pics and made / len(pics) > MADE_MAX:
        warn.append(f"{made} of {len(pics)} are made pictures — more of yours teach a truer likeness.")
    flagged = [n for n, f in per.items() if any(k not in ("no trigger word", "same caption") for k in f)]
    if flagged:
        warn.append(f"{len(flagged)} picture{'s' if len(flagged) > 1 else ''} flagged — look at the chips.")
    return {"ok": not block, "block": block, "warn": warn, "per_pic": {n: f for n, f in per.items() if f}, "face": None,
            "yours": len(pics) - made, "made": made, "at": time.time()}


def _redo(cid: str, ver: int, st: dict) -> dict:
    d = set_dir(cid, ver)
    _zip(d, st["pics"])
    st["doctor"] = doctor(d, st)
    return save(cid, ver, st)


def outfit(p: dict, cid: str, mode: str) -> dict:
    """👕 Body only (clothing described → stays changeable) · Signature (left out → fuses into the LoRA). Re-captions."""
    if mode not in OUTFITS:
        raise LoraError("bad_args", "❓", "outfit is body or signature.")
    c = _cast(p, cid)
    ver = int(c.get("version") or 1)
    st = load(cid, ver)
    if st.get("state") in ("training", "trained"):
        raise LoraError("not_ready", "🧬", "This version is trained — 🔁 Remake for a new outfit mode.")
    st["outfit"] = mode
    if not st.get("pics"):
        return save(cid, ver, st)
    d = set_dir(cid, ver)
    for x in st["pics"]:
        if x.get("edited") or "trigger" not in st:
            continue
        x["caption"] = _cap_for(st, x, st.get("ident") or {})
        (d / f"{x['n']}.txt").write_text(x["caption"], encoding="utf-8")
    if st.get("state") == "approved":
        st.update(state="ready", plan=None)
    return _redo(cid, ver, st)


def recaption(p: dict, cid: str, n: str, text: str) -> dict:
    """✏️ Scott edits one caption inline → .txt, zip and doctor redone."""
    c = _cast(p, cid)
    ver = int(c.get("version") or 1)
    st = load(cid, ver)
    if st.get("state") not in ("ready", "approved", "failed"):
        raise LoraError("not_ready", "🧺", "Make the picture set first.")
    x = next((x for x in st.get("pics") or [] if x["n"] == str(n)), None)
    t = " ".join(str(text or "").split())[:400]
    if not x or not t:
        raise LoraError("bad_args", "❓", "Which picture, and what caption?")
    x.update(caption=t, edited=True)
    (set_dir(cid, ver) / f"{x['n']}.txt").write_text(t, encoding="utf-8")
    st.update(state="ready", plan=None)
    return _redo(cid, ver, st)


def drop(p: dict, cid: str, n: str) -> dict:
    c = _cast(p, cid)
    ver = int(c.get("version") or 1)
    st = load(cid, ver)
    if st.get("state") not in ("ready", "approved"):
        raise LoraError("not_ready", "🧺", "Make the picture set first.")
    keep = [x for x in st["pics"] if x["n"] != str(n)]
    if len(keep) < MIN_SET:
        raise LoraError("too_few", "🧺", f"At least {MIN_SET} pictures have to stay — make the set again to replace them.")
    for ext in (".jpg", ".txt"):
        (set_dir(cid, ver) / f"{n}{ext}").unlink(missing_ok=True)
    st.update(pics=keep, state="ready", plan=None)
    return _redo(cid, ver, st)


def approve(p: dict, cid: str, mcp) -> dict:
    """✅ the set → Hermes's $0 preview (the max cost + whether the switches allow it)."""
    c = _cast(p, cid)
    ver = int(c.get("version") or 1)
    st = load(cid, ver)
    if st.get("state") not in ("ready", "approved", "failed"):
        raise LoraError("not_ready", "🧺", "Make the picture set first.")
    dr = st.get("doctor") or doctor(set_dir(cid, ver), st)
    if dr.get("block"):
        raise LoraError("blocked", "🩺", "Fix first: " + " · ".join(dr["block"]))
    pv = mcp.call("lora_train", {"dataset": str(set_dir(cid, ver) / "set.zip"), "name": st["name"], "trigger": st["trigger"],
                                 "lane": lane(p), "title": f"{c.get('name')} v{ver}", "character": cid})
    st.update(state="approved", plan=pv.get("plan"), file=pv.get("file"))
    return save(cid, ver, st)


def train(p: dict, cid: str, mcp) -> dict:
    """▶ the second tap: start the rented training (real money, capped)."""
    c = _cast(p, cid)
    ver = int(c.get("version") or 1)
    st = load(cid, ver)
    if st.get("state") != "approved":
        raise LoraError("not_ready", "✅", "Approve the picture set first.")
    if not (st.get("plan") or {}).get("ok", True):
        raise LoraError("not_allowed", "☁️", (st.get("plan") or {}).get("why") or "Renting isn't allowed right now.")
    r = mcp.call("lora_train", {"dataset": str(set_dir(cid, ver) / "set.zip"), "name": st["name"], "trigger": st["trigger"],
                                "lane": lane(p), "title": f"{c.get('name')} v{ver}", "character": cid, "confirm": True})
    st.update(state="training", job=r.get("key"), file=r.get("file"), started=time.time(), why="", steps=[])
    return save(cid, ver, st)


def refresh(cid: str, ver: int, mcp) -> dict:
    """While training: ask Hermes how it goes (the page polls)."""
    st = load(cid, ver)
    if st.get("state") != "training" or not st.get("job"):
        return st
    try:
        r = mcp.call("lora_train", {"job": st["job"]})
    except Exception as e:                                       # noqa: BLE001 — Hermes away: keep the last known state
        st["note"] = f"Hermes didn't answer: {str(e)[:80]}"
        return st
    st["steps"] = [x.get("t") for x in (r.get("detail") or {}).get("steps") or []][-6:]
    if r.get("state") == "done":
        st.update(state="trained", file=(r.get("result") or {}).get("name") or st.get("file"), done_at=time.time())
    elif r.get("state") == "failed":
        st.update(state="failed", why=((r.get("error") or {}).get("message") or "training failed")[:300])
    st["usd"] = (r.get("detail") or {}).get("usd")
    return save(cid, ver, st)


def stop(p: dict, cid: str, mcp) -> dict:
    c = _cast(p, cid)
    ver = int(c.get("version") or 1)
    st = load(cid, ver)
    if st.get("state") == "training" and st.get("job"):
        mcp.call("lora_train_stop", {"job": st["job"]})
        st["note"] = "⏹ Stopping — the rented card is deleted on the way out."
    return save(cid, ver, st)


def loras_for(p: dict, who: list[str]) -> tuple[list[dict], list[str]]:
    """The LoRAs (≤ 3) + trigger words for a beat's people — only characters whose LoRA is trained and switched on here."""
    on = p.get("lora_use") or {}
    out, trig = [], []
    for c in p.get("cast", []):
        if c.get("name") not in (who or []) or not on.get(c["id"]):
            continue
        st = load(c["id"], int(c.get("version") or 1))
        if st.get("state") == "trained" and st.get("file"):
            out.append({"name": st["file"], "strength": STRENGTH})
            trig.append(st["trigger"])
    return out[:3], trig[:3]


def ab(p: dict, cid: str, mcp, note) -> dict:
    """🧪 Re-make up to AB_MAX storyboard beats with this character's LoRA (local Klein, $0) beside the originals."""
    from . import charstory as CS                                # noqa: PLC0415
    from . import makers_chat as MK                              # noqa: PLC0415
    c = _cast(p, cid)
    ver = int(c.get("version") or 1)
    st = load(cid, ver)
    if st.get("state") != "trained":
        raise LoraError("not_ready", "🧬", "Train the LoRA first.")
    beats = [s for s in (p.get("story") or {}).get("beats") or []
             if c.get("name") in (s.get("who") or []) and (s.get("board") or {}).get("file") and (s["board"].get("prompt"))][:AB_MAX]
    if not beats:
        raise LoraError("not_ready", "🎞", "No storyboard pictures with this character yet — make the storyboard first.")
    d = set_dir(cid, ver) / "ab"
    d.mkdir(parents=True, exist_ok=True)
    cards = {x["id"]: mcp.call("cast_get", {"id": x["id"]}) for x in p["cast"]}
    j = {"privacy": "", "steps": [], "usd": 0.0}
    made = []
    for s in beats:
        note(f"🧪 Beat {s['k'] + 1} with the LoRA")
        refs = [MK._ref(mcp, cards[x["id"]]) for x in p["cast"] if x["name"] in (s.get("who") or [])][:4]
        prompt = f"{st['trigger']}, " + s["board"]["prompt"]
        try:
            r = MK.make_picture(mcp, j, prompt, [MK.REF_LOCAL], refs, f"ab beat {s['k'] + 1}",
                                CS.SHAPE.get(((p.get('story') or {}).get('form') or ''), "9:16"),
                                bare=CS.bare_beat(p, s), loras=[{"name": st["file"], "strength": STRENGTH}])
        except MK.MakerError as e:
            note(f"⚠️ Beat {s['k'] + 1}: {e.message[:100]}")
            continue
        f = d / f"{p['id']}-beat-{s['k']}.png"
        f.write_bytes(base64.b64decode(r["b64"]))
        made.append({"pid": p["id"], "k": s["k"], "file": f.name})
    st["ab"] = {"pid": p["id"], "made": made, "at": time.time()}
    save(cid, ver, st)
    return {"made": len(made), "asked": len(beats)}


def use(p: dict, cid: str, on: bool) -> dict:
    c = _cast(p, cid)
    if on and load(cid, int(c.get("version") or 1)).get("state") != "trained":
        raise LoraError("not_ready", "🧬", "Train the LoRA first.")
    p.setdefault("lora_use", {})[cid] = bool(on)
    for s in (p.get("story") or {}).get("beats") or []:          # pictures with this character are re-made the new way
        if c.get("name") in (s.get("who") or []) and s.get("board"):
            s["board"]["stale"] = True
    return CP.save(p)


def pic(cid: str, ver: int, name: str) -> tuple[bytes, str]:
    """A set picture (NNN.jpg) or an A/B picture (ab/<pid>-beat-<k>.png) — only inside that character's own folder."""
    d = set_dir(cid, ver)
    if re.fullmatch(r"\d{3}\.jpg", name or ""):
        f = d / name
    elif re.fullmatch(r"cp-[a-z0-9-]{3,40}-beat-\d{1,3}\.png", name or ""):
        f = d / "ab" / name
    else:
        return b"", ""
    return (f.read_bytes(), "image/png" if name.endswith(".png") else "image/jpeg") if f.is_file() else (b"", "")


def view(p: dict, mcp=None) -> dict:
    """{"loras": {cid: {state, trigger, pics[{n, caption, src, url}], plan, steps, why, ab[{k, before, after}], on}}}"""
    out = {}
    for c in p.get("cast", []):
        ver = int(c.get("version") or 1)
        st = load(c["id"], ver)
        if mcp is not None and st.get("state") == "training":
            st = refresh(c["id"], ver, mcp)
        base = f"/api/charproj/lorapic?cid={c['id']}&v={ver}&t={int(st.get('updated') or 0)}&f="
        abv = []
        for m in (st.get("ab") or {}).get("made") or []:
            if m.get("pid") == p["id"]:
                abv.append({"k": m["k"], "before": f"/api/charproj/pic?id={p['id']}&k={m['k']}", "after": base + m["file"]})
        out[c["id"]] = {"state": st.get("state", "none"), "version": ver, "trigger": st.get("trigger") or trigger_for(c.get("name") or ""),
                        "pics": [{**{k: v for k, v in x.items() if k != "parts"}, "url": base + x["n"] + ".jpg",
                                  "flags": ((st.get("doctor") or {}).get("per_pic") or {}).get(x["n"], [])} for x in st.get("pics") or []],
                        "plan": st.get("plan"), "steps": st.get("steps") or [], "why": st.get("why") or "", "note": st.get("note") or "",
                        "file": st.get("file") or "", "usd": st.get("usd"), "ab": abv, "on": bool((p.get("lora_use") or {}).get(c["id"])),
                        "target": TARGET, "min": MIN_SET, "outfit": st.get("outfit") or "body", "cls": st.get("cls") or "",
                        "doctor": st.get("doctor") or None, "skipped": st.get("skipped") or [],
                        "yours": sum(1 for x in st.get("pics") or [] if x.get("src") != "made"),
                        "made": sum(1 for x in st.get("pics") or [] if x.get("src") == "made")}
    return {"loras": out}

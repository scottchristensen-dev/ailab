"""🧬 Character LoRA (character projects M6, Scott 2026-12-08 pick 1 — docs/RESEARCH_2026-12-08_character-lora.md).

One LoRA per character VERSION (a 🔁 Remake to v2 needs its own). Steps, each one Scott's tap:
  1 🧺 Picture set ($0, gandalf)  the card's body views + anchor + solo storyboard pictures of this version, topped up to
                                  TARGET with local Klein pictures from the front view (new angles, plain backdrop).
                                  Each picture gets a caption that starts with the character's trigger word.
  2 ✅ Approve                    he looks at the set (✕ drops a bad picture) — nothing leaves gandalf before this.
  3 ▶ Train (two taps, money)     Hermes lora_train → a rented SaladCloud card (≈ $0.2–0.5, capped) → char-<name>-v<n>.safetensors
  4 🧪 A/B                        up to 4 storyboard beats re-made with the LoRA, shown beside the originals.
  5 ✅ Use it in this project     storyboard pictures of beats with this character then ride with the LoRA + trigger word.
Files: ~/hermes-data/ailab/character-loras/<cid>-v<n>/ (state.json, NNN.jpg + NNN.txt, set.zip, ab/).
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

TARGET = 20
MIN_SET = 12
LONG_SIDE = 1024
STRENGTH = 0.9
AB_MAX = 4
BACKDROP = "plain light grey studio backdrop, soft even light"
# Top-up shots: new angles + framings the body views don't have (the face needs close-ups to be learned).
TOPUP = [
    "close-up portrait of the face, looking at the camera, calm",
    "head and shoulders, three-quarter view, looking to the left",
    "head and shoulders, three-quarter view, looking to the right, slight smile",
    "upper body, facing the camera, arms relaxed",
    "full body, walking toward the camera",
    "full body, sitting on a plain stool, hands on knees",
    "full body from behind, looking back over the shoulder",
    "close-up of the face in profile, looking right",
    "upper body, arms raised, stretching",
    "full body, kneeling, looking at the camera",
    "close-up of the face, laughing",
    "full body, low camera angle, standing tall",
    "head and shoulders, high camera angle, looking up at the camera",
    "full body, lying on the side, propped on one elbow",
    "upper body, leaning forward slightly, curious expression",
    "full body, standing, weight on one leg, hand on hip",
]
VIEW_WORDS = {"view-front": "full body, front view, standing", "view-side": "full body, side view, standing",
              "view-back": "full body, back view, standing", "view-side-left": "full body, left side view, standing"}


class LoraError(CP.ProjError):
    pass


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


def sources(p: dict, c: dict, mcp) -> list[tuple[str, str]]:
    """(absolute picture path, caption words after the trigger) the set starts from: body views, anchor, solo storyboards
    of this exact version from every project."""
    out: list[tuple[str, str]] = []
    try:
        lay = mcp.call("cast_layers", {"id": c["id"]}).get("layers") or {}
    except Exception:                                            # noqa: BLE001
        lay = {}
    for e in lay.get("body") or []:
        tag = next((t for t in e.get("tags") or [] if t in VIEW_WORDS), "")
        if e.get("abs"):
            out.append((e["abs"], VIEW_WORDS.get(tag, "full body, standing")))
    if c.get("anchor_path"):
        out.append((c["anchor_path"], "full body, front view, standing"))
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
                out.append((str(CS.board_dir(q["id"]) / b["file"]), (s.get("action") or "")[:160]))
    seen, uniq = set(), []
    for path, cap in out:
        if path not in seen and Path(path).is_file():
            seen.add(path)
            uniq.append((path, cap))
    return uniq


def build(p: dict, cid: str, mcp, note) -> dict:
    """🧺 Make the picture set (blocking — run in a job). Local Klein only ($0)."""
    from . import makers_chat as MK                              # noqa: PLC0415
    c = _cast(p, cid)
    ver, trig = int(c.get("version") or 1), trigger_for(c.get("name") or "")
    d = set_dir(cid, ver)
    d.mkdir(parents=True, exist_ok=True)
    for f in list(d.glob("[0-9][0-9][0-9].*")):
        f.unlink()
    pics: list[dict] = []

    def add(b: bytes, cap: str, src: str) -> None:
        n = f"{len(pics):03d}"
        (d / f"{n}.jpg").write_bytes(_jpeg(b))
        words = f"{trig}, {cap}".strip(", ")
        (d / f"{n}.txt").write_text(words, encoding="utf-8")
        pics.append({"n": n, "caption": words, "src": src})

    for path, cap in sources(p, c, mcp)[:TARGET]:
        try:
            add(Path(path).read_bytes(), cap, "yours")
        except Exception:                                        # noqa: BLE001 — an unreadable picture is skipped
            continue
    note(f"🧺 {len(pics)} pictures from the card and storyboards")
    ref = MK._ref(mcp, c)
    bare = not (c.get("look") or {}).get("closet")
    j = {"privacy": "", "steps": [], "usd": 0.0}
    i = 0
    while len(pics) < TARGET and i < len(TOPUP) and ref:
        shot = TOPUP[i]
        i += 1
        note(f"🎨 Extra picture {len(pics) + 1} of {TARGET}: {shot}")
        prompt = f"The same person as in the reference picture. {shot}. {BACKDROP}. Photo-real, sharp focus."
        try:
            r = MK.make_picture(mcp, j, prompt, [MK.REF_LOCAL], [ref], f"lora set {len(pics) + 1}", "3:4", bare=bare)
        except MK.MakerError as e:
            note(f"⚠️ {e.message[:100]}")
            continue
        add(base64.b64decode(r["b64"]), shot + ", " + BACKDROP, "made")
    if len(pics) < MIN_SET:
        raise LoraError("too_few", "🧺", f"Only {len(pics)} pictures — at least {MIN_SET} are needed. Is gandalf's picture service up?")
    st = {"state": "ready", "version": ver, "trigger": trig, "name": lora_name(c), "pics": pics, "at": time.time()}
    _zip(d, pics)
    return save(cid, ver, st)


def _zip(d: Path, pics: list[dict]) -> Path:
    z = d / "set.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
        for i, x in enumerate(pics):
            zf.write(d / f"{x['n']}.jpg", f"{i:03d}.jpg")
            zf.write(d / f"{x['n']}.txt", f"{i:03d}.txt")
    return z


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
    _zip(set_dir(cid, ver), keep)
    return save(cid, ver, st)


def approve(p: dict, cid: str, mcp) -> dict:
    """✅ the set → Hermes's $0 preview (the max cost + whether the switches allow it)."""
    c = _cast(p, cid)
    ver = int(c.get("version") or 1)
    st = load(cid, ver)
    if st.get("state") not in ("ready", "approved", "failed"):
        raise LoraError("not_ready", "🧺", "Make the picture set first.")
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
                        "pics": [{**x, "url": base + x["n"] + ".jpg"} for x in st.get("pics") or []],
                        "plan": st.get("plan"), "steps": st.get("steps") or [], "why": st.get("why") or "", "note": st.get("note") or "",
                        "file": st.get("file") or "", "usd": st.get("usd"), "ab": abv, "on": bool((p.get("lora_use") or {}).get(c["id"])),
                        "target": TARGET, "min": MIN_SET}
    return {"loras": out}

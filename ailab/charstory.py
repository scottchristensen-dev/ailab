"""📖 Story + beats for a character project (M3 of BUILD_PROMPT_2026-12-08_character-projects.md).

Scott 2026-12-08: plan + produce sequenced image/video work with his characters — story beats, mood per beat, the crew
interview to set the scene, and 🎞 storyboard pictures FIRST (storyboard before money). This module is the planner +
the storyboard job; story.py's prompts/parsers are reused, scene.py's crew questions set the scene for every beat.

Writes: project.json["story"] = {bible, outline, beats[], scene[], form, writer, usd, job}. Pictures land beside the
project: ~/hermes-data/ailab/character-projects/<id>/storyboard/beat-<k>.png.
"""
from __future__ import annotations

import base64
import os
import secrets
import re
import threading
import time
from pathlib import Path

from . import charproj as CP
from . import scene as SC
from . import story as ST

# ---------------------------------------------------------------- prompts (the writer answers JSON; story._json reads it loosely)
BIBLE_SYS = ("You write the story bible for Scott's project with his own invented adult characters. Reply with JSON only: "
             "{\"title\": str, \"tone\": str, \"when\": str, \"places\": [str], \"props\": [str], \"rules\": [str]}. "
             "Use the cast exactly as given (names, looks, what each one wears in THIS project); everyone is an adult. "
             "when = time of day, light and weather. props = key objects that come back beat to beat, each with its look. "
             "rules = 3–8 short lines the pictures must keep (continuity, what never happens). Match the genre, mood and "
             "rating given. Short plain lines, no markdown.")
BEATS_SYS = ("You plan {form} told in beats (shots). Reply with JSON only: {{\"outline\": str, \"shots\": [{{\"who\": [names], "
             "\"where\": str, \"action\": str, \"camera\": str, \"when\": str, \"mood\": str, \"props\": [str], \"seconds\": int, "
             "\"line\": str, \"speaker\": str}}]}}. speaker = the name of who says the line ("" when no line). Exactly {n} beats. One clear action per beat, shown not told — action is one full sentence of what the body does from start to end (e.g. \"she raises both arms overhead, rises onto her toes, then lets her arms fall back to her sides\"), never a single word. camera = framing + move. "
             "when = time + light for that beat. mood = ONE word from this list that fits the beat: {moods} (the project's "
             "overall mood is \"{mood}\" — beats may differ from it as the story turns). props exactly as the bible names them. "
             "line = one short spoken sentence or \"\". {extra} Never put text, signs or writing in a beat. Stay true to the bible.")
FORM = {"desk": ("a seamless looping clip of an on-screen companion character (a 'desk buddy' that stands on the user's "
                 "computer screen — NOT a person at a desk) told in {n} beats: body movement only — no furniture, no desk, no "
                 "chair, no laptop, no objects in hand; ONE place for every beat (same where, same "
                 "camera: fixed, full body head to toe, plain uncluttered backdrop), small idle actions that a person on a "
                 "desktop could watch for minutes, and the last beat ends in "
                 "the same pose the first beat starts from so it loops. EVERY beat has a line: 3–10 words the companion says out "
                 "loud to the person at the screen (friendly idle chatter, never the same twice)", 4),
        "game": ("a game character's animation set told in {n} beats (idle, move, act, react — one per beat): ONE place, "
                 "fixed camera, full body head to toe on a plain backdrop, each beat a short repeatable motion. EVERY beat has a "
                 "line: a 1–6 word game voice line for that animation (idle quip, effort shout, reaction)", 4),
        "youtube": ("a short horizontal YouTube video, 30–60 seconds", 8),
        "social": ("a short vertical social video, 15–30 seconds (beat 1 is the hook)", 6)}
ONE_PLACE = ("desk", "game")
ONE_PLACE_SECONDS = 5
EMPTY_BG = "The place is empty apart from them: no passers-by, no other people anywhere in the background, not even far away"
NUDE_FIRST = "Fully nude adult, bare lower body, no underwear, no briefs, no panties, no clothing at all"
ONE_PLACE_CAMERA = "fixed camera, full body head to toe with space above the head and below the feet, centred"
ONE_PLACE_WHERE = "plain evenly lit light-grey studio backdrop, empty floor, nothing else in the picture"
EXTRA_PEOPLE_NEG = "extra people, second person, another woman, another man, background people, crowd, reflection of a person"
OOM_RX = re.compile(r"VRAM|out of memory|CUDA error", re.I)
OOM_WAIT_S = 20
SHAPE = {"desk": "1:1", "game": "1:1", "youtube": "16:9", "social": "9:16"}
RATING_WORDS = {"all": "Rating: all ages — nothing suggestive, no nudity, no gore.",
                "mature": "Rating: mature 17+ — suggestive and violent beats allowed, no explicit nudity.",
                "adult": "Rating: adult 18+ — nudity and adult situations allowed; everyone is an invented adult."}
MOOD_WORDS = {"calm": "calm, still, soft light", "playful": "playful, light, bouncy energy", "warm": "warm, golden, close",
              "dreamy": "dreamy, soft focus, haze", "tense": "tense, tight framing, hard shadows", "dark": "dark, low key, heavy shadow",
              "epic": "epic, wide, dramatic scale", "silly": "silly, exaggerated, bright", "sensual": "sensual, slow, warm low light",
              "melancholy": "melancholy, muted colour, quiet", "eerie": "eerie, cold light, unsettling", "bright": "bright, high key, clean"}
CREW_SKIP = ("subject", "action")              # those two come from each beat itself
WAIT_BOARD_S = 60 * 25                         # a whole storyboard on local models can take a while


class StoryError(CP.ProjError):
    pass


# ---------------------------------------------------------------- the story block
def block(p: dict) -> dict:
    st = p.get("story")
    if not isinstance(st, dict):
        st = p["story"] = {"bible": {}, "outline": "", "beats": [], "scene": [], "form": "", "writer": "", "usd": 0.0, "job": None}
    st.setdefault("scene", [])
    st.setdefault("beats", [])
    return st


def form_for(p: dict) -> tuple[str, str, int]:
    """(target id, the form words, beat count) — from the project's first target."""
    t = next((x for x in p.get("targets") or [] if x in FORM), "social")
    words, n = FORM[t]
    return t, words.format(n=n), n


def cast_lines(p: dict, wardrobe: dict | None = None) -> str:
    return "\n".join(f"- {c['name']}: {CP.brief_for(c, p.get('rating', 'adult'))} · in this project: {CP.continuity(c, wardrobe)}" for c in p.get("cast", []))


def project_lines(p: dict) -> str:
    t, words, _n = form_for(p)
    return (f"Format: {words}.\nGenre: {p.get('genre') or 'unset'}. Mood: {p.get('mood') or 'unset'}.\n"
            f"{RATING_WORDS.get(p.get('rating'), RATING_WORDS['adult'])}" + (f"\nHis notes: {p['notes']}" if p.get("notes") else ""))


def plan(p: dict, writer, wardrobe: dict | None = None, replan: bool = False) -> dict:
    """📚 bible (kept unless replan) → 🗒 outline + beats with a mood each. writer(system, user, max_tokens) → (text, who, usd)."""
    if not p.get("cast"):
        raise StoryError("bad_args", "🎭", "Add a character first.")
    if not (p.get("genre") and p.get("mood") and p.get("targets")):
        raise StoryError("not_ready", "🎯", "Pick a target, a genre and a mood first — the story is planned from them.")
    st = block(p)
    usd = 0.0
    if replan or not st["bible"].get("title"):
        text, who, u = writer(BIBLE_SYS, f"{project_lines(p)}\n\nCast:\n{cast_lines(p, wardrobe)}\n\nProject name: {p['title']}", 900)
        usd += u
        b = ST.clean_bible(ST._json(text, dict))
        if not b["title"]:
            raise StoryError("no_writer", "📚", f"The writer didn't send a story bible I can read ({who}). Try again or pick another writer.")
        b["people"] = [{"name": c["name"], "who": CP.continuity(c, wardrobe)} for c in p["cast"]]
        st["bible"], st["writer"] = b, who
    t, words, n = form_for(p)
    extra = ST.SHORT_EXTRA if t == "social" else ""
    sys = BEATS_SYS.format(form=words, n=n, moods=", ".join(CP.MOODS), mood=p.get("mood") or "", extra=extra)
    user = f"Story bible:\n{ST.bible_text(st['bible'])}\n\n{project_lines(p)}\n\nCast:\n{cast_lines(p, wardrobe)}"
    text, who, u = writer(sys, user, 1600)
    usd += u
    d = ST._json(text, dict)
    raw = d.get("shots") if isinstance(d.get("shots"), list) else []
    beats = ST.clean_shots(raw, [c["name"] for c in p["cast"]], "short" if t == "social" else "long")
    if not beats:
        raise StoryError("no_writer", "🗒", f"The writer didn't send beats I can read ({who}). Try again or pick another writer.")
    names_l = {c["name"].lower(): c["name"] for c in p["cast"]}
    for s, r in zip(beats, [x for x in raw if isinstance(x, dict) and str(x.get("action") or "").strip()]):
        sp = names_l.get(str(r.get("speaker") or "").strip().lower(), "")
        if s.get("line") and sp:
            s["speaker"] = sp                                    # 12-08: who says it — the 🗣 voice-per-character export needs it
        m = str(r.get("mood") or "").strip().lower()
        s["mood"] = m if m in CP.MOODS else (p.get("mood") or "")
        s["board"] = None
    if t in ONE_PLACE and beats:                                 # desk / game: plain backdrop + one fixed full-body camera, whatever the writer did
        for s in beats:                                          # (live 12-08: "home office" drew desks, lamps and a stranger)
            s["where"] = ONE_PLACE_WHERE
            s["camera"] = ONE_PLACE_CAMERA
            s["props"] = []                                      # live 12-08: bible props floated in her hands (laptop, mug)
            s["seconds"] = ONE_PLACE_SECONDS                     # live 12-08: Wan 2.2 5B makes 5 s; 8-s beats froze 3 s
    st.update({"outline": str(d.get("outline") or "").strip()[:2000], "beats": beats, "form": t, "writer": who,
               "usd": round(float(st.get("usd") or 0) + usd, 4), "planned": time.time()})
    p["stage"] = "story"
    return CP.save(p)


def beat_set(p: dict, k: int, b: dict) -> dict:
    """✏️ His edits to one beat; a changed beat drops its old storyboard picture (it no longer shows this beat)."""
    st = block(p)
    for s in st["beats"]:
        if s["k"] != k:
            continue
        changed = False
        if "speaker" in b:                                       # sound only — never stales the picture
            names = {c["name"] for c in p["cast"]}
            s["speaker"] = str(b["speaker"]) if str(b["speaker"]) in names else ""
        for key in ("action", "where", "camera", "when", "line"):
            if key in b and str(b[key] or "").strip() != s.get(key, ""):
                s[key] = str(b[key] or "").strip()[:300]
                changed = changed or key != "line"              # 12-08: a spoken line is sound only — the picture still fits
        if "mood" in b and str(b["mood"]).lower() in CP.MOODS and b["mood"] != s.get("mood"):
            s["mood"], changed = str(b["mood"]).lower(), True
        if "seconds" in b:
            try:
                s["seconds"] = max(ST.SHOT_MIN_S, min(ST.SHOT_MAX_S, int(b["seconds"])))
            except (TypeError, ValueError):
                pass
        if "who" in b and isinstance(b["who"], list):
            names = {c["name"] for c in p["cast"]}
            s["who"] = [w for w in b["who"] if w in names][:4]
            changed = True
        if changed and s.get("board"):
            s["board"] = {**s["board"], "stale": True}
        return CP.save(p)
    raise StoryError("not_found", "🗒", "No such beat.")


# ---------------------------------------------------------------- 🎬 crew interview (scene.py questions, minus the two each beat answers itself)
def crew_questions() -> dict:
    cat = SC.catalog()
    qs = [q for q in cat["questions"] if q["id"] not in CREW_SKIP]
    return {"crew": cat["crew"], "questions": [{k: q.get(k) for k in ("id", "crew", "label", "ask", "hint", "max", "quick", "kinds", "look")}
                                               | {"items": [i["n"] for i in q.get("items") or []]} for q in qs]}


def crew_set(p: dict, pairs) -> dict:
    """[[qid, value], …] → kept as the project's scene; every beat's picture carries it."""
    st = block(p)
    known = {q["id"] for q in SC.catalog()["questions"]} - set(CREW_SKIP)
    out = []
    for pr in pairs if isinstance(pairs, list) else []:
        if isinstance(pr, (list, tuple)) and len(pr) == 2 and pr[0] in known and SC.clean(pr[1]):
            out.append([str(pr[0]), SC.clean(pr[1])])
    st["scene"] = out[:40]
    for s in st["beats"]:
        if s.get("board"):
            s["board"] = {**s["board"], "stale": True}
    return CP.save(p)


def scene_words(p: dict) -> str:
    return SC.line([tuple(x) for x in block(p).get("scene") or []])


# ---------------------------------------------------------------- 🎞 storyboard — one picture per beat, pictures before any clip money
def beat_prompt(p: dict, s: dict, wardrobe: dict | None = None) -> str:
    cast = {c["name"]: c for c in p.get("cast", [])}
    who = []
    for w in s.get("who") or []:
        c = cast.get(w)
        if c:
            who.append(f"{c['name']} ({CP.brief_for(c, p.get('rating', 'adult'))}; {CP.continuity(c, wardrobe)})")
    bib = block(p).get("bible") or {}
    bits = [s.get("action") or ""]
    if who:
        bits.append("People: " + "; ".join(who))
        n = len(who)
        bits.append(f"Exactly {'one person' if n == 1 else f'{n} people'} in the picture "
                    f"({', '.join(w.split(' (')[0] for w in who)}) — nobody else")
        bits.append(EMPTY_BG)                                    # 12-08 Coffee run: street/park beats filled with passers-by
        if bare_beat(p, s):
            from . import cast as CA                              # noqa: PLC0415
            if p.get("rating") == "adult":                       # live 12-08: Klein ignores the negative and adds briefs — said
                bits.insert(0, NUDE_FIRST)                       # first, the words carry more weight (2 of 4 still had briefs at the end)
            bits.append(CA.CLEAN_SKIN_WORDS)
    if s.get("where"):
        bits.append("Where: " + s["where"])
    if s.get("when") or bib.get("when"):
        bits.append("When: " + (s.get("when") or bib.get("when")))
    if s.get("props"):                                           # 12-08: "frisbee" drew two — each prop exactly once
        bits.append("Props: " + ", ".join("exactly one " + re.sub(r"^(a|an|the|one)\s+", "", str(x).strip(), flags=re.I) for x in s["props"]))
    if s.get("camera"):
        bits.append("Camera: " + s["camera"])
    if s.get("mood"):
        bits.append("Mood: " + MOOD_WORDS.get(s["mood"], s["mood"]))
    if bib.get("tone"):
        bits.append("Tone: " + bib["tone"])
    base = ". ".join(x.strip().rstrip(".") for x in bits if x.strip())
    sw = scene_words(p)
    if sw:
        base, _ = SC.apply(base, s.get("action") or "", sw, "picture")
    return base[:1500]


COMFY_URL = os.environ.get("COMFY_URL", "http://127.0.0.1:8188")


def comfy_free() -> bool:
    """Ask gandalf's ComfyUI to unload its models and free the card (its own /free API). Best effort; True = it answered.
    Live 12-08: 20 s alone wasn't enough — the next picture only worked after a failed run made ComfyUI let go."""
    import json as _j                                             # noqa: PLC0415
    import urllib.request                                         # noqa: PLC0415
    try:
        req = urllib.request.Request(COMFY_URL + "/free", data=_j.dumps({"unload_models": True, "free_memory": True}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10):                # noqa: S310 — loopback
            return True
    except Exception:                                             # noqa: BLE001
        return False


def bare_beat(p: dict, s: dict) -> bool:
    """Every person in the beat is as created (no closet, no add-ons) → the bare-body rule: clean skin + nude negative."""
    cast = {c["name"]: c for c in p.get("cast", [])}
    ppl = [cast[w] for w in s.get("who") or [] if w in cast]
    return bool(ppl) and all(not (c.get("look") or {}).get("closet") and
                             not any(((c.get("look") or {}).get("add_ons") or {}).get(k) for k in CP.ADD_ONS) for c in ppl)


def board_dir(pid: str) -> Path:
    return CP._dir(pid) / "storyboard"


def pic(pid: str, k: int) -> tuple[bytes, str]:
    d = board_dir(pid)
    for ext, ct in ((".png", "image/png"), (".jpg", "image/jpeg")):
        f = d / f"beat-{int(k)}{ext}"
        if f.is_file():
            return f.read_bytes(), ct
    return b"", ""


def board_plan(p: dict) -> dict:
    """What 🎞 Board would do — shown before the ✅ tap (storyboard before money, but pictures are still the first money)."""
    from . import makers_chat as MK
    st = block(p)
    r = CP.rules(p.get("rating", "adult"))
    mode = MK.strictest(r["privacy"], *[c.get("privacy") or "" for c in p.get("cast", [])])
    how = p.get("pic_route") or "klein" if r["rating"] == "adult" else "klein"   # 🔞 Scott picks (2026-12-11), Klein default
    models = MK.models_for(mode, refs=True, adult=how == "facebody", how=how)
    todo = [s["k"] for s in st["beats"] if not s.get("board") or s["board"].get("stale")]
    return {"route": how, "beats": todo, "mode": mode, "models": [m.split("/")[-1] for m in models], "shape": SHAPE.get(st.get("form") or "", "9:16"),
            "cost": "$0 — local models only" if all(m.startswith("local/") for m in models) else "cloud models bill per picture; local ones are $0",
            "unknown_price": not all(m.startswith("local/") for m in models)}


def board(p: dict, mcp, which: list[int] | None, wardrobe: dict | None, note) -> dict:
    """Make the storyboard pictures (all stale/missing beats, or `which`). note(text) reports progress. Blocking — run in a job."""
    from . import makers_chat as MK
    st = block(p)
    if not st["beats"]:
        raise StoryError("not_ready", "🗒", "Plan the story first.")
    plan_ = board_plan(p)
    ks = [k for k in (which if which else plan_["beats"]) if any(s["k"] == k for s in st["beats"])]
    if not ks:
        raise StoryError("done", "🎞", "Every beat already has its picture.")
    cards = {c["id"]: mcp.call("cast_get", {"id": c["id"]}) for c in p["cast"]}
    j = {"privacy": plan_["mode"], "steps": [], "usd": 0.0}
    out = board_dir(p["id"])
    out.mkdir(parents=True, exist_ok=True)
    made = 0
    for s in st["beats"]:
        if s["k"] not in ks:
            continue
        note(f"🎞 Beat {s['k'] + 1} of {len(st['beats'])} — {s.get('action', '')[:60]}")
        who = [cards[c["id"]] for c in p["cast"] if c["name"] in (s.get("who") or [])]
        face_body = plan_["route"] == "facebody" and who
        refs = MK._adult_refs(mcp, who[:2]) if face_body else [MK._ref(mcp, c) for c in who][:4]
        prompt = beat_prompt(p, s, wardrobe)
        if face_body:
            from . import nsfw as NS
            prompt = f"{prompt}. {NS.REF_WORDS}"
        from . import charlora as CL                             # 🧬 a trained character LoRA switched on in this project
        lor, trig = CL.loras_for(p, s.get("who") or [])
        if lor:
            prompt = ", ".join(trig) + ", " + prompt
        args = (mcp, j, prompt, MK.models_for(plan_["mode"], refs=bool(refs), adult=bool(face_body), how=plan_["route"]), refs,
                f"beat {s['k'] + 1}", plan_["shape"])
        kw = {"bare": bare_beat(p, s), "negative": EXTRA_PEOPLE_NEG if s.get("who") else "", **({"loras": lor} if lor else {})}
        try:
            try:
                picd = MK.make_picture(*args, **kw)
            except MK.MakerError as e:                           # live 12-08: the first picture after ComfyUI wakes can hit "VRAM grow failed"
                if not OOM_RX.search(e.message or ""):
                    raise
                freed = comfy_free()
                note(f"⏳ Beat {s['k'] + 1}: the card was full — {'ComfyUI let go of its models, ' if freed else ''}trying once more in {OOM_WAIT_S} s")
                time.sleep(OOM_WAIT_S)
                picd = MK.make_picture(*args, **kw)
        except MK.MakerError as e:
            s["board"] = {"error": f"{e.icon} {e.message}"[:200], "at": time.time()}
            note(f"⚠️ Beat {s['k'] + 1}: {e.message[:100]}")
            CP.save(p)
            continue
        ext = ".jpg" if "jpeg" in str(picd.get("media_type") or "") else ".png"
        for old in out.glob(f"beat-{s['k']}.*"):
            old.unlink()
        (out / f"beat-{s['k']}{ext}").write_bytes(base64.b64decode(picd["b64"]))
        s["board"] = {"file": f"beat-{s['k']}{ext}", "model": picd.get("model", ""), "usd": float(picd.get("usd") or 0),
                      "prompt": prompt, "at": time.time(), "stale": False,
                      **({"loras": [x["name"] for x in lor]} if lor else {})}   # 🧬 L1 lineage: never fed back into a LoRA set
        made += 1
        st["usd"] = round(float(st.get("usd") or 0) + float(picd.get("usd") or 0), 4)
        CP.save(p)
    if made:
        p["stage"] = "storyboard"
    CP.save(p)
    return {"made": made, "asked": len(ks), "usd": j.get("usd", 0.0)}


# ---------------------------------------------------------------- jobs (plan + board run in threads; the page polls the project)
_JOBS: dict[str, dict] = {}
_LOCK = threading.Lock()


def start(pid: str, kind: str, fn) -> dict:
    """Run fn() in a thread; the project's story.job shows its state until it finishes."""
    with _LOCK:
        live = _JOBS.get(pid)
        if live and live["state"] == "running":
            raise StoryError("busy", "⏳", f"Still {live['kind']}ning this project's story — wait for it.")
        j = {"id": f"st-{secrets.token_hex(3)}", "pid": pid, "kind": kind, "state": "running", "steps": [], "at": time.time(), "result": None, "error": ""}
        _JOBS[pid] = j

    def note(t: str) -> None:
        j["steps"].append({"t": t, "at": time.time()})

    def go() -> None:
        try:
            j["result"] = fn(note)
            j["state"] = "done"
            note("✅ Done")
        except CP.ProjError as e:
            j["state"], j["error"] = "failed", f"{e.icon} {e.message}"
        except Exception as e:                                   # noqa: BLE001 — the page shows plain words
            j["state"], j["error"] = "failed", f"⚠️ {type(e).__name__}: {str(e)[:200]}"
    threading.Thread(target=go, daemon=True).start()
    return job(pid)


def job(pid: str) -> dict | None:
    j = _JOBS.get(pid)
    return {k: j.get(k) for k in ("id", "kind", "state", "steps", "result", "error", "at")} if j else None


def view(p: dict) -> dict:
    """What the page needs on top of charproj.view: the story block, the job, the board plan, crew questions."""
    st = block(p)
    beats = []
    for s in st["beats"]:
        b = dict(s)
        if b.get("board") and b["board"].get("file"):
            b["board"] = {**b["board"], "url": f"/api/charproj/pic?id={p['id']}&k={s['k']}&t={int(b['board'].get('at') or 0)}"}
        beats.append(b)
    return {"story": {**st, "beats": beats, "job": job(p["id"]), "board_plan": board_plan(p) if st["beats"] else None},
            "crew": crew_questions(), "mood_words": MOOD_WORDS}

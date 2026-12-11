"""🎞 Shots → clips for a character project (M4 of BUILD_PROMPT_2026-12-08_character-projects.md).

Each boarded beat becomes a clip: the storyboard picture is the start frame, the beat's action + its 🏃 motion preset +
camera + mood are the words, every character in the beat is named with their look (multi-character handling), the rating
routes the model (🔞/🟡 → gandalf's local video model only; 🟢 open → Venice when the daily cap allows), and the whole
batch holds one Kairos slot. Time + $ are estimated and shown BEFORE anything starts; 🆓 pan-and-zoom is always there.

Writes: project.json["story"]["beats"][k]["clip"] · <project>/clips/beat-<k>.mp4 · story["clip_times"] (measured seconds per clip).
"""
from __future__ import annotations

import base64
import shutil
import statistics
import time
from pathlib import Path

from . import charproj as CP
from . import charstory as CS
from . import kairos
from . import motions as MO

MODES = {"ai": "🤖 AI motion", "free": "🆓 Pan-and-zoom ($0, instant)"}
LOCAL_CAP_S = 65 * 60                      # Hermes gives one local clip up to 65 min (video.LOCAL_WAIT_S) — the honest upper bound
CLOUD_WAIT_S = 16 * 60
MAX_WHO_NAMED = 4


class ClipError(CP.ProjError):
    pass


def _times_file() -> Path:
    return CP.root() / "_clip_times.json"


def shared_times(model: str) -> list[float]:
    """Measured seconds per clip for a local model across ALL projects (12-08: a new project said 'time unknown' though
    gandalf had timed 6 Wan clips that morning)."""
    try:
        import json as _j                                         # noqa: PLC0415
        return list((_j.loads(_times_file().read_text(encoding="utf-8")) or {}).get(model) or [])
    except Exception:                                             # noqa: BLE001
        return []


def add_shared_time(model: str, secs: float) -> None:
    import json as _j                                             # noqa: PLC0415
    try:
        d = _j.loads(_times_file().read_text(encoding="utf-8")) if _times_file().is_file() else {}
    except Exception:                                             # noqa: BLE001
        d = {}
    d[model] = (list(d.get(model) or []) + [float(secs)])[-20:]
    _times_file().parent.mkdir(parents=True, exist_ok=True)
    _times_file().write_text(_j.dumps(d), encoding="utf-8")


def clips_dir(pid: str) -> Path:
    return CP._dir(pid) / "clips"


def clip_file(pid: str, k: int) -> Path | None:
    f = clips_dir(pid) / f"beat-{int(k)}.mp4"
    return f if f.is_file() else None


# ---------------------------------------------------------------- 🏃 motions on beats
def motion_choices(p: dict) -> list[dict]:
    """Motion presets that fit this project's beats (by people count), as cards."""
    out = []
    for m in MO.all_motions():
        lo, hi = MO.people_range(m)
        if lo <= max(1, len(p.get("cast") or [])):
            out.append({**MO.card(m), "people": [lo, hi]})
    return out[:60]


def motion_set(p: dict, k: int, mid: str, moment: str = "", feel=None) -> dict:
    st = CS.block(p)
    for s in st["beats"]:
        if s["k"] != k:
            continue
        if not mid:
            s.pop("motion", None)
        else:
            m = MO.get(mid)
            if not m:
                raise ClipError("not_found", "🏃", "No such motion preset.")
            who = {r["key"]: n for r, n in zip(m["roles"], s.get("who") or [])}      # role A = first person in the beat, B = second…
            s["motion"] = {"id": mid, "name": m["name"], "moment": moment if any(x["name"] == moment for x in m["moments"]) else "",
                           "feel": feel if isinstance(feel, (int, float)) else None, "who": who,
                           "words": MO.sentence(m, who, feel, moment), "camera": m.get("camera", "")}
            MO.used(mid)
        if s.get("clip"):
            s["clip"] = {**s["clip"], "stale": True}
        return CP.save(p)
    raise ClipError("not_found", "🗒", "No such beat.")


# ---------------------------------------------------------------- words for one clip (multi-character)
def clip_prompt(p: dict, s: dict, wardrobe: dict | None = None) -> str:
    cast = {c["name"]: c for c in p.get("cast", [])}
    bits = [s.get("action") or ""]
    mo = s.get("motion") or {}
    if mo.get("words"):
        bits.append("Motion: " + mo["words"])
    who = [cast[w] for w in (s.get("who") or []) if w in cast][:MAX_WHO_NAMED]
    if who:
        bits.append("People (keep each one exactly as in the starting picture): " + "; ".join(
            f"{c['name']} = {CP.brief_for(c, p.get('rating', 'adult'))}, {CP.continuity(c, wardrobe)}" for c in who))
        if len(who) > 1:
            bits.append("Everyone stays themselves — no face swaps, no one changes clothes or hair between frames")
    cam = s.get("camera") or (mo.get("camera") if mo.get("camera") and mo["camera"] != "still" else "") or "slow push-in"
    bits.append("Camera: " + cam)
    if s.get("mood"):
        bits.append("Mood: " + CS.MOOD_WORDS.get(s["mood"], s["mood"]))
    base = ". ".join(x.strip().rstrip(".") for x in bits if x and x.strip())
    sw = CS.scene_words(p)
    if sw:
        from . import scene as SC
        base, _ = SC.apply(base, s.get("action") or "", sw, "video")
    return base[:1500]


# ---------------------------------------------------------------- estimate (time + $) before anything starts
def ready_beats(p: dict, which: list[int] | None = None) -> list[dict]:
    st = CS.block(p)
    out = [s for s in st["beats"] if s.get("board") and s["board"].get("file") and (not which or s["k"] in which)]
    if not which:
        out = [s for s in out if not s.get("clip") or s["clip"].get("stale") or not clip_file(p["id"], s["k"])]
    return out


def estimate(p: dict, mcp, which: list[int] | None = None) -> dict:
    """What ▶ would do: beats, model, $ (Venice quote) or $0 (local / free), time from measured clips or the honest cap."""
    from . import makers_chat as MK
    st = CS.block(p)
    beats = ready_beats(p, which)
    missing = [s["k"] for s in st["beats"] if not (s.get("board") and s["board"].get("file"))]
    r = CP.rules(p.get("rating", "adult"))
    mode = MK.strictest(r["privacy"], *[c.get("privacy") or "" for c in p.get("cast", [])])
    secs = sum(int(s.get("seconds") or 4) for s in beats)
    est = {"beats": [s["k"] for s in beats], "missing_board": missing, "mode": mode, "seconds": secs, "shape": CS.SHAPE.get(st.get("form") or "", "9:16"),
           "ai": None, "free": {"usd": 0.0, "time_s": 5 * len(beats), "words": "🆓 pan-and-zoom: $0, about a minute"},
           "multi": [s["k"] for s in beats if len(s.get("who") or []) > 1]}
    if not beats:
        return est
    local = MK.local_video(mcp, adult=r["rating"] == "adult")                                        # local first when it is up, even in 🌐 open ($0)
    if mode != "open" or local:
        if not local:
            est["ai"] = {"ok": False, "why": "No local video model is ready on gandalf and this rating never leaves the machine."}
        else:
            times = st.get("clip_times") or shared_times(local)
            per = statistics.median(times) if times else None
            est["ai"] = {"ok": True, "model": local, "usd": 0.0, "per_clip_s": per, "time_s": (per or LOCAL_CAP_S) * len(beats),
                         "time_known": bool(times), "kairos": kairos._broker() is not None,
                         "words": (f"🏠 {local.split('/')[-1]} on gandalf · $0 · about {_mins(per * len(beats))} (measured from {len(times)} clip"
                                   f"{'s' if len(times) != 1 else ''})" if per else
                                   f"🏠 {local.split('/')[-1]} on gandalf · $0 · time unknown until the first clip measures it "
                                   f"(Hermes allows up to {LOCAL_CAP_S // 60} min each)")}
        return est
    # 🌐 open and no local model: Venice, priced first
    try:
        q = mcp.call("video_quote", {"duration": "5s", "resolution": "720p"})
        each, today, cap = float(q.get("usd") or 0), float(q.get("today_usd") or 0), float(q.get("daily_cap") or 0)
        tot = round(each * len(beats), 2)
        over = bool(cap) and today + tot > cap
        est["ai"] = {"ok": not over, "model": str(q.get("model") or "venice"), "usd": tot, "each": each, "today": today, "cap": cap,
                     "time_s": CLOUD_WAIT_S // 3 * len(beats), "time_known": False, "kairos": kairos._broker() is not None,
                     "words": f"☁️ {q.get('model') or 'Venice'} · ${tot:.2f} for {len(beats)} clips (${each:.2f} each) · video spend today "
                              f"${today:.2f} of ${cap:.2f}" + (" · OVER THE CAP" if over else "") + " · a few minutes each",
                     "why": "Over today's video cap." if over else ""}
    except Exception as e:                                       # noqa: BLE001
        est["ai"] = {"ok": False, "why": f"Couldn't price cloud clips ({str(getattr(e, 'message', '') or e)[:120]})."}
    return est


def _mins(s: float) -> str:
    s = float(s or 0)
    return f"{int(round(s / 60))} min" if s >= 90 else f"{int(s)} s"


# ---------------------------------------------------------------- make the clips
def make(p: dict, mcp, which: list[int] | None, mode: str, wardrobe: dict | None, note) -> dict:
    """Blocking (run in a charstory job). mode = ai | free. Falls to pan-and-zoom per beat when AI gives nothing."""
    from . import makers_chat as MK
    from . import nsfw as NS
    from . import video as V
    if mode not in MODES:
        raise ClipError("bad_args", "❓", "mode must be ai or free.")
    est = estimate(p, mcp, which)
    beats = ready_beats(p, which)
    if not beats:
        raise ClipError("not_ready", "🎞", "No boarded beat is waiting for a clip — make the storyboard pictures first.")
    if mode == "ai" and not (est["ai"] and est["ai"].get("ok")):
        raise ClipError("blocked", "🎞", (est["ai"] or {}).get("why") or "AI motion isn't available for this project right now.")
    st = CS.block(p)
    out = clips_dir(p["id"])
    out.mkdir(parents=True, exist_ok=True)
    model = (est["ai"] or {}).get("model", "") if mode == "ai" else ""
    local = model.startswith("local/")
    # 2026-12-08 live: the batch slot booked 5 GB VRAM and Hermes's own video_make (CardSlot → Kairos "wan") queued behind it.
    # Hermes books the card per clip, so the Lab's batch slot is only a marker (RAM + threads, no VRAM).
    need = kairos.NEED_BATCH_MARK if local else kairos.NEED_CLOUD_VIDEO if mode == "ai" else kairos.NEED_FFMPEG
    made, usd = 0, 0.0
    with kairos.slot("charproj-clips", f"🎞 {p['title']} — {len(beats)} clips", need, note, lane=3) as ks:
        if ks["kairos"]:
            note(f"🧭 Kairos slot granted after {ks['waited']} s")
        for s in beats:
            still = CS.board_dir(p["id"]) / s["board"]["file"]
            if not still.is_file():
                s["clip"] = {"error": "storyboard picture is missing", "at": time.time()}
                continue
            secs = max(3, min(8, int(s.get("seconds") or 4)))
            target = out / f"beat-{s['k']}.mp4"
            words = clip_prompt(p, s, wardrobe)
            path, cusd, how, err = "", 0.0, "", ""
            if mode == "ai":
                note(f"🎬 Beat {s['k'] + 1} of {len(st['beats'])} — {'🏠 ' + model.split('/')[-1] if local else '☁️ ' + (model or 'Venice')} · {secs} s")
                t0 = time.time()
                args = {"prompt": words, "duration": f"{secs}s", "name": f"{p['title'][:20]} beat {s['k'] + 1}", "task": "lab-video:charproj",
                        "negative_prompt": V.NO_TEXT_VIDEO, "image_b64": base64.b64encode(still.read_bytes()).decode()}
                if local:
                    args["model"] = model
                    args["aspect_ratio"] = est["shape"]
                    if p.get("rating", "adult") == "adult" and NS.settings()["smooth"]:   # 🔞 N3: RIFE ×2 (Hermes N1)
                        args["smooth"] = True
                else:
                    args["resolution"] = "720p"
                try:
                    start = mcp.call("video_make", args)
                    res = MK._wait(mcp, start["key"], LOCAL_CAP_S if local else CLOUD_WAIT_S)
                    o = res.get("result") or {}
                    if res.get("state") == "done" and o.get("path") and Path(o["path"]).is_file():
                        shutil.copyfile(o["path"], target)
                        path, cusd, how = str(target), float(o.get("usd") or 0), model or str(o.get("model") or "venice")
                        took = round(time.time() - t0, 1)
                        st.setdefault("clip_times", []).append(took)
                        st["clip_times"] = st["clip_times"][-12:]
                        if local:
                            add_shared_time(model, took)
                    else:
                        err = str((res.get("error") or {}).get("message") or res.get("state") or "no clip came back")[:200]
                except Exception as e:                           # noqa: BLE001 — this beat falls to pan-and-zoom
                    err = str(getattr(e, "message", "") or e)[:200]
                if err:
                    note(f"⚠️ Beat {s['k'] + 1}: {err[:100]} — 🆓 pan-and-zoom for this one")
            if not path:
                why = V.pan_zoom(still, target, secs, est["shape"])
                if why:
                    s["clip"] = {"error": why[:200], "at": time.time()}
                    note(f"⚠️ Beat {s['k'] + 1}: {why[:100]}")
                    CP.save(p)
                    continue
                path, how = str(target), "pan-zoom"
            s["clip"] = {"file": target.name, "how": how, "usd": cusd, "seconds": secs, "prompt": words, "at": time.time(), "stale": False,
                         **({"ai_error": err} if err else {})}
            made += 1
            usd += cusd
            st["usd"] = round(float(st.get("usd") or 0) + cusd, 4)
            CP.save(p)
    if made:
        p["stage"] = "clips"
    CP.save(p)
    return {"made": made, "asked": len(beats), "usd": round(usd, 4), "kairos": ks["kairos"]}


def view(p: dict) -> dict:
    """Clip bits for the page: per-beat clip url, motion choices."""
    st = CS.block(p)
    clips = {}
    for s in st["beats"]:
        c = s.get("clip")
        if c and c.get("file") and clip_file(p["id"], s["k"]):
            clips[s["k"]] = {**c, "url": f"/api/charproj/clip?id={p['id']}&k={s['k']}&t={int(c.get('at') or 0)}"}
        elif c:
            clips[s["k"]] = dict(c)
    return {"clips": clips, "motions": motion_choices(p), "clip_modes": MODES,
            "clip_times": st.get("clip_times") or [], "stage": p.get("stage", "")}

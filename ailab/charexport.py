"""📦 Exports for a character project (M5 of BUILD_PROMPT_2026-12-08_character-projects.md).

Three exports from the beat clips (M4), each a file in <project>/exports/ first, then handed to the Hermes place it belongs:
  🎭 desk   — the clips joined in beat order, the end cross-faded into the start (seamless loop), square →
              Hermes 🎭 Desk buddy (Eidolon import by path: the cut-out / see-through happens there, where the model lives).
  🎮 game   — FRAMES frames per beat (idle · move · act · react for a game story) → sprite sheet PNG + Godot 4
              SpriteFrames .tres + AnimatedSprite2D .tscn (+ a tiny project.godot so it opens on its own) in one .zip.
              See-through when Hermes's cut-out model is importable; otherwise the backdrop stays and the card says so.
  🎬 video  — clips → one film in the story's frame with sound switches (🎙 narrator / 🗣 a voice each from each beat's
              line · 🎵 a song from Songs & videos under it · 🔊 SFX not wired, says so) → ✂️ Quick Cut (Songs & videos
              item, 🔒 private unless 🟢) → 📣 Publishing only when the rating allows youtube/social (charproj.RATINGS).

Writes project.json["exports"][kind] = {file, at, usd, notes, handed{…}}. Nothing here spends except narration ($0 local
voices on gandalf through Hermes `narrate`).
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

from . import charproj as CP
from . import charstory as CS
from . import charclips as CC

KINDS = {"desk": "🎭 Desk buddy loop", "game": "🎮 Game sprite pack (Godot)", "video": "🎬 Video with sound"}
FRAMES = 8                      # frames per animation in the sprite sheet
CELL = 256                      # sprite cell (square, px)
XFADE_S = 0.6                   # desk loop: the end melts into the start over this long
GAME_ANIMS = ["idle", "move", "act", "react"]
VOICES = {"off": "🔇 No voice", "narrator": "🎙 One narrator", "each": "🗣 A voice per character"}
PUB_TENANT = "me"
PUB_URL = os.environ.get("PUB_URL", "http://127.0.0.1:8805")


class ExportError(CP.ProjError):
    pass


def ex_dir(pid: str) -> Path:
    return CP._dir(pid) / "exports"


def ex_file(pid: str, name: str) -> Path | None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,80}", name or ""):
        return None
    f = ex_dir(pid) / name
    return f if f.is_file() else None


def _ff() -> str:
    return shutil.which("ffmpeg") or ""


def _run(cmd: list, timeout: int = 300) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"ffmpeg failed: {e}"
    return "" if r.returncode == 0 else f"ffmpeg failed: {r.stderr[-240:]}"


def _dur(f: Path) -> float:
    fp = shutil.which("ffprobe")
    if not fp:
        return 0.0
    try:
        r = subprocess.run([fp, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(f)],
                           capture_output=True, text=True, timeout=30)
        return float(r.stdout.strip() or 0)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return 0.0


def _slug(p: dict) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (p.get("title") or "project").lower()).strip("-")[:30] or "project"


# ---------------------------------------------------------------- Hermes (imported the way kairos.py reaches the broker)
def _forge() -> bool:
    root = Path(os.environ.get("HERMES_ROOT") or Path.home() / "hermes")
    if not (root / "forge" / "__init__.py").is_file():
        return False
    if str(root) not in sys.path:
        sys.path.append(str(root))
    return True


OWNER = {"who": "owner", "name": "AI Lab", "owner": True}


# ---------------------------------------------------------------- what can be exported
def clip_beats(p: dict) -> list[dict]:
    """Beats with a fresh clip file, in beat order."""
    return [s for s in CS.block(p)["beats"] if s.get("clip") and s["clip"].get("file") and not s["clip"].get("stale")
            and CC.clip_file(p["id"], s["k"])]


def options(p: dict) -> dict:
    """What each export would do right now — the page shows this before any tap."""
    st = CS.block(p)
    beats, allb = clip_beats(p), st["beats"]
    r = CP.rules(p.get("rating", "adult"))
    form = st.get("form") or (p.get("targets") or ["desk"])[0]
    shape = CS.SHAPE.get(form, "9:16")
    pub_target = next((t for t in ("youtube", "social") if t in (p.get("targets") or [])), "")
    can_pub = bool(pub_target) and pub_target in r["publish"]
    lines = sum(1 for s in beats if (s.get("line") or "").strip())
    why_none = "" if beats else ("Make the clips first (⑩)." if allb else "Plan the story and make clips first.")
    return {
        "beats": len(beats), "of": len(allb), "form": form, "shape": shape, "missing": [s["k"] for s in allb if s not in beats],
        "desk": {"ok": bool(beats), "why": why_none,
                 "words": f"{len(beats)} clips joined in order, the end melts into the start ({XFADE_S} s) · square · "
                          "goes to 🎭 Desk buddy, where the see-through cut-out is made"},
        "game": {"ok": bool(beats), "why": why_none, "anims": [GAME_ANIMS[i] if form == "game" and i < 4 else f"beat{s['k'] + 1}"
                                                             for i, s in enumerate(beats)],
                 "words": f"{FRAMES} frames per beat · {CELL}×{CELL} cells · sprite sheet + Godot 4 SpriteFrames + scene, one .zip"},
        "video": {"ok": bool(beats), "why": why_none, "lines": lines,
                  "words": f"{len(beats)} clips → one {shape} film · sound below · then ✂️ Quick Cut" + (" and 📣 Publishing" if can_pub else "")},
        "voices": VOICES, "sfx": "🔊 Sound effects: no SFX maker is wired into Hermes yet — the film has voice and/or music only.",
        "publish": {"ok": can_pub, "target": pub_target,
                    "why": "" if can_pub else (f"{r['label']} is never published to YouTube, social or stores — it stays on the desk / in the game."
                                               if pub_target else "Pick ▶️ YouTube or 📱 Social in ② to publish a video."),
                    "age_gate": p.get("rating") == "mature"},
        "music": music_list(),
    }


def music_list() -> list[dict]:
    """Up to 40 songs from Hermes ▸ Songs & videos for the 🎵 under-the-film picker. [] when Hermes isn't importable."""
    if not _forge():
        return []
    try:
        from forge.studios import media_lib as ML                # noqa: PLC0415
        items = ML.list_items({"kind": "audio"}, OWNER).get("items", [])
        return [{"id": i["id"], "title": i.get("title") or i.get("name"), "s": round(float((i.get("meta") or {}).get("duration") or 0))}
                for i in items[:40]]
    except Exception:                                            # noqa: BLE001 — no picker beats a broken page
        return []


# ---------------------------------------------------------------- 🎭 desk loop
def seamless(src: Path, out: Path, x: float = XFADE_S) -> str:
    """The last x seconds cross-fade into the first x seconds; the result is (length − x) long and loops without a jump."""
    ff, L = _ff(), _dur(src)
    if not ff:
        return "ffmpeg isn't installed on this computer"
    if L < 3 * x:
        shutil.copyfile(src, out)
        return ""
    fc = (f"[0:v]split[a][b];[a]trim=start={x},setpts=PTS-STARTPTS[body];[b]trim=0:{x},setpts=PTS-STARTPTS[head];"
          f"[body][head]xfade=transition=fade:duration={x}:offset={L - 2 * x:.3f},format=yuv420p[v]")
    return _run([ff, "-y", "-loglevel", "error", "-i", str(src), "-filter_complex", fc, "-map", "[v]", "-an",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-movflags", "+faststart", str(out)])


def _join_clips(p: dict, beats: list[dict], shape: str, wavs: dict, d: Path) -> tuple[list[Path], str]:
    pieces = []
    for s in beats:
        clip = CC.clip_file(p["id"], s["k"])
        out = d / f"p{s['k']:03d}.mp4"
        real = _dur(clip)                                          # live 12-08: Wan 5B gives 5 s for an 8 s beat → 3 s frozen
        secs = max(1, int(real + 0.5)) if real else int(s["clip"].get("seconds") or s.get("seconds") or 4)
        w = wavs.get(s["k"])
        if w is not None:                                         # a line can run longer than the clip: the clip holds its last frame
            secs = max(secs, int(_dur(w) + 0.99))
        why = _segment(clip, w, secs, shape, out)
        if why:
            return [], f"beat {s['k'] + 1}: {why}"
        pieces.append(out)
    return pieces, ""


# Publishing-size films (12-08: 720×1280 social was upscaled and looked soft). Desk/game stay square 1080.
EXPORT_SIZE = {"9:16": (1080, 1920), "16:9": (1920, 1080)}


def _segment(clip, wav, secs, shape, out):
    from . import story                                           # noqa: PLC0415
    return story.segment(clip, wav, secs, shape, out, EXPORT_SIZE.get(shape))


def desk(p: dict, note) -> dict:
    from . import story                                           # noqa: PLC0415
    beats = clip_beats(p)
    if not beats:
        raise ExportError("not_ready", "🎞", "No fresh clips yet — make them in ⑩ first.")
    out = ex_dir(p["id"])
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{_slug(p)}-desk-loop.mp4"
    notes = []
    with tempfile.TemporaryDirectory() as d:
        note(f"🎞 Joining {len(beats)} clips (square)…")
        pieces, why = _join_clips(p, beats, "1:1", {}, Path(d))
        if why:
            raise ExportError("failed", "🎞", why)
        joined = Path(d) / "joined.mp4"
        why = story.join(pieces, joined)
        if why:
            raise ExportError("failed", "🎞", why)
        note("🔁 Melting the end into the start…")
        why = seamless(joined, target)
        if why:
            raise ExportError("failed", "🔁", why)
    rec = {"file": target.name, "at": time.time(), "seconds": round(_dur(target), 1), "notes": notes, "handed": {}}
    note("🎭 Handing it to Desk buddy…")
    rec["handed"]["buddy"] = to_buddy(target, p["title"])
    return _store(p, "desk", rec)


def to_buddy(f: Path, name: str) -> dict:
    """Eidolon import by path (the file stays where it is; Eidolon links it). → {ok, id, link} or {ok: False, why}."""
    if not _forge():
        return {"ok": False, "why": "Hermes isn't on this computer — open 🎭 Desk buddy and pick the file by hand."}
    try:
        from forge.eidolon import api as EA                       # noqa: PLC0415
        st, out = EA.handle("POST", "/api/eidolon/import_url", "", json.dumps(
            {"path": str(f), "name": f"{name[:40]} loop", "source": "ailab-charproj"}).encode(), owner=True)
        b = (out or {}).get("buddy") or {}
        if st == 200 and b.get("id"):
            return {"ok": True, "id": b["id"], "existing": bool(out.get("existing")), "link": f"/eidolon?buddy={b['id']}"}
        return {"ok": False, "why": str((out or {}).get("error") or f"Desk buddy said {st}")[:200]}
    except Exception as e:                                        # noqa: BLE001 — the file is made either way
        return {"ok": False, "why": f"Desk buddy didn't take it ({type(e).__name__}: {str(e)[:160]})"}


# ---------------------------------------------------------------- 🎮 game pack
IMG_PY = os.path.expanduser(os.environ.get("HERMES_IMAGE_STUDIO_PY", "~/hermes-forge/venvs/image-studio/bin/python"))
MATTE_TIMEOUT_S = 20 * 60                 # includes waiting for the card (CardSlot / Kairos)


def card_matte(frames: list[Path], run=subprocess.run) -> dict:
    """✂️ See-through on gandalf's card: Hermes's matte_batch in the Image Studio venv (onnxruntime-gpu, ~0.2 s a frame).
    Live 12-08 the Lab's own python ran BiRefNet on the CPU — ~7 min a beat, starved the Argus phone, froze Chrome.
    → {ok, done, engine, ms_per_frame} or {ok: False, error}. Never falls back to the CPU."""
    root = Path(os.environ.get("HERMES_ROOT") or Path.home() / "hermes")
    if not os.path.isfile(IMG_PY) or not (root / "forge" / "image_studio" / "ai" / "matte_batch.py").is_file():
        return {"ok": False, "error": "Hermes's Image Studio (the cut-out on the graphics card) isn't on this computer"}
    try:
        r = run([IMG_PY, "-m", "forge.image_studio.ai.matte_batch", json.dumps([str(f) for f in frames])], cwd=str(root),
                capture_output=True, text=True, timeout=MATTE_TIMEOUT_S, env={**os.environ, "HERMES_GPU_ONLY": "1"})
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"ok": False, "error": f"the cut-out didn't finish ({str(e)[:120]})"}
    for line in reversed((r.stdout or "").strip().splitlines()):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return {"ok": False, "error": f"no answer from the cut-out ({(r.stderr or '')[-160:]})"}


def tres(slug: str, anims: list[str], frames: int, cell: int, fps: int = 8) -> str:
    subs, blocks = [], []
    for r, name in enumerate(anims):
        refs = []
        for c in range(frames):
            sid = f"a{r}_{c}"
            subs.append(f'[sub_resource type="AtlasTexture" id="{sid}"]\natlas = ExtResource("1_sheet")\n'
                        f'region = Rect2({c * cell}, {r * cell}, {cell}, {cell})\n')
            refs.append('{\n"duration": 1.0,\n"texture": SubResource("' + sid + '")\n}')
        blocks.append('{\n"frames": [' + ", ".join(refs) + f'],\n"loop": true,\n"name": &"{name}",\n"speed": {float(fps)}\n}}')
    head = (f'[gd_resource type="SpriteFrames" load_steps={len(subs) + 2} format=3]\n\n'
            f'[ext_resource type="Texture2D" path="res://{slug}/sheet.png" id="1_sheet"]\n\n')
    return head + "\n".join(subs) + "\n[resource]\nanimations = [" + ", ".join(blocks) + "]\n"


def tscn(slug: str, name: str, first: str) -> str:
    node = re.sub(r"[^A-Za-z0-9_]", "", name.title().replace(" ", "")) or "Character"
    return (f'[gd_scene load_steps=2 format=3]\n\n[ext_resource type="SpriteFrames" path="res://{slug}/{slug}.tres" id="1_frames"]\n\n'
            f'[node name="{node}" type="AnimatedSprite2D"]\nsprite_frames = ExtResource("1_frames")\nanimation = &"{first}"\n'
            f'autoplay = "{first}"\n')


def project_godot(slug: str, title: str) -> str:
    return ('; Engine configuration file.\nconfig_version=5\n\n[application]\n\n'
            f'config/name="{title.replace(chr(34), "")} sprites"\nrun/main_scene="res://{slug}/{slug}.tscn"\n'
            'config/features=PackedStringArray("4.3")\n\n[display]\n\nwindow/size/viewport_width=512\nwindow/size/viewport_height=512\n')


def game(p: dict, note, mcp=None, see_through: bool = True) -> dict:
    beats = clip_beats(p)
    if not beats:
        raise ExportError("not_ready", "🎞", "No fresh clips yet — make them in ⑩ first.")
    ff = _ff()
    if not ff:
        raise ExportError("failed", "🎞", "ffmpeg isn't installed on this computer")
    opt = options(p)
    anims = opt["game"]["anims"]
    slug = _slug(p).replace("-", "_")
    out = ex_dir(p["id"])
    out.mkdir(parents=True, exist_ok=True)
    notes = []
    with tempfile.TemporaryDirectory() as d:
        D = Path(d)
        pack = D / "pack"
        (pack / slug).mkdir(parents=True)
        dirs = []
        for r, s in enumerate(beats):
            clip = CC.clip_file(p["id"], s["k"])
            L = _dur(clip) or float(s["clip"].get("seconds") or 4)
            fr = D / f"r{r}"
            fr.mkdir()
            note(f"🖼 {anims[r]}: {FRAMES} frames from beat {s['k'] + 1}…")
            why = _run([ff, "-y", "-loglevel", "error", "-i", str(clip), "-vf",
                        f"fps={FRAMES / max(L, 0.5):.4f},scale={CELL}:{CELL}:force_original_aspect_ratio=decrease",
                        "-frames:v", str(FRAMES), str(fr / "f%02d.png")])
            got = sorted(fr.glob("f*.png"))
            if why or not got:
                raise ExportError("failed", "🖼", why or f"no frames came out of beat {s['k'] + 1}")
            while len(got) < FRAMES:                              # a short clip: hold the last frame
                nxt = fr / f"f{len(got) + 1:02d}.png"
                shutil.copyfile(got[-1], nxt)
                got.append(nxt)
            dirs.append(fr)
        see = False
        if see_through:
            allf = [f for fr in dirs for f in sorted(fr.glob("f*.png"))]
            note(f"✂️ Cutting out {len(allf)} frames on the graphics card…")
            m = card_matte(allf)
            see = bool(m.get("ok")) and m.get("done") == len(allf)
            if see:
                notes.append(f"✂️ See-through on the card: {m['done']} frames · {m.get('ms_per_frame')} ms each · {m.get('engine') or 'BiRefNet'}")
            else:
                card = f" (card: {m.get('free_gb')} GB free, cap {m.get('cap_gb')} GB)" if m.get("cap_gb") else ""
                notes.append("Backdrops kept — " + (m.get("error") or f"only {m.get('done', 0)} of {len(allf)} frames were cut out")
                             + card + ". 🎭 Desk buddy can cut one out.")
        else:
            notes.append("Backdrops kept (see-through was off).")
        rows = []
        for r, fr in enumerate(dirs):
            row = D / f"row{r}.png"
            why = _run([ff, "-y", "-loglevel", "error", "-framerate", "1", "-i", str(fr / "f%02d.png"), "-vf",
                        f"format=rgba,pad={CELL}:{CELL}:(ow-iw)/2:(oh-ih)/2:color=0x00000000,tile={FRAMES}x1",
                        "-frames:v", "1", str(row)])
            if why:
                raise ExportError("failed", "🖼", why)
            rows.append(row)
        sheet = pack / slug / "sheet.png"
        if len(rows) == 1:
            shutil.copyfile(rows[0], sheet)
        else:
            cmd = [ff, "-y", "-loglevel", "error"]
            for rw in rows:
                cmd += ["-i", str(rw)]
            why = _run(cmd + ["-filter_complex", f"vstack=inputs={len(rows)}", "-frames:v", "1", str(sheet)])
            if why:
                raise ExportError("failed", "🖼", why)
        (pack / slug / f"{slug}.tres").write_text(tres(slug, anims, FRAMES, CELL), encoding="utf-8")
        (pack / slug / f"{slug}.tscn").write_text(tscn(slug, p["title"], anims[0]), encoding="utf-8")
        (pack / "project.godot").write_text(project_godot(slug, p["title"]), encoding="utf-8")
        (pack / "README.txt").write_text(
            f"{p['title']} — sprite pack from AI Lab 🎬 Character projects\n\n"
            f"Animations: {', '.join(anims)} · {FRAMES} frames each · {CELL}x{CELL} px · 8 fps, looping\n"
            f"Use in your game: copy the {slug}/ folder into the game's project folder, then add {slug}/{slug}.tscn "
            f"(an AnimatedSprite2D) to a scene. Opened on its own (project.godot) it plays '{anims[0]}'.\n"
            f"Rating: {CP.rules(p.get('rating', 'adult'))['label']} — {CP.rules(p.get('rating', 'adult'))['says']}\n", encoding="utf-8")
        shutil.copyfile(sheet, out / f"{_slug(p)}-sheet.png")
        check = godot_check(pack, mcp)
        if check:
            notes.append(check)
        z = out / f"{_slug(p)}-godot.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(pack.rglob("*")):
                if f.is_file():
                    zf.write(f, f.relative_to(pack).as_posix())
    rec = {"file": z.name, "sheet": f"{_slug(p)}-sheet.png", "anims": anims, "frames": FRAMES, "cell": CELL,
           "see_through": see, "at": time.time(), "notes": notes, "handed": {}}
    return _store(p, "game", rec)


def godot_check(pack: Path, mcp) -> str:
    """Hermes's pinned Godot opens the pack (godot_check). '' = fine or not checked silently; else a note line."""
    if mcp is None:
        return "Not opened in Godot here (no Hermes link) — godot_check is the first thing to run on it."
    try:
        from . import godot_lane as GL                            # noqa: PLC0415
        res = GL._wait(mcp, mcp.call("godot_check", {"files": GL.files(pack, "")}))
    except Exception as e:                                        # noqa: BLE001
        return f"Godot check didn't run ({str(getattr(e, 'message', '') or e)[:120]})."
    if res.get("error"):
        return f"⚠️ Godot check: {str(res['error'])[:200]}"
    errs = res.get("errors") or []
    return ("✅ Opens in Godot (godot_check)" if not errs else f"⚠️ Godot check: {'; '.join(str(x)[:100] for x in errs[:3])}")


# ---------------------------------------------------------------- 🎬 video with sound
def video(p: dict, mcp, voice: str, music: str, note) -> dict:
    from . import story                                           # noqa: PLC0415
    beats = clip_beats(p)
    if not beats:
        raise ExportError("not_ready", "🎞", "No fresh clips yet — make them in ⑩ first.")
    voice = voice if voice in VOICES else "off"
    opt = options(p)
    shape = opt["shape"]
    out = ex_dir(p["id"])
    out.mkdir(parents=True, exist_ok=True)
    notes, wavs = [], {}
    audio_dir = out / "audio"
    with tempfile.TemporaryDirectory() as d:
        D = Path(d)
        if voice != "off":
            voices, names, picks = [], [c["name"] for c in p.get("cast", [])], {}
            if voice == "each" and mcp is not None:
                try:
                    voices = [v if isinstance(v, str) else v.get("id", "") for v in mcp.call("narrate_status", {}).get("voices") or []]
                    cards = []
                    for c in p.get("cast", []):
                        try:
                            cards.append({**mcp.call("cast_get", {"id": c["id"]}), "name": c["name"]})
                        except Exception:                         # noqa: BLE001
                            cards.append({"name": c["name"], "brief": c.get("brief", "")})
                    picks = pick_voices(cards, voices)
                except Exception:                                 # noqa: BLE001
                    voices = []
                if not voices:
                    notes.append("🗣 No voice list from Hermes — one narrator instead.")
                else:
                    notes.append("🗣 " + " · ".join(f"{n}: {voice_label(v)}" for n, v in picks.items()))
            for s in beats:
                line = (s.get("line") or "").strip()
                if not line:
                    continue
                if mcp is None:
                    notes.append("🎙 Narration needs Hermes — the film is silent where lines were.")
                    break
                args = {"text": line[:400]}
                sp = speaker_of(s, names)
                if voice == "each" and picks.get(sp):
                    args["voice"] = picks[sp]
                note(f"🎙 Voice for beat {s['k'] + 1}…")
                try:
                    r = mcp.call("narrate", args)
                    audio_dir.mkdir(parents=True, exist_ok=True)
                    w = audio_dir / f"beat-{s['k']}.wav"
                    w.write_bytes(base64.b64decode(r["b64"]))
                    wavs[s["k"]] = w
                except Exception as e:                            # noqa: BLE001 — that beat stays silent
                    notes.append(f"🎙 Beat {s['k'] + 1} silent: {str(getattr(e, 'message', '') or e)[:100]}")
            if not wavs and not any("Narration needs" in n for n in notes):
                notes.append("🎙 No beat has a spoken line — write one on a beat card (📄) to hear it.")
        note(f"🎞 Joining {len(beats)} clips ({shape})…")
        pieces, why = _join_clips(p, beats, shape, wavs, D)
        if why:
            raise ExportError("failed", "🎞", why)
        film = D / "film.mp4"
        why = story.join(pieces, film)
        if why:
            raise ExportError("failed", "🎞", why)
        target = out / f"{_slug(p)}-{shape.replace(':', 'x')}.mp4"
        song = _song(music) if music else None
        if music and not song:
            notes.append("🎵 That song isn't in Songs & videos any more — no music.")
        if song:
            note("🎵 Putting the song under it…")
            L = _dur(film)
            fade = max(0.0, L - 1.5)
            why = _run([_ff(), "-y", "-loglevel", "error", "-i", str(film), "-i", str(song), "-filter_complex",
                        f"[1:a]volume={0.22 if wavs else 0.8},afade=t=out:st={fade:.2f}:d=1.5,aresample=24000[m];"
                        f"[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-t", f"{L:.2f}", "-movflags", "+faststart", str(target)])
            if why:
                notes.append(f"🎵 Couldn't mix the song ({why[:100]}) — film without it.")
                shutil.copyfile(film, target)
        else:
            shutil.copyfile(film, target)
    notes.append(opt["sfx"])
    rec = {"file": target.name, "at": time.time(), "seconds": round(_dur(target), 1), "shape": shape, "voice": voice,
           "music": music if song else "", "lines": len(wavs), "notes": notes, "handed": {}}
    return _store(p, "video", rec)


ACCENT = {"a": "🇺🇸", "b": "🇬🇧", "e": "🇪🇸", "f": "🇫🇷", "h": "🇮🇳", "i": "🇮🇹", "j": "🇯🇵", "p": "🇧🇷", "z": "🇨🇳"}
# Kokoro's own quality grades, best first (12-08: alphabetical gave af_alloy — ~140 Hz, reads deep — to a woman)
VOICE_RANK = ["af_heart", "af_bella", "af_nicole", "af_sarah", "af_kore", "af_aoede", "bf_emma", "bf_isabella", "af_nova", "af_sky",
              "am_michael", "am_fenrir", "am_puck", "am_echo", "bm_george", "bm_fable", "am_adam", "bm_lewis"]
FEM_RX = r"\b(woman|women|female|girl|lady|she|her)\b"
MASC_RX = r"\b(man|men|male|guy|boy|he|him)\b"


def voice_label(v: str) -> str:
    """af_heart → '🇺🇸 ♀ Heart' (Kokoro ids: accent letter + f/m + name)."""
    m = re.fullmatch(r"([a-z])([fm])_([a-z0-9]+)", v or "")
    if not m:
        return v
    return f"{ACCENT.get(m.group(1), '🌐')} {'♀' if m.group(2) == 'f' else '♂'} {m.group(3).title()}"


def gender_of(card: dict) -> str:
    t = " ".join(str(card.get(k) or "") for k in ("brief", "body_notes", "traits")).lower()
    if re.search(FEM_RX, t):
        return "f"
    if re.search(MASC_RX, t):
        return "m"
    return ""


def pick_voices(cards: list[dict], voices: list[str]) -> dict[str, str]:
    """name → narrator voice. The card's own 🗣 voice first; else one by the brief (a woman gets a female voice), each
    character a different one (12-08 live: list order gave Cynthia a ~145 Hz voice)."""
    out, used = {}, set()
    for c in cards:
        v = c.get("voice")
        if v and (not voices or v in voices):
            out[c["name"]] = v
            used.add(v)
    for c in cards:
        if c["name"] in out:
            continue
        g = gender_of(c)
        ranked = sorted(voices, key=lambda v: (VOICE_RANK.index(v) if v in VOICE_RANK else len(VOICE_RANK), v))
        pool = [v for v in ranked if v not in used and (not g or re.fullmatch(rf"[a-z]{g}_.+", v))] or [v for v in ranked if v not in used] or ranked
        if pool:
            out[c["name"]] = pool[0]
            used.add(pool[0])
    return out


def speaker_of(s: dict, names: list[str]) -> str:
    """Who says this beat's line: the planned speaker, else the people in the beat take turns by beat number
    (12-08 live: every beat listed Cynthia first, so 🗣 'a voice per character' gave all 5 lines her voice)."""
    if s.get("speaker") in names:
        return s["speaker"]
    who = [w for w in (s.get("who") or []) if w in names]
    return who[int(s.get("k") or 0) % len(who)] if who else ""


def _song(mid: str) -> Path | None:
    if not (_forge() and re.fullmatch(r"[a-f0-9]{8,32}", mid or "")):
        return None
    try:
        from forge.studios import media_lib as ML                 # noqa: PLC0415
        hit = ML.lookup(mid, OWNER)
        return hit[0] if hit and hit[0].is_file() else None
    except Exception:                                             # noqa: BLE001
        return None


# ---------------------------------------------------------------- hand-offs (two taps on the page)
def to_quickcut(p: dict) -> dict:
    """The film → Songs & videos (🔒 private unless 🟢 all ages) → a Quick Cut address."""
    ex = (p.get("exports") or {}).get("video") or {}
    f = ex_file(p["id"], ex.get("file", ""))
    if not f:
        raise ExportError("not_ready", "🎬", "Make the video first.")
    if (ex.get("handed") or {}).get("quickcut", {}).get("ok"):
        return p
    if not _forge():
        raise ExportError("blocked", "✂️", "Hermes isn't on this computer — Quick Cut lives there.")
    from forge.studios import media_lib as ML                     # noqa: PLC0415
    size = f.stat().st_size
    s = ML.start({"name": f"{p['title'][:60]} ({ex.get('shape', '')}).mp4", "size": size}, OWNER)
    if not s.get("ok"):
        raise ExportError("failed", "✂️", f"Songs & videos refused it: {s.get('error')}")
    with open(f, "rb") as fh:
        off = 0
        while off < size:
            n = min(ML.CHUNK, size - off)
            c = ML.chunk(s["u"], off, n, fh, OWNER)
            if not c.get("ok"):
                raise ExportError("failed", "✂️", f"Upload stopped: {c.get('error')}")
            off += n
    fin = ML.finish({"u": s["u"]}, OWNER)
    mid = str(((fin.get("item") or {}).get("id")) or "")
    if not mid:
        raise ExportError("failed", "✂️", f"Songs & videos didn't finish it: {fin.get('error')}")
    private = p.get("rating") != "all"
    if private:
        try:
            ML.edit("private", {"id": mid, "on": True}, OWNER)
        except Exception:                                         # noqa: BLE001
            pass
    ex.setdefault("handed", {})["quickcut"] = {"ok": True, "media": mid, "private": private, "at": time.time(),
                                               "link": f"/quickcut?src=media:{mid}"}
    return _store(p, "video", ex)


def to_publishing(p: dict, post=None) -> dict:
    """The film → 📣 Publishing library (tenant me) — only when the rating allows a YouTube/social target."""
    opt = options(p)
    if not opt["publish"]["ok"]:
        raise ExportError("blocked", "🔞", opt["publish"]["why"])
    ex = (p.get("exports") or {}).get("video") or {}
    f = ex_file(p["id"], ex.get("file", ""))
    if not f:
        raise ExportError("not_ready", "🎬", "Make the video first.")
    if (ex.get("handed") or {}).get("publishing", {}).get("ok"):
        return p
    body = {"tenant": PUB_TENANT, "op": "import", "path": str(f), "title": p["title"][:120]}
    try:
        out = (post or _post)(PUB_URL + "/api/act", body)
    except Exception as e:                                        # noqa: BLE001
        raise ExportError("failed", "📣", f"Publishing isn't answering ({str(e)[:120]}).") from None
    aid = str((out or {}).get("id") or ((out or {}).get("asset") or {}).get("id") or "")
    if not aid:
        raise ExportError("failed", "📣", f"Publishing didn't take it: {str((out or {}).get('error') or out)[:160]}")
    ex.setdefault("handed", {})["publishing"] = {"ok": True, "asset": aid, "at": time.time(), "age_gate": opt["publish"]["age_gate"],
                                                 "link": "/svc/publishing/"}
    return _store(p, "video", ex)


def _post(url: str, body: dict) -> dict:
    import urllib.error                                           # noqa: PLC0415
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:          # noqa: S310 — loopback only
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:                           # Publishing answers 400 {"error": …} on a refusal
        try:
            return json.loads(e.read().decode() or "{}")
        except ValueError:
            return {"error": f"HTTP {e.code}"}


# ---------------------------------------------------------------- store + view
def _store(p: dict, kind: str, rec: dict) -> dict:
    p = CP.load(p["id"])                                          # a job ran meanwhile: write on the newest copy
    p.setdefault("exports", {})[kind] = rec
    p["stage"] = "exports"
    return CP.save(p)


def view(p: dict) -> dict:
    out = {}
    for k, rec in (p.get("exports") or {}).items():
        r = dict(rec)
        if ex_file(p["id"], r.get("file", "")):
            r["url"] = f"/api/charproj/export?id={p['id']}&f={r['file']}&t={int(r.get('at') or 0)}"
        else:
            r["gone"] = True
        if r.get("sheet") and ex_file(p["id"], r["sheet"]):
            r["sheet_url"] = f"/api/charproj/export?id={p['id']}&f={r['sheet']}&t={int(r.get('at') or 0)}"
        r["stale"] = bool(clip_beats(p)) and any(float(s["clip"].get("at") or 0) > float(r.get("at") or 0) for s in clip_beats(p))
        out[k] = r
    return {"exports": out, "export_options": options(p), "export_kinds": KINDS}

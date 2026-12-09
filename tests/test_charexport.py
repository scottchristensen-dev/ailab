"""📦 Exports for character projects (M5, 2026-12-08): desk loop (seamless), Godot sprite pack, video with sound, hand-offs."""
from __future__ import annotations

import base64
import os
import shutil
import subprocess
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

from ailab import charexport as CE
from ailab import charproj as CP
from ailab import charstory as CS
from tests.test_charclips import ClipMCP, _boarded
from tests.test_server import Srv

FF = shutil.which("ffmpeg")
WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
HTML = (WEB / "charproj.html").read_text(encoding="utf-8")


def _wav(path: Path, secs: float = 1.0) -> bytes:
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=f=440:d={secs}", str(path)], check=True)
    return path.read_bytes()


class VoiceMCP(ClipMCP):
    def call(self, tool, args=None):
        if tool == "narrate":
            self.calls.append((tool, args))
            return {"b64": base64.b64encode(_wav(Path(os.environ["AILAB_HOME"]) / "n.wav", 1.2)).decode()}
        if tool == "narrate_status":
            return {"voices": ["v1", "v2"]}
        if tool == "godot_check":
            return {"ok": True, "errors": []}
        return super().call(tool, args)


def _clipped(rating="adult", target="social", n=2, line=True):
    """A project with n beats that have real (tiny) clips made by ffmpeg."""
    p = _boarded(rating, target)
    d = CP._dir(p["id"]) / "clips"
    d.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(p["story"]["beats"][:n]):
        f = d / f"beat-{s['k']}.mp4"
        subprocess.run([FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={['red', 'blue', 'green'][i % 3]}:s=160x160:d=2:r=12",
                        "-pix_fmt", "yuv420p", str(f)], check=True)
        s["clip"] = {"file": f.name, "how": "pan-zoom", "seconds": 2, "at": time.time(), "stale": False}
        if line:
            s["line"] = f"Line {i + 1}"
    return CP.save(p)


@unittest.skipUnless(FF, "ffmpeg needed")
class Exports(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        os.environ["HERMES_ROOT"] = os.path.join(self.tmp.name, "nowhere")      # no Hermes: hand-offs say so
        self.steps = []

    def tearDown(self):
        self.tmp.cleanup()
        for k in ("AILAB_HOME", "HERMES_ROOT"):
            os.environ.pop(k, None)

    def note(self, t):
        self.steps.append(t)

    def test_options_before_clips(self):
        p = _boarded()
        o = CE.options(p)
        self.assertEqual(o["beats"], 0)
        self.assertFalse(o["desk"]["ok"])
        self.assertIn("clips", o["desk"]["why"].lower())
        with self.assertRaises(CP.ProjError):
            CE.desk(p, self.note)

    def test_rating_gates_publishing(self):
        self.assertFalse(CE.options(_clipped("adult", "social"))["publish"]["ok"])
        o = CE.options(_clipped("mature", "youtube"))
        self.assertTrue(o["publish"]["ok"])
        self.assertTrue(o["publish"]["age_gate"])
        self.assertTrue(CE.options(_clipped("all", "social"))["publish"]["ok"])
        self.assertFalse(CE.options(_clipped("all", "desk"))["publish"]["ok"])          # no youtube/social target
        p = _clipped("adult", "social")
        with self.assertRaises(CP.ProjError) as e:
            CE.to_publishing(p, post=lambda u, b: self.fail("must not post"))
        self.assertEqual(e.exception.code, "blocked")

    def test_desk_loop_is_seamless_and_shorter(self):
        p = _clipped("adult", "desk")
        p = CE.desk(p, self.note)
        rec = p["exports"]["desk"]
        f = CE.ex_file(p["id"], rec["file"])
        self.assertTrue(f)
        self.assertAlmostEqual(rec["seconds"], 4.0 - CE.XFADE_S, delta=0.25)          # 2 × 2 s − the cross-fade
        self.assertFalse(rec["handed"]["buddy"]["ok"])                                 # no Hermes here → says so
        self.assertIn("Hermes", rec["handed"]["buddy"]["why"])
        self.assertEqual(p["stage"], "exports")

    def test_game_pack_sheet_and_godot_files(self):
        p = _clipped("adult", "game", n=2)
        p = CE.game(p, self.note, VoiceMCP())
        rec = p["exports"]["game"]
        z = CE.ex_file(p["id"], rec["file"])
        with zipfile.ZipFile(z) as zf:
            names = zf.namelist()
            slug = CE._slug(p).replace("-", "_")
            self.assertIn("project.godot", names)
            self.assertIn(f"{slug}/sheet.png", names)
            tres = zf.read(f"{slug}/{slug}.tres").decode()
            self.assertIn('type="SpriteFrames"', tres)
            self.assertEqual(tres.count('type="AtlasTexture"'), CE.FRAMES * 2)
            self.assertIn(f"region = Rect2({CE.CELL * (CE.FRAMES - 1)}, {CE.CELL}, {CE.CELL}, {CE.CELL})", tres)
            self.assertIn('autoplay = "', zf.read(f"{slug}/{slug}.tscn").decode())
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                              str(CE.ex_file(p["id"], rec["sheet"]))], capture_output=True, text=True).stdout.strip()
        self.assertEqual(out, f"{CE.CELL * CE.FRAMES},{CE.CELL * 2}")
        self.assertFalse(rec["see_through"])
        self.assertTrue(any("Backdrops kept" in n for n in rec["notes"]))
        self.assertTrue(any("Opens in Godot" in n for n in rec["notes"]))

    def test_social_film_pieces_are_1080x1920(self):
        d = Path(self.tmp.name)
        src = d / "in.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=720x1280:d=1:r=30",
                        "-pix_fmt", "yuv420p", str(src)], check=True)
        out = d / "seg.mp4"
        self.assertEqual(CE._segment(src, None, 1, "9:16", out), "")
        wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                             str(out)], capture_output=True, text=True).stdout.strip()
        self.assertEqual(wh, "1080,1920")

    def test_card_matte_reads_the_json_line_and_never_runs_without_hermes(self):
        self.assertFalse(CE.card_matte([Path("/x.png")])["ok"])                     # HERMES_ROOT points nowhere
        root = Path(self.tmp.name) / "hermes"
        (root / "forge" / "image_studio" / "ai").mkdir(parents=True)
        (root / "forge" / "image_studio" / "ai" / "matte_batch.py").write_text("")
        os.environ["HERMES_ROOT"] = str(root)
        py = Path(self.tmp.name) / "py"
        py.write_text("")
        old = CE.IMG_PY
        CE.IMG_PY = str(py)
        try:
            seen = {}

            class R:
                stdout, stderr = 'log line\n{"ok": true, "done": 2, "engine": "onnxruntime-gpu", "ms_per_frame": 180}\n', ""

            def fake(cmd, **kw):
                seen.update(cmd=cmd, env=kw.get("env", {}))
                return R()
            out = CE.card_matte([Path("/a.png"), Path("/b.png")], run=fake)
        finally:
            CE.IMG_PY = old
        self.assertEqual(out["done"], 2)
        self.assertEqual(seen["cmd"][1:3], ["-m", "forge.image_studio.ai.matte_batch"])
        self.assertEqual(seen["env"]["HERMES_GPU_ONLY"], "1")

    def test_game_without_see_through_says_so(self):
        p = CE.game(_clipped("adult", "game", n=1), self.note, None, see_through=False)
        self.assertTrue(any("see-through was off" in n for n in p["exports"]["game"]["notes"]))

    def test_video_with_voices_then_quickcut_needs_hermes(self):
        p = _clipped("adult", "social")
        m = VoiceMCP()
        p = CE.video(p, m, "each", "", self.note)
        rec = p["exports"]["video"]
        self.assertEqual(rec["lines"], 2)
        self.assertEqual([a.get("voice") for t, a in m.calls if t == "narrate"][:1], ["v1"])
        self.assertEqual(rec["shape"], "9:16")
        self.assertTrue(any("SFX" in n for n in rec["notes"]))
        with self.assertRaises(CP.ProjError) as e:
            CE.to_quickcut(p)
        self.assertEqual(e.exception.code, "blocked")

    def test_publish_import_records_asset(self):
        p = CE.video(_clipped("all", "youtube", line=False), None, "off", "", self.note)
        sent = []
        p = CE.to_publishing(p, post=lambda u, b: sent.append((u, b)) or {"id": "a1", "title": b["title"]})
        self.assertEqual(sent[0][1]["op"], "import")
        self.assertEqual(sent[0][1]["tenant"], "me")
        self.assertTrue(sent[0][1]["path"].endswith(".mp4"))
        self.assertEqual(p["exports"]["video"]["handed"]["publishing"]["asset"], "a1")
        p2 = CE.to_publishing(p, post=lambda u, b: self.fail("sent twice"))           # already handed: no repeat
        self.assertTrue(p2["exports"]["video"]["handed"]["publishing"]["ok"])

    def test_pieces_use_the_real_clip_length(self):
        p = _clipped("adult", "desk")
        for s in p["story"]["beats"][:2]:
            s["clip"]["seconds"] = 8                                                 # asked 8 s, the files are 2 s
        p = CP.save(p)
        rec = CE.desk(p, self.note)["exports"]["desk"]
        self.assertAlmostEqual(rec["seconds"], 4.0 - CE.XFADE_S, delta=0.25)

    def test_speaker_planned_else_turns(self):
        names = ["Ash", "Cyn"]
        self.assertEqual(CE.speaker_of({"k": 0, "who": ["Ash", "Cyn"], "speaker": "Cyn"}, names), "Cyn")
        self.assertEqual(CE.speaker_of({"k": 0, "who": ["Ash", "Cyn"]}, names), "Ash")
        self.assertEqual(CE.speaker_of({"k": 1, "who": ["Ash", "Cyn"]}, names), "Cyn")
        self.assertEqual(CE.speaker_of({"k": 3, "who": []}, names), "")

    def test_voice_picks_card_then_gender_then_distinct(self):
        voices = ["am_adam", "af_heart", "af_bella", "bm_george"]
        cards = [{"name": "Cyn", "brief": "short black woman with long hair"}, {"name": "Ash", "brief": "tall woman, freckles", "voice": "af_bella"},
                 {"name": "Ben", "brief": "a bearded man"}]
        got = CE.pick_voices(cards, voices)
        self.assertEqual(got["Ash"], "af_bella")                     # the card's own pick wins
        self.assertEqual(got["Cyn"], "af_heart")                     # a woman gets a female voice, not the first in the list
        self.assertEqual(got["Ben"], "bm_george")                   # ranked above am_adam
        self.assertEqual(CE.voice_label("af_heart"), "🇺🇸 ♀ Heart")
        two = CE.pick_voices([{"name": "A", "brief": "woman"}, {"name": "B", "brief": "woman"}], ["af_alloy", "af_aoede", "af_bella", "af_heart"])
        self.assertEqual(two, {"A": "af_heart", "B": "af_bella"})            # ranked, not alphabetical
        self.assertEqual(CE.voice_label("bm_george"), "🇬🇧 ♂ George")

    def test_bad_export_names_refused(self):
        p = _clipped()
        for bad in ("../project.json", "x/../../a", "", ".hidden"):
            self.assertIsNone(CE.ex_file(p["id"], bad))


class Page(unittest.TestCase):
    def test_section_and_floor(self):
        self.assertIn("function exportsSection", HTML)
        self.assertIn("'📦 Exports'", HTML)
        self.assertIn("do: 'export'", HTML)
        self.assertIn("do: 'publish'", HTML)
        self.assertNotIn("nb.disabled = true", HTML)
        self.assertIn(".beat img { width: 100%; height: 320px;", HTML)
        self.assertIn(".beat video { width: 100%; height: 320px;", HTML)          # videos grew on metadata and pushed the page              # Argus 12-08: lazy pictures were 0 px → taps lost their place                                 # the old disabled "Next: Exports" is gone


@unittest.skipUnless(FF, "ffmpeg needed")
class Routes(Srv):
    def setUp(self):
        super().setUp()
        self.lab.mcp = VoiceMCP()
        os.environ["HERMES_ROOT"] = os.path.join(self.tmp.name, "nowhere")

    def tearDown(self):
        os.environ.pop("HERMES_ROOT", None)
        super().tearDown()

    def test_voice_try_and_voices_in_view(self):
        p = _clipped("adult", "desk")
        _, d, _ = self.req("/api/charproj", {"op": "voice_try", "voice": "af_heart", "text": "Hi"})
        self.assertTrue(d["ok"] and d["b64"])
        _, d, _ = self.req("/api/charproj?id=" + p["id"])
        self.assertIn("voices", d)

    def test_export_job_and_file_route(self):
        p = _clipped("adult", "desk")
        _, d, _ = self.req("/api/charproj?id=" + p["id"])
        self.assertTrue(d["export_options"]["desk"]["ok"])
        _, d, _ = self.req("/api/charproj", {"op": "story", "do": "export", "kind": "desk", "id": p["id"]})
        self.assertTrue(d["ok"])
        for _ in range(100):
            j = CS.job(p["id"])
            if j and j["state"] != "running":
                break
            time.sleep(0.1)
        self.assertEqual(j["state"], "done", j)
        _, d, _ = self.req("/api/charproj?id=" + p["id"])
        url = d["exports"]["desk"]["url"]
        import urllib.request
        with urllib.request.urlopen(self.base + url, timeout=5) as r:
            self.assertEqual(r.status, 200)
            self.assertEqual(r.headers["Content-Type"], "video/mp4")
            self.assertGreater(len(r.read()), 1000)
        code, _, _ = self.req("/api/charproj/export?id=" + p["id"] + "&f=..%2Fproject.json")
        self.assertEqual(code, 404)
        _, d, _ = self.req("/api/charproj", {"op": "story", "do": "export", "kind": "nope", "id": p["id"]})
        self.assertEqual(d.get("code"), "bad_args")
        _, d, _ = self.req("/api/charproj", {"op": "story", "do": "publish", "id": p["id"]})
        self.assertEqual(d.get("code"), "blocked")


if __name__ == "__main__":
    unittest.main()

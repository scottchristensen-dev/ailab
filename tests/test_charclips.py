"""🎞 Shots → clips for character projects (M4, 2026-12-08): motions on beats, multi-character words, estimate first, clips job, Kairos slot."""
from __future__ import annotations

import base64
import os
import tempfile
import time
import unittest
from pathlib import Path

from ailab import charclips as CC
from ailab import charproj as CP
from ailab import charstory as CS
from ailab import kairos
from tests.test_charproj import CARDS
from tests.test_charstory import PNG, BoardMCP, fake_writer
from tests.test_server import Srv

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
HTML = (WEB / "charproj.html").read_text(encoding="utf-8")


class ClipMCP(BoardMCP):
    local_up = True
    fail_video = False

    def call(self, tool, args=None):
        if tool == "video_models":
            return {"models": [{"id": "local/wan-test", "installed": True, "up": self.local_up, "locked": False}]}
        if tool == "video_make":
            self.calls.append((tool, args))
            if self.fail_video:
                raise RuntimeError("card busy")
            return {"key": "v1"}
        if tool == "video_quote":
            return {"usd": 0.3, "today_usd": 1.0, "daily_cap": 5.0, "model": "venice/test"}
        if tool == "job_wait" and args and args.get("key") == "v1":
            out = Path(os.environ["AILAB_HOME"]) / "fake-clip.mp4"
            out.write_bytes(b"\x00" * 2000)
            return {"finished": True, "state": "done", "result": {"path": str(out), "model": "local/wan-test", "usd": 0}}
        return super().call(tool, args)


def _boarded(rating="adult", target="social", cast=("c-ash-1", "c-cyn-2")):
    p = CP.new("Beach day", [CARDS[c] for c in cast], rating)
    p = CP.set_fields(p, {"targets": [target], "genre": "comedy", "mood": "playful"})
    p = CS.plan(p, fake_writer)
    d = CS.board_dir(p["id"])
    d.mkdir(parents=True, exist_ok=True)
    for s in p["story"]["beats"][:2]:                           # beats 0 and 1 boarded, beat 2 not
        (d / f"beat-{s['k']}.png").write_bytes(PNG)
        s["board"] = {"file": f"beat-{s['k']}.png", "at": time.time(), "stale": False}
    return CP.save(p)


class Words(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        os.environ["HERMES_ROOT"] = os.path.join(self.tmp.name, "nowhere")      # Kairos not reachable in tests

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)
        os.environ.pop("HERMES_ROOT", None)

    def test_multi_character_words_name_everyone_and_keep_them(self):
        p = _boarded()
        p = CS.beat_set(p, 0, {"who": ["Ashley", "Cynthia"]})
        w = CC.clip_prompt(p, p["story"]["beats"][0], {})
        self.assertIn("Ashley = tall, red hair", w)
        self.assertIn("Cynthia = short, dark hair", w)
        self.assertIn("no face swaps", w)
        self.assertIn("Camera: wide", w)
        self.assertIn("Mood: playful", w)
        w1 = CC.clip_prompt(p, p["story"]["beats"][1], {})
        self.assertNotIn("no face swaps", w1)                                   # one person: no multi line

    def test_motion_preset_rides_into_the_words_and_marks_the_clip_stale(self):
        from ailab import motions as MO
        p = _boarded()
        m = MO.save({"name": "High five", "words": "{A} and {B} jump and high-five", "roles": [{"label": "a"}, {"label": "b"}],
                     "moments": [{"name": "slap", "words": "{A}'s palm meets {B}'s", "star": True}], "camera": "slow orbit", "shelves": ["play"]})["motion"]
        self.assertTrue(any(x["id"] == m["id"] for x in CC.motion_choices(p)))
        p = CS.beat_set(p, 0, {"who": ["Ashley", "Cynthia"]})
        p["story"]["beats"][0]["clip"] = {"file": "beat-0.mp4", "stale": False}
        CP.save(p)
        p = CC.motion_set(p, 0, m["id"], "slap")
        mo = p["story"]["beats"][0]["motion"]
        self.assertEqual(mo["who"], {"A": "Ashley", "B": "Cynthia"})
        self.assertIn("Ashley's palm meets Cynthia's", mo["words"])
        self.assertTrue(p["story"]["beats"][0]["clip"]["stale"])
        w = CC.clip_prompt(p, p["story"]["beats"][0], {})
        self.assertIn("Motion: Ashley's palm meets Cynthia's", w)
        self.assertIn("Camera: wide", w)                                        # the beat's own camera wins over the preset's
        p = CC.motion_set(p, 0, "")
        self.assertNotIn("motion", p["story"]["beats"][0])
        with self.assertRaises(CP.ProjError):
            CC.motion_set(p, 0, "m-nope")


class Estimate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        os.environ["HERMES_ROOT"] = os.path.join(self.tmp.name, "nowhere")

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)
        os.environ.pop("HERMES_ROOT", None)

    def test_adult_local_only_time_unknown_until_measured(self):
        p = _boarded()
        e = CC.estimate(p, ClipMCP())
        self.assertEqual((e["beats"], e["missing_board"], e["mode"], e["shape"]), ([0, 1], [2], "private", "9:16"))
        self.assertTrue(e["ai"]["ok"])
        self.assertEqual((e["ai"]["model"], e["ai"]["usd"], e["ai"]["time_known"]), ("local/wan-test", 0.0, False))
        self.assertIn("time unknown", e["ai"]["words"])
        self.assertFalse(e["ai"]["kairos"])
        self.assertEqual(e["free"]["usd"], 0.0)
        m = ClipMCP(); m.local_up = False
        e2 = CC.estimate(p, m)
        self.assertFalse(e2["ai"]["ok"])
        self.assertIn("never leaves", e2["ai"]["why"])

    def test_open_without_local_prices_venice_and_respects_the_cap(self):
        p = _boarded(rating="all", target="youtube")
        m = ClipMCP(); m.local_up = False
        e = CC.estimate(p, m)
        self.assertEqual((e["mode"], e["shape"]), ("open", "16:9"))
        self.assertTrue(e["ai"]["ok"])
        self.assertAlmostEqual(e["ai"]["usd"], 0.6)
        self.assertIn("$0.60 for 2 clips", e["ai"]["words"])
        m2 = ClipMCP(); m2.local_up = False
        orig = m2.call
        m2.call = lambda t, a=None: {"usd": 3.0, "today_usd": 4.0, "daily_cap": 5.0, "model": "venice/test"} if t == "video_quote" else orig(t, a)
        self.assertFalse(CC.estimate(p, m2)["ai"]["ok"])

    def test_measured_times_drive_the_estimate(self):
        p = _boarded()
        p["story"]["clip_times"] = [100.0, 200.0, 150.0]
        CP.save(p)
        e = CC.estimate(p, ClipMCP())
        self.assertEqual((e["ai"]["per_clip_s"], e["ai"]["time_s"], e["ai"]["time_known"]), (150.0, 300.0, True))
        self.assertIn("about 5 min", e["ai"]["words"])


class Make(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        os.environ["HERMES_ROOT"] = os.path.join(self.tmp.name, "nowhere")

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)
        os.environ.pop("HERMES_ROOT", None)

    def test_ai_clips_from_the_storyboard_measured_and_filed(self):
        p = _boarded()
        m = ClipMCP()
        notes = []
        r = CC.make(p, m, None, "ai", {}, notes.append)
        self.assertEqual((r["made"], r["asked"], r["kairos"]), (2, 2, False))
        makes = [a for t, a in m.calls if t == "video_make"]
        self.assertEqual(len(makes), 2)
        self.assertTrue(all(a["model"] == "local/wan-test" and a["aspect_ratio"] == "9:16" and a.get("image_b64") for a in makes))
        self.assertIn("duration", makes[0])
        p = CP.load(p["id"])
        self.assertTrue(CC.clip_file(p["id"], 0) and CC.clip_file(p["id"], 1))
        self.assertIsNone(CC.clip_file(p["id"], 2))
        self.assertEqual(len(p["story"]["clip_times"]), 2)
        self.assertEqual(p["stage"], "clips")
        self.assertEqual(p["story"]["beats"][0]["clip"]["how"], "local/wan-test")
        v = CC.view(p)
        self.assertIn("/api/charproj/clip?id=", v["clips"][0]["url"])
        self.assertEqual(CC.estimate(p, m)["beats"], [])                        # nothing left
        with self.assertRaises(CP.ProjError):
            CC.make(p, m, None, "ai", {}, notes.append)

    def test_ai_failure_falls_to_pan_zoom_and_says_so(self):
        from ailab import video as V
        p = _boarded()
        m = ClipMCP(); m.fail_video = True
        notes, calls = [], []
        orig = V.pan_zoom

        def fake_pan(src, out, secs, aspect):                     # ffmpeg zoompan is real but slow — the fallback path is what's tested
            calls.append((src.name, secs, aspect)); out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(b"\x00" * 2000); return ""
        V.pan_zoom = fake_pan
        try:
            r = CC.make(p, m, [0], "ai", {}, notes.append)
        finally:
            V.pan_zoom = orig
        self.assertEqual((calls[0][0], calls[0][2]), ("beat-0.png", "9:16"))   # seconds were re-scaled to the 15 s short minimum
        self.assertEqual(r["made"], 1)
        c = CP.load(p["id"])["story"]["beats"][0]["clip"]
        self.assertEqual(c["how"], "pan-zoom")
        self.assertIn("card busy", c["ai_error"])
        self.assertTrue(any("pan-and-zoom" in n for n in notes))

    def test_ai_blocked_when_no_model_free_still_works(self):
        p = _boarded()
        m = ClipMCP(); m.local_up = False
        with self.assertRaises(CP.ProjError) as cm:
            CC.make(p, m, None, "ai", {}, lambda t: None)
        self.assertEqual(cm.exception.code, "blocked")
        with self.assertRaises(CP.ProjError):
            CC.make(p, m, None, "nope", {}, lambda t: None)


class KairosSlot(unittest.TestCase):
    def test_runs_straight_without_the_broker(self):
        os.environ["HERMES_ROOT"] = "/nonexistent/hermes"
        try:
            notes = []
            with kairos.slot("x", "t", kairos.NEED_FFMPEG, notes.append) as ks:
                self.assertFalse(ks["kairos"])
            self.assertTrue(any("not reachable" in n for n in notes))
        finally:
            os.environ.pop("HERMES_ROOT", None)

    def test_claim_heartbeat_release_with_a_fake_broker(self):
        class FakeBroker:
            def __init__(self): self.ev = []; self.n = 0
            def submit(self, kind, **kw): self.ev.append(("submit", kind, kw["lane"], kw["need"])); return "j1"
            def claim(self, jid): self.n += 1; return {"id": jid} if self.n >= 2 else None
            def status(self): return {"jobs": [{"id": "j1", "why": "needs the GPU heavy slot"}]}
            def heartbeat(self, jid): self.ev.append(("hb", jid)); return True
            def release(self, jid, state="done"): self.ev.append(("release", jid, state)); return True
        fb = FakeBroker()
        orig, kairos._broker = kairos._broker, lambda: fb
        poll, kairos.CLAIM_POLL_S = kairos.CLAIM_POLL_S, 0.01
        try:
            notes = []
            with kairos.slot("charproj-clips", "t", kairos.NEED_LOCAL_VIDEO, notes.append, lane=3) as ks:
                self.assertTrue(ks["kairos"])
            self.assertEqual(fb.ev[0], ("submit", "charproj-clips", 3, kairos.NEED_LOCAL_VIDEO))
            self.assertEqual(fb.ev[-1], ("release", "j1", "done"))
            self.assertTrue(any("heavy slot" in n for n in notes))
            with self.assertRaises(ValueError):
                with kairos.slot("x", "t", {}, None):
                    raise ValueError("boom")
            self.assertEqual(fb.ev[-1], ("release", "j1", "failed"))
        finally:
            kairos._broker, kairos.CLAIM_POLL_S = orig, poll


class Page(unittest.TestCase):
    def test_clips_section(self):
        for part in ("🎞 Shots → clips", "💲 Estimate time + cost", "do: 'clips_estimate'", "do: 'clips', mode: 'ai'", "do: 'clips', mode: 'free'",
                     "do: 'motion'", "🏃 Motion", "Kairos", "📦 Exports"):
            self.assertIn(part, HTML, part)


class Routes(Srv):
    def setUp(self):
        super().setUp()
        self.lab.mcp = ClipMCP()
        os.environ["HERMES_ROOT"] = os.path.join(self.tmp.name, "nowhere")

    def tearDown(self):
        os.environ.pop("HERMES_ROOT", None)
        super().tearDown()

    def test_estimate_rides_once_and_clip_route_guards(self):
        p = _boarded()
        _, d, _ = self.req("/api/charproj", {"op": "story", "do": "clips_estimate", "id": p["id"]})
        self.assertEqual(d["estimate"]["beats"], [0, 1])
        self.assertIn("motions", d)
        _, d2, _ = self.req("/api/charproj?id=" + p["id"])
        self.assertNotIn("estimate", d2)                                         # not saved
        self.assertNotIn("_estimate", CP.load(p["id"]))
        code, _, _ = self.req("/api/charproj/clip?id=" + p["id"] + "&k=0")
        self.assertEqual(code, 404)
        _, d3, _ = self.req("/api/charproj", {"op": "story", "do": "clips", "id": p["id"], "mode": "nope"})
        self.assertIn(d3.get("code"), ("blocked", "bad_args"))



class BatchSlot(unittest.TestCase):
    def test_local_batch_slot_books_no_vram(self):
        self.assertNotIn("vram_gb", kairos.NEED_BATCH_MARK)              # Hermes's CardSlot books the card per clip
        src = (Path(CC.__file__)).read_text(encoding="utf-8")
        self.assertIn("NEED_BATCH_MARK if local", src)



class SharedTimes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_new_project_uses_times_measured_elsewhere(self):
        self.assertEqual(CC.shared_times("local/wan-test"), [])
        CC.add_shared_time("local/wan-test", 600.0)
        CC.add_shared_time("local/wan-test", 700.0)
        self.assertEqual(CC.shared_times("local/wan-test"), [600.0, 700.0])
        os.environ["HERMES_ROOT"] = os.path.join(self.tmp.name, "nowhere")
        try:
            est = CC.estimate(_boarded(), ClipMCP(), [0])
        finally:
            os.environ.pop("HERMES_ROOT", None)
        self.assertTrue(est["ai"]["time_known"])
        self.assertEqual(est["ai"]["per_clip_s"], 650.0)


if __name__ == "__main__":
    unittest.main()

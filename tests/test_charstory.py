"""📖 Story + beats for character projects (M3, 2026-12-08): plan with a fake writer, moods per beat, crew scene, storyboard job."""
from __future__ import annotations

import base64
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from ailab import charproj as CP
from ailab import charstory as CS
from tests.test_charproj import CARDS, FakeMCP
from tests.test_server import Srv

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
HTML = (WEB / "charproj.html").read_text(encoding="utf-8")
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/x8AAwMB/6XeYQAAAABJRU5ErkJggg==")

BIBLE = {"title": "Beach day", "tone": "warm comedy", "when": "late afternoon, golden light", "places": ["a quiet beach"],
         "props": ["a red cooler"], "rules": ["Ashley never gets her hair wet"]}
BEATS = {"outline": "Ashley fights the cooler and loses.",
         "shots": [{"who": ["Ashley"], "where": "the beach", "action": "Ashley drags a red cooler across the sand", "camera": "wide", "when": "golden light",
                    "mood": "playful", "props": ["a red cooler"], "seconds": 4, "line": ""},
                   {"who": ["Ashley"], "where": "the beach", "action": "The cooler lid pops open and ice spills out", "camera": "close-up", "when": "golden light",
                    "mood": "silly", "props": ["a red cooler"], "seconds": 3, "line": "Of course."},
                   {"who": [], "where": "the beach", "action": "Cynthia laughs from a towel", "camera": "medium", "when": "golden light",
                    "mood": "nonsense-mood", "props": [], "seconds": 3, "line": ""}]}


def fake_writer(system, user, max_tokens):
    if "story bible" in system:
        return json.dumps(BIBLE), "venice/test", 0.001
    return json.dumps(BEATS), "venice/test", 0.002


def refusing_writer(system, user, max_tokens):
    return "I can't help with that.", "x/refuser", 0.0


class Plan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        self.p = CP.new("Beach day", [CARDS["c-ash-1"], CARDS["c-cyn-2"]], "mature")
        self.p = CP.set_fields(self.p, {"targets": ["social"], "genre": "comedy", "mood": "playful"})

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_not_ready_without_target_genre_mood(self):
        p = CP.set_fields(self.p, {"targets": []})
        with self.assertRaises(CP.ProjError):
            CS.plan(p, fake_writer)

    def test_plan_bible_then_beats_with_moods(self):
        p = CS.plan(self.p, fake_writer)
        st = p["story"]
        self.assertEqual(st["bible"]["title"], "Beach day")
        self.assertEqual([x["name"] for x in st["bible"]["people"]], ["Ashley", "Cynthia"])   # cast, not the writer's guess
        self.assertEqual(len(st["beats"]), 3)
        self.assertEqual([b["mood"] for b in st["beats"]], ["playful", "silly", "playful"])     # unknown mood → the project's
        self.assertEqual(st["beats"][2]["who"], ["Cynthia"])                                   # a name in the action is in the beat
        self.assertEqual(st["form"], "social")
        self.assertEqual(p["stage"], "story")
        self.assertAlmostEqual(st["usd"], 0.003)
        # a second plan keeps the bible (no replan), re-writes beats
        p2 = CS.plan(CP.load(p["id"]), fake_writer)
        self.assertAlmostEqual(p2["story"]["usd"], 0.005)

    def test_refusal_is_a_soft_error(self):
        with self.assertRaises(CP.ProjError) as cm:
            CS.plan(self.p, refusing_writer)
        self.assertEqual(cm.exception.code, "no_writer")

    def test_beat_edit_marks_board_stale_and_keeps_known_moods(self):
        p = CS.plan(self.p, fake_writer)
        p["story"]["beats"][0]["board"] = {"file": "beat-0.png", "stale": False}
        CP.save(p)
        p = CS.beat_set(p, 0, {"mood": "dark", "action": "Ashley kicks the cooler", "seconds": 99, "who": ["Ashley", "Nobody"]})
        b = p["story"]["beats"][0]
        self.assertEqual((b["mood"], b["action"], b["seconds"], b["who"]), ("dark", "Ashley kicks the cooler", 8, ["Ashley"]))
        self.assertTrue(b["board"]["stale"])
        p = CS.beat_set(p, 1, {"mood": "not-a-mood"})
        self.assertEqual(p["story"]["beats"][1]["mood"], "silly")

    def test_crew_scene_rides_into_the_beat_prompt(self):
        p = CS.plan(self.p, fake_writer)
        qs = CS.crew_questions()
        self.assertFalse({q["id"] for q in qs["questions"]} & {"subject", "action"})
        self.assertTrue(any(c["id"] == "dp" for c in qs["crew"]))
        p = CS.crew_set(p, [["setting", "a quiet beach"], ["lens", "85mm"], ["subject", "ignored"], ["bogus", "x"], ["time", ""]])
        self.assertEqual([x[0] for x in p["story"]["scene"]], ["setting", "lens"])
        words = CS.beat_prompt(p, p["story"]["beats"][0], {})
        for part in ("Ashley drags a red cooler", "Ashley (tall, red hair; Ashley (v2)", "Mood: playful", "Props: exactly one red cooler", "Camera: wide"):
            self.assertIn(part, words)
        self.assertIn("beach", words.lower())
        self.assertLessEqual(len(words), 1500)

    def test_board_plan_follows_rating_and_target(self):
        p = CS.plan(self.p, fake_writer)
        bp = CS.board_plan(p)
        self.assertEqual((bp["mode"], bp["shape"], bp["beats"]), ("private", "9:16", [0, 1, 2]))
        self.assertTrue(bp["models"])
        p = CP.set_fields(p, {"rating": "all", "targets": ["youtube"]})
        p = CS.plan(p, fake_writer)
        self.assertEqual((CS.board_plan(p)["mode"], CS.board_plan(p)["shape"]), ("open", "16:9"))


class BoardMCP(FakeMCP):
    def call(self, tool, args=None):
        if tool == "cast_layers":
            return {"layers": {}}
        if tool == "image_make":
            self.calls.append((tool, args))
            return {"key": "k1"}
        if tool == "job_wait":
            return {"finished": True, "state": "done", "result": {"b64": base64.b64encode(PNG).decode(), "media_type": "image/png",
                                                                  "model": args and "local/test" or "", "usd": 0}}
        return super().call(tool, args)


class Board(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        p = CP.new("Beach day", [CARDS["c-ash-1"]], "adult")
        p = CP.set_fields(p, {"targets": ["desk"], "genre": "comedy", "mood": "playful"})
        self.p = CS.plan(p, fake_writer)

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_board_writes_pictures_beside_the_project_and_never_leaves_private(self):
        mcp = BoardMCP()
        notes = []
        r = CS.board(self.p, mcp, None, {}, notes.append)
        self.assertEqual((r["made"], r["asked"]), (3, 3))
        makes = [a for t, a in mcp.calls if t == "image_make"]
        self.assertEqual(len(makes), 3)
        self.assertTrue(all(a["model"].startswith("local/") for a in makes))          # 🔞 adult → private → local only
        self.assertTrue(all(a.get("aspect_ratio") == "1:1" for a in makes))            # desk buddy frame
        p = CP.load(self.p["id"])
        self.assertTrue((CS.board_dir(p["id"]) / "beat-0.png").exists())
        self.assertEqual(CS.pic(p["id"], 0)[1], "image/png")
        self.assertEqual(p["stage"], "storyboard")
        self.assertEqual(CS.board_plan(p)["beats"], [])
        v = CS.view(p)
        self.assertIn("/api/charproj/pic?id=", v["story"]["beats"][0]["board"]["url"])
        with self.assertRaises(CP.ProjError):
            CS.board(p, mcp, None, {}, notes.append)                                     # nothing left to make

    def test_job_runs_in_the_background_and_blocks_a_second_one(self):
        mcp = BoardMCP()
        j = CS.start(self.p["id"], "board", lambda note: CS.board(CP.load(self.p["id"]), mcp, [1], {}, note))
        self.assertEqual(j["state"], "running")
        for _ in range(100):
            if CS.job(self.p["id"])["state"] != "running":
                break
            time.sleep(0.05)
        self.assertEqual(CS.job(self.p["id"])["state"], "done")
        self.assertEqual(CS.job(self.p["id"])["result"]["made"], 1)
        self.assertEqual(CS.board_plan(CP.load(self.p["id"]))["beats"], [0, 2])


class Page(unittest.TestCase):
    def test_story_and_crew_sections(self):
        for part in ("📖 Story + beats", "🎬 Crew interview", "✍️ Plan the story", "🔁 Re-plan", "storyboard picture", "Mood of this beat",
                     "b.board.url", "do: 'crew'", "do: 'beat'", "do: 'board'", "Tap again"):
            self.assertIn(part, HTML, part)


class Routes(Srv):
    def setUp(self):
        super().setUp()
        self.lab.mcp = BoardMCP()

    def test_story_ops_and_pic_route(self):
        _, d, _ = self.req("/api/charproj", {"op": "new", "title": "Beach", "ids": ["c-ash-1"], "rating": "adult"})
        pid = d["id"]
        self.assertIn("crew", d)
        self.assertEqual(d["story"]["beats"], [])
        _, d, _ = self.req("/api/charproj", {"op": "story", "do": "plan", "id": pid})
        self.assertEqual((d["ok"], d["code"]), (False, "not_ready"))      # the plan job is not even started without a target
        _, d, _ = self.req("/api/charproj", {"op": "story", "do": "crew", "id": pid, "scene": [["lens", "85mm"]]})
        self.assertEqual(d["story"]["scene"], [["lens", "85mm"]])
        code, body, _ = self.req("/api/charproj/pic?id=" + pid + "&k=0")
        self.assertEqual(code, 404)
        code, body, _ = self.req("/api/charproj/pic?id=../etc&k=0")
        self.assertEqual(code, 404)



class OnePlace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_desk_beats_share_place_and_camera(self):
        p = CP.new("Loop", [CARDS["c-ash-1"]], "adult")
        p = CP.set_fields(p, {"targets": ["desk"], "genre": "slice of life", "mood": "calm"})
        p = CS.plan(p, fake_writer)
        bs = p["story"]["beats"]
        self.assertEqual(len({b.get("where") for b in bs}), 1)
        self.assertTrue(all(b["camera"] == CS.ONE_PLACE_CAMERA for b in bs))
        self.assertTrue(all(b["where"] == CS.ONE_PLACE_WHERE for b in bs))
        self.assertIn("ONE place", CS.FORM["desk"][0])
        self.assertIn("NOT a person at a desk", CS.FORM["desk"][0])
        self.assertTrue(all(b["seconds"] == CS.ONE_PLACE_SECONDS for b in bs))
        self.assertIn("same pose the first beat starts", CS.FORM["desk"][0])
        self.assertIn("never a single word", CS.BEATS_SYS)


    def test_one_person_words_clean_skin_and_add_ons(self):
        p = CP.new("Loop", [CARDS["c-ash-1"]], "adult")
        p = CP.set_fields(p, {"targets": ["desk"], "genre": "slice of life", "mood": "calm"})
        p = CS.plan(p, fake_writer)
        s = p["story"]["beats"][0]
        s["who"] = [p["cast"][0]["name"]]
        w = CS.beat_prompt(p, s)
        self.assertIn("Exactly one person in the picture", w)
        self.assertIn(CS.EMPTY_BG, w)
        s2 = dict(s, props=["frisbee"])
        self.assertIn("exactly one frisbee", CS.beat_prompt(p, s2))
        self.assertIn("no tan lines", w)
        self.assertTrue(w.startswith(CS.NUDE_FIRST))
        self.assertEqual(s["props"], [])
        self.assertTrue(CS.bare_beat(p, s))
        p = CP.look_set(p, p["cast"][0]["id"], {"add_ons": {"tattoos": ["rose @ left shoulder"]}})
        self.assertFalse(CS.bare_beat(p, s))
        self.assertNotIn("no tan lines", CS.beat_prompt(p, s))
        p = CP.set_fields(p, {"rating": "all"})
        p = CP.look_set(p, p["cast"][0]["id"], {"add_ons": {"tattoos": []}})
        self.assertNotIn("nude", CS.beat_prompt(p, s))                         # 🟢 never says nude

    def test_board_retries_once_when_the_card_is_full(self):
        from ailab import makers_chat as MK
        p = CP.new("Loop", [CARDS["c-ash-1"]], "adult")
        p = CP.set_fields(p, {"targets": ["desk"], "genre": "slice of life", "mood": "calm"})
        p = CS.plan(p, fake_writer)
        calls = []

        def fake(*a, **kw):
            calls.append(kw)
            if len(calls) == 1:
                raise MK.MakerError("Picture failed: ComfyUI failed: CLIPTextEncode #4: RuntimeError VRAM grow failed", "🖼")
            return {"b64": base64.b64encode(b"\x89PNG fake").decode(), "media_type": "image/png", "model": "local/x", "usd": 0}
        old_mp, old_ref, old_wait, old_free = MK.make_picture, MK._ref, CS.OOM_WAIT_S, CS.comfy_free
        freed = []
        MK.make_picture, MK._ref, CS.OOM_WAIT_S, CS.comfy_free = fake, (lambda m, c: ""), 0, (lambda: freed.append(1) or True)
        try:
            out = CS.board(p, FakeMCP(), [0], {}, lambda t: None)
        finally:
            MK.make_picture, MK._ref, CS.OOM_WAIT_S, CS.comfy_free = old_mp, old_ref, old_wait, old_free
        self.assertEqual(out["made"], 1)
        self.assertEqual(len(calls), 2)
        self.assertEqual(freed, [1])
        self.assertIn("extra people", calls[0]["negative"])



class Lines(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_desk_and_game_ask_for_a_line_every_beat(self):
        self.assertIn("EVERY beat has a line", CS.FORM["desk"][0])
        self.assertIn("EVERY beat has a line", CS.FORM["game"][0])

    def test_editing_only_the_line_keeps_the_picture(self):
        p = CP.new("Loop", [CARDS["c-ash-1"]], "adult")
        p = CP.set_fields(p, {"targets": ["desk"], "genre": "slice of life", "mood": "calm"})
        p = CS.plan(p, fake_writer)
        p["story"]["beats"][0]["board"] = {"file": "beat-0.png", "at": 1, "stale": False}
        p = CS.beat_set(CP.save(p), 0, {"line": "Hi there, back to work?"})
        b = p["story"]["beats"][0]
        self.assertEqual(b["line"], "Hi there, back to work?")
        self.assertFalse(b["board"]["stale"])
        p = CS.beat_set(p, 0, {"action": "she waves with her right hand"})
        self.assertTrue(p["story"]["beats"][0]["board"]["stale"])


if __name__ == "__main__":
    unittest.main()


class BoardRoute(unittest.TestCase):
    """🔞 2026-12-11 (Scott): storyboards pick 🧍 Klein (default) or 🎭 face + body per project."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        p = CP.new("Route day", [CARDS["c-ash-1"]], "adult")
        self.p = CS.plan(CP.set_fields(p, {"targets": ["desk"], "genre": "comedy", "mood": "playful"}), fake_writer)

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_default_klein_then_face_body(self):
        bp = CS.board_plan(self.p)
        self.assertEqual((bp["route"], bp["models"][0]), ("klein", "flux2-klein-4b"))
        p = CP.set_fields(self.p, {"pic_route": "facebody"})
        bp = CS.board_plan(p)
        self.assertEqual((bp["route"], bp["models"][0]), ("facebody", "qwen-edit-uncensored"))
        self.assertTrue(bp["unknown_price"])
        self.assertEqual(CP.set_fields(p, {"pic_route": "nope"})["pic_route"], "facebody")

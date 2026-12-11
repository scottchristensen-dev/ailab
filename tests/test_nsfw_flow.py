"""🔞 NSFW flow N2/N3 (2026-12-11): python3 -m pytest tests/test_nsfw_flow.py -q"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from ailab import makers_chat as MK
from ailab import nsfw as NS
from tests.test_makers_chat import FakeHermes


class NsfwFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ["HERMES_DATA"] = self.tmp
        os.environ["AILAB_HOME"] = self.tmp
        self.h = FakeHermes(Path(self.tmp))

    def go(self, tool, args, privacy="open", adult=True):
        return MK.run(self.h, {"tool": tool, "args": args}, privacy, "ch-1", sync=True, adult=adult)

    def test_settings_default_clamp_and_save(self):
        self.assertEqual(NS.settings(), {"candidates": 4, "upscale": 2, "smooth": True, "char_route": "facebody"})
        self.assertEqual(NS.save({"candidates": 99, "smooth": "off"})["candidates"], 8)
        self.assertFalse(NS.settings()["smooth"])
        self.assertNotIn("RIFE", NS.plan()["line"])

    def test_adult_is_never_open_and_pictures_go_to_lustify(self):
        j = self.go("picture_make", {"prompt": "two women on a beach at dusk"})
        self.assertEqual(j["state"], "done", j)
        self.assertEqual(j["privacy"], "private")
        self.assertEqual(self.h.models(), ["local/lustify-sdxl"] * 4, "4 candidates, all on LUSTIFY, none in the cloud")
        self.assertEqual(len(j["result"]["candidates"]), 4)
        self.assertTrue(j["result"]["finish"])

    def test_character_private_goes_to_venice_qwen_edit_with_face_and_body(self):
        """🎭 2026-12-11 (mage.space): face picture + body picture into an uncensored multi-reference editor."""
        body = Path(self.tmp) / "body-front.png"
        body.write_bytes((Path(self.tmp) / "anchor.png").read_bytes())
        self.h.layers["c-mara-1a2b3c"]["body"].append({"abs": str(body), "tags": ["view-front"]})
        j = self.go("picture_make", {"prompt": "on a bed", "ids": ["c-mara-1a2b3c"], "n": 2})
        self.assertEqual(j["state"], "done", j)
        self.assertEqual(self.h.models(), ["venice/qwen-edit-uncensored"] * 2)
        a = [a for t, a in self.h.calls if t == "image_make"][0]
        self.assertEqual(a["reference_images"], [self.h.cards["c-mara-1a2b3c"]["anchor_path"], str(body)])
        self.assertIn("picture 1", a["prompt"])

    def test_character_local_goes_to_lustify_then_face_at_finish(self):
        j = self.go("picture_make", {"prompt": "on a bed", "ids": ["c-mara-1a2b3c"], "n": 1}, privacy="local")
        self.assertEqual(self.h.models(), ["local/lustify-sdxl"], j)
        self.assertNotIn("venice", " ".join(self.h.models()))

    def test_finish_with_a_character_swaps_its_own_face(self):
        src = Path(self.tmp) / "pick2.png"
        src.write_bytes((Path(self.tmp) / "anchor.png").read_bytes())
        j = self.go("picture_finish", {"path": str(src), "prompt": "p", "id": "c-mara-1a2b3c"})
        self.assertEqual(j["state"], "done", j)
        a = [a for t, a in self.h.calls if t == "image_make"][0]
        self.assertEqual(a["finish_face_ref"], self.h.cards["c-mara-1a2b3c"]["anchor_path"])

    def test_off_is_unchanged(self):
        j = self.go("picture_make", {"prompt": "a fox in snow"}, privacy="local", adult=False)
        self.assertEqual(j["state"], "done", j)
        self.assertEqual(self.h.models(), ["local/flux2-klein-4b"])
        self.assertNotIn("candidates", j["result"])

    def test_clip_prefers_unlocked_14b_and_smooths(self):
        self.h.vrows[0]["locked"] = False
        j = self.go("clip_make", {"prompt": "they walk into the waves"})
        self.assertEqual(j["state"], "done", j)
        a = [a for t, a in self.h.calls if t == "video_make"][0]
        self.assertEqual(a["model"], "local/wan22-14b-rapid-q4")
        self.assertTrue(a["smooth"])

    def test_clip_skips_a_locked_14b(self):
        j = self.go("clip_make", {"prompt": "they walk"})
        a = [a for t, a in self.h.calls if t == "video_make"][0]
        self.assertEqual(a["model"], "local/wan22-5b", j)

    def test_finish_runs_face_and_upscale_on_lustify(self):
        src = Path(self.tmp) / "pick.png"
        src.write_bytes((Path(self.tmp) / "anchor.png").read_bytes())
        j = self.go("picture_finish", {"path": str(src), "prompt": "p"})
        self.assertEqual(j["state"], "done", j)
        a = [a for t, a in self.h.calls if t == "image_make"][0]
        self.assertEqual((a["finish_image"], a["finish_face"], a["finish_upscale"], a["model"]),
                         (str(src), True, 2, "local/lustify-sdxl"))

    def test_klein_route_and_redo_the_other_way(self):
        """🧍 2026-12-11 (Scott: option face+body vs Klein): the pick is a setting, a per-run arg, and a ↻ redo."""
        j = self.go("picture_make", {"prompt": "on a bed", "ids": ["c-mara-1a2b3c"], "n": 1, "route": "klein"})
        self.assertEqual(self.h.models(), ["local/flux2-klein-4b"], j)
        r = j["result"]
        self.assertEqual((r["route"], r["redo"]["args"]["route"]), ("klein", "facebody"))
        NS.save({"char_route": "klein"})
        self.assertEqual(NS.settings()["char_route"], "klein")
        self.assertEqual(NS.route(""), "klein")
        self.assertEqual(NS.route("facebody"), "facebody")

    def test_lab_unlock_frees_the_14b_hermes_keeps_locked(self):
        """2026-12-11 bug: Hermes marks 14B locked in code forever — the Lab's 🔓 Unlock is the real switch."""
        from ailab import video as V
        self.assertEqual(MK.local_video(self.h, adult=True), "local/wan22-5b")
        V.set_path({"id": "local_14b", "unlock": True})
        self.assertEqual(MK.local_video(self.h, adult=True), "local/wan22-14b-rapid-q4")

    def test_video_pick(self):
        rows = [{"id": "local/wan22-5b", "installed": True, "up": True}, {"id": "local/wan22-14b-rapid-q4", "installed": True, "up": True}]
        self.assertEqual(NS.video_pick(rows), "local/wan22-14b-rapid-q4")
        self.assertEqual(NS.video_pick([]), "")


if __name__ == "__main__":
    unittest.main()

"""🎭 Nude 4-view M1 (2026-12-07): editable character model lists + routing, all stubbed ($0)."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ailab import character_models as CM
from ailab import makers_chat as MK
from ailab import media_router as MR
from ailab import picture
from tests.test_makers_chat import FakeHermes


class CharacterModels(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self._env = {k: os.environ.get(k) for k in ("HERMES_DATA", "AILAB_HOME")}
        os.environ["HERMES_DATA"] = self.tmp
        os.environ["AILAB_HOME"] = self.tmp
        self.h = FakeHermes(Path(self.tmp))

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def put(self, d):
        p = CM.path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d) if not isinstance(d, str) else d, encoding="utf-8")

    def go(self, tool, args, privacy="open"):
        return MK.run(self.h, {"tool": tool, "args": args}, privacy, "ch-1", sync=True)

    # ---- the file
    def test_defaults_and_ensure_never_overwrites(self):
        self.assertEqual(CM.models("front"), ["venice/lustify-v8", "venice/chroma"])
        self.assertEqual(CM.models("angles"), ["venice/qwen-edit-uncensored"])
        p = CM.ensure()
        self.assertEqual(json.loads(p.read_text()), CM.DEFAULTS)
        self.put({"front": ["venice/chroma"]})
        CM.ensure()
        self.assertEqual(CM.models("front"), ["venice/chroma"])

    def test_order_is_respected(self):
        self.put({"front": ["venice/chroma", "venice/lustify-v8"], "angles": ["venice/b-edit", "venice/a-edit"]})
        self.assertEqual(MK.models_for("open", False, nude=True), ["venice/chroma", "venice/lustify-v8", MK.REF_LOCAL])
        self.assertEqual(MK.models_for("open", True, nude=True), ["venice/b-edit", "venice/a-edit", MK.REF_LOCAL])

    def test_bad_entry_logged_and_skipped(self):
        self.put({"front": ["local/juggernaut-xl-v9", 7, "", "venice/chroma", "openrouter/x"]})
        bad = []
        with self.assertLogs("ailab.character_models", "WARNING") as lg:
            self.assertEqual(CM.models("front", bad), ["venice/chroma"])
        self.assertEqual(len(bad), 4)
        self.assertEqual(len(lg.records), 4)
        j = self.go("character_make", {"name": "Tess", "age": 31, "brief": "short curly hair", "views": False})
        self.assertEqual(j["state"], "done")
        self.assertEqual(self.h.models()[0], "venice/chroma")
        self.assertTrue(any("skipped bad entry" in s["t"] for s in j["steps"]))

    def test_broken_file_or_empty_list_uses_defaults(self):
        self.put("{not json")
        with self.assertLogs("ailab.character_models", "WARNING"):
            self.assertEqual(CM.models("front"), CM.DEFAULTS["front"])
        self.put({"front": []})
        with self.assertLogs("ailab.character_models", "WARNING"):
            self.assertEqual(CM.models("front"), CM.DEFAULTS["front"])

    def test_missing_model_falls_to_next(self):
        self.put({"front": ["venice/gone-model", "venice/chroma"]})
        real = self.h.call

        def call(tool, args=None):
            if tool == "image_make" and args["model"] == "venice/gone-model":
                self.h.calls.append((tool, args))
                raise MK.HermesRefused("bad_model", "no such model")
            return real(tool, args)
        self.h.call = call
        j = self.go("character_make", {"name": "Tess", "age": 31, "brief": "x", "views": False})
        self.assertEqual((j["state"], j["result"]["model"]), ("done", "venice/chroma"))
        self.assertEqual(self.h.models()[:2], ["venice/gone-model", "venice/chroma"])
        self.assertTrue(any("gone-model" in s["t"] and "next model" in s["t"] for s in j["steps"]))

    def test_changed_file_picked_up_next_call(self):
        self.put({"front": ["venice/lustify-v8"]})
        self.go("character_make", {"name": "Ann", "age": 30, "brief": "x", "views": False})
        self.put({"front": ["venice/chroma"]})
        self.go("character_make", {"name": "Bea", "age": 30, "brief": "x", "views": False})
        self.assertEqual(self.h.models(), ["venice/lustify-v8", "venice/chroma"])
        self.assertEqual(picture.venice_art(), "venice/chroma")

    # ---- routing
    def test_open_nude_goes_to_venice_first_even_when_local_first(self):
        with mock.patch.object(MK.picture_route, "first", return_value="local"):
            j = self.go("character_make", {"name": "Tess", "age": 31, "brief": "x"})
        self.assertEqual(j["state"], "done")
        ms = self.h.models()
        self.assertEqual(ms[0], "venice/lustify-v8")                       # front
        self.assertTrue(all(m == "venice/qwen-edit-uncensored" for m in ms[1:]) and len(ms) == 4)   # M2: front + right, back, left on angles
        refs = [a.get("reference_images") for t, a in self.h.calls if t == "image_make"][1:]
        self.assertTrue(all(refs))

    def test_private_and_local_never_leave_local(self):
        self.put({"front": ["venice/chroma"], "angles": ["venice/x-edit"]})
        for mode in ("private", "local"):
            self.assertEqual(MK.models_for(mode, False, nude=True), [MK.REF_LOCAL])
            self.assertEqual(MK.models_for(mode, True, nude=True), [MK.REF_LOCAL])
            self.h.calls.clear()
            j = self.go("character_make", {"name": "Pia", "age": 40, "brief": "x"}, privacy=mode)
            self.assertEqual(j["state"], "done")
            self.assertTrue(self.h.models() and all(m.startswith("local/") for m in self.h.models()))

    def test_kids_never_reaches_venice(self):
        self.put({"front": ["venice/lustify-v8", "venice/chroma"], "angles": ["venice/qwen-edit-uncensored"]})
        rows = [{"id": m, "uncensored": True, "fits": True} for m in CM.models("front") + CM.models("angles")]
        for r in rows:
            ok, why = MR.allowed(MR.row(r, "image"), "kids/drawings")
            self.assertFalse(ok)
            self.assertIn("Kids", why)
        p = MR.plan("image", rows, folder="kids")
        self.assertFalse(p.get("pick"))
        self.assertTrue(all(not str(a.get("id") if isinstance(a, dict) else a).startswith("venice/")
                            for a in p.get("alternates") or []))

    def test_non_nude_routes_unchanged(self):
        with mock.patch.object(MK.picture_route, "first", return_value="local"):
            self.assertEqual(MK.models_for("open", True), [MK.REF_LOCAL, MK.REF_CLOUD])
            self.assertEqual(MK.models_for("open", False), [MK.REF_LOCAL, "venice/lustify-v8"])


if __name__ == "__main__":
    unittest.main()


class ClinicalBodyViews(unittest.TestCase):
    def test_standalone_body_views_skip_the_nude_list(self):
        src = (Path(__file__).resolve().parents[1] / "ailab" / "makers_chat.py").read_text()
        self.assertIn('nude_models(j, mode, refs=True) if a.get("nude") else models_for(mode, refs=True)', src)
        self.assertNotIn('_body_views(mcp, j, {"id": made["id"]', src)     # M2: character_make makes its own nude views

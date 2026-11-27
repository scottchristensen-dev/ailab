"""✏️ Edit a picture (mage lessons M2, 2026-11-27): norm, mask save, batch carries the edit, the run sends edit_image /
edit_mask / edit_strength to local SDXL only, words only (no writer, no references), never a paid fallback."""
from __future__ import annotations

import base64
from pathlib import Path

from ailab import agent, batch, config, edits, picture_route
from tests.test_agent import Base
from tests.test_refs import Brain, RefMCP, png

HTML = (Path(__file__).resolve().parent.parent / "ailab" / "web" / "index.html").read_text()


class Edits(Base):
    def setUp(self):
        super().setUp()
        orig = (picture_route.ready, picture_route.plan)
        self.ready = {"local/flux2-klein-4b", "local/juggernaut-xl-v9"}
        picture_route.ready = lambda run: self.ready
        picture_route.plan = lambda run, look, style, vm, forced: {"kind": "plain", "first": "local",
                                                                   "models": ["local/flux2-klein-4b", "venice/lustify-v8"]}
        self.addCleanup(lambda: (setattr(picture_route, "ready", orig[0]), setattr(picture_route, "plan", orig[1])))

    def run_(self, mcp, req, task="a red silk dress"):
        b = Brain(["should never be used"] * 10)
        b.mcp = mcp
        return agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m", task, ctypes=["image"],
                         batch=batch.norm(req, ["image"]))

    def pic(self, r, rel="pictures/a.png"):
        (r.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (r.root / rel).write_bytes(png())
        return rel

    def imgs(self, m):
        return [a for c, a in zip(m.calls, m.args) if c == "image_make"]

    def test_norm(self):
        self.assertIsNone(edits.norm({"src": ""}))
        self.assertIsNone(edits.norm({"src": "../x.png"}))
        self.assertEqual(edits.norm({"src": "/pictures/a.png", "strength": 5})["strength"], 1.0)
        self.assertIsNone(edits.norm({"src": "a.png", "strength": "x"})["strength"])
        e = batch.norm({"n": 1, "edit": {"src": "pictures/a.png", "mask": ".shelf/masks/m.png", "strength": 0.9}}, ["image"])
        self.assertEqual((e["kind"], e["n"], e["edit"]["mask"]), ("picture", 1, ".shelf/masks/m.png"))
        self.assertIsNone(batch.norm({"n": 1, "edit": {"src": "a.png"}}, ["doc"]))

    def test_save_mask(self):
        root = Path(self.tmp.name) / "p"
        ok = edits.save_mask(root, "data:image/png;base64," + base64.b64encode(png()).decode())
        self.assertTrue(ok["ok"] and (root / ok["path"]).is_file() and ok["path"].startswith(".shelf/masks/mask-"))
        self.assertFalse(edits.save_mask(root, "data:image/png;base64," + base64.b64encode(b"nope").decode())["ok"])
        self.assertFalse(edits.save_mask(root, "data:image/jpeg;base64,AAAA")["ok"])

    def test_paint_edit_sends_mask_to_local_sdxl_words_only(self):
        m = RefMCP()
        r = self.run_(m, {"n": 1, "edit": {"src": "pictures/a.png", "mask": ".shelf/masks/m.png", "strength": 0.9}})
        self.pic(r)
        self.pic(r, ".shelf/masks/m.png")
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        (a,) = self.imgs(m)
        self.assertEqual(a["model"], "local/juggernaut-xl-v9")
        self.assertTrue(a["edit_image"].endswith("pictures/a.png") and a["edit_mask"].endswith("m.png"))
        self.assertEqual((a["edit_strength"], a["speed"]), (0.9, "full"))
        self.assertNotIn("reference_images", a)
        self.assertTrue(a["prompt"].startswith("a red silk dress"))
        self.assertTrue(any(s.get("action") == "edit" and "painted part" in s["why"] for s in r.steps))

    def test_refine_without_mask(self):
        m = RefMCP()
        r = self.run_(m, {"n": 1, "edit": {"src": "pictures/a.png", "strength": 0.3}}, task="golden hour light")
        self.pic(r)
        r.loop()
        (a,) = self.imgs(m)
        self.assertNotIn("edit_mask", a)
        self.assertEqual(a["edit_strength"], 0.3)

    def test_no_local_sdxl_spends_nothing(self):
        self.ready = {"local/flux2-klein-4b"}
        m = RefMCP()
        r = self.run_(m, {"n": 1, "edit": {"src": "pictures/a.png"}})
        self.pic(r)
        r.loop()
        self.assertEqual(self.imgs(m), [])
        self.assertIn("local picture service", r.why)

    def test_missing_picture_or_mask(self):
        m = RefMCP()
        r = self.run_(m, {"n": 1, "edit": {"src": "pictures/gone.png"}})
        r.loop()
        self.assertEqual(self.imgs(m), [])
        self.assertIn("isn't in this project", r.why)
        r = self.run_(m, {"n": 1, "edit": {"src": "pictures/a.png", "mask": ".shelf/masks/none.png"}})
        self.pic(r)
        r.loop()
        self.assertIn("mask is missing", r.why)

    def test_ui_has_edit_button_and_dialog(self):
        self.assertIn("function editDialog(", HTML)
        self.assertIn("/api/picture/mask", HTML)
        self.assertGreaterEqual(HTML.count("editBtn("), 4)


def _comfy_png(ckpt: str) -> bytes:
    """A PNG with a ComfyUI 'prompt' text chunk naming a checkpoint (what gandalf's pictures carry)."""
    import struct
    import zlib
    raw = png()
    text = b"prompt\x00" + ('{"1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "%s"}}}' % ckpt).encode()
    chunk = struct.pack(">I", len(text)) + b"tEXt" + text + struct.pack(">I", zlib.crc32(b"tEXt" + text) & 0xFFFFFFFF)
    return raw[:33] + chunk + raw[33:]


class MadeWith(Edits):
    def test_made_with_reads_the_checkpoint(self):
        import tempfile
        d = Path(tempfile.mkdtemp())
        f = d / "_mw.png"
        for ck, mid in (("Illustrious-XL-v0.1.safetensors", "local/illustrious-xl-v0.1"),
                        ("ponyDiffusionV6XL_v6.safetensors", "local/pony-v6-xl"),
                        ("Juggernaut-XL_v9_RunDiffusionPhoto_v2.safetensors", "local/juggernaut-xl-v9")):
            f.write_bytes(_comfy_png(ck))
            self.assertEqual(edits.made_with(str(f)), mid)
        f.write_bytes(png())
        self.assertEqual(edits.made_with(str(f)), "")
        self.assertEqual(edits.made_with(str(d / "missing.png")), "")
        f.unlink()

    def test_anime_picture_is_edited_on_its_own_model(self):
        self.ready = {"local/flux2-klein-4b", "local/juggernaut-xl-v9", "local/illustrious-xl-v0.1"}
        m = RefMCP()
        r = self.run_(m, {"n": 1, "edit": {"src": "pictures/a.png", "mask": ".shelf/masks/m.png", "strength": 1.0}}, task="a green hoodie")
        (r.root / "pictures").mkdir(parents=True, exist_ok=True)
        (r.root / "pictures/a.png").write_bytes(_comfy_png("Illustrious-XL-v0.1.safetensors"))
        self.pic(r, ".shelf/masks/m.png")
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        (a,) = self.imgs(m)
        self.assertEqual(a["model"], "local/illustrious-xl-v0.1")

    def test_own_model_not_running_falls_back(self):
        m = RefMCP()
        r = self.run_(m, {"n": 1, "edit": {"src": "pictures/a.png", "strength": 0.4}}, task="x")
        (r.root / "pictures").mkdir(parents=True, exist_ok=True)
        (r.root / "pictures/a.png").write_bytes(_comfy_png("ponyDiffusionV6XL_v6.safetensors"))
        r.loop()
        (a,) = self.imgs(m)
        self.assertEqual(a["model"], "local/juggernaut-xl-v9")


class Enhance(Edits):
    def test_norm_finish(self):
        e = edits.norm({"src": "pictures/a.png", "mask": "x.png", "strength": 0.9, "finish": {"face": False, "upscale": 4}})
        self.assertEqual((e["mask"], e["strength"], e["finish"]), ("", None, {"face": False, "upscale": 4}))
        self.assertEqual(edits.norm({"src": "a.png", "finish": {"upscale": 9}})["finish"]["upscale"], 2)
        self.assertIsNone(edits.norm({"src": "a.png", "finish": {"face": False, "upscale": 1}}))

    def test_enhance_run_sends_finish_on_its_own_model(self):
        self.ready = {"local/flux2-klein-4b", "local/juggernaut-xl-v9", "local/illustrious-xl-v0.1"}
        m = RefMCP()
        r = self.run_(m, {"n": 1, "edit": {"src": "pictures/a.png", "finish": {"face": True, "upscale": 2}}},
                      task="anime girl (enhanced)")
        (r.root / "pictures").mkdir(parents=True, exist_ok=True)
        (r.root / "pictures/a.png").write_bytes(_comfy_png("Illustrious-XL-v0.1.safetensors"))
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        (a,) = self.imgs(m)
        self.assertEqual(a["model"], "local/illustrious-xl-v0.1")
        self.assertTrue(a["finish_image"].endswith("pictures/a.png") and a["finish_face"] is True and a["finish_upscale"] == 2)
        self.assertNotIn("edit_image", a)
        self.assertNotIn("reference_images", a)
        self.assertTrue(any(s.get("action") == "edit" and s["why"].startswith("✨ Enhance: 🙂 faces + ⬆ 2× detailed") for s in r.steps))

    def test_page_has_enhance(self):
        self.assertIn("function enhanceDialog(pid, rel)", HTML)
        self.assertEqual(HTML.count("? enhanceBtn(") + HTML.count("enhanceBtn(p.id, f.path)"), 3)   # next to every ✏️ Edit
        self.assertIn("finish: { face: face.checked, upscale: up }", HTML)


class EnhanceEyes(Edits):
    def test_enhance_batch_skips_eyes(self):
        from ailab import eyes
        called = []
        orig = (eyes.on, eyes.check)
        eyes.on, eyes.check = (lambda run: True), (lambda *a, **k: called.append(1) or {})
        self.addCleanup(lambda: (setattr(eyes, "on", orig[0]), setattr(eyes, "check", orig[1])))
        r = type("R", (), {})()
        r.batch = {"items": [{"kind": "picture"}], "edit": {"src": "a.png", "finish": {"face": False, "upscale": 4}}}
        batch.look_at(r)
        self.assertEqual(called, [])

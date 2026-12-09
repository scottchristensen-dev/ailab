"""🧬 Character LoRA (M6, 2026-12-08): picture set → approve (preview) → train (confirm) → status → A/B → use in the project."""
from __future__ import annotations

import base64
import io
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from ailab import charlora as CL
from ailab import charproj as CP
from ailab import makers_chat as MK
from tests.test_charproj import CARDS

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
HTML = (WEB / "charproj.html").read_text(encoding="utf-8")


def png() -> bytes:
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (1400, 1800), (120, 90, 80)).save(b, "PNG")
    return b.getvalue()


class LoraMCP:
    def __init__(self, body):
        self.calls, self.body, self.train_state = [], body, "running"

    def call(self, tool, args=None):
        a = args or {}
        self.calls.append((tool, a))
        if tool == "cast_get":
            return dict(CARDS[a["id"]])
        if tool == "cast_layers":
            return {"layers": {"body": self.body}}
        if tool == "lora_train" and a.get("job"):
            st = {"key": a["job"], "state": self.train_state, "detail": {"steps": [{"t": "🧬 training 1200 steps"}], "usd": 0.21}}
            if self.train_state == "done":
                st["result"] = {"name": "char-cynthia-v1.safetensors"}
            return st
        if tool == "lora_train" and a.get("confirm"):
            return {"ok": True, "key": "lor:train-abcdef012345", "state": "running", "file": "char-cynthia-v1.safetensors"}
        if tool == "lora_train":
            return {"ok": True, "state": "preview", "file": "char-cynthia-v1.safetensors",
                    "plan": {"ok": True, "gpu": "RTX 3090 (24 GB)", "usd_hr": 0.163, "est_usd_max": 0.43, "steps": 1200, "max_min": 160}}
        raise AssertionError(tool)


class Lora(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        d = Path(self.tmp.name)
        body = []
        for i, tag in enumerate(["view-front", "view-side", "view-back", "view-side-left"]):
            f = d / f"v{i}.png"
            f.write_bytes(png())
            body.append({"abs": str(f), "tags": [tag]})
        self.mcp = LoraMCP(body)
        self.p = CP.new("Cynthia desk", [CARDS["c-cyn-2"]], "adult")
        self.made = 0
        self._orig = MK.make_picture

        def fake_make(mcp, j, prompt, models, refs, name, shape="", bare=False, negative="", loras=None):
            self.made += 1
            self.last = {"prompt": prompt, "models": models, "loras": loras, "bare": bare}
            return {"b64": base64.b64encode(png()).decode(), "model": models[0], "usd": 0}
        MK.make_picture = fake_make

    def tearDown(self):
        MK.make_picture = self._orig
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_trigger_is_a_safe_made_up_word(self):
        self.assertEqual(CL.trigger_for("Cynthia"), "cynthiachr")
        self.assertRegex(CL.trigger_for("Zoë-Ann 2"), r"^[a-z][a-z0-9]{3,30}$")

    def test_full_flow(self):
        st = CL.build(self.p, "c-cyn-2", self.mcp, lambda t: None)
        self.assertEqual(st["state"], "ready")
        self.assertEqual(len(st["pics"]), CL.TARGET)
        self.assertEqual(self.made, CL.TARGET - 4)                       # 4 body views (the fake anchor path isn't a file)
        self.assertEqual(self.last["models"], [MK.REF_LOCAL])            # top-up is local Klein only ($0)
        d = CL.set_dir("c-cyn-2", 1)
        with zipfile.ZipFile(d / "set.zip") as z:
            names = z.namelist()
            self.assertIn("000.jpg", names)
            self.assertTrue(z.read("000.txt").decode().startswith("cynthiachr, "))
        from PIL import Image
        self.assertLessEqual(max(Image.open(d / "000.jpg").size), CL.LONG_SIDE)
        st = CL.drop(self.p, "c-cyn-2", "005")
        self.assertEqual(len(st["pics"]), CL.TARGET - 1)
        with self.assertRaises(CP.ProjError):
            CL.train(self.p, "c-cyn-2", self.mcp)                        # not approved yet → no money
        st = CL.approve(self.p, "c-cyn-2", self.mcp)
        self.assertEqual(st["state"], "approved")
        tool, a = self.mcp.calls[-1]
        self.assertEqual((tool, a.get("confirm"), a["lane"]), ("lora_train", None, "B"))
        st = CL.train(self.p, "c-cyn-2", self.mcp)
        self.assertEqual((st["state"], st["job"]), ("training", "lor:train-abcdef012345"))
        self.assertEqual(CL.refresh("c-cyn-2", 1, self.mcp)["state"], "training")
        self.mcp.train_state = "done"
        st = CL.refresh("c-cyn-2", 1, self.mcp)
        self.assertEqual((st["state"], st["file"]), ("trained", "char-cynthia-v1.safetensors"))
        self.assertEqual(CL.loras_for(self.p, ["Cynthia"]), ([], []))     # trained but not switched on here
        p = CL.use(self.p, "c-cyn-2", True)
        lor, trig = CL.loras_for(p, ["Cynthia"])
        self.assertEqual((lor[0]["name"], trig), ("char-cynthia-v1.safetensors", ["cynthiachr"]))
        v = CL.view(p)["loras"]["c-cyn-2"]
        self.assertTrue(v["on"] and v["state"] == "trained")

    def test_pic_stays_inside_the_folder(self):
        CL.build(self.p, "c-cyn-2", self.mcp, lambda t: None)
        self.assertTrue(CL.pic("c-cyn-2", 1, "000.jpg")[0])
        for bad in ("../state.json", "state.json", "000.txt", "/etc/passwd"):
            self.assertEqual(CL.pic("c-cyn-2", 1, bad), (b"", ""))

    def test_page_has_the_lora_box(self):
        for w in ("function loraBlock", "🧺 Make the picture set", "▶ Train (at most", "🧪 A/B", "do: 'use'", "training ? 20000"):
            self.assertIn(w, HTML)

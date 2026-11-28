"""🧩 mage M5 LoRA shelf (Lab side): picks saved per project (≤ 3, strength 0–1.5), the run goes to the SDXL model the
LoRAs fit, LoRAs for another family are left out (and said), trigger words follow his words, LoRAs win over character
pictures, a Hermes refusal makes the picture without them."""
from __future__ import annotations

import tempfile
from pathlib import Path

from ailab import loras
from ailab.mcp_client import HermesRefused
from tests.test_edits import Edits
from tests.test_refs import RefMCP

ROWS = [{"name": "ill-lines.safetensors", "base": "illustrious", "triggers": ["thick lines"]},
        {"name": "pony-skin.safetensors", "base": "pony", "triggers": ["glossy"]},
        {"name": "any.safetensors", "base": "unknown", "triggers": []}]


class LoraMCP(RefMCP):
    def __init__(self, refuse=False, **k):
        super().__init__(**k)
        self.refuse = refuse

    def call(self, tool, args=None):
        if tool == "lora_list":
            self.calls.append(tool)
            self.args.append({})
            return {"ok": True, "loras": ROWS}
        if tool == "image_make" and self.refuse and (args or {}).get("loras"):
            self.calls.append(tool)
            self.args.append(dict(args))
            raise HermesRefused("bad_path", "No LoRA called 'ill-lines.safetensors' on gandalf.", "")
        return super().call(tool, args)


class Picks(Edits):
    def test_set_picks(self):
        root = Path(tempfile.mkdtemp())
        r = loras.set_picks(root, [{"name": "a.safetensors", "strength": 9}, {"name": "../x.safetensors"}, {"name": "b.pt"}])
        self.assertEqual(r["picks"], [{"name": "a.safetensors", "strength": 3.0}])
        self.assertEqual(loras.picks(root), r["picks"])
        self.assertFalse(loras.set_picks(root, [{"name": f"{i}.safetensors"} for i in range(4)])["ok"])

    def test_fits_and_model_for(self):
        self.assertTrue(loras.fits("illustrious", "local/illustrious-xl-v0.1"))
        self.assertFalse(loras.fits("pony", "local/illustrious-xl-v0.1"))
        self.assertTrue(loras.fits("sdxl", "local/juggernaut-xl-v9") and loras.fits("unknown", "local/pony-v6-xl"))
        ready = {"local/illustrious-xl-v0.1", "local/juggernaut-xl-v9"}
        self.assertEqual(loras.model_for([ROWS[0], ROWS[2]], ready), "local/illustrious-xl-v0.1")
        self.assertEqual(loras.model_for([ROWS[1]], ready), "", "Pony isn't running")

    def test_add_triggers(self):
        p, add = loras.add_triggers("a girl, thick lines", [ROWS[0], {"triggers": ["neon", "neon"]}])
        self.assertEqual((p, add), ("a girl, thick lines, neon", ["neon"]))


class LoraRun(Edits):
    def run_l(self, mcp, picks, task="a girl in the rain", ref=False):
        self.ready = {"local/flux2-klein-4b", "local/juggernaut-xl-v9", "local/illustrious-xl-v0.1"}
        r = self.run_(mcp, {"n": 1}, task=task)
        r.batch = None
        loras.set_picks(r.root, picks)
        if ref:
            from ailab import picture
            rel = self.pic(r, "pictures/ref.png")
            o = picture._refs
            picture._refs = lambda run: [str(r.root / rel)]
            self.addCleanup(lambda: setattr(picture, "_refs", o))
        r.loop()
        return r

    def test_run_routes_to_fitting_model_with_triggers(self):
        m = LoraMCP()
        r = self.run_l(m, [{"name": "ill-lines.safetensors", "strength": 0.7}, {"name": "pony-skin.safetensors", "strength": 1}])
        self.assertEqual(r.state, "done", r.why)
        a = self.imgs(m)[0]
        self.assertEqual(a["model"], "local/illustrious-xl-v0.1")
        self.assertEqual(a["loras"], [{"name": "ill-lines.safetensors", "strength": 0.7}])
        self.assertIn(", thick lines", a["prompt"])
        st = next(s["why"] for s in r.steps if s.get("action") == "loras")
        self.assertIn("ill-lines 0.7 → illustrious-xl-v0.1", st)
        self.assertIn("left out (made for another model family): pony-skin.safetensors (pony)", st)

    def test_loras_win_over_reference(self):
        m = LoraMCP()
        r = self.run_l(m, [{"name": "ill-lines.safetensors", "strength": 0.8}], ref=True)
        a = self.imgs(m)[0]
        self.assertNotIn("reference_images", a)
        self.assertIn("loras", a)
        self.assertTrue(any(s.get("action") == "loras" and "ref.png isn’t sent" in s["why"] for s in r.steps))

    def test_refusal_makes_it_without(self):
        m = LoraMCP(refuse=True)
        r = self.run_l(m, [{"name": "ill-lines.safetensors", "strength": 0.8}])
        self.assertEqual(r.state, "done", r.why)
        made = self.imgs(m)
        self.assertIn("loras", made[0])
        self.assertNotIn("loras", made[1])
        self.assertTrue(any(s.get("action") == "loras" and "not used" in s["why"] for s in r.steps))

    def test_loras_go_full_steps(self):
        """2026-11-28 A/B: ⚡ 8-step + LoRAs → cracked texture, so LoRA runs use full steps."""
        m = LoraMCP()
        r = self.run_l(m, [{"name": "ill-lines.safetensors", "strength": 0.7}], task="a girl in watercolour")
        a = self.imgs(m)[0]
        self.assertEqual(a.get("speed"), "full")
        self.assertTrue(any(s.get("action") == "route" and "full steps" in s["why"] for s in r.steps))

    def test_no_picks_no_lora_call(self):
        m = LoraMCP()
        self.run_l(m, [])
        self.assertNotIn("lora_list", m.calls)
        self.assertNotIn("loras", self.imgs(m)[0])


def test_sent_prompt_shows_only_a_change():
    from ailab.picture import sent_prompt
    assert sent_prompt("a girl", "a girl") == "" and sent_prompt("a girl", None) == ""
    assert sent_prompt("a girl", "1girl, solo, a girl, La9y") == "1girl, solo, a girl, La9y"


def test_medium_tags_for_painting_looks():
    from ailab import looks
    assert looks.medium_tags(["Watercolor", "Moody"]) == ["watercolor \\(medium\\)", "traditional media"]
    assert looks.medium_tags(["Playful"], "a girl, oil painting with impasto") == ["oil painting \\(medium\\)", "traditional media"]
    assert looks.medium_tags(["Photo"]) == [] and looks.medium_tags(["Impressionism"]) == ["impressionism"]
    p, add = looks.with_medium("1girl, watercolor \\(medium\\), solo", ["watercolor \\(medium\\)", "traditional media"])
    assert add == ["traditional media"] and p.startswith("traditional media, 1girl")
    assert looks.with_medium("1girl", [])[0] == "1girl"

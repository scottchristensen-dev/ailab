"""⏳ mage M7 (2026-11-28): 🎛 batch tiles carry a seed (seed0 + k) and a Kairos lane 3 + "k of n" name; a resumed batch
keeps what's made; ⚡ quick look keeps fast steps even with LoRAs; 🎨 remake sends the ticked tiles' exact prompt + seed at
full steps with no writer; local estimate = $0-ish + time; contact sheet numbers the tiles."""
from __future__ import annotations

from PIL import Image

from ailab import batch, loras
from tests.test_edits import Edits
from tests.test_loras import LoraMCP
from tests.test_refs import RefMCP


class Norm(Edits):
    def test_seed_quick_remake(self):
        b = batch.norm({"n": 3, "dial": 10, "quick": True, "seed0": 77}, ["image"])
        self.assertEqual((b["seed0"], b["quick"]), (77, True))
        self.assertTrue(0 < batch.norm({"n": 2}, ["image"])["seed0"] < 2**31)
        rows = [{"k": 4, "sent": "1girl, rooftop", "seed": 81, "model": "local/illustrious-xl-v0.1"},
                {"k": 4, "sent": "dup", "seed": 1, "model": "local/x"}, {"k": 5, "sent": "x", "seed": 9, "model": "venice/y"},
                {"k": "a", "sent": "x", "seed": 1, "model": "local/x"}]
        r = batch.norm({"n": 1, "remake": rows, "quick": True}, ["image"])
        self.assertEqual((r["n"], r["ks"], r["remake"]["4"]["seed"]), (1, [4], 81))
        self.assertNotIn("quick", r, "a remake is never a quick look")
        self.assertIsNone(batch.norm({"n": 1, "remake": rows}, ["text"]))

    def test_tile_args(self):
        b = {"kind": "picture", "n": 10, "now": 2, "k": 2, "seed0": 100}
        self.assertEqual(batch.tile_args(b), {"seed": 102, "lane": 3, "queue_title": "🎛 Lab batch 3 of 10"})
        b["remake"] = {"2": {"seed": 555, "sent": "x", "model": "local/m"}}
        self.assertEqual(batch.tile_args(b)["seed"], 555)
        self.assertEqual(batch.tile_args(None), {})

    def test_estimate_local(self):
        e = batch.estimate("picture", 10, {"daily_cap_usd": 2}, 0, local=True, speed="full")
        self.assertEqual((e["local"], e["speed"], e["est_s"]), (True, "full", 550))
        self.assertLess(e["est_usd"], 0.05)
        self.assertNotIn("local", batch.estimate("doc", 3, {}, 0, local=True))

    def test_local_speed(self):
        r = self.run_(RefMCP(), {"n": 2})
        self.assertEqual(batch.local_speed({"picture_speed": "fast"}, r.root, quick=True), "fast")
        loras.set_picks(r.root, [{"name": "a.safetensors", "strength": 0.7}])
        self.assertEqual(batch.local_speed({"picture_speed": "fast"}, r.root), "full")


class Runs(Edits):
    def go(self, mcp, req, task="a girl in the rain"):
        self.ready = {"local/flux2-klein-4b", "local/juggernaut-xl-v9", "local/illustrious-xl-v0.1"}
        r = self.run_(mcp, req, task=task)
        return r

    def test_tiles_send_seed_and_lane(self):
        m = RefMCP()
        r = self.go(m, {"n": 3, "dial": 10, "seed0": 50})
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        a = self.imgs(m)
        self.assertEqual([x["seed"] for x in a], [50, 51, 52])
        self.assertEqual({x["lane"] for x in a}, {3})
        self.assertEqual(a[2]["queue_title"], "🎛 Lab batch 3 of 3")
        self.assertEqual([it["seed"] for it in r.batch["items"]], [50, 51, 52])
        self.assertTrue(all(it["sent"] and it["model"] for it in r.batch["items"]))

    def test_resume_keeps_made_tiles(self):
        m = RefMCP()
        r = self.go(m, {"n": 3, "dial": 10, "seed0": 50})
        r.batch["items"] = [{"path": "pictures/x.png", "k": 0, "kind": "picture"}]
        r.loop()
        self.assertEqual([x["seed"] for x in self.imgs(m)], [51, 52], "tile 1 was made before the restart")

    def test_quick_keeps_fast_with_loras(self):
        m = LoraMCP()
        r = self.go(m, {"n": 2, "dial": 10, "quick": True})
        loras.set_picks(r.root, [{"name": "ill-lines.safetensors", "strength": 0.7}])
        r.loop()
        a = self.imgs(m)
        self.assertTrue(a and all(x.get("speed") == "fast" for x in a), [x.get("speed") for x in a])
        self.assertFalse(any(s.get("action") == "route" and "full steps" in s["why"] for s in r.steps))

    def test_remake_exact_prompt_seed_full_no_writer(self):
        m = RefMCP()
        rows = [{"k": 3, "sent": "1girl, rooftop, sunset, La9y", "seed": 4242, "model": "local/illustrious-xl-v0.1"}]
        r = self.go(m, {"n": 1, "remake": rows})
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        a = self.imgs(m)
        self.assertEqual(len(a), 1)
        self.assertEqual((a[0]["prompt"], a[0]["seed"], a[0]["speed"], a[0]["model"]),
                         ("1girl, rooftop, sunset, La9y", 4242, "full", "local/illustrious-xl-v0.1"))
        self.assertEqual(r.batch["items"][0]["k"], 3)
        self.assertTrue(any("remade at full" in s.get("why", "") for s in r.steps))
        self.assertFalse(r.lab.calls if hasattr(r.lab, "calls") else [], "no writer call")


class Sheet(Edits):
    def test_contact_sheet(self):
        r = self.run_(RefMCP(), {"n": 2})
        items = [{"path": self.pic(r, f"pictures/{i}.png"), "k": i, "kind": "picture"} for i in range(5)]
        items.append({"path": "../escape.png", "k": 9, "kind": "picture"})
        rel = batch.contact_sheet(r.root, items, "a girl")
        self.assertTrue(rel.startswith("pictures/") and rel.endswith("contact-sheet.jpg"))
        with Image.open(r.root / rel) as im:
            self.assertEqual(im.width, 4 * batch.SHEET_TILE)
        with self.assertRaises(ValueError):
            batch.contact_sheet(r.root, [], "")


class AnimeFull(Edits):
    def test_illustrious_goes_full_unless_quick(self):
        from ailab import picture_route
        o = picture_route.plan
        picture_route.plan = lambda run, look, style, vm, forced: {"kind": "anime", "first": "local",
                                                                   "models": ["local/illustrious-xl-v0.1"]}
        self.addCleanup(lambda: setattr(picture_route, "plan", o))
        self.ready = {"local/illustrious-xl-v0.1"}
        m = RefMCP()
        r = self.run_(m, {"n": 2, "dial": 10})
        r.cfg["picture_speed"] = "fast"
        r.loop()
        self.assertEqual({x["speed"] for x in self.imgs(m)}, {"full"})
        self.assertEqual(sum("anime model" in s.get("why", "") for s in r.steps), 1)
        m2 = RefMCP()
        r2 = self.run_(m2, {"n": 2, "dial": 10, "quick": True})
        r2.cfg["picture_speed"] = "fast"
        r2.loop()
        self.assertEqual({x["speed"] for x in self.imgs(m2)}, {"fast"})

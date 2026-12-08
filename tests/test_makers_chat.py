"""🎨 Switchboard M6: maker buttons run as jobs; privacy decides models; library layers + sister check."""
from __future__ import annotations

import base64
import os
import tempfile
import unittest
from pathlib import Path

from ailab import makers_chat as MK
from ailab.mcp_client import HermesRefused

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 40).decode()


class FakeHermes:
    """Just enough of the cast library + image_make/job_wait to run every tool."""
    def __init__(self, root: Path, refuse_cloud=False):
        self.root, self.calls, self.refuse_cloud = root, [], refuse_cloud
        self.cards = {"c-mara-1a2b3c": {"id": "c-mara-1a2b3c", "name": "Mara", "brief": "Mara: tall, red hair, wearing a purple outfit",
                                        "anchor_path": str(root / "anchor.png"), "privacy": ""}}
        self.layers = {"c-mara-1a2b3c": {"body": [], "wardrobe": [], "anatomy": [], "renders": []}}
        self.items = [{"id": "w-scrubs-01", "name": "Scrubs", "words": "teal hospital scrubs", "kind": "medical"},
                      {"id": "w-dress-02", "name": "Red dress", "words": "a red evening dress", "kind": "dress"}]
        (root / "anchor.png").write_bytes(base64.b64decode(PNG))
        self.vrows = [{"id": "local/wan22-14b-rapid-q4", "installed": True, "up": True, "locked": True},
                      {"id": "local/wan22-5b", "installed": True, "up": True, "locked": False},
                      {"id": "venice/wan-2.7", "installed": True, "up": True}]

    def models(self):
        return [a["model"] for t, a in self.calls if t == "image_make"]

    def call(self, tool, args=None):
        a = args or {}
        self.calls.append((tool, a))
        if tool == "cast_get":
            if a["id"] not in self.cards:
                raise HermesRefused("not_found", "No character with that id.")
            return dict(self.cards[a["id"]])
        if tool == "cast_layers":
            return {"layers": self.layers[a["id"]]}
        if tool == "wardrobe_list":
            return {"items": self.items}
        if tool == "wardrobe_pic":
            f = self.root / f"garment-{a['id']}.png"
            f.write_bytes(base64.b64decode(a["b64"]))
            it = next(x for x in self.items if x["id"] == a["id"])
            it["pic_abs"] = str(f)
            return dict(it)
        if tool == "cast_list":
            return {"characters": list(self.cards.values())}
        if tool == "image_make":
            if self.refuse_cloud and not a["model"].startswith("local/"):
                raise HermesRefused("blocked", "cloud refused")
            return {"key": f"img:{len(self.calls)}", "model": a["model"]}
        if tool == "job_wait":
            return {"state": "done", "finished": True, "result": {"b64": PNG, "media_type": "image/png", "usd": 0.01,
                                                                    "path": str(self.root / "clip.mp4")}}
        if tool == "video_make":
            return {"key": "vid:1"}
        if tool == "video_models":
            return {"models": self.vrows}
        if tool == "cast_make":
            if a.get("id"):                                            # add to a card (M2: the 4-view sheet)
                if a.get("sheet_b64") is not None:
                    self.cards[a["id"]]["sheet"] = list(a.get("sheet_b64") or [])
                if a.get("brief"):
                    self.cards[a["id"]]["brief"] = a["brief"]
                return {"id": a["id"], "name": self.cards[a["id"]]["name"]}
            cid = "c-" + a["name"].lower() + "-9z9z9z"
            self.cards[cid] = {"id": cid, "name": a["name"], "age": a.get("age"), "brief": a["brief"], "anchor_path": "",
                               "privacy": "", "status": a.get("status") or "saved", "version": 1}
            self.layers[cid] = {"body": [], "wardrobe": [], "anatomy": [], "renders": []}
            return {"id": cid, "name": a["name"]}
        if tool == "cast_state":
            c = self.cards[a["id"]]
            if a["action"] == "snapshot":
                c["version"] = int(c.get("version") or 1) + 1
                self.layers[a["id"]]["body"] = []
            return {"ok": True, "id": a["id"], "version": c.get("version", 1)}
        if tool == "cast_set":
            if "privacy" in a:
                self.cards[a["id"]]["privacy"] = a["privacy"]
            return {"ok": True, "id": a["id"], "privacy": self.cards[a["id"]].get("privacy", "")}
        if tool == "cast_layer_add":
            f = self.root / f"{a['layer']}-{len(self.calls)}.png"
            f.write_bytes(base64.b64decode(a.get("b64") or PNG))
            e = {"file": f.name, "abs": str(f), "outfits": a.get("outfits") or [], "tags": a.get("tags") or [],
                 "usable": a["layer"] != "anatomy"}
            if a["layer"] == "anatomy":
                e["check"] = {"state": "unchecked"}
            self.layers[a["id"]][a["layer"]].append(e)
            return e
        raise AssertionError(tool)


class MakersChat(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ["HERMES_DATA"] = self.tmp
        os.environ["AILAB_HOME"] = self.tmp
        self.h = FakeHermes(Path(self.tmp))

    def go(self, tool, args, privacy="open"):
        return MK.run(self.h, {"tool": tool, "args": args}, privacy, "ch-1", sync=True)

    def test_first_creation_is_bare_body_add_ons_set_aside(self):
        """2026-12-08 (Scott): no tan lines/tattoos/piercings/clothes/accessories at creation; scars stay."""
        j = self.go("character_make", {"name": "Kaia", "age": 27, "views": True,
                                       "brief": "woman with tan lines and a belly piercing, scar on left knee, rose tattoo",
                                       "body_notes": "freckles, nose ring"})
        self.assertEqual(j["state"], "done", j)
        imgs = [a for t, a in self.h.calls if t == "image_make"]
        self.assertEqual(len(imgs), 4)
        for a in imgs:
            self.assertIn("tan lines", a["negative_prompt"])
            self.assertIn("tattoo", a["negative_prompt"])
            self.assertIn("no tan lines", a["prompt"])
            self.assertIn("scar on left knee", a["prompt"])
            self.assertNotIn("belly piercing", a["prompt"])
            self.assertNotIn("rose tattoo", a["prompt"])
            self.assertNotIn("nose ring", a["prompt"])
        self.assertEqual(sorted(j["result"]["later"]), ["a belly piercing", "nose ring", "rose tattoo", "tan lines"])
        self.assertIn("freckles", imgs[1]["prompt"])

    def test_new_character_is_a_draft_and_remake_keeps_id(self):
        """📝 2026-12-08: new → draft; 🔁 remake → same id, snapshot first, new brief, 4 views again."""
        j = self.go("character_make", {"name": "Lena", "age": 30, "brief": "woman, long brown hair"})
        cid = j["result"]["id"]
        mk = [a for t, a in self.h.calls if t == "cast_make" and not a.get("id")][0]
        self.assertEqual((mk["status"], j["result"]["status"]), ("draft", "draft"))
        self.h.calls.clear()
        k = self.go("character_make", {"remake_of": cid, "brief": "woman, short brown hair, freckles"})
        self.assertEqual(k["state"], "done", k)
        tools = [t for t, _ in self.h.calls]
        self.assertLess(tools.index("cast_state"), tools.index("cast_make"))
        self.assertEqual(k["result"]["id"], cid)
        self.assertEqual(self.h.cards[cid]["version"], 2)
        self.assertIn("short brown hair", self.h.cards[cid]["brief"])
        self.assertEqual(len([t for t in tools if t == "image_make"]), 4)

    def test_youth_words_never_reach_the_prompt(self):
        j = self.go("character_make", {"name": "Nell", "age": 25, "brief": "woman, long red hair, girlish baby face", "views": False})
        p = [a for t, a in self.h.calls if t == "image_make"][0]["prompt"]
        self.assertNotIn("girlish", p)
        self.assertIn("long red hair", p)

    def test_character_made_then_dressed_in_two_outfits(self):
        j = self.go("character_make", {"name": "Tess", "age": 31, "brief": "short, curly black hair"})
        self.assertEqual(j["state"], "done", j)
        cid = j["result"]["id"]
        self.assertEqual(j["result"]["layer"], "body")
        for o in ("w-scrubs-01", "w-dress-02"):
            d = self.go("character_dress", {"id": cid, "outfits": [o]})
            self.assertEqual(d["state"], "done", d)
            self.assertEqual(d["result"]["layer"], "wardrobe")
        w = self.h.layers[cid]["wardrobe"]
        self.assertEqual([e["outfits"] for e in w], [["w-scrubs-01"], ["w-dress-02"]])
        dress = [a for t, a in self.h.calls if t == "image_make"][-1]
        self.assertIn("a red evening dress", dress["prompt"])
        self.assertNotIn("purple", dress["prompt"])
        self.assertTrue(dress.get("reference_images"))                 # identity from the body picture

    def test_body_views_skip_clothing_and_fill_body_layer(self):
        j = self.go("body_views", {"id": "c-mara-1a2b3c"})
        self.assertEqual(j["state"], "done", j)
        body = self.h.layers["c-mara-1a2b3c"]["body"]
        self.assertEqual([e["tags"] for e in body],
                         [["medical", f"view-{v}"] for v in ("front", "left", "back", "right")])
        self.assertEqual(self.h.layers["c-mara-1a2b3c"]["wardrobe"], [])      # no wardrobe step
        self.assertNotIn("wardrobe_list", [t for t, _ in self.h.calls])
        for t, a in self.h.calls:
            if t == "image_make":
                self.assertNotIn("purple", a["prompt"])                       # brief's clothing words stripped
                self.assertIn("unclothed", a["prompt"])
                self.assertTrue(a.get("reference_images"))
        self.assertEqual(len(j["result"]["views"]), 4)

    def test_body_views_subset_and_front_view_becomes_the_reference(self):
        self.go("body_views", {"id": "c-mara-1a2b3c", "views": ["front", "back"]})
        body = self.h.layers["c-mara-1a2b3c"]["body"]
        self.assertEqual(len(body), 2)
        self.go("character_dress", {"id": "c-mara-1a2b3c", "outfits": ["w-scrubs-01"]})
        dress = [a for t, a in self.h.calls if t == "image_make"][-1]
        self.assertEqual(dress["reference_images"], [body[0]["abs"]])         # front, not the newer back view

    def test_body_views_local_only_stays_local(self):
        self.go("body_views", {"id": "c-mara-1a2b3c"}, privacy="local")
        self.assertTrue(all(m.startswith("local/") for m in self.h.models()), self.h.models())

    def test_new_character_auto_makes_its_4_views_unless_told_not_to(self):
        j = self.go("character_make", {"name": "Ines", "age": 29, "brief": "woman, short dark hair"})
        cid = j["result"]["id"]
        self.assertEqual(len(j["result"]["views"]), 4)
        body = self.h.layers[cid]["body"]
        self.assertEqual([e["tags"] for e in body], [["front"], ["side"], ["back"], ["side-left"]])   # M2: fixed order
        imgs = [a for t, a in self.h.calls if t == "image_make"]
        self.assertIn("nude", imgs[0]["prompt"]); self.assertNotIn("reference_images", imgs[0])
        self.assertTrue(all(a.get("reference_images") == [body[0]["abs"]] for a in imgs[1:4]), imgs[1:4])   # from the front
        self.assertTrue(all("light-grey background" in a["prompt"] for a in imgs[:4]))
        self.assertEqual(len(self.h.cards[cid]["sheet"]), 4)                  # card sheet: all 4 views
        self.assertFalse([t for t, _ in self.h.calls if t.startswith("wardrobe")])   # no dress step
        k = self.go("character_make", {"name": "Rosa", "age": 33, "brief": "woman", "views": False})
        self.assertEqual(len(self.h.layers[k["result"]["id"]]["body"]), 1)

    def test_character_brief_loses_its_outfit_words(self):
        self.go("character_make", {"name": "Vera", "age": 30, "brief": "woman, tall, wearing a blue coat", "views": False})
        p = [a for t, a in self.h.calls if t == "image_make"][-1]["prompt"]
        self.assertNotIn("wearing", p); self.assertNotIn("blue coat", p)

    def test_garment_picture_then_used_when_dressing(self):
        g = self.go("garment_make", {"id": "w-dress-02"})
        self.assertEqual(g["state"], "done", g)
        gp = [a for t, a in self.h.calls if t == "image_make"][-1]
        self.assertIn("no person", gp["prompt"])
        self.assertIn("a red evening dress", gp["prompt"])
        self.go("character_dress", {"id": "c-mara-1a2b3c", "outfits": ["w-dress-02"]})
        dress = [a for t, a in self.h.calls if t == "image_make"][-1]
        self.assertEqual(dress["reference_images"][1], g["result"]["path"])     # garment picture rides along
        self.assertIn("other reference pictures", dress["prompt"])
        self.assertFalse(self.go("garment_make", {"id": "w-nope"})["state"] == "done")

    def test_batch_makes_varied_women_and_stops_at_the_cap(self):
        j = self.go("cast_batch", {"count": 3, "mix": "women", "seed": 7})
        self.assertEqual(j["state"], "done", j)
        made = j["result"]["made"]
        self.assertEqual(len(made), 3)
        self.assertEqual(len({m["name"] for m in made}), 3)
        briefs = [a["brief"] for t, a in self.h.calls if t == "cast_make" and not a.get("id")]
        self.assertTrue(all(": woman," in b and "healthy" in b for b in briefs), briefs)
        self.assertTrue(all(m["views"] == 4 for m in made))
        c = self.go("cast_batch", {"count": 12, "cap": 0.06, "seed": 1})     # $0.01 a picture → stops after 2 characters
        self.assertEqual(len(c["result"]["made"]), 2)
        self.assertTrue(any("Stopped at" in s["t"] for s in c["steps"]))

    def test_local_only_never_calls_a_cloud_model(self):
        for tool, args in (("character_dress", {"id": "c-mara-1a2b3c", "outfits": ["w-scrubs-01"]}),
                           ("picture_make", {"prompt": "a beach", "ids": ["c-mara-1a2b3c"]}),
                           ("pose", {"id": "c-mara-1a2b3c", "pose": "knee bend", "anatomy": True})):
            self.go(tool, args, privacy="local")
        self.assertTrue(self.h.models() and all(m.startswith("local/") for m in self.h.models()), self.h.models())
        m = self.go("motion", {"id": "c-mara-1a2b3c", "motion": "waves"}, privacy="local")
        self.assertEqual(m["state"], "done", m)
        vm = [a for t, a in self.h.calls if t == "video_make"]
        self.assertEqual(vm[-1]["model"], "local/wan22-5b")              # installed, up, not locked — never Venice

    def test_local_motion_without_a_local_model_refuses(self):
        self.h.vrows = [{"id": "local/wan22-5b", "installed": False, "up": True}]
        m = self.go("motion", {"id": "c-mara-1a2b3c", "motion": "waves"}, privacy="private")
        self.assertEqual(m["state"], "failed")
        self.assertIn("local video model", m["error"])
        self.assertNotIn("video_make", [t for t, _ in self.h.calls])
        o = self.go("motion", {"id": "c-mara-1a2b3c", "motion": "waves"}, privacy="open")
        self.assertEqual(o["state"], "done")
        self.assertNotIn("model", [a for t, a in self.h.calls if t == "video_make"][-1])   # Venice default in Open

    def test_clip_make_from_words(self):                                 # 🎨 Make's main button, video (2026-12-07)
        o = self.go("clip_make", {"prompt": "waves at sunset"}, privacy="open")
        self.assertEqual(o["state"], "done", o)
        self.assertTrue(o["result"]["video"])
        v = [a for t, a in self.h.calls if t == "video_make"][-1]
        self.assertNotIn("model", v); self.assertNotIn("image_b64", v)
        l = self.go("clip_make", {"prompt": "she waves", "ids": ["c-mara-1a2b3c"]}, privacy="local")
        self.assertEqual(l["state"], "done", l)
        v = [a for t, a in self.h.calls if t == "video_make"][-1]
        self.assertEqual(v["model"], "local/wan22-5b"); self.assertIn("image_b64", v)
        self.assertEqual(self.go("clip_make", {"prompt": ""})["state"], "failed")

    def test_character_privacy_beats_open_chat(self):
        self.h.cards["c-mara-1a2b3c"]["privacy"] = "private"
        j = self.go("picture_make", {"prompt": "a park", "ids": ["c-mara-1a2b3c"]}, privacy="open")
        self.assertEqual(j["state"], "done")
        self.assertTrue(all(m.startswith("local/") for m in self.h.models()))
        self.assertTrue(any("stricter" in s["t"] for s in j["steps"]))

    def test_open_falls_to_the_next_model(self):
        from unittest import mock
        self.h.refuse_cloud = True
        with mock.patch.object(MK.picture_route, "first", return_value="venice"):
            self.assertEqual(MK.models_for("open", True), [MK.REF_CLOUD, MK.REF_LOCAL])
            j = self.go("character_dress", {"id": "c-mara-1a2b3c", "outfits": ["w-dress-02"]})
        self.assertEqual((j["state"], j["result"]["model"]), ("done", MK.REF_LOCAL))

    def test_anatomy_starts_unchecked(self):
        j = self.go("pose", {"id": "c-mara-1a2b3c", "pose": "knee cutaway", "anatomy": True})
        self.assertEqual((j["result"]["layer"], j["result"]["check"], j["result"]["usable"]), ("anatomy", "unchecked", False))

    def test_bad_buttons_fail_in_plain_words(self):
        with self.assertRaises(MK.MakerError):
            MK.run(self.h, {"tool": "rm_rf", "args": {}}, "open")
        self.assertIn("18", self.go("character_make", {"name": "Kid", "age": 12})["error"])
        self.assertEqual(self.go("character_dress", {"id": "c-nobody-1", "outfits": ["w-dress-02"]})["state"], "failed")
        self.assertIn("outfit", self.go("character_dress", {"id": "c-mara-1a2b3c"})["error"])

    def test_pic_only_from_library_or_makers(self):
        inside = Path(self.tmp) / "assets" / "c-x" / "a.png"
        inside.parent.mkdir(parents=True)
        inside.write_bytes(b"x")
        outside = Path(self.tmp) / "secret.png"
        outside.write_bytes(b"x")
        self.assertEqual(MK.pic(str(inside))[1], "image/png")
        self.assertEqual(MK.pic(str(outside)), (b"", ""))

    def test_no_outfit_strips_wearing(self):
        self.assertEqual(MK.no_outfit("Aria: short, chestnut hair, wearing a purple outfit, with a red bandana"),
                         "Aria: short, chestnut hair, with a red bandana")


if __name__ == "__main__":
    unittest.main()

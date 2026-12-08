"""🎬 Character projects — "work with character" (M2, 2026-12-08): store, rules, page, routes."""
from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path

from ailab import charproj as CP
from tests.test_server import Srv

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
HTML = (WEB / "charproj.html").read_text(encoding="utf-8")
DESK = (WEB / "desk.js").read_text(encoding="utf-8")

CARDS = {"c-ash-1": {"id": "c-ash-1", "name": "Ashley", "version": 2, "anchor_path": "/a/ash.png", "brief": "tall, red hair"},
         "c-cyn-2": {"id": "c-cyn-2", "name": "Cynthia", "version": 1, "anchor_path": "/a/cyn.png", "brief": "short, dark hair"}}


class FakeMCP:
    def __init__(self):
        self.calls = []

    def call(self, tool, args=None):
        self.calls.append((tool, args or {}))
        if tool == "cast_get":
            return dict(CARDS[args["id"]])
        if tool == "cast_list":
            return {"characters": [dict(c) for c in CARDS.values()], "casts": []}
        if tool == "cast_pin":
            return {"ok": True, "id": args["id"], "uses": 1}
        if tool == "wardrobe_list":
            return {"items": [{"id": "w-jeans", "name": "Blue jeans", "kind": "bottom", "words": "blue jeans"}]}
        raise AssertionError(tool)


class Store(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_new_pins_versions_and_lands_in_a_visible_folder(self):
        p = CP.new("Ashley desk buddy", [CARDS["c-ash-1"]])
        self.assertTrue(p["id"].startswith("cp-ashley-desk-buddy-"))
        self.assertEqual(p["cast"][0]["version"], 2)                       # pinned at the version she had when added
        self.assertEqual(p["rating"], "adult")                              # default = strictest
        self.assertTrue((Path(self.tmp.name) / "files" / "character-projects" / p["id"] / "project.json").exists())
        self.assertEqual([x["id"] for x in CP.listing()], [p["id"]])

    def test_needs_a_name_and_a_character(self):
        with self.assertRaises(CP.ProjError):
            CP.new("  ", [CARDS["c-ash-1"]])
        with self.assertRaises(CP.ProjError):
            CP.new("x", [])

    def test_rating_routes_models_privacy_and_publishing(self):
        self.assertEqual(CP.rules("all")["privacy"], "open")
        self.assertIn("youtube", CP.rules("all")["publish"])
        self.assertEqual(CP.rules("adult")["privacy"], "private")
        self.assertNotIn("youtube", CP.rules("adult")["publish"])
        self.assertNotIn("social", CP.rules("adult")["publish"])
        self.assertEqual(CP.rules("nonsense")["rating"], "adult")           # unknown → strictest

    def test_set_fields_keeps_only_known_targets(self):
        p = CP.new("x", [CARDS["c-ash-1"]])
        p = CP.set_fields(p, {"targets": ["desk", "bogus", "youtube"], "genre": "comedy", "mood": "playful", "rating": "mature"})
        self.assertEqual(p["targets"], ["desk", "youtube"])
        self.assertTrue(CP.view(p)["ready"])
        self.assertIn("🎭 Desk buddy", p["summary"])
        self.assertIn("🟡", p["summary"])

    def test_cast_add_drop_pin_limits(self):
        p = CP.new("x", [CARDS["c-ash-1"]])
        p = CP.cast_add(p, [CARDS["c-cyn-2"], CARDS["c-ash-1"]])            # the repeat is ignored
        self.assertEqual([c["id"] for c in p["cast"]], ["c-ash-1", "c-cyn-2"])
        p = CP.cast_pin(p, "c-ash-1", 1)
        self.assertEqual(p["cast"][0]["version"], 1)
        p = CP.cast_drop(p, "c-cyn-2")
        with self.assertRaises(CP.ProjError):
            CP.cast_drop(p, "c-ash-1")                                       # the last one stays
        with self.assertRaises(CP.ProjError):
            CP.cast_pin(p, "c-nobody", 1)

    def test_look_and_continuity_sheet(self):
        p = CP.new("x", [CARDS["c-ash-1"]])
        self.assertIn("bare body as created", CP.continuity(p["cast"][0]))
        p = CP.look_set(p, "c-ash-1", {"closet": ["w-jeans"], "notes": "hair up",
                                        "add_ons": {"tattoos": ["rose @ left shoulder"], "tan_lines": ["bikini"], "junk": ["x"]}})
        line = CP.continuity(p["cast"][0], {"w-jeans": {"id": "w-jeans", "name": "Blue jeans"}})
        for part in ("Ashley (v2)", "wears Blue jeans", "tattoos: rose @ left shoulder", "tan lines: bikini", "hair up"):
            self.assertIn(part, line)
        self.assertNotIn("junk", p["cast"][0]["look"]["add_ons"])
        self.assertNotIn("bare body", line)

    def test_bad_id_never_touches_disk(self):
        for bad in ("../x", "cp-", "", "c-ash-1"):
            with self.assertRaises(CP.ProjError):
                CP.load(bad)


class Page(unittest.TestCase):
    def test_numbered_menus_each_with_a_live_pick_and_the_right_now_panel(self):
        for part in ("🎭 Cast", "🎯 What it is for", "🎞 Genre", "🌗 Mood", "🔞 Rating", "👗 Project look per character", "📋 Right now",
                     "'pick'", "Continuity", "ailab.theme", "/api/cast/pic", "/api/charproj"):
            self.assertIn(part, HTML, part)

    def test_17pt_floor_and_both_themes_no_new_colours(self):
        self.assertIn("font-size: 17px", HTML)
        self.assertIn('[data-theme="dark"]', HTML)
        self.assertIn('[data-theme="light"]', HTML)
        sizes = [float(x) for x in re.findall(r"font-size:\s*([\d.]+)rem", HTML)]
        self.assertTrue(sizes and min(sizes) >= 0.95)
        css = HTML.split("<style>", 1)[1].split("</style>", 1)[0]
        rest = re.sub(r'\[data-theme="(dark|light)"\]\s*\{[^}]*\}', "", css)
        self.assertFalse(re.findall(r"#[0-9a-fA-F]{3,6}\b", rest))

    def test_desk_links_here(self):
        self.assertIn("'/charproj'", DESK)
        self.assertIn("/charproj?new=", DESK)


class Routes(Srv):
    def setUp(self):
        super().setUp()
        self.lab.mcp = FakeMCP()

    def test_page_and_list(self):
        code, body, _ = self.req("/charproj")
        self.assertEqual(code, 200)
        self.assertIn("Character projects", body)
        code, d, _ = self.req("/api/charproj")
        self.assertEqual((code, d["ok"], d["projects"]), (200, True, []))
        self.assertEqual([r["id"] for r in d["menus"]["ratings"]], ["all", "mature", "adult"])

    def test_new_set_cast_look_round_trip(self):
        code, d, _ = self.req("/api/charproj", {"op": "new", "title": "Beach episode", "ids": ["c-ash-1"], "rating": "mature"})
        self.assertEqual((code, d["ok"], d["rating"]), (200, True, "mature"))
        pid = d["id"]
        self.assertIn(("cast_pin", {"id": "c-ash-1", "project": pid}), self.lab.mcp.calls)
        self.assertEqual([w["id"] for w in d["wardrobe"]], ["w-jeans"])
        self.assertEqual(len(d["library"]), 2)
        _, d, _ = self.req("/api/charproj", {"op": "cast", "id": pid, "add": ["c-cyn-2"]})
        self.assertEqual([c["name"] for c in d["cast"]], ["Ashley", "Cynthia"])
        _, d, _ = self.req("/api/charproj", {"op": "set", "id": pid, "targets": ["social"], "genre": "comedy", "mood": "silly"})
        self.assertTrue(d["ready"])
        _, d, _ = self.req("/api/charproj", {"op": "look", "id": pid, "cid": "c-cyn-2", "closet": ["w-jeans"], "add_ons": {"piercings": ["nose stud"]}})
        self.assertIn("wears Blue jeans", d["continuity"]["c-cyn-2"])
        self.assertIn("piercings: nose stud", d["continuity"]["c-cyn-2"])
        _, d, _ = self.req("/api/charproj?id=" + pid)
        self.assertEqual(d["title"], "Beach episode")
        self.assertEqual(d["rules"]["privacy"], "private")

    def test_errors_are_soft(self):
        _, d, _ = self.req("/api/charproj", {"op": "nope", "id": "cp-x-1"})
        self.assertFalse(d["ok"])
        _, d, _ = self.req("/api/charproj", {"op": "new", "title": "", "ids": []})
        self.assertEqual((d["ok"], d["icon"]), (False, "✏️"))
        _, d, _ = self.req("/api/charproj?id=cp-missing-0000")
        self.assertEqual((d["ok"], d["code"]), (False, "not_found"))



class Brief(unittest.TestCase):
    def test_sexual_parts_dropped_below_adult(self):
        c = {"brief": "woman, short black woman with long hair, large breasts, slim waist, full ass, shaved vagina, 32DD bust, freckles"}
        self.assertEqual(CP.brief_for(c, "adult"), c["brief"])
        clean = CP.brief_for(c, "all")
        self.assertEqual(clean, "woman, short black woman with long hair, slim waist, freckles")
        self.assertEqual(CP.brief_for(c, "mature"), clean)
        self.assertEqual(CP.brief_for({"brief": ""}, "all"), "")


if __name__ == "__main__":
    unittest.main()

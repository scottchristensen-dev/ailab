"""🏷 @name characters (mage lessons M1, 2026-11-27): find/plain, cast lookup, look words after his words, refs first,
missing names said once, Hermes down = old path."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ailab import handles


class MCP:
    def __init__(self, chars, cards=None, down=False):
        self.chars, self.cards, self.down, self.calls = chars, cards or {}, down, []

    def call(self, tool, args=None):
        self.calls.append(tool)
        if self.down:
            raise RuntimeError("hermes down")
        if tool == "cast_list":
            return {"characters": self.chars, "casts": []}
        if tool == "cast_get":
            return self.cards.get(args["id"], {})
        raise AssertionError(tool)


class Lab:
    def __init__(self, mcp):
        self.mcp = mcp


class Run:
    def __init__(self, mcp, connected=True):
        self.lab, self.connected = Lab(mcp), connected


class Handles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.anchor = Path(self.tmp.name) / "mara.png"
        self.anchor.write_bytes(b"png")

    def tearDown(self):
        self.tmp.cleanup()

    def mcp(self, **kw):
        return MCP([{"id": "c-mara-1", "name": "Mara"}, {"id": "c-jun-1", "name": "Jun"}],
                   {"c-mara-1": {"name": "Mara", "brief": "Mara: a 30-year-old woman, copper red hair, red outfit",
                                 "anchor_path": str(self.anchor)},
                    "c-jun-1": {"name": "Jun", "brief": "a 25-year-old man, buzz cut", "anchor_path": "/nope.png"}}, **kw)

    def test_find_keeps_order_once_and_skips_email(self):
        self.assertEqual(handles.find("@Mara and @jun with @mara, mail me at a@b.com"), ["Mara", "jun"])
        self.assertEqual(handles.find("no handles here"), [])

    def test_plain_drops_the_at(self):
        self.assertEqual(handles.plain("@Mara on a beach, a@b.com"), "Mara on a beach, a@b.com")

    def test_resolve_matches_case_and_reports_missing(self):
        r = Run(self.mcp())
        found, missing = handles.resolve(r, "@mara meets @Zed")
        self.assertEqual([c["name"] for c in found], ["Mara"])
        self.assertEqual(missing, ["Zed"])
        handles.resolve(r, "@mara meets @Zed")
        self.assertEqual(r.lab.mcp.calls.count("cast_list"), 1)          # cached per run

    def test_refs_only_files_that_exist(self):
        r = Run(self.mcp())
        self.assertEqual(handles.refs(r, "@Mara and @Jun"), [str(self.anchor)])

    def test_apply_puts_look_words_right_after_his_words(self):
        r = Run(self.mcp())
        words = "@Mara and @Jun dance in the rain"
        mine = handles.plain(words)
        p, m, info = handles.apply(r, mine + ". Neon street, wet asphalt.", mine, words)
        self.assertTrue(p.startswith("Mara and Jun dance in the rain. Mara: a 30-year-old woman"))
        self.assertIn("Jun: a 25-year-old man, buzz cut.", p)
        self.assertTrue(p.endswith("Neon street, wet asphalt."))
        self.assertNotIn("@", p)
        self.assertEqual(info["called"], ["Mara", "Jun"])
        self.assertIn("@Mara", handles.why(info))

    def test_cap_three_characters(self):
        chars = [{"id": f"c{i}", "name": n, "brief": f"{n}: x", "anchor_path": ""} for i, n in enumerate("ABCD")]
        found, _ = handles.resolve(Run(MCP(chars)), "@A @B @C @D")
        self.assertEqual(len(found), 3)

    def test_hermes_down_or_offline_is_the_old_path(self):
        self.assertEqual(handles.resolve(Run(self.mcp(down=True)), "@Mara"), ([], []))
        self.assertEqual(handles.resolve(Run(self.mcp(), connected=False), "@Mara"), ([], []))
        p, m, info = handles.apply(Run(self.mcp(down=True)), "Mara here.", "Mara here", "@Mara here")
        self.assertEqual(p, "Mara here.")
        self.assertEqual(handles.why(info), "")

    def test_no_handles_changes_nothing(self):
        r = Run(self.mcp())
        self.assertEqual(handles.apply(r, "a fox.", "a fox", "a fox"), ("a fox.", "a fox", {}))
        self.assertEqual(r.lab.mcp.calls, [])

    def test_import_card_has_no_look_words(self):
        self.assertEqual(handles.who_line([{"name": "Ana", "brief": "Copied from 📌 references in project x"}]), "")


if __name__ == "__main__":
    unittest.main()

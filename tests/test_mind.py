"""🧠 shared Mind M1 (2026-11-27): one context call — a fixed always block (constitution · preferences · standing rules ·
index) + what fits the ask; a hosted model gets less than a local one; constitution lines need Scott's tap."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ailab import memory as M
from ailab import mind


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"AILAB_HOME": str(Path(self.tmp.name) / "lab")})
        self.env.start()
        L = lambda *t: [{"source": "claude-import", "text": x} for x in t]     # noqa: E731
        M.write_subject("claude-profile", "who he is", L("Name: Scott", "Drives for a transport company"), "test")
        M.write_subject("claude-preferences", "how he wants things", L("Blunt, facts first", "Never `git add -A`"), "test")
        M.write_subject("claude-standing-rules", "rules", L("Back goes one level up", "Always test on the S24+ before done"), "test")
        M.write_subject("claude-devices", "his phone and gandalf", L("Phone: Galaxy S24+", "gandalf has an RTX 2060"), "test")
        M.write_subject("claude-projects", "what he builds", L("Pidima: his own Mario-type run-and-jump game",
                                                               "Omnibus: Android audiobook player"), "test")
        M.write_subject("claude-ai-lab", "the Lab", L("$2/day cap, OpenRouter with zero-data-retention",
                                                      "A run caught mid-step by a Lab restart waits for Resume"), "test")
        M.write_subject("private", "his own notes", [{"source": "scott", "text": "My therapist is on Tuesdays"},
                                                     {"source": "scott", "text": "Tuesdays are for the greenhouse"}], "test")

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()


class Always(Base):
    def test_local_has_profile_prefs_rules_and_index(self):
        t, used = mind.always_block("local")
        for want in ("Name: Scott", "Blunt, facts first", "Back goes one level up", "claude-devices — his phone and gandalf (2)"):
            self.assertIn(want, t)
        self.assertEqual(used, ["claude-profile", "claude-preferences", "claude-standing-rules", "index"])
        self.assertNotIn("claude-profile —", t)                 # an always-loaded subject is not listed again in the index

    def test_same_bytes_whatever_is_asked(self):
        a = mind.context("x", "what phone do I test on", aud="local")["always"]
        b = mind.context("y", "tell me about Pidima", aud="local")["always"]
        self.assertEqual(a, b)

    def test_cloud_gets_no_profile_no_index(self):
        t, used = mind.always_block("cloud")
        self.assertIn("Blunt, facts first", t)
        self.assertNotIn("Name: Scott", t)
        self.assertNotIn("index", used)
        self.assertEqual(mind.always_block("who-knows")[0], t)  # unknown audience → the smaller block

    def test_tool_hint_only_when_asked(self):
        self.assertIn('"action":"memory"', mind.always_block("local", tool=True)[0])
        self.assertNotIn('"action":"memory"', mind.always_block("local")[0])

    def test_capped(self):
        for i in range(120):
            M.write_subject(f"topic-{i:03d}", "d" * 150, [{"source": "lab", "text": f"fact {i}"}], "test")
        self.assertLessEqual(len(mind.always_block("local")[0]), mind.ALWAYS_CHARS + 80)


class Task(Base):
    def test_m0_misses_now_hit(self):
        for ask, want in (("what is my daily spend cap in the lab", "$2/day"), ("what is Pidima", "Mario-type"),
                          ("what happens to a run when the lab restarts", "Resume")):
            for aud in ("local", "cloud"):
                self.assertIn(want, mind.context("t", ask, aud=aud)["task"], f"{aud}: {ask}")

    def test_short_word_is_a_whole_word(self):
        M.write_subject("claude-misc", "misc", [{"source": "lab", "text": "Capture tab is full of capable tools"}], "test")
        self.assertNotIn("Capture tab", mind.context("t", "what is the cap", aud="cloud")["task"])

    def test_cloud_never_gets_a_sensitive_line(self):
        c = mind.context("t", "what happens on tuesdays with my therapist", aud="cloud")
        self.assertNotIn("therapist", c["text"])
        self.assertIn("greenhouse", c["text"])
        self.assertIn("therapist", mind.context("t", "what happens on tuesdays with my therapist", aud="local")["text"])

    def test_empty_store(self):
        for n in [s["name"] for s in M.subjects()]:
            M._write(n, None, "test")
        self.assertEqual(mind.context("t", "anything")["text"], "")


class Open(Base):
    def test_local_whole_cloud_fitting(self):
        r = mind.open_subject("private", "local")
        self.assertTrue(r["whole"])
        self.assertEqual(len(r["lines"]), 2)
        r = mind.open_subject("private", "cloud", "tuesdays greenhouse")
        self.assertFalse(r["whole"])
        self.assertEqual(r["lines"], ["Tuesdays are for the greenhouse"])
        self.assertIn("error", mind.open_subject("nope", "local"))


class Constitution(Base):
    def test_proposed_then_only_his_tap_saves(self):
        r = mind.propose()
        texts = [p["text"] for p in mind.proposals()]
        self.assertIn("Never `git add -A`", texts)
        self.assertIn("Always test on the S24+ before done", texts)
        self.assertNotIn("Blunt, facts first", texts)
        self.assertEqual(r["waiting"], len(texts))
        self.assertEqual(mind.constitution(), [])               # proposing saved nothing
        a, b = mind.proposals()[:2]
        self.assertEqual(mind.decide(a["id"], True)["state"], "accepted")
        self.assertEqual(mind.decide(b["id"], False)["state"], "refused")
        self.assertEqual(mind.constitution(), [a["text"]])
        self.assertEqual(M.read("constitution")["lines"][0]["source"], "scott")
        self.assertEqual(mind.decide(a["id"], True)["code"], "gone")
        self.assertEqual(mind.propose()["added"], 0)            # never asked twice
        t, used = mind.always_block("cloud")
        self.assertTrue(t.index(a["text"]) < t.index("Blunt, facts first"))     # constitution comes first
        self.assertEqual(used[0], "constitution")

    def test_edit_on_accept(self):
        mind.propose()
        p = mind.proposals()[0]
        mind.decide(p["id"], True, "Never stage everything at once")
        self.assertEqual(mind.constitution(), ["Never stage everything at once"])


class Routes(Base):
    def test_get_and_post(self):
        from ailab import config, server
        app = server.App(config.load({"flags": {"memory": True}}))
        c, d = app.mind_get({"ask": ["what is Pidima"]})
        self.assertEqual((c, d["audience"]), (200, "cloud"))
        self.assertEqual(d["index"], [])
        c, d = app.mind_get({"ask": ["what is Pidima"], "audience": ["local"]})
        self.assertTrue(any(r["name"] == "claude-projects" for r in d["index"]))
        self.assertIn("Mario-type", d["task"])
        c, d = app.mind_post("propose", {})
        self.assertTrue(d["proposals"])
        c, d = app.mind_post("decide", {"id": d["proposals"][0]["id"], "ok": True})
        self.assertEqual(len(d["constitution"]), 1)
        off = server.App(config.load({"flags": {"memory": False}}))
        self.assertFalse(off.mind_get({})[1]["ok"])


if __name__ == "__main__":
    unittest.main()

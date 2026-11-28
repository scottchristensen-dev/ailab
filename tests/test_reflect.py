"""🌙 Mind M5 (2026-11-27): the Lab applies a Reflector proposal only on Scott's tap; stale lines are never touched;
✗ is remembered; Now condense archives the originals and ↶ puts them back; voice review asks duplicates first."""
from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from ailab import config, memory as M, now, reflect


class ReflectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.env = mock.patch.dict(os.environ, {"AILAB_HOME": str(t / "lab"), "AILAB_NOW_PICS": str(t / "pics")})
        self.env.start()
        os.environ.pop("AILAB_MIND_HOME", None)
        M.write_subject("a", "d", [{"source": "lab", "text": "Never git add -A in any repo"},
                                   {"source": "lab", "text": "Uses Linux Mint on gandalf"}])
        M.write_subject("b", "d", [{"source": "scott", "text": "Never git add -A in any repo"}])
        t0 = time.time()
        self.r1 = now.add("Grok research stuck at step 2", "lab-chat")
        self.r2 = now.add("Grok research stuck at step 2 of 4", "lab-chat")
        self.prop = {"date": "2026-11-28", "counts": {}, "items": [
            {"id": "r1", "kind": "remove", "subject": "a", "n": 1, "before": "Never git add -A in any repo",
             "keep": {"subject": "b", "n": 1, "text": "Never git add -A in any repo"}, "why": "dup", "key": "k1", "state": "waiting"},
            {"id": "r2", "kind": "now", "rows": [self.r1["id"], self.r2["id"]], "texts": ["x", "y"], "text": "Grok research stuck (×2)",
             "where": "lab-chat", "at": t0, "why": "twins", "key": "k2", "state": "waiting"},
            {"id": "r3", "kind": "conflict", "a": {"subject": "a", "n": 2, "text": "Uses Linux Mint on gandalf"},
             "b": {"subject": "b", "n": 1, "text": "Never git add -A in any repo"}, "ask": "?", "key": "k3", "state": "waiting"}]}
        d = config.mind_home() / "mind" / "proposals"
        d.mkdir(parents=True, exist_ok=True)
        (d / "2026-11-28.json").write_text(json.dumps(self.prop))

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_listing_does_not_write(self):
        before = M.read("a")["lines"]
        L = reflect.listing()
        self.assertEqual(L["waiting"], 3)
        self.assertEqual(M.read("a")["lines"], before)

    def test_remove_applies_and_undoes(self):
        r = reflect.decide("r1", "ok")
        self.assertTrue(r["ok"])
        self.assertEqual([l["text"] for l in M.read("a")["lines"]], ["Uses Linux Mint on gandalf"])
        self.assertEqual(reflect.decide("r1", "ok")["code"], "done")
        self.assertTrue(reflect.undo("r1")["ok"])
        self.assertEqual(len(M.read("a")["lines"]), 2)

    def test_stale_line_never_touched(self):
        M.write_subject("a", "d", [{"source": "scott", "text": "Something else entirely"}])
        self.assertEqual(reflect.listing()["items"][0]["state"], "stale")
        r = reflect.decide("r1", "ok")
        self.assertFalse(r["ok"])
        self.assertEqual(M.read("a")["lines"][0]["text"], "Something else entirely")

    def test_reject_is_remembered(self):
        self.assertEqual(reflect.decide("r1", "no")["state"], "rejected")
        keys = json.loads((config.mind_home() / "mind" / "proposals" / "rejected.json").read_text())
        self.assertEqual(keys, ["k1"])
        self.assertEqual(len(M.read("a")["lines"]), 2)

    def test_now_condense_archives_and_undoes(self):
        self.assertTrue(reflect.decide("r2", "ok")["ok"])
        rows = now.recent(24, 50)
        self.assertEqual([r["text"] for r in rows], ["Grok research stuck (×2)"])
        arch = (config.mind_home() / "mind" / "now-archive.jsonl").read_text().splitlines()
        self.assertEqual(len(arch), 2)
        self.assertTrue(reflect.undo("r2")["ok"])
        self.assertEqual(len(now.recent(24, 50)), 2)

    def test_conflict_keep_a_removes_b(self):
        self.assertTrue(reflect.decide("r3", "keep_a")["ok"])
        self.assertEqual(M.read("b")["lines"], [])
        self.assertFalse(reflect.decide("r1", "keep_b")["ok"])          # wrong choice for a remove

    def test_mined_rule_added_once_and_undone(self):
        d = config.mind_home() / "mind" / "proposals" / "2026-11-28.json"
        prop = json.loads(d.read_text())
        prop["items"].append({"id": "r4", "kind": "add", "subject": "mined-rules", "text": "Credentials stay in Vault only.",
                              "orig": "x", "why": "miner", "key": "k4", "state": "waiting"})
        d.write_text(json.dumps(prop))
        self.assertTrue(reflect.decide("r4", "ok")["ok"])
        self.assertEqual(M.read("mined-rules")["lines"], [{"source": "scott", "text": "Credentials stay in Vault only."}])
        self.assertTrue(reflect.undo("r4")["ok"])
        self.assertEqual(M.read("mined-rules")["lines"] if (config.mind_home() / "memory" / "mined-rules.md").exists() else [], [])

    def test_iris_remember_lands_in_inbox_once_and_applies(self):
        self.assertTrue(reflect.remember("My test phone is the S24+", "iris", "q1")["ok"])
        self.assertTrue(reflect.remember("My test phone is the S24+", "iris", "q1")["dup"])      # resend
        L = reflect.listing()
        self.assertEqual(L["items"][0]["id"], "i1")
        self.assertEqual(L["waiting"], 4)
        self.assertTrue(reflect.decide("i1", "ok")["ok"])
        self.assertEqual(M.read("iris-notes")["lines"][0]["text"], "My test phone is the S24+")
        self.assertEqual(reflect.listing()["waiting"], 3)
        self.assertTrue(reflect.undo("i1")["ok"])
        self.assertFalse(reflect.remember("  ")["ok"])

    def test_snapshot_drops_sensitive_and_counts_waiting(self):
        from ailab import mind
        now.add("Took my medication at noon", "iris")
        snap = mind.snapshot()
        texts = [r["text"] for r in snap["now"]]
        self.assertNotIn("Took my medication at noon", texts)
        self.assertIn("Grok research stuck at step 2", texts)
        self.assertEqual(snap["waiting"], 3)
        self.assertIn("always", snap)

    def test_voice_review_asks_duplicates_first(self):
        q = M.questions(5)
        self.assertEqual(q[0]["id"], "a#1")
        self.assertIn("Duplicate", q[0]["ask"])

    def test_rolled_off_now_rows_are_archived(self):
        with now._lock():
            rows = now._read()
            rows[0]["at"] = time.time() - 30 * 86400
            now._save(rows)
        arch = (config.mind_home() / "mind" / "now-archive.jsonl").read_text()
        self.assertIn(self.r1["id"], arch)


if __name__ == "__main__":
    unittest.main()

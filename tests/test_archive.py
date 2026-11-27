"""🗄 shared Mind M4 (2026-11-27): one FTS5 index over handoffs/plans + Iris/Lab chats; updates itself; hosted = docs only."""
from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from ailab import archive, mind


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.root = t / "home"
        (self.root / "hermes/docs/archive").mkdir(parents=True)
        (self.root / "ailab/docs").mkdir(parents=True)
        (self.root / "hermes-data/research_chat/chats").mkdir(parents=True)
        self.env = mock.patch.dict(os.environ, {"AILAB_HOME": str(t / "lab"), "AILAB_ARCHIVE_ROOT": str(self.root)})
        self.env.start()
        (self.root / "hermes/docs/HANDOFF_2026-11-26_kairos-K2.md").write_text(
            "# Kairos K2\n\n## Built\nThe disk guard holds new background jobs when the main drive is under 40 GB free.\n\n"
            "## Left\nArm it after a week of shadow mode.\n")
        (self.root / "hermes/docs/archive/HANDOFF_old.md").write_text("# Old\nThe disk guard was 10 GB (superseded).\n")
        (self.root / "ailab/docs/HANDOFF_2026-11-22_pidima.md").write_text("# Pidima\nOwn run-and-jump game; SMB1R needed a ROM.\n")
        (self.root / "hermes-data/research_chat/chats/c-1.json").write_text(json.dumps({"title": "Silver", "messages": [
            {"role": "user", "content": "what did my therapist say about the disk guard"},
            {"role": "assistant", "content": "That isn't in your notes."},
            {"role": "user", "content": "PSLV physical premium today"}, {"role": "assistant", "content": "About 4%."}]}))
        cd = Path(t / "lab/chats/x1")
        cd.mkdir(parents=True)
        (cd / "chat.json").write_text(json.dumps({"title": "Calmer Lab", "turns": [{"user": "make the disk guard calmer", "text": "Done."}]}))

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()


class Index(Base):
    def test_finds_docs_and_skips_the_archive_folder(self):
        hits = archive.search("disk guard 40 GB", "local")
        files = [h["file"] for h in hits]
        self.assertEqual(files[0], "HANDOFF_2026-11-26_kairos-K2.md")
        self.assertNotIn("HANDOFF_old.md", files)
        self.assertIn("«", hits[0]["snippet"])
        self.assertEqual(archive.search("Pidima", "cloud")[0]["file"], "HANDOFF_2026-11-22_pidima.md")

    def test_local_sees_chats_hosted_never(self):
        local = {h["kind"] for h in archive.search("disk guard", "local", 10)}
        self.assertEqual(local, {"docs", "iris-chat", "lab-chat"})
        hosted = archive.search("disk guard", "cloud", 10)
        self.assertEqual({h["kind"] for h in hosted}, {"docs"})
        self.assertEqual(archive.search("PSLV physical premium", "cloud"), [])
        self.assertTrue(archive.search("PSLV physical premium", "local"))

    def test_updates_itself(self):
        self.assertEqual(archive.refresh()["files"], 4)
        self.assertEqual(archive.refresh()["changed"], 0)
        f = self.root / "ailab/docs/HANDOFF_2026-11-27_mind.md"
        f.write_text("# Mind\nObservational memory, constitution lines need a tap.\n")
        self.assertEqual(archive.search("constitution tap", "cloud")[0]["file"], f.name)
        f.unlink()
        self.assertEqual(archive.search("constitution tap", "cloud"), [])
        self.assertEqual(archive.search("the and for", "local"), [])     # only filler words → nothing

    def test_long_doc_is_split(self):
        (self.root / "hermes/docs/BIG.md").write_text("# Big\n" + ("filler words here " * 400) + "\nneedle phrase zebra\n")
        h = archive.search("zebra", "local")
        self.assertEqual(h[0]["file"], "BIG.md")
        self.assertLessEqual(len(h[0]["snippet"]), archive.SNIP)


class Wired(Base):
    def test_mind_search_route_and_agent_hint(self):
        self.assertEqual(mind.search("Pidima", "cloud")["hits"][0]["kind"], "docs")
        self.assertIn('"search":"WORDS"', mind.always_block("local", tool=True)[0] or mind.OPEN_HINT)
        from ailab import config, server
        app = server.App(config.load({"flags": {"memory": True}}))
        c, d = app.mind_get({"search": ["disk guard"], "audience": ["local"], "limit": ["3"]})
        self.assertEqual(c, 200)
        self.assertLessEqual(len(d["hits"]), 3)
        c, d = app.mind_get({"search": ["disk guard"]})
        self.assertEqual({h["kind"] for h in d["hits"]}, {"docs"})


if __name__ == "__main__":
    unittest.main()

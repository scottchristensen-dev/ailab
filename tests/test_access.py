"""📂 Folder access (2026-11-28): grants, read vs read+write, tap gates for change/delete, trash, refusals."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ailab import access, agent, repos, review


class Access(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        for d in ("art", "notes", "erasmus/cfg", ".ssh", "proj", "ailab"):
            (self.home / d).mkdir(parents=True)
        (self.home / "art" / "a.txt").write_text("hello\n")
        (self.home / "notes" / "old.txt").write_text("old\n")
        os.symlink(self.home / "art", self.home / "artlink")
        p = mock.patch.object(Path, "home", return_value=self.home)
        p.start()
        self.addCleanup(p.stop)
        e = mock.patch.dict(os.environ, {"AILAB_HOME": str(self.home / ".config/ailab")})
        e.start()
        self.addCleanup(e.stop)
        self.cfg = {"repos": {"ailab": str(self.home / "ailab")}}
        self.proj = self.home / "proj"

    def _run(self):
        r = agent.Run.__new__(agent.Run)
        r.cfg, r.root, r.project, r.id, r.is_lane = self.cfg, self.proj, {"id": "scratch"}, "run1", False
        return r

    def _guard(self):
        return mock.patch("ailab.guardlink.guarded", return_value={"ailab": self.home / "ailab"})

    def test_refuses_home_dot_links_guarded_and_missing(self):
        with self._guard():
            for bad in ("~", "~/.ssh", "~/artlink", "~/ailab", "~/nope", "/etc", ""):
                with self.assertRaises(access.AccessError, msg=bad):
                    access.add(bad, "read", self.cfg)

    def test_grant_joins_linked_and_erasmus_stays_read(self):
        with self._guard():
            g = access.add("~/art", "readwrite", self.cfg)
            e = access.add("~/erasmus/cfg", "readwrite", self.cfg)
            with self.assertRaises(access.AccessError):
                access.add("~/art", "read", self.cfg)                 # already shared
            with self.assertRaises(access.AccessError):
                access.set_mode(e["name"], "readwrite")
        self.assertEqual(g["name"], "art")
        self.assertEqual(e["mode"], "read")
        self.assertIn("art", repos.linked(self.cfg))
        self.assertEqual(access.mode_of("art"), "readwrite")
        access.remove("art")
        self.assertNotIn("art", repos.linked(self.cfg))
        self.assertEqual([x["action"] for x in access.recent()][:2], ["revoke", "grant"])

    def test_read_only_can_look_not_change(self):
        with self._guard():
            access.add("~/art", "read", self.cfg)
        r = self._run()
        self.assertEqual(r._repo({"repo": "art", "do": "pull", "paths": ["a.txt"]})["copied"], ["repos/art/a.txt"])
        for do in ("propose", "write", "delete"):
            out = r._repo({"repo": "art", "do": do, "paths": ["a.txt"], "plain": {"what": "x", "where": "y"}})
            self.assertIn("read only", out["error"])
        self.assertEqual((self.home / "art" / "a.txt").read_text(), "hello\n")

    def test_readwrite_new_goes_in_existing_and_delete_are_held(self):
        with self._guard():
            access.add("~/notes", "readwrite", self.cfg)
        held = []
        with mock.patch.object(agent, "hold_for_approval", side_effect=lambda *a, **k: held.append((a, k)) or {"id": f"H{len(held)}"}), \
             mock.patch.object(agent, "approvals", return_value=[]):
            r = self._run()
            (self.proj / "repos/notes/sub").mkdir(parents=True)
            (self.proj / "repos/notes/sub/new.md").write_text("new\n")
            (self.proj / "repos/notes/old.txt").write_text("changed\n")
            out = r._repo({"repo": "notes", "do": "write", "paths": ["sub/new.md", "old.txt"]})
            dl = r._repo({"repo": "notes", "do": "delete", "paths": ["old.txt", "../art/a.txt"]})
        self.assertEqual((self.home / "notes/sub/new.md").read_text(), "new\n")      # new → straight in
        self.assertEqual((self.home / "notes/old.txt").read_text(), "old\n")         # existing → held
        self.assertEqual([p["path"] for p in out["proposed"]], ["old.txt"])
        self.assertEqual(held[1][1]["kind"], "delete")
        self.assertEqual(len(dl["held"]), 1)
        self.assertEqual(len(dl["skipped"]), 1)
        self.assertTrue((self.home / "notes/old.txt").exists())                       # nothing deleted yet

    def test_code_link_cannot_write_or_delete(self):
        out = self._run()._repo({"repo": "ailab", "do": "delete", "paths": ["x.py"]})
        self.assertIn("read + write", out["error"])

    def test_tapped_delete_goes_to_trash(self):
        with self._guard():
            access.add("~/notes", "readwrite", self.cfg)
        t = self.home / "notes/old.txt"
        item = agent.hold_for_approval("scratch", "run1", str(t), "", plain={"what": "d", "where": "n"},
                                       base=__import__("hashlib").sha256(t.read_bytes()).hexdigest(), kind="delete")
        with self._guard(), mock.patch.object(review.config, "load", return_value=self.cfg):
            with self.assertRaises(review.ReviewError):            # 2026-11-29: delete cards take "delete", not "apply"
                review.apply(item["id"], __import__("hashlib").sha256(b"").hexdigest(), review.APPLY_WORD)
            r = review.apply(item["id"], __import__("hashlib").sha256(b"").hexdigest(), review.DELETE_WORD)
        self.assertTrue(r["deleted"])
        self.assertFalse(t.exists())
        self.assertEqual(Path(r["backup"]).read_text(), "old\n")
        self.assertEqual(access.prune(now=__import__("time").time() + 31 * 86400), 1)


if __name__ == "__main__":
    unittest.main()

"""📁 Save it for me (2026-11-28): Guided saves the build prompt where the build command reads it."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ailab import access, guided_save as GS


class GuidedSave(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        (self.home / "notes").mkdir()
        (self.home / "other").mkdir()
        os.symlink(self.home / "other", self.home / "notes" / "link")
        p = mock.patch.object(Path, "home", return_value=self.home)
        p.start()
        self.addCleanup(p.stop)
        e = mock.patch.dict(os.environ, {"AILAB_HOME": str(self.home / ".config/ailab")})
        e.start()
        self.addCleanup(e.stop)

    def test_makes_tasks_folder_and_saves(self):
        r = GS.save("~/hermes-forge/tasks/drm-widevine.md", "# prompt\n")
        self.assertTrue(r["made_folder"])
        self.assertEqual((self.home / "hermes-forge/tasks/drm-widevine.md").read_text(), "# prompt\n")
        self.assertTrue(GS.save("~/hermes-forge/tasks/drm-widevine.md", "# prompt\n")["same"])
        r2 = GS.save("~/hermes-forge/tasks/drm-widevine.md", "# v2\n")
        self.assertEqual(Path(r2["backup"]).read_text(), "# prompt\n")
        self.assertEqual(access.recent()[0]["action"], "guided_save")

    def test_refuses_outside_dot_link_binary_secret_empty(self):
        for path, text in (("~/notes/x.md", "a"), ("~/hermes-forge/.x/y.md", "a"), ("~/hermes-forge/tasks/x.exe", "a"),
                           ("/etc/x.md", "a"), ("~/hermes-forge/tasks/../x.md", "a"), ("~/hermes-forge/tasks/k.md", ""),
                           ("~/hermes-forge/tasks/k.md", 'TOKEN = "sk-ant-api03-' + "a" * 40 + '"')):
            with self.assertRaises(GS.SaveError, msg=path):
                GS.save(path, text)

    def test_shared_readwrite_folder_allowed_but_not_through_link(self):
        with mock.patch("ailab.guardlink.guarded", return_value={}):
            access.add("~/notes", "readwrite", {"repos": {}})
        GS.save("~/notes/sub/plan.md", "hi")
        self.assertEqual((self.home / "notes/sub/plan.md").read_text(), "hi")
        with self.assertRaises(GS.SaveError):
            GS.save("~/notes/link/x.md", "hi")


if __name__ == "__main__":
    unittest.main()

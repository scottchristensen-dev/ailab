"""🌳 MASTER P7 M4 — each Lab chat works in its own worktree (fake wt module; no real git worktrees)."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from ailab import labchat as LC


class FakeW:
    MAIN_BRANCH = "master"

    class WorktreeError(Exception):
        pass

    def __init__(self, fail_open=(), merge_says=None):
        self.calls, self.fail_open, self.merge_says = [], set(fail_open), merge_says or {}

    def open_(self, repo, name, kind):
        self.calls.append(("open", repo, name, kind))
        if repo in self.fail_open:
            raise self.WorktreeError("disk full")
        return Path(f"/wt/{repo}-{name}")

    def git(self, repo, name, args, kind, timeout=60):
        self.calls.append(("git", repo, tuple(args)))

    def merge(self, repo, name, kind):
        self.calls.append(("merge", repo, name, kind))
        m = self.merge_says.get(repo)
        if m:
            raise self.WorktreeError(m)
        return {"ok": True, "files": 2}

    def branch_of(self, name, kind):
        return f"{kind}/{name}"


class T(unittest.TestCase):
    def test_name_is_safe(self):
        self.assertEqual(LC.wt_name("Abc_12/x"), "chat-abc-12-x")

    def test_trees_open_and_catch_up(self):
        W = FakeW()
        t = LC.chat_trees(None, {"id": "c1"}, W=W)
        self.assertEqual(t, {"ailab": "/wt/ailab-chat-c1", "hermes": "/wt/hermes-chat-c1"})
        self.assertIn(("git", "ailab", ("merge", "--ff-only", "--quiet", "master")), W.calls)
        self.assertTrue(all(c[3] == "lab" for c in W.calls if c[0] == "open"))

    def test_no_ailab_tree_falls_back(self):
        t = LC.chat_trees(None, {"id": "c1"}, W=FakeW(fail_open={"ailab"}))
        self.assertNotIn("ailab", t)
        self.assertIn("disk full", t["errors"][0])

    def test_cmd_uses_trees(self):
        trees = {"ailab": "/wt/a", "hermes": "/wt/h"}
        with mock.patch("ailab.now.pics", lambda: Path("/nonexistent-pics")):
            with mock.patch.object(Path, "is_dir", lambda self: True):
                cmd = LC.cc_cmd({"cc_session": ""}, "hi", "/bin/claude", trees)
        dirs = [cmd[i + 1] for i, x in enumerate(cmd) if x == "--add-dir"]
        self.assertIn("/wt/h", dirs)
        self.assertNotIn(str(Path.home() / "hermes"), dirs)
        self.assertIn("own git worktree", cmd[cmd.index("--append-system-prompt") + 1])

    def test_merge_notes(self):
        W = FakeW(merge_says={"hermes": "Nothing to merge: lab/chat-c1 has no changes beyond master."})
        n = LC.merge_trees({"id": "c1"}, {"ailab": "/a", "hermes": "/h"}, W=W)
        self.assertEqual(n, ["🔀 ailab: 2 file(s) merged into master"])
        W = FakeW(merge_says={"ailab": "Merge stopped (conflict?) and was rolled back"})
        n = LC.merge_trees({"id": "c1"}, {"ailab": "/a"}, W=W)
        self.assertTrue(n[0].startswith("⚠ ailab: not merged") and "lab/chat-c1" in n[0])

    def test_off_by_flag(self):
        self.assertFalse(LC.trees_on(SimpleNamespace(cfg={"flags": {"chat_worktree": False}})))
        self.assertEqual(LC.chat_trees(SimpleNamespace(cfg={"flags": {"chat_worktree": False}}), {"id": "c1"}), {})


if __name__ == "__main__":
    unittest.main()

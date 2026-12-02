"""⏪ Lab upgrade U3.1 (2026-12-01): save points in a hidden git outside the project; go back to any of them."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from ailab import agent, checkpoint, config, preview, store
from tests.test_agent import Base, Brain, act
from tests.test_server import Srv


class Points(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        self.root = Path(self.tmp.name) / "site"
        self.root.mkdir()

    def tearDown(self):
        os.environ.pop("AILAB_HOME", None)
        self.tmp.cleanup()

    def test_save_change_go_back(self):
        (self.root / "a.txt").write_text("one")
        s1 = checkpoint.save(self.root, "p", "first")
        self.assertTrue(s1)
        self.assertEqual(checkpoint.save(self.root, "p", "same again"), s1)          # nothing changed → no new point
        (self.root / "a.txt").write_text("two")
        (self.root / "new.txt").write_text("added later")
        s2 = checkpoint.save(self.root, "p", "second")
        self.assertNotEqual(s1, s2)
        out = checkpoint.go_back(self.root, "p", s1)
        self.assertEqual((self.root / "a.txt").read_text(), "one")
        self.assertFalse((self.root / "new.txt").exists())                           # added after the point → gone
        checkpoint.go_back(self.root, "p", out["undo_with"])                         # … and going back is undoable
        self.assertEqual((self.root / "a.txt").read_text(), "two")
        self.assertTrue((self.root / "new.txt").exists())
        msgs = [x["msg"] for x in checkpoint.points("p")]
        self.assertEqual(out["undo_with"], s2)                                       # "now" was already point 2 — no duplicate
        self.assertEqual(msgs, [f"⏪ went back to {s2[:7]}", f"⏪ went back to {s1[:7]}", "second", "first"])

    def test_outside_the_project_and_its_own_git_untouched(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / "repos" / "x").mkdir(parents=True)
        (self.root / "repos" / "x" / "code.py").write_text("linked")
        (self.root / "a.txt").write_text("one")
        checkpoint.save(self.root, "p", "first")
        self.assertTrue((config.home() / "projects" / "p" / "savepoints.git" / "HEAD").is_file())
        self.assertEqual(subprocess.run(["git", "-C", str(self.root), "rev-list", "--all"], capture_output=True, text=True).stdout, "")
        files = subprocess.run(["git", f"--git-dir={checkpoint.gitdir('p')}", "ls-tree", "-r", "--name-only", "HEAD"],
                               capture_output=True, text=True).stdout.split()
        self.assertEqual(files, ["a.txt"])                                            # repos/ and .git left out

    def test_bad_point_refused(self):
        (self.root / "a.txt").write_text("one")
        checkpoint.save(self.root, "p", "first")
        for bad in ("", "zzz", "../x", "1234567890abcdef1234"):
            with self.assertRaises(ValueError):
                checkpoint.go_back(self.root, "p", bad)

    def test_never_raises_on_save(self):
        self.assertEqual(checkpoint.save(self.root / "missing", "p", "x"), "")


class InARun(Base):
    def test_run_takes_a_point_before_and_after_each_change(self):
        r = self.run_agent(Brain([act(action="write", path="notes.txt", content="hello", why="w"),
                                  act(action="edit", path="notes.txt", find="hello", replace="hi", why="e"),
                                  act(action="run", cmd="grep -c hi notes.txt", why="check"),
                                  act(action="done", summary="ok")]))
        self.assertTrue(r.save_start)
        saves = [s.get("save") for s in r.steps if s.get("action") in ("write", "edit")]
        self.assertEqual(len(saves), 2)
        self.assertTrue(all(saves) and saves[0] != saves[1])
        self.assertEqual(r.view()["save_start"], r.save_start)
        checkpoint.go_back(r.root, "scratch", r.save_start)
        self.assertFalse((r.root / "notes.txt").exists())


class Routes(Srv):
    flags = {"router": False, "agent": True}

    def test_saves_and_goback(self):
        root = preview.ensure_site("scratch").resolve()
        s1 = checkpoint.save(root, "scratch", "first")
        (root / "zz.txt").write_text("later")
        checkpoint.save(root, "scratch", "second")
        code, d, _ = self.req("/api/agent/saves?project=scratch")
        self.assertEqual((code, d["ok"]), (200, True))
        self.assertEqual(d["points"][1]["sha"][:7], s1[:7])
        code, d, _ = self.req("/api/agent/goback", {"project": "scratch", "sha": s1})
        self.assertTrue(d["ok"], d)
        self.assertFalse((root / "zz.txt").exists())
        code, d, _ = self.req("/api/agent/goback", {"project": "scratch", "sha": "nothex!"})
        self.assertEqual(code, 400)


def test_page_has_the_buttons():
    from tests._web import workbench
    w = workbench()
    assert "⏪ Back to here" in w and "⏪ Before this run" in w and "/api/agent/goback" in w
    assert "navNote(`⏪ Back to ${words}." in w                                   # confirmation survives the repaint
    assert "⏪ Tap again to go back" in w and "confirm(`Put the whole project" not in w     # two taps, no pop-up

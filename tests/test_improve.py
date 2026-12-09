"""🛠 Improve the Lab (Scott 2026-11-26): one tap starts a build session on the Lab's own code."""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from ailab import config, improve as IM
from tests.test_server import Srv


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.repo = Path(self.tmp.name) / "repo"
        (self.repo / "docs").mkdir(parents=True)
        (self.repo / "tools").mkdir()
        self.p = [mock.patch.dict(os.environ, {"AILAB_HOME": str(self.home)}),
                  mock.patch.object(IM, "repo", lambda: self.repo),
                  mock.patch.object(IM, "_git", lambda *a: "")]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()


class Starter(Base):
    def test_starter_carries_state_rules_and_finish(self):
        (self.repo / "docs" / "HANDOFF_2026-11-25_x.md").write_text("did things\ncontinue: continue x from the 2026-11-25 handoff\n")
        t = IM.starter("make the Make pane calmer", "screen")
        for must in ("make the Make pane calmer", "## Module 0", "HANDOFF_2026-11-25_x.md",
                     "continue x from the 2026-11-25 handoff", "safe_restart.sh ailab",
                     "Would you like me to proceed with the final build based on this outline?",
                     "fenced `night` block", "fenced `craft` block", "never `git add -A`",
                     "continue: continue make-the-make-pane-calmer from the"):
            self.assertIn(must, t)

    def test_empty_ask_tells_claude_to_ask_with_a_menu(self):
        self.assertIn("numbered single-digit menu", IM.starter("", "copy"))

    def test_lab_starter_routes_changes_through_review(self):
        t = IM.starter("x", "lab")
        self.assertIn("Review", t)
        self.assertIn("🛡 Guard", t)

    def test_continue_line_forms(self):
        self.assertEqual(IM.continue_line("x\n**continue:** `continue foo from the 2026-11-26 handoff`\n"),
                         "continue foo from the 2026-11-26 handoff")
        self.assertEqual(IM.continue_line("paste `continue bar from HANDOFF_x.md` next"), "continue bar from HANDOFF_x.md")
        self.assertEqual(IM.continue_line("nothing here"), "")


class Sessions(Base):
    def test_new_saves_session_and_prompt_with_night_anchor(self):
        s = IM.new("calmer page", "night")
        self.assertTrue(Path(s["prompt_file"]).is_file())
        self.assertIn("## Module 0", Path(s["prompt_file"]).read_text())
        self.assertEqual(IM.get(s["id"])["ask"], "calmer page")
        self.assertEqual(IM.listing()[0]["id"], s["id"])

    def test_refuses_bad_who_long_ask_and_bad_id(self):
        with self.assertRaises(IM.ImproveError):
            IM.new("x", "robot")
        with self.assertRaises(IM.ImproveError):
            IM.new("x" * (IM.MAX_ASK + 1), "copy")
        with self.assertRaises(IM.ImproveError):
            IM.get("../etc")

    def test_progress_picks_up_a_new_handoff_and_its_continue_line(self):
        s = IM.new("x", "screen")
        old = self.repo / "docs" / "HANDOFF_2026-11-01_old.md"
        old.write_text("continue: continue old from the 2026-11-01 handoff")
        os.utime(old, (time.time() - 9999, time.time() - 9999))
        self.assertEqual(IM.progress(s)["continue"], "")
        (self.repo / "docs" / "HANDOFF_2026-11-26_x.md").write_text("continue: continue x from the 2026-11-26 handoff")
        self.assertEqual(IM.progress(s)["continue"], "continue x from the 2026-11-26 handoff")

    def test_progress_maps_a_lab_plan(self):
        s = IM.new("x", "lab")
        rv = {"state": "running", "stage": {"icon": "✏️", "text": "Changing a.py"},
              "plan": [{"name": "M1", "status": "done"}, {"name": "M2", "status": "doing"}, {"name": "M3", "status": "left"}]}
        p = IM.progress(s, rv)
        self.assertEqual((p["done"], p["doing"], p["left"]), (["M1"], ["M2"], ["M3"]))
        self.assertEqual(p["stage"], "✏️ Changing a.py")

    def test_wrap_lab_writes_handoff_with_tail_and_continue(self):
        s = IM.new("calmer page", "lab")
        rv = {"state": "capped", "usd": 0.12, "provider": "openrouter", "model": "m",
              "plan": [{"name": "M1", "status": "done"}, {"name": "M2", "status": "left"}]}
        s = IM.wrap_lab(s, rv)
        t = Path(s["handoff"]).read_text()
        self.assertIn("```night", t)
        self.assertIn("✅ M1", t)
        self.assertIn("⏳ M2", t)
        self.assertTrue(t.rstrip().endswith("handoff"))
        self.assertEqual(IM.progress(s)["continue"], s["continue"])


class Launch(Base):
    def run_code(self, code):
        (self.repo / "tools" / "ailab-session.sh").write_text("#!/bin/sh\n")

        class P:
            def __init__(self, *a, **k):
                pass

            def wait(self, timeout=None):
                if code is None:
                    raise subprocess.TimeoutExpired("x", timeout)
                return code
        return IM.launch_screen(self.home / "p.md", runner=P)

    def test_codes_become_plain_words(self):
        self.home.mkdir(parents=True, exist_ok=True)
        self.assertEqual(self.run_code(0), (True, "Opened on gandalf's screen."))
        self.assertTrue(self.run_code(None)[0])
        self.assertIn("isn't installed", self.run_code(3)[1])
        self.assertIn("signed in", self.run_code(4)[1])
        self.assertFalse(self.run_code(5)[0])

    def test_missing_helper(self):
        self.assertFalse(IM.launch_screen(self.home / "p.md")[0])

    def test_real_helper_is_valid_bash(self):
        sh = config.REPO / "tools" / "ailab-session.sh"
        self.assertEqual(subprocess.run(["bash", "-n", str(sh)]).returncode, 0)


class Api(Srv):
    flags = {"agent": False}

    def test_page_and_state(self):
        code, html, _ = self.req("/improve")
        self.assertEqual(code, 200)
        for must in ("🛠 Improve the Lab", 'id="theme"', "localStorage", "try {", "/api/improve/start"):
            self.assertIn(must, html)
        # self-contained except the two shared Lab files (term-mode, chat-sidebar — 2026-11-28)
        srcs = re.findall(r'<script[^>]+src="([^"?]+)', html)
        self.assertEqual([x for x in srcs if x not in ("/term-mode.js", "/chat-sidebar.js", "/work-tabs.js", "/lab-lightbox.js", "/lab-nav.js")], [])
        code, j, _ = self.req("/api/improve")
        self.assertTrue(j["ok"])
        self.assertEqual(set(j["who"]), {"lab", "screen", "night", "copy"})
        code, html, _ = self.req("/home")                          # ✦ one-box home (/ is the 🖥 Desk since 2026-12-05)
        self.assertIn('href="/improve"', html)
        self.assertIn("'/improve'", self.req("/desk.js")[1])        # 🖥 Desk ☰ reaches it too

    def test_copy_session_and_lab_needs_an_ask(self):
        code, j, _ = self.req("/api/improve/start", {"ask": "calmer", "who": "copy"})
        self.assertTrue(j["ok"])
        self.assertIn("calmer", j["session"]["prompt"])
        code, g, _ = self.req("/api/improve?id=" + j["session"]["id"])
        self.assertEqual(g["session"]["status"], "copied")
        code, j, _ = self.req("/api/improve/start", {"ask": "", "who": "lab", "provider": "x"})
        self.assertEqual(code, 400)
        code, j, _ = self.req("/api/improve/start", {"ask": "x", "who": "lab"})
        self.assertEqual(code, 400)
        self.assertIn("model", j["message"])

    def test_wrap_on_non_lab_session_says_it_writes_its_own(self):
        code, j, _ = self.req("/api/improve/start", {"ask": "x", "who": "copy"})
        code, w, _ = self.req("/api/improve/wrap", {"id": j["session"]["id"]})
        self.assertFalse(w["ok"])


if __name__ == "__main__":
    unittest.main()

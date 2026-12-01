"""🔍📄 Lab upgrade U3.2/U3.3 (2026-12-01): the run's plan file, and a second look by another model when a build says done."""
from __future__ import annotations

import json
import os
import time

from ailab import codecheck
from ailab.providers.base import ChatResult
from tests.test_agent import Base, Brain, act


class Reviewer(Brain):
    """The builder's replies as usual; the 'ollama' call is the second look."""
    def __init__(self, replies, look):
        super().__init__(replies)
        self.look, self.looks = look, 0

    def chat(self, project, prov, model, msgs, max_tokens=1024, cap_usd=None, task=""):
        if prov == "ollama" and task == "second look":
            self.looks += 1
            assert "PLAN" in msgs[-1]["content"] and "DIFF" in msgs[-1]["content"]
            if isinstance(self.look, Exception):
                raise self.look
            return ChatResult(self.look, "ollama", model, 10, 10, 0.0)
        return super().chat(project, prov, model, msgs, max_tokens, cap_usd, task)


def _wait(r, s=5):
    end = time.time() + s
    while (r.review or {}).get("state") == "checking" and time.time() < end:
        time.sleep(0.05)


BUILD = [act(action="write", path="notes.txt", content="hello", why="w"),
         act(action="run", cmd="grep -c hello notes.txt", why="check"),
         act(action="done", summary="ok")]


class Look(Base):
    def setUp(self):
        super().setUp()
        self._off = os.environ.pop("AILAB_REVIEW_OFF", None)

    def tearDown(self):
        if self._off is not None:
            os.environ["AILAB_REVIEW_OFF"] = self._off
        super().tearDown()

    def test_gaps_shown_then_fix_runs_again(self):
        brain = Reviewer(BUILD + [act(action="edit", path="notes.txt", find="hello", replace="hello world", why="fix"),
                                  act(action="run", cmd="grep -c world notes.txt", why="check"), act(action="done", summary="fixed")],
                         json.dumps({"ok": False, "gaps": ["The page has no title."]}))
        r = self.run_agent(brain)
        _wait(r)
        self.assertEqual(r.review["state"], "gaps")
        self.assertEqual(r.view()["review"]["gaps"], ["The page has no title."])
        plan = codecheck.plan_file(r).read_text()
        self.assertIn("## Goal", plan) and self.assertIn("step 1: write notes.txt", plan)
        self.assertIn("## Second look found", plan)
        r.review_fix()
        self.assertEqual(r.state, "running")
        self.assertIn("The page has no title.", r.msgs[-1]["content"])
        r.loop()
        _wait(r)
        self.assertEqual(r.state, "done")
        self.assertEqual((r.root / "notes.txt").read_text(), "hello world")
        self.assertEqual(brain.looks, 2)                                       # looked again after the fix

    def test_clear_and_accept(self):
        r = self.run_agent(Reviewer(BUILD, '{"ok": true, "gaps": []}'))
        _wait(r)
        self.assertEqual(r.review["state"], "clear")
        with self.assertRaises(ValueError):
            r.review_accept()                                                  # nothing to accept

    def test_reviewer_down_never_holds_the_build(self):
        r = self.run_agent(Reviewer(BUILD, ConnectionError("ollama down")))
        _wait(r)
        self.assertEqual((r.state, r.review["state"]), ("done", "skipped"))
        r2 = self.run_agent(Reviewer(BUILD, "I think it is fine!"))            # unreadable → skipped, not a verdict
        _wait(r2)
        self.assertEqual(r2.review["state"], "skipped")

    def test_no_change_no_look(self):
        r = self.run_agent(Reviewer([act(action="run", cmd="true", why="x"), act(action="done", summary="nothing to do")], "{}"))
        self.assertIsNone(r.review)


def test_parse():
    assert codecheck._parse('x {"ok": false, "gaps": ["a", "", "b"]} y') == {"ok": False, "gaps": ["a", "b"]}
    assert codecheck._parse('{"ok": true, "gaps": ["oops"]}') == {"ok": False, "gaps": ["oops"]}   # gaps win
    assert codecheck._parse("no json") is None and codecheck._parse('{"gaps": []}') is None


def test_page_has_the_card():
    from tests._web import workbench
    w = workbench()
    assert "🔍 Second look" in w and "⭐ Fix these" in w and "✓ Accept anyway" in w and "/api/agent/lookfix" in w
    assert 'run.review.state === "checking"' in w                              # keeps asking while the look runs

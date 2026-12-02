"""🔼 Step-up in Lab runs (2026-12-02): unreadable replies or 'done' without proof climb to the ladder's next model;
Scott's 🔼 tap climbs and picks the conversation up; at most MAX_CLIMBS on its own; finished runs feed the record."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from ailab import agent, config, stepup
from tests.test_agent import Base, Brain, act


class FakeLD:
    def __init__(self, ladder):
        self.ladder, self.climbs, self.recs = ladder, [], []

    def find(self, provider, model):
        for st in self.ladder:
            if model in st:
                return "slot", st
        return "", [model]

    def log_climb(self, *a, **k):
        self.climbs.append(a)

    def record(self, model, ok):
        self.recs.append((model, ok))


class StepUp(Base):
    def setUp(self):
        super().setUp()
        self.ld = FakeLD([["m", "m-up", "m-top"]])
        self._old = stepup._ld
        stepup._ld = lambda: self.ld

    def tearDown(self):
        stepup._ld = self._old
        super().tearDown()

    def test_unreadable_replies_climb_then_finish(self):
        class B(Brain):
            def chat(s, project, prov, model, msgs, max_tokens=1024, cap_usd=None, task=""):
                s.models = getattr(s, "models", []) + [model]
                return super().chat(project, prov, model, msgs, max_tokens, cap_usd, task)
        b = B(["nope"] * agent.BAD_ROW_MAX + [act(action="done", summary="ok")])
        r = self.run_agent(b)
        self.assertEqual(r.state, "done", r.why)
        self.assertEqual(r.model, "m-up")
        self.assertEqual(b.models[-1], "m-up")
        self.assertIn("climb", [s["action"] for s in r.steps])
        self.assertEqual(self.ld.recs[-1], ("m-up", True))

    def test_climbs_stop_at_the_top(self):
        r = self.run_agent(Brain(["nope"]))
        self.assertEqual(r.state, "failed")
        self.assertEqual((r.model, r.climbs), ("m-top", 2))
        self.assertEqual(self.ld.recs[-1], ("m-top", False))

    def test_no_ladder_behaves_as_before(self):
        self.ld.ladder = []
        r = self.run_agent(Brain(["nope"]))
        self.assertEqual((r.state, r.model), ("failed", "m"))
        self.assertNotIn("climb", [s["action"] for s in r.steps])

    def test_scott_tap_picks_up_an_ended_run(self):
        r = self.run_agent(Brain([act(action="list")]), agent_step_cap=2)
        self.assertEqual(r.state, "capped")
        self.assertTrue(r.step_up())
        self.assertEqual((r.state, r.model), ("running", "m-up"))
        self.assertIn("stronger model", r.msgs[-1]["content"])
        self.assertEqual(r.view()["step_up_to"], "m-top")
        r.model = "m-top"
        with self.assertRaises(ValueError):
            r.step_up()


if __name__ == "__main__":
    unittest.main()

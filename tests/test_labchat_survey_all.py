"""🌐 MASTER P2: "survey everything" typed in the Lab 💬 chat runs Hermes's everything-survey (no model, no launch)."""
from __future__ import annotations

from unittest import mock

from ailab import brains as BR, labchat as LC

from tests.test_labchat import Base

OUT = {"at": "2026-11-29 20:00", "days": 7, "counts": {"fix": 2, "in_progress": 3, "left": 1, "decide": 1, "built": 9},
       "changes": {"first": False, "since": "2026-11-29 19:00", "new": [{}], "moved": [], "gone": [{}, {}]},
       "projects": [{"label": "🌈 Iris", "counts": {"fix": 2, "in_progress": 3, "left": 1},
                     "modules": [{"name": "Iris voice", "counts": {"fix": 1}}, {"name": "Quiet", "counts": {"fix": 0}}]}],
       "waiting": [{"project": "iris", "module": "voice", "text": "Keep the wake clips?"}],
       "plan": [{"n": 1, "text": "Stream the first sentence", "project": "iris", "module_name": "Iris voice"}]}


class SurveyAll(Base):
    def test_phrase_runs_survey_not_claude(self):
        calls = []

        def fake_call(method, sub, query=None, body=None):
            calls.append((method, sub, body or query))
            if sub == "survey":
                return 200, {"ok": True, "job": "sv1"}
            return 200, {"ok": True, "state": "done", "out": OUT}
        c = LC.new(BR.find(self.app.lab, "cc"))
        launched = mock.Mock()
        with mock.patch("threading.Thread") as th:
            LC.send(self.app, c["id"], "🌐 survey everything", launcher=launched)
            target, args = th.call_args.kwargs["target"], th.call_args.kwargs["args"]
        self.assertIs(target, LC._survey_turn)
        launched.assert_not_called()
        LC._survey_turn(*args, call=fake_call)
        t = LC.load(c["id"])["turns"][-1]
        self.assertEqual(t["state"], "done")
        self.assertIn("✋ Waiting on you", t["text"])
        self.assertIn("1. Stream the first sentence", t["text"])
        self.assertIn("Iris voice", t["text"])
        self.assertNotIn("Quiet", t["text"])
        self.assertEqual(calls[0], ("POST", "survey", {"everything": True}))

    def test_error_is_shown(self):
        c = LC.new(BR.find(self.app.lab, "cc"))
        with mock.patch("threading.Thread"):
            LC.send(self.app, c["id"], "survey everything", launcher=mock.Mock())
        LC._survey_turn(c["id"], 1, call=lambda *a, **k: (502, {"ok": False, "error": "Can't reach Iris"}))
        t = LC.load(c["id"])["turns"][-1]
        self.assertEqual(t["state"], "failed")
        self.assertIn("Can't reach Iris", t["error"])

    def test_other_text_still_goes_to_the_model(self):
        self.assertFalse(LC.SURVEY_ALL.match("survey the iris call screen"))
        self.assertTrue(LC.SURVEY_ALL.match("Consolidate all projects please"))

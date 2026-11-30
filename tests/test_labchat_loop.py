"""🔁 MASTER P5: "loop" typed in the Lab 💬 chat runs one Hermes self-build round (no model, no launch)."""
from __future__ import annotations

from unittest import mock

from ailab import brains as BR, labchat as LC

from tests.test_labchat import Base


class LoopTurn(Base):
    """🔁 MASTER P5: "loop" in the Lab 💬 chat runs one self-build round through Iris /iris/chat/loop — never Claude."""
    def test_phrase_runs_loop_not_claude(self):
        calls = []

        def fake_call(method, sub, query=None, body=None):
            calls.append((method, sub, body))
            if body == {"op": "round"}:
                return 200, {"ok": True, "text": "🔁 Loop round · 1. ♻️ hermes › Creator"}
            return 200, {"ok": True, "line": "🔁 44 proven lessons · 2 waiting on you"}
        c = LC.new(BR.find(self.app.lab, "cc"))
        launched = mock.Mock()
        with mock.patch("threading.Thread") as th:
            LC.send(self.app, c["id"], "🔁 run a loop round", launcher=launched)
            target, args = th.call_args.kwargs["target"], th.call_args.kwargs["args"]
        self.assertIs(target, LC._loop_turn)
        launched.assert_not_called()
        LC._loop_turn(*args, call=fake_call)
        t = LC.load(c["id"])["turns"][-1]
        self.assertEqual(t["state"], "done")
        self.assertIn("♻️ hermes › Creator", t["text"])
        self.assertIn("waiting on you", t["text"])
        self.assertEqual(calls[0], ("POST", "loop", {"op": "round"}))

    def test_loop_words_inside_a_sentence_go_to_the_brain(self):
        self.assertIsNone(LC.LOOP.match("make the video loop twice"))
        self.assertTrue(LC.LOOP.match("self-build loop"))

    def test_error_is_shown(self):
        c = LC.new(BR.find(self.app.lab, "cc"))
        with mock.patch("threading.Thread"):
            LC.send(self.app, c["id"], "loop", launcher=mock.Mock())
        LC._loop_turn(c["id"], 1, call=lambda *a, **k: (502, {"ok": False, "error": "Can't reach Iris"}))
        t = LC.load(c["id"])["turns"][-1]
        self.assertEqual(t["state"], "failed")
        self.assertIn("Can't reach Iris", t["error"])

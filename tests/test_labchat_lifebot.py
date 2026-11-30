"""🔭 MASTER P6: "research bot: <topic>" typed in the Lab 💬 chat starts a Hermes standing research bot (no model, no launch)."""
from __future__ import annotations

from unittest import mock

from ailab import brains as BR, labchat as LC

from tests.test_labchat import Base


class LifebotTurn(Base):
    def test_phrase_starts_bot_not_claude(self):
        calls = []

        def fake_call(method, sub, query=None, body=None):
            calls.append((method, sub, body))
            return 200, {"ok": True, "bot": "sleep", "questions": ["What improves sleep quality in adults?"]}
        c = LC.new(BR.find(self.app.lab, "cc"))
        launched = mock.Mock()
        with mock.patch("threading.Thread") as th:
            LC.send(self.app, c["id"], "🔭 research bot: Sleep", launcher=launched)
            target, args = th.call_args.kwargs["target"], th.call_args.kwargs["args"]
        self.assertIs(target, LC._lifebot_turn)
        launched.assert_not_called()
        LC._lifebot_turn(*args, call=fake_call)
        t = LC.load(c["id"])["turns"][-1]
        self.assertEqual(t["state"], "done")
        self.assertIn("1. What improves sleep quality", t["text"])
        self.assertIn("/research?bot=sleep", t["text"])
        self.assertEqual(calls[0], ("POST", "lifebot", {"op": "create", "name": "Sleep", "brief": "Sleep"}))

    def test_other_text_goes_to_the_brain(self):
        self.assertIsNone(LC.LIFEBOT.match("can you research bot frameworks"))

    def test_error_is_shown(self):
        c = LC.new(BR.find(self.app.lab, "cc"))
        with mock.patch("threading.Thread"):
            LC.send(self.app, c["id"], "research bot: Sleep", launcher=mock.Mock())
        LC._lifebot_turn(c["id"], 1, "Sleep", call=lambda *a, **k: (200, {"ok": False, "error": "A bot called Sleep already exists."}))
        t = LC.load(c["id"])["turns"][-1]
        self.assertEqual(t["state"], "failed")
        self.assertIn("already exists", t["error"])

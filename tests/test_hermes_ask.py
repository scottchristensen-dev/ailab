"""✦ Ask everywhere M2 (2026-11-30): Hermes' Ask through the Lab's brains — local quick first, strong only when unsure."""
from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

from ailab import brains, config, server
from ailab.providers.base import ChatResult


class Lab:
    def __init__(self, quick_says):
        self.quick_says, self.calls = quick_says, []

        class Sp:
            def spent_today(_):
                return 0.0
        self.spend = Sp()

    def chat(self, project, prov, model, msgs, max_tokens, task=""):
        self.calls.append((prov, model, task, "UNSURE" in msgs[0]["content"]))
        return ChatResult(self.quick_says if prov == "ollama" else "cloud answer", prov, model, 5, 5, 0.0 if prov == "ollama" else 0.002, True)


SLOTS = {"slots": {"controlled": {
    "quick": {"pick": {"engine": "lab", "provider": "ollama", "model": "llama3.1:8b", "name": "Llama 3 (gandalf)"}},
    "strong": {"pick": {"engine": "lab", "provider": "openrouter", "model": "x-ai/grok-4", "name": "Grok 4"}}}}}


class HermesAsk(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def _app(self, lab, router=True):
        return server.App(config.load({"flags": {"router": router}}), lab=lab)

    def test_local_answers_when_sure(self):
        lab = Lab("Press Download.")
        with mock.patch.object(brains, "catalog", return_value=SLOTS):
            code, r = self._app(lab).hermes_ask({"system": "s", "prompt": "where?"})
        self.assertEqual((code, r["text"], r["strength"]), (200, "Press Download.", "quick"))
        self.assertEqual([c[0] for c in lab.calls], ["ollama"])
        self.assertTrue(lab.calls[0][3] and lab.calls[0][2] == "hermes-ask")

    def test_unsure_goes_to_the_strong_slot(self):
        lab = Lab("UNSURE")
        with mock.patch.object(brains, "catalog", return_value=SLOTS):
            code, r = self._app(lab).hermes_ask({"system": "s", "prompt": "hard?"})
        self.assertEqual((code, r["text"], r["strength"], r["brain"]), (200, "cloud answer", "strong", "Grok 4"))
        self.assertEqual(r["tried"], ["Llama 3 (gandalf): unsure"])

    def test_prefer_strong_skips_the_local_model(self):
        # 2026-12-02 Creator Studio P2b: pressing a page's buttons goes straight to the strong slot (the local one timed out)
        lab = Lab("Press Download.")
        with mock.patch.object(brains, "catalog", return_value=SLOTS):
            code, r = self._app(lab).hermes_ask({"system": "s", "prompt": "make a meme", "prefer": "strong"})
        self.assertEqual((code, r["strength"]), (200, "strong"))
        self.assertEqual([c[0] for c in lab.calls], ["openrouter"])

    def test_router_flag_off_and_empty_prompt(self):
        code, r = self._app(Lab("x"), router=False).hermes_ask({"prompt": "x"})
        self.assertNotEqual(code, 200)
        with mock.patch.object(brains, "catalog", return_value=SLOTS):
            code, r = self._app(Lab("x")).hermes_ask({"prompt": ""})
        self.assertEqual(code, 400)


if __name__ == "__main__":
    unittest.main()


class Prefer(HermesAsk):
    def test_qwen_preferred_and_couldnt_find_escalates(self):
        slots = {"slots": {"controlled": {
            "quick": {"pick": {"engine": "lab", "provider": "ollama", "model": "llama3.1:8b", "name": "Llama 3 (gandalf)"},
                      "swaps": [{"engine": "lab", "provider": "ollama", "model": "qwen3.5:9b", "name": "Qwen 3.5 (gandalf)"}]},
            "strong": {"pick": {"engine": "lab", "provider": "openrouter", "model": "x-ai/grok-4", "name": "Grok 4"}}}}}
        lab = Lab("I couldn't find any relevant information.")
        with mock.patch.object(brains, "catalog", return_value=slots):
            code, r = self._app(lab).hermes_ask({"system": "s", "prompt": "how?"})
        self.assertEqual(lab.calls[0][1], "qwen3.5:9b")
        self.assertEqual((r["strength"], r["text"]), ("strong", "cloud answer"))

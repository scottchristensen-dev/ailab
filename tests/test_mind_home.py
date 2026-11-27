"""Token standard Phase C (2026-11-27): Mind's store moves to Hermes only after a verified copy."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ailab import config


class MindHome(unittest.TestCase):
    def test_order(self):
        with tempfile.TemporaryDirectory() as t:
            h = Path(t)
            env = {k: v for k, v in os.environ.items() if k not in ("AILAB_HOME", "AILAB_MIND_HOME")}
            with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(Path, "home", return_value=h):
                self.assertEqual(config.mind_home(), h / ".config/ailab")          # not migrated → old place
                store = h / "hermes-data/mind/store"
                store.mkdir(parents=True)
                self.assertEqual(config.mind_home(), h / ".config/ailab")          # folder alone isn't enough
                (store / ".migrated").write_text("ok")
                self.assertEqual(config.mind_home(), store)                         # verified copy → Hermes owns it
                with mock.patch.dict(os.environ, {"AILAB_HOME": str(h / "x")}):
                    self.assertEqual(config.mind_home(), h / "x")                   # tests / custom home stay isolated
                with mock.patch.dict(os.environ, {"AILAB_MIND_HOME": str(h / "m")}):
                    self.assertEqual(config.mind_home(), h / "m")


if __name__ == "__main__":
    unittest.main()

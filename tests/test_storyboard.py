"""🎞 Lab upgrade U5.1 (2026-12-01): pictures first, a tap, then clips — nothing slow or paid before the tap."""
import threading
from types import SimpleNamespace
from unittest import mock

from ailab import agent, config, storyboard, video
from tests import test_art_forms as AF
from tests.test_local_video import LocalMCP
from tests.test_picture import Base, Brain
from tests.test_workflow import wait_for


class FirstFrame(Base):
    def setUp(self):
        super().setUp()
        f = video._paths_file()
        if f.exists():
            f.unlink()
        video.set_path({"star": "local_5b"})
        p = mock.patch.object(storyboard, "wanted", lambda run: True)
        p.start()
        self.addCleanup(p.stop)

    def go(self):
        mcp = LocalMCP(vid_path=AF.VideoRun.mp4(self), quote=0.0)
        b = Brain(["she turns slowly"]); b.mcp = mcp
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m", "x", ctypes=["video"])
        t = threading.Thread(target=r.loop); t.start()
        return r, t, mcp

    def test_card_before_the_clip_then_another_picture_then_go(self):
        r, t, mcp = self.go()
        self.assertTrue(wait_for(lambda: r.question is not None))
        self.assertIn("first frame", r.question["text"])
        self.assertNotIn("video_make", mcp.calls)                        # nothing slow / paid before the tap
        self.assertEqual(mcp.calls.count("image_make"), 1)
        r.answer(storyboard.AGAIN)
        self.assertTrue(wait_for(lambda: r.question is not None and mcp.calls.count("image_make") == 2))
        r.answer(storyboard.GO_ONE); t.join(8)
        self.assertIn("video_make", mcp.calls)
        self.assertEqual(r.state, "done")

    def test_keep_the_picture_only(self):
        r, t, mcp = self.go()
        self.assertTrue(wait_for(lambda: r.question is not None))
        self.assertIn(storyboard.KEEP, r.question["choices"])
        r.answer(storyboard.KEEP); t.join(8)
        self.assertNotIn("video_make", mcp.calls)
        self.assertEqual(r.state, "done")
        self.assertIn("Kept the first picture", r.why)


class Board(Base):
    def _run(self, answers, ask_first=True, cfg=None):
        steps = []
        run = SimpleNamespace(ask_first=ask_first, cfg=cfg or {}, is_lane=False, _kind_answers=dict(answers), asked=False,
                              _record=steps.append, steps=steps)
        return run, steps

    def test_remake_then_go(self):
        shots = [{"k": 0, "still": "a.png"}, {"k": 1, "still": "b.png"}]
        run, steps = self._run({"s-board-0": "🔁 Remake shot 2", "s-board-1": storyboard.GO})
        done = []
        with mock.patch("ailab.picture.stage"):
            ok = storyboard.gate(run, "s", lambda: shots, lambda k: done.append(k))
        self.assertTrue(ok)
        self.assertEqual(done, [1])
        self.assertTrue(any("approved" in s["why"] for s in steps))

    def test_stop_and_off_switches(self):
        shots = [{"k": 0, "still": "a.png"}]
        run, _ = self._run({"s-board-0": storyboard.STOP})
        with mock.patch("ailab.picture.stage"):
            self.assertFalse(storyboard.gate(run, "s", shots, lambda k: None))
        for kw in ({"ask_first": False}, {"cfg": {"storyboard": False}}):
            run, _ = self._run({}, **kw)
            self.assertTrue(storyboard.gate(run, "s", shots, lambda k: None))   # no card, clips go ahead as before

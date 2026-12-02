"""☁️ Lab upgrade U5.3 (2026-12-01): the rented-GPU path is ready for a key — off by default, says where the key goes,
and until renting is on the clip is made 🏠 on gandalf (nothing rented, nothing spent)."""
import threading

from ailab import agent, config, video
from tests.test_art_forms import VideoRun
from tests.test_local_video import LocalMCP
from tests.test_picture import Base, Brain

STATUS = {"ok": True, "ready": False, "rents_now": False, "why": "No rental key yet: sign up, paste the key in Hermes 🔑 Keys, ✔ Test key.",
          "hosts": [{"id": "tensordock", "label": "TensorDock", "key_set": False, "adult_ok": True, "usd_hr_4090": 0.25,
                     "keys_hash": "#key-tensordock"}], "caps": {"day_used": 0, "day_cap": 10, "month_used": 0, "month_cap": 50}}


class RentMCP(LocalMCP):
    def call(self, tool, args=None):
        if tool == "rent_status":
            self.calls.append(tool); self.args.append({})
            return dict(STATUS)
        return super().call(tool, args)


class RentPath(Base):
    def setUp(self):
        super().setUp()
        f = video._paths_file()
        if f.exists():
            f.unlink()

    def test_off_by_default_with_the_key_words(self):
        p = {x["id"]: x for x in video.all_paths()}["rented"]
        self.assertFalse(p["on"] or p["star"])
        self.assertIn("🔑 Keys", p["what"])
        self.assertIn("$50/month", p["what"])

    def test_rented_pick_runs_local_and_says_why(self):
        video.set_path({"star": "rented"})
        mcp = RentMCP(vid_path=VideoRun.mp4(self), quote=0.0)
        b = Brain(["she turns slowly"]); b.mcp = mcp
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m", "x", ctypes=["video"])
        t = threading.Thread(target=r.loop); t.start(); t.join(8)
        self.assertFalse(t.is_alive())
        self.assertIn("rent_status", mcp.calls)
        self.assertEqual(mcp.args[mcp.calls.index("video_make")]["model"], "local/wan22-5b")
        self.assertTrue(any("No rental key yet" in s.get("why", "") for s in r.steps))
        self.assertEqual(r.state, "done")

    def test_rent_status_never_raises(self):
        class Down:
            class mcp:
                @staticmethod
                def call(tool, args=None):
                    raise OSError("down")
        self.assertEqual(video.rent_status(Down()), {})
        self.assertEqual(video.rent_status(None), {})

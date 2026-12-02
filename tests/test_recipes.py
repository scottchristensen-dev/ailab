"""🧾 Lab upgrade U5.2 (2026-12-01): recipes as forms — saved form settings, one shared file, and 🎞 One clip without chat questions."""
import json
import threading

from ailab import agent, config, recipes, video
from tests import test_art_forms as AF
from tests.test_local_video import LocalMCP
from tests.test_picture import Base, Brain


class Store(Base):
    def test_save_update_list_delete(self):
        r = recipes.save("story", "Spooky short", {"form": "short", "clips": "local", "narrate": False, "idea": "secret words"})
        self.assertEqual(r["values"], {"form": "short", "clips": "local", "narrate": False})      # idea words never saved
        again = recipes.save("story", "spooky SHORT", {"form": "long"})
        self.assertEqual(again["id"], r["id"])                                                     # same name = update
        self.assertEqual([x["name"] for x in recipes.listing("story")], ["Spooky short"])
        self.assertEqual(recipes.listing("clip"), [])
        d = json.loads(recipes._file().read_text())
        self.assertEqual(d["version"], 1)
        self.assertTrue(recipes.delete(r["id"]) and not recipes.delete(r["id"]))

    def test_refusals(self):
        for kind, name, vals in (("nope", "x", {"a": 1}), ("story", "", {"form": "short"}), ("clip", "x", {"other": 1})):
            with self.assertRaises(recipes.RecipeError):
                recipes.save(kind, name, vals)

    def test_clip_answers_match_the_video_questions(self):
        f = video._paths_file()
        if f.exists():
            f.unlink()
        a = recipes.clip_answers({"length": "8 seconds", "shape": "Wide (screen)", "path": "free"}, video.all_paths())
        self.assertEqual(a["video"], "Length? → 8 seconds · Shape? → Wide (screen) · Start from? → "
                         + next(p["label"] for p in video.all_paths() if p["id"] == "free"))


class OneClip(Base):
    def test_form_picks_answer_the_run_no_card(self):
        f = video._paths_file()
        if f.exists():
            f.unlink()
        video.set_path({"star": "local_5b"})
        mcp = LocalMCP(vid_path=AF.VideoRun.mp4(self), quote=0.0)
        b = Brain(["she turns slowly"]); b.mcp = mcp
        ans = recipes.clip_answers({"length": "10 seconds", "shape": "Square", "path": "local_5b"}, video.all_paths())
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m", "x", ctypes=["video"],
                      ask_first=True, answers=ans)
        t = threading.Thread(target=r.loop); t.start()
        from tests.test_workflow import wait_for
        self.assertTrue(wait_for(lambda: r.question is not None))
        self.assertIn("first frame", r.question["text"])               # the only stop is the 🎞 storyboard tap
        r.answer("✅ Bring it to life"); t.join(8)
        a = mcp.args[mcp.calls.index("video_make")]
        self.assertEqual(a["duration"], "10s")
        self.assertEqual(a["model"], "local/wan22-5b")
        self.assertEqual(r.state, "done")

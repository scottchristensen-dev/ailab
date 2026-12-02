"""🧪 Lab upgrade U6 (2026-12-01): the weekly proof — pass rules read from the run, history, regressions, schedule."""
import datetime as dt
import json
import os
from types import SimpleNamespace
from unittest import mock

from ailab import proof
from tests.test_picture import Base


def run(**kw):
    d = {"state": "done", "robot": None, "steps": [], "pictures": [], "videos": [], "docs": [], "batch": None, "why": "", "usd": 0.0}
    return SimpleNamespace(**{**d, **kw})


P = {p["id"]: p for p in proof.PROOFS}


class Rules(Base):
    def test_rules(self):
        self.assertTrue(proof.judge(P["web"], run(robot={"level": "green"}))[0])
        self.assertFalse(proof.judge(P["web"], run(robot={"level": "yellow"}))[0])
        good = [{"action": "hermes", "tool": "godot_check", "result": {"ok": True}}, {"action": "hermes", "tool": "godot_run", "result": {"ok": True}}]
        self.assertTrue(proof.judge(P["godot"], run(steps=good, robot={"level": "yellow"}))[0])
        self.assertFalse(proof.judge(P["godot"], run(steps=good[:1]))[0])
        self.assertTrue(proof.judge(P["picture"], run(pictures=[{"path": "a.png"}], steps=[{"action": "eyes", "result": {"score": 86}}]))[0])
        self.assertFalse(proof.judge(P["picture"], run(pictures=[{"path": "a.png"}], steps=[{"action": "eyes", "result": {"score": 60}}]))[0])
        self.assertTrue(proof.judge(P["clip"], run(videos=[{"path": "v.mp4"}]))[0])
        self.assertTrue(proof.judge(P["story"], run(batch={"items": [{"path": f"{i}.png"} for i in range(5)] + [{"path": ""}]}))[0])
        self.assertFalse(proof.judge(P["story"], run(batch={"items": [{"path": "a.png"}]}))[0])
        self.assertTrue(proof.judge(P["doc"], run(docs=[{"path": "docs/x.md"}]))[0])


class History(Base):
    def setUp(self):
        super().setUp()
        os.environ["AILAB_FILES"] = os.path.join(self.tmp.name, "files")
        self.addCleanup(os.environ.pop, "AILAB_FILES", None)

    def test_regression_found_and_told(self):
        rows = lambda wk, ok: [{"week": wk, "id": p["id"], "label": p["label"], "ok": ok if p["id"] == "godot" else True, "why": "x"} for p in proof.PROOFS]
        with mock.patch.object(proof, "_tell") as tell:
            proof._save(rows("2026-w48", True))
            tell.assert_not_called()
            proof._save(rows("2026-w49", False))
            tell.assert_called_once()
        s = json.loads((proof.root() / "latest.json").read_text())
        self.assertEqual([r["id"] for r in s["regressions"]], ["godot"])
        self.assertEqual(s["week"], "2026-w49")
        self.assertEqual(next(t for t in s["table"] if t["id"] == "godot")["last8"], [True, False])

    def test_due_only_in_the_window_once_a_week(self):
        sun3 = dt.datetime(2026, 12, 6, 3, 20).timestamp()           # a Sunday
        self.assertTrue(proof.due({}, sun3))
        self.assertFalse(proof.due({}, dt.datetime(2026, 12, 6, 6, 0).timestamp()))
        self.assertFalse(proof.due({}, dt.datetime(2026, 12, 5, 3, 20).timestamp()))
        self.assertFalse(proof.due({"proof": {"on": False}}, sun3))
        proof._save([{"week": proof.week_id(sun3), "id": "web", "ok": True, "why_run": "weekly"}])
        self.assertFalse(proof.due({}, sun3))                         # already ran this week

    def test_needs_connected_and_one_at_a_time(self):
        app = SimpleNamespace(cfg={"mode": "standalone"})
        self.assertFalse(proof.run_all(app)["ok"])
        proof._LOCK.acquire()
        try:
            self.assertIn("already", proof.run_all(SimpleNamespace(cfg={"mode": "connected"}))["message"])
        finally:
            proof._LOCK.release()


class ModelCheck(History):
    def test_trial_rows_stay_out_of_the_scorecard(self):
        import types
        fake = types.SimpleNamespace(state="done", robot={"level": "green"}, steps=[], pictures=[], videos=[], docs=[],
                                     batch=None, why="", usd=0.01, id="r1")
        fake.loop = lambda: None
        made = []
        def run_cls(*a, **k):
            made.append((a[3], a[4], k.get("step_cap")))
            return fake
        app = types.SimpleNamespace(cfg={"mode": "connected"}, lab=None, _play_test=None)
        with mock.patch("ailab.agent.Run", side_effect=run_cls), mock.patch.object(proof.store, "ensure", return_value={"id": "p"}):
            r = proof.run_all(app, "model check", ["web"], "openrouter", "new/model-x")
        self.assertTrue(r["passed"])
        self.assertEqual(made, [("openrouter", "new/model-x", 30)])
        self.assertFalse((proof.root() / "history.jsonl").exists())        # the weekly scorecard is untouched
        self.assertTrue((proof.root() / "model_checks.jsonl").is_file())


class NoArt(History):
    def test_builder_proofs_skip_the_art_split(self):
        import types
        seen = []
        class FakeRun:
            def __init__(self, *a, **k):
                self.state, self.robot, self.steps, self.pictures, self.videos, self.docs = "done", {"level": "green"}, [], [], [], []
                self.batch, self.why, self.usd, self.id, self.split = None, "", 0.0, "r", None
            def loop(self):
                seen.append(self.split)
        app = types.SimpleNamespace(cfg={"mode": "connected"}, lab=None, _play_test=None)
        with mock.patch("ailab.agent.Run", FakeRun), mock.patch.object(proof.store, "ensure", return_value={"id": "p"}):
            proof.run_all(app, "model check", ["web", "picture"], "openrouter", "m")
        self.assertFalse(seen[0]["ok"])                 # web: split pre-set → content.wanted() is False
        self.assertIsNone(seen[1])                      # picture: untouched


class Tidy(Base):
    def setUp(self):
        super().setUp()
        os.environ["AILAB_FILES"] = os.path.join(self.tmp.name, "files")
        self.addCleanup(os.environ.pop, "AILAB_FILES", None)

    def test_old_proof_projects_move_to_to_delete(self):
        from ailab import config, store
        home = config.files_home()
        for pid in ("proof-2026-w44", "proof-2026-w44-model-tue-1946", "proof-2026-w48-sun-0300", "whale"):
            (home / pid).mkdir(parents=True, exist_ok=True)
            (home / pid / "a.txt").write_text("x")
            store.ensure(pid, pid)
        now = dt.datetime(2026, 12, 6, 3, 30).timestamp()           # w49 Sunday → keep w46…w49
        moved = proof.tidy(now)
        self.assertEqual(moved, ["proof-2026-w44", "proof-2026-w44-model-tue-1946"])
        self.assertTrue((home / "_to_delete" / "proof" / "proof-2026-w44" / "a.txt").is_file())
        self.assertTrue((home / "proof-2026-w48-sun-0300").is_dir())
        self.assertTrue((home / "whale").is_dir())
        ids = {p["id"] for p in store.projects()}
        self.assertNotIn("proof-2026-w44", ids)
        self.assertIn("proof-2026-w48-sun-0300", ids)
        self.assertEqual(proof.tidy(now), [])                         # nothing left to move

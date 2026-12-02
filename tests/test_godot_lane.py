"""🎮 Lab upgrade U4 (2026-12-01): the game lane — Godot tools through Hermes while the builder builds."""
from __future__ import annotations

import base64
import json

from ailab import godot_lane
from tests.test_agent import Base, Brain, act

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode()


class GodotMCP:
    """Hermes stand-in: godot_* start a job, job_wait hands back a scripted result."""

    def __init__(self, results=None):
        self.calls, self.sent, self.results = [], {}, results or {}

    def call(self, tool, args=None):
        self.calls.append(tool)
        if tool == "shifts_stopped":
            return {"ok": True, "stopped": False}
        if tool == "godot_api":
            return {"ok": True, "found": True, "class": args["class"], "signature": "x"}
        if tool.startswith("godot_"):
            self.sent[tool] = args
            return {"ok": True, "key": f"gdt:{tool}", "state": "running"}
        if tool == "job_wait":
            t = args["key"].split(":", 1)[1]
            return {"ok": True, "state": "done", "finished": True,
                    "result": self.results.get(t, {"ok": True, "why": "clean"})}
        return {"ok": True}


class Lane(Base):
    def setUp(self):
        super().setUp()
        from ailab import preview
        self.root = preview.ensure_site("scratch")

    def test_starter_makes_a_project_and_refuses_twice(self):
        root = self.root
        r = godot_lane.starter(root, "game")
        self.assertIn("game/project.godot", r["made"])
        self.assertIn("game/main.gd", r["made"])
        self.assertIn("error", godot_lane.starter(root, "game"))
        self.assertIn("error", godot_lane.starter(root, "../x"))
        self.assertEqual(godot_lane.find(root), ["game"])

    def test_pick_explains_when_there_is_no_godot(self):
        folder, err = godot_lane.pick(self.root)
        self.assertEqual(folder, "")
        self.assertIn("starter", err)

    def test_files_leave_shots_out(self):
        godot_lane.starter(self.root, "game")
        (self.root / "game" / godot_lane.SHOTS).mkdir()
        (self.root / "game" / godot_lane.SHOTS / "a.png").write_bytes(b"x")
        got = godot_lane.files(self.root, "game")
        self.assertIn("project.godot", got)
        self.assertFalse(any(k.startswith(godot_lane.SHOTS) for k in got))

    def test_find_skips_repo_copies(self):
        (self.root / "repos" / "x").mkdir(parents=True)
        (self.root / "repos" / "x" / "project.godot").write_text("")
        self.assertEqual(godot_lane.find(self.root), [])


class Builder(Base):
    def test_starter_check_run_prove_the_build(self):
        mcp = GodotMCP()
        r = self.run_agent(Brain([
            act(action="starter", folder="game"),
            act(action="edit", path="game/main.gd", find='print("starter ready")', replace='print("my game")'),
            act(action="hermes", tool="godot_api", args={"class": "Input", "member": "is_action_pressed"}),
            act(action="hermes", tool="godot_check", args={}),
            act(action="hermes", tool="godot_run", args={"seconds": 3}),
            act(action="done", summary="checked with Godot")]), mode="connected", mcp=mcp, ask_first=False, selftest=False)
        self.assertEqual(r.state, "done", [s.get("result") for s in r.steps])
        self.assertIn("project.godot", mcp.sent["godot_check"]["files"])
        self.assertIn('print("my game")', mcp.sent["godot_check"]["files"]["main.gd"])
        self.assertEqual(mcp.sent["godot_run"]["seconds"], 3)
        self.assertEqual(r.proof_kind, "tool")

    def test_failed_check_is_no_proof(self):
        mcp = GodotMCP({"godot_check": {"ok": False, "why": "1 of 1 scripts have errors",
                                        "bad": [{"script": "main.gd", "errors": ["Parse Error"]}]}})
        r = self.run_agent(Brain([
            act(action="starter", folder="game"),
            act(action="edit", path="game/main.gd", find='print("starter ready")', replace='print(x)'),
            act(action="hermes", tool="godot_check", args={}),
            act(action="done", summary="x")]), mode="connected", mcp=mcp, ask_first=False, selftest=False, agent_max_steps=4)
        self.assertNotEqual(r.proof_kind, "tool")
        self.assertIn("Parse Error", json.dumps(r.steps[2]["result"]))

    def test_shot_frames_go_to_disk_not_the_model(self):
        mcp = GodotMCP({"godot_shot": {"ok": True, "why": "1 frame", "shots": [{"at": 1.5, "png_b64": PNG,
                                                                                   "look": {"answers": [{"q": "board?", "yes": True}]}}]}})
        r = self.run_agent(Brain([
            act(action="starter", folder="game"),
            act(action="hermes", tool="godot_shot", args={"at": [1.5], "points": ["board?"]}),
            act(action="done", summary="looked")]), mode="connected", mcp=mcp, ask_first=False, selftest=False)
        res = r.steps[1]["result"]
        self.assertNotIn("png_b64", json.dumps(res))
        rel = res["shots"][0]["saved_as"]
        self.assertTrue((r.root / rel).is_file())
        self.assertTrue((r.root / godot_lane.SHOTS / ".gdignore").is_file())
        self.assertIn(rel, [p["path"] for p in r.pictures])


class Robot(Base):
    def _run(self, result):
        from ailab import agent, config
        mcp = GodotMCP({"godot_play": result})
        brain = Brain([
            act(action="starter", folder="game"),
            act(action="edit", path="game/main.gd", find='print("starter ready")', replace='print("go")'),
            act(action="hermes", tool="godot_check", args={}),
            act(action="done", summary="x")])
        brain.mcp = mcp
        web_robot = []
        r = agent.Run(brain, config.load({"mode": "connected"}), self.project, "openrouter", "m", "do it",
                      selftest=lambda run: web_robot.append(1) or {"ok": True, "level": "green", "why": []})
        r.loop()
        self.assertEqual(web_robot, [])                  # the web robot never ran on a Godot build
        return r, mcp

    def test_godot_build_gets_the_play_robot(self):
        r, mcp = self._run({"ok": True, "verdict": "pass", "checks": {"reaches_start": True}})
        self.assertIn("godot_play", mcp.calls)
        self.assertEqual(r.robot["level"], "green")

    def test_play_robot_fail_is_red(self):
        r, mcp = self._run({"ok": False, "verdict": "fail", "checks": {"reaches_start": True, "no_stall": False},
                            "notes": ["stuck"]})
        self.assertEqual((r.robot or {}).get("level"), "red")
        self.assertIn("no stall", " ".join(r.robot["why"]))

    def test_cant_get_in_but_clean_is_yellow(self):
        r, mcp = self._run({"ok": False, "verdict": "fail", "notes": ["7 inputs, 2 changed the screen"],
                            "checks": {"reaches_start": False, "responds_to_input": False, "no_stall": True,
                                       "no_console_errors": True}})
        self.assertEqual(r.robot["level"], "yellow")
        self.assertIn("phone", " ".join(r.robot["why"]))

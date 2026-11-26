"""🎥 Capture runs (Lab capture C2, 2026-11-25): one sentence → shot plan → ▶ Start → Hermes capture tools →
👁 Eyes → captures/ in the project; a miss retries once; desktop steps ask first; refusals say what to do."""
from __future__ import annotations

import json
import tempfile
import threading
from pathlib import Path

from ailab import agent, capturerun, config, creation
from tests.test_agent import Base, Brain
from tests.test_workflow import wait_for

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 600
PLAN = json.dumps({"steps": [
    {"target": "browser", "viewport": "phone", "url": "http://127.0.0.1:8850/preview/x/", "do": [{"click": "text=Family"}],
     "shot": True, "expect": "the Family view", "label": "Family view"},
    {"target": "argus", "url": "http://127.0.0.1:8850/preview/x/", "shot": True, "expect": "the calendar", "label": "Calendar"},
    {"target": "vm", "shot": True, "label": "VM"},
    {"target": "browser", "url": "https://evil.example/", "record": 10, "expect": "the app", "label": "Clip"}]})


class CapMCP:
    """Hermes C1 + vision_check, scripted. yes = the vision answers, in order (last repeats)."""

    def __init__(self, tmp: Path, yes=(True,), refuse=None):
        self.tmp, self.yes, self.refuse, self.calls, self.args, self.n = tmp, list(yes), refuse or {}, [], [], 0

    def call(self, tool, args=None):
        from ailab.mcp_client import HermesRefused
        self.calls.append(tool); self.args.append(args or {})
        if tool in ("capture_shot", "capture_clip_start"):
            t = (args or {}).get("target")
            if t in self.refuse:
                raise HermesRefused(*self.refuse[t])
            self.n += 1
            ext = ".mp4" if tool == "capture_clip_start" else ".png"
            p = self.tmp / f"cap{self.n}{ext}"
            p.write_bytes(PNG if ext == ".png" else b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 2000)
            th = self.tmp / f"cap{self.n}.thumb.jpg"; th.write_bytes(b"\xff\xd8\xff" + b"\x00" * 100)
            self.last = {"path": str(p), "thumb": str(th), "w": 393, "h": 851, "target": t, "library": "pictures: x"}
            return {"ok": True, "key": f"cap:{self.n}", "state": "running", "est_usd": 0.0}
        if tool == "vision_check":
            return {"ok": True, "key": "vis:1", "model": "qwen3.5:4b"}
        if tool == "job_wait":
            k = (args or {}).get("key", "")
            if k.startswith("cap:"):
                return {"ok": True, "state": "done", "finished": True, "result": self.last}
            if k.startswith("vis:"):
                pts = self.args[[i for i, c in enumerate(self.calls) if c == "vision_check"][-1]].get("points") or []
                y = (self.yes.pop(0) if len(self.yes) > 1 else self.yes[0]) if any(q.startswith("Does") for q in pts) else True
                ans = [{"n": i + 1, "q": q, "yes": y if q.startswith("Does") else False} for i, q in enumerate(pts)]
                return {"ok": True, "state": "done", "finished": True, "result": {"answers": ans, "caption": "an app screen"}}
        if tool == "shifts_stopped":
            return {"ok": True, "stopped": False}
        return {"ok": True}


class Modes(Base):
    def test_capture_wins_and_is_an_art_run(self):
        self.assertTrue(creation.capture_mode(["capture", "video"]))
        self.assertIn("capture", creation.guess("take three phone screenshots of Epochron"))
        self.assertTrue(agent.art_request("x", ["capture"], None))

    def test_norm_keeps_tools_happy(self):
        known = {"this project (preview)": "http://127.0.0.1:8850/preview/x/"}
        s = capturerun.norm(json.loads(PLAN)["steps"] + [{"target": "tv"}] * 3, known)
        self.assertEqual([x["target"] for x in s], ["browser", "argus", "vm", "browser"])
        self.assertEqual(s[3]["url"], known["this project (preview)"])      # never a remote host
        self.assertEqual(s[3]["record"], 10)
        self.assertNotIn("url", s[2])


class Run(Base):
    def make(self, mcp, replies=(PLAN,), task="phone walk-through of Epochron's Family view"):
        b = Brain(list(replies))
        b.mcp = mcp
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m", task, ctypes=["capture"])
        return r, b

    def go(self, r):
        t = threading.Thread(target=r.loop); t.start()
        self.assertTrue(wait_for(lambda: r.question is not None))
        self.assertEqual(r.question["kind"], "plan")
        self.assertEqual(r.question["title"], "🎥 Shot plan")
        self.assertEqual(len(r.question["plan"]), 4)
        r.answer("Go")
        return t

    def test_plan_start_capture_eyes_keep(self):
        tmp = Path(tempfile.mkdtemp())
        mcp = CapMCP(tmp)
        r, _ = self.make(mcp)
        t = self.go(r)
        t.join(10)
        self.assertEqual(r.state, "done", r.why)
        v = r.view()
        self.assertEqual(len(v["pictures"]), 3)
        self.assertEqual(len(v["videos"]), 1)
        for p in v["pictures"]:
            self.assertTrue(p["path"].startswith("captures/") and (r.root / p["path"]).is_file())
        self.assertTrue((r.root / v["videos"][0]["poster"]).is_file())
        shot_args = [a for c, a in zip(mcp.calls, mcp.args) if c.startswith("capture_")]
        self.assertEqual(shot_args[0]["project"], self.project["id"])
        self.assertEqual(shot_args[3]["seconds"], 10)
        self.assertEqual(mcp.calls.count("vision_check"), 4)
        self.assertIn("3 shots + 1 clip", r.why)

    def test_miss_retries_once_with_longer_wait(self):
        tmp = Path(tempfile.mkdtemp())
        one = json.dumps({"steps": [json.loads(PLAN)["steps"][0]]})
        mcp = CapMCP(tmp, yes=(False, True))
        r, _ = self.make(mcp, replies=(one,))
        t = threading.Thread(target=r.loop); t.start()
        self.assertTrue(wait_for(lambda: r.question is not None))
        r.answer("Go"); t.join(10)
        self.assertEqual(r.state, "done", r.why)
        caps = [a for c, a in zip(mcp.calls, mcp.args) if c == "capture_shot"]
        self.assertEqual(len(caps), 2)
        self.assertEqual(caps[1]["steps"][0], {"scroll": -5000, "wait": 0.5})
        self.assertEqual(len(r.view()["pictures"]), 1)

    def test_desktop_step_asks_first_and_skip_is_star(self):
        tmp = Path(tempfile.mkdtemp())
        plan = json.dumps({"steps": [{"target": "desktop", "window_id": "0x1", "record": 10, "label": "Lynceus window"},
                                     {"target": "vm", "shot": True, "label": "VM"}]})
        mcp = CapMCP(tmp)
        r, _ = self.make(mcp, replies=(plan,))
        t = threading.Thread(target=r.loop); t.start()
        self.assertTrue(wait_for(lambda: r.question is not None and r.question["kind"] == "plan"))
        r.answer("Go")
        self.assertTrue(wait_for(lambda: r.question is not None and r.question["kind"] == "ask"))
        q = r.question["items"][0]
        self.assertIn("✋", q["q"]); self.assertIn("10 s clip", q["q"]); self.assertIn("sound off", q["q"])
        self.assertEqual(q["choices"][q["best"]], "Skip the desktop steps")
        r.answer(q["choices"][q["best"]]); t.join(10)
        self.assertEqual(r.state, "done", r.why)
        self.assertNotIn("desktop", [a.get("target") for a in mcp.args])

    def test_desktop_named_in_his_words_makes_go_on_the_star(self):
        plan = json.dumps({"steps": [{"target": "desktop", "window": "AI Lab", "record": 10, "label": "AI Lab window"}]})
        mcp = CapMCP(Path(tempfile.mkdtemp()))
        r, _ = self.make(mcp, replies=(plan,), task='Record 10 seconds of my desktop window titled "AI Lab"')
        t = threading.Thread(target=r.loop); t.start()
        self.assertTrue(wait_for(lambda: r.question is not None and r.question["kind"] == "plan"))
        r.answer("Go")
        self.assertTrue(wait_for(lambda: r.question is not None and r.question["kind"] == "ask"))
        q = r.question["items"][0]
        self.assertIn("go on", q["choices"][q["best"]])
        r.answer("Skip the desktop steps"); t.join(10)

    def test_refusal_says_what_to_do_and_run_goes_on(self):
        tmp = Path(tempfile.mkdtemp())
        mcp = CapMCP(tmp, refuse={"argus": ("not_enabled", "The Argus test phone isn't running.", "Start it in Hermes ▸ Argus.")})
        r, _ = self.make(mcp)
        t = self.go(r); t.join(10)
        self.assertEqual(r.state, "done", r.why)
        self.assertIn("1 step didn't make it", r.why)
        why = [s.get("result", {}).get("error", "") for s in r.steps if s.get("action") == "capture"]
        self.assertTrue(any("Start it in Hermes" in w for w in why))

    def test_change_rewrites_the_plan(self):
        tmp = Path(tempfile.mkdtemp())
        two = json.dumps({"steps": [{"target": "vm", "shot": True, "label": "VM only"}]})
        mcp = CapMCP(tmp)
        r, b = self.make(mcp, replies=(PLAN, two))
        t = threading.Thread(target=r.loop); t.start()
        self.assertTrue(wait_for(lambda: r.question is not None))
        r.answer("just the VM please")
        self.assertTrue(wait_for(lambda: r.question is not None and len(r.question["plan"]) == 1))
        r.answer("Go"); t.join(10)
        self.assertEqual(r.state, "done", r.why)
        self.assertEqual([a["target"] for c, a in zip(mcp.calls, mcp.args) if c == "capture_shot"], ["vm"])


class LiveFixes(Run):
    """2026-11-25 live test: Eyes saw step labels, a new project filmed its blank preview, a restart re-planned."""

    def test_eyes_asks_about_the_screen_not_the_step_label(self):
        for e, want in (("10 second clip of AI Lab home page on Argus", "AI Lab home page"),
                        ("AI Lab home page on phone", "AI Lab home page"),
                        ("screenshot 3 of the Family view", "the Family view")):
            self.assertEqual(capturerun.eyes_want({"expect": e}), want)
        self.assertEqual(capturerun.eyes_want({"expect": "10 second clip"}), "")

    def test_pages_take_scotts_url_first_and_preview_last(self):
        r, _ = self.make(CapMCP(Path(tempfile.mkdtemp())))
        known = capturerun.pages(r, "film http://localhost:8850/ please")
        names = list(known)
        self.assertEqual(known[names[0]], "http://127.0.0.1:8850/")
        self.assertIn("the AI Lab (this app)", known)
        self.assertEqual(names[-1], "this project (preview)")

    def test_restart_keeps_the_plan_and_skips_done_steps(self):
        tmp = Path(tempfile.mkdtemp())
        mcp = CapMCP(tmp)
        r, b = self.make(mcp)
        plan = capturerun.norm(json.loads(PLAN)["steps"], capturerun.pages(r))
        r.steps = [{"action": "capture", "why": "🗺 shot plan (x)", "result": {"steps": plan}},
                   {"action": "picture", "path": "captures/a.png", "result": {"step": 1}},
                   {"action": "picture", "path": "captures/b.png", "result": {"step": 2}}]
        r.question = {"kind": "ask", "items": [{"q": "Step 3 (VM) didn't come out right: 👁 missing: x"}]}
        r._answer = "Keep it anyway"; r._answered.set()            # the answer that arrived after the restart
        t = threading.Thread(target=r.loop); t.start(); t.join(10)
        self.assertEqual(r.state, "done", r.why)
        caps = [a.get("target") for c, a in zip(mcp.calls, mcp.args) if c.startswith("capture_")]
        self.assertEqual(caps, ["vm", "browser"])                 # steps 3 + 4 only; no new plan card
        self.assertIn("3 shots + 1 clip", r.why)

    def test_restart_stop_answer_ends_the_run(self):
        mcp = CapMCP(Path(tempfile.mkdtemp()))
        r, _ = self.make(mcp)
        plan = capturerun.norm(json.loads(PLAN)["steps"], capturerun.pages(r))
        r.steps = [{"action": "capture", "why": "🗺 shot plan (x)", "result": {"steps": plan}}]
        r.question = {"kind": "ask", "items": [{"q": "Step 1 (x) didn't come out right"}]}
        r._answer = "Stop here"; r._answered.set()
        t = threading.Thread(target=r.loop); t.start(); t.join(10)
        self.assertEqual(r.state, "done")
        self.assertFalse([c for c in mcp.calls if c.startswith("capture_")])

    def test_dropped_hermes_answer_is_asked_again(self):
        import http.client
        from ailab import transport
        tmp = Path(tempfile.mkdtemp())
        one = json.dumps({"steps": [{"target": "vm", "shot": True, "label": "VM"}]})

        class Drop(CapMCP):
            dropped = 0
            def call(self, tool, args=None):
                if tool == "job_wait" and str((args or {}).get("key", "")).startswith("cap:") and not self.dropped:
                    self.dropped = 1
                    raise transport.HttpError(0, "http://127.0.0.1:8799/mcp", "the connection dropped mid-answer")
                return super().call(tool, args)
        mcp = Drop(tmp)
        r, _ = self.make(mcp, replies=(one,))
        t = threading.Thread(target=r.loop); t.start()
        self.assertTrue(wait_for(lambda: r.question is not None))
        r.answer("Go"); t.join(15)
        self.assertEqual(r.state, "done", r.why)
        self.assertEqual(len(r.view()["pictures"]), 1)
        self.assertIsInstance(http.client.IncompleteRead(b""), http.client.HTTPException)


def test_argus_tap_by_words_reaches_hermes_as_steps_or_during():
    """👆 Lab control M1 (2026-11-26): a phone step may tap by the words on a button; the plan keeps it."""
    from ailab import capturerun as C
    steps = C.norm([{"target": "argus", "app": "dev.scott.horae", "do": [{"tap": "text=Family"}, {"wait": 1.5}],
                     "shot": True, "label": "family view"},
                    {"target": "argus", "app": "dev.scott.horae", "do": [{"tap": "text=Family"}], "record": 10,
                     "label": "family clip"}], {})
    run = type("R", (), {"project": {"id": "p1"}})()
    a = C._args(run, steps[0], 1, False)
    assert a["steps"][0] == {"tap": "text=Family"} and a["app"] == "dev.scott.horae"
    b = C._args(run, steps[1], 2, False)
    assert b["during"] == [{"tap": "text=Family"}] and "steps" not in b
    assert "tap" in C.PLAN_SYS and "never by position" in C.PLAN_SYS


REEL_PLAN = json.dumps({"steps": [
    {"target": "argus", "app": "dev.scott.horae", "do": [{"tap": "text=Family"}], "shot": True, "expect": "the family view",
     "label": "Family view", "caption": "Family view"},
    {"target": "browser", "url": "http://127.0.0.1:8850/preview/x/", "record": 5, "label": "Clip"}],
    "reel": {"title": "Epochron", "shape": "9:16"}})


class ReelMCP(CapMCP):
    def call(self, tool, args=None):
        if tool == "capture_assemble":
            self.calls.append(tool); self.args.append(args or {})
            p = self.tmp / "reel.mp4"; p.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 3000)
            self.last = {"path": str(p), "thumb": "", "w": 1080, "h": 1920, "target": "reel", "library": "media: r"}
            return {"ok": True, "key": "cap:reel", "state": "running"}
        if tool == "capture_use":
            self.calls.append(tool); self.args.append(args or {})
            return {"ok": True, "inbox": "/inbox/reel.mp4", "published": False}
        return super().call(tool, args)


class Reel(Base):
    """🎞 Content brief (M2, 2026-11-26): captures → one reel through Hermes → ✋ asks before the portfolio inbox."""

    def run_it(self, answer):
        tmp = Path(tempfile.mkdtemp())
        mcp = ReelMCP(tmp)
        b = Brain([REEL_PLAN]); b.mcp = mcp
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m",
                      "Epochron family view, then put it together as a reel for my portfolio", ctypes=["capture"])
        t = threading.Thread(target=r.loop); t.start()
        self.assertTrue(wait_for(lambda: r.question is not None))
        self.assertEqual(len(r.question["plan"]), 3)
        self.assertIn("🎞", r.question["plan"][-1])
        r.answer("Go")
        self.assertTrue(wait_for(lambda: (r.question or {}).get("kind") == "ask" and "portfolio inbox" in r.question["text"]))
        r.answer(answer)
        t.join(10)
        return r, mcp

    def test_reel_made_and_kept(self):
        r, mcp = self.run_it("Keep it here for now")
        self.assertEqual(r.state, "done")
        a = mcp.args[mcp.calls.index("capture_assemble")]
        self.assertEqual((a["title"], a["shape"], len(a["items"])), ("Epochron", "9:16", 2))
        self.assertEqual(a["items"][0]["caption"], "Family view")
        self.assertNotIn("capture_use", mcp.calls)
        self.assertTrue(any(v.get("target") == "reel" and (r.root / v["path"]).is_file() for v in r.videos))
        self.assertIn("one reel made", r.why)

    def test_reel_sent_to_inbox_only_on_his_tap(self):
        r, mcp = self.run_it("✋ Send it to the portfolio inbox")
        self.assertIn("capture_use", mcp.calls)
        self.assertIn("not published", r.why)

    def test_reel_words_without_writer_reel_and_desktop_args(self):
        self.assertIsNone(capturerun.norm_reel(None, "three screenshots of Epochron", 3))
        self.assertEqual(capturerun.norm_reel(None, "a showcase of Omnibus", 2), {"title": "", "shape": "16:9"})
        self.assertEqual(capturerun.norm_reel({"title": "x" * 90, "shape": "tall", "card": "a banner"}, "", 1),
                         {"title": "x" * 60, "shape": "16:9", "card": "a banner"})
        s = capturerun.norm([{"target": "desktop", "window": "Tabula", "do": [{"key": "ctrl+n"}, {"type": "hello"}],
                              "record": 8, "label": "Tabula note"}], {})[0]
        run = type("R", (), {"project": {"id": "p1"}})()
        a = capturerun._args(run, s, 1, False)
        self.assertEqual((a["window"], a["during"], a["seconds"]), ("Tabula", [{"key": "ctrl+n"}, {"type": "hello"}], 8))
        self.assertNotIn("during", capturerun._args(run, s, 1, True))       # a retry never replays keys on his desktop


class LiveTestWalk(Base):
    """👉 #yours=labtest (2026-11-26): the walk's ready check + the one fixed restart."""

    def app(self, mcp):
        lab = type("L", (), {"mcp": mcp})()
        return type("A", (), {"cfg": {"mode": "connected"}, "lab": lab})()

    def test_selfcheck_tells_new_hermes_from_old(self):
        from ailab import capturerecipes as CR
        from ailab.mcp_client import HermesRefused

        class M:
            def __init__(self, msg): self.msg = msg
            def call(self, tool, args=None): raise HermesRefused("bad_args", self.msg, "")
        self.assertTrue(CR.selfcheck(self.app(M("A reel needs at least one capture.")), {})[1]["hermes"])
        old = CR.selfcheck(self.app(M("No tool called capture_assemble.")), {})[1]
        self.assertFalse(old["hermes"]); self.assertTrue(old["hermes_up"]); self.assertIn("old code", old["note"])
        off = type("A", (), {"cfg": {"mode": "standalone"}, "lab": type("L", (), {"mcp": None})()})()
        self.assertFalse(CR.selfcheck(off, {})[1]["connected"])

    def test_restart_is_one_fixed_command(self):
        import subprocess
        from ailab import capturerecipes as CR
        seen = []
        tmp = Path(tempfile.mkdtemp()) / "safe_restart.sh"; tmp.write_text("#!/bin/bash\n")
        old, CR.RESTART = CR.RESTART, tmp
        try:
            run = lambda cmd, **kw: (seen.append(cmd), subprocess.CompletedProcess(cmd, 0, "✅ hermes-mcp restarted", ""))[1]
            code, out = CR.restart_hermes(None, {"service": "ailab; rm -rf /"}, run=run)
            self.assertEqual((code, out["ok"]), (200, True))
            self.assertEqual(seen[0][2:], ["--wait", "120", "hermes-mcp"])       # nothing from the page reaches the command
            bad = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, "", "busy")
            self.assertEqual(CR.restart_hermes(None, {}, run=bad)[0], 500)
        finally:
            CR.RESTART = old

    def test_walk_is_wired(self):
        html = (Path(capturerun.__file__).parent / "web" / "index.html").read_text()
        self.assertIn("function labTestWalk", html); self.assertIn("yours=labtest", html)
        self.assertIn("/api/capture/selfcheck", html)


class PrivMCP(ReelMCP):
    """The first capture comes back marked private by Hermes."""
    def call(self, tool, args=None):
        out = super().call(tool, args)
        if tool == "capture_shot":
            self.last["private"] = ["erasmus"]
        return out


class Private(Base):
    """🙈 keep-private words (2026-11-26): a marked shot asks once, stays out of the reel by default, never offers the inbox."""

    def run_it(self, answer):
        tmp = Path(tempfile.mkdtemp())
        mcp = PrivMCP(tmp)
        b = Brain([REEL_PLAN]); b.mcp = mcp
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m",
                      "Epochron family view, then a reel for my portfolio", ctypes=["capture"])
        t = threading.Thread(target=r.loop); t.start()
        self.assertTrue(wait_for(lambda: r.question is not None))
        r.answer("Go")
        self.assertTrue(wait_for(lambda: (r.question or {}).get("kind") == "ask" and "keep-private" in r.question["text"]))
        r.answer(answer)
        if "out" in answer:
            self.assertTrue(wait_for(lambda: (r.question or {}).get("kind") == "ask" and "portfolio inbox" in r.question["text"]))
            r.answer("Keep it here for now")
        t.join(10)
        return r, mcp

    def test_left_out_by_default(self):
        r, mcp = self.run_it("Keep it out of the reel")
        a = mcp.args[mcp.calls.index("capture_assemble")]
        self.assertEqual(len(a["items"]), 1)
        self.assertIn("1 private piece left out", r.why)

    def test_used_anyway_never_offers_the_inbox(self):
        r, mcp = self.run_it("Use it in the reel anyway")
        a = mcp.args[mcp.calls.index("capture_assemble")]
        self.assertEqual(len(a["items"]), 2)
        self.assertTrue(a["items"][0].get("allow_private"))
        self.assertNotIn("capture_use", mcp.calls)
        self.assertIn("can't go to the portfolio inbox", r.why)

"""💬 Lab chat + 🧠 brains (Scott 2026-11-26): work on the Lab from inside the Lab; pick type, then strength."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from ailab import brains as BR, improve as IM, labchat as LC
from ailab.providers.base import ChatResult


class FakeLab:
    def __init__(self, lists=None, reply="OK"):
        self.lists = lists if lists is not None else {
            "ollama": ["dolphin3:8b", "llama3.1:8b", "qwen3.5:9b"],
            "venice": ["qwen-3-6-plus", "deepseek-v4-1-flash-uncensored", "venice-uncensored-1-2"],
            "openrouter": ["x-ai/grok-4-fast", "meta-llama/llama-3.3-70b-instruct"]}
        self.reply, self.calls = reply, []

    def list_models(self, prov, project=None):
        if prov not in self.lists:
            raise KeyError(prov)
        return {"models": [{"id": m} for m in self.lists[prov]]}

    def chat(self, project, prov, model, msgs, max_tokens=1024, task=""):
        self.calls.append((prov, model, msgs))
        return ChatResult(self.reply, prov, model, 5, 5, 0.001, True)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.repo = Path(self.tmp.name) / "repo"
        (self.repo / "docs").mkdir(parents=True)
        g = lambda *a: subprocess.run(["git", *a], cwd=self.repo, capture_output=True, check=True)   # noqa: E731
        g("init", "-q")
        g("config", "user.email", "t@t")
        g("config", "user.name", "t")
        (self.repo / "a.txt").write_text("one\n")
        g("add", "a.txt")
        g("commit", "-qm", "first")
        self.g = g
        self.p = [mock.patch.dict(os.environ, {"AILAB_HOME": str(self.home)}),
                  mock.patch.object(IM, "repo", lambda: self.repo),
                  mock.patch.object(BR, "claude_bin", lambda: "/usr/bin/claude")]
        for x in self.p:
            x.start()
        BR._cache["at"] = 0
        self.app = SimpleNamespace(lab=FakeLab(), cfg={"port": 1}, bind_port=1, agents=None)

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()


class Brains(Base):
    def test_type_then_strength_with_live_ids(self):
        cat = BR.catalog(self.app.lab, refresh=True)
        s = cat["slots"]
        self.assertEqual(s["controlled"]["strongest"]["pick"]["engine"], "cc")
        self.assertEqual(s["controlled"]["strong"]["pick"]["model"], "x-ai/grok-4-fast")
        self.assertEqual(s["controlled"]["quick"]["pick"]["model"], "llama3.1:8b")
        self.assertEqual(s["uncontrolled"]["quick"]["pick"]["model"], "dolphin3:8b")
        self.assertEqual(s["uncontrolled"]["strongest"]["pick"]["model"], "qwen-3-6-plus")
        self.assertEqual(s["uncontrolled"]["strong"]["pick"]["model"], "deepseek-v4-1-flash-uncensored")
        self.assertTrue(any("abliterated" in m["name"].lower() for m in s["uncontrolled"]["strong"]["missing"]))

    def test_badges(self):
        s = BR.catalog(self.app.lab, refresh=True)["slots"]
        cc, dol, ven = s["controlled"]["strongest"]["pick"], s["uncontrolled"]["quick"]["pick"], s["uncontrolled"]["strongest"]["pick"]
        self.assertEqual((cc["code"], cc["cost"]), ("✔", "plan"))
        self.assertEqual((dol["where"], dol["cost"], dol["code"]), ("🏠", "free", "❔"))
        self.assertEqual((ven["where"], ven["cost"]), ("🌐", "$"))

    def test_no_claude_and_dead_provider_fall_through(self):
        with mock.patch.object(BR, "claude_bin", lambda: ""):
            self.app.lab.lists.pop("openrouter")
            s = BR.catalog(self.app.lab, refresh=True)["slots"]
            self.assertIsNone(s["controlled"]["strongest"]["pick"])
            self.assertIsNone(s["controlled"]["strong"]["pick"])

    def test_find_and_proofs(self):
        b = BR.find(self.app.lab, "venice:qwen-3-6-plus")
        self.assertEqual((b["type"], b["strength"]), ("uncontrolled", "strongest"))
        with self.assertRaises(ValueError):
            BR.find(self.app.lab, "nope:x")
        BR.prove("ollama:dolphin3:8b", True)
        BR._cache["at"] = 0
        self.assertEqual(BR.catalog(self.app.lab)["slots"]["uncontrolled"]["quick"]["pick"]["code"], "✔")

    def test_applied_build_proves_the_builder(self):
        # 2026-11-27: Scott ✅ a change a model made → its 🔨 badge turns ✔
        from ailab import agent, config
        meta = config.home() / "projects" / "p1" / "agent"
        meta.mkdir(parents=True)
        (meta / "r9.meta.json").write_text(json.dumps({"provider": "ollama", "model": "dolphin3:8b"}))
        item = agent.hold_for_approval("p1", "r9", "/x/web/page.html", "hi")
        BR._cache["at"] = 0
        self.assertEqual(BR.catalog(self.app.lab, refresh=True)["slots"]["uncontrolled"]["quick"]["pick"]["code"], "❔")
        agent.set_approval_state(item["id"], "applied", target="/x/web/page.html")
        BR._cache["at"] = 0
        pk = BR.catalog(self.app.lab)["slots"]["uncontrolled"]["quick"]["pick"]
        self.assertEqual(pk["code"], "✔")
        self.assertIn("page.html", pk["proof"]["note"])

    def test_probe_proof_shows(self):
        # the server's 🧪 probe writes "<id>:talk" — it must show as 🗣✔, not leave the tile at ❔ (bug 2026-11-26)
        BR._cache["at"] = 0
        self.assertEqual(BR.catalog(self.app.lab, refresh=True)["slots"]["controlled"]["quick"]["pick"]["talk"], "❔")
        BR.prove("ollama:llama3.1:8b:talk", True, "OK")
        BR._cache["at"] = 0
        pk = BR.catalog(self.app.lab)["slots"]["controlled"]["quick"]["pick"]
        self.assertEqual((pk["talk"], pk["code"]), ("✔", "❔"))


STREAM = "\n".join(json.dumps(x) for x in [
    {"type": "system", "subtype": "init", "session_id": "s-1"},
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "/x/ailab/web/index.html"}}]}},
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "TodoWrite", "input": {"todos": [
        {"content": "Make it calmer", "status": "completed"}, {"content": "Test", "status": "in_progress"}]}}]}},
    {"type": "assistant", "message": {"content": [{"type": "text", "text": "Done.\n\n1. Keep going ⭐ (recommended)\n2. Stop"}]}},
    {"type": "result", "subtype": "success", "session_id": "s-1", "total_cost_usd": 0.12, "result": "Done.",
     "permission_denials": [{"tool_name": "Bash", "tool_input": {"command": "npm run build"}}]}])


class Stream(Base):
    def test_parse(self):
        s = LC.parse_stream(STREAM + "\nnot json")
        self.assertEqual(s["session"], "s-1")
        self.assertTrue(s["done"])
        self.assertIn("Keep going", s["text"])
        self.assertEqual([t["icon"] for t in s["tools"]], ["📖", "🗒"])
        self.assertEqual(s["tools"][0]["what"], "index.html")
        self.assertEqual(s["todos"][1]["status"], "in_progress")
        self.assertEqual(s["denials"][0]["allow"], "Bash(npm run:*)")
        self.assertAlmostEqual(s["cost"], 0.12)

    def test_cmd_has_rules_allowlist_and_resume(self):
        c = {"cc_session": "", "allow_extra": ["Bash(npm run:*)"]}
        cmd = LC.cc_cmd(c, "hi", "/bin/claude")
        self.assertIn("stream-json", cmd)
        self.assertIn("acceptEdits", cmd)
        allow = cmd[cmd.index("--allowedTools") + 1]
        self.assertIn("Bash(git commit:*)", allow)
        self.assertIn("Bash(npm run:*)", allow)
        self.assertNotIn("safe_restart", allow)
        self.assertNotIn("--resume", cmd)
        c["cc_session"] = "s-1"
        self.assertEqual(LC.cc_cmd(c, "hi", "/bin/claude")[-2:], ["--resume", "s-1"])

    def test_allow_rejects_odd_patterns(self):
        c = LC.new(BR.find(self.app.lab, "cc"))
        with self.assertRaises(LC.ChatError):
            LC.allow(c["id"], "Bash(rm -rf /); evil")
        self.assertEqual(LC.allow(c["id"], "Bash(npm run:*)")["allow_extra"], ["Bash(npm run:*)"])


class Turns(Base):
    def launch(self, write=STREAM, commit=True):
        test = self

        class P:
            pid = 999999

            def __init__(self, cmd, stdout=None, **k):
                test.cmd = cmd
                stdout.write(write)
                stdout.flush()
                if commit:
                    (test.repo / "b.txt").write_text("other session\n")      # someone else's commit in the same minutes
                    test.g("add", "b.txt")
                    test.g("commit", "-qm", "other session")
                    (test.repo / "a.txt").write_text("two\n")
                    test.g("commit", "-qam", "calmer page")
                    h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=test.repo, capture_output=True, text=True).stdout.strip()
                    stdout.write("\n" + json.dumps({"type": "user", "message": {"content": [{"type": "tool_result",
                                 "content": f"[master {h}] calmer page\n 1 file changed"}]}}) + "\n")
                    stdout.write(write.splitlines()[-1] + "\n")

            def wait(self):
                return 0
        return P

    def test_cc_turn_end_to_end_and_undo(self):
        c = LC.new(BR.find(self.app.lab, "cc"), "/improve")
        with mock.patch.object(LC, "_scoped", lambda cmd, unit: cmd), \
                mock.patch("threading.Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))):
            c = LC.send(self.app, c["id"], "make it calmer", shooter=lambda *a: None, launcher=self.launch())
        c = LC.load(c["id"])
        t = c["turns"][0]
        self.assertIn("## Pick the size first", self.cmd[self.cmd.index("-p") + 1])   # first turn carries the lean starter
        self.assertEqual(t["state"], "done")
        self.assertEqual(c["cc_session"], "s-1")
        self.assertEqual([x["subject"] for x in t["commits"]], ["calmer page"])     # never the other session's
        self.assertIn("--add-dir", self.cmd)
        v = LC.view(self.app, c)
        self.assertFalse(v["busy"])
        c = LC.undo(c["id"], 1)
        self.assertTrue(c["turns"][0]["undone"])
        self.assertEqual((self.repo / "a.txt").read_text(), "one\n")
        self.assertTrue((self.repo / "b.txt").exists())                             # the other session's work stays
        with self.assertRaises(LC.ChatError):
            LC.undo(c["id"], 1)

    def test_busy_refuses_and_stop(self):
        c = LC.new(BR.find(self.app.lab, "cc"))
        c["turns"].append({"n": 1, "user": "x", "state": "running", "engine": "cc", "pid": 0, "start_head": ""})
        LC.save(c)
        with self.assertRaises(LC.ChatError):
            LC.send(self.app, c["id"], "again", shooter=lambda *a: None)
        self.assertTrue(LC.stop(c["id"])["turns"][0]["stopping"])

    def test_lab_turn_talks_and_keeps_history(self):
        c = LC.new(BR.find(self.app.lab, "ollama:dolphin3:8b"))
        self.app.lab.reply = "Plan:\n1. Calmer ⭐ (recommended)\n2. Bigger"
        with mock.patch("threading.Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))):
            LC.send(self.app, c["id"], "make it calmer", shooter=lambda *a: None)
            LC.send(self.app, c["id"], "1", shooter=lambda *a: None)
        c = LC.load(c["id"])
        self.assertEqual([t["state"] for t in c["turns"]], ["done", "done"])
        msgs = self.app.lab.calls[-1][2]
        self.assertEqual(msgs[0]["role"], "system")
        self.assertIn("🔨 Build", msgs[0]["content"])
        self.assertEqual([m["content"] for m in msgs[1:]], ["make it calmer", self.app.lab.reply, "1"])

    def test_empty_and_long_messages(self):
        c = LC.new(BR.find(self.app.lab, "cc"))
        with self.assertRaises(LC.ChatError):
            LC.send(self.app, c["id"], "  ")
        with self.assertRaises(LC.ChatError):
            LC.send(self.app, c["id"], "x" * (LC.MAX_MSG + 1))

    def test_shot_names_are_checked(self):
        c = LC.new(BR.find(self.app.lab, "cc"))
        self.assertIsNone(LC.shot_file(c["id"], "../chat.json"))
        self.assertIsNone(LC.shot_file(c["id"], "turn-1-before.png"))
        with self.assertRaises(LC.ChatError):
            LC.load("../../x")


class Api(unittest.TestCase):
    def test_routes(self):
        from tests.test_server import Srv

        class S(Srv):
            flags = {"agent": False}

            def runTest(self):
                with mock.patch.object(BR, "claude_bin", lambda: ""):
                    code, html, _ = self.req("/improve")
                    for must in ("/api/lchat/send", "/api/brains", 'id="msgin"', "🔒", "🔓"):
                        self.assertIn(must, html)
                    code, j, _ = self.req("/api/brains")
                    self.assertTrue(j["ok"])
                    self.assertEqual(set(j["types"]), {"controlled", "uncontrolled"})
                    code, j, _ = self.req("/api/lchat")
                    self.assertEqual(j["chats"], [])
                    code, j, _ = self.req("/api/lchat/new", {"brain": "nope:x"})
                    self.assertEqual(code, 400)
                    code, j, _ = self.req("/api/lchat/shot?id=zz&name=x")
                    self.assertEqual(code, 404)
        r = unittest.TestResult()
        S().run(r)
        self.assertEqual((r.errors, r.failures), ([], []))


if __name__ == "__main__":
    unittest.main()


class LeanStarter(unittest.TestCase):
    """2026-11-27: a one-line Claude Code job cost $0.28 on the full starter — the chat's first message is lean now."""

    def st(self):
        return {"handoff": "docs/HANDOFF_x.md", "craft": {"live": 3}}

    def test_quick_hint_and_no_pasted_lists(self):
        q = IM.chat_starter("rename the 🧪 tip", self.st())
        self.assertIn("quick job", q)
        self.assertIn("docs/HANDOFF_x.md", q)
        self.assertNotIn("Recent commits", q)
        self.assertNotIn("quick job**.", IM.chat_starter("x" * (IM.QUICK_CHARS + 1), self.st()))
        self.assertLess(len(q), len(IM.starter("rename the 🧪 tip", "chat", {**self.st(), "handoff_continue": "", "commits": [],
                                                                            "dirty": [], "dirty_n": 0,
                                                                            "craft": {"live": 3, "proposed": 0, "build": []}})) + 400)

    def test_no_picture_page(self):
        self.assertIn("none", LC.PAGES)
        from ailab import chatshots
        took = []
        with mock.patch.object(chatshots, "take", lambda *a, **k: took.append(a) or True):
            LC._shoot(mock.Mock(bind_port=1), {"id": "c"}, {"n": 1, "page": "none"}, "before")
            self.assertEqual(took, [])                                   # 🚫 = no picture
        self.assertTrue(callable(chatshots.take))


class QuietCommit(unittest.TestCase):
    def test_hash_named_in_the_reply_counts_but_tool_output_does_not(self):
        rows = [{"hash": "71477c7", "subject": "mine"}, {"hash": "aaaaaaa", "subject": "other session"}]
        with mock.patch.object(LC, "commits_since", lambda start: rows):
            raw = json.dumps({"type": "user", "content": "git log: aaaaaaa other session"})
            self.assertEqual(LC.own_commits("s", raw, "✅ committed 🔖 **71477c7**"), [rows[0]])
            self.assertEqual(LC.own_commits("s", raw, ""), [])



class PauseAndVoice(Base):
    """⏸ / ▶ / 🔊 / 📞 (Scott 2026-11-27)."""

    def proc_state(self, pid):
        return Path(f"/proc/{pid}/stat").read_text().split(") ", 1)[1][0]

    def test_pause_freezes_claude_and_resume_carries_on(self):
        p = subprocess.Popen(["sleep", "30"], start_new_session=True)
        try:
            c = LC.new(BR.find(self.app.lab, "cc"), "/")
            c["turns"].append({"n": 1, "user": "x", "state": "running", "pid": p.pid, "engine": "cc", "text": ""})
            LC.save(c)
            c = LC.pause(self.app, c["id"])
            time.sleep(0.2)
            self.assertEqual(self.proc_state(p.pid), "T")
            self.assertTrue(c["turns"][-1]["paused_at"])
            c = LC.resume(self.app, c["id"])
            time.sleep(0.2)
            self.assertIn(self.proc_state(p.pid), "SR")
            self.assertNotIn("paused_at", c["turns"][-1])
            with self.assertRaises(LC.ChatError):
                LC.resume(self.app, c["id"])
        finally:
            p.kill()

    def test_build_run_holds_between_steps(self):
        from ailab import agent
        run = SimpleNamespace(state="running", hold=False, pause=None, resume_hold=None)
        run.pause = lambda: setattr(run, "hold", True)
        run.resume_hold = lambda: setattr(run, "hold", False)
        self.app.agents = SimpleNamespace(get=lambda rid: run)
        c = LC.new(BR.find(self.app.lab, "cc"), "/")
        c["turns"].append({"n": 1, "user": "x", "state": "done", "run": "r1", "engine": "lab", "text": "ok"})
        LC.save(c)
        LC.pause(self.app, c["id"])
        self.assertTrue(run.hold)
        LC.resume(self.app, c["id"])
        self.assertFalse(run.hold)
        self.assertTrue(hasattr(agent.Run, "pause") and hasattr(agent.Run, "resume_hold"))

    def test_spoken_summary_and_voice_choices(self):
        t = "🔎 **Why** it stalled in `forge/rnd/run.py`\n```py\nx = 1\n```\nSee https://x.y/z\n1. ⭐ Build it (recommended)\n2. Stop"
        s = LC.spoken(t)
        self.assertNotIn("```", s)
        self.assertNotIn("http", s)
        self.assertNotIn("⭐", s)
        self.assertIn("run.py", s)
        self.assertIn("Option 1: Build it (recommended)", s)
        self.assertEqual(LC.spoken("🔊 **`chat_starter()`** is read aloud for 🔊 and 📞. _fine_"),
                         "chat_starter() is read aloud for read-aloud and calls. fine")      # live 05:06: "for and ." / "chatstarter"
        long = LC.spoken("word " * 400 + "\n1. Yes\n2. No")
        self.assertLess(len(long), 760)
        self.assertTrue(long.endswith("Option 2: No"))
        for said, want in (("one", "1"), ("Option two.", "2"), ("the star one", "1"), ("the recommended one", "1"),
                           ("two things to fix", ""), ("make it bigger", "")):
            self.assertEqual(LC.voice_choice(said, t), want, said)


class FocusG6(Turns):
    """🎯 G6 (2026-11-27): the Lab chat gets the Focus Pack — Claude Code once per focus, Lab models every turn."""

    def test_cc_gets_the_pack_once_per_focus(self):
        from ailab import guided as GD
        packs = []
        with mock.patch.object(GD, "focus_pack", lambda f, tier="indie": packs.append(tier) or f"# 🎯 Focus — {f['area']}"):
            c = LC.new(BR.find(self.app.lab, "cc"), "/improve")
            LC.set_focus(c["id"], {"project": "ailab", "area": "page:guided", "mode": "fix"})
            with mock.patch.object(LC, "_scoped", lambda cmd, unit: cmd), \
                    mock.patch("threading.Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))):
                LC.send(self.app, c["id"], "make it calmer", shooter=lambda *a: None, launcher=self.launch(commit=False))
                first = self.cmd[self.cmd.index("-p") + 1]
                self.assertIn("# 🎯 Focus — page:guided", first)
                self.assertEqual(packs, ["licensed"])
                c2 = LC.load(c["id"])
                self.assertEqual(c2["focus_sent"], "ailab|page:guided|fix")
                c2["cc_session"] = "s1"
                LC.save(c2)
                LC.send(self.app, c["id"], "again", shooter=lambda *a: None, launcher=self.launch(commit=False))
                self.assertNotIn("Focus", self.cmd[self.cmd.index("-p") + 1])        # same focus → not sent twice
                LC.set_focus(c["id"], {"project": "ailab", "area": "page:loop", "mode": ""})
                LC.send(self.app, c["id"], "now this", shooter=lambda *a: None, launcher=self.launch(commit=False))
                p3 = self.cmd[self.cmd.index("-p") + 1]
                self.assertIn("🎯 Focus changed", p3)
                self.assertIn("page:loop", p3)

    def test_lab_model_turn_gets_the_pack(self):
        from ailab import guided as GD
        with mock.patch.object(GD, "focus_pack", lambda f, tier="indie": f"# 🎯 Focus — {tier}"):
            c = LC.new(BR.find(self.app.lab, "ollama:dolphin3:8b"), "/improve")
            LC.set_focus(c["id"], {"project": "ailab", "area": "all", "mode": ""})
            with mock.patch("threading.Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))):
                LC.send(self.app, c["id"], "hello there", shooter=lambda *a: None)
        sys_msg = self.app.lab.calls[-1][2][0]["content"]
        self.assertIn("# 🎯 Focus —", sys_msg)


class GuidedFocusPack(unittest.TestCase):
    def test_clean_focus_and_no_project(self):
        from ailab import guided as GD
        self.assertIsNone(GD.clean_focus({}))
        self.assertIsNone(GD.clean_focus({"focus": {"project": " "}}))
        self.assertEqual(GD.clean_focus({"focus": {"project": "ailab", "area": "all", "mode": "fix", "x": 1}}),
                         {"project": "ailab", "area": "all", "mode": "fix", "label": ""})
        self.assertEqual(GD.focus_pack(None), "")


class AttachFiles(Turns):
    """📎 2026-11-28: files read on gandalf ride on the Lab chat message; the screen keeps only their names."""

    def test_cc_gets_the_block_and_view_hides_it(self):
        c = LC.new(BR.find(self.app.lab, "cc"), "/improve")
        take = lambda key: ("📎 Scott attached these…\n--- file 1: idea.png (image, 1 KB) ---\nTEXT: Build a recipe tracker",
                            [{"name": "idea.png"}])
        with mock.patch.object(LC, "_scoped", lambda cmd, unit: cmd), \
                mock.patch("threading.Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))):
            LC.send(self.app, c["id"], "", shooter=lambda *a: None, launcher=self.launch(commit=False), akey="lc-abc123", take=take)
        self.assertIn("recipe tracker", self.cmd[self.cmd.index("-p") + 1])
        t = LC.load(c["id"])["turns"][0]
        self.assertEqual((t["user"], t["files"]), ("📎 idea.png", ["idea.png"]))
        v = LC.view(self.app, LC.load(c["id"]))
        self.assertNotIn("attach", v["turns"][0])

    def test_still_reading_is_a_plain_error(self):
        c = LC.new(BR.find(self.app.lab, "cc"), "/improve")

        def take(key):
            raise ValueError("📎 still reading big.pdf — send when it shows ✅")
        with self.assertRaises(LC.ChatError):
            LC.send(self.app, c["id"], "hi", shooter=lambda *a: None, akey="lc-abc123", take=take)
        self.assertEqual(LC.load(c["id"])["turns"], [])


class Consolidate(Turns):
    """🔄 2026-11-28: every Lab chat on a project → one fresh chat seeded with the merged state (already read)."""

    def _chat(self, project, user, text="", commits=()):
        c = LC.new(BR.find(self.app.lab, "cc"), "/improve")
        c["focus"] = {"project": project, "area": "all", "mode": ""}
        c["turns"] = [{"n": 1, "user": user, "text": text, "state": "done", "commits": list(commits)}]
        return LC.save(c)

    def test_merges_project_chats_and_seeds_new_chat(self):
        self._chat("ailab", "fix the guided page", "done\ncontinue: continue guided from the 2026-11-27 handoff",
                   [{"hash": "abc12345", "subject": "guided calmer"}])
        self._chat("ailab", "now the loop page")
        self._chat("hermes", "unrelated hermes thing")
        self.app.lab.reply = "# WHERE THINGS STAND — ailab\n## ➡️ Next step\nfinish the loop page"
        nc = LC.consolidate(self.app, "ailab", BR.find(self.app.lab, "cc"))
        prov, model, msgs = self.app.lab.calls[-1]
        self.assertNotEqual(prov, "claude-code")                    # Claude Code can't merge inline → a Lab model does
        self.assertIn("2 chats on ailab", msgs[1]["content"])
        self.assertIn("[commit] abc12345 guided calmer", msgs[1]["content"])
        self.assertNotIn("unrelated hermes", msgs[1]["content"])
        self.assertEqual(nc["continue_phrase"], "finish the loop page")
        self.assertEqual(nc["focus"]["project"], "ailab")
        self.assertEqual(nc["brain"]["engine"], "cc")               # the new chat keeps Scott's brain
        self.assertEqual(len(nc["consolidated_from"]), 2)
        self.assertEqual(nc["turns"], [])

    def test_context_reaches_cc_first_prompt(self):
        c = LC.new(BR.find(self.app.lab, "cc"), "/improve")
        c["context"] = "# WHERE THINGS STAND — ailab"
        LC.save(c)
        with mock.patch.object(LC, "_scoped", lambda cmd, unit: cmd), \
                mock.patch("threading.Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))):
            LC.send(self.app, c["id"], "go", shooter=lambda *a: None, launcher=self.launch(commit=False))
        self.assertIn("WHERE THINGS STAND", self.cmd[self.cmd.index("-p") + 1])

    def test_needs_project_and_chats(self):
        with self.assertRaises(LC.ChatError):
            LC.consolidate(self.app, "", BR.find(self.app.lab, "cc"))
        with self.assertRaises(LC.ChatError):
            LC.consolidate(self.app, "nothing-here", BR.find(self.app.lab, "cc"))


class ContinueFrom(Consolidate):
    """➡️ 2026-11-28: a turn's continue line → fresh chat seeded with that turn, already read."""

    def test_continue_seeds_new_chat(self):
        c = self._chat("ailab", "fix guided", "all done\ncontinue: continue guided from the 2026-11-28 handoff")
        nc = LC.continue_from(c["id"], 1)
        self.assertNotEqual(nc["id"], c["id"])
        self.assertIn("all done", nc["context"])
        self.assertIn("fix guided", nc["context"])
        self.assertEqual(nc["continued_from"], c["id"])
        self.assertEqual(nc["focus"]["project"], "ailab")
        self.assertEqual(nc["brain"]["engine"], "cc")
        self.assertTrue(nc["continue_phrase"])

    def test_continue_needs_a_reply(self):
        c = self._chat("ailab", "hi")
        with self.assertRaises(LC.ChatError):
            LC.continue_from(c["id"], 1)
        with self.assertRaises(LC.ChatError):
            LC.continue_from(c["id"], 9)


class AutoLook(Base):
    """🔎 2026-11-30: the Lab's own brain gets read-only checks run for it in the same turn; changing commands never run."""

    def test_lab_turn_runs_readonly_checks_then_answers(self):
        if LC._autolook() is None:
            self.skipTest("~/hermes not on this machine")
        lab, said = self.app.lab, []

        def chat(project, prov, model, msgs, max_tokens=1024, task=""):
            said.append(list(msgs))
            return ChatResult("Looking.\n```bash\necho lab-look\n```" if len(said) == 1 else "It printed lab-look.", prov, model, 5, 5, 0.01, True)
        lab.chat = chat
        c = LC.new(BR.find(lab, "ollama:dolphin3:8b"))
        with mock.patch("threading.Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))):
            LC.send(self.app, c["id"], "is it there", shooter=lambda *a: None)
        t = LC.load(c["id"])["turns"][0]
        self.assertEqual((t["text"], t["state"], len(said)), ("It printed lab-look.", "done", 2))
        self.assertEqual((t["looks"][0]["cmd"], t["looks"][0]["out"], t["cost"]), ("echo lab-look", "lab-look", 0.02))
        self.assertIn("lab-look", said[1][-1]["content"])
        self.assertIn("Fewer questions", LC.RULES)

    def test_changing_command_is_left_as_a_chip(self):
        lab, said = self.app.lab, []
        lab.chat = lambda project, prov, model, msgs, max_tokens=1024, task="": (said.append(1), ChatResult("Run:\n```bash\nrm -rf x\n```", prov, model, 5, 5, 0.01, True))[1]
        c = LC.new(BR.find(lab, "ollama:dolphin3:8b"))
        with mock.patch("threading.Thread", lambda target, args, daemon: SimpleNamespace(start=lambda: target(*args))):
            LC.send(self.app, c["id"], "clean up", shooter=lambda *a: None)
        t = LC.load(c["id"])["turns"][0]
        self.assertEqual((len(said), t["looks"], t["state"]), (1, [], "done"))

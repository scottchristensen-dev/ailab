"""🕒 shared Mind M3 (2026-11-27): a picture → a 'looking' row → gandalf's description; Now lines in Mind (all for a
local model, only 'now' asks / fitting lines for a hosted one, never sensitive); Lab chat 📎; forget deletes the picture."""
from __future__ import annotations

import base64
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from ailab import memory as M
from ailab import mind, now

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 200


class FakeMCP:
    def __init__(self, caption="Iris Research chat: 'What phone do I test on' answered S24+.", state="done"):
        self.caption, self.state, self.calls = caption, state, []

    def call(self, tool, args):
        self.calls.append((tool, args))
        if tool == "vision_check":
            return {"ok": True, "key": "vis:1"}
        return {"state": self.state, "finished": True, "result": {"caption": self.caption, "model": "qwen3.5:4b"},
                "error": {"message": "card busy"}}


def app(mcp=None):
    return SimpleNamespace(lab=SimpleNamespace(mcp=mcp, providers={}), cfg={"flags": {"memory": True}})


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.env = mock.patch.dict(os.environ, {"AILAB_HOME": str(t / "lab"), "AILAB_NOW_PICS": str(t / "pics")})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()


class Observe(Base):
    def test_picture_is_described_on_gandalf(self):
        m = FakeMCP()
        r = now.observe(app(m), PNG, "lab-chat", wait=True)
        self.assertEqual(r["state"], "done")
        self.assertIn("S24+", r["text"])
        self.assertEqual(m.calls[0][0], "vision_check")
        self.assertEqual(m.calls[0][1]["question"], now.SCREEN_Q)
        p = now.pic_path(r)
        self.assertTrue(p and p.suffix == ".png")
        self.assertEqual(oct(p.stat().st_mode & 0o777), "0o600")

    def test_failures_keep_the_picture_and_say_why(self):
        r = now.observe(app(FakeMCP(state="failed")), PNG, wait=True)
        self.assertEqual((r["state"], r["text"]), ("failed", ""))
        self.assertIn("card busy", r["why"])
        r = now.observe(app(None), PNG, wait=True)
        self.assertIn("standalone", r["why"])
        r = now.observe(app(FakeMCP(caption="")), PNG, wait=True)
        self.assertEqual(r["state"], "failed")

    def test_background_and_decode(self):
        r = now.observe(app(FakeMCP()), PNG)
        self.assertEqual(r["state"], "looking")
        end = time.time() + 3
        while now.get(r["id"])["state"] == "looking" and time.time() < end:
            time.sleep(0.02)
        self.assertEqual(now.get(r["id"])["state"], "done")
        self.assertEqual(now.decode("data:image/png;base64," + base64.b64encode(PNG).decode()), PNG)
        for bad in ("", "aGVsbG8=", base64.b64encode(b"GIF89a" + b"x" * 100).decode()):
            with self.assertRaises(ValueError):
                now.decode(bad)

    def test_a_look_cut_off_by_a_restart_shows_failed(self):
        r = now.add("", "lab-chat", "picture", state="looking")
        now._update(r["id"], at=time.time() - now.MAX_WAIT_S - 200)
        self.assertEqual(now.get(r["id"])["state"], "failed")
        self.assertIn("restarted", now.view()[0]["why"])
        self.assertEqual(now.block("what is on the screen now", "local"), "")

    def test_forget_and_roll_off(self):
        r = now.observe(app(FakeMCP()), PNG, wait=True)
        p = now.pic_path(r)
        self.assertTrue(now.forget(r["id"])["ok"])
        self.assertFalse(p.exists())
        self.assertEqual(now.forget(r["id"])["code"], "gone")
        old = now.observe(app(FakeMCP()), PNG, wait=True)
        op = now.pic_path(old)
        now._update(old["id"], at=time.time() - 8 * 86400)
        now.add("fresh", "note")
        self.assertIsNone(now.get(old["id"]))
        self.assertFalse(op.exists())


class InMind(Base):
    def setUp(self):
        super().setUp()
        M.write_subject("claude-preferences", "how", [{"source": "claude-import", "text": "Blunt, facts first"}], "test")
        now.observe(app(FakeMCP()), PNG, "lab-chat", wait=True)
        now.add("Scott's therapist called about Tuesday", "note")
        now.add("ERASMUS crypto sleeve paused at 03:00", "note")

    def test_local_sees_newest_lines_in_the_task_block_not_the_always_block(self):
        c = mind.context("t", "hello", aud="local")
        self.assertIn("🕒 now", c["task"])
        self.assertIn("therapist", c["task"])
        self.assertNotIn("🕒", c["always"])
        self.assertIn("now", c["used"])

    def test_hosted_only_when_asked_about_now_and_never_sensitive(self):
        self.assertNotIn("🕒", mind.context("t", "what is the capital of France", aud="cloud")["text"])
        c = mind.context("t", "what are we working on right now", aud="cloud")
        self.assertIn("S24+", c["task"])
        self.assertNotIn("therapist", c["text"])
        c = mind.context("t", "is the erasmus crypto sleeve paused", aud="cloud")
        self.assertIn("sleeve paused", c["task"])


class LabChat(Base):
    def test_pics_note(self):
        from ailab import labchat as LC
        r = now.observe(app(FakeMCP()), PNG, wait=True)
        cc = LC._pics_note([r["id"], "nope"], True)
        self.assertIn(str(now.pic_path(r)), cc)
        self.assertIn("Read it", cc)
        lab = LC._pics_note([r["id"]], False)
        self.assertIn("S24+", lab)
        self.assertNotIn(str(now.pics()), lab)
        self.assertEqual(LC._pics_note([], True), "")
        self.assertIn(str(now.pics()), LC.cc_cmd({"turns": []}, "x", "/bin/claude"))

    def test_page_thumbnails_need_no_blob_urls(self):
        """2026-11-27 03:44 phone: blob: thumbnails showed broken — the Lab page CSP allows img-src 'self' data: only."""
        page = (Path(__file__).resolve().parents[1] / "ailab/web/improve.html").read_text()
        self.assertNotIn("createObjectURL", page)
        self.assertNotIn("Start the chat with a message first", page)
        self.assertIn('"/api/lchat/new", { brain: b.id, page: C.page, text, pics', page)   # akey + focus ride along since 11-28


class Routes(Base):
    def test_picture_note_forget(self):
        from ailab import config, server
        a = server.App(config.load({"flags": {"memory": True}}))
        c, d = a.now_post("picture", {"data": base64.b64encode(PNG).decode()})
        self.assertEqual((c, d["row"]["state"]), (200, "looking"))
        self.assertEqual(a.now_post("picture", {"data": "nope"})[0], 400)
        self.assertTrue(a.now_post("note", {"text": "testing Now"})[1]["ok"])
        self.assertEqual(a.now_post("note", {"text": " "})[0], 400)
        rows = a.now_get({})[1]["now"]
        self.assertEqual(rows[0]["text"], "testing Now")
        self.assertTrue(a.now_post("forget", {"id": rows[0]["id"]})[1]["ok"])
        off = server.App(config.load({"flags": {"memory": False}}))
        self.assertFalse(off.now_get({})[1]["ok"])


if __name__ == "__main__":
    unittest.main()

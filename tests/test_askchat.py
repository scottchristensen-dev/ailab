"""🚨 2026-11-27: a 🤖 Make run that went wrong → "Ask 💬 chat about this" → /improve#ask=<error typed in>.
Runs the page's own askChatText in node; checks the chat page reads #ask= and never sends by itself."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"


def _js_block(html: str, start: str, end: str) -> str:
    i = html.index(start)
    return html[i:html.index(end, i)]


@unittest.skipUnless(shutil.which("node"), "node not installed")
class AskChatText(unittest.TestCase):
    def run_js(self, p: dict, run: dict, step_n: int | None = None) -> str:
        html = (WEB / "index.html").read_text()
        code = _js_block(html, "const STATE = {", "/* ---------- 🎨 picture Looks")
        code = code[:code.index("function askChatBtn")]
        pick = f"run.steps.find(s => s.n === {step_n})" if step_n else "undefined"
        js = (code + f"\nconst p = {json.dumps(p)}, run = {json.dumps(run)};\n"
              f"process.stdout.write(askChatText(p, run, {pick}));")
        return subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, timeout=30).stdout

    def test_error_task_and_last_steps_go_in(self):
        steps = [{"n": i, "action": "run", "cmd": f"pytest {i}", "result": {"exit": 0, "output": "ok"}} for i in range(1, 6)]
        steps[3]["result"] = {"error": "ComfyUI said: out of memory " + "x" * 900}
        run = {"id": "r42", "state": "failed", "task": "Make a cat poster\nStyle: neon", "why": "Stopped after an error.", "steps": steps}
        t = self.run_js({"id": "cats", "name": "Cat posters"}, run)
        self.assertIn("📁 Cat posters · run r42 · ⚠️ Failed", t)
        self.assertIn("📝 Make a cat poster", t); self.assertNotIn("neon", t)
        self.assertIn("⚠️ Step 4 (run): ComfyUI said: out of memory", t)
        self.assertIn("ℹ️ Stopped after an error.", t)
        self.assertIn("#5 run pytest 5", t); self.assertNotIn("#2 run", t)          # only the last 3 steps
        self.assertLessEqual(len(t), 1800)

    def test_a_chosen_step_wins_and_huge_input_stays_short(self):
        steps = [{"n": 1, "action": "write", "path": "a.py", "result": {"error": "first bad"}},
                 {"n": 2, "action": "read", "path": "b.py", "result": {"error": "second bad"}}]
        run = {"id": "r1", "state": "stopped", "task": "y" * 5000, "why": "z" * 5000, "steps": steps}
        t = self.run_js({"id": "x"}, run, step_n=1)
        self.assertIn("⚠️ Step 1 (write): first bad", t)
        self.assertLessEqual(len(t), 1800)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class PagesParse(unittest.TestCase):
    def test_every_inline_script_parses(self):
        import tempfile
        for f in ("index.html", "improve.html"):
            for i, s in enumerate(re.findall(r'<script(?: type="module")?>(.*?)</script>', (WEB / f).read_text(), re.S)):
                with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False) as fh:
                    fh.write(s)
                r = subprocess.run(["node", "--check", fh.name], capture_output=True, text=True, timeout=30)
                Path(fh.name).unlink()
                self.assertEqual(r.returncode, 0, f"{f} script {i}: {r.stderr[:300]}")


class Wiring(unittest.TestCase):
    def test_make_pane_shows_the_button_only_after_a_run(self):
        html = (WEB / "index.html").read_text()
        self.assertIn('location.href = "/improve#ask=" + encodeURIComponent(askChatText(', html)
        self.assertIn('r.error && run.state !== "running" ? askChatBtn(p, run, s) : null', html)
        self.assertRegex(html, r"ASK_STATES\.includes\(run\.state\)")

    def test_chat_page_fills_the_box_and_never_sends(self):
        html = (WEB / "improve.html").read_text()
        blk = _js_block(html, "const ASK = ", "</script>")
        self.assertIn('$("msgin").value = ASK', blk)
        self.assertNotRegex(blk, r"lchat/(new|send)")                              # Scott taps ▶ himself
        self.assertTrue(re.search(r"history\.replaceState", blk))                   # a reload doesn't re-fill


if __name__ == "__main__":
    unittest.main()

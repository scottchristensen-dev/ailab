"""⭐ ratings · 🔁 change verdicts · ✅ accept (Scott 2026-11-25)."""
import tempfile
import unittest
from pathlib import Path

from ailab import ratings, refs

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


class Ratings(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "pictures").mkdir()
        for n in ("a", "b", "src"):
            (self.root / f"pictures/{n}.png").write_bytes(PNG)
        refs.pin(self.root, "pictures/src.png", role="who")

    def test_rate_rerate_credits_sources_once(self):
        r = ratings.rate(self.root, "pictures/a.png", 5, ["nailed", "bogus"], "run1", "a fox\nLook: x", ["pictures/src.png"])
        self.assertTrue(r["ok"]); self.assertEqual(r["row"]["reasons"], ["nailed"])
        ratings.rate(self.root, "pictures/a.png", 2, ["style"])
        e = refs._load(self.root)["pool"]["pictures/src.png"]
        self.assertEqual((e["stars_sum"], e["stars_n"]), (2, 1), "re-rate replaces, sources remembered")
        self.assertFalse(ratings.rate(self.root, "../x.png", 3)["ok"])
        self.assertFalse(ratings.rate(self.root, "pictures/nope.png", 3)["ok"])

    def test_verdict_tally_and_taste(self):
        ratings.rate(self.root, "pictures/a.png", 5, [], "r1", "a red fox by a lake")
        ratings.rate(self.root, "pictures/b.png", 1, ["words"], "r2", "a blue whale")
        ratings.verdict(self.root, "r3", "r1", "make it sunset", ["pictures/a.png"], ["pictures/b.png"], "better")
        v = ratings.verdict(self.root, "r3", "r1", "make it sunset", [], [], "worse")
        self.assertEqual(v["tally"], {"better": 0, "same": 0, "worse": 1}, "one verdict per change run")
        self.assertFalse(ratings.verdict(self.root, "r4", "", "x", [], [], "meh")["ok"])
        t = ratings.taste(self.root)
        self.assertEqual(t["loved"], ["a red fox by a lake"]); self.assertIn("📝 Ignored my words", t["low"][0])
        self.assertEqual(t["bad_changes"], ["make it sunset"])

    def test_accept_keeps_row(self):
        ratings.rate(self.root, "pictures/a.png", 4)
        a = ratings.accept(self.root, "pictures/a.png", "r1", "fox", ["pictures/src.png"])
        self.assertTrue(a["row"]["accepted"]); self.assertEqual(a["row"]["stars"], 4); self.assertEqual(a["row"]["from"], ["pictures/src.png"])


if __name__ == "__main__":
    unittest.main()


class MadeFrom(unittest.TestCase):
    def test_library_rating_credits_recorded_sources(self):
        root = Path(tempfile.mkdtemp()); (root / "pictures").mkdir()
        for n in ("out", "src"):
            (root / f"pictures/{n}.png").write_bytes(PNG)
        refs.pin(root, "pictures/src.png")
        refs.note_made(root, "pictures/out.png", ["pictures/src.png"])
        r = ratings.rate(root, "pictures/out.png", 5)                     # no sources sent (📚 Library)
        self.assertEqual(r["row"]["sources"], ["pictures/src.png"])
        self.assertEqual(refs.avg(refs._load(root)["pool"]["pictures/src.png"]), 5.0)


class EditFirst(unittest.TestCase):
    """🖼 Start from in use → Venice's edit model first (Scott 2026-11-25 pick 1)."""
    def test_queue_and_start(self):
        q = ["local/juggernaut-xl-v9", "venice/lustify"]
        self.assertEqual(refs.queue(q, True, True)[:2], list(refs.REF_MODELS))
        self.assertEqual(refs.queue(q, True, True, edit_first=True)[:2], [refs.REF_MODELS[1], refs.REF_MODELS[0]])
        root = Path(tempfile.mkdtemp()); (root / "pictures").mkdir()
        (root / "pictures/s.png").write_bytes(PNG)
        self.assertEqual(refs.start_source(root), "")
        refs.pin(root, "pictures/s.png", role="start")
        self.assertEqual(refs.start_source(root), "pictures/s.png")
        refs.unpin(root, "pictures/s.png")
        self.assertEqual(refs.start_source(root), "", "off = not used")


class Steer(unittest.TestCase):
    """⭐ ratings steer the picture route, inside one side only."""
    def test_steer(self):
        root = Path(tempfile.mkdtemp()); (root / "pictures").mkdir()
        for i in range(6):
            (root / f"pictures/{i}.png").write_bytes(PNG)
            refs.note_model(root, f"pictures/{i}.png", "local/juggernaut-xl-v9" if i < 3 else "local/flux2-klein-4b")
            ratings.rate(root, f"pictures/{i}.png", 1 if i < 3 else 5)
        st = ratings.model_stats(root)
        self.assertEqual(st["local/juggernaut-xl-v9"], {"avg": 1.0, "n": 3})
        order, why = ratings.steer(["local/juggernaut-xl-v9", "local/flux2-klein-4b", "venice/lustify"], st)
        self.assertEqual(order, ["local/flux2-klein-4b", "local/juggernaut-xl-v9", "venice/lustify"])
        self.assertIn("first", why); self.assertIn("last", why)
        self.assertEqual(ratings.steer(["venice/lustify", "local/flux2-klein-4b"], {}), (["venice/lustify", "local/flux2-klein-4b"], ""))


class Strength(unittest.TestCase):
    def test_strength(self):
        root = Path(tempfile.mkdtemp()); (root / "pictures").mkdir()
        (root / "pictures/s.png").write_bytes(PNG)
        refs.pin(root, "pictures/s.png", role="style")
        self.assertEqual(refs.strength(root, "pictures/s.png"), refs.STYLE_DEFAULT)
        self.assertEqual(refs.set_strength(root, "pictures/s.png", 5)["strength"], refs.STYLE_MAX)
        self.assertEqual(refs.set_strength(root, "pictures/s.png", "0.35")["strength"], 0.35)
        self.assertEqual(refs.strength(root, "pictures/s.png"), 0.35)
        self.assertFalse(refs.set_strength(root, "pictures/x.png", 1)["ok"])
        self.assertFalse(refs.set_strength(root, "pictures/s.png", "abc")["ok"])


class RoleGuess(unittest.TestCase):
    """❔ guess tightened 2026-11-25: older version of the 🖼 Start from → 👤 Who without the 👁; 👁 says subject/place/look."""
    def test_ancestor_skips_eyes_and_unclear_stays_auto(self):
        from unittest import mock
        root = Path(tempfile.mkdtemp()); (root / "pictures").mkdir()
        for n in ("orig", "nebula", "tex", "fog"):
            (root / f"pictures/{n}.png").write_bytes(PNG)
        refs.note_made(root, "pictures/nebula.png", ["pictures/orig.png"])
        refs.pin(root, "pictures/orig.png", role="start")
        refs.pin(root, "pictures/nebula.png", role="start")              # orig demoted to ❔
        refs.pin(root, "pictures/tex.png"); refs.pin(root, "pictures/fog.png")
        self.assertEqual(refs._load(root)["pool"]["pictures/orig.png"]["role"], "auto")
        answers = {"tex.png": {"subject": False, "place": False, "look": True}, "fog.png": {"subject": False, "place": False, "look": False}}
        seen = []
        def ask(run, data, pts, label=""):
            name = label.split()[1].rstrip(",")
            seen.append(name)
            return {"points": [{"what": k, "ok": v} for k, v in answers[name].items()]}
        with mock.patch("ailab.eyes.ask", ask):
            refs.guess_roles(None, root, refs.get(root))
        pool = refs._load(root)["pool"]
        self.assertNotIn("orig.png", seen, "no 👁 call for an older version of the Start from")
        self.assertEqual((pool["pictures/orig.png"]["role"], pool["pictures/orig.png"]["why"]), ("who", "older version of your 🖼 Start from"))
        self.assertEqual(pool["pictures/tex.png"]["role"], "style")
        self.assertEqual(pool["pictures/fog.png"]["role"], "auto", "no clear answer → stays ❔, not forced to 🎨 Style")
        self.assertEqual(refs.role_from_eyes({"subject": True, "look": True}), "who")
        self.assertEqual(refs.role_from_eyes({"place": True, "look": True}), "scene")
        refs.set_role(root, "pictures/orig.png", "scene")
        self.assertNotIn("why", refs._load(root)["pool"]["pictures/orig.png"])


class WhoWords(unittest.TestCase):
    """👤 who_stack 2026-11-26: Who photos give face + hair only when his words name clothes or an action."""
    def test_trigger(self):
        self.assertTrue(refs.who_words_needed("the same woman reading in a cafe, waist-up"))
        self.assertTrue(refs.who_words_needed("her in a red dress"))
        self.assertFalse(refs.who_words_needed("portrait of her"))
        self.assertFalse(refs.who_words_needed("a king in the evening light, painting style"))

    def test_picture_run_adds_line_only_with_who(self):
        src = (Path(refs.__file__).parent / "picture.py").read_text()
        self.assertIn('not edit_src and any(roles.get(_rel(run, x)) == "who"', src)
        self.assertTrue(refs.WHO_WORDS.endswith(": "))


class Props(unittest.TestCase):
    """🕶 battery 2026-11-26 (Scott pick 1): the 👁 checks each 👤 Who photo once for hats / sunglasses / things in hand."""
    def test_checked_once_and_shown(self):
        from unittest import mock
        root = Path(tempfile.mkdtemp()); (root / "pictures").mkdir()
        for n in ("b", "c"):
            (root / f"pictures/{n}.png").write_bytes(PNG)
        refs.pin(root, "pictures/b.png", role="who"); refs.pin(root, "pictures/c.png", role="style")
        calls = []
        def ask(run, data, pts, label=""):
            calls.append(label)
            return {"points": [{"what": pts[0]["what"], "ok": True}, {"what": pts[1]["what"], "ok": False}, {"what": pts[2]["what"], "ok": False}]}
        with mock.patch("ailab.eyes.ask", ask):
            out = refs.check_props(None, root, ["pictures/b.png", "pictures/c.png"])
            again = refs.check_props(None, root, ["pictures/b.png"])
        self.assertEqual(len(calls), 1, "once per photo, and only 👤 Who photos")
        self.assertEqual(out, [("pictures/b.png", ["🕶 sunglasses or glasses"])])
        self.assertEqual(again, out)
        row = next(r for r in refs.pool_view(root) if r["path"] == "pictures/b.png")
        self.assertEqual((row["props"], row["props_checked"]), (["🕶 sunglasses or glasses"], True))

    def test_error_leaves_it_unchecked(self):
        from unittest import mock
        root = Path(tempfile.mkdtemp()); (root / "pictures").mkdir()
        (root / "pictures/b.png").write_bytes(PNG)
        refs.pin(root, "pictures/b.png", role="who")
        with mock.patch("ailab.eyes.ask", lambda *a, **k: {"error": "down"}):
            self.assertEqual(refs.check_props(None, root, ["pictures/b.png"]), [])
        self.assertFalse(refs._load(root)["pool"]["pictures/b.png"].get("props_checked"))


class PropsRealEyes(unittest.TestCase):
    """live 2026-11-26: refs.Look must survive the real eyes.ask (picture.stage → save()); the first shim didn't."""
    def test_look_through_real_eyes(self):
        import base64 as b64
        class MCP:
            def call(self, tool, args=None):
                if tool == "vision_check":
                    self.n = len(args["points"]); return {"ok": True, "key": "vis:1", "model": "qwen3.5:4b"}
                if tool == "job_wait":
                    return {"state": "done", "finished": True, "result": {"caption": "a woman", "answers": [
                        {"n": i + 1, "yes": i == 0} for i in range(self.n)]}}
                return {"ok": True}
        class Lab:
            mcp = MCP()
        root = Path(tempfile.mkdtemp()); (root / "pictures").mkdir()
        (root / "pictures/b.png").write_bytes(PNG)
        refs.pin(root, "pictures/b.png", role="who")
        out = refs.check_props(refs.Look(Lab(), {}), root, ["pictures/b.png"])
        self.assertEqual(out, [("pictures/b.png", ["🕶 sunglasses or glasses"])])
        class Down:
            class mcp:
                @staticmethod
                def call(tool, args=None):
                    raise OSError("Hermes is not running")
        (root / "pictures/c.png").write_bytes(PNG)
        refs.pin(root, "pictures/c.png", role="who")
        self.assertEqual(refs.check_props(refs.Look(Down(), {}), root, ["pictures/c.png"]), [])
        row = next(r for r in refs.pool_view(root) if r["path"] == "pictures/c.png")
        self.assertIn("Hermes is not running", row["props_error"])

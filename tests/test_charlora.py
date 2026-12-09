"""🧬 Character LoRA (M6, 2026-12-08): picture set → approve (preview) → train (confirm) → status → A/B → use in the project."""
from __future__ import annotations

import base64
import io
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from ailab import charlora as CL
from ailab import charproj as CP
from ailab import makers_chat as MK
from tests.test_charproj import CARDS

WEB = Path(__file__).resolve().parents[1] / "ailab" / "web"
HTML = (WEB / "charproj.html").read_text(encoding="utf-8")


def png() -> bytes:
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (1400, 1800), (120, 90, 80)).save(b, "PNG")
    return b.getvalue()


class LoraMCP:
    def __init__(self, body):
        self.calls, self.body, self.train_state = [], body, "running"

    def call(self, tool, args=None):
        a = args or {}
        self.calls.append((tool, a))
        if tool == "cast_get":
            return dict(CARDS[a["id"]])
        if tool == "cast_layers":
            return {"layers": {"body": self.body}}
        if tool == "lora_train" and a.get("job"):
            st = {"key": a["job"], "state": self.train_state, "detail": {"steps": [{"t": "🧬 training 1200 steps"}], "usd": 0.21}}
            if self.train_state == "done":
                st["result"] = {"name": "char-cynthia-v1.safetensors"}
            return st
        if tool == "lora_train" and a.get("confirm"):
            return {"ok": True, "key": "lor:train-abcdef012345", "state": "running", "file": "char-cynthia-v1.safetensors"}
        if tool == "lora_train":
            return {"ok": True, "state": "preview", "file": "char-cynthia-v1.safetensors",
                    "plan": {"ok": True, "gpu": "RTX 3090 (24 GB)", "usd_hr": 0.163, "est_usd_max": 0.43, "steps": 1200, "max_min": 160}}
        raise AssertionError(tool)


class Lora(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AILAB_HOME"] = self.tmp.name
        d = Path(self.tmp.name)
        body = []
        for i, tag in enumerate(["view-front", "view-side", "view-back", "view-side-left"]):
            f = d / f"v{i}.png"
            f.write_bytes(png())
            body.append({"abs": str(f), "tags": [tag]})
        self.mcp = LoraMCP(body)
        self.p = CP.new("Cynthia desk", [CARDS["c-cyn-2"]], "adult")
        self.made = 0
        self._orig = MK.make_picture

        def fake_make(mcp, j, prompt, models, refs, name, shape="", bare=False, negative="", loras=None):
            self.made += 1
            self.last = {"prompt": prompt, "models": models, "loras": loras, "bare": bare}
            return {"b64": base64.b64encode(png()).decode(), "model": models[0], "usd": 0}
        MK.make_picture = fake_make

    def tearDown(self):
        MK.make_picture = self._orig
        self.tmp.cleanup()
        os.environ.pop("AILAB_HOME", None)

    def test_trigger_is_a_safe_made_up_word(self):
        self.assertEqual(CL.trigger_for("Cynthia"), "cynthiachr")
        self.assertRegex(CL.trigger_for("Zoë-Ann 2"), r"^[a-z][a-z0-9]{3,30}$")

    def test_full_flow(self):
        st = CL.build(self.p, "c-cyn-2", self.mcp, lambda t: None)
        self.assertEqual(st["state"], "ready")
        self.assertEqual(len(st["pics"]), CL.TARGET)
        self.assertEqual(self.made, CL.TARGET - 4)                       # 4 body views (the fake anchor path isn't a file)
        self.assertEqual(self.last["models"], [MK.REF_LOCAL])            # top-up is local Klein only ($0)
        d = CL.set_dir("c-cyn-2", 1)
        with zipfile.ZipFile(d / "set.zip") as z:
            names = z.namelist()
            self.assertIn("yours/000.jpg", names)                        # L1: yours/ + made/ folders
            self.assertIn(f"made/{CL.TARGET - 1:03d}.jpg", names)
            self.assertTrue(z.read("yours/000.txt").decode().startswith("cynthiachr person, "))
        from PIL import Image
        self.assertLessEqual(max(Image.open(d / "000.jpg").size), CL.LONG_SIDE)
        st = CL.drop(self.p, "c-cyn-2", "005")
        self.assertEqual(len(st["pics"]), CL.TARGET - 1)
        with self.assertRaises(CP.ProjError):
            CL.train(self.p, "c-cyn-2", self.mcp)                        # not approved yet → no money
        st = CL.approve(self.p, "c-cyn-2", self.mcp)
        self.assertEqual(st["state"], "approved")
        tool, a = self.mcp.calls[-1]
        self.assertEqual((tool, a.get("confirm"), a["lane"]), ("lora_train", None, "B"))
        st = CL.train(self.p, "c-cyn-2", self.mcp)
        self.assertEqual((st["state"], st["job"]), ("training", "lor:train-abcdef012345"))
        self.assertEqual(CL.refresh("c-cyn-2", 1, self.mcp)["state"], "training")
        self.mcp.train_state = "done"
        st = CL.refresh("c-cyn-2", 1, self.mcp)
        self.assertEqual((st["state"], st["file"]), ("trained", "char-cynthia-v1.safetensors"))
        self.assertEqual(CL.loras_for(self.p, ["Cynthia"]), ([], []))     # trained but not switched on here
        p = CL.use(self.p, "c-cyn-2", True)
        lor, trig = CL.loras_for(p, ["Cynthia"])
        self.assertEqual((lor[0]["name"], trig), ("char-cynthia-v1.safetensors", ["cynthiachr"]))
        v = CL.view(p)["loras"]["c-cyn-2"]
        self.assertTrue(v["on"] and v["state"] == "trained")

    def test_pic_stays_inside_the_folder(self):
        CL.build(self.p, "c-cyn-2", self.mcp, lambda t: None)
        self.assertTrue(CL.pic("c-cyn-2", 1, "000.jpg")[0])
        for bad in ("../state.json", "state.json", "000.txt", "/etc/passwd"):
            self.assertEqual(CL.pic("c-cyn-2", 1, bad), (b"", ""))

    def test_page_has_the_lora_box(self):
        for w in ("function loraBlock", "🧺 Make the picture set", "▶ Train (at most", "🧪 A/B", "do: 'use'", "training ? 20000"):
            self.assertIn(w, HTML)
        for w in ("do: 'outfit'", "Clothing will stay changeable", "This outfit becomes part of the character", "do: 'caption'",
                  "hlbGroup = 'set-'", "ap.disabled = blocked", "loraSum"):
            self.assertIn(w, HTML)


CYN = {"id": "c-cyn-2", "name": "Cynthia Vale", "brief": "short, dark wavy hair, green eyes, slim",
       "traits": {"hair_colour": "black", "skin_tone": "olive", "build": "athletic"}}


class Captions(unittest.TestCase):
    def test_identity_strip_cynthia_like_card(self):
        ident = CL.identity(CYN, {"look": {"notes": "freckled cheeks"}})
        t = CL.strip("Cynthia brushes her dark wavy hair by the window, Cynthia's green eyes tired, slim and athletic, "
                     "olive skin glowing, black hair loose, freckled, Vale smiles, short skirt", ident)
        low = t.lower()
        for bad in ("cynthia", "vale", "dark", "wavy", "green", "slim", "athletic", "olive", "black", "freckled"):
            self.assertNotRegex(low, r"\b" + bad + r"\b", t)
        for keep in ("brushes her hair", "window", "eyes tired", "skin glowing", "short skirt"):
            self.assertIn(keep, low)

    def test_caption_order_and_empty_parts(self):
        c = CL.caption("cynthiachr", "woman", {"framing": "close-up", "pose": "", "expression": "smiling", "outfit": "bare",
                                               "backdrop": "grey", "light": "soft light"})
        self.assertEqual(c, "cynthiachr woman, close-up, smiling, bare, grey, soft light")

    def test_class_word(self):
        self.assertEqual(CL.cls_for({"gender": "female"}), "woman")
        self.assertEqual(CL.cls_for({"traits": {"gender": "male"}}), "man")
        self.assertEqual(CL.cls_for({}), "person")

    def test_topups_interleave_all_three_kinds(self):
        t = CL.topups()
        self.assertEqual(len(t), 24)
        self.assertEqual([t[0], t[1], t[2]], [CL.TOPUP[0], CL.TOPUP_SCENE[0], CL.TOPUP_FACE[0]])
        self.assertEqual((CL.MIN_SET, CL.TARGET, len(CL.TOPUP), len(CL.TOPUP_SCENE), len(CL.TOPUP_FACE)), (15, 24, 12, 6, 6))


class SetL1(Lora):
    def test_outfit_modes(self):
        st = CL.build(self.p, "c-cyn-2", self.mcp, lambda t: None)
        self.assertEqual(st["outfit"], "body")
        self.assertTrue(all(", bare" in x["caption"] for x in st["pics"]))         # as created → "bare" stays promptable
        st = CL.outfit(self.p, "c-cyn-2", "signature")
        self.assertTrue(all(", bare" not in x["caption"] for x in st["pics"]))
        d = CL.set_dir("c-cyn-2", 1)
        self.assertNotIn(", bare", (d / "000.txt").read_text())
        self.assertEqual(CL.view(self.p)["loras"]["c-cyn-2"]["outfit"], "signature")
        with self.assertRaises(CP.ProjError):
            CL.outfit(self.p, "c-cyn-2", "hat")
        st = CL.build(self.p, "c-cyn-2", self.mcp, lambda t: None)                 # a rebuild keeps the mode
        self.assertEqual(st["outfit"], "signature")

    def test_lineage_skips_boards_made_with_a_lora(self):
        from ailab import charstory as CS
        p = CP.load(self.p["id"])
        bd = CS.board_dir(p["id"])
        bd.mkdir(parents=True, exist_ok=True)
        for k in (0, 1):
            (bd / f"beat-{k}.png").write_bytes(png())
        p["story"] = {"beats": [
            {"k": 0, "who": ["Cynthia"], "action": "Cynthia waters the plants", "board": {"file": "beat-0.png", "prompt": "x"}},
            {"k": 1, "who": ["Cynthia"], "action": "reads", "board": {"file": "beat-1.png", "prompt": "y",
                                                                      "loras": ["char-cynthia-v1.safetensors"]}}]}
        CP.save(p)
        skipped = []
        src = CL.sources(p, p["cast"][0], self.mcp, skipped)
        paths = [x[0] for x in src]
        self.assertIn(str(bd / "beat-0.png"), paths)
        self.assertNotIn(str(bd / "beat-1.png"), paths)
        self.assertEqual(skipped[0]["k"], 1)
        pose = next(x[1]["pose"] for x in src if x[0].endswith("beat-0.png"))
        self.assertNotIn("Cynthia", CL.strip(pose, CL.identity(CARDS["c-cyn-2"])))
        st = CL.build(p, "c-cyn-2", self.mcp, lambda t: None)
        self.assertEqual(len(st["skipped"]), 1)
        self.assertTrue(CL.view(p)["loras"]["c-cyn-2"]["skipped"])

    def test_doctor_blocks_and_warns(self):
        from PIL import Image, ImageDraw, ImageFilter
        st = CL.build(self.p, "c-cyn-2", self.mcp, lambda t: None)
        d = CL.set_dir("c-cyn-2", 1)
        import random
        for i, x in enumerate(st["pics"]):                                          # varied sharp pictures …
            rnd = random.Random(i)
            im = Image.new("RGB", (768, 1024), (rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255)))
            dr = ImageDraw.Draw(im)
            for _ in range(60):
                x0, y0 = rnd.randint(0, 700), rnd.randint(0, 950)
                dr.rectangle([x0, y0, x0 + rnd.randint(10, 80), y0 + rnd.randint(10, 80)], fill=tuple(rnd.randint(0, 255) for _ in range(3)))
            im.save(d / f"{x['n']}.jpg", quality=95)
        Image.open(d / "003.jpg").filter(ImageFilter.GaussianBlur(12)).save(d / "003.jpg")   # … one blurred
        Image.open(d / "004.jpg").save(d / "005.jpg")                                         # … one copy
        Image.open(d / "006.jpg").resize((500, 666)).save(d / "006.jpg")                      # … one small
        dr = CL.doctor(d, st)
        self.assertTrue(dr["ok"], dr["block"])
        self.assertIn("blurry", dr["per_pic"].get("003", []))
        self.assertTrue(any(f.startswith("near-copy of 004") for f in dr["per_pic"].get("005", [])))
        self.assertTrue(any(f.startswith("small") for f in dr["per_pic"].get("006", [])))
        self.assertIsNone(dr["face"])
        self.assertTrue(any("made pictures" in w for w in dr["warn"]))               # 20 of 24 made > 70 %
        (d / "002.txt").write_text("a person, standing")                              # trigger gone → block
        dr = CL.doctor(d, st)
        self.assertFalse(dr["ok"])
        self.assertTrue(any("missing" in b for b in dr["block"]))
        for n in ("007", "008", "009", "010"):
            (d / f"{n}.txt").write_text("cynthiachr person, same")
        self.assertTrue(any("share one caption" in b for b in CL.doctor(d, st)["block"]))
        st = CL.recaption(self.p, "c-cyn-2", "002", "a person, standing")             # inline edit → doctor → ✅ refused
        self.assertFalse(st["doctor"]["ok"])
        with self.assertRaises(CP.ProjError):
            CL.approve(self.p, "c-cyn-2", self.mcp)
        st = CL.recaption(self.p, "c-cyn-2", "002", "cynthiachr person, full body, standing")
        st["pics"] = st["pics"][:14]
        self.assertTrue(any("at least 15" in b for b in CL.doctor(d, st)["block"]))

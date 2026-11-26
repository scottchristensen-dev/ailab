"""🎬 Production (2026-11-26): crew-interview catalog, Scene/Extras task lines, prompt order, extras, saved Scenes, wiring."""
from __future__ import annotations

from pathlib import Path

from ailab import agent, batch, config, eyes, looks, picture, scene
from tests.test_agent import Base, Brain
from tests.test_picture import PicMCP
from tests.test_server import Srv

HTML = (Path(__file__).resolve().parent.parent / "ailab" / "web" / "index.html").read_text()
TASK = ("a girl with a red umbrella\nScene: shot=Close-up shot · angle=Looking up at them · setting=an abandoned mall · "
        "keepout=Cars · reference=Moebius · audio_mood=Silent\nExtras: 3 · a tired courier\nLook: Moody")


class Catalog(Base):
    def test_shape_and_no_name_shared_with_the_look(self):
        cat = scene.catalog()
        crew = {c["id"] for c in cat["crew"]}
        names = [i["n"].lower() for q in cat["questions"] for i in q.get("items", [])]
        self.assertEqual(len(names), len(set(names)))
        look_names = {i["n"].lower() for t in looks.catalog()["tabs"] for i in t["items"]}
        self.assertFalse(set(names) & look_names, "a scene chip must never repeat a 🎨 Look chip")
        self.assertTrue(all(not any(ch in n for ch in "·,;|=") for n in names))
        tabs = {t["id"] for t in looks.catalog()["tabs"]}
        for q in cat["questions"]:
            self.assertIn(q["crew"], crew)
            self.assertTrue(q.get("look") in tabs if q.get("look") else q.get("items"), q["id"])
        ids = [q["id"] for q in cat["questions"]]
        for want in ("subject", "action", "setting", "lighting", "mood", "angle", "shot", "lens", "dof", "composition", "palette",
                     "style", "texture", "weather", "time", "motion", "audio_mood", "audio_clarity", "negspace", "reference", "keepout"):
            self.assertIn(want, ids)
        self.assertEqual(cat["max_extras"], 4)


class Lines(Base):
    def test_parse_round_trip_and_limits(self):
        pairs = scene.from_task(TASK)
        self.assertEqual(pairs[:3], [("shot", "Close-up shot"), ("angle", "Looking up at them"), ("setting", "an abandoned mall")])
        self.assertEqual(scene.from_task(scene.line(pairs)), pairs)
        self.assertEqual(scene.extras_from(TASK), (3, ["a tired courier"]))
        self.assertEqual(scene.extras_from("x\nExtras: 9"), (4, []))
        self.assertEqual(scene.extras_line(2, ["a · b\nc"]), "Extras: 2 · a b c")
        self.assertEqual(scene.strip_lines(TASK), "a girl with a red umbrella\nLook: Moody")
        self.assertEqual(picture.own_words(TASK), "a girl with a red umbrella")
        self.assertEqual(eyes.split_task(TASK)[0], "a girl with a red umbrella")
        fixed = eyes.fix_task(TASK, [{"ok": False, "kind": "shown", "what": "the umbrella"}])
        self.assertTrue(fixed.startswith("a girl with a red umbrella\nChange: clearly show the umbrella\nScene: shot="), fixed)
        self.assertIn("\nExtras: 3 · a tired courier", fixed)
        self.assertEqual(batch.with_variation(TASK, "v").split("\n")[1], "Variation: v")

    def test_prompt_order_extras_negative_sound(self):
        mine = "a girl with a red umbrella"
        p, info = scene.apply(f"{mine}. Anime. rain falls. moody", mine, TASK, seed=1)
        self.assertTrue(p.startswith(f"{mine}. setting: an abandoned mall. Anime. rain falls. moody. Far behind the main subject, small and out of focus, 3 extras: a tired courier; "), p)
        self.assertEqual(scene.for_writer(TASK).count("Extras"), 0)
        self.assertIn("Scene: shot=", scene.for_writer(TASK))
        self.assertTrue(p.endswith("close-up shot, low-angle shot looking up, in the style of Moebius."), p)
        self.assertEqual(len(info["extras"]), 3)
        self.assertEqual(len(set(info["extras"])), 3)
        self.assertNotIn("Sound", p)
        v, _ = scene.apply(mine, mine, TASK, kind="video", seed=1)
        self.assertTrue(v.endswith("Sound: no sound."), v)
        self.assertEqual(scene.negative(TASK, "text"), "text, cars, vehicles")
        self.assertEqual(scene.apply("x", "x", "x\nLook: Moody"), ("x", {}))
        long, li = scene.apply(mine + ". " + "w " * 720, mine, TASK, seed=1)
        self.assertLess(len(li["tail"]), 3)                                      # only tail answers give way to the limit

    def test_saved_scenes(self):
        r = scene.save("Rain noir", {"scene": [["shot", "Close-up shot"], ["x", ""]], "extras": {"n": 7, "descs": ["a", "b"]}, "look": ["Moody"]})
        self.assertEqual(r["saved"], [{"name": "Rain noir", "scene": [["shot", "Close-up shot"]], "look": ["Moody"], "extras": {"n": 4, "descs": ["a", "b"]}}])
        self.assertFalse(scene.save("", {"scene": [["shot", "x"]]})["ok"])
        self.assertFalse(scene.save("n", {})["ok"])
        self.assertEqual(scene.delete("rain NOIR")["saved"], [])

    def test_samples_only_inside_the_folder(self):
        d = scene.samples_dir()
        d.mkdir(parents=True)
        (d / "base.jpg").write_bytes(b"x")
        (d / (scene.sample_name("angle", "Looking up at them") + ".jpg")).write_bytes(b"y")
        self.assertEqual(scene.samples(), {"base": "base.jpg", "have": {"angle__looking-up-at-them": "angle__looking-up-at-them.jpg"}})
        self.assertIsNone(scene.sample_file("../saved_scenes.json"))
        self.assertTrue(scene.sample_file("base.jpg"))


class SceneRun(Base):
    def test_scene_reaches_the_picture_model(self):
        mcp = PicMCP()
        b = Brain(["soft rain falling"])
        b.mcp = mcp
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m", TASK, ctypes=["image"], ask_first=False)
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        args = mcp.args[mcp.calls.index("image_make")]
        self.assertTrue(args["prompt"].startswith("a girl with a red umbrella. setting: an abandoned mall. "), args["prompt"])
        self.assertIn("moody atmosphere. Far behind the main subject, small and out of focus, 3 extras: a tired courier; ", args["prompt"])
        self.assertNotIn("Extras:", b.calls[0])                                  # the writer never sees the extras
        self.assertIn("close-up shot, low-angle shot looking up, in the style of Moebius", args["prompt"])
        self.assertNotIn("Scene:", args["prompt"])
        self.assertNotIn("Extras:", args["prompt"])
        self.assertTrue(args["negative_prompt"].endswith("cars, vehicles"))
        self.assertIn("scene", [s["action"] for s in r.steps])

    def test_extras_switch_off_the_no_other_people_line(self):
        mcp = PicMCP()
        b = Brain(["in a park"])
        b.mcp = mcp
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m", "three women dancing\nExtras: 2", ctypes=["image"], ask_first=False)
        r.loop()
        self.assertNotIn("no other", mcp.args[mcp.calls.index("image_make")]["prompt"])


class Leads(Base):
    def test_extras_never_share_a_leads_colours_and_an_before_a_vowel(self):
        for seed in range(12):
            _s, made = scene.extras_words(4, [], seed, avoid="copper red hair in a long braid, wearing a purple outfit")
            self.assertEqual(len(made), 4)
            self.assertFalse([m for m in made if "copper red" in m or "purple" in m], made)
            self.assertFalse([m for m in made if " a orange" in m or " a emerald" in m or " a ivory" in m], made)

    def test_leads_only_for_a_production_run(self):
        class R:
            connected = True
        self.assertEqual(scene.leads(R(), "a fox\nLook: Moody"), [])
        self.assertTrue(scene.is_production("a fox\nExtras: 1"))


class Routes(Srv):
    def test_catalog_save_delete(self):
        code, r, _ = self.req("/api/scene")
        self.assertEqual(code, 200)
        self.assertTrue(r["ok"] and r["questions"] and r["crew"] and r["saved"] == [] and r["samples"] == {"base": "", "have": {}})
        code, r, _ = self.req("/api/scene/save", {"name": "S", "scene": [["lens", "Fisheye"]], "extras": {"n": 1}})
        self.assertEqual(r["saved"][0]["name"], "S")
        code, r, _ = self.req("/api/scene/delete", {"name": "s"})
        self.assertEqual(r["saved"], [])


class Page(Base):
    def test_page_has_the_scene_line_and_carries_it(self):
        for need in ("function productionPicker(p, look, ctl)", 'id: "agprod"', "task: look.text(prod.text(task.value))", "prod.fromText(text);",
                     "task.value = sceneStrip(lookStrip(text))", "/api/scene/save", "/api/cast/use", "🎲 Crew decides", "📋 Call sheet", "/api/scene/sample?f="):
            self.assertIn(need, HTML, need)
        self.assertEqual(HTML.count("prod.row, look.row, motion.row"), 2)

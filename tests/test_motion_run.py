"""🏃 Motion Presets M2/M5 runs (Scott 2026-11-25): the three ways in (write · pull from a video · save from a result)
end as a draft he names and saves; making pictures sends each moment's pose to a local SDXL model (a refusal falls back
to words and says so) and the cast anchors of who is in it; making video chains clips (pan-and-zoom here, $0) and joins
them; the ⛓ last-frame video path exists, off by default; the scene API turns words into blocks and back."""
from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from ailab import agent, batch, config, motion_fill, motion_make, motions as MO, timeline as TL, video
from ailab.mcp_client import HermesRefused
from tests.test_agent import Base, ChatResult
from tests.test_refs import RefMCP, png

WRITER = {"name": "Bench spot", "words": "person A presses the bar while person B spots",
          "roles": [{"label": "lifter"}, {"label": "spotter"}],
          "moments": [{"name": "unrack", "words": "person A lifts the bar off"}, {"name": "top", "words": "person A arms locked out"}],
          "star": 1, "shelves": ["lifting"]}


class Brain:
    def chat(self, project, prov, model, msgs, max_tokens=1024, cap_usd=None, task=""):
        sys = msgs[0]["content"]
        t = json.dumps(WRITER) if "motion preset" in sys else "strong light."
        return ChatResult(t, prov, model, 10, 5, 0.0, True)


class MotionMCP(RefMCP):
    def __init__(self, frames=None, refuse_pose=False, pose_down=False, face_drop=0, briefs=None, vis=None, **kw):
        super().__init__(**kw)
        self.frames, self.refuse_pose, self.pose_down, self.face_drop = frames or [], refuse_pose, pose_down, face_drop
        self.briefs, self.vis = briefs or {}, vis

    def call(self, tool, args=None):
        args = args or {}
        if tool == "motion_pull":
            self.calls.append(tool)
            self.args.append(args)
            return {"ok": True, "key": "mot:1", "state": "running"}
        if tool == "job_wait" and args.get("key") == "mot:1":
            return {"state": "done", "finished": True, "result": {
                "id": "mp-0123456789abcdef", "frames": self.frames, "people": 2, "poses": bool(self.frames and self.frames[0].get("skeleton_path")),
                "poses_note": "", "camera": "low tracking", "words": "Two people. Person A lifts while person B spots.",
                "start": 1.0, "end": 5.0, "picture": False}}
        if tool == "image_make" and self.face_drop and "/pictures/" in str((args.get("reference_images") or [""])[0]):
            self.face_drop -= 1                                  # M6 live 21:41: ComfyUI reset mid face pass
            self.calls.append(tool)
            self.args.append(args)
            return {"ok": True, "key": "img:drop", "state": "running"}
        if tool == "job_wait" and args.get("key") == "img:drop":
            return {"state": "failed", "finished": True, "error": {"message": "Picture failed: [Errno 104] Connection reset by peer"}}
        if tool == "image_make" and self.pose_down and args.get("pose_image"):
            self.calls.append(tool)
            self.args.append(args)
            raise HermesRefused("not_running", "The local picture service isn't running.", "systemctl --user start hermes-comfy")
        if tool == "image_make" and self.refuse_pose and args.get("pose_image"):
            self.calls.append(tool)
            self.args.append(args)
            raise HermesRefused("not_installed", "The pose model isn't installed.", "install_pose.sh --control")
        if tool == "cast_get":
            self.calls.append(tool)
            self.args.append(args)
            name = args["id"].split("-")[1].title()
            p = Path(self.anchor_dir) / f"{name}.png"
            p.write_bytes(png())
            return {"id": args["id"], "name": name, "brief": self.briefs.get(name, ""), "anchor_path": str(p)}
        if tool == "job_wait" and args.get("key") == "vis:1" and self.vis is not None:
            return {"state": "done", "finished": True, "result": {"caption": "two people", "answers": [
                {"n": i + 1, "q": q, "yes": self.vis[i] if i < len(self.vis) else None} for i, q in enumerate(self.points)]}}
        return super().call(tool, args)


class Motion(Base):
    def setUp(self):
        super().setUp()
        from ailab import picture_route
        orig = (picture_route.ready, picture_route.plan)
        picture_route.ready = lambda run: {"local/juggernaut-xl-v9"}
        picture_route.plan = lambda run, look, style, vm, forced: {"kind": "photo", "first": "local", "models": ["local/juggernaut-xl-v9"]}
        self.addCleanup(lambda: (setattr(picture_route, "ready", orig[0]), setattr(picture_route, "plan", orig[1])))
        self.assets = Path(self.tmp.name) / "assets"
        self.assets.mkdir()

    def run_(self, mcp, req, task="in a sunny gym", ctypes=("image",)):
        b = Brain()
        b.mcp = mcp
        mcp.anchor_dir = str(self.assets)
        r = agent.Run(b, config.load({"mode": "connected"}), self.project, "openrouter", "m", task, ctypes=list(ctypes),
                      batch=batch.norm(req, list(ctypes)))
        return r

    def frames(self, root):
        out = []
        for i in range(2):
            f = Path(self.tmp.name) / f"k{i}.jpg"
            f.write_bytes(png())
            s = Path(self.tmp.name) / f"pose{i}.png"
            s.write_bytes(png())
            out.append({"i": i, "t": 1.0 + 2 * i, "frame_path": str(f), "skeleton_path": str(s),
                        "people": [{"kps": [[0.3, 0.3, 0.9]] * 18}, {"kps": [[0.6, 0.3, 0.9]] * 18}]})
        return out

    # ---------- M2 three ways in
    def test_norms(self):
        self.assertIsNone(motion_fill.norm({"mode": "pull"}), "pull needs a clip")
        self.assertEqual(motion_fill.norm({"mode": "write", "words": "{A} waves"})["moments"], 4)
        self.assertEqual(batch.norm({"fill": {"mode": "write", "words": "x"}}, ["image"])["kind"], "motionfill")
        self.assertEqual(batch.norm({"motion": {"make": "video"}}, ["video"])["kind"], "motion")
        self.assertIsNone(batch.norm({"motion": {"make": "song"}}, ["image"]))

    def test_pull_from_video_then_save(self):
        m = MotionMCP()
        r = self.run_(m, {"fill": {"mode": "pull", "path": "videos/clip.mp4", "start": 1, "end": 5, "moments": 2}})
        (r.root / "videos").mkdir(parents=True, exist_ok=True)
        (r.root / "videos/clip.mp4").write_bytes(b"x" * 100)
        m.frames = self.frames(r.root)
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        self.assertEqual(m.args[m.calls.index("motion_pull")]["start"], 1.0)
        d = r.batch["draft"]
        self.assertEqual(d["star"], "top")
        self.assertTrue(d["poses"])
        self.assertIn("{A} presses the bar while {B} spots", d["words"])
        out = motion_fill.save(r.id, {"name": "My bench spot", "star": 0})
        self.assertTrue(out["ok"], out)
        p = MO.get(out["motion"]["id"])
        self.assertEqual((p["name"], p["camera"], p["source"]["kind"]), ("My bench spot", "low tracking", "video"))
        self.assertTrue(p["moments"][0]["star"] and MO.asset(p["id"], p["moments"][0]["pose"]))
        self.assertFalse(motion_fill.save(r.id, {})["ok"], "a draft is saved once")

    def test_save_roles_follow_his_edited_words(self):
        """M6 live: vision counted 4 people (A–D) but he keeps the 2 the motion is about — save must not refuse."""
        m = MotionMCP()
        r = self.run_(m, {"fill": {"mode": "pull", "path": "videos/clip.mp4", "start": 1, "end": 5, "moments": 2}})
        (r.root / "videos").mkdir(parents=True, exist_ok=True)
        (r.root / "videos/clip.mp4").write_bytes(b"x" * 100)
        m.frames = self.frames(r.root)
        r.loop()
        d = motion_fill.load_draft(r.id)
        d["preset"]["roles"] = [{"label": f"person {k}"} for k in "ABCD"]
        motion_fill.draft_file(r.id).write_text(json.dumps(d))
        out = motion_fill.save(r.id, {"name": "Crouch and talk", "words": "{A} and {B} crouch facing each other"})
        self.assertTrue(out["ok"], out)
        self.assertEqual([x["key"] for x in MO.get(out["motion"]["id"])["roles"]], ["A", "B"])

    def test_write_it(self):
        m = MotionMCP()
        r = self.run_(m, {"fill": {"mode": "write", "words": "{A} presses the bar while {B} spots", "roles": ["lifter", "spotter"],
                                   "feel": 0.9}})
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        self.assertNotIn("motion_pull", m.calls)
        out = motion_fill.save(r.id, {"name": "Written spot"})
        self.assertTrue(out["ok"], out)
        p = MO.get(out["motion"]["id"])
        self.assertEqual(p["words"], "{A} presses the bar while {B} spots", "his words kept exactly")
        self.assertGreater(p["feel"], 0.8)
        self.assertEqual(p["preview"], "preview.svg")

    def test_save_from_result_uses_the_result_file(self):
        m = MotionMCP()
        r = self.run_(m, {"fill": {"mode": "result", "path": "pictures/made.png", "prompt": "Mara lifts", "from_run": "abc"}})
        (r.root / "pictures").mkdir(parents=True, exist_ok=True)
        (r.root / "pictures/made.png").write_bytes(png())
        m.frames = self.frames(r.root)[:1]
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        self.assertTrue(m.args[m.calls.index("motion_pull")]["path"].endswith("made.png"))

    # ---------- M5 make it
    def scene(self, root):
        lift = MO.save({"name": "Bench spot", "words": "{A} presses the bar while {B} spots", "seconds": 4,
                        "moments": [{"name": "top", "words": "{A} arms locked out while {B} spots", "star": True, "pose": "poses/pose00.png"}]},
                       {"poses/pose00.png": self.frames(root)[0]["skeleton_path"]})["motion"]
        five = MO.save({"name": "High five", "words": "{A} and {B} high five", "seconds": 2,
                        "moments": [{"name": "slap", "words": "{A} and {B} palms meet", "star": True}]})["motion"]
        s = TL.blank(["Mara", "Jun", "Tess"])
        s["blocks"] = [{"preset": lift["id"], "who": {"A": "Mara", "B": "Jun"}, "dur": 4},
                       {"preset": five["id"], "who": {"A": "Mara", "B": "Jun"}, "dur": 2}]
        TL.save(root, s)

    def test_two_motions_at_once_make_one_side_by_side_still(self):
        """Proof 3 live 2026-11-26 10:59: crouch + high five at 0 s → Klein blended them. Now: one layout with the lift's
        skeleton in the left column (right column empty — the high five has no pose), then one face pass per side."""
        from ailab import picture_route
        orig = picture_route.ready
        picture_route.ready = lambda run: {"local/flux2-klein-4b", "local/juggernaut-xl-v9"}
        self.addCleanup(lambda: setattr(picture_route, "ready", orig))
        m = MotionMCP(briefs={"Mara": "Mara: a woman", "Jun": "Jun: a man", "Tess": "Tess: a woman", "Kai": "Kai: a man"})
        r = self.run_(m, {"motion": {"make": "picture"}})
        self.scene(r.root)
        s = TL.load(r.root)
        s["people"] = ["Mara", "Jun", "Tess", "Kai"]
        s["blocks"][1].update(who={"A": "Tess", "B": "Kai"}, start=0)
        TL.save(r.root, s)
        from ailab import cast
        cast.choose(r.root, "four", ["c-mara-000001", "c-jun-000002", "c-tess-000003", "c-kai-000004"])
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        imgs = [a for c, a in zip(m.calls, m.args) if c == "image_make"]
        self.assertEqual(len(imgs), 3, "one layout + a face pass per side — not one still per block")
        self.assertEqual(len(imgs[0]["pose_images"]), 2)
        self.assertTrue(imgs[0]["pose_images"][0].endswith("pose00.png") and imgs[0]["pose_images"][1] == "", "left = lift, right empty")
        self.assertIn("on the left:", imgs[0]["prompt"])
        self.assertIn("on the right:", imgs[0]["prompt"])
        self.assertIn("on the left side", imgs[1]["prompt"])
        self.assertEqual(len(imgs[1]["reference_images"]), 3, "the layout + the left pair only")
        self.assertIn("the woman becomes Mara", imgs[1]["prompt"])
        self.assertIn("on the right side", imgs[2]["prompt"])
        self.assertIn("/pictures/", imgs[2]["reference_images"][0], "pass 3 edits pass 2's picture")
        self.assertIn("the woman becomes Tess", imgs[2]["prompt"])
        self.assertEqual(len(r.pictures), 1, "steps aren't results")

    def test_pictures_send_pose_and_cast(self):
        from ailab import picture_route
        orig = picture_route.ready
        picture_route.ready = lambda run: {"local/flux2-klein-4b", "local/juggernaut-xl-v9"}
        self.addCleanup(lambda: setattr(picture_route, "ready", orig))
        m = MotionMCP()
        r = self.run_(m, {"motion": {"make": "picture"}})
        self.scene(r.root)
        from ailab import cast
        cast.choose(r.root, "duo", ["c-mara-000001", "c-jun-000002"])
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        imgs = [a for c, a in zip(m.calls, m.args) if c == "image_make"]
        self.assertEqual(len(imgs), 3, "pose + cast = two passes, then the pose-less still in one")
        self.assertTrue(imgs[0].get("pose_image", "").endswith("pose00.png"), "pass 1: the ⭐ moment's pose guides SDXL")
        self.assertNotIn("flux", imgs[0]["model"], "a pose goes to SDXL, never FLUX")
        self.assertFalse(imgs[0].get("reference_images"), "pass 1 carries no faces")
        self.assertNotIn("pose_image", imgs[1])
        self.assertEqual(len(imgs[1]["reference_images"]), 3, "pass 2: both anchors + the layout")
        self.assertEqual(imgs[1]["model"], "local/flux2-klein-4b", "pass 2: FLUX Klein draws the faces in")
        self.assertIn("/pictures/", imgs[1]["reference_images"][0], "the layout is the first reference — Klein edits it")
        self.assertTrue(all("/pictures/" not in x for x in imgs[1]["reference_images"][1:]), "then the cast anchors")
        self.assertIn("Edit picture 1", imgs[1]["prompt"])
        self.assertIn("Picture 2 shows", imgs[1]["prompt"], "each reference named by number")
        self.assertIn("Do not add anyone", imgs[1]["prompt"])
        self.assertNotIn("pose_image", imgs[2], "no pose → words only")
        self.assertIn("in a sunny gym", imgs[0]["prompt"], "his words lead")
        self.assertIn("Tess in the background", imgs[0]["prompt"])
        self.assertEqual(len(r.pictures), 2, "the layout is a step, not a result")

    def _face_drop_run(self, n):
        from ailab import picture, picture_route
        orig, osl = picture_route.ready, picture.time.sleep
        picture_route.ready = lambda run: {"local/flux2-klein-4b", "local/juggernaut-xl-v9"}
        picture.time.sleep = lambda s: None
        self.addCleanup(lambda: (setattr(picture_route, "ready", orig), setattr(picture.time, "sleep", osl)))
        m = MotionMCP(face_drop=n)
        r = self.run_(m, {"motion": {"make": "picture"}})
        self.scene(r.root)
        from ailab import cast
        cast.choose(r.root, "duo", ["c-mara-000001", "c-jun-000002"])
        r.loop()
        return m, r, [a for c, a in zip(m.calls, m.args) if c == "image_make"]

    def _eyes_run(self, vis):
        from ailab import picture_route
        orig = picture_route.ready
        picture_route.ready = lambda run: {"local/flux2-klein-4b", "local/juggernaut-xl-v9"}
        self.addCleanup(lambda: setattr(picture_route, "ready", orig))
        m = MotionMCP(briefs={"Mara": "Mara: a 30-year-old woman, red curls", "Jun": "Jun: a 40-year-old man, grey beard"}, vis=vis)
        r = self.run_(m, {"motion": {"make": "picture"}})
        self.scene(r.root)
        from ailab import cast
        cast.choose(r.root, "duo", ["c-mara-000001", "c-jun-000002"])
        r.loop()
        face = [a for c, a in zip(m.calls, m.args) if c == "image_make" and "/pictures/" in str((a.get("reference_images") or [""])[0])]
        return r, face[0]

    def test_eyes_place_the_woman_where_the_layout_has_her(self):
        """Live 2026-11-26 05:43: role order put the man's clothes on the woman. 👁 says man left, woman right."""
        r, face = self._eyes_run([False, True])
        self.assertIn("from left to right, become Jun, Mara", face["prompt"])
        self.assertTrue(face["reference_images"][1].endswith("Jun.png"), "picture 2 = the one on the left")
        self.assertIn("grey beard", face["prompt"], "each reference described from its brief")
        lay = [a for a in r.lab.mcp.args if a.get("pose_image")][0]
        self.assertIn("The main people: a woman and a man.", lay["prompt"], "the pose pass knows who is who")
        self.assertTrue(any(s["action"] == "eyes" and "Jun left" in s["why"] for s in r.steps))

    def test_eyes_unsure_gives_no_places(self):
        r, face = self._eyes_run([True, True])
        self.assertNotIn("left to right", face["prompt"])
        self.assertTrue(any(s["action"] == "eyes" and "couldn't tell" in s["why"] for s in r.steps))

    def test_face_pass_dropped_retries_once_locally(self):
        m, r, imgs = self._face_drop_run(1)
        face = [a for a in imgs if "/pictures/" in str((a.get("reference_images") or [""])[0])]
        self.assertEqual([a["model"] for a in face], ["local/flux2-klein-4b"] * 2, "same local model, one retry")
        self.assertTrue(any("one retry" in s["why"] for s in r.steps))

    def test_face_pass_never_falls_to_a_paid_editor(self):
        """M6 live 21:30 + 21:41: ComfyUI reset → qwen-edit ($0.04) ignored the faces and added a person."""
        m, r, imgs = self._face_drop_run(2)
        self.assertFalse(any(not str(a.get("model", "")).startswith("local/") for a in imgs), "nothing paid")
        self.assertTrue(any("not sent to a paid model" in s["why"] for s in r.steps))

    def test_pose_refused_falls_back_to_words(self):
        m = MotionMCP(refuse_pose=True)
        r = self.run_(m, {"motion": {"make": "picture"}})
        self.scene(r.root)
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        self.assertTrue(any(s.get("action") == "pose" and "not used" in s["why"] for s in r.steps))

    def test_posed_picture_never_falls_to_a_paid_model(self):
        """M6 live 20:24: ComfyUI down mid-pose → the retry was refused → venice/lustify made it ($) without the pose."""
        m = MotionMCP(pose_down=True)
        r = self.run_(m, {"motion": {"make": "picture"}})
        self.scene(r.root)
        r.loop()
        posed = [a for c, a in zip(m.calls, m.args) if c == "image_make" and a.get("pose_image")]
        self.assertTrue(posed)
        self.assertFalse(any(c == "image_make" and a["model"].startswith("venice/") and a.get("pose_image")
                             for c, a in zip(m.calls, m.args)))
        first = [a for c, a in zip(m.calls, m.args) if c == "image_make"]
        self.assertTrue(first[0]["model"].startswith("local/"), "the posed try is local")
        self.assertTrue(any(s.get("action") == "pose" and "not sent to a paid model" in s["why"] for s in r.steps))

    def test_pose_with_the_picture_service_off_makes_faces_only(self):
        """M6 live 20:45: no local SDXL ready → pass 1 must not go to Venice; one faces-and-words pass instead."""
        from ailab import picture_route
        orig = picture_route.ready
        picture_route.ready = lambda run: set()
        self.addCleanup(lambda: setattr(picture_route, "ready", orig))
        orig_plan = picture_route.plan
        picture_route.plan = lambda run, *a, **k: {**orig_plan(run, *a, **k), "models": ["venice/lustify-v8"]}
        self.addCleanup(lambda: setattr(picture_route, "plan", orig_plan))
        m = MotionMCP()
        r = self.run_(m, {"motion": {"make": "picture"}})
        self.scene(r.root)
        r.loop()
        self.assertTrue(any(s.get("action") == "pose" and "not sent to a paid model" in s["why"] for s in r.steps))
        first = next(a for c, a in zip(m.calls, m.args) if c == "image_make")
        self.assertNotIn("pose_image", first)
        self.assertNotIn("Edit the first picture", first["prompt"], "no layout pass happened")

    @unittest.skipUnless(shutil.which("ffmpeg"), "no ffmpeg")
    def test_video_chains_and_joins(self):
        m = MotionMCP()
        r = self.run_(m, {"motion": {"make": "video", "clips": "free"}}, ctypes=("video",))
        self.scene(r.root)
        pl = motion_make.plan(TL.load(r.root), "video", "free")
        self.assertEqual([c["start"] for c in pl["items"]][:1], ["picture"])
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        self.assertTrue(r.videos and (r.root / r.videos[-1]["path"]).is_file())

    def test_last_frame_path_is_off_by_default(self):
        row = next(p for p in video.all_paths() if p["id"] == "last_frame")
        self.assertFalse(row["on"])
        self.assertIn("last_frame", video.KINDS)

    @unittest.skipUnless(shutil.which("ffmpeg"), "no ffmpeg")
    def test_last_frame_grab(self):
        clip, out = Path(self.tmp.name) / "c.mp4", Path(self.tmp.name) / "l.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                        "-pix_fmt", "yuv420p", str(clip)], check=True, timeout=60)
        self.assertTrue(motion_make.last_frame(clip, out))

    def test_scene_api_words_and_add(self):
        from ailab.server import App
        app = App(config.load({}), lab=object())
        from ailab import preview
        root = preview.ensure_site("scratch")
        self.scene(root)
        _, v = app.motion_scene_get({"project": "scratch"})
        self.assertIn("Then Mara and Jun high five", v["words"])
        _, v2 = app.motion_scene_set({"project": "scratch", "words": "Mara and Jun high five. Then Mara and Jun bench spot"})
        self.assertEqual([v2["presets"][b["preset"]]["name"] for b in v2["resolved"]], ["High five", "Bench spot"])
        lift = next(k for k, p in v2["presets"].items() if p["name"] == "Bench spot")
        _, v3 = app.motion_scene_set({"project": "scratch", "add": {"preset": lift, "who": {"A": "Tess", "B": "Jun"}}})
        self.assertEqual(len(v3["resolved"]), 3)
        self.assertEqual(v3["plan"]["pictures"], 3)
        five = next(k for k, p in v2["presets"].items() if p["name"] == "High five")
        sc = v3["scene"]
        sc["blocks"].append({"preset": five, "who": {"A": "Kai", "B": "Lee"}, "start": 0, "dur": 2})
        _, v4 = app.motion_scene_set({"project": "scratch", "scene": sc})
        _, v5 = app.motion_scene_set({"project": "scratch", "add": {"preset": five, "who": {"A": "Tess", "B": "Jun"}}})
        new, last_tj = v5["scene"]["blocks"][-1], v5["scene"]["blocks"][2]
        self.assertEqual(new["after"], last_tj["id"], "Argus 2026-11-26: chained after Tess + Jun's own last motion, not Kai + Lee's")


class UI(unittest.TestCase):
    def test_wiring(self):
        html = (Path(__file__).resolve().parent.parent / "ailab" / "web" / "index.html").read_text()
        for bit in ("function motionPicker(", "motion.row", "motion.show(", "/api/motion/scene", "/api/motion/save", "/api/motions?",
                    "🏃 Use this motion", "🏃 Save its motion", "motionDraftCard(run", "motionFill:", "✂️ Split into shots ⭐",
                    "🖼 Make pictures ⭐", "Who does", "in the background", "tlgrip"):
            self.assertIn(bit, html, bit)


class FaceWordsTest(unittest.TestCase):
    """M6 live 20:52: 'faces from the other references' → only Ben's applied. Pass 2 names each picture."""

    def test_names_each_reference_and_places_left_to_right(self):
        from ailab import motion_make as MM
        box = {"box": [0.1, 0.2, 0.4, 0.9]}
        self.assertTrue(MM.main_left_to_right([box, box, box], 2), "two cast + a background person")
        self.assertFalse(MM.main_left_to_right([box], 2), "fewer skeletons than cast → no side guess")
        self.assertFalse(MM.main_left_to_right(None, 2))
        w = MM.face_words([("Aria", "/a.png"), ("Ben", "/b.png")], True)
        self.assertIn("Picture 2 shows Aria; picture 3 shows Ben", w)
        self.assertIn("from left to right, become Aria, Ben", w)
        w2 = MM.face_words([("Aria", "/a.png"), ("Ben", "/b.png")], False)
        self.assertNotIn("left to right", w2)
        self.assertIn("a different person each", w2)
        self.assertEqual(MM.face_words([], True), "")



class SexTest(unittest.TestCase):
    def test_reads_the_brief(self):
        from ailab import motion_make as MM
        self.assertEqual(MM.sex("Aria: a 38-year-old woman, short"), "woman")
        self.assertEqual(MM.sex("Ben: a 42-year-old man, lanky"), "man")
        self.assertEqual(MM.sex("Kit: a person"), "")


class MainBoxTest(unittest.TestCase):
    def test_box_around_the_biggest_people(self):
        from ailab import motion_make as MM
        ppl = [{"box": [0.2, 0.25, 0.47, 0.95]}, {"box": [0.47, 0.2, 0.8, 0.95]}, {"box": [0.95, 0.0, 1.0, 0.4]}]
        self.assertEqual(MM.main_box(ppl, 2), [0.16, 0.16, 0.84, 0.99], "the tiny background person is left out")
        self.assertIsNone(MM.main_box([], 2))

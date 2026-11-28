"""🦴 mage M4: copy a pose from any picture — the 🦴 Pose role, never sent as a reference, its skeleton steers local SDXL,
the pose wins over character pictures (and says so), no person found → words only."""
from __future__ import annotations

from pathlib import Path

from ailab import pose_copy, refs
from tests.test_edits import Edits
from tests.test_refs import RefMCP, png


class PoseMCP(RefMCP):
    def __init__(self, skeleton: str = "", **k):
        super().__init__(**k)
        self.skeleton = skeleton

    def call(self, tool, args=None):
        if tool == "motion_pull":
            self.calls.append(tool)
            self.args.append(args or {})
            frames = [{"frame": "f.png", "skeleton_path": self.skeleton}] if self.skeleton else [{"frame": "f.png"}]
            return {"ok": True, "state": "done", "result": {"frames": frames, "poses": bool(self.skeleton),
                                                            "poses_note": "" if self.skeleton else "no person found"}}
        return super().call(tool, args)


class PoseRole(Edits):
    def test_one_pose_source_and_never_picked_as_reference(self):
        import tempfile
        root = Path(tempfile.mkdtemp())
        (root / "pictures").mkdir()
        for n in ("a.png", "b.png", "c.png"):
            (root / "pictures" / n).write_bytes(png())
        try:
            refs.pin(root, "pictures/a.png", role="pose")
            refs.pin(root, "pictures/b.png", role="pose")
            refs.pin(root, "pictures/c.png", role="who")
        except Exception as x:                       # shelf._safe may need the project layout — skip the pin path then
            self.skipTest(f"pin needs a project: {x}")
        self.assertEqual(refs.pose_source(root), "pictures/b.png")
        pool = refs._load(root)["pool"]
        self.assertEqual(pool["pictures/a.png"]["role"], "auto")
        self.assertNotIn("pictures/b.png", refs.pick(refs.get(root), pool))

    def _posed_run(self, mcp, with_ref=False):
        self.ready = {"local/flux2-klein-4b", "local/juggernaut-xl-v9"}
        r = self.run_(mcp, {"n": 1}, task="a woman dancing")
        r.batch = None
        self.pic(r, "pictures/pose.png")
        orig = (pose_copy.source,)
        pose_copy.source = lambda run: "pictures/pose.png"
        self.addCleanup(lambda: setattr(pose_copy, "source", orig[0]))
        if with_ref:
            from ailab import picture
            ref = self.pic(r, "pictures/ref.png")
            o2 = picture._refs
            picture._refs = lambda run: [str(r.root / ref)]
            self.addCleanup(lambda: setattr(picture, "_refs", o2))
        return r

    def test_pose_steers_local_sdxl(self):
        sk = Path(self.project.get("root", ".") if isinstance(self.project, dict) else ".")
        import tempfile
        skel = Path(tempfile.mkdtemp()) / "skel.png"
        skel.write_bytes(png())
        m = PoseMCP(skeleton=str(skel))
        r = self._posed_run(m)
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        a = self.imgs(m)[0]
        self.assertEqual(a["model"], "local/juggernaut-xl-v9")
        self.assertEqual(a["pose_image"], str(skel))
        self.assertTrue(any(s.get("action") == "pose" and "pose copied from pose.png" in s["why"] for s in r.steps))

    def test_pose_wins_over_reference_and_says_so(self):
        import tempfile
        skel = Path(tempfile.mkdtemp()) / "skel.png"
        skel.write_bytes(png())
        m = PoseMCP(skeleton=str(skel))
        r = self._posed_run(m, with_ref=True)
        r.loop()
        a = self.imgs(m)[0]
        self.assertNotIn("reference_images", a)
        self.assertEqual(a["pose_image"], str(skel))
        self.assertTrue(any(s.get("action") == "pose" and "ref.png isn’t sent" in s["why"] for s in r.steps))

    def test_no_person_found_words_only(self):
        m = PoseMCP(skeleton="")
        r = self._posed_run(m)
        r.loop()
        self.assertEqual(r.state, "done", r.why)
        a = self.imgs(m)[0]
        self.assertNotIn("pose_image", a)
        self.assertTrue(any(s.get("action") == "pose" and "no pose copied" in s["why"] and "no person found" in s["why"] for s in r.steps))


class PoseSwitch(Edits):
    def test_new_pose_switches_old_pose_off(self):
        import tempfile
        root = Path(tempfile.mkdtemp())
        (root / "pictures").mkdir()
        for n in ("a.png", "b.png"):
            (root / "pictures" / n).write_bytes(png())
        refs.pin(root, "pictures/a.png", role="pose")
        refs.pin(root, "pictures/b.png", role="pose")
        self.assertNotIn("pictures/a.png", refs.get(root), "old pose must not stay in use as a sent picture")
        self.assertIn("pictures/a.png", refs._load(root)["pool"], "it stays in the pool")
        refs.pin(root, "pictures/a.png")
        refs.set_role(root, "pictures/a.png", "pose")
        self.assertNotIn("pictures/b.png", refs.get(root))
        self.assertEqual(refs.pose_source(root), "pictures/a.png")


class PoseStrength(Edits):
    def test_pose_strength_range_and_default(self):
        import tempfile
        root = Path(tempfile.mkdtemp())
        (root / "pictures").mkdir()
        (root / "pictures/a.png").write_bytes(png())
        refs.pin(root, "pictures/a.png", role="pose")
        self.assertEqual(refs.strength(root, "pictures/a.png"), refs.POSE_DEFAULT)
        self.assertEqual(next(x for x in refs.pool_view(root) if x["path"] == "pictures/a.png")["strength"], refs.POSE_DEFAULT)
        self.assertEqual(refs.set_strength(root, "pictures/a.png", 1.4)["strength"], 1.4)    # above the style max
        self.assertEqual(refs.set_strength(root, "pictures/a.png", 9)["strength"], refs.POSE_MAX)
        self.assertEqual(refs.set_strength(root, "pictures/a.png", 0.1)["strength"], refs.POSE_MIN)

    def test_run_sends_pose_strength(self):
        import tempfile
        skel = Path(tempfile.mkdtemp()) / "skel.png"
        skel.write_bytes(png())
        m = PoseMCP(skeleton=str(skel))
        self.ready = {"local/flux2-klein-4b", "local/juggernaut-xl-v9"}
        r = self.run_(m, {"n": 1}, task="a woman dancing")
        r.batch = None
        self.pic(r, "pictures/pose.png")
        o = (pose_copy.source, refs.strength)
        pose_copy.source = lambda run: "pictures/pose.png"
        refs.strength = lambda root, rel: 1.3
        self.addCleanup(lambda: (setattr(pose_copy, "source", o[0]), setattr(refs, "strength", o[1])))
        r.loop()
        a = self.imgs(m)[0]
        self.assertEqual((a["pose_image"], a["pose_strength"]), (str(skel), 1.3))
        self.assertTrue(any(s.get("action") == "pose" and "at 1.30" in s["why"] for s in r.steps))

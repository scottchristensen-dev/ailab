# HANDOFF 2026-11-27 — mage M5: 2 LoRAs end to end → found a node clash with 🦴 Pose

Scott 18:40 "continue … M5 strengths" (option 1). M5 strengths already committed: hermes `d975b9cd`, ailab `9972002`.

## Live test (Chrome, Lab :8850, project image testing)
- 🧩 shelf: 8 LoRAs, per-kind starts right (shading 0.80 · painting 0.70 · detail 1.00). Ticked 2.5D Cel 0.80 + Soft Watercolor (La9y) 0.70 → saved, chips show on the LoRAs line.
- Project also has a 🦴 Pose ref in use. Start → **ComfyUI HTTP 400** "Return type mismatch between linked nodes", node 10 got a CONTROL_NET.
- Cause: `mcp_loras.chain()` put LoRAs on nodes 40–42; `pose.with_pose()` runs after it and writes 40–42 (skeleton, ControlNetLoader, apply). So the ⚡ speed LoRA (node 10) read the ControlNet.

## Fixed — NOT committed, NOT live
- hermes `forge/projects/mcp_loras.py`: `LORA_NODE = 800`; LoRAs on 800–802 (clear of pose 40–45, edit 60–71, motion 600+, video 90–92).
- `forge/projects/tests/test_loras.py`: ids updated + `test_chain_then_pose_keeps_both` (every `model` link must point at a checkpoint or LoRA). test_loras 14 + images/motion 62 pass.
- Finding `m5-two-loras-plus-pose-live` added to `~/hermes-data/ailab/_findings/2026-11-27-mage-lessons.json`.

## To go live (gandalf)
```
cd ~/hermes && git add forge/projects/mcp_loras.py forge/projects/tests/test_loras.py && git commit -m "loras: own node range 800+ so 🦴 pose can't overwrite them (mage M5 live)" && cd ~/ailab && git add docs/HANDOFF_2026-11-27_mage-M5-two-loras.md && git commit -m "docs: M5 two-LoRA live handoff" && systemctl --user restart hermes-mcp
```
Then re-run: Lab → image testing → same prompt → Start (LoRAs are still ticked). Check the Steps line shows 🧩 both LoRAs + La9y trigger, and the picture is soft cel/watercolour.

```craft
kind: picture
when: a local SDXL picture uses LoRAs and a 🦴 pose (or any other graph wrapper) together
do: Each graph wrapper owns its own node-id range (pose 40–45, edit 60–71, motion 600+, LoRAs 800+). A new wrapper picks a free range and gets a test that stacks it with the others.
why: 2026-11-27 live: LoRAs on 40–42 + pose on 40–42 → ComfyUI 400 "Return type mismatch" on node 10.
```

Continue: `continue mage lessons from the 2026-11-27 M5 two-LoRAs handoff`

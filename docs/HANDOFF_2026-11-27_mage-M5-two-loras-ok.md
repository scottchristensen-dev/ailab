# HANDOFF 2026-11-27 — mage M5: 2 LoRAs + 🦴 Pose work end to end

Scott 18:46 "1". Node-clash fix committed: hermes `e7245482` (LoRAs on nodes 800+).

## Live re-run (Chrome, Lab :8850, image testing)
- Same prompt, 🦴 Pose 1.40 + 2.5D Cel 0.80 + Soft Watercolor (La9y) 0.70, Illustrious → **done in 42 s, $0**.
- Hermes audit: `image_make` args had `loras` + `pose_image`; job `img:3d4a632c9363` ok.
- Picture: `~/hermes-data/ailab/image-testing/pictures/20261127-184751-a-girl-with-silver-hair-in-a-red-hoodie-.png` — matches the words, pose followed, cel shading clear, watercolour faint.
- **Open 1:** crackled mosaic texture on the ground and city lights. Unknown source (2 LoRAs stacked, pose 1.40, or "watercolor" words + cel LoRA). Needs an A/B.
- **Open 2:** "✍️ The prompt it used" shows the written prompt without the La9y trigger. The trigger is added after (`loras.add_triggers`, unit-tested) — not confirmed live from the UI.
- Finding `m5-two-loras-plus-pose-live-ok` added.

## Next options
1. A/B on seed: none · Cel only · La9y only · both · both at 0.5 — find the mosaic source, set a "2 LoRAs → lower each" rule ⭐
2. Show added trigger words in "✍️ The prompt it used"
3. Painting medium words automatically
4. M7 — 10 at once through the job queue

```craft
kind: picture
when: stacking a shading LoRA with a painting LoRA on Illustrious
do: (pending A/B) watch for a crackled mosaic texture on flat areas; try lower strengths for each when 2 are ticked.
why: 2026-11-27 live: 2.5D Cel 0.80 + La9y 0.70 + pose 1.40 → right subject and pose, but mosaic texture on ground and lights.
```

Continue: `continue mage lessons from the 2026-11-27 M5 two-LoRAs-ok handoff`

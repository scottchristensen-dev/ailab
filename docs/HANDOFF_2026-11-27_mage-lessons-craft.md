# HANDOFF 2026-11-27 — mage lessons M1–M4: what the Lab learned (craft notes)

Scott 17:03: "keep track of all this, it's data for our system". Full test records (settings, models, files, verdicts):
`~/hermes-data/ailab/_findings/2026-11-27-mage-lessons.json`. The notes below are filed as proposed 📓 Craft notes
(one batch review by Scott).

```craft
kind: picture
when: pose
do: When a pose is copied from a picture, describe the whole body and its stance (standing, walking, arms) and keep the framing full-body, so the words agree with the skeleton. Never ask for a close-up or portrait.
why: 2026-11-27 pose A/B: at 0.85 the knight came out as an upper-body close-up and ignored the walking pose; at 1.4 a full-body walk matched it.

kind: build
do: ComfyUI list inputs come in two forms: old [[a, b]] and new ["COMBO", {"options": [a, b]}]. Read both whenever code checks /object_info for a file or choice.
why: 2026-11-27: gandalf's ComfyUI uses the new form; the first Fooocus readiness check read only the old one and silently fell back to the plain path.

kind: build
do: An edit or enhance of an existing picture runs on the model that made it: read ckpt_name from the PNG's ComfyUI "prompt" text chunk (ailab edits.made_with). Fall back to the Look only when it's unknown or not running.
why: 2026-11-27: an anime (Illustrious) picture was edited on Juggernaut because the edit dialog sends no Look line — mixed colours, teal hair.

kind: build
do: Painted edits (inpaint) on SDXL use the Fooocus inpaint patch at 100% and full speed (no distilled LoRA under it). The mask must cover the whole space the new thing should fill; a small mask among matching objects redraws the old object.
why: 2026-11-27: plain SetLatentNoiseMask made a flat sticker; Fooocus with a cup-sized mask redrew the cup at 90% and 100%; with cup + space above it drew a real glass of juice.

kind: build
do: Before wiring a new local picture graph into the Lab, run it straight on ComfyUI (/prompt) with a fixed seed against the old way, and look at a side-by-side. Then wire it.
why: 2026-11-27: the direct A/B found the COMBO bug, the small-mask limit and the face-drift at 0.4 before any Lab run depended on them.

kind: build
do: Never send a picture bigger than a few MB through Hermes MCP for a vision check; skip the check or send a small copy. 4x enhanced pictures are ~20 MB.
why: 2026-11-27: the 👁 Eyes check on a 4096 px enhance broke the pipe to Hermes (Errno 32).

kind: build
do: Copied poses on SDXL: start at pose_strength 1.2 (T2I-Adapter on the 6 GB card; the 2.5 GB ControlNet crashed it). 0.85 keeps arms only; 1.4 also takes the legs, stride and framing.
why: 2026-11-27 pose A/B on the anime walking pose (one sample per strength).

kind: build
do: Face fix in Enhance uses FaceDetailer denoise 0.25: 0.4 changes eye colour and face shape. face_yolov8m finds anime faces too.
why: 2026-11-27: violet anime eyes turned cyan at 0.4; 0.25 kept more of the face.

kind: build
do: Every image_make call the Lab makes carries a task label (lab-picture / lab-art / lab-agent:<project>) and goes local first; a paid model only when a switch allows it.
why: 2026-11-27: 3 unlabelled OpenRouter pictures ($0.027) from the code agent's own image_make during $0 test runs.
```

## Code changed this turn (NOT committed)
- `ailab/refs.py` `POSE_DEFAULT` 0.85 → 1.2; `web/index.html` slider default 1.2; test follows the constant. pose_copy + refs tests: 66 pass.

## To go live (gandalf)
```
cd ~/ailab && git add ailab/refs.py ailab/web/index.html tests/test_pose_copy.py docs/HANDOFF_2026-11-27_mage-lessons-craft.md && git commit -m "pose: copied poses start at 1.2; mage lessons craft notes" && ~/hermes/scripts/safe_restart.sh ailab
```
Then 📓 Craft Book → review the 9 proposed notes in one batch.

Continue: `continue mage lessons from the 2026-11-27 lessons-craft handoff`

# HANDOFF 2026-11-28 — mage M7 live check → Illustrious ⚡ becomes euler 12 (same picture as 🎨)

Scott 03:15 "1". M7 committed: hermes `d7e1e5db`, ailab `8c1dd9e`.

## Live (Chrome, Lab, image testing: 8 pictures, ⚡ quick look, 2 LoRAs + pose)
- Estimate: "🏠 on gandalf · 8 pictures · about 7 min at 🎨 full · $0" → with ⚡ ticked "about 5 min at ⚡ fast". ✅
- Kairos (Hermes dashboard): **"🎛 Lab batch 2 of 8 · P3 Today"**. Shadow note "6 of 6 CPU threads in use" (would wait if armed). ✅
- 8 made ~27 s apart; tiles ⚡-marked, ☑ on each; **🖼 Contact sheet** `pictures/20261128-032130-contact-sheet.jpg` numbered #1–#8 + title. ✅
- Ticked #2 #4 #8 → **🎨 Remake 3 at full**: grid "3 of 3 · 🎨 remade at full", numbers kept. ComfyUI: same seeds (…824/…826/…830), same prompts, 28 steps, no Hyper LoRA. ✅ plumbing
- ❌ **The remake drew a different picture** (clean, but new composition): ⚡ was Hyper/euler/sgm 8 steps, 🎨 euler_ancestral 28 — different samplers don't share a picture.
- Tried img2img redraw of the quick picture (0.45 / 0.6): **amplified the texture into a mosaic**, 80–100 s. Rejected.
- **Found the fix:** plain `euler` 12 vs 28 steps (normal scheduler), same seed, with LoRAs + pose = **the same picture**, both clean; 12 steps ≈ 25 s.
- Not tested live: restart mid-batch (the Lab's own restart waits for idle — by design). Covered by `test_resume_keeps_made_tiles`. ✅ Accept picked not tapped live (would mark 3 test pictures accepted).

## Built — NOT committed, NOT live
- hermes `forge/studios/comfy/models.py`: Illustrious `"fast": {steps 12, euler, normal}` (no speed LoRA) and full sampler `euler` (was euler_ancestral). `workflows.build`: a model's own `fast` preset wins over the Hyper LoRA. Tests: `test_loras.py` (+1, chain tests moved to Juggernaut), `test_comfy.py` (Illustrious out of the Hyper parametrize). comfy/images/loras/broker: 106 + 76 pass.
- ailab `picture.py`: removed the "Illustrious → always 🎨" rule (⚡ is clean there now); LoRAs → 🎨 stays (⚡ quick look overrides). Tests updated; **suite 1102 pass** (same 1 deselected).
- Findings: m7-live-quick-remake, m7-redraw-amplifies, m7-euler-steps-same-picture (27 records).
- ⚠ Changes every Illustrious 🎨 picture's sampler (euler_ancestral → euler). The A/B looked as good; flag if anime pictures feel flatter.

## To go live (gandalf)
```
cd ~/hermes && git add forge/studios/comfy/models.py forge/studios/comfy/workflows.py forge/projects/tests/test_loras.py forge/studios/tests/test_comfy.py && git commit -m "comfy: Illustrious ⚡ = euler 12 steps, 🎨 = euler 28 — same picture, no cracked texture (mage M7)" && cd ~/ailab && git add ailab/picture.py tests/test_batch_m7.py tests/test_local_route.py docs/HANDOFF_2026-11-28_mage-M7-live.md && git commit -m "picture: drop Illustrious→full rule (its ⚡ is clean now) (mage M7 live)" && systemctl --user restart hermes-mcp
```
Then: same project, 4 pictures ⚡ quick look → tick 2 → 🎨 Remake → the remakes should match their quick looks.

```craft
kind: picture
when: a ⚡ quick look that will be remade at 🎨 full (batches, previews), on Illustrious
do: Use the same sampler and scheduler for both, only the step count changes (euler/normal 12 → 28). Never a speed LoRA or a different sampler for the preview, and never img2img the preview.
why: 2026-11-28 live: Hyper 8-step preview vs euler_ancestral 28 remake = different pictures; img2img of the preview amplified its texture; euler 12 vs 28 on seed 197011826 = the same picture, both clean.
```

Continue: `continue mage lessons from the 2026-11-28 M7 live handoff`

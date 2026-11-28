# HANDOFF 2026-11-27 — mage M5 🧩 LoRA shelf: live downloads + A/B

Scott 17:38 "1+ we can look into artist's style LoRAs". M5 committed: hermes `9a57fc93`, ailab `eaf3234`.
Findings: `~/hermes-data/ailab/_findings/2026-11-27-mage-lessons.json` (m5-lora-fetch-live, m5-lora-ab-watercolor-detail).

## Live
- Shelf (built-in browser): Detail Tweaker XL (civitai 122359) and Watercolor SDXL (HF cbo305 `watercolor_sdxl.safetensors`, MIT) previewed and downloaded through 🔎 Look it up → ⬇ Download. 228.5 MB each.
- A/B on ComfyUI, Juggernaut, seed 42: words alone already watercolour-ish; LoRA 0.6 = real washes and paper feel (best); 1.0 = stronger, plus an artifact; Detail Tweaker 1.5 ≈ plain with finer detail. Side-by-side `~/hermes/docs/_m5_lora_ab.png`; pictures copied to image-testing `20261127-1810-lora-ab-*`.

## Fixed — NOT committed (hermes)
- `mcp_loras.py`: trigger words only from the source (CivitAI trainedWords, or a sidecar); training-tag guesses go to `tags` (shown, never added). CivitAI commercial flags as plain text. Sidecars on gandalf corrected by hand (Detail Tweaker: none; Watercolor: "watercolor on textured paper" from its card). Test updated: test_loras 8 pass.

```craft
kind: build
do: Only trigger words the LoRA's source names (CivitAI trainedWords, the model card) go into prompts. Training-tag guesses from the file header are shown, never added.
why: 2026-11-27: Detail Tweaker XL has no trigger word; the header's top tags "misc, all, portrait" would have been added to every prompt.

kind: build
do: Style LoRAs start around 0.6: the words already carry the style, and the LoRA adds texture. At 1.0 they over-paint and add artifacts. Detail / slider LoRAs work on a wide signed range (Detail Tweaker XL −3…3).
why: 2026-11-27 A/B on Juggernaut, seed 42: watercolour words alone already painterly; Watercolor LoRA 0.6 best, 1.0 a stray artifact; Detail Tweaker 1.5 barely visible.
```

## To go live (gandalf)
```
cd ~/hermes && git add forge/projects/mcp_loras.py forge/projects/tests/test_loras.py && git commit -m "loras: only source-named trigger words; plain licence text (mage M5 live)" && cd ~/ailab && git add docs/HANDOFF_2026-11-27_mage-M5-live.md && git commit -m "docs: M5 live handoff + craft notes" && systemctl --user restart hermes-mcp
```

Continue: `continue mage lessons from the 2026-11-27 M5 live handoff`

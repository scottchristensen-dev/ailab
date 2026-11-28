# HANDOFF 2026-11-28 — mage M5: mosaic A/B, sent prompt, medium tags, LoRAs → full steps; M7 outline

Scott 02:02 "1+2+3+4".

## 1 · A/B (ComfyUI direct, last night's exact graph, seed 683503432, Illustrious, pose 1.40)
A no style LoRAs · B Cel · C La9y · D both · E both 0.5 · F both no pose · G both, full 28 steps (no ⚡ speed LoRA).
- **Cause = ⚡ fast mode** (Hyper-SDXL 8-step LoRA, 8 steps): A–F all have the cracked/busy texture, even A with no style LoRA. **G is clean.**
- Style LoRAs and strength are not the cause. Without pose (F) she turned and sat — pose is doing its job.
- Also confirmed: the La9y trigger **did** reach ComfyUI (end of the positive prompt).
- Outputs in ComfyUI output: `mageab_*_00001_.png`. Finding `m5-mosaic-ab-fast-mode` added.

## 2–3 · Built — NOT committed (ailab)
- `picture.py`: `sent_prompt()` + pic `sent` field (tags + trigger words as sent); `🎨 full steps` when style LoRAs are used and speed is ⚡ (Steps line says why); 🖌 medium tags on the anime tag path (one Steps line per run).
- `looks.py`: `MEDIUM_TAGS`, `medium_tags(names, words)` (Looks + his words: watercolour, oil paint/impasto, gouache, charcoal, ink wash → `watercolor \(medium\)` etc. + `traditional media`), `with_medium()` puts missing ones at the front.
- `web/index.html`: under ✍️ The prompt it used → "➡ Sent to the model (tags + 🧩 LoRA words): …".
- `tests/test_loras.py`: sent_prompt, medium tags, LoRAs → full. **ailab suite 1057 pass** (1 deselected: `test_now::test_page_thumbnails_need_no_blob_urls` — 🛠 Improve page, another session's G6 change, not this work).
- ⚠ Danbooru tag names `acrylic paint \(medium\)`, `pastel \(medium\)`, `graphite \(medium\)` are from memory — UNVERIFIED; watercolor/oil painting ones were proven in the 2026-11-27 A/B.

## 4 · M7 outline — `docs/OUTLINE_2026-11-28_mage-M7-queue.md` (waiting for go)

## To go live (gandalf) — stage only these; guided.py, labchat.py, server.py are another session's
```
cd ~/ailab && git add ailab/picture.py ailab/looks.py ailab/web/index.html tests/test_loras.py && git commit -m "picture: LoRAs → full steps, medium tags, show sent prompt (mage M5)" && git add docs/HANDOFF_2026-11-28_mage-M5-ab-medium.md docs/OUTLINE_2026-11-28_mage-M7-queue.md docs/HANDOFF_2026-11-27_mage-M5-two-loras-ok.md && git commit -m "docs: M5 A/B + M7 outline" && ~/hermes/scripts/safe_restart.sh ailab
```

```craft
kind: picture
when: local SDXL (Illustrious) picture with style LoRAs, or a busy scene (city lights, tiles)
do: Use 🎨 full steps (28). ⚡ Hyper-SDXL 8-step gives a cracked mosaic texture on lights and flat surfaces; the style LoRAs are not the cause.
why: 2026-11-28 A/B, seed 683503432: no-LoRA, one-LoRA, two-LoRA and 0.5-strength runs at ⚡ all cracked; the same two LoRAs at 28 steps were clean.
```

Continue: `continue mage lessons from the 2026-11-28 M5 A/B handoff`

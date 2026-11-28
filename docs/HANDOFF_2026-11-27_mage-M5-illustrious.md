# HANDOFF 2026-11-27 — mage M5: 5 Illustrious style LoRAs + anime A/B

Scott 18:03 "1+2" (download the general ones #1–5 and the Impasto artist one #6; compare on an anime picture). Artist tag committed: hermes `f13c3678`, ailab `e7e9e96`.
Findings: `_findings/2026-11-27-mage-lessons.json` (m5-illustrious-downloads, m5-illustrious-style-ab).

## On gandalf now (models/loras)
Flat_Color_Style_Illustrious_v1.0 (26 MB, no trigger) · 2.5D_cel_rendering_Style (57.5 MB, no trigger) · La9y = Soft Watercolor (228.5 MB, "La9y") · OilPaintingILL (228.5 MB, "opill") · MyStyle_Painterly (456.5 MB, "my_style") — plus Detail Tweaker XL and Watercolor SDXL from before.

## #6 Impasto / Impressionism / Chiaroscuro — not downloaded yet
Its newest version is for Anima (a different model family) → the first-version pick would have downloaded a file the local models can't load. Fixed below; after the restart, paste civitai.com/models/1478417 in the shelf again → it picks v1.1 [Illustrious] → ⬇, then tick 🎨 artist (CivitAI doesn't tag it).

## Fixed — NOT committed (hermes)
`mcp_loras.plan`: with no version id, the newest Illustrious / Pony / SDXL version is picked; a version for another family (Anima, Flux, HiDream, SD 1.5 …) is refused with a plain message. Test +1 → test_loras 11 pass.

## A/B (Illustrious, seed 7, 28 steps, 0.8 each + trigger word)
Flat Color: softer flat shading · 2.5D Cel: crispest, most distinct · Soft Watercolor: faint · Oil Painting: moody but green eyes (identity drift) · MyStyle Painterly: brushy sky, smaller figure. `~/hermes/docs/_m5_anime_ab.png`; pictures in image-testing `20261127-1820-lora-anime-*`.

```craft
kind: build
do: On Illustrious, painting-style LoRAs (watercolour, oil) at 0.8 change the look only a little; flat-colour and cel-shading LoRAs show most. Painting LoRAs need ~1.0+ or medium words (oil painting \(medium\), watercolor \(medium\)) beside the trigger.
why: 2026-11-27 anime A/B, seed 7: Flat Color and 2.5D Cel clearly visible at 0.8; Soft Watercolor faint; Oil Painting moody but changed eye colour.

kind: build
do: A CivitAI model page can hold versions for several model families; pick the version for the family that runs (Illustrious / Pony / SDXL), never just the newest.
why: 2026-11-27: the Impasto/Impressionism LoRA's newest version was for Anima.
```

## To go live (gandalf)
```
cd ~/hermes && git add forge/projects/mcp_loras.py forge/projects/tests/test_loras.py && git commit -m "loras: pick the newest runnable version; refuse other families (mage M5)" && cd ~/ailab && git add docs/HANDOFF_2026-11-27_mage-M5-illustrious.md && git commit -m "docs: M5 Illustrious LoRA handoff + craft notes" && systemctl --user restart hermes-mcp
```

Continue: `continue mage lessons from the 2026-11-27 M5 Illustrious handoff`

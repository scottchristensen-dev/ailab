# HANDOFF 2026-11-27 — mage M5: painting LoRAs at 1.0 vs medium words; #6 version fix

Scott 18:27 "1". Version fix committed: hermes `3a7f368d`.
Findings: `_findings/2026-11-27-mage-lessons.json` (m5-impasto-version-pick, m5-illustrious-painting-ab) — 20 records now.

## #6 Impasto still not downloaded
The preview picked "v1.1 [noobai-v-pred-1]" (CivitAI labels its base "NoobAI"). V-pred is trained differently from gandalf's Illustrious. Fixed (NOT committed): "pred" in a base → not runnable; exact Illustrious / Pony / SDXL 1.0 versions sort first. test_loras 12 pass. After the restart: paste civitai.com/models/1478417 → should show "v1.1 [Illustrious]" → ⬇ → tick 🎨 artist.

## A/B (Illustrious, seed 7) — `~/hermes/docs/_m5_paint_ab.png`, pictures `20261127-1835-lora-paint-*`
- watercolor \(medium\) words alone: strong wet watercolour, paper feel.
- Soft Watercolor 1.0 + La9y + words: softer, refined, painted paper edge — another flavour, not stronger.
- oil painting \(medium\), impasto words alone: painterly sky.
- Oil Painting 1.0 + opill + words: real oil look; face pulled semi-realistic, grey eyes.
- MyStyle Painterly 1.0 ≈ 0.8.

```craft
kind: picture
when: watercolor, watercolour, oil painting, impasto, painterly
do: On the anime model, name the medium as a tag right after his words — watercolor \(medium\) or oil painting \(medium\), plus traditional media — before relying on any LoRA. The tag alone gives most of the look.
why: 2026-11-27 Illustrious A/B, seed 7: watercolor \(medium\) alone gave a strong wet watercolour; the watercolour LoRA only changed its flavour.

kind: build
do: Painting LoRAs on Illustrious at 1.0 can pull an anime face toward semi-realistic (eye colour, face shape). With a character (@name), keep painting LoRAs ≤ 0.7 or let the medium words carry the style.
why: 2026-11-27: Oil Painting LoRA 1.0 gave grey eyes and a semi-real face; at 0.8 the eyes went green.
```

## To go live (gandalf)
```
cd ~/hermes && git add forge/projects/mcp_loras.py forge/projects/tests/test_loras.py && git commit -m "loras: skip v-pred versions, exact family first (mage M5)" && cd ~/ailab && git add docs/HANDOFF_2026-11-27_mage-M5-painting.md && git commit -m "docs: M5 painting A/B handoff + craft notes" && systemctl --user restart hermes-mcp
```

Continue: `continue mage lessons from the 2026-11-27 M5 painting handoff`

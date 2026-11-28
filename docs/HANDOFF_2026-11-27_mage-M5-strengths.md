# HANDOFF 2026-11-27 — mage M5: #6 downloaded + 🎨 tagged; per-kind LoRA strengths

Scott 18:36 "1". v-pred fix committed: hermes `515f460e`.

## Done live
- #6 Impasto / Impressionism / Chiaroscuro: preview now picks **v1.1 [Illustrious]** (202.9 MB) → downloaded → `lora_mark artist_style: true` → client_ok false. 6 trigger words from CivitAI (the Lab adds ≤ 4 per LoRA).
- Shelf now holds 8: Detail Tweaker XL, Watercolor SDXL, Flat Color, 2.5D Cel, Soft Watercolor (La9y), Oil Painting (opill), MyStyle Painterly, Impasto 🎨.

## Built — NOT committed
- hermes `mcp_loras.py`: `KINDS` + `kind_of()` from the title / file name: detail (tweak/slider/enhance) −3…3 from 1.0 · painting (watercolour/oil/paint/impasto) 0…1.5 from 0.7 · shading (flat/cel) 0…1.5 from 0.8 · other 0…1.5 from 0.8. A sidecar `kind` overrides. `lora_list` rows carry kind + strength_min/max/default; `clean()` clamps each LoRA to its own range and uses its default when none is given (so only detail LoRAs go negative). test_loras 13 pass.
- ailab: `loras.py` picks accept −3…3 (Hermes clamps per kind); shelf rows show the kind, the slider uses that LoRA's range and starts at its default; detail sliders say "below 0 = simpler". loras + server 39 pass, JS checks out.

## To go live (gandalf)
```
cd ~/hermes && git add forge/projects/mcp_loras.py forge/projects/tests/test_loras.py && git commit -m "loras: per-kind strength ranges and starts (mage M5)" && cd ~/ailab && git add ailab/loras.py ailab/web/index.html tests/test_loras.py docs/HANDOFF_2026-11-27_mage-M5-strengths.md && git commit -m "loras: shelf sliders use each LoRA's range + start (mage M5)" && systemctl --user restart hermes-mcp && ~/hermes/scripts/safe_restart.sh ailab
```

Continue: `continue mage lessons from the 2026-11-27 M5 strengths handoff`

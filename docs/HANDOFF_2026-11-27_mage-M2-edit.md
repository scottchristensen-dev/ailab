# HANDOFF 2026-11-27 — mage lessons M2: ✏️ Edit a picture (refine + paint-to-change)

Scott 11:22 "2" (straight to M2; full Chrome check after this module). M1 = ailab `996900c`.

## Built — NOT committed, NOT restarted
**Hermes**
- `forge/studios/comfy/edit.py` (new): `with_edit(g, image, (w,h), strength, mask="")` — LoadImage → ImageScale → VAEEncode → sampler denoise=strength; with a mask: ImageToMask(red) → GrowMask 12 px tapered → SetLatentNoiseMask, result pasted over the original via ImageCompositeMasked (unpainted pixels exact). Core ComfyUI nodes only, no download. `clamp()` 0.15–1.0, defaults 0.55 refine / 0.9 paint.
- `mcp_images.py`: `_edit_in()` — `edit_image` (+ `edit_mask`, `edit_strength`) local SDXL only, refused with reference_images / pose / FLUX / Venice, paths through `ref_pictures` (Hermes folders only). Edit keeps the picture's shape when no aspect. `mcp_server.py` image_make schema + desc.
- `forge/projects/tests/test_comfy_edit.py` (new, 7). Hermes image/comfy/server tests: 52 + 71 pass.

**AI Lab**
- `ailab/edits.py` (new): `norm` / `save_mask` (→ `<project>/.shelf/masks/mask-*.png`) / `of(run)` / `args_for`.
- `batch.py`: `{"edit": {...}}` makes a 🖼 batch even at n = 1 (1–4 takes). `server.py`: `POST /api/picture/mask`.
- `picture.py`: edit runs → his words only (no writer), no references, queue = one local SDXL (Look-routed), `speed=full`, never a paid fallback; no local SDXL → fails plainly, $0.
- `web/index.html`: ✏️ Edit on every picture tile (made files, batch tiles, library shelf) → dialog: paint (red overlay, brush size, ↩ Undo, 🧽 Clear), "what should it become", how-much-may-change slider (auto 90 % once painted), 1–4 takes. JS syntax checked (node --check).
- `tests/test_edits.py` (new, 7). Lab suites (edits, handles, picture, refs, batch, motion, server, scene, cast, story, picks, ratings): 194 pass.

## Not verified
- No live ComfyUI run yet (inpaint quality on non-inpaint SDXL checkpoints with SetLatentNoiseMask is UNVERIFIED — if seams/blur, next step is an SDXL inpaint model or Fooocus inpaint patch).
- Argus touch test of the paint dialog owed (Hermes touch standard).

## To go live (gandalf, one line)
```
cd ~/hermes && git add forge/studios/comfy/edit.py forge/projects/mcp_images.py forge/projects/mcp_server.py forge/projects/tests/test_comfy_edit.py && git commit -m "image_make: edit_image/edit_mask refine + inpaint on local SDXL (mage M2)" && cd ~/ailab && git add ailab/edits.py ailab/batch.py ailab/picture.py ailab/server.py ailab/web/index.html tests/test_edits.py && git commit -m "edit: paint-to-change + refine dialog (mage M2)" && systemctl --user restart hermes-mcp ailab && git log --oneline -1
```

Continue: `continue mage lessons — Chrome check of M1 + M2, from the 2026-11-27 M2 handoff`

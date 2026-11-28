# OUTLINE 2026-11-28 — mage M7: "make 10" through Kairos

**Already there (🎛 Batch, 2026-11-24):** 1–24 per run, Similar↔Wild dial, grid, ⭐ + ✅ Accept per tile, ➕ Make more, $/day cap.
**Missing — what M7 adds:**

1. **M7.0 Audit (read-only):** how a local batch reaches ComfyUI today (one image_make per tile? GPU slot?), what happens on a Lab or Hermes restart mid-batch, real per-picture time on the 2060 (⚡ ~40 s, 🎨 ~2 min).
2. **M7.1 Kairos lane:** each local batch is one Kairos job, P3 Today (P1 if he taps "Run now"); shows on the ⏳ Running chip with "3 of 10"; waits for the GPU instead of fighting a video job. Resume after a restart from what's already saved.
3. **M7.2 Honest numbers:** local batches say **$0 + time** ("10 × ~2 min ≈ 20 min, 🎨 full because of your LoRAs"), not the Venice "about $0.012".
4. **M7.3 Seeds:** Similar = one seed +1 per tile (repeatable; ➕ Make more continues the count); the seed goes into each tile's record so a liked one can be remade.
5. **M7.4 Contact sheet:** one picture of the whole grid (numbered tiles) → saved in the project + ⬇; tick several → ✅ Accept all ticked in one tap.
6. **M7.5 Live:** 10 pictures, 2 LoRAs, Similar, through Kairos; restart the Lab halfway; check resume + sheet + Accept. Touch test on Argus.

**Not in M7:** video batches, Venice batches through Kairos (cloud doesn't need the GPU slot).
**Open question:** in a batch with LoRAs, 🎨 full makes 10 take ~20 min. Keep full (clean), or offer ⚡ for a quick look first?

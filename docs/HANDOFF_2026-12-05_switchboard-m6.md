# HANDOFF 2026-12-05 — Switchboard M6 · Makers as chat actions + character library (AI Lab side)

**Prompt:** `~/hermes/docs/BUILD_PROMPT_2026-12-05_switchboard-clean-lab.md` M6. Hermes side: `~/hermes/docs/HANDOFF_2026-12-05_switchboard-m6.md`.

## Done
- `ailab/makers_chat.py` — one job per tapped button: `character_make` (anchor → cast_make + body layer),
  `character_dress` (reference = newest body/anchor, outfit words replace the brief's "wearing…" → wardrobe layer tagged
  with item ids), `pose` (`anatomy:true` → anatomy layer, 🟡 unchecked; Juggernaut local first), `motion` (Venice
  video_make, **🌐 Open only**), `picture_make` (characters as reference pictures → their renders layer, else
  `~/hermes-data/ailab/makers/<date>/`), `asset_save`.
- **Privacy:** strictest of the chat's switch (read back from Hermes, never looser than the page said) and each
  character's own toggle. Open: local first (Scott's picture route) then Venice · Private / Local only: gandalf models only
  (Venice image privacy flags UNVERIFIED). Local-only test proves zero cloud model calls and no video_make.
- Routes: `POST /api/makers/run|wardrobe|check|privacy`, `GET /api/makers/job|character|wardrobe|pic` (pic only inside
  assets/ or the makers folder). `guided.py` passes `mode`.
- **/desk** (`desk.js?v=2`): mode now lives on the Hermes chat (Make mode → coach proposes buttons); reply buttons run
  jobs; the one Now card shows the running job; result opens in the side panel. Make starters are real: 🧍 New character
  form · 👗 Wardrobe picker (character → tick clothes → ＋ new item → 🎨 Render) · 📚 Characters (layers, 🔒 per-character
  privacy, 🩺 anatomy view, ✅ Sister / ✅ For her / ❌ + note → 🔁 Remake). Same three in ☰ → 🎨 Make.
- Tests: `tests/test_makers_chat.py` (8) + test_desk (8) pass. test_cast / test_charcard / test_livepage fail in the
  Cowork VM (no deletes / loopback) the same on master — **rerun on gandalf**.

## Not done / owed
- Live check: one character → 2 outfits → saved → opened from Image Studio (🎭 From a character). Not run from Cowork.
- Touch test on Argus (TOUCH_TEST_STANDARD): /desk Make starters, wardrobe picker, ✅/❌ chips, maker buttons.
- No screenshot check of the new side panels this session (VM disk full) — UNVERIFIED look at 393 px.
- Motion under Private / Local only: refused with a pointer to ☰ → Motion (local Wan path) — wiring it is a follow-up.

```owed
systemctl --user restart ailab
```

Continue: `continue switchboard from the 2026-12-05 M6 handoff — final checks`

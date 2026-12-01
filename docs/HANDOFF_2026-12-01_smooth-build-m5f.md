# HANDOFF 2026-12-01 — Smooth Build M5f (front door polish) · Smooth Build closed

Earlier: `docs/HANDOFF_2026-12-01_smooth-build-m5e.md` (hermes repo). The old "Lab home deeper pass" was dropped: Lab upgrade U1
moved `/` to the new front door (`home.html`) and `/workbench` is due to be split in U2. Scott picked "polish the front door" instead.

**Built (`ailab/web/home.html`, merged `cfcfe98`; reload, no restart):**
- Latest results: video tiles show their first frame (`<video preload=metadata #t=0.5>`); sound (`kind: sound` or .wav/.mp3/…)
  gets a 🔊 tile that opens the file — it was drawn as a broken picture and opened an empty picture viewer.
- Theme button ☀️/🌙 (the `◐` glyph drew as a sliver) · "✋ N need you ›" on one line (full wording kept in aria-label)
- Tile captions + the kind hint 17 px (captions two lines) · chip labels centred · summary says "tap to hide" when open.

**Checked live** (Chrome, 390 px frame): both videos load (832 wide), sound tile shows 🔊, needs line 52 px one row, theme toggles
both ways, no sideways scroll, no console errors. Tests: `tests.test_front_door` 4 unittest + 4 module tests pass.

**Seen:** another Cowork session opened worktree `cowork/doorfix` at 06:21 (no commits at 06:30) and left
`.git/refs/heads/cowork/doorfix.lock` — not touched. If it edits `home.html` it will need to merge over `cfcfe98`.

**Still needs Scott:** Argus touch test of the front door (tap a video tile, the sound tile, ☀️) · `systemctl --user restart iris-receiver` · Show & change "Now" frame in Chrome/phone.

**Smooth Build:** M0–M5 done. Lab-wide look work continues under Lab upgrade (U1b → U2).

```craft
kind: build
when: a results grid lists Library items of mixed kinds
do: branch on kind (video / sound / picture) before drawing a tile — only pictures go through find/thumb; videos use a muted preload=metadata <video> with #t=0.5; sounds get an icon tile
why: 2026-12-01 front door — a .wav went through find/thumb as a picture (broken tile, empty viewer) and both videos drew as blank boxes
```

continue: continue Lab upgrade from the 2026-12-01 handoff

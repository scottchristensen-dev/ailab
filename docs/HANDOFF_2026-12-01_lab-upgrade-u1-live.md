# HANDOFF 2026-12-01 — Lab upgrade U1: live check of the ✦ front door

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u1.md`. Scott picked "1": fix the tiles, then make one picture + ✏️ Change live.

## Seen live in Chrome on gandalf (127.0.0.1:8850)
- `/` = front door, no console errors. Latest-results fold opens. ☰ sheet: 3 groups + 🔎 find. ☰ → Workbench → "Front door" link back works.
- 🖼 tiles: blank videos + a .wav drawn as 🎨 picture. **Fixed by the Smooth Build M5f session first** (`f258919`, 🎬 first frame · 🔊 sound tile);
  my duplicate fix (`cowork/doorfix`, `3ed39d5`) was **not merged** — drop it. Tiles now show right.
- 🎨 Picture "brass lantern on a workbench": ✅ 37 s · 👁 100/100 · grok-imagine-image-2.0 · $0.04 · saved in the Library.
- ✏️ Change → **"⚠ no such guided route"**: `make/op` was missing from `ailab/guided.py` POSTS. Hermes accepts `path` or `paths[]`, so only
  the allowlist was wrong. **Fixed** (`dfdb46f`, merged `9048cac`) + test: every `api('GET'|'POST', …)` on the door must be in GETS/POSTS.
  Same bug blocked 🎲 4 more · 🎬 Bring to life · ➕ Make it longer.
- Tests: 1220 pass; 1 fail = `test_compare` secret scan can't run git in a Cowork worktree (gandalf path) — environment, not code.

## UNVERIFIED
- ✏️ Change / 🎲 / 🎬 / ➕ after the fix — needs a Lab restart (`guided.py` is imported once). Argus phone touch test still open → U1 not "done".
- Door project pill says "No project" while the workbench says "hermes" (separate remembered values). Workbench top bar overlaps at narrow width (old; U2).

## Live pass after Scott's restarts (06:44, Chrome on gandalf)
- 🎨 kite picture ✅ 26 s · 👁 100/100 · $0.04. ★★★★ + ✅ Keep saved (first try hit the old receiver: "no such route" — restart landed mid-test).
- ✏️ Change "make the kite yellow" ✅ 8 s · qwen-edit-uncensored · $0.04 — the edit is right. (First try: job lost when the receiver restarted.)
- ✋ Next card shows (1 · 🎬 5 s clip · 2 · ✏️ Change it · 3 · Not now). Latest-results tile badge reads ✅⭐4.
- **Nits fixed** (`5e1cb2e`, `ada4c82`, live — page is read per request): a good save drops an old "⚠ Not saved" line · results scroll
  clear of the sticky box once the picture loads (stars + buttons were under it). Seen: tall pine picture, stars + ✅/✏️/🎲 row in view.
  The ✋ Next card under it still lands below the box — scroll once to see it.
- **Still open:** ＋ attach round-trip (needs a real photo) · Argus phone touch test.

## Scott, on gandalf
```owed
bash ~/hermes/scripts/safe_restart.sh ailab
python3 ~/hermes/scripts/wt.py drop ailab doorfix
python3 ~/hermes/scripts/wt.py drop ailab livepass
python3 ~/hermes/scripts/wt.py drop ailab doornits
python3 ~/hermes/scripts/wt.py drop ailab doornits2
```
Then on the phone: make a picture → ✏️ Change "make it green" → a changed picture comes back.

## Left
U1b (⭐/✅ Keep API on Make results, ＋ attach, what-next card) → U2 split index.html → U3 builder → U4 game → U5 media → U6 proof prompts.

```craft
kind: build
when: a page calls the Lab's /api/guided/<sub> proxy with a new sub
do: add the sub to ailab/guided.py GETS or POSTS in the same commit — the proxy 404s anything not listed ("no such guided route")
why: 2026-12-01 front door — ✏️ Change, 🎲, 🎬, ➕ all used make/op; tests passed because none called the proxy; caught only by a live click
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

# HANDOFF 2026-12-01 — front door: pictures view full size · 🎬 not blocked · pills fit

Scott's phone check after U1b (screens: broken "made picture" viewer, Grok `imagine:content-moderated` on 🎬, ↑ pushed off by "Underground").
⭐ 5 + ✅ Keep saved fine (sidecar shows `stars: 5, kept`).

## Fixed
- **ailab `9e90205`** `guided._make_ct` let only sounds/clips through `make/file` → every full-size picture (viewer, ⬇ Full size) got
  "Not a sound or clip." (502). Now PNG/JPEG/WebP too. Cards show the quick thumb, then swap in the full picture; the viewer
  falls back to the thumb if the full one fails. All `make/op` calls send the tier pill.
- **ailab `5d95a76`** `.pill` shrinks with an ellipsis; ⚡/🧠 shows its icon only under 430 px → "🧠 · 🕳 Undergro… · 🎤 · ↑" fits at 390.
- **hermes `08f846b`** `makebox.op_run("animate")`: 🎸 Indie / 🕳 Underground skip Grok (it billed ~$0.71 for the refused clip);
  Auto/Licensed tries Grok, and a refusal falls through `_animate_fallback` → Venice `wan-2-7-enhanced-image-to-video` → gandalf's
  local Wan (Underground: local first). Errors go through `plain_error` (no raw JSON on the card).
- Tests: hermes test_chat_grok (+2) / make / portal 19 pass · ailab front door 11 + guided pass. Layout checked in Chrome at 390 px.

UNVERIFIED: a real Venice / local picture-to-video run from 🎬 (needs the restarts below and one tap).

## Scott, on gandalf
```owed
systemctl --user restart iris-receiver
bash ~/hermes/scripts/safe_restart.sh ailab
for w in viewfix pillfit u1b doorpolish; do python3 ~/hermes/scripts/wt.py drop ailab $w --kind cowork; done
for w in animfix makerate; do python3 ~/hermes/scripts/wt.py drop hermes $w --kind cowork; done
```
Then: tap a Latest-results picture (full size shows) · 🎬 Bring to life on 🎸 Indie.

U2 (split the workbench) is paused mid-start in worktree `cowork/wbsplit` — nothing written there yet.

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

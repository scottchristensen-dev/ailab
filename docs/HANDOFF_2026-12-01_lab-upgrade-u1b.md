# HANDOFF 2026-12-01 — Lab upgrade U1b: ⭐ stars · ✅ Keep · ✋ Next · ＋ attach on the front door

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u1.md`. Built from the mockup's "After you send" screen (Design canvas, Working).

## Built
- **Hermes `78b6c13`** (`forge/chat/makebox.py`, `companion-app/server/chat_portal.py`): `make/rate {path, stars 0–5}` (0 clears) and
  `make/keep {path, on}` write `stars` / `kept` into the result's own sidecar; `library()` rows carry `stars` + `kept`.
  Only Make-box files (sidecar `made_by: make-box`). Test: `test_rate_and_keep_travel_with_the_file`.
- **ailab `f96b205`**:
  - `home.html` result card: picture/clip → ★★★★★ (tap = rate, same star again = clear) + ⋯ More → row ✅ Keep (gold, toggles ✅ Kept)
    · ✏️ Change · 🎲 4 more (clip: 🔁 Another · ➕ Longer). ⋯ More opens 🎬 Bring to life · ⬇ Full size.
  - ✋ Next card under a finished picture: 1 · 🎬 5 s clip (gold, `animate seconds:5`) · 2 · ✏️ Change it · 3 · Not now. "🎮 Put it in the game" waits for U4.
  - ＋ attach left of the box: photo → 1600 px JPEG → `make/upload`; thumbnails with ✕ above the box (max 5); the next send goes as a
    picture with `refs` (portal → edit/animate with references); in ✏️ Change mode the photos join the edit's `paths`.
  - Latest-results tiles show ✅ / ⭐N badges. A failed save says "⚠ Not saved — … (the Iris receiver needs a restart)" on 404s.
  - `guided.py` allowlist + `make/rate`, `make/keep`, `make/upload`; `server.py`: `/api/guided/make/upload` rides the 12 MB limit (was 1 MB).
- Tests: front door 10 pass · test_guided + test_server pass · hermes test_chat_make 6 + test_chat_portal 4 pass.

## Checked live (before restarts, Chrome 390 px frame)
Page loads with the new code, ＋ is 44×44 left of the box, no sideways scroll, no console errors.
**UNVERIFIED:** the result card, stars/Keep saving, the Next card and an attach round-trip — they need both restarts and a real make.

## Scott, on gandalf
```owed
systemctl --user restart iris-receiver
bash ~/hermes/scripts/safe_restart.sh ailab
python3 ~/hermes/scripts/wt.py drop ailab u1b --kind cowork
python3 ~/hermes/scripts/wt.py drop hermes makerate --kind cowork
python3 ~/hermes/scripts/wt.py drop ailab doorpolish --kind cowork
```
Then on the phone: make one picture · tap ★★★★ · ✅ Keep · ⋯ More · Next → 3 Not now · ＋ a photo and make "her on a beach" ·
Latest results shows ⭐4 ✅. That is the Argus touch test for U1 + U1b.

## Left
U2 split index.html → U3 builder engine → U4 game lane (adds "🎮 Put it in the game") → U5 media lane → U6 proof prompts.

```craft
kind: build
when: adding a POST the front door (or any Lab page) sends through /api/guided/
do: add the sub-path to ailab/guided.py POSTS and, if it carries a file, to server.py's bigger-body list — the default body cap is 1 MB
why: 2026-12-01 U1b — make/rate etc. were blocked by the allowlist (test_every_guided_call_on_the_door_is_allowed caught it) and a phone photo as base64 is 4–10 MB
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

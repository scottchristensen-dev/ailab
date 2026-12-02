# HANDOFF 2026-12-01 — Lab upgrade U4: game lane (built + merged; live Lab proof waits on a restart)

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u3.md`. Scott: "proceed. 1" (U4 outline, proof = Starfall).

## Built (merged to master)
- **U4.1 🎮 Godot tools over MCP** — hermes `22fdc0b8f` + `870b6f675` (merge `7a96bdea7`): `forge/projects/mcp_godot.py`.
  `godot_check` (import + parse every .gd, reuses `forge.apps.ship.godot_check`) · `godot_run {seconds}` (no window, ≤ 30 s:
  errors with the game's own file:line, crash/hang, last print() lines; game gets `--lab-run`) · `godot_shot {at, size, points}`
  (Xvfb + `--write-movie`, frames as PNG + optional local 👁 yes/no answers via `mcp_vision.look`) · `godot_play {seconds, genre}`
  (Web export → `forge.gaming.playtest` in desktop Chrome → pass/weak/fail; inconclusive = ok:null) · `godot_api {class, member}`
  (saved 4.7.2 reference, parents searched, did_you_mean). Jobs `gdt:` in-process, one engine run at a time, work folders in
  `~/hermes-data/_tmp/lab-godot` removed before the job reads as finished. `ship.from_files(dest=)` added. $0.
- **U4.2 🧱 starter + chip** — ailab `6dca27b` (merge `6f9da46`): `ailab/godot_starter/` (720×1280 portrait, touch ◀▲▼▶ + swipe,
  keys, long-press 0.6 s = ⚙ settings, sound on/off saved in user://) — parses clean, runs clean, frame seen. Action
  `{"action":"starter","folder":"game"}` (behind the ask/plan gate). 🎮 Game chip: words godot/starfall, "Built how?" question,
  guide says Godot → godot_check → godot_run → godot_shot. System prompt: the "no Godot here" line replaced; HERMES_GUIDE has a Godot part.
- **U4.3 🤖 play test in the build**: `ailab/godot_lane.py` packs the Godot folder (lab-shots/ left out, `.gdignore` in it), waits
  for the job (≤ 420 s), frames → `lab-shots/` + run pictures (never through the model). `godot_check`/`godot_run`/`godot_play` ok
  = proof for "done". `_selftest`: a build that changed .gd/.tscn and no web page → `godot_play` instead of the web robot (green /
  yellow / red).
- **U4.4 📱 Try on phone**: run view `godot: true` → result button → `/api/ship/start` with the Godot folder, android only,
  portrait, Media & fun — same job + result card as 📦.
- Tests: hermes `test_mcp_godot.py` 8 (3 with the real engine) · ailab `test_godot_lane.py` 9. ailab suite 1257 pass, 1 fail =
  test_compare secret scan (Cowork worktree, same as U3).

## Proof so far (Cowork VM, real Godot 4.7.2 from ~/hermes-forge/tools)
- Starfall src (67 files, 2.1 MB): godot_check ✅ 6 scripts clean · godot_run ✅ 4 s clean · godot_shot ✅ 720×1280 frame.
- godot_play: Web export ✅; play robot inconclusive in the VM (no Chrome there) — **UNVERIFIED on gandalf**.
- **Finding (UNVERIFIED):** the Starfall frame shows the ⚙ settings screen cut on the right (DONE, LOOK tab, 2nd sleeve column).
  `Main.gd:1216-1219` sizes from `DisplayServer.window_get_size()` + `get_display_safe_area()`; under X11/Xvfb the safe area is
  the whole 2200² screen. Could be the rig only, or a real Linux-desktop bug. First job for the live proof.
- **Starfall note:** Scott's asks (drag layout + snap, own looping track, sleeves, modes) are already in src 1.0.5–1.0.7. His phone
  is on 1.0.4 (see `~/hermes/docs/HANDOFF_2026-11-30_starfall-tetris-1.0.7.md`) — why it "looks the same".

## Scott, on gandalf
```owed
systemctl --user restart hermes-mcp
systemctl --user restart ailab
python3 ~/hermes/scripts/wt.py drop hermes godotmcp
python3 ~/hermes/scripts/wt.py drop ailab u4
python3 ~/hermes/scripts/wt.py drop ailab u4hand
python3 ~/hermes/scripts/wt.py drop ailab u4robot
python3 ~/hermes/scripts/wt.py drop ailab u4live
systemctl --user restart ailab        # the 🟡 robot rule (77ca56c)
```

## U4.5 live (18:00–18:08, after Scott's restarts) — Scott picked "1"
- Lab project **starfall-tetris-godot** = copy of `~/hermes-data/ship/starfall-tetris/src` in `starfall/` (no .godot/_saved/qa).
- **Run 39b18ba368** (deepseek-v4.1-flash, $0.024, 36 steps incl. one ▶ Continue): godot_check ✅ · godot_run ✅ · godot_shot with
  points → local eyes said **DONE not fully visible: no · both sleeve columns on screen: no** (the finding was real). Measured the
  frame with PIL, fixed `scripts/Menu.gd` (side padding + clip_text), re-shot: fits. Side effect: the buttons lost their blue
  border (`_fit()` copied Godot's default stylebox before the button was in the tree).
- **Run 6af1d76634** ($0.009): moved the padding into `_theme()`'s StyleBoxFlat, `_fit()` = clip_text only → shot at 1 s + 3 s,
  eyes: blue borders ✅, DONE fully visible ✅ (seen by me too). Diff = Menu.gd only, 4 small hunks; Main.gd etc. untouched.
- **🤖 godot_play live on gandalf** (Chrome, RTX 2060, load 22–26): fail both runs — reaches_start ✗ / responds ✗, no errors,
  no stall. Cause: the web build opens on the "NEW IN v1.0.7" settings screen and the title is drawn on the canvas, so the robot
  can't get in. Builder found that itself. **Fixed** (ailab `77ca56c`, merge `cc394f2`): can't-get-in + no errors + no freeze
  = 🟡 yellow (run finishes ✅ with a note + second look), red only on errors/freeze. **Needs `systemctl --user restart ailab`.**
- **📱 Try on phone path** (same call as the button, via API): `ship:f569fc9dcc9e` → **Starfall Tetris 1.0.8 Android (native)
  on the 🧪 test shelf** in 18 s, Godot check ✅. The button itself was not tapped: the bench opened on 🧼 Clean slate and I
  couldn't bring the old run's result card back — **Argus tap of 📱 Try on phone still owed.**
- The fix lives in the Lab copy only. `~/hermes-data/ship/starfall-tetris/src/scripts/Menu.gd` is unchanged (Scott decides).

## Left
- **U4.5 live proof** (after the restarts): Lab project with the Starfall src → builder task "Check the settings screen fits a
  720×1280 phone; fix it if cut" → godot_check/run/shot by itself, robot godot_play, ⏪, second look → 📱 Try on phone → Argus.
- Then U5 media lane → U6 proof prompts.

```craft
kind: build
when: filming a Godot game for a screenshot (--write-movie)
do: set the size in project.godot (display/window/size/viewport_width/height) — the movie writer films the viewport and ignores --resolution; give Xvfb a screen bigger than the window (-screen 0 2200x2200x24)
why: 2026-12-01 U4.1 — --resolution 390x844 still gave 1152x648 frames; the preview's 1280x720 Xvfb screen also clamps a phone-tall window
```

```craft
kind: build
when: the builder writes GDScript for Godot 4
do: look up any call it isn't sure of with hermes godot_api before writing it, then godot_check after each .gd change
why: 2026-12-01 U4 — godot_api returns the real 4.7.2 signature or did_you_mean (is_action_pressd → is_action_pressed); Godot 3 names don't exist in 4
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

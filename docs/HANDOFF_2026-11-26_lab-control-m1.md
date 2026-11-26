# HANDOFF — AI Lab control + content · M1 tap by words · 2026-11-26 07:00

**Before:** `~/hermes/docs/HANDOFF_2026-11-25_lab-capture-c4-rerun.md`

## Commits (not pushed)
- hermes `8e61a43d` — Argus taps a button by its visible words (`{"tap": "text=Family"}` / `tap_text`) from the phone's UI tree (`uiautomator dump`). Missing words → error lists what is on the screen. Goes in the click track. **Needs `safe_restart.sh hermes-mcp`.**
- ailab `7355f13` — shot plans may tap phone apps by words. **Needs `safe_restart.sh ailab`.**

**Tests (shell, fakes):** labcapture 54 ✓ · Lab capture run + polish 28 ✓. **Not proven live** — `adb exec-out uiautomator dump /dev/tty` on the Argus emulator has not been run.

## Not done from the c4-rerun list
- Tap paths for S2, S3, S5, S6, S8 in `~/hermes-data/captures/recipes.json` (button words in each app not known from the shell — live run shows them in the error line).
- Stray `null` under the demo card; demo title over the app header.

## Outline waiting on Scott's go (M2–M5)
- M2 🎞 Content brief: one instruction → plan of captures + made pictures + polish → assembled reel + stills → ✋ Use → portfolio inbox.
- M3 Assemble tool in Hermes (`capture_assemble`: title card, clips, stills, 16:9 / 9:16).
- M4 Desktop control under the ✋ session (focus window, keys, type, click) — needs Scott's choice.
- M5 Live test on gandalf + Argus touch test + c4-rerun leftovers.

continue: continue lab-control from the 2026-11-26 handoff

```craft
- capture · plan: on the test phone, reach a deeper screen by tapping the words on the button ({"tap": "text=…"}), then wait 1.5 s; pixel positions are never known.
```

```night
{
  "module": "M1-live",
  "prompt_file": "docs/HANDOFF_2026-11-26_lab-control-m1.md",
  "prompt_anchor": "## Not done from the c4-rerun list",
  "acceptance": [
    {"check": "tap-by-words green", "cmd": "cd ~/hermes && python3 -m pytest -q forge/labcapture", "expect": "exit 0"}
  ]
}
```

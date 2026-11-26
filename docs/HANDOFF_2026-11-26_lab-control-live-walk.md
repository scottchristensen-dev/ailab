# HANDOFF — AI Lab control + content · self-start + live-test walk · 2026-11-26 07:45

**Before:** `docs/HANDOFF_2026-11-26_lab-control-m2-m4.md`

## Commits (not pushed)
| Repo | Commit | What |
|---|---|---|
| hermes | `4b22e78b` | 📱🪟 a capture that needs the Argus phone starts it itself (`forge/labcapture/phone.py`: same AVD/port/scope as Hermes ▸ Argus, background screen noted in `xvfb.json`); a VM capture wakes the VM and waits. `HERMES_LAB_AUTOBOOT=0` turns it off. |
| hermes | `c249faed` | 🖥 key names fixed for xdotool (Return, Page_Down, F5); DISPLAY defaults to :0 |
| ailab | `c46c40b` | 👉 `#yours=labtest` glow walk · `/api/capture/selfcheck` · `/api/capture/restart-hermes` (fixed `safe_restart.sh --wait 120 hermes-mcp`) · captures wait up to 13 min |
| ailab | `4d4b7fa` | 🧪 `tools/lab-live-test.sh` + `.desktop` (copied to `~/Desktop/lab-live-test.desktop`) |

**Tests (Cowork shell):** hermes labcapture + mcp_capture 72 ✓ · Lab capture 34 ✓ · walk JS passes `node --check`. **Nothing live.**

## Unproven on gandalf (the walk tests these)
- phone self-start from the hermes-mcp service (KVM, systemd-run scope, Xvfb, screencap not black)
- `adb exec-out uiautomator dump /dev/tty` · xdotool from the service · the reel end to end · the 🔄 restart button
- the desktop icon may ask "Trust and launch" the first time (Mint)

## Live test
Double-click 🧪 **AI Lab live test** on the desktop → follow the glowing buttons. Or: `~/ailab/tools/lab-live-test.sh`.
Test 2 needs the Lab open in a browser window on gandalf (it films the window titled "AI Lab").

## Still open
Same list as the M2–M4 handoff (recipe tap paths, stray `null`, reel sound, reel button in 🧭, VM keys/clicks) + Argus touch test of the walk bar.

continue: continue lab-control from the 2026-11-26 handoff

```craft
- capture · plan: never tell Scott to start the test phone or the VM — a capture starts them itself; allow 1–3 minutes on the first step.
- capture · desktop: write keys by name (Return, Page_Down, ctrl+t); one key per step.
```

```night
{
  "module": "M5-live-leftovers",
  "prompt_file": "docs/HANDOFF_2026-11-26_lab-control-m2-m4.md",
  "prompt_anchor": "## Still open",
  "acceptance": [
    {"check": "capture core green", "cmd": "cd ~/hermes && python3 -m pytest -q forge/labcapture forge/projects/tests/test_mcp_capture.py", "expect": "exit 0"}
  ]
}
```

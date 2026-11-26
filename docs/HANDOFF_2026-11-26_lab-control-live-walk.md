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

## Live 07:46–07:50 (Claude drove test 1 in Chrome)
- **Proven live:** phone tap by words (`text=Month`) · Argus shot (👁 100%) · 8 s clip · `capture_assemble` reel `~/hermes-data/captures/ai-lab/2026-11-26/074918-reel-epochron.mp4` (1920×1080, 13.4 s, title + 2 captions; frames looked at) · reel copied into the project `captures/20261126-074936-0-reel.mp4`.
- **Fixed after it:** ailab `bbc14e0` (🎥 never asks "who writes the code?") · `462c288` (walk: running/finished from the live-runs list, ⏹ stops old runs, no loops) · `6e11e7a` (run stays running until the reel is joined + ✋ answered — **needs `safe_restart.sh ailab`**).
- **Not yet live:** phone self-start (phone was already up) · test 2 desktop control · 🎨 made opening picture · VM wake.
- The month view shows an "ERASMU…" event on the 12th — don't put this reel on the site as is.

## Live 09:12–09:15 (test 2, Claude drove it; Scott tapped ✋ Allow)
- **Proven live:** ✋ gate (refused → Needs You card → approved → allowed) · xdotool from the hermes-mcp service · HIL desktop clip `~/hermes-data/captures/ai-lab/2026-11-26/091409-desktop-scroll-desktop.mp4` (1920×1080, 10.0 s) · two Page_Down presses landed while recording (the focused window scrolled).
- **Bug fixed, not yet live:** hermes `65ce2c83` — window search by title never matched a name with a space. **Needs `safe_restart.sh hermes-mcp`.** Until then only whole-screen desktop clips work.
- The whole-screen clip shows everything on the desktop (a VLC video, a terminal) — not portfolio material; name a window.
- ✋ card was hard to find among 130 Needs You rows — pin ✋ desktop requests to the top (open).
- A 👁 check sat at "225 s" for minutes at ~09:05, then finished by itself (a second reel landed 09:13). Cause not found.

## Live 09:16 (test 2 by window name)
- **Proven live:** hermes `65ce2c83` — "AI Lab" window found by title, brought forward, filmed alone: `~/hermes-data/captures/ai-lab/2026-11-26/091623-desktop-scroll-ai-lab.mp4` (2560×1400, 10.0 s, only that Chrome window; frames looked at).
- The Lab restarted during the 👁 check (run f2181606d7 → "▶ Resume"); the clip is in Hermes's captures, not yet in the project.
- With several windows matching a title the first one is taken (it picked a Chrome window on the Lab's start page, which has nothing to scroll — the key presses can't be seen in this clip).
- Open: pin ✋ to the top of Needs You · cold phone boot · 🎨 opening picture · VM wake · recipe tap paths · stray `null`.

## 09:25 usability fixes (not live)
- hermes `needs_you.py` — ✋ desktop request pinned first in Needs You (**dashboard restart:** `~/hermes/dist/hermes-local/scripts/dashboard_restart.sh`). Not checked on screen: the Command Center Digest may order its cards its own way.
- hermes `desk.py` — several matching windows → the front one (**`safe_restart.sh hermes-mcp`**).

## Live 10:52 (reel with a made opening picture)
- **Proven live:** 🎨 opening picture through the Lab's picture maker (venice/lustify-v8, $0.01) → title card → reel `~/hermes-data/captures/ai-lab/2026-11-26/105226-reel-epochron.mp4` (1920×1080, 5.4 s; frames looked at) · ailab `6e11e7a` (run stayed running until the ✋ inbox card).
- The made picture carries garbled calendar lettering (asked for "no text"; a calendar draws its own). Pick subjects without lettering for opening pictures.
- **Still not proven:** cold phone boot (the phone was up again), VM wake.

## 11:10 leftovers (not live — needs `safe_restart.sh hermes-mcp ailab`)
- hermes `6d0fcc4e` 🙈 keep-private words (default `erasmus`; list in `~/hermes-data/captures/private_words.json` `{"words": [...]}`): phone captures are marked from the phone's own screen text; reel refuses the piece unless allowed; portfolio inbox refuses it and any reel built on it. Phone only — desktop / browser / VM captures are not checked.
- ailab `0599756` 🙈 one card per private capture (⭐ keep it out of the reel) · the 🧭 card's stray `null` gone.
- hermes recipe tap paths: S3 Health · S4/S6 Month · S5 Day. **Still open:** S2 player (needs a book on Argus), S8 installer (no VM control), S5 may want the day *sheet* (tap a day cell) rather than the Day tab.
- Cold phone boot still unproven.

# HANDOFF — AI Lab control + content · M2–M4 built · 2026-11-26 07:05

**Before:** `docs/HANDOFF_2026-11-26_lab-control-m1.md` · Scott's pick: **1 — full desktop control inside the ✋ session**.

## Commits (not pushed)
| Repo | Commit | What |
|---|---|---|
| hermes | `8e61a43d` | M1 👆 Argus taps a button by its words (`{"tap": "text=…"}`) |
| hermes | `b74f3f78` | M3 🎞 `capture_assemble` (captures + title card → one reel 16:9 / 9:16 / 1:1, `forge/labcapture/assemble.py`) · M4 🖥 `forge/labcapture/desk.py` (focus / key / type / click / scroll via xdotool; ✋ re-checked every step; never at night; ledgered; `window` = title words) |
| hermes | `b2a54a89` | caption line on phone-app clips moved to the bottom (was over the app header) |
| ailab | `7355f13` | M1 plans tap phone apps by words |
| ailab | `bb85a5c` | M2 🎞 content brief: plan carries a reel (+ optional 🎨 AI-made opening picture via `makers.make_picture`) → assemble → ✋ asks before the portfolio inbox · desktop `do` steps |

## Tests (Cowork shell)
- hermes labcapture 62 ✓ (real ffmpeg reel: 1920×1080, 6.5 s, frames looked at) · mcp_capture + mcp_server + night queue ✓.
- ailab capture run + polish 31 ✓. **Full Lab suite not run to the end** (another session has uncommitted work in `ailab/`; `test_acceptance_fixture_task_completes_in_srt` fails with and without these commits).
- **Nothing proven live.** Unproven on gandalf: `adb exec-out uiautomator dump /dev/tty` on Argus · xdotool installed + works under the Lab service's DISPLAY · the 🎨 opening picture · the whole brief end to end.

## Note
A `git stash` / `stash pop` was run in `~/ailab` at 06:56 for one test and swept the other session's uncommitted files for about a second; they came back unchanged (stash list empty). No stash was used after that.

## Live test on gandalf
1. `~/hermes/scripts/safe_restart.sh hermes-mcp ailab`
2. Lab → 🎥 Capture chip → type: `Open Epochron on the test phone, take a shot of the month view, tap Family and take a shot, record 8 seconds, then put it together as a reel for my portfolio titled "Epochron"`
3. Plan card must end with a 🎞 line → ▶ Start → reel in captures/ → ✋ card asks about the inbox.
4. Desktop: `Record 10 seconds of my Tabula window on my desktop while you press ctrl+n and type "hello"` → ✋ Allow in Needs You → clip.
5. Argus touch test of the new ✋ reel card.

## Still open
- Tap paths for S2, S3, S5, S6, S8 in `~/hermes-data/captures/recipes.json` (a missed tap now lists the words on screen).
- Stray `null` under the demo card (`ailab/web/index.html` — left alone, the other session is editing it).
- Reel is silent; no music / voice-over. No reel button in 🧭 Capture recipes yet (chat brief only).
- VM control (keys/clicks in the Windows test VM) not built.

continue: continue lab-control from the 2026-11-26 handoff

```craft
- capture · plan: on the test phone, reach a deeper screen by tapping the words on the button ({"tap": "text=…"}), then wait 1.5 s; pixel positions are never known.
- capture · reel: give every step a short caption — the reel prints it under that piece; a title of 60 characters or fewer.
- capture · desktop: prefer key steps over clicks on Scott's desktop; never guess a click position.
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

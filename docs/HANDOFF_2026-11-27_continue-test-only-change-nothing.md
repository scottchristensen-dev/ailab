# Handoff — 2026-11-27 · 🚨 Ask 💬 chat: live touch test (option 1)

## Commits
- `b788b6a` `tools/askchat_touch.py`: touch test on the Argus phone. It opens a real failed 🤖 Make run
  (default `ai-lab 92aef405e8`, the "No open window has 'AI Lab'" capture fail), measures both 🚨 buttons (final area +
  red step in 🔎) for ≥44 px height, not hidden under sticky bars, and no sideways scroll. Then it taps the top button with
  `adb input tap` and checks /improve: error in the box, `#ask=` cleared, `C.id` empty (nothing sent), and a reload
  doesn't re-run the hand-off. It reuses the `guided_touch.py` helpers.

## Proven
- `tests.test_askchat` 5/5 green. The script passes `py_compile`.

## Not proven / left
- **The script has never been run.** This chat can't run python, adb or curl without approval (both attempts asked
  for approval). Scott, or a session that has approval, runs: `python3 ~/ailab/tools/askchat_touch.py`. Pictures go to
  `~/hermes-data/_tmp/touch-askchat/`.
- The script drives the page through globals (`store`, `view`, `render`, `curProject`, `C`). If a check fails with
  `_err`, look at those names first.
- After a reload, the chat box still holds the draft. That's by design (`chat.draft`). The script only checks that the
  hand-off isn't run a second time.
- Ideas #2 (⏱ + 🔔) and #3 (🧵 fold steps) not started.

```night
module: M-askchat-live-run — run tools/askchat_touch.py on Argus, fix whatever it flags
prompt_file: docs/HANDOFF_2026-11-27_continue-test-only-change-nothing.md
acceptance:
  - python3 ~/ailab/tools/askchat_touch.py exits 0
  - pictures 01-run … 04-reload exist in ~/hermes-data/_tmp/touch-askchat/
```

```craft
kind: build
when: a touch test needs a Lab page showing one specific past run
do: set the page's own store keys (project, wbtab=agent, agrun.<pid>, steplog) over CDP, then `view='start'; render()`.
    Don't click through the 🚪 welcome screen, because freshStart() clears agrun.<pid>
why: freshStart in index.html sets agrun.<pid> to null; askchat_touch.py uses the store-key route
```

continue: continue continue-test-only-change-nothing from the 2026-11-27 handoff

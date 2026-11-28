# Handoff — 2026-11-26/27 · Make pane ideas → 🚨 Ask 💬 chat

Started test-only (3 ideas for the 🤖 Make pane, nothing changed). Scott then picked idea #1 and approved the build.

## Commits
- `c9e76e9` 🚨 Make → 💬 chat: "Ask 💬 chat about this" on a run that went wrong (final + each red step in 🔎) →
  `/improve#ask=<text>` → fresh chat, box pre-filled (project · run · state · task first line · error · ℹ️ why · last 3 steps,
  ≤1800 chars). Nothing is sent; Scott picks 🔒/🔓 + ⚡/💪/🧠 and taps ▶.

## Proven
- `tests/test_askchat.py` (5): runs the page's own `askChatText` in node (content, last-3-steps, length cap, chosen step),
  every inline script in index.html + improve.html parses, chat page never calls lchat/new|send by itself.
- `tests.test_labchat tests.test_improve tests.test_capture_run` green (67 total with the new file).
- Pages are read from disk on each request (`server.py` WEB read_bytes) → no restart needed.

## Not proven / left
- **Not seen live**: no failed run was opened on a phone; the Argus 393 px touch test of the button was not run
  (curl/Argus calls needed approval in this chat). Button is `.askchat` min-height 44 px.
- Shows for states failed · unproven · capped · refused, or stopped-with-an-error. Done runs with a recovered
  mid-run error show the button only on the red step inside 🔎, not on top.
- Ideas #2 (⏱ progress + 🔔 ping) and #3 (🧵 fold finished steps) not started.

```night
module: M-askchat-live — Argus touch test of 🚨 Ask 💬 chat on a planted failed run
prompt_file: docs/HANDOFF_2026-11-26_test-only-change-nothing-reply.md
acceptance:
  - a failed 🤖 Make run shows "🚨 Ask 💬 chat about this" on the final area and on its red step
  - Argus 393 px: button ≥44 px tall, not covered by the sticky bars
  - tapping it opens /improve with the error in the message box and nothing sent; reload does not re-fill
```

```craft
kind: build
when: a Lab page button should hand text to the 💬 chat
do: open /improve#ask=<encodeURIComponent(text)>, fill the box, clear the hash with history.replaceState; never auto-send
why: Scott keeps the brain choice (💲) and the send tap; tests/test_askchat.py checks the page never calls lchat/new|send itself
```

continue: continue test-only-change-nothing-reply from the 2026-11-26 handoff

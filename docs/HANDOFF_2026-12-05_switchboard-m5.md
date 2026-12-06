# HANDOFF 2026-12-05 — Switchboard M5 · Desk screen

## Done
- New page **`/desk`** (`ailab/web/desk.html` + `desk.js`, routes in `server.py`): Claude-Desktop-style shell on the same
  `/api/guided/*` engine + chat ids as Guided (any chat opens in either).
  - Left: chats (`chat-sidebar.js`); 💬 folds it on desk, opens it on phone (＋ New lives there on phone).
  - Centre: thread · model chip on every answer · numbered ❓ card with ⭐ · ✋ Hand off / 🔓 Auto / ↩ Back (M2).
  - **One "Now doing" card** above the box: answering → build (🚀, tap = side) → plan readiness (Build mode only) → focus → idle.
  - **Side panel** opens only for a result (👁 mockup in sandboxed frame, 🗺 plan, 📎 file, 🧾 build prompt, 🚀 build stages); ✕/Esc closes.
  - **Modes** 🔨 Build / 🎨 Make: per chat on this device; Make hides the plan meter and swaps starters (character, dress, picture, motion, clip).
  - Header: 🔒 privacy cycle (M3) · 💵 Licensed meter (M4; phone shows %) · ☀️/🌙 toggle (`ailab.theme`, shared with Guided).
  - **☰ drawer**: every Guided tool (deep link `/guided?chat=<id>`), every Lab page, D5 overrides (tier pin, card, privacy select, roster, Make pickers, ladder/Model Scout in Hermes Settings).
- Old pages untouched and still routed. `tests/test_desk.py` (8). ailab guided/livepage/desk: 77 pass.
- Checked by screenshot at 1400 px + 393 px (stub engine): no console errors, header fits 393 px, drawer + side panel render.

## Not done / owed
- `test_guided.py::test_sessions_s2_start_sheet` already fails on master (guided.html errand change) — not M5.
- **Touch test on Argus** (TOUCH_TEST_STANDARD) not run from Cowork — owed: /desk, ☰, ✋, 🔒.
- Mode is screen-only (engine doesn't know Build vs Make yet) → M6 makes Make starters real maker actions.
- 📎 attach in Desk not built — ☰ → Attach files opens Guided.
- `/desk` is not the front door yet; `/` stays home.html until Scott picks.

```owed
systemctl --user restart ailab
```

Continue: `continue switchboard from the 2026-12-05 M5 handoff — M6 makers`

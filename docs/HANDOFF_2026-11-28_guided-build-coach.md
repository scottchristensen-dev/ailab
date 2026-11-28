# HANDOFF 2026-11-28 — Guided: 🖼 thumbnails · 🚀 build coach · 1-click build · progress animation

**Scott's ask:** thumbnail previews of attachments; on every tier the chat pushes for a build with advice, proposes it,
a 1-click button / command starts it, and an animation shows build progress. **Pick:** 1 — headless Claude Code now.

## Built (tests green)
- **hermes `946d218b`** — `attach.make_thumb()`: picture shrunk on add, video middle frame, PDF page 1 (`pdftoppm`),
  text = first 4 lines; `thumb`/`head`/`full` in the chip + message data.
- **hermes `ec3d74b5`** — `engine.COACH` on the lab face (all tiers): one advice, one question, push to 🚀, last line
  `BUILD: % | title | missing` → stripped, `c.readiness`. `forge/chat/buildrun.py`: checks (halt, kill switch, plan login,
  Day budget, one at a time, no ERASMUS/HIGH, order.validate tier) → one-module order → detached
  `python3 -m forge.chat.buildrun run <id>` → Night Shift `runner.run_one` on the Day sched (window set to now, stream-json
  transcript), branch `day/<date>/chat-<slug>`, never merges/pushes. `POST /iris/chat/build`, "build it" in send,
  `GET /iris/chat/build?bid`. forge/chat **66 passed**.
- **ailab `721ff3d`** — Guided: thumbnails on chips + sent messages (tap → full picture / video / what Hermes read);
  🎯 readiness bar + 🚀 Build it (glows at 80%+, 2nd tap under 80%); build card: 📋→🔨→🧪→📝→✅ rail (pulse, hammer,
  striped bar), live "now doing" line, 📦 commit ticks, copy continue line / branch, 🔁 retry. tests/test_guided **13 passed**.

## Added 03:20 — ❓ questions + 🚦 gates (Scott: "multiple choice + write-in, plan progress, colour when safe")
- **hermes `bf53b90a`** — COACH asks ONE question as a ```ask block (2-5 options, ⭐ pick); `parse_ask()` falls back to
  the last numbered list near the end (small models). `GATES:` line → goal/done/module/risks; **project gate = 🎯 focus,
  set by code**. `gate_view()` colour red/amber/green. `buildrun.preflight()` rows + `GET /iris/chat/preflight` (login
  check cached 60 s). forge/chat **71 passed**.
- **ailab `93c391c`** — ❓ card under the latest reply (tap = sends "2. label", write-in box + Send); 🚦 panel 🔴 Planning →
  🟠 Getting close → 🟢 Safe to build (green border, 5 gate chips ⚪🟡🟢, ✈ pre-flight n/n); 🚀 green only when all gates +
  pre-flight clear, else 2-tap "Build anyway"; disabled if pre-flight fails. Rendered in Chrome at phone size, no page errors.

## Added 04:20 — ✍ blend + 💬 chat space (Scott: "no promoted answers toward my goal"; "screen too full")
- Live finding: Dolphin (Underground) never writes the ```ask block or BUILD/GATES lines — writes "Questions:" bullets.
- **hermes `8d26ba43`** — `forge/chat/coachfill.py`: only when the reply lacks the card or the gates, local
  `qwen3.5:4b` (env HERMES_COACH_MODEL) fills a JSON-schema form (one goal-moving question, 2-4 options, ⭐ + why, gates,
  %). Model's own card/gates win. `tests/conftest.py` stubs it. forge/chat **74 passed**.
- **ailab `03cb241`** — ⭐ shows "↳ why"; "✍ filled in on gandalf" note; 💬 header toggle = chat only (hides side cards,
  starters, Park/Build-prompt row); tap the plan line → one line + 🚀; both kept in localStorage; ⭐ border was red
  (clashed with the 🎤 `.rec` class) → `.pick`. Rendered at phone size, toggles survive reload, no page errors.
- Note: the live chat in 20261128-427670ee is planning DRM circumvention (StreamFab-style). Not helped; 🚀 would hand it
  to Claude Code, which refuses that work.

## Added 04:50 — 🔍 review before 🚀 + ✅ ↩ 📱 after (Scott: "2+3")
- **hermes `fd516a43`** — `forge/chat/review.py`: build prompt → local `qwen3.5:9b` (env HERMES_REVIEW_MODEL) gap check +
  fresh eyes (JSON form, ≤3 gaps, ≤3 must-not-break). Gaps → a `kind: review` message with ⭐ "Answer the gaps first" /
  "Build anyway" (BUILD_WORDS/FORCE_WORDS → skips review, uses the held prompt). Model down → notice, build goes on.
  `buildrun.summary/merge/undo/touch/touch_state`: merge `--no-ff` into the repo's current branch, refused if the build's
  files have uncommitted edits (other sessions), conflict → `merge --abort`; undo = `revert -m 1`; touch = run
  `tools/*touch*.py` from the diff (repo after merge, else worktree), detached, rc file. Routes `POST /iris/chat/build/
  merge|undo|touch {bid,id}`. forge/chat **79 passed** (merge/undo/touch on a real temp git repo).
- **ailab `6afc015`** — finished card: 📊 stat, 📄 files, 📝 handoff head, ✅ Merge / ↩ Undo (2 taps each), 📱 Touch test +
  result tail, restart line to copy; "Your OK" pulses until merged. Rendered at phone size, no page errors.

## Added 05:15 — 📎 into the build + 📱 touch test
- **hermes `8d8fa22c`** — the 🧾 build prompt and the ✍ fill-in now carry what Hermes read from attached files (so 🚀 and
  the 🔍 review see the screenshot text). forge/chat **80 passed**.
- **ailab `e92913b`** — `tools/guided_coach_touch.py` (Argus, $0: seeds a chat on Underground with a ❓ card, gates and a
  📎 picture; taps thumbnail → viewer → ✕, 💬 on/off, plan shrink/open, 🚀 first tap only, write-in focus, ⭐ sends).
  Plan line tap target → 44 px. Not run yet (needs gandalf + Argus).

## Owed (gandalf)
```
systemctl --user restart iris-receiver ailab     # again after the 04:50 commits
ollama list | grep -E 'qwen3.5:(4b|9b)'            # fill-in (4b) + review (9b) models must be pulled
cd ~/hermes && python3 -c "from forge.chat import buildrun as B; print(B.checks() or 'ready to build')"
python3 ~/ailab/tools/guided_coach_touch.py         # Argus touch test, $0
```
- Live: chat in Guided with 🎯 on ailab → readiness climbs → 🚀 → card animates → branch + handoff.
- Argus touch test: ❓ option tap + write-in, 💬 chat-only, plan-line shrink, ✅/↩ two-tap, 🚀 tap, second-tap-under-80%, thumbnail tap opens the viewer, ✕ Close.
- Live: 🚀 → 🔍 review (gaps card or straight on) → build → ✅ Merge → restart → 📱 Touch test → ↩ Undo works.
- Not proven: the review model's gap quality on real prompts; a touch test only exists if the build adds tools/*touch*.py.

Continue: `continue guided build coach from the 2026-11-28 handoff`

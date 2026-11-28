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

## Owed (gandalf)
```
systemctl --user restart iris-receiver ailab
cd ~/hermes && python3 -c "from forge.chat import buildrun as B; print(B.checks() or 'ready to build')"
```
- Live: chat in Guided with 🎯 on ailab → readiness climbs → 🚀 → card animates → branch + handoff.
- Argus touch test: 🚀 tap, second-tap-under-80%, thumbnail tap opens the viewer, ✕ Close.
- Not done: ✅ merge button for a finished branch (merge by hand/Claude for now); small local models may skip the
  BUILD line — the meter then shows "keep talking" and 🚀 Build anyway still works.

Continue: `continue guided build coach from the 2026-11-28 handoff`

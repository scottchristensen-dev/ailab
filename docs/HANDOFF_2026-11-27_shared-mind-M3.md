# HANDOFF 2026-11-27 — 🕒 shared Mind, M3 (Now: screenshots → plain lines every chat sees)

Outline: `~/hermes/docs/OUTLINE_2026-11-27_shared-mind.md` · M2: `~/hermes/docs/HANDOFF_2026-11-27_shared-mind-M2.md`.
Scott's go for M3: 03:17. Source of pictures: Lab chat 📎 first (his pick B1).

## Built
`~/ailab`
- **`ailab/now.py`** — the Now log, `~/.config/ailab/mind/now.jsonl` (dated rows, newest last; 7 days / 400 rows roll off).
  - **Observer:** a picture is kept in `~/hermes-data/mind/now/` (0600), a row starts as 👁 *looking*, then Hermes
    `vision_check` (local model on gandalf, $0, nothing leaves gandalf) writes 2–3 plain lines: which app/page,
    what is on screen (errors word for word), what Scott seems to be doing. Fails softly: the picture stays, `why` says why.
  - ✗ forget removes the line **and** deletes the picture.
- **Mind:** Now lines go in the **task** block (never the cached always block), first in it so a portal's cut keeps them.
  Local model: the newest 8. Hosted model: only when the ask is about now ("working on", "right now", "this screen",
  "latest"…) or a line fits the ask — and never a line the sensitive filter flags.
- **Lab chat 📎** (`web/improve.html`): up to 4 screenshots per message (PNG/JPEG/WebP, ≤ 8 MB), thumbnails with ✗,
  shown in the sent bubble. Claude Code brain gets the file path and **reads the picture itself** (`--add-dir` the pics
  folder); a Lab-model brain gets gandalf's description.
- **🧠 Memory page → 🕒 Now card:** last 12 lines with thumbnail, time, where, ✗ forget.
- **Routes:** `POST /api/now/picture {data, where, note}` · `POST /api/now/note {text, where}` · `POST /api/now/forget {id}` ·
  `GET /api/now` · `GET /api/now/pic?id=` (memory flag off → off / 404).

`~/hermes`
- `forge/projects/mcp_vision.py` + `mcp_server.py`: `vision_check` takes an optional **`question`** (≤ 600 chars) that
  replaces the artist caption question. Iris / MCP get Now through the existing `forge/mind/client.py` (no change needed).

## Proven (Cowork sandbox)
- Lab: `python3 -m unittest discover -s tests` → **834 OK** (8 new in `tests/test_now.py` + the M1 13).
- Hermes: research_chat + mcp_server + mcp_vision + mind → **136 passed** (1 new: own question replaces the caption).
- Real HTTP on a scratch Lab: upload → 👁 looking → picture served back → standalone → `failed` with why;
  a Now note → `/api/mind?ask=what are we working on right now` (hosted) contains it.
- Both pages pass `node --check`.

## Not proven
- **No real vision run** — the sandbox Lab is standalone. The description quality of qwen3.5:4b on screenshots is unknown.
- **No browser or phone look** at 📎 or the 🕒 Now card → Argus touch test owed (phone-usable UI).
- Iris answering "what are we working on" from a real screenshot — not run.

## Owed on gandalf
```
cd ~/ailab && python3 -m unittest discover -s tests 2>&1 | tail -3 && AILAB_NO_OPEN=1 bash tools/ailab-open.sh
cd ~/hermes && python3 -m pytest -q forge/projects/tests/test_mcp_vision.py forge/mind/tests && systemctl --user restart hermes-daemon
```
(UNVERIFIED that `hermes-daemon` hosts the MCP server — the Kairos K2 handoff names it; restart whichever serves `vision_check`.)
Then: 🛠 Lab chat → open a chat → 📎 a screenshot + "what is this?" → send. Wait ~30 s, 🧠 Memory → 🕒 Now shows the
description. Iris 💬 hosted chat: "what are we working on right now?" → it should mention that screen.
Argus touch test: 📎 button, thumbnail ✗, 🕒 Now ✗ (all 44 px).

## Left
- **M4** archive search (FTS5 over handoffs + chats) · **M5** nightly Reflector + fresh Claude export.
- Later sources for Now (outline B2/B3): Iris share sheet + phone screen recorder, HIL desktop capture.
- Small: "🧠 used" under Iris answers; prompt builder → Mind; trim the ~1,000-letter budget overshoot.

- No `night` block on purpose: M4 waits for Scott's go and for M3's live check.

```craft
kind: build
when: a portal trims the memory block it is given to a fixed size
do: put the time-sensitive lines (Now) first in the task block, rules and fitting lines after
why: 2026-11-27 Mind M3 — Iris cuts the task block at 1,200 letters; Now lines appended last would be cut first
```

continue: continue shared Mind from the 2026-11-27 handoff — M4

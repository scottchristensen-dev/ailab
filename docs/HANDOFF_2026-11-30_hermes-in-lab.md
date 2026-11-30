# HANDOFF 2026-11-30 — Hermes inside the AI Lab (🪟 live screen) + 🪞 Show & change upgrade

Outline: Project doc `claude/OUTLINE_2026-11-30_hermes-in-lab.md`. Scott's picks: **inside Guided**, **gandalf desktop first**; plus "upgrade Show & change and make it easier to find".

## Commits (ailab master, not pushed)
- `8786ec1` backend — `ailab/livemap.py` (new): page map grouped by Hermes `web/tool_catalog.json` cards (home / cards / 📄 Other pages), 📸 page pictures job (Playwright via NOW port, JPEGs in `~/.config/ailab/live/thumbs/<app>/`), picture of a picked spot. `livepage.py`: **WebSocket pass-through** (New only while 🔓 saving is on). `server.py`: `/api/live/home|map|thumb|shots|area`, `/live` + `/show` page, `/live-panel.js`. Workspace id = the app's repo id (`hermes`, MASTER P1 rule) so Guided, /live and the Lab share changed copies.
- `84af127` front — `ailab/web/live-panel.js` (new, shared): ▦ Pages map (search, picture cards, 📸 Refresh), ⬅ Now clickable (tracks where Scott clicks), ➡ New, Now/Both/New, ⛶ full screen, drag-resize height (kept), phone: stacked + swipe Now↔New, 👆 point, 🔓 New may save, ✨ quick change → 🚦 + 🤖 → ✅ Keep / 🗑. `live.html` (new): 🪞 Show & change on its own page. `index.html`: 🪞 view now mounts the shared panel; 🪞 button in the top bar (and ⋯ More). `guided.html`: 🪟 header button + 🪞 link; **🪟 Hermes — live** card above the chat (opens by itself the first time when the chat's project is hermes or unset); 👆 a spot → ✏ Change / ➕ Add to / 🛠 Fix / 🧱 Build on → picture of the spot attached + box filled with page, file path and CSS path.

## Tests
- `tests/test_livemap.py` 11 pass; `test_livepage.py` still green (29 together).
- Full suite: 1192 pass; 4 failures **not from this build**: `test_now.py::LabChat::test_page_thumbnails_need_no_blob_urls` (improve.html), `test_simplify.py::test_less_on_screen` (libopen string), `test_rebuild.py` ×2 (motion host data).

## UNVERIFIED
- Flag `live` in `~/.config/ailab/config.json` (not mounted). Off → the panel says how to turn it on.
- Playwright on gandalf (needed for 📸 pictures + 📍 spot picture; the 🤖 robot already uses it).
- Hermes pages that ask the robot to sign in: their pictures show the sign-in (the map notes how many).
- Guided attach thumbnails use blob: URLs, which the Lab CSP blocks (pre-existing — the attachment still sends).

## Scott runs on gandalf
```
~/hermes/scripts/safe_restart.sh ailab
cd ~/ailab && git push
```
Then: Lab top bar 🪞 → /live → ▦ Pages → 📸 Refresh pictures → tap a page → click around in Now → 👆 a spot → ✨ change → Both → ✅ Keep / 🗑.
Guided: 🪟 → 👆 a spot → ✏ Change → the box fills + picture attaches → send.

## M5 — touch test (left)
Write `tools/live_touch.py` (pattern: `tools/guided_touch.py` + `hx_touch.py`, Argus phone + desktop size): /live opens, ▦ Pages shows groups, tapping a card loads Now, 👆 pick posts a chip, Guided 🪟 card toggles and 📍 ✏ Change fills `#box`. No spending: never press ✨ Make it.

```night
{
  "module": "M5",
  "prompt_file": "docs/HANDOFF_2026-11-30_hermes-in-lab.md",
  "prompt_anchor": "## M5",
  "acceptance": [
    {"check": "live tests pass", "cmd": "python3 -m pytest -q tests/test_livemap.py tests/test_livepage.py", "expect": "exit 0"},
    {"check": "touch script parses", "cmd": "python3 -m py_compile tools/live_touch.py", "expect": "exit 0"}
  ]
}
```

Continue: `continue hermes-in-lab from the 2026-11-30 handoff — M5 touch test`

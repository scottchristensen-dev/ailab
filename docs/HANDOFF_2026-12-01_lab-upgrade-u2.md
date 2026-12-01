# HANDOFF 2026-12-01 — Lab upgrade U2: workbench split + top bar (done, live)

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u1-live.md`. Scott: "1+2+3" (Next-card scroll, project pill, then U2 — outline approved).

## Built (all merged, live)
- **Door** (`df69034`): project pill follows the workbench's `ailab.project` when nothing was picked on the door · ✋ Next card scrolls into view.
- **U2 split** — step A `990ac43` (route + files + tests), step B `d526766` (page switched after Scott's restart).
  - `ailab/web/index.html` = markup only (86 lines; was 5,238 lines / 471 KB).
  - `workbench.css` (styles) · `wb-core.js` (top bar, trail, projects, Yours) · `wb-bench.js` (views, workbench, cast, video breakdown)
    · `wb-agent.js` (live preview, agent) · `wb-library.js` (Compare, Library, render + boot). Classic scripts — shared globals, **load order = index.html order**.
  - `server.py` `WB_FILES` serves them, read per load, `no-store` (same as the page) — edits show without a restart.
  - Cut is byte-for-byte: the parts rebuild the old page exactly. acorn check: nothing run at load reaches a later file.
- **Tests**: `tests/_web.py` → `workbench()` (page + the parts it links) and `served(base)` (over HTTP, each part must be 200). 30 test files moved to it.
  `tests/test_workbench_split.py` (5). Full suite **1228 pass**; 1 fail = `test_compare` secret scan can't run git in a Cowork worktree (environment).
- **U2.3 top bar** (`workbench.css`, `25772a1`): words beside the 13 icons need ~1,870 px. Words from 1900 px · icons only 1300–1899 · ⋯ menu under 1300.
  Range media queries (`width < 1300px`) — at Scott's ~109% zoom the page is 1299.4 px wide and fell between `max-width:1299` and `1300`.

## Seen live (Chrome on gandalf, after the restart)
Workbench loads the 4 files, 0 console errors; all 11 views (start, chat, prompt, agent, compare, library, live, memory, preview, review, settings)
render with no error. Top bar at 412 / 1129 / 1299 / 1300 / 1600 / 1899 / 2264 px: no overlap, no clipped words, no sideways scroll.
Door pill shows "hermes" like the workbench.

## Argus touch test — PASS (13:00, Pixel 5 AVD, 393×722, real taps via /api/argus)
Front door: loads, 6 chips, no sideways scroll, only the reserved kind line < 44 px · ☰ opens full height + ✕ closes · results fold
opens (3 tiles) + closes · 🎨 chip sets the kind · typed + Send → picture ✅ 25 s 👁 100/100 · ★★★★ saved · ✅ Kept · ⋯ More opens
(🎬 Bring to life · ⬇ Full size) · ✋ Next → 3 Not now removes it · no "Not saved" line.
Workbench: loads wb-core/bench/agent/library.js, no sideways scroll, top bar 48 px, every control 44×44 (back, door, home, ⋯, ⚙, theme)
· ⋯ opens 8 entries at 48 px · 📚 Library opens from it · ← Back returns. Touch test for U1 + U1b + U2 = done.
Rig note: with the keyboard up, taps must subtract `visualViewport.offsetTop` (added to TOUCH_TEST_STANDARD.md as `tapVV`, hermes `704aa2b`).

## Rule for anyone editing the workbench now
Edit the part that holds the code (`grep -n "function name(" ailab/web/wb-*.js`). A new top-level call that runs at load goes in the
**last** file it needs (boot lives in `wb-library.js`). Page-text tests: use `workbench()` / `served()`, never read index.html alone.

## Scott, on gandalf
```owed
python3 ~/hermes/scripts/wt.py drop ailab door23
python3 ~/hermes/scripts/wt.py drop ailab u2split
python3 ~/hermes/scripts/wt.py drop ailab u2b
python3 ~/hermes/scripts/wt.py drop ailab u2gap
python3 ~/hermes/scripts/wt.py drop ailab u2hand
python3 ~/hermes/scripts/wt.py drop ailab livepass
python3 ~/hermes/scripts/wt.py drop ailab doornits
python3 ~/hermes/scripts/wt.py drop ailab doornits2
python3 ~/hermes/scripts/wt.py drop ailab touchrec
python3 ~/hermes/scripts/wt.py drop hermes touchvv
```

## Left
U3 builder engine (git checkpoints, spec/plan/tasks file, second-model review, native tools) → U4 game lane → U5 media lane → U6 proof prompts.

```craft
kind: build
when: a media query pair splits at a whole pixel (max-width: 1299px / min-width: 1300px)
do: use range syntax (width < 1300px / width >= 1300px)
why: 2026-12-01 U2.3 — at 109% browser zoom the viewport was 1299.4 px and matched neither rule (⋯ menu hidden, icons shown)
```

```craft
kind: build
when: splitting one big inline <script> into several files
do: parse it (acorn) and follow every call made at load time through the functions it reaches; a call into a later file breaks, a reference (onclick = fn) does not. Merge the route first, switch the page after the restart.
why: 2026-12-01 U2 — 184 top-level statements, 0 real forward calls; two-step merge kept the live workbench working through the restart gap
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

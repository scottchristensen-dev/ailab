# HANDOFF 2026-11-30 — 🗂 AI Lab work tabs W1 + W2

Scott's picks 12:32: **strip at the top of the chat** · **W1 + W2 now, W3 saved sets + W4 phone↔Lab sync later**.
Outline: `~/hermes/docs/OUTLINE_2026-11-30_ailab-work-tabs.md`.

## Built (worktree cowork/worktabs → master)
- **`ailab/web/work-tabs.js`** (new, self-contained) — `WorkTabs.touch(id, store)` + `WorkTabs.mount({app,get,post,at,onOpen})`.
  One open-tab list for 🧭 Guided + 🛠 Improve (localStorage `ailab.worktabs`, 8 kept, newest first). Strip shows at 2+ tabs.
  - **W1** tap = switch (same app in place, other app by `?chat=`); × closes the tab only; dot = chat changed since you
    looked or labelled "Waiting on you" (re-reads `index` every 20 s while visible). A just-made chat stays 30 s before
    the index must list it; tabs whose chat is gone (archived / 🔒 Private) drop out.
  - **W2** tabs grouped by project, group pill = project colour + symbol (name hidden under 700 px), coloured left stripe;
    long-press / right-click → 🗂 Move to (big projects · 🎨 Content/other… · ○ None) via `meta`, ✕ Close / Close others.
- **guided.html** — loads `/work-tabs.js?v=1`, `setChat` touches, mounts at the top of `.chatcol`.
- **improve.html** — loads it, `paintChat` touches, mounts at the top of `#chatcard`.
- **server.py** — `/work-tabs.js` route.

## Tests
`tests/test_worktabs.py` (3, node smoke `tests/worktabs_smoke.js`) · `test_improve.py` allowlist +`/work-tabs.js` ·
guided/improve/sidebar/lab suite 180 passed. Inline page scripts compile. Rendered at 412 px dark + light (mock data).
Pre-existing on master: `test_now.py::LabChat::test_page_thumbnails_need_no_blob_urls` fails (not touched here).

## UNVERIFIED / not done
- Lab restart needed for the `/work-tabs.js` route (pages 404 the script until then → no strip, nothing breaks).
- **Argus touch test: 22/22 (run 5, 13:40)** — `tools/worktabs_touch.py` (Scott 12:45: "you test when vm argus is free").
  It waits up to 2 h for the Argus lease (`forge/broker/phone.py`), then: strip shows with 3 real Lab chats, above the chat,
  ≥ 44 px, ≥ 17 px text, no sideways scroll, no late shift → tap switches → strip swipe scrolls/opens nothing → long-press
  🗂 menu fits, tap outside closes (nothing moved) → × closes a tab only → no console errors. Restores Scott's own tabs.
  Result: `~/hermes-data/_tmp/touch-worktabs/result.json` + pictures. × widened 40→44 px (v=2).
- W3 saved tab sets, W4 shared with Iris — later (Iris has its own strip in `iris-research.js`).

```owed
systemctl --user restart iris-receiver
systemctl --user restart ailab
python3 ~/ailab/tools/worktabs_touch.py
for n in wttest3 wttest4 wttest5 wtdone wtsets wtsets2 wtsync wtowed; do python3 ~/hermes/scripts/wt.py drop ailab $n; done
python3 ~/hermes/scripts/wt.py drop hermes worktabs4
```

Continue: `continue AI Lab work tabs from the 2026-11-30 handoff`

## Argus touch test (Scott 12:45 "you test when vm argus is free")
- **Run 1 — 17/22.** Strip sat below the side cards on the phone (`.chatcol` stacks under the aside), long-press + swipe landed
  under the 2-row sticky header, tab text 15.3 px. Fixed `c4dca9f`: strip mounts before `<main>` (right under the header),
  17 px text, `scroll-margin-top`.
- **Run 2 — 21/23.** Strip at 57 px = header height, 17 px, swipe scrolls the strip 241 px and opens nothing, long-press 🗂 menu
  fits (0 small), × closes the tab only, no console errors, no late shift. The 2 ❌ were the test: `#thread` is behind the
  🔒 privacy fold (rect 0) and "tap outside" hit a 0×0 header title. Test fixed (taps a project pill instead).
- Pictures + `result.json`: `~/hermes-data/_tmp/touch-worktabs/` (run 1 kept as `result-run1.json`, `run1.log`).
- **Runs 3 + 4** stopped on a rig flake (uiautomator dump missed Chrome's WebView). The test now retries the dump and falls back
  to the last good page top for every tap (`ea93238`, `15b6420`).
- **Run 5 — 22/22 ✅.** Logs `run1..4.log`, `result-run1/2.json`; final `run.log` + `result.json`.

## 📚 W3 tab sets (Scott "1", 13:42) — `e81dfaf`
- 📚 button at the end of the strip (also alone when only 1 chat is open but sets exist) → 💾 Save these tabs as a set (name
  prompt, same name replaces) · ▶ <set> · N opens it (its tabs become the open tabs, gone chats skipped, first one opens) ·
  🗑 Forget a set. localStorage `ailab.worktabs.sets`, 12 sets, this browser only — W4 moves them to gandalf.
- Argus run 6: **36/36 ✅** (save → × a tab → ▶ reopen → 🗑 forget, 📚 52×44). Scott's own sets are restored after the test.

## 🗂 W4 sync (Scott "1", 14:06 — pick: chip for the other app)
- **hermes `9ef792e`** — `forge/chat/worktabs.py` (`<HERMES_DATA>/chat/worktabs.json`, rev + tabs + sets; app "lab" owns
  lab/labchat/improve tabs, "iris" owns rchat; sets replaced whole; caps 8/6/12) · receiver GET/POST `/iris/chat/worktabs` ·
  Iris `iris-research.js`: pushes its tabs (800 ms debounce), adopts gandalf's, **💻 N in Lab** chip → rows open
  `https://<ts.net>:8850/guided|improve?chat=…`. Tests: forge 5 · node test_iris_worktabs4 9.
- **ailab** — `guided.py` proxies `worktabs`; `work-tabs.js` pulls every 20 s, pushes changes (tabs + sets), **📱 N on phone**
  chip lists Iris's chats (they open in Iris). Rule both sides: nothing is pushed before the first read from gandalf (a
  stale page must not wipe the other device's list); the chat on screen then moves to the front.
- Same-app races: last writer wins (desktop Lab vs phone-Chrome Lab within one 20 s poll).
- **Not live until restarts** (owed). Iris half ships with the next Iris 2 APK (RELEASE_LOCK) — the Lab half works now.
- Touch test after the restarts: `python3 ~/ailab/tools/worktabs_touch.py` (W1–W3 checks; W4 has no phone check yet).


## Phone runs after the restarts (Scott 14:23 / 14:39)
- Run 7 (Scott's) failed "strip shows": the test seeded tabs in localStorage only, W4 adopted gandalf's list. Test now seeds +
  restores gandalf (`bc19a05`), first page-area reading at open (`579a3d7`).
- **Run 8 — 43/43 ✅** incl. W4: × reaches gandalf, 📱 1 on phone chip + list, chip ≥ 44 px.
- **Improve — 16/16 ✅** (`tools/worktabs_improve_touch.py`, `00412f5`): strip under the header, 23 px text, Improve tab opens
  in place, Guided tab goes to /guided.
- Found: the phone's Guided page creates an empty "New chat" on open and, left open, synced it back after the test's restore.
  gandalf's lab half held only test chats (20261130-c825c2dd, -011f3386, both empty) → **emptied** (rev 22) so Scott's own
  browser seeds it on its next Lab load; the phone sent to about:blank. Both tests now restore and leave the page.
- Empty test chats remain in the chat list (as before with every Guided touch test).

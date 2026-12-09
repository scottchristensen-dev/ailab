# HANDOFF 2026-12-09 — AI Lab audit + UI finish-up

Audit: Project doc `claude/AUDIT_2026-12-09_ailab-and-week.md`. Scott picked text size **1** (17 pt phone / 18 px desk) and **drop** `cowork/doorfix`.

## Done (merged to master 9fafd1b + this doc)
- a57fd4f **fix(improve)**: a ✨ Improve box with no `kind` no longer 500s (KeyError from d474f8b). 2 stale page tests now allow the shared `/lab-*` files.
- 1dd8c7c **feat(ui)**:
  - `lab-nav.js` on every page except the Desk: ← goes to the Desk, duplicate ⌂ links removed, ☰ **Lab pages** sheet (Start here · Your work · Make the Lab better · Older screens). One-box pages (/home, /make) get it as 🗺 beside their own ☰.
  - Desk ☰: Guided added. One-box home, Make box and Workbench filed under **Older screens**.
  - `lab-look.css`: `:root` 22.67 px (17 pt) under 761 px, 18 px above; 44 px minimum tap targets; sticky top bar. Builds + Character projects now link it too.
  - Font sizes in px changed to rem so they scale. Nothing is under .88rem (15 pt on a phone) except Guided's 5.5/7 px ASCII thumbnail pictures.
  - Guided header icons fold into ⋯ up to 760 px (was 640).
- Branch `cowork/doorfix` deleted (was 3ed39d5).
- Checks: the touched suites pass (121 tests). Full suite from Cowork: only `test_local_route`, `test_tag_prompt` and `test_rebuild` fail, because they look for a `hermes` folder next to the worktree. That is the known Cowork-only cause. Headless screenshots at 390 / 1280 px: no header overflow, no JS errors.

## Not checked
- Real data: the screenshots ran against an empty API. Pages with long lists may need wrapping fixes at 22.67 px.
- /make bottom chip row runs past 390 px (it may be meant to scroll sideways).
- Desktop text is now 18 px, so Craft and Improve went from 23 px to 18 px on a desk. That follows pick 1.

## Worktree cleanup (Scott runs by hand — not in the owed block)
- 48 merged cowork worktrees + 4 merged night ones: `python3 ~/hermes/scripts/wt.py drop ailab <name> --kind cowork --branch`, one per name from `git -C ~/ailab worktree list`.
- 4 unmerged 2026-11-29 Day Shift branches (pond/woodland friends) still exist. Scott said drop stale branches; he deletes them himself after a look.

## Argus touch test — run 2026-12-09 (Pixel 5 AVD, 393×722 CSS px, real taps)
Every Lab page (/desk /guided /charproj /builds /craft /projects /improve /loop /live /make /home /workbench):
- Text size 22.67 px; no sideways scroll; top bar stays put on all 12 pages. No text under 15 pt except badges at 19.95 px (= the .88rem floor).
- Tap targets under 44 px: none, except /home #kind (an empty status chip) and /projects picture links (the 96 px picture is what you tap).
- ☰ Lab pages (after the restart): opens with real taps, current page outlined, rows 80–106 px, ✕ closes it, a row goes to that page, ← lands on /desk. /make shows 🖥 ☰ 🗺 ◐.
- Guided ⋯ More holds Consolidate, Projects, Hermes live, Show & change and Memory; Send stays on screen (bottom 708 of 722).
- ✨ Improve with no kind returns 200 and a rewrite (it used to crash).
- /charproj: project opens; ③ step and ▶ Next "Go to ② Story" both work; Exports cards show; no JS errors.
- Desk: 🎨 Make mode shows the maker starters; 👗 Dress a character shows the wardrobe rows; the Desk ☰ has Guided at the top and Older screens at the bottom.

Fixed from this run (merged): /make 🎤 + Send were pushed off screen (x 456/495 > 393) · /charproj "✅ ① Set up" cut off · Desk wardrobe note squeezed into a one-word column · stale ?v= numbers meant phones kept the old desk.js.

Still owed (Scott's tap, costs money): 🧬 LoRA picture set → Approve → Train on Cynthia.
Argus note: the phone showed "System UI isn't responding" once and Chrome closed. Tapping Wait, then openweb again, got it back.

## Real-data pass — 2026-12-09 (Argus, real projects and chats)
Fixed + merged:
- /projects Hermes page: panes were 451 px wide on a 393 px phone. Now no sideways overflow; sub-projects stack instead of a sideways strip; tier chips wrap (🕳 Underground was off screen); finish-line ＋ stays on screen.
- /projects: work threads show 10 at a time ("Show 10 more · N left"), all of them while searching. The Hermes page went from 12,336 px to 5,967 px.
- Guided with a real chat: the pinned top took 182 px and the footer 256 px, so the chat got 284 of 722 px. On a phone the build rail now scrolls away and the status line keeps to one line: the chat gets 443 px.
- Desk: starters wrap on a phone (1½ of 7 showed before; they only show until the first message).
- lab-look: cards wrap long words and paths; fields in a row shrink instead of pushing their button off screen.
- lab-nav: on Guided the chats list already uses ☰ at top left, so Lab pages shows as 🗺 there.
Left as designed: the Guided work-tab strip and footer suggestion chips still scroll sideways. Chat titles in the sidebar end in "…".

## Owed on gandalf
```owed
systemctl --user restart ailab
```

## Worktree cleanup script (generated 2026-12-09, Claude/Cowork)
`docs/CLEANUP_2026-12-09_worktrees.sh` drops the 52 confirmed-merged worktrees (48 cowork + 4 night/day),
verified fresh via `merge-base --is-ancestor <branch> master` per worktree (not just trusting the earlier count).
Leaves the 4 unmerged 2026-11-29 Day Shift branches (pond/woodland) alone, as before.
**Run on gandalf directly** — `wt.py drop` and a plain `git worktree remove` both refuse/misbehave from Cowork's
path view. Could not be executed from this session for that reason.
Two naming irregularities found and handled directly (not via wt.py, whose name→path formula doesn't match them):
`gandalf--ailab-switchboard-m2/m3/m4` (double-prefixed, likely a `relink` artifact) and the 4 night ones
(`hermes-forge/night/worktrees/<name>`, no `ailab-` prefix — pre-date wt.py, owned by Night/Day Shift's own system).
A naive loop using `wt.py drop ailab <name> --kind cowork` for every name, as the prior handoff sketched, would have
silently no-op'd on those 3 switchboard ones (drop() treats a path-mismatch as "already gone").

## Worktree cleanup — DONE 2026-12-09 (Scott ran on gandalf)
- **ailab:** 52/52 merged worktrees gone (4 night ones needed `--force`: dangling branch + untracked night_out). 4 left = the unmerged 11-29 pond/woodland Day Shift branches (Scott's call).
- **hermes:** first script failed all 65 ("modified or untracked files"). `hermes/docs/CLEANUP_2026-12-09_force.sh` salvaged then force-removed: **65 removed · 0 failed**. Leftovers (2.8 MB) in `~/hermes-data/worktree-salvage/<name>/` — spot-checked ones were junk (files identical to master, an emptied `forge/running/__init__.py`, a temp html). Delete the folder when happy.
- hermes now 32 worktrees: 17 unmerged Night pitches · 7 old Night handoff runs (11-15…11-26, not in either script) · 8 cowork (live sessions + newer work: games-g9b, paid-saveall, portfolio-1209/b, studio-casenav, weekclose2).

## Rest of the real-data pass — 2026-12-09 (Argus)
- /builds, /craft, /loop, /live: no sideways overflow, smallest text 21.5 px. /craft was 22,069 px tall.
- **7282dee /craft shows 10 at a time** (Waiting, Live, Retired; "Show 10 more · N left"; counts survive a repaint). Desktop check: Live 10 of 23 → 20 → all; desk height 8,384 → 5,625 px. craft tests 28 pass.
- **Owed: Argus touch test of /craft and a first look at /improve.** The phone was taken by another session (`touch:arcade_buttons`, then DevTools timeouts; Iris app in front). /improve lost the page 3×, most likely that, not /improve (desk: 372 nodes, no images).
- **Argus done (06:45):** /craft 22,069 → 13,346 px; "Show 10 more" 340×53, a real tap shows 20 → "Show 3 more · 3 left", no sideways scroll. /improve loads fine (the earlier losses were the other session): no overflow, smallest text 19.95 px (badge floor), only sub-44 px items are hidden file/radio inputs.
- **Open question for Scott:** on a phone /improve opens on the 🎯 focus card (877 px), so the chat and its ▶ Send start at y 1021 / 1143 and stick only after you scroll down. Fix = chat first on phones, or fold the focus card.
- **5b107a5 /improve chat-first on phones (Scott pick 1):** under 640 px the chat card comes first; with no focus saved, the picker folds into "🎯 Aim this chat at a project (optional)". Argus: chat y 131, ▶ Send pinned at 722/722, page 2,457 → 1,668 px; real tap on 🎯 opens the 877 px picker at the top, no sideways scroll. Desktop unchanged. test_improve 15 pass.

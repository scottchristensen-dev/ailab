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

## Argus touch test (one sitting, TOUCH_TEST_STANDARD)
1. /charproj, /builds, /craft, /guided, /projects: ← lands on the Desk; ☰ opens Lab pages; the current page is outlined in gold.
2. /guided at phone width: ⋯ More holds the worded icons; the chat box and Send are still on screen.
3. Desk ☰: Guided at the top of Lab pages; Older screens group at the bottom.
4. ✨ Improve from the Guided and Improve screens returns a rewrite (no error).
5. From this week, still never touch-tested: Desk ✨ Improve sheet + draft strip, /charproj ① ② ③ + ▶ Next + Exports cards, 🎨 Make button, wardrobe rows at 393 px, 🧬 LoRA picture set → Approve → Train.

## Owed on gandalf
```owed
systemctl --user restart ailab
```

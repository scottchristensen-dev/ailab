# HANDOFF 2026-12-01 — Lab upgrade U0 baseline + U1 mockup

Scott picked option 1 (U0 + U1 mockup first) from the 2026-12-01 AI Lab audit. No Lab code changed.

## Audit (read-only, 04:50–05:00)
- 77 modules, ~52k lines with tests, 105 test files, 749 commits since 11-20. Stdlib server, ~182 API routes, 127.0.0.1 + same-origin check.
- Ranked weak spots: 1) too many front doors (Workbench, Make, Guided, Improve, Loop, Craft, Live, Projects + Iris Make + One box)
  2) `web/index.html` 471 KB in one file 3) hand-rolled builder (150-line write chunks, undo in memory, no native tool-calling seen — grep only)
  4) Guided engine in `~/hermes/forge/chat` (51 modules), pages in `~/ailab`, `term-mode.js` copied 5) tests need `~/hermes` beside the repo
  6) 6 GB card below current local video models 7) 94 catch-all excepts, stale worktrees, Argus touch test from 11-28 still open.

## U0 baseline — tests (Cowork VM copy of master e9af74d, `~/hermes` linked beside it)
- **1200 pass, 13 fail.** 9 of the 13 = `OSError: No space left on device` in the Cowork VM tmp (test_long_clips 3, test_long_reply 6) — VM only.
- **4 real asserts to look at:** `test_now::LabChat::test_page_thumbnails_need_no_blob_urls`, `test_rebuild::Pure::test_private_blocks_level3`,
  `test_rebuild::Motion::test_host_picks_standard_first`, `test_simplify::test_less_on_screen` (likely drift from the Smooth Build page edits). UNVERIFIED on gandalf.
- Without `~/hermes` beside the repo: 55 fail (test_local_route 22, test_tag_prompt 21 need Hermes `prompt_dialect.py`; `HERMES_ROOT` overrides).

## U0 — worktrees
- 47 records: master + 41 cowork + 5 day. 42 branches are merged; 4 `day/2026-11-29/chat-*friends*` branches are NOT merged (left alone).
- `docs/owed_2026-12-01_drop-worktrees.sh` drops 40 merged cowork worktrees (not smooth-build) and removes the stray root file `ystemctl --user status…`.

## U1 — mockup (waiting on Scott)
Design canvas "AI Lab — One Front Door (phone mockup)", 3 phone screens: 1 Front door · 2 After you send · 3 Menu.
Idea: one box + 6 kind chips + latest results + one gold "needs you" line; every other page behind ☰ in three groups.

## Outline left
U1 one front door → U2 split index.html → U3 builder engine (git checkpoints, spec/plan/tasks file, second-model review, native tools)
→ U4 game lane (Godot MCP) → U5 media lane (storyboard-first, recipes as forms, rented GPU) → U6 weekly proof prompts.

## Scott, on gandalf
```owed
bash ~/ailab/docs/owed_2026-12-01_drop-worktrees.sh
cd ~/ailab && python3 -m pytest -q 2>&1 | tail -6
python3 ~/hermes/scripts/wt.py drop ailab labup
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

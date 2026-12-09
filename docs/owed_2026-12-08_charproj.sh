#!/usr/bin/env bash
# 2026-12-08 — AI Lab bookkeeping after character projects M1–M5 + the 3-step /charproj page. Run on gandalf.
# 1) Character model lists (owed since 12-07 builds-library handoff). Safe to repeat.
cd ~/ailab && python3 -c 'from ailab import character_models as C; print(C.ensure())'
# 2) Drop cowork worktrees whose branches are merged. drop refuses one with uncommitted changes (prints "kept").
#    Left alone: Day Shift chat-* worktrees (pond/woodland branches are NOT merged) and gandalf--* ones.
for n in bd-steer bd-v2 body-views-merged bpchoice buddytiles buildlib buildlib2 cardmatte cast-women charsteps \
  clips-touch clips-touch2 cliptimes content-park cs-p3-line cs-p3-m4 cs-p3-m5 cs-p3-tap cs-p3b desk-ui deskobj imgbox \
  lightbox lines m1merge mattenote nobodyelse nudefirst picrank-touch pin-undo safebrief smooth-build speaker \
  stepup-path switchboard-m7 switchboard-m7b touch-atexit touch-flaky touch-ladder touch-release2 vidbox voicepick \
  voicerank wbsplit; do
  python3 ~/hermes/scripts/wt.py drop ailab "$n" --branch || echo "kept: $n"
done
python3 ~/hermes/scripts/wt.py list ailab | tail -8

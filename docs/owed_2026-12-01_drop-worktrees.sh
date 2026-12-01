#!/usr/bin/env bash
# U0 (2026-12-01): drop the 40 cowork worktrees whose branches are already merged into master. Run on gandalf.
# smooth-build is left out on purpose (in use today). drop refuses a worktree with uncommitted changes.
for n in ask asksmart b3m1 buildprompt-goals claudechip creators declib fix4 guided-contrast guided-read modelscout \
  onebox-b1 p1b p1content p22 p2survey p2wall p5loop p6bots p6touch p7fix p7m2 p7m3 p7m4 p7m5 p7touch privacy-fold pv \
  rfresh session-lock smart-all smart-guided smart3 survey svtouch termv15 touch-hint touch-note touch-slot whereami; do
  python3 ~/hermes/scripts/wt.py drop ailab "$n" --branch || echo "kept: $n"
done
rm -f -- "$HOME/ailab/ystemctl --user status atlas-snapshot.service --no-pager"
python3 ~/hermes/scripts/wt.py list ailab | tail -8

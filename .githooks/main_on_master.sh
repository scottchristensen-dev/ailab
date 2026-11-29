#!/usr/bin/env bash
# main_on_master.sh — the MAIN folder of a shared repo stays on master (2026-11-28, Scott: option 1).
# Called by post-checkout ("switch") and pre-commit ("commit"). Linked worktrees are free to use any branch:
# that is where session work happens (python3 ~/hermes/scripts/wt.py open <repo> <name>).
# Git 2.34 has no pre-checkout hook and reference-transaction does not see a switch to an existing branch
# (tested 2026-11-28), so a switch is undone right after it happens, and a commit is refused outright.
# Escape (Scott only, deliberate): HERMES_ALLOW_MAIN_BRANCH=1 git …
set -uo pipefail
MODE="${1:-commit}"
[ "${HERMES_ALLOW_MAIN_BRANCH:-0}" = "1" ] && exit 0
GD="$(git rev-parse --absolute-git-dir 2>/dev/null)" || exit 0
CD="$(cd "$(git rev-parse --git-common-dir 2>/dev/null)" 2>/dev/null && pwd -P)" || exit 0
[ "$(cd "$GD" && pwd -P)" = "$CD" ] || exit 0                  # a linked worktree: not our business
for busy in rebase-merge rebase-apply BISECT_LOG MERGE_HEAD CHERRY_PICK_HEAD; do
  [ -e "$GD/$busy" ] && exit 0                                  # never interfere mid-rebase/bisect/merge
done
NOW="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || echo '(detached)')"
[ "$NOW" = "master" ] && exit 0
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
LOG="$ROOT/logs/git_guard.log"
{ printf '%s main-on-master %s: on %s in %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$MODE" "$NOW" "$ROOT" >> "$LOG"; } 2>/dev/null || true
REPO="$(basename "$ROOT")"
if [ "$MODE" = "switch" ]; then
  if HERMES_ALLOW_MAIN_BRANCH=1 git checkout -q master 2>/dev/null; then
    cat >&2 <<MSG

  ┌───────────────────────────────────────────────────────────────────┐
  │  $ROOT stays on master — switched back from '$NOW'
  └───────────────────────────────────────────────────────────────────┘
  This folder is shared by every session. Work on your own branch in your
  own worktree instead (the branch '$NOW' still exists):

      python3 ~/hermes/scripts/wt.py open $REPO <short-name>     # prints its folder; work + commit there
      python3 ~/hermes/scripts/wt.py merge $REPO <short-name> --test "<tests>"   # one merge lane into master
MSG
  else
    printf '\n  ⚠️  %s is on %s and could not switch back to master (local changes in the way).\n  Commits here are refused until it is back on master.\n' "$ROOT" "$NOW" >&2
  fi
  exit 0
fi
cat >&2 <<MSG
pre-commit: refused — $ROOT is on '$NOW'. This shared folder only commits on master.
  Work in your own worktree:  python3 ~/hermes/scripts/wt.py open $REPO <short-name>
  (Scott, deliberately: HERMES_ALLOW_MAIN_BRANCH=1 git commit …)
MSG
exit 1

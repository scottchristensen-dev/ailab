"""Repo-wide pytest guard (2026-11-29).

2026-11-29 05:41 UTC a Cowork session ran the chat build tests with GIT_DIR / GIT_WORK_TREE exported (to reach a Night
worktree whose .git link only works on gandalf). The fixtures' `git init` + `git config user.email t@t` then wrote into
~/hermes/.git/config (same guard as ~/hermes/conftest.py) — core.worktree = a /sessions/... path and user t <t@t> — and every git command in ~/hermes broke
(merge c559babb is authored "t"). Tests make their own throwaway repos; they must never inherit a pointer to a real one.
"""
import os
import sys

_GIT_POINTERS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
                 "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_CEILING_DIRECTORIES")

_dropped = [k for k in _GIT_POINTERS if os.environ.pop(k, None) is not None]
if _dropped:
    print(f"conftest: dropped {', '.join(_dropped)} for the test run — tests must not touch a real repo", file=sys.stderr)

# 2026-12-02: runs feed Hermes' model ladder (ailab/stepup.py → ~/hermes-data/modelscout/own.json, climbs.jsonl).
# Tests must never write Scott's real model record — stepup is off unless a test turns it on itself.
os.environ["AILAB_NO_LADDER"] = "1"

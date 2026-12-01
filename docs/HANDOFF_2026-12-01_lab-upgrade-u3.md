# HANDOFF 2026-12-01 — Lab upgrade U3: builder engine (built + merged, live check owed)

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u2.md`. Scott approved the U3 outline ("proceed as recommended").

## Built (all merged to master)
- **U3.1 ⏪ save points** (`d721af1`): `ailab/checkpoint.py` — every agent write/edit = a commit in a hidden git kept OUTSIDE the
  project (`<AILAB_HOME>/projects/<id>/savepoints.git`, work tree = the project folder; repos/, .git, node_modules left out;
  > 300 MB → off). One point before each run (`run.save_start`), one after each change (`step.save`).
  `GET /api/agent/saves?project=` · `POST /api/agent/goback {project, sha}` (refused while a build runs; the state now is saved
  first, so going back is undoable). Workbench: **⏪ Back to here** on each change card, **⏪ Before this run** beside ↩ Undo all —
  tap twice (first tap arms + says what happens, 5 s), no pop-up. Note: ↩ Undo was already saved to disk; save points add whole-
  project, new-file and multi-file going back.
- **U3.2 📄 plan file** (`a5afc78`): the plan gate + done/doing/left modules already existed — not rebuilt. Added `<run>.plan.md`
  beside the run log (goal, modules ✅🔨⏳, changes, state/proof, second-look gaps), rewritten each step; the reviewer reads it.
- **U3.3 🔍 second look** (`a5afc78`): `ailab/codecheck.py` — when a build is ✅ done and changed files, local `qwen3.5:9b`
  ($0, cfg `review_model`) reads plan + diff since `save_start` → `run.review` {checking | clear | gaps | skipped | fixing |
  accepted}. Gaps → **⭐ Fix these** (`/api/agent/lookfix`: gaps become the next message + 12 steps, same chat; looks again when
  done) / **✓ Accept anyway** (`/api/agent/lookok`). Down / unreadable / no change → skipped, never holds a build. Page polls
  while checking. Suite turns it off (`tests/conftest.py`, scripted fakes share one reply list).
- **U3.4 🛠 native tools pilot** — hermes `7448794`: `llm_call` takes an optional `tool` {name, description, input_schema}, forces
  it (anthropic tool_choice / openai function), returns the tool input as `text` + `tool_used`. ailab `b61c55b`: `lab.chat(tool=)`
  → Hermes or the Lab's own providers. The builder sends `ACT_TOOL` for **claude** only (`cfg native_tools` to widen). A
  `bad_args`/`provider_error` from Hermes or an HTTP 400/422 → `native_off` for that run, plain JSON from then on.
  `GET /api/agent/toolprobe?provider=&model=` → {works, tool_used, action, usd, ms} — test a provider before adding it.
- Tests: test_checkpoint (7), test_codecheck (6), test_native_tools (6), hermes test_mcp_server (+3). Full ailab suite 1247 pass;
  1 fail = test_compare secret scan in a Cowork worktree (environment). Hermes: 4 fails also fail on master (voice, motion, research_chat cap).

## UNVERIFIED (nothing run live yet)
- A real build with save points, ⏪ buttons, the plan file and a second look on gandalf; qwen3.5:9b's reply shape.
- Tool calls through Hermes for real Claude / OpenRouter / others (toolprobe). Touch test of ⏪ / ⭐ / ✓ on the Argus phone.

## Scott, on gandalf
```owed
bash ~/hermes/scripts/safe_restart.sh ailab hermes-mcp
python3 ~/hermes/scripts/wt.py drop ailab u3
python3 ~/hermes/scripts/wt.py drop ailab u3b
python3 ~/hermes/scripts/wt.py drop ailab u3c
python3 ~/hermes/scripts/wt.py drop ailab u3hand
python3 ~/hermes/scripts/wt.py drop hermes llmtool
python3 ~/hermes/scripts/wt.py drop hermes touchvv
```

## Left
U3.5 live check (toolprobe sweep, one small real build in Scratch, Argus taps) → U4 game lane → U5 media lane → U6 proof prompts.

```craft
kind: build
when: a background thread calls the model while a test uses a scripted fake model with one shared reply list
do: switch the background call off for the suite (env flag in tests/conftest.py) and on only in its own tests
why: 2026-12-01 U3.3 — the second-look thread took the builder's next scripted reply; 1 in 4 runs of test_seenprice failed
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

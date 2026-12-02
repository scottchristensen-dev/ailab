# HANDOFF 2026-12-01 — Lab upgrade U3: builder engine (done, seen live)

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

## U3.5 live check (16:10–16:40, after Scott's restart)
- **Tool probe** (`/api/agent/toolprobe`, ~$0.0001 each): openrouter deepseek-v4.1-flash ✅ · minimax-m3.1-flash ✅ · glm-5.3 ✅.
  **claude-sonnet-5-5 / opus-5-5 ❌ 400: "tool_choice: type tool and any are not supported for this model"** — 5.5 models refuse a
  forced tool. Fixed both paths to `tool_choice: auto` + "Answer by calling the act tool once." (hermes `9ce11b0`, ailab `7dedb2f`).
  Until `hermes-mcp` restarts, Claude builds hit the 400 once and fall back to plain JSON (native_off) — nothing breaks.
- **Real build** in Scratch, deepseek-v4.1-flash, $0.004, 9 steps: ✅ done · save point before the run + one after each change
  (steps 3, 6) · plan file written · **🔍 second look: clear, qwen3.5:9b, ~20 s**.
- **⏪ go back live**: to "before this run" → footer gone, notes.md back to its earlier text (it existed before the run) → undo →
  both back. Desktop: buttons + "🔍 Second look: no gaps found (qwen3.5:9b)" render; tap-twice arms and disarms after 5 s.
- **Argus phone**: the buttons sit under 👀 Stage (44 / 50 px). Two real taps → project went back. Finding: no confirmation (the
  repaint wiped the card note) → now a toast (`a90e0db`), seen on the phone: "⏪ Back to before this run. The way it was is saved…".
  Rig note: the touch helper takes ~4 s per tap (screen dump), longer than the 5 s arm window — send the 2nd tap straight to the same spot.
- Scratch restored to its state after the test build.

## After the hermes-mcp restart (16:45)
- Toolprobe: claude-sonnet-5-5 ✅ · claude-opus-5-5 ✅ (auto choice, ~$0.0025, ~1.1 s).
- Real Claude build (sonnet-5-5, Scratch footer text): ✅ done, 4 steps, $0.09, ⏪ on the edit, second look clear; 2 of 4 replies
  came as tool calls (auto lets Claude answer in text too — parse_action reads both).
- Scott "1+2": native tools now per model (`db4b564`): `NATIVE_TOOLS` = claude + openrouter/deepseek/deepseek-v4.1-flash,
  openrouter/minimax/minimax-m3.1-flash, openrouter/z-ai/glm-5.3. Add a model only after toolprobe says works:true. **Needs the Lab restart.**

- 16:55 after the Lab restart: deepseek-v4.1-flash build (Scratch footer back to "Made in the Lab") ✅ done, 5 steps,
  **5 of 5 replies as tool calls**, ⏪ on the edit, second look clear, $0.0037.

## UNVERIFIED
- ⭐ Fix these / ✓ Accept anyway on a real gap (no real build produced one; unit-tested).

## Scott, on gandalf
```owed
python3 ~/hermes/scripts/wt.py drop ailab u3
python3 ~/hermes/scripts/wt.py drop ailab u3b
python3 ~/hermes/scripts/wt.py drop ailab u3c
python3 ~/hermes/scripts/wt.py drop ailab u3hand
python3 ~/hermes/scripts/wt.py drop hermes llmtool
python3 ~/hermes/scripts/wt.py drop hermes touchvv
python3 ~/hermes/scripts/wt.py drop hermes llmtool2
python3 ~/hermes/scripts/wt.py drop ailab u3d
python3 ~/hermes/scripts/wt.py drop ailab u3e
python3 ~/hermes/scripts/wt.py drop ailab u3live
python3 ~/hermes/scripts/wt.py drop ailab native3
python3 ~/hermes/scripts/wt.py drop ailab u3fin
python3 ~/hermes/scripts/wt.py drop ailab u3ok
```

## Left
U4 game lane → U5 media lane → U6 proof prompts.

```craft
kind: build
when: giving a Claude 5.5 model a tool it must use
do: tool_choice {"type": "auto"} + say "answer by calling the X tool" in the system prompt; never "tool"/"any"
why: 2026-12-01 U3.5 toolprobe — sonnet-5-5 and opus-5-5 returned 400 "tool_choice: type tool and any are not supported for this model"; OpenRouter models took the forced form
```

```craft
kind: build
when: a background thread calls the model while a test uses a scripted fake model with one shared reply list
do: switch the background call off for the suite (env flag in tests/conftest.py) and on only in its own tests
why: 2026-12-01 U3.3 — the second-look thread took the builder's next scripted reply; 1 in 4 runs of test_seenprice failed
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

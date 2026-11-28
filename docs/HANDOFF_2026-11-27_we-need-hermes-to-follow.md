# Handoff 2026-11-27 — we need hermes to follow through (🔁 Follow-through)

**Ask (🛠 Improve):** "We need hermes to follow through and iris to be able to push that". Screenshot 03:13: 🧪 research on
a youtu.be link was showing "Research looks stuck" at step 2/4 (claims), source 1 of 15, 0 claims.
Scott picked menu **3**: the wider version, so Iris can push any stalled Hermes job, not only research.

## Root cause (~85%)
R&D research runs as a daemon thread **inside the Iris receiver**. The receiver restarted around 02:57 and the thread
died. topic.json still said `running` (`t-your-sources-2026-11-27-02-38--ad684d`, no pid). `paused_on_restart()` only
runs in the hermes-local dashboard, and Iris had no tool to check or push jobs. Nothing came back for it.

## What changed — hermes repo, commit `b7d533e5`
- `forge/rnd/engine.py`: `work()` records `pid`. `stalled(t)` = `running` and (owner pid dead after 60 s, or no pid and
  10 quiet min). `resume(tid)` refuses while `waiting` (budget) or `done`. `paused_on_restart()` now leaves alone a topic
  that another live process owns (before, a dashboard restart could mark live Iris research paused).
- `forge/running/__init__.py`: a 🧪 R&D adapter in ⏳ Running (paused = stalled, stuck = failed) and `resume(key)`.
  R&D continues from its last stage. Harvest restarts its worker (`ensure_worker`). A Night run is re-queued as a clean
  order (manual only; Night parks dead runs by design).
- `forge/running/follow.py` (new): `tick()` every 2 min from an Iris receiver thread (first pass 30 s after start).
  R&D and Harvest resume on their own up to **3 tries, 5 min apart**, then send **one** Telegram line. Other stalled kinds
  get one line ("tell Iris 'push it'" / "open its studio") and are never resumed automatically.
  State lives in `~/hermes-data/running/follow.json`.
- Iris tool **`hermes_jobs`** (`list` / `push`, by key or title words; "push it" with one stalled job picks that job).
  A push resets the auto-tries. Research chats get a 🔁 notice when Hermes or Iris resumes their research.
- `companion-app/server/iris_receiver.py`: `_start_follow_through()` before serve. `IRIS_NO_FOLLOW=1` turns it off.

## Proven
- `forge/running/tests/test_follow.py`: 16/16. Run alongside the rnd + research_chat suites: 166 passed.
- 6 pre-existing failures in `forge/running/tests`, not touched by this change: `test_hostbuild` ×4 (no `hermes_local`
  on the path); `test_arcade…` uses a fixed 2026-10-20 date that is now past the 24 h window; `test_summary…` counts
  5 done where 1 is expected. That last one is unconfirmed: my sandbox wouldn't run it without the R&D adapter (~80% it's
  the same date/fixture drift).
- **Not proven live.** The receiver has not been restarted, and the sandbox blocked a live read of the Running list.

## Left
1. **🔄 restart the Iris receiver** (`systemctl --user restart iris-receiver`). Within about 30 s the stuck economy
   research should resume and its chat should show "🔁 Hermes picked this research back up". That is the live proof.
2. Ask Iris in a chat "what's running?" → it should call `hermes_jobs list`.
3. Not covered: GPU-queue `lost`, jobhost studio jobs, and AppStudio in-memory builds have no resume. Iris says
   "open its studio" for those.
4. The R&D extraction uses local Ollama. Follow-through can resume it while the Lab is making local pictures (this
   already happened with ▶ Resume). A shared one-heavy-job gate would fix it (next module).

```night
project: hermes
module: follow-through M2 — one-heavy-local-job gate for auto-resumed R&D
prompt_file: ~/ailab/docs/HANDOFF_2026-11-27_we-need-hermes-to-follow.md
acceptance:
  - follow.tick() skips resuming an rnd: job while a local picture/video job holds the GPU (check the existing gandalf card lock / gpu_queue running row); it retries next tick, and the skip does not count as a try
  - test in forge/running/tests/test_follow.py plants a running GPU row and proves no resume, then resume once it clears
  - python3 -m pytest -q forge/running/tests/test_follow.py passes
```

```craft
kind: build
when: a background job runs as a thread inside a long-lived server (Iris receiver, dashboard)
do: record the owner pid on the job record and judge "stalled" by a dead owner pid, not only by a quiet timer; and have the owning process resume its own orphans on start
why: 2026-11-27 research died with an Iris restart and sat "looks stuck" for 34 min. The record said running, the only restart hook ran in a different process (dashboard), and that hook would also have paused live Iris work. A pid makes the check exact and stops a wrong pause.
```

continue: continue we-need-hermes-to-follow from the 2026-11-27 handoff

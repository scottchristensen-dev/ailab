# HANDOFF 2026-12-01 — Lab upgrade U6: weekly proof (built + merged; first live run waits on an ailab restart)

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u5.md`. Scott: "I approve as recommended" — Sunday 3 am · $0.50/week, local
first · 🆓 clip only (no 🏠 AI clip).

## U5 Argus touch test (before U6) — passed with one fix
- Phone 393 px: 🎞 One clip form fits (no sideways scroll, controls 44 px); recipe chip tap filled all 3 picks; ▶ Make the clip →
  first-frame card → tapped 🖼 Keep the picture only → run ended, no clip.
- **Fix** (ailab `479ff68`): the card covered the screen and hid the picture it asked about — pictures now ride on the card
  (first frame 220 px, storyboard shots 120 px strip, tap = full size); recipe ✕ 44 px. Seen after restart: UNVERIFIED.

## Built (merged to master)
- **ailab `377f0b7`** — `ailab/proof.py`: six proofs, one per lane, run one after another in a fresh project
  `proof-<YYYY-wNN>` (🧪 Weekly proof …):
  🌐 tiny tap game → done + 🤖 green · 🎮 starter → blue player → godot_check + godot_run ok, robot not red ·
  🖼 lighthouse → 👁 ≥ 80 % · 🎞 🆓 pan-and-zoom of it → .mp4 · 📖 ⚡ Short stills only → ≥ 5/6 pictures · 📝 basil how-to → a doc.
  Pass rules read the finished run (robot, checks, files), never the model's words. Model: openrouter deepseek-v4.1-flash
  (cfg `proof`: on/day/hour/cap_usd/provider/model). $0.50/week shared cap — over it, the rest are ⏭ skipped.
- Schedule: `proof.Weekly` thread in the Lab (every 10 min; runs once in the SUN 3–5 am window; waits while one of Scott's runs is live).
- Results: `~/hermes-data/ailab/_proof/history.jsonl` + `latest.json` (this week vs last, last 8 weeks, regressions).
- ⚙️ Settings → **🧪 Weekly proof**: per lane ✅/❌/⏭ for 8 weeks, this week's why · secs · $, ✋ broke-since-last-week line, ▶ Run now.
  `GET /api/proof` · `POST /api/proof/run {only?}`.
- Regression (passed last week, fails now) → 📱 one ping (notify, hermes-night topic) + a proposed 📓 Craft Book note +
  **hermes `05b79f177`**: decide collector `ailab_proof` → a ✋ card in Hermes until that proof passes again.
- Tests: ailab test_proof (4); hermes test_chat_decide +1.

## Not built
- U6.4 (Model Scout runs the proof set before a new model becomes default) — needs Model Scout's apply hook; next session.
- Horai card for the schedule: the Lab thread does it (Horai is still shadow-only, it would not run anything).

## Scott, on gandalf (one line, phone-safe)
```owed
systemctl --user restart ailab hermes-dashboard; for w in "ailab u64fix" "ailab u64fix2" "ailab u64h2" "ailab u6done" "ailab u64" "ailab u64hand" "hermes scoutproof" "ailab u6fix" "ailab u6fix2" "ailab u6fix3" "ailab u6live" "ailab u5touch" "ailab u6" "ailab u6hand" "hermes proofcards" "ailab u5fix" "ailab u5live" "hermes signup" "hermes narrate"; do python3 ~/hermes/scripts/wt.py drop $w; done
```

## U6.5 live (19:15–19:40) — 6 of 6 pass
- First ▶ Run now (Settings button, real click): 🌐 web ✅ robot green 98 s $0.021 · 🖼 picture ✅ 👁 100 % 55 s · 🎞 clip ✅ 2 s $0 ·
  📖 story ✅ 6/6 stills 314 s $0.0015 · 📝 doc ✅ 4 s · 🎮 Godot ❌ capped at 24 steps before any check. Week total $0.037.
- Fixes: ailab `66d119a` (Godot proof = exact steps + 30 steps; a failure keeps its last 6 steps → "what happened" on the
  scorecard; ↻ re-runs one proof) · `49d851e` (every run gets a clean project `proof-<week>-<day>-<hhmm>` — the re-run had
  inherited the first run's half-edited game/main.gd with a parse error) · `79d1920` (☁️ rented box sat as its own grid column
  and squeezed the Video paths row to one letter wide; doubled "No rental key yet" text).
- ↻ Godot after the restart: ✅ godot check + run ok, 66 s, $0.0046 (project proof-2026-w49-tue-1937).
- A hand-started Lab run on the broken file fixed the missing `start_btn` itself, then godot_check + godot_run ok — the lane works on messy files too.

## U6.4 Model Scout hook (Scott "1", 19:42) — built + merged, live check after restarts
- ailab `9c7a2e6`: `POST /api/proof/check {provider, model, only}` runs the chosen proof jobs with a CANDIDATE model in a
  clean `proof-<week>-model-<stamp>` project and answers {passed, rows}. Rows go to `_proof/model_checks.jsonl` — never the
  weekly scorecard, no ping. Waits up to 30 min for a running weekly proof first.
- hermes `a967f7ac0`: Model Scout `apply()` — after the 20-token smoke test, an **AI Lab** chat slot must pass the Lab's
  proof jobs with the new model before it is written: builders (coding / agent / build / terminal) → 🌐 web + 🎮 Godot,
  🔓 writers → 📝 doc, others → 🌐 web. Fail or Lab down → the row is ❌ failed with the reason; nothing changes.
  Settings key `lab_proof` (default on). Hermes config slots and picture/video slots are not gated (they aren't Lab builders).
- Tests: ailab test_proof +1 (8) · hermes test_modelscout +1 (18).

- **Live 19:46:** `/api/proof/check` deepseek-v4.1-flash, web → endpoint ✅, rows in model_checks.jsonl, weekly history untouched
  (8 rows) — but the web proof was ❌ robot red: the coder `fetch("content/game.md")` and the locked-down preview (origin null)
  blocks fetch → console error → red. Real lane bug the check caught (the 19:15 web proof passed only because that coder didn't fetch).
  Fix ailab `2096d75`: builder SYSTEM + 🎭 CODER_RULES say fetch() of project files is blocked — copy content/ text into the
  page word for word; a failed web proof's why now carries the robot's own words. NOT done: opening /preview to cross-origin
  fetch (ACAO) — it would let any website read project files from localhost. Needs ailab restart, then re-run the check.

- **Live 19:54:** fetch gone (fix worked) but the web proof capped at 24 steps: the 🎭 art split made two 3 MB sprites and the
  coder spent its steps keying them. Fix ailab `27d46a8`: builder proofs (web, Godot) skip the art split, plain shapes, 30 steps.
- **Live 20:03 — ✅ passed:** `/api/proof/check` deepseek-v4.1-flash, web + Godot → 🌐 robot green 225 s $0.042 · 🎮 godot
  check + run ok 53 s $0.003 (project proof-2026-w49-model-tue-2003). **Lab upgrade U0–U6 complete.**

## Left
- Argus look at the 🧪 box · first scheduled run Sunday 2026-12-06 3 am (check the scorecard Monday).
- Open: TensorDock sign-up → rent client · Argus look at the 🧪 box · Monday 2026-12-07: read the first scheduled scorecard.
- Old proof projects pile up (proof-<week>-…): a tidy step after a few weeks (move to _to_delete, never rm).

```craft
kind: any
when: deciding whether a lane still works
do: judge from what the run left behind — robot level, godot_check/run results, 👁 score, files on disk — never from the model's "done" summary
why: 2026-12-01 U6 — the weekly proof's pass rules; a model can say done on a run whose robot was red
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

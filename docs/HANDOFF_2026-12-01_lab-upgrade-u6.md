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
systemctl --user restart ailab; for w in "ailab u5touch" "ailab u6" "ailab u6hand" "hermes proofcards" "ailab u5fix" "ailab u5live" "hermes signup" "hermes narrate"; do python3 ~/hermes/scripts/wt.py drop $w; done
```

## Left
- **U6.5 live**: ⚙️ Settings → 🧪 Weekly proof → ▶ Run now; check all six rows and the scorecard; Argus look at the box.
- U6.4 Model Scout hook. Then the Lab upgrade U0–U6 is complete.

```craft
kind: any
when: deciding whether a lane still works
do: judge from what the run left behind — robot level, godot_check/run results, 👁 score, files on disk — never from the model's "done" summary
why: 2026-12-01 U6 — the weekly proof's pass rules; a model can say done on a run whose robot was red
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

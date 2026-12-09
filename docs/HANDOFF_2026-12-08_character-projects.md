# HANDOFF 2026-12-08 — 🎬 Character projects M1–M5 + guided /charproj

Build prompt: `docs/BUILD_PROMPT_2026-12-08_character-projects.md`. M1–M5 are merged to master. M6 is research only
(see below). No handoff was written during the 12-08 builds, so this one covers all of them.

## Shipped (ailab master)
- **M1 ✨ Improve + drafts/versions** `d474f8b` — `web/improve.js` on every `data-improve` box (character kind = bare body,
  adults only, tags for anime models) · 📝 draft → ✅ Save · 🔁 Remake (same id, version +1) · 🕘 Versions · 👁 "What will
  be made" card. Follow-ups `f2bf224` (✨ on the Desk main box).
- **M2 🎬 store + page** `18a34d9` `aefd606` — `charproj.py`, `/api/charproj`, `/charproj` page. Cast is pinned by
  version. Targets, genre, mood, rating rules, per-character look + continuity, 📋 Right now panel.
- **M3 📖 story + beats** `c0c6e74` `6c9101e` — `charstory.py`: bible → beats with a mood each, crew interview, 🎞 storyboard job.
- **M4 🎞 shots → clips** `ddd5abc` `e0cd351` — `charclips.py`: 🏃 motion per beat, 💲 estimate first, local/Venice by
  rating, Kairos slot, pan-and-zoom fallback. Clip times are shared across projects (`aeb04b6`).
- **M5 📦 exports** `706354e` `e661962` — `charexport.py`: 🎭 desk loop → Eidolon, 🎮 Godot sprite pack (✂️ matte on
  the card, `2fe294d`), 🎬 video with voice/music → ✂️ Quick Cut (private unless 🟢) → 📣 Publishing (gated by rating).
  🗣 one voice per character (`fa6ad50`, ranked `8a9d8ba`), social films at 1080 (`476abca`).
- **Fixes from the live 12-08 runs:** `2d094d4` `546abac` `eea5cfd` `51e10fb` `ea7b66e` `80445bc` `19ded65` `dbd240e`
  `66db799` `d726446` `67a8f92` · UI boxes `f430429` `96a7feb`.
- **This session** `4fabafc` — /charproj is now **3 steps** (① Set up ①–⑦ · ② Story ⑧–⑨ · ③ Make ⑩–⑪), with one
  step on screen. A **▶ Next** line names the next job and jumps to its step. Progress bar. Per-character look blocks
  fold. On the phone, 📋 Right now sits above the sections and is not sticky. Tests: char* 59 passed. Headless screenshots
  at 412 px and 1200 px with no JS errors.
- `df17236` — `docs/RESEARCH_2026-12-08_character-lora.md` (M6) + `docs/owed_2026-12-08_charproj.sh`.

## M6 — character LoRA (research done, build waits on Scott)
The 6 GB RTX 2060 can't train a FLUX.2 Klein LoRA (minimum 12 GB). A rented Klein 4B run costs about $1–3. A Wan video
LoRA costs about $28–42 a run, so it isn't worth it. Picks in the research doc: **1 rented Klein trial (recommended)** ·
2 local SDXL overnight trial · 3 wait.

## Not done / owed
- **Argus touch tests:** ✨ Improve sheet + draft strip (Desk), /charproj steps + ▶ Next + Exports cards, /builds,
  the Desk 🎨 Make button.
- **Not checked on real projects:** only the mocked data in the headless screenshots has been looked at.
- `cowork/doorfix` (12-01, front-door video/sound tiles) is still unmerged. Check whether it's still wanted.

```owed
bash ~/ailab/docs/owed_2026-12-08_charproj.sh
```

Continue: `continue character-projects from the 2026-12-08 handoff`

```craft
kind: story
when: desk buddy, game
do: Keep desk/game stories in ONE place with a fixed full-body camera; small loopable body movements; the last beat ends in the first beat's pose; no props.
why: live plan 12-08 wandered desk→kitchen→bedroom→bathroom and the writer read "desk buddy" as a person at a desk (546abac, ea7b66e, eea5cfd).
```

```craft
kind: picture
when: storyboard
do: Say the exact head count, that the place is empty apart from the cast, and each prop exactly once; put an extra-people negative.
why: Coffee run 12-08 drew a stranger in beat 2, crowds and two frisbees (2d094d4, 19ded65).
```

```craft
kind: video
when: clip, beat
do: Write the beat action as one full sentence of body movement, never one-word examples; size beats to the model's clip length (Wan = 5 s).
why: one-word actions gave a clip with almost no motion; a 5 s Wan clip in an 8 s beat froze for 3 s (51e10fb, 66db799).
```

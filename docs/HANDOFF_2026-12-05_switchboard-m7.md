# HANDOFF 2026-12-05 — Switchboard M7 · local motion, Desk front door, final checks, cast mix

Scott's pick "1+2+3" after M6, plus "10× more women than men, different body types, all healthy".

## Done
- **Motion in 🔒 Private / 🏠 Local only** → first local video model that is installed, up and not locked
  (Hermes `video_models`, `local/…`, Wan on gandalf, $0, 60 min wait); none ready → plain refusal, no cloud call.
- **Front door:** `/` = 🖥 Desk; the ✦ one box moved to `/home` (☰ → Lab pages → ✦ One box). `/?p=…` still → workbench.
  New-character form asks Woman / Man (a live make with no word for it came out a man).
- **Image Studio:** 🎭 Character button in the editor strip (the pick-screen version was hidden once a picture is open).
- **Cast design (`cast.py`):** ~10 women per man, names fit who they are, healthy body types added (plus-size and fit,
  pear-shaped, petite and toned, soft and strong, broad-shouldered).
- **Library:** 11 new characters, all made on gandalf (🏠 local, $0): Vera, Rosa, Kaia, Hana, Lena, Zoe, Ines, Nell,
  Suki, Tess (women, varied healthy builds, ages 22–47) + Kofi. Plus test character **Testa** (claude-built
  testing/training) with 2 outfits (teal scrubs, denim jacket) — same face held across outfits.

## Final checks (on gandalf, 2026-12-05 17:26–17:50)
- Restarted hermes-mcp, hermes-dashboard, iris-receiver, ailab (all active).
- Live: chat set 🏠 Local + page said 🌐 → server used Local (strictest). Character → 2 outfits → 🎭 opened in Image
  Studio's editor. All on local/flux2-klein-4b.
- Argus touch test (/ on the phone, 393 px): 🎨 Make, 📚 Characters, character panel, 👗 Dress → tick → Render button,
  ✕ close, ☰ drawer, 🔒 cycle 🌐→🔒→🏠→default. No horizontal overflow. ✋ Hand off not tapped (needs a live reply).
- Tests on gandalf: hermes chat/projects/switchboard/image/guard 740 pass; ailab full 1316 pass; front door/improve/
  desk/makers 45 pass; cast+charcard 35 pass. Failing, **not from this build** (other sessions):
  `test_chat_term::test_term_mode_copies_identical` (companion-app/www/term-mode.js drifted from dist),
  `test_mcp_motion::test_probe_quotes_only_and_writes_file` (3 motion hosts now, test wants 1),
  `ailab test_guided::test_sessions_s2_start_sheet` (known), `test_roster::test_venice_uncensored_models_starred_and_labelled`
  (Model Scout added qwen-3-6-plus).

## Notes
- Mode radio buttons on the Desk header are 41 px wide at 393 px (44 tall) — under the 44 px width floor; M5 layout.
- Two 4-byte probe files (`mf50yxb3`, `ugotygin`) in the hermes-switchboard-m6 worktree — drop the worktree on gandalf.

```owed
```

```craft
kind: character
when: making a new character's anchor picture
do: say woman or man in the words; give a body type word (plus-size and fit, pear-shaped, petite and toned …)
why: 2026-12-05 "Testa … athletic build" with no sex came out a man; the 11-character set with explicit words matched every brief
```

Continue: `continue switchboard from the 2026-12-05 M7 handoff — next`

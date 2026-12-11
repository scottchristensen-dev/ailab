# HANDOFF 2026-12-11 — 🔞 NSFW flow N1–N3 + Owed fix + Lab week touch test

Scott's pick "1" (A → B → C → D) on the 12-11 AI Lab 7-day survey. Design: `docs/OUTLINE_2026-11-26_nsfw-flow.md`.

## Done
- **Owed fix (hermes `1ab493869`, `d0e7345f8`; hermes-local `811d86c`):** his 12-11 run stopped at step 1 —
  `Unit hermes-local.service not found`. The dashboard unit is `hermes-dashboard`. Owed now maps the wrong name
  (`UNIT_ALIAS`), two handoffs + RUNBOOK corrected. `scripts/owed_*.sh` and `docs/owed_*.sh` are one-tap scripts now
  (were 🔒 manual). forge/owed 22 pass.
- **N1 (hermes `c0b728cc8`):** `video_make smooth=true` on local models → RIFE ×2 inside the same card slot
  (`comfy/video.smooth`). A failed smooth keeps the clip. LUSTIFY row + finish_image were already live.
- **N2+N3 (ailab `14cec0d`):** `ailab/nsfw.py` + wiring.
  - 🔞 is never 🌐 open. Pictures → `local/lustify-sdxl` ×N (default 4, 1–8) → **✨ Finish this one** (FaceDetailer + 2×).
  - With a character reference: Klein first (keeps the face), LUSTIFY next.
  - Clips: adult-tuned Wan 14B first when **unlocked**, then any local; `smooth` on by default.
  - Writers: `huihui_ai/qwen3-abliterated:8b` (local) first, then Venice uncensored.
  - Desk: 🔞 header button per chat (this device), panel with ×1/2/4/8 + smooth toggle. `/api/makers/nsfw`.
  - 🔞 Adult `/charproj` storyboards + clips use the same routes.
- **Touch test (ailab `2ac9160`):** `tools/lab_week_touch.py` — the 12-05..12-11 Argus backlog + the new 🔞 button. $0.
- Desk mode buttons were already 44 px (12-09 audit) — nothing to do.
- Tests: test_nsfw_flow 8 new, ailab full suite green (`HERMES_ROOT=~/hermes` for local_route/tag_prompt from a
  Cowork worktree), hermes test_comfy_finish 10, test_mcp_video* 21.

## UNVERIFIED / limits
- No live 🔞 run yet (N4). LUSTIFY is on disk per the 11-27 proof; the 14B row lock state today is unknown.
- **Identity + nudity together isn't solved:** Klein keeps a character's face but won't draw nudity; LUSTIFY draws it but
  ignores reference pictures. Real fix = an SDXL character LoRA for LUSTIFY (LoRA L-plan, after L0).
- The 🔞 switch lives in this device's browser storage, not in Hermes' chat record (phone and desk are separate).
- The Desk chat model itself is unchanged — refusals there still go through the Switchboard handoff.

## Owed on gandalf
```owed
systemctl --user restart hermes-mcp hermes-dashboard ailab
python3 ~/ailab/tools/lab_week_touch.py
bash ~/hermes/scripts/owed_open_models.sh
bash ~/ailab/docs/owed_2026-12-08_charproj.sh
python3 ~/hermes/scripts/wt.py drop hermes owed-nsfw --kind cowork
python3 ~/hermes/scripts/wt.py drop ailab nsfw-flow --kind cowork
```
Scott's taps: Lab ⚙️ Settings → 🎬 Video paths → **🔓 Unlock** the 14B row (his rule: the lock stays a button). Then
Desk → 🔞 → 🎨 Make → one picture prompt → ✨ Finish one → one clip from it (N4, $0, ~20 min).
Leftover: `~/hermes-local/.git/stale-*-lock-1211` (moved aside, harmless) — `rm ~/hermes-local/.git/stale-*-lock-1211`.

```craft
kind: picture
when: an adult (🔞) picture with nudity
do: route to local/lustify-sdxl; keep local/flux2-klein-4b only when a character reference must hold the face
why: FLUX.2 Klein 4B has no nudity (felycia guardrail check, D2 2026-11-26); LUSTIFY ×4 + face + 2× proved on gandalf 2026-11-27 (≈6 min each, 5.7 GB peak)
```

```night
{
  "module": "NSFW N4 proof script — one still + one clip end to end at $0, report to ~/hermes-data/_scratch/nsfw_n4/report.txt",
  "prompt_file": "docs/HANDOFF_2026-12-11_nsfw-flow-n1-n3.md",
  "prompt_anchor": "## UNVERIFIED / limits",
  "acceptance": [
    {"check": "script exists and compiles", "cmd": "python3 -m py_compile tools/nsfw_n4_proof.py", "expect": "exit 0"},
    {"check": "nsfw tests still pass", "cmd": "python3 -m pytest -q tests/test_nsfw_flow.py", "expect": "8 passed"}
  ]
}
```

Continue: `continue NSFW flow from the 2026-12-11 handoff — N4 live proof`

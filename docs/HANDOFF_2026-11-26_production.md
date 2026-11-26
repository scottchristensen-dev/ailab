# HANDOFF 2026-11-26 — 🎬 Production (cast + crew interview) M1+M2

**Built, tests green, NOT live-checked** (device shell can't restart or reach the Lab). Touch test on Argus still owed.

- `ailab/scene.py` + `ailab/scene.json` — 7 crew, 22 questions (147 ready answers). Task lines `Scene: q=answer · …`
  and `Extras: n · description`, placed before `Look:`. Prompt order: his words → subject/action/setting + extras →
  Look head → writer detail → Look tail → scene tail. Keep-out → negative prompt. Sound + camera motion → video only.
- Look stays the one home for light / mood / medium / style / colour / finish: those six questions show the Look's own
  tabs and write into the Look. Test guards that no scene chip repeats a Look chip name.
- Extras 0–4: his description if given, else designed to differ (`cast.design`). With extras the 🔢 "no other people"
  line is off.
- UI: `🎬 Scene:` row above `🎨 Look:` (image or video chip on) → dialog: 🎭 leads (tap = `/api/cast/use|leave`),
  extras stepper, one question per screen (chips · write-in · 🎲 Crew decides), ⚡ Quick (6) / 🎬 Full, 📋 Call sheet,
  saved Scenes. Empty idea box → the Director's answers become his words.
- Wired: picture.py, video.py (first frame + clip), eyes / batch / craft line lists, tag prompt, server routes
  `/api/scene`, `/api/scene/save|delete`, `/api/scene/sample`.
- Tests: `tests/test_scene.py` (9) + 251 in touched areas pass. Other failures in the device VM (workflow, preview,
  agent, compare, made, improve: 15 F / 5 E) are identical on a clean copy of HEAD — not from this change.

**Live walk 2026-11-26 09:05 (Chrome, desktop, project test 3):** restart done by Scott; `/api/scene` 200; row, dialog,
lead tap (Mara), extras stepper + description, write-in, Look hand-off (Rim light landed in the Look), call sheet, Quick 9
steps / Full 21, state kept across reload, empty idea box filled from the Director's answers — all work. Fixed live:
call-sheet list now scrolls with Back/Next pinned; a picked chip is never hidden under "Show all".
One test picture (run 0a6ef38517): the `scene` step ran and the prompt order was right, but local SDXL gave "no picture
after 240 s" → fell to Venice lustify ($0.010) → **the extra ("street musician") became the subject, no Mara, no charcoal**.
Fix made after it (needs a restart + re-test): extras moved behind the writer detail, worded "far behind … out of
focus", and the writer no longer sees the Extras line. Argus touch test NOT done (this session can't drive the phone).

**Re-test 09:17 (run b67a8e8e25): no result.** Fix was live (Lab restarted 09:15). Local SDXL sat 160 s, then the Lab was
restarted by someone else mid-run (09:20); after ▶ Resume the run waited 150 s+ on a 👁 props check of a 👤 Who photo another
session had just added to test 3. Stopped by hand ($0.0002). Re-test in a project no other session is using, card idle.

**Re-test 09:39 (project scratch, run 6072d9c35a, local SDXL, $0): extras fix works** — the lead is the subject, waist-up,
low angle, market, drawn look, extras a blurred crowd. Two new findings, both fixed in code (needs a restart + re-test):
(1) a tapped lead changed nothing — a plain picture never looked at the cast; now a 🎬 run sends the leads' cast pictures
as the first references (`scene.leads`, `refs.for_run`). (2) the lead took a designed extra's colours (copper red / orange);
extras now never share a lead's hair or outfit colour. No lantern in hand in that picture (not chased).

**Note:** commit `b590269` also carries a parallel session's uncommitted `propsWalk` (`#yours=props`) block in
`ailab/web/index.html` — swept in with the whole file; the code is theirs and unchanged.

**Unverified:** (1) extras next to cast face references — the face pass may copy a lead's face onto an extra;
(2) whether his video models act on the `Sound:` words; (3) 👁 Eyes does not yet score scene answers.

Next:
1. `~/hermes/scripts/safe_restart.sh ailab` (again — the extras fix is Python)
2. Re-test one picture with a lead + 2 extras on the local card; Argus touch test of the 🎬 dialog.
3. M3 🎞 Lens test wall — `docs/BUILD_PROMPT_2026-11-26_lens-wall.md` (needs a base picture picked first).

```night
{
  "module": "M3",
  "prompt_file": "docs/BUILD_PROMPT_2026-11-26_lens-wall.md",
  "prompt_anchor": "## M3",
  "acceptance": [
    {"check": "scene + lens wall tests pass", "cmd": "python3 -m pytest -q tests/test_scene.py tests/test_lens_wall.py", "expect": "exit 0"}
  ]
}
```

```craft
kind: picture
when: extras, background people, crowd, scene
do: Put background people in one sentence right after his words, each with a different hair and outfit colour, and say they are smaller, behind the lead and not the focus.
why: 2026-11-26 🎬 Production — extras ride as an `Extras:` line; designed with cast.design so they differ. Not yet proven live.
```

continue: continue production from the 2026-11-26 handoff

# Build Prompt — 🎞 Lens test wall (🎬 Production M3) · 2026-11-26

Token rule: do the work, report short; skip anything already done and move to the next step.

Idea (Scott's words): "a visual library showing the effects of what my decisions will have on a photo … when I select a
camera angle, mood, or texture I can see the effect it will have on the work I produce."

Decisions (Scott 2026-11-26, picks 1·1·1): one base picture, every answer, built overnight on the free local model ($0).

## M3

Already built (do not redo): `ailab/scene.py` — `samples_dir()`, `sample_name(qid, answer)`, `samples()`,
`sample_file()`; `GET /api/scene/sample?f=`; the 🎬 dialog shows base → sample under a picked answer when the file exists
(`<lab home>/scene_samples/<qid>__<answer-slug>.jpg`; Look-owned questions use `look-<tab>__<slug>`; base = `base.jpg`).

Build:
1. `ailab/lens_wall.py` — `plan()` lists every answer still missing a sample (scene.json items for picture questions +
   the Look tabs the interview shows: light, mood, medium, style, colour, finish). `make_one(run, qid, answer)` makes
   one sample and files it under the name above (long side 768, JPEG).
2. Two ways to make a sample, chosen per question:
   - **edit** (time, weather, lighting, mood, palette, texture, medium, style, reference, dof, negspace): the local
     edit path with `base.jpg` as the 🖼 Start from and the answer's `p` words as the change.
   - **re-shoot** (shot, angle, lens, composition, subject, action, setting): the base picture's own prompt + the one
     answer, same seed, same cast references. UNVERIFIED how close the character stays — 👁 Eyes-check each one and
     keep the best of 2; if still off, file it anyway and list it in the report.
   - skipped: motion, audio_mood, audio_clarity, keepout (nothing to see in a still).
3. Local model only. Never a paid model, never Venice: if the local card is off or busy, wait (same rule as the 🏃 face
   pass). Resume-safe: an answer with a file is skipped.
4. Base picture: `<lab home>/scene_samples/base.jpg` + `base.json` ({prompt, seed, look}). If missing, stop and say so —
   Scott picks the base (one of his red-umbrella pictures) with a "🎞 Use as lens-wall base" button on a result card.
5. `POST /api/scene/wall` {action: plan|start|stop} + a "🎞 Build the lens wall (N left, $0)" button on the 📋 Call sheet
   step; progress in the status line. One sample at a time; yields to any run Scott starts.
6. Tests: `tests/test_lens_wall.py` (plan skips existing files, edit vs re-shoot routing, never-paid guard, resume).

Finish: touch test on the Argus phone, handoff with craft tail, `continue:` line.

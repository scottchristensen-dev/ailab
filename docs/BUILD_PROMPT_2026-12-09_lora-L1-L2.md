# BUILD PROMPT — 🧬 LoRA L1 (dataset doctor + captions) + L2 (recipe v2) · 2026-12-09

Source: `docs/RESEARCH_2026-12-09_lora-system-audit.md` §3–4. Scott picked "L1+L2 prompt now, then L0 (live run)".
**L0 (first paid run) may happen before or during this build** — if `~/hermes-data/rent/lora-train/*/status.json` shows a
finished or failed run, read its log first and fold any fix into L2. Never start a paid run from this build.

Token standard: short report, diffs not files, skip anything already done (check `git log --oneline -15` in both repos
for `lora` commits first). Work in worktrees: `wt.py open ailab lora-l1` · `wt.py open hermes lora-l2`. Never `git add -A`.

## Rules carried in
Bare-body first creation; invented adults only, never a childlike look · 🔞 lane B stays Scott's switch · nothing leaves
gandalf without ✅ Approve + two-tap ▶ Train · $50/mo rent cap via `forge/rent/budget.py` · personal content one tap behind
the privacy fold · every menu paired with a live display of current choices.

## L1 — ailab (`ailab/charlora.py`, `web/charproj.html` 🧬 box, `tests/test_charlora.py`)
1. **Set sizes:** `MIN_SET 12 → 15`, `TARGET 20 → 24`. Top-ups split: 12 plain-backdrop angles (current `TOPUP`) +
   6 varied scene/light shots (new `TOPUP_SCENE`: window light, dusk outdoors, warm lamp indoors, overcast street,
   studio rim light, sunlit room) + 6 expressions (new `TOPUP_FACE`: neutral, smile, laugh, surprised, serious, thinking).
   Interleave so a short run still covers all three kinds.
2. **Caption builder** `caption(trig, cls, parts)` →
   `<trigger> <class>, <framing>, <pose>, <expression>, <outfit>, <backdrop>, <light>`; empty parts dropped.
   - `cls` from the card (`woman` / `man` / `person` default); trigger rule unchanged.
   - **Identity strip:** remove the character's name (and first name), and hair / eye / skin / body-type words taken from
     the card's look block, from every caption part. Unit test with Cynthia-like card.
   - Storyboard captions: `action[:160]` goes through the strip; never the raw beat prompt.
3. **Outfit toggle** on the 🧬 box (saved in the set state): **Body only** (default — clothing in each picture is
   described, or `bare` when none, so it stays promptable) · **Signature outfit** (clothing left out → fuses to the LoRA).
   Live line under it: "Clothing will stay changeable" / "This outfit becomes part of the character".
4. **Source + repeats:** each pic keeps `src` (`yours` = card views, anchor, ✅ storyboards · `made` = top-ups). Zip writes
   `yours/` and `made/` folders; card config (L2) gives `yours` `num_repeats: 2`. Box shows "N yours · M made".
5. **Lineage rule:** `charstory` board records gain `"loras": [names]` when a beat rode with a LoRA. `sources()` skips
   any board with a `char-*` LoRA and the box lists "skipped: made with a LoRA (would teach its own mistakes)".
6. **Dataset doctor** `doctor(set_dir) → {ok, warn[], block[], per_pic{n: [flags]}}`, run after 🧺 build and after each ✕:
   - block: fewer than 15 pics · trigger missing from any caption · identical captions on > 3 pics.
   - warn: near-duplicate (perceptual hash, Hamming ≤ 6 — use `imagehash` if installable, else a 16×16 grey dHash in PIL) ·
     blur (variance of Laplacian via PIL `ImageFilter.FIND_EDGES` + stdev; flag bottom outliers, no absolute magic number
     without a test fixture) · short side < 768 px · > 70 % `made`.
   - Face checks are **L3** (InsightFace); leave a `face: None` slot, don't install it here.
   - ✅ Approve is disabled while any `block` stands; warns show as chips on each thumbnail with ✕ beside them.
7. Box layout (phone first): set summary strip (count · yours/made · outfit mode · doctor status) above the grid; grid
   thumbnails open the Hermes lightbox (left/right browse); caption shown under each, editable inline, re-saved to `.txt`.

## L2 — hermes (`forge/rent/lora_train.py`, `forge/projects/mcp_loras.py`, tests)
1. **Recipe v2 defaults:** `LR 2e-4 → 1e-4`; picks `lr ∈ {5e-5, 1e-4, 2e-4}`, `rank ∈ {16, 32}`, `conv ∈ {0, 8}` (0 default).
   `steps = clamp(60 × pictures, 800, 2000)` unless given. Pin `timestep_type: "weighted"`,
   `content_or_style: "balanced"` in `train`. Two dataset entries (`yours` repeats 2, `made` repeats 1) — **verify the
   ai-toolkit key name for repeats in the fetched repo** (`grep -rn repeat toolkit/config_modules.py`) and fail loudly
   in the card log if absent, falling back to one folder.
2. **Checkpoints:** `save_every 250`, `max_step_saves_to_keep 20`. Card endpoint `GET /loras` = zip of all
   `.safetensors` + step numbers. gandalf stores them in `~/hermes-data/ailab/character-loras/<cid>-v<n>/ckpt/` (not in
   `models/loras`). The **last** checkpoint is promoted as `char-<name>.safetensors` until L3 picks a better one.
   Respect `MAX_LORA` per file; total zip cap 1.2 GB.
3. **Recipe in the sidecar** (`char-<name>.safetensors.lora.json`): `recipe {base, arch, rank, conv, lr, steps,
   timestep_type, repeats, quantize}`, `dataset {sha256 of set.zip, pics, yours, made, outfit_mode}`, `checkpoints [steps]`,
   `picked_step`, `gpu`, `usd`, `trained_at`. `lora_list` returns `recipe` + `picked_step`.
4. **Strength hint:** sidecar `strength_default 0.75` for Klein LoRAs used on distilled `local/flux2-klein-4b`
   (BFL-adjacent guide: 0.75 on Distilled ≈ 1.0 on Base — unverified for characters; L3 measures it).
5. `lora_train` preview shows the recipe and estimated time/$ from the step count; `confirm: true` unchanged.
6. Anything L0 proved wrong (install, HF download, config type, upload size) gets fixed here first.

## Acceptance
- ailab: `pytest tests/test_charlora.py tests/test_loras.py -q` green; new tests: caption strip, outfit modes, lineage skip,
  doctor block/warn, zip folders. `char*` + `makers_chat` suites still green.
- hermes: `pytest forge/rent/tests/test_lora_train.py forge/projects/tests/test_loras.py forge/projects/tests/test_lora_klein_20261208.py -q` green;
  new tests: recipe defaults, steps formula, config JSON has two datasets + weighted/balanced + save_every 250, sidecar recipe.
- 🧬 box touch test on the Argus phone (build, ✕ a pic, toggle outfit, Approve disabled on block).
- No paid run. Merge each with `wt.py merge … --test "<the pytest line>"`.

## End
Handoff `docs/HANDOFF_2026-12-09_lora-L1-L2.md` in each repo touched, `owed` block (service restarts), craft tail
(`kind: lora-dataset`), night tail naming **L3 eval** (prompt to be written next: InsightFace on gandalf CPU, checkpoint ×
strength grid, 6 fixed unseen-pose prompts).
Continue phrase: `continue lora L1-L2 from the 2026-12-09 build prompt`

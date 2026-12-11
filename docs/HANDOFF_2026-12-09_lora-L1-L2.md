# HANDOFF 2026-12-09 — 🧬 LoRA L1 (dataset doctor + captions) + L2 (recipe v2)

Source: `ailab/docs/BUILD_PROMPT_2026-12-09_lora-L1-L2.md` · plan `docs/RESEARCH_2026-12-09_lora-system-audit.md` §4.
No paid run. L0 (first live run) still not done — no `~/hermes-data/rent/lora-train/*/status.json` existed.

## Commits
- ailab `e68241d` (branch cowork/lora-l1) — L1
- hermes `e2bd35d15` (branch cowork/lora-l2) — L2
- this handoff in both repos

## L1 — ailab
- `MIN_SET 15 · TARGET 24`; top-ups = 12 grey angles + 6 scene/light + 6 expressions, round-robin (`topups()`).
- `caption(trig, cls, parts)` → `<trigger> <class>, framing, pose, expression, outfit, backdrop, light`; `identity()` +
  `strip()` take out full name / first / surname, hair-eye-skin descriptors (noun kept: "her hair") and body words from the
  card's traits + brief + project look notes. Storyboard `action[:160]` goes through it.
- `cls_for(card)`: woman / man from `gender`, else `person` (cards have no gender field today → "person").
- 👕 outfit chips (Body only default / Signature) + live line; re-captions the set, keeps hand-edited captions.
- Per-pic `src` + `parts`; zip = `yours/` + `made/`; box shows "N yours · M made".
- Lineage: `charstory` boards now record `"loras": [...]`; `sources()` skips boards with a `char-*` LoRA **or** (older boards)
  this character's trigger word in the prompt; box lists the skips.
- `doctor()` after 🧺 build, ✕ drop, ✏️ caption edit, outfit change. Block: < 15 · trigger missing · > 3 identical captions.
  Warn: near-copy (64-bit dHash, Hamming ≤ 6 — **deviation:** 9×8 not 16×16, so the ≤ 6 threshold means something; imagehash
  isn't installed), blur (robust z > 3 vs the set's own median/MAD of edge stdev — no absolute number), short side < 768,
  > 70 % made. `face: None` slot for L3. ✅ Approve refused server-side and disabled on the page while a block stands.
- Box: summary strip, ⛔/⚠️ lines, grid (lightbox group `set-<cid>`), flag chips, inline caption textarea (saves on blur).
- New ops: `lora do:outfit {mode}` · `lora do:caption {n, text}`.
- Tests: `tests/test_charlora.py` 15 green; char* + makers_chat + loras 142 green.

## L2 — hermes
- `recipe()`: lr 1e-4 (picks 5e-5/1e-4/2e-4), rank 16/32, conv 0/8, `timestep_type weighted`, `content_or_style balanced`.
  Steps = `steps_for(pics)` = clamp(60 × pics, 800, 2000) unless `steps` given. `lora_train` takes `lr`, `rank`, `conv`.
- Card: unpacks `yours/` `made/` (old flat zips → one folder). Greps `toolkit/config_modules.py` for `num_repeats`; present →
  two datasets (yours ×2); absent → **WARNING line in the card log**, one folder.
- `save_every 250`, keep 20. Card `GET /loras` = zip `step-NNNNN.safetensors`; gandalf keeps all in
  `~/hermes-data/ailab/character-loras/<cid>-v<n>/ckpt/`, promotes the last as `char-<name>.safetensors`. Falls back to
  `/lora` if the zip fails (old card, gateway limit). 1.2 GB zip cap, `MAX_LORA` per file.
- Sidecar: `recipe`, `dataset {sha256, pics, yours, made, outfit_mode}`, `checkpoints`, `picked_step`, `ckpt_dir`, `gpu`,
  `usd`, `trained_at`, `strength_default 0.75`. `describe()`/`lora_list` return recipe + picked_step + honour the strength.
- Preview: `plan.recipe`, `est_min`, `est_usd` (**estimate**: 20 min boot + 2 s/step — unverified until L0).
- Tests: test_lora_train + test_loras + test_lora_klein 38 green.

## Unverified (L0 will tell)
- ai-toolkit key names `num_repeats`, `conv`/`conv_alpha`, `timestep_type`, `content_or_style` (believed current; the card
  only checks `num_repeats`). A wrong key may be ignored silently by ai-toolkit — read the card log on L0.
- SaladCloud gateway on a 0.5–1 GB response (`/loras`, 600 s timeout). Fallback keeps the last LoRA either way.
- Lab page: no touch test on the Argus phone yet (needs the Lab restart) — owed below.
- Lab still doesn't apply `strength_default` (STRENGTH 0.9 in charlora) — that's L4.

```owed
systemctl --user restart ailab
systemctl --user restart hermes-mcp
python3 ~/hermes/scripts/wt.py drop ailab lora-l1
python3 ~/hermes/scripts/wt.py drop hermes lora-l2
```

Touch test (Argus phone, Lab ▸ a character project ▸ 🧬 box): 🧺 build → summary strip + chips show · ✕ a pic · toggle 👤/👗
(live line flips, captions change) · blank the trigger in one caption → ⛔ + Approve greyed · restore it.

```craft
kind: picture
when: lora, character set, training set
do: Caption LoRA set pictures as "<trigger> <class>, framing, pose, expression, outfit, backdrop, light" and never name the character or its fixed hair, eye, skin or body looks.
why: BFL klein guide + 2026 character-LoRA guides (audit sources 1,4,6): described traits stay promptable and leak out of the LoRA; undescribed ones bind to the trigger. Unmeasured here until L3.
```

```night
{
  "module": "L3",
  "kind": "audit",
  "prompt_file": "docs/RESEARCH_2026-12-09_lora-system-audit.md",
  "prompt_anchor": "**L3 · Eval + pick**",
  "acceptance": [
    {"check": "L1 suite still green", "cmd": "python3 -m pytest -q tests/test_charlora.py", "expect": "exit 0"}
  ]
}
```

Next: write the L3 eval build prompt (InsightFace on gandalf CPU, checkpoint × strength {0.6, 0.8, 1.0} grid, 6 fixed
unseen-pose prompts) — and L0, Scott's ▶ Train tap (≈ $0.45 max), which now trains recipe v2.
Continue phrase: `continue lora L3 from the 2026-12-09 L1-L2 handoff`

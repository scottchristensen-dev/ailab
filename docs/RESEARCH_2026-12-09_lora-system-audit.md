# RESEARCH 2026-12-09 — LoRA system audit + training improvement plan

Scott's ask: audit how Hermes / AI Lab use LoRAs today, research current LoRA training practice (human-made and
AI-made content), and plan a systematic upgrade. Read-only audit; nothing changed. Web sources dated Oct–Dec 2026 where
noted; older ones are marked.

## 1. What exists today (audit)

Three LoRA surfaces, one trainer, zero trained LoRAs so far.

**A. 🧩 LoRA shelf (mage M5, 2026-11-27)** — `hermes/forge/projects/mcp_loras.py`, `ailab/ailab/loras.py`
- `lora_list` / `lora_fetch` (CivitAI + HF links, preview → ⬇ tap, ≤ 1.5 GB, .safetensors only) / `lora_mark` (artist-style).
- Per project ≤ 3 LoRAs with strength; family routing (Illustrious → Illustrious, Pony → Pony, SDXL → Juggernaut);
  mismatched family left out and said on the Steps line; trigger words appended after his words; licence gate for client work.
- On gandalf now: **8 style LoRAs + 2 speed LoRAs, all SDXL-family** (`~/hermes-forge/comfy/ComfyUI/models/loras`).
  No character LoRA. No Klein LoRA.
- Comfy: `LoraLoaderModelOnly` chain after the checkpoint; ⚡ Hyper-SDXL 8-step on SDXL runs; 🔞 D2 slot in `finish.py`.

**B. 🧬 Character LoRA (character projects M6, 2026-12-08)** — `ailab/ailab/charlora.py`, `hermes/forge/rent/lora_train.py`
- Dataset builder: body views (4) + anchor + solo ✅ storyboards of that version, topped up to **20** with local Klein
  angle shots on a plain grey backdrop. Captions = `<trigger>, <pose words>`. Min **12** in the Lab (`MIN_SET`), 8 on the card.
- Trainer: SaladCloud card, ostris/ai-toolkit, **FLUX.2 Klein Base 4B**, `rank 16 / alpha 16`, `lr 2e-4`, `1200 steps`
  (300–2500), `adamw8bit`, bf16, `qfloat8` model + text encoder, `caption_dropout 0.05`, buckets 512/768/1024,
  `save_every = steps` (one checkpoint only), `disable_sampling`. Card self-stops at 40 + 120 + 15 min.
- Use: Klein LoRA → `local/flux2-klein-4b` (distilled), can ride with reference pictures; refused on SDXL (and vice versa).
  ☑️ Use-in-project re-marks old storyboard pictures; 🧪 A/B = up to 4 beats before/after, eyeball only.
- **Status: never run.** `~/hermes-data/rent/lora-train/` and `~/hermes-data/ailab/character-loras/` don't exist yet.
  The 12-08 handoff's 5 unverified items are all still open (ai-toolkit on the image's torch, HF download without a token,
  .json config with `diffusion_trainer`, Base-4B LoRA on 4B Distilled, 5–15 MB upload through the Salad gateway).

**C. Video** — no LoRA path for Wan 2.2; clips use reference pictures only.

## 2. What current practice says (research)

**Train on Base, run on Distilled — confirmed.** BFL's own blog: train on klein-base-4B, run on the distilled 4B at 4
steps; the LoRA loads without conversion. A Dec-2026 Klein style guide found LoRA scale **≈0.75 on Distilled** matched
1.0 on Base. (sources 1, 2)

**BFL's reference Klein config vs ours** (docs.bfl.ai klein training example, read 2026-12-09):
- `linear 32 / linear_alpha 32 / conv 16 / conv_alpha 16` (ours: 16/16, no conv). Klein-specific guides: start 16, go 32 if underfitting.
- `lr 1e-4` baseline; raise to 2e-4 only if loss falls slowly; drop to 5e-5 if it oscillates. BFL training page: LoRA 8e-5–1e-4.
  **Ours starts at 2e-4** — the "slow loss" fallback, not the baseline.
- Steps by set size: character 10–15 pics → 800–1200; 20–40 pics → 1200–2000; 50+ → 2000–3000. Ours: 1200 fixed.
- `save_every 250`, keep many; BFL's own example found the **1500-of-3000 checkpoint best**. Ours keeps one checkpoint, so
  the best one is never seen.
- `timestep_type: weighted`, `content_or_style: balanced` set explicitly (ours relies on ai-toolkit defaults — unverified
  that they match).
- Captions: describe only what's in the picture, no style words; unique trigger in every caption; detailed captions.

**Dataset rules (every source agrees — "this is the entire game"):**
- The LoRA learns whatever is **constant across pictures and not in the caption**. Never describe the identity; describe
  everything that should stay promptable (pose, outfit, backdrop, lighting, expression). (sources 4, 5, 6)
- Outfit decision: caption the clothing → it stays changeable; don't → it fuses to the character. (source 7)
- Trigger: short, rare, non-dictionary, same spelling in 100% of captions. Pair with a class word (`cynthiachr woman`).
- 15–30 varied pictures; vary lighting, background, expression, framing. Face needs close-ups to be learned.
- Identical captions across the set weaken results (HF). Auto-captions are drafts: they misjudge age/gender and invent objects.
- Base Klein previews need ~50 inference steps; judging a Base checkpoint at 4–8 steps looks like failure and isn't.

**AI-made training pictures (Scott's question):**
- "Gen-1 expansion" — making coverage pictures from a locked reference — is accepted practice for original characters;
  Dec-2026 guidance: use synthetic for **named gaps** (missing angles/expressions), and compare anchor-only vs mixed
  under the same settings before trusting a synthetic-heavy LoRA. (source 8)
- **Iterative re-training (train vN+1 on pictures made with LoRA vN) degrades**: AI texture fixes in ("plastic skin",
  odd highlights), diversity collapses, FID rises each cycle (SD1.5 study; medical-imaging study 2026). (sources 9, 10)
  Rule for us: pictures made *with* a character LoRA never go back into that character's training set.
- A 2026 paper used exactly our loop — synthetic pictures from a fixed identity description → LoRA — and measured
  convergence with **ArcFace** similarity; it works, with the caveat that ArcFace is inflated by pose copying and
  unreliable on small/turned faces. (sources 11, 12, 13)

**Local training on gandalf's 6 GB RTX 2060 — still no.** Klein: BFL minimum 12 GB. SDXL/Illustrious: Kohya's fused
backward pass (Adafactor only) brings it to ~10 GB; 6 GB claims exist (SECourses block-swap configs, Dec 2025, paid) and a
2060 owner reports OneTrainer regressed to 11–12 GB. Hours per run with the card locked (no Ollama, no Wan). Rented stays
the lane. (sources 14, 15, 16)

**Wan 2.2 character LoRA — still "wait".** musubi-tuner README (read Oct 2026): 12 GB+ image training, **24 GB+ video**;
fal's hosted trainer is $0.004/step (~$4 per 1000 steps) — cheaper than the $28–42 estimate in the 12-08 research, but an
image LoRA still doesn't carry into Wan, and the clip lane is reference-driven. Revisit only if clips become the bottleneck.

**Model Scout flag — FLUX 3 Image Klein** (BFL, released 2026-10-15): 5.6B, Base variant for LoRA training, multi-ref up
to 10 pictures, INT8 claimed to run on 8 GB cards. Licence changed: "FLUX Kommunity" (conditional commercial) vs FLUX.2
Klein 4B's Apache 2.0. **Unverified on 6 GB** and a licence read is owed before any client use. Not a reason to move now;
it is a reason to keep the training recipe model-agnostic. (sources 17, 18)

## 3. Gaps, ranked by leverage

1. **No live run yet** — everything below is theory until the 5 unverified items clear. ($0.20–0.45)
2. **Dataset quality has no checks** — no face-size / blur / near-duplicate / trigger-coverage test; MIN_SET 12 is
   too low (15 is the floor in every source); up to 16 of 20 pictures are same-backdrop Klein top-ups from one anchor.
3. **Caption policy is implicit** — storyboard captions reuse `action[:160]`, which can carry the character's name or
   identity words (weakens the trigger); outfit is never captioned (wardrobe fuses to identity whether wanted or not).
4. **One checkpoint, no eval** — can't pick the best step; 🧪 A/B is eyeball-only; no strength sweep on Distilled.
5. **Recipe defaults off BFL baseline** — lr 2e-4 (should be 1e-4), no conv, timestep/content settings not pinned.
6. **No lineage rule** — nothing stops LoRA-made pictures from entering the next version's set.
7. **No recipe record** — the sidecar says "trained on SaladCloud <date>"; dataset hash, rank, lr, steps, checkpoint
   picked and scores aren't kept, so a good run can't be repeated or taught to the Craft Book.
8. **Wardrobe / closet** — bare-body rule (12-08) means outfits come later; LoRA must learn body, not clothes → captions
   must say the clothing when any is worn.

## 4. Plan — six modules, each its own build prompt

**L0 · First live run** (Scott's tap, ~$0.45 max) — owed from 12-08. Fix what breaks in `lora_train.py`. Nothing else ships
before this. *Acceptance:* `char-cynthia.safetensors` in `models/loras`, 🧪 A/B shows a visible likeness gain.

**L1 · Dataset doctor + caption policy** ($0, local)
- `charlora.doctor(set)`: face found + face ≥ 160 px on close-ups, blur score, perceptual-hash near-dupes, trigger in 100%
  of captions, identity words stripped from captions (character name, hair/eye/skin words from the look block).
- Caption builder: `<trigger> <class word>, <framing>, <pose>, <expression>, <outfit or "nude"/"bare">, <backdrop>, <light>`.
  Outfit toggle on the 🧬 box: **Body only** (closet described so it stays changeable) vs **Signature outfit** (not described).
- MIN_SET 12 → **15**, TARGET 20 → **24**; top-ups split: 12 grey-backdrop angles + 6 varied scene/light + 6 expressions.
- Source tags kept per picture: `yours` (human-approved) vs `made`; **repeats 2× for `yours`** (ai-toolkit dataset entry).
- Lineage: a picture whose record shows a character LoRA in its Steps is refused from the set, with the reason on the box.

**L2 · Recipe v2 in `lora_train.py`**
- lr **1e-4** default (2e-4 and 5e-5 as picks), rank 16 (32 pick), `conv 8/8` as a pick (off by default), `timestep_type
  weighted`, `content_or_style balanced` pinned, steps = clamp(60 × pictures, 800, 2000).
- `save_every 250`, keep all; card zips every checkpoint; gandalf keeps them under `character-loras/<cid>-v<n>/ckpt/`.
- Sidecar gets the recipe: dataset hash, picture count by source, rank, lr, steps, checkpoint picked, scores.
- Keep qfloat8 on a 24 GB card; on a ≥ 40 GB pick, `quantize: false` as an option (quality gain unverified).

**L3 · Eval + pick** ($0, gandalf CPU)
- InsightFace/ArcFace on gandalf: identity score of each checkpoint × strength {0.6, 0.8, 1.0} against the human-approved
  pictures, 6 fixed test prompts (new poses, not training poses, to dodge the pose-copy bias). Report = grid on the 🧬 box.
- Best checkpoint promoted to `models/loras`, strength saved per character; the rest kept 7 days then proposed for 🗑 via Kairos.
- Craft tail auto-written: what won and why (feeds the Craft Book).

**L4 · System use**
- Per-character strength applied on every storyboard/picture run; LoRA + reference pictures together stays the default on Klein.
- 🔁 Remake (new version): offer **Retrain** with the previous set as the seed; `init from previous LoRA` as an option
  (ai-toolkit support unverified).
- Kairos job type `lora-train` with the $50/mo rent cap; Night Shift may run L3 eval but never a paid train.

**L5 · Scout**
- Weekly Model Scout row: FLUX 3 Image Klein Base — does INT8 run on 6 GB, does ai-toolkit train it, licence terms.
- Wan 2.2 LoRA stays "wait"; fal hosted trainer price noted.

Order: L0 → L1 → L2 → L3 (one run each, ≤ $0.50) → L4 → L5. Estimated paid spend for the whole plan: 4–6 runs, ≈ $2–3.

## Sources
1. huggingface.co/blog/black-forest-labs/flux-2-klein-lora · 2. silicavision.com/blog/train-style-lora-flux-2-klein (Dec 2026) ·
3. docs.bfl.ai/flux_2/flux2_klein_training_example + flux2_klein_training · 4. locallyuncensored.com character-lora-training-local (Oct 2026) ·
5. github.com/perfectgf/lora-dataset-studio DATASET_GUIDE · 6. goragen.com/guides/character-lora-dataset (Oct 2026) ·
7. patreon [process] Character LoRAs (Flux2 Klein/Dev) · 8. loradataset.com training-lora-on-ai-generated-images (Oct 2026) ·
9. note.com honji_nashi_23 (iterative AI-image LoRA training) · 10. arxiv 2601.12946 · 11. arxiv 2602.18533 ·
12. arxiv 2603.10256 (ArcFace bias) · 13. github.com/AndyLone22/MirrorMetrics · 14. kohya-ss/sd-scripts fused backward ·
15. patreon SECourses SDXL 6 GB block swap (Dec 2025) · 16. OneTrainer issue #934 · 17. bfl.ai/blog/flux-3-image-klein ·
18. docs.nvidia.com nemo automodel flux-3-image-klein-base · Wan: github.com/kohya-ss/musubi-tuner README, fal.ai wan-22-trainer.

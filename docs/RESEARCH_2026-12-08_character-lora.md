# RESEARCH 2026-12-08 — 🎬 Character projects M6: a character LoRA?

Question (build prompt M6): can gandalf's card train a character LoRA, how long, and is it worth it vs the reference
pictures the projects use now (cast anchor + 4 views + 📎 continuity words)?

## gandalf's card
RTX 2060, **6 GB** (named in 17 handoffs). Pictures today: FLUX.2 Klein + local SDXL (Illustrious / Pony / Juggernaut /
Lustify). Clips: Wan 2.2 local, or Venice by rating.

## What each model needs to train a LoRA
- **FLUX.2 Klein 4B** — Black Forest Labs' own minimum: 12 GB VRAM + 32 GB RAM. 9B: 22 GB. → **won't fit gandalf.**
  On a rented RTX 4090 a run is about 1–3 h, roughly **$1–3 a run** (prices from a Spheron article dated July–Sept 2026,
  which gives two conflicting price sets. Check current rates first).
- **SDXL family (his local picture models)** — cloud guides list 12 GB as the LoRA minimum; 6 GB guides drop to SD 1.5.
  Kohya and OneTrainer *block swap* moves layers to system RAM and is claimed to get FLUX LoRA down to 4 GB, so a 6 GB
  SDXL LoRA is **probably possible but unmeasured** here. Expect many hours, and the card is locked the whole time
  (a Kairos slot, no Ollama, no Wan clips).
- **Wan 2.2 14B (video)** — musubi-tuner recommends 24 GB+ for video training. A rented 4090 is quoted at 48–72 h,
  **≈ $28–42 a run** (one person's log). That is most of the $50/month rented-GPU cap for one character. One 12 GB
  report gave up after three days. → **not worth it.**

## LoRA vs the reference pictures used now
- **LoRA wins:** the face and body stay the same across dozens of storyboard pictures and new angles without passing
  the anchor picture each time. Fewer of the "stranger in beat 2" and body-drift re-makes.
- **Reference pictures win:** $0, instant, already wired (cast pin by version). A LoRA is frozen to one character
  **version**. A 🔁 Remake (v3) means training again. Clips (Wan) still won't use an image LoRA.
- **Dataset:** 15–30 varied pictures of the character are needed. The 4-view sheet is only 4. The rest could come
  from ✅ Accepted storyboard pictures.
- **Unverified:** whether Venice (adult route) can load a custom LoRA. Assume no until checked.
- **Rental terms:** an adult character trained on a rented card falls under that provider's content rules. Check them
  before the first 🔞 run.

## Options (Scott's pick)
1. **Rented Klein 4B trial** — one saved character, ~20 pictures, one run (~$1–3) through `forge/rent/budget.py`
   (counts against the $50/month cap), then an A/B storyboard with and without the LoRA. *(recommended)*
2. **Local SDXL trial on the 2060** — overnight, $0, OneTrainer/Kohya with block swap. May not fit; it would tell us.
3. **Wait** — keep reference pictures. Look again if the card is upgraded (12 GB+ makes Klein 4B local).

Sources: docs.bfl.ai/flux_2/flux2_klein_training · github.com/kohya-ss/musubi-tuner ·
spheron.network/blog/fine-tune-flux2-wan-lora-cost-gpu-cloud-2026 · docs.clore.ai/guides/training/kohya-training ·
dev.to/furkangozukara (Kohya FLUX LoRA 4 GB claim) · yanchen184.github.io (Wan 2.2 LoRA on 12 GB, gave up).

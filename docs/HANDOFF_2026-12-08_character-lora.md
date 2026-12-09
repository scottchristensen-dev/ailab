# HANDOFF 2026-12-08 — 🧬 Character LoRA trial (character projects M6, Scott pick 1, Cynthia first)

Research: `docs/RESEARCH_2026-12-08_character-lora.md`. Code is merged. **No live run yet.** The Cowork VM can't reach
SaladCloud or gandalf's services, so the first paid run is Scott's tap.

## Built
- **hermes `ea3bff251`** (merge `0654433`)
  - `forge/rent/lora_train.py`: a SaladCloud card runs ostris/ai-toolkit on FLUX.2 Klein Base 4B (`arch flux2_klein_4b`,
    rank 16, lr 2e-4, 1200 steps, qfloat8).
  - It uses the same image, gateway and key as the clip runner. The group is named `hermes-clip-lora-<t>`, so
    `salad reap` covers it.
  - The card is deleted in `finally`, and it stops itself at 40 + 120 + 15 min. The job runs as a detached process,
    and its status is in `~/hermes-data/rent/lora-train/<id>/status.json`.
  - MCP tools: `lora_train` (no confirm = a $0 preview of the max cost; `confirm: true` = job key `lor:train-…`;
    `job: <key>` = progress) and `lora_train_stop`.
  - Klein LoRAs (`base flux2-klein-4b`) work on `local/flux2-klein-4b`, including together with reference pictures.
    A Klein LoRA is refused on SDXL, and the reverse.
  - Tests: `forge/rent/tests/test_lora_train.py`, `forge/projects/tests/test_lora_klein_20261208.py`.
- **hermes `20bea02`**: `python3 -m forge.rent.salad adult on|off` is the lane B switch. It was off, and there was no
  button for it.
- **ailab `f7310f3`** (merge `f4f156e`): `ailab/charlora.py` plus a 🧬 box in each character's look block on /charproj (① Set up):
  - 🧺 **Picture set** ($0): body views, anchor, and solo storyboards of this version, topped up to 20 with local Klein
    angles on a plain backdrop. Captions start with the trigger word (`cynthiachr`). ✕ drops a bad picture.
  - ✅ **Approve** asks Hermes for the $0 preview (GPU, $/h, max $).
  - ▶ **Train** takes two taps. The page polls every 20 s while it trains, and ⏹ Stop is there.
  - 🧪 **A/B** re-makes up to 4 beats with the LoRA, before and after side by side.
  - ☑️ **Use it in this project**: storyboard pictures of that character then ride with the LoRA and trigger word, and
    old ones are marked to re-make.
  - Files are in `~/hermes-data/ailab/character-loras/<cid>-v<n>/`. Tests: `tests/test_charlora.py`; char* + makers_chat
    83 passed.

## Unverified until the first run
- Whether ai-toolkit installs on the comfyui-api image's torch (2.8 / CUDA 12.8).
- Whether FLUX.2-klein-base-4B downloads with no Hugging Face token.
- Whether ai-toolkit reads a `.json` config with `type: diffusion_trainer`.
- Whether a Base-4B LoRA works on 4B Distilled (the 🧪 A/B shows it).
- Whether the Salad gateway takes an upload of about 5–15 MB.
- If the card fails, the error and the last log lines appear on the 🧬 box.

## Owed
```owed
systemctl --user restart hermes-mcp hermes-dashboard ailab
cd ~/hermes && python3 -m forge.rent.salad check
```
Scott's call, because Cynthia's project is 🔞 (lane B): `cd ~/hermes && python3 -m forge.rent.salad adult on`.
Then: /charproj → Cynthia desk test → ① Set up → 🎭 Cynthia → 🧬 🧺 Make the picture set → check it → ✅ Approve → ▶ Train
(about $0.20–0.45) → 🧪 A/B.
Touch test the 🧬 box on the Argus phone.

Continue: `continue character-lora from the 2026-12-08 handoff`

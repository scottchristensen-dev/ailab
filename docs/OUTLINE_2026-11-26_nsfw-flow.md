# OUTLINE 2026-11-26: 🔞 NSFW flow (one switch sets the whole pipeline)

**Scott (20:01):** "The attached image is the workflow for NSFW. I want flow to be set when the NSFW box is checked. Take your time to design this."

**The screenshot's stack:**
- an LLM writes the prompt (API);
- Flux GGUF makes the pictures in ComfyUI;
- Wan 2.2 image-to-video animates the best frames;
- finishing: FaceDetailer + Ultimate SD Upscale for stills, RIFE + upscale for video;
- all the NSFW work stays local.

**Status:** design only. No code, no downloads. Gate at the end.

---

## 1. What I checked (2026-11-26 evening)

### Already on gandalf

**The box he means**
- The only checkbox now is **🔓 uncensored only** (`artToggle`, on by default).
- It only filters the **writer model list** in the page. The server never sees it.
- Nothing changes the picture/video route when it's ticked.

**Writer (step 1)**
- ✅ Already works: uncensored API writers first (Venice), his words kept exactly.
- Character sheets / cast ✅ (R1, M2).

**Picture models**
- FLUX.2 Klein 4B fp8 ✅ (faces held from references, ~30 s).
- SDXL: Juggernaut, Pony V6, Illustrious, SDXL base ✅.
- Pose ControlNet ✅.

**Video models**
- Wan 2.2 **5B** is on disk, but it **crashed ComfyUI 27 s into a clip** on the 6 GB card (Motion Presets proof 4, 26 Nov).
- The **14B Rapid AIO adult-tuned Q4** graph is already written in Hermes (`comfy/video.py`).
- It is **🔒 locked** (your rule: off until you press Unlock) and **not downloaded**.
- It needs the **ComfyUI-GGUF** add-on (not installed).

**Finishing tools**
- ❌ none: no Impact Pack / FaceDetailer, no Ultimate SD Upscale, no frame interpolation, no upscale models.
- ComfyUI_IPAdapter_plus is installed.

**Other**
- 👁 Eyes (local qwen3.5:4b) can score pictures against the prompt ✅ (0 refusals on adult pictures, 25 Nov pilot).
- Disk: 159 GB free.

### Where the screenshot is wrong or out of date (checked on the web)

**"Wan 2.5 … check Civitai for NSFW workflows"**
- Wan 2.5 never shipped open weights. It is API-only.
- The last open Wan is **2.2** (2.5 / 2.6 / 2.7 / 3.0 are all closed).
- → Not usable locally. Dropped.

**"Flux … best anatomy" for NSFW**
- FLUX.2 Klein 4B (what we run) does **not know nudity**. It was left out of its training data.
- It needs an NSFW LoRA, and most of those are for Klein **9B** (non-commercial licence, too big for 6 GB unquantized).
- SDXL NSFW checkpoints draw it natively. **LUSTIFY!** is a photoreal SDXL NSFW checkpoint (no LoRAs needed, CreativeML OpenRAIL-M per its HF mirror).
- → Keyframes on **SDXL NSFW**. Klein stays for **face hold only** (the existing face pass works on the face area, not the body).

**"Wan 2.2 I2V on 6 GB with GGUF + lightx2v"**
- ✅ Real. Community workflows run Wan 2.2 14B I2V on 6 GB cards with GGUF quants, the ComfyUI-GGUF loader and 4-step lightx2v LoRAs.
- Claimed speed: ~1 s of video in under 5 min on an RTX 3050 6 GB.
- The Rapid AIO file we already planned has lightx2v baked in (4 steps).
- → Use it. Speed on the 2060 is **UNVERIFIED**; my guess is 15–25 min per 5 s clip.

**FaceDetailer / ADetailer**
- ✅ ComfyUI Impact Pack **plus the separate Impact Subpack** (for the face finder that uses face_yolov8m).

**RIFE**
- ✅ ComfyUI-Frame-Interpolation, node "RIFE VFI" (rife47/rife49 recommended).
- Wan renders at 16 fps, so ×2 gives 32 fps.

---

## 2. The flow when 🔞 NSFW is on

One switch per project. It sets every stage; each stage shows as a step card, so he sees exactly what ran.

```
🔞 NSFW ON
 1 ✍️ Writer      uncensored writer only (API, text only) → picture prompt + motion prompt,
                  written in each model's own style (sentences for LUSTIFY, tags for Pony/Illustrious)
 2 🖼 Keyframes   LOCAL only · LUSTIFY (photo) / Pony or Illustrious (anime) · ×4 candidates, $0
                  pose skeleton (Motion Presets) if there is one
 3 👁 Best frame  qwen3.5:4b scores each against the prompt → ⭐ best one (he can tap another)
 4 🎭 Faces       existing face pass (Klein + cast references on the face area only) → same people every time
 5 ✨ Finish       FaceDetailer (face_yolov8m) → Ultimate SD Upscale 2× (tiled for 6 GB)
 ── picture done ──
 6 🎬 Motion      LOCAL only · Wan 2.2 14B Rapid AIO Q4 (GGUF, 4 steps) from the ⭐ frame · 480p · ≤5 s
                  longer = chained clips from the last frame (already built for Motion Presets)
 7 ✨ Finish       RIFE ×2 (16→32 fps) → light upscale → ffmpeg join
```

### Rules while it's on
- **Nothing visual leaves gandalf.** No Venice / OpenRouter pictures or video, no hosted fallback. Only the writer is API, as in the screenshot.
- If a local stage fails, the run says what broke and 👉 the fix.
- **$0** for steps 2–7. The writer costs cents on the $2/day cap.
- **No text / watermark** negatives on every model (standing rule).
- **Adults only:** the cast's age ≥ 18 rule holds; prompts naming a minor are refused (existing guard).
- **Real people:** the consent rule from the asset library holds.
- **Turning it off** returns every stage to today's routes exactly.

### Where it applies
- 🖼 plain pictures and 🎬 video runs;
- 📖 Story stills/clips;
- 🏃 Motion Presets pictures/video;
- 🎬 Rebuild beats.

All of them call the same `nsfw_flow` settings, so there is one place to change it.

---

## 3. Downloads it needs

**Total ~19.5 GB.** Each item over 2 GB gets its own yes before downloading.

| Item | Size | Licence | Notes |
|---|---|---|---|
| ComfyUI-GGUF add-on | tiny | Apache-2.0 | needed for 14B |
| Wan 2.2 14B Rapid AIO NSFW Q4 | 11.6 GB | as labelled (merge) | 🔒 needs **your Unlock** |
| umt5 + wan 2.1 VAE | ~0.2 GB new | Apache-2.0 | umt5 already there |
| LUSTIFY! SDXL | ~6.5 GB | OpenRAIL-M (HF mirror) | Civitai or HF mirror |
| Impact Pack + Subpack + face_yolov8m | ~0.1 GB | GPL / AGPL (Subpack) | personal use fine; flag for client work |
| Ultimate SD Upscale add-on + RealESRGAN ×2 | ~0.07 GB | GPL / BSD | 4x-UltraSharp licence UNVERIFIED → RealESRGAN first |
| ComfyUI-Frame-Interpolation + rife49 | ~0.02 GB | MIT | |

---

## 4. Build modules (one session each, permission gate after N0)

**N0 Proof on gandalf (no UI)**
- Install the add-ons.
- Download 14B AIO + LUSTIFY (asks first).
- Three proofs:
  - (a) a 2 s Wan 14B clip from a picture: time, peak card memory, no crash;
  - (b) LUSTIFY ×4 → FaceDetailer → 2× upscale;
  - (c) RIFE ×2 on a clip.
- **Gate:** if (a) crashes or takes over 40 min per 5 s, video stays pan-and-zoom and you pick the next step.

**N1 Hermes graphs**
- `image_make`: LUSTIFY model row, `finish: true` (FaceDetailer + Ultimate SD Upscale), `n` candidates.
- `video_make`: 14B AIO run + `finish: true` (RIFE + upscale).
- Card slot respected. Licence rows added.

**N2 Lab 🔞 switch + flow**
- `ailab/nsfw.py`: one place holding the flow.
- The switch sits on the 🧩 Making line, saved per project.
- Routes: uncensored writer only; local NSFW models; best of 4 with 👁; face pass; finish; local 14B + RIFE; no hosted fallback.
- Step cards name every stage.

**N3 Wire it in**
- Story, Motion Presets, Rebuild, plain picture/video all read the switch.
- Settings: candidates (4), upscale (2×), RIFE (on).

**N4 Live proof + Argus touch test + handoff**
- One still and one 5 s clip end-to-end at $0.
- Checked by eye: no text, same faces, smooth motion.

---

## 5. UNVERIFIED until N0
- 14B AIO speed and stability on the 2060 (the 5B crashed; the cause is unknown: RAM, VRAM or a node).
- Ultimate SD Upscale tile size that fits 6 GB next to SDXL.
- LUSTIFY download route (Civitai token vs HF mirror) and the current version name.
- Impact Pack node names on this ComfyUI version.

**Sources** (checked 2026-11-26):
- docs.comfy.org Wan 2.2 and frame-interpolation pages;
- QuantStack Wan2.2-I2V-A14B-GGUF;
- lightx2v Wan2.2-Distill-Loras;
- Cordux ComfyUI-Wan2.2-workflow (6 GB);
- wan27.org / localaimaster.com (Wan 2.5+ closed);
- felycia flux2-guardrail-verification (Klein lacks nudity);
- civitai LUSTIFY 573152;
- ltdrdata Impact Pack / Subpack;
- Fannovel16 ComfyUI-Frame-Interpolation.

**Continue phrase:** `continue NSFW flow from the 2026-11-26 outline — N0`

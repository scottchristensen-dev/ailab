# HANDOFF 2026-11-26: 🔞 NSFW flow N0 (built, run on gandalf owed)

**Gate (Scott 20:07):**
- **A1** a new 🔞 NSFW switch on the 🧩 Making line, per project;
- **B2** when a local step fails, offer Venice with a price card and a tap;
- **C1** unlock Wan 14B adult-tuned;
- **D1+D2** LUSTIFY + a Klein LoRA slot;
- **E** up to 8 candidates, 4 by default.

Design: `docs/OUTLINE_2026-11-26_nsfw-flow.md`.

## Shipped: Hermes `5de1fc8c`
- `forge/studios/comfy/finish.py`:
  - **still** = [SDXL generate or LoadImage] → (LoRA slot) → FaceDetailer (face_yolov8m) → Ultimate SD Upscale 2× (512 tiles) → SaveImage;
  - **video** = LoadVideo → GetVideoComponents → RIFE VFI ×2 (rife49) → CreateVideo (fps×2) → SaveVideo.
  - Every custom node is filled from ComfyUI's own `/object_info` defaults.
  - `missing()` names any absent add-on.
- `models.py`: `lustify-sdxl` (CivitAI 573152, version ENDGAME id 1094291; fetch checks the size). Licence row `lustify-sdxl` (licence = UNKNOWN until the Civitai page is read).
- `install_nsfw.sh`:
  - add-ons: ComfyUI-GGUF, Impact Pack + Subpack, Ultimate SD Upscale, Frame Interpolation;
  - small models: face_yolov8m, RealESRGAN ×2;
  - asks before LUSTIFY (6.5 GB) and Wan 14B AIO (11.6 GB, via install_video.sh). `--yes` skips the questions.
- `nsfw_proof.sh` / `nsfw_proof.py`:
  - (b) LUSTIFY ×4 → face → 2×;
  - (a) a Wan 14B 2 s clip from still 1 (video_proof.sh, with the crash diagnostics);
  - (c) RIFE ×2 on that clip.
  - Report: `~/hermes-data/_scratch/nsfw_proof/report.txt`.
- Tests: `test_comfy_finish.py` 5 new. `test_comfy` and `test_mcp_images_local` updated for the 6th local model.
- **Depends on uncommitted local-video files** (on disk, another project's): `comfy/video.py`, `install_video.sh`, `video_proof.sh`.

## D2 finding (web, 2026-11-26)
- No NSFW LoRA for **Klein 4B** was found. The ones published are for **Klein 9B**, and a 9B LoRA won't load on 4B (different model sizes).
- The LoRA slot is in the still graph. Drop a 4B LoRA in `models/loras` and N2 offers it.
- Klein 9B (non-commercial licence, GGUF Q4 ~5–6 GB) on the 6 GB card = UNVERIFIED. It's a separate download decision.

## Run on gandalf
```bash
bash ~/hermes/forge/studios/comfy/install_nsfw.sh          # answers y to LUSTIFY + Wan 14B
systemctl --user restart hermes-comfy
bash ~/hermes/forge/studios/comfy/nsfw_proof.sh
```
Then: Lab ⚙️ Settings → 🎬 Video paths → **🔓 Unlock** the 14B row (Scott C1; the lock stays a button by his rule).

## Gate after N0
- Paste the last 25 lines of the report.
- If the 14B clip crashes, or takes over 40 min per 5 s: video stays pan-and-zoom, and Scott picks the next step.
- Otherwise N1 (Hermes `image_make`/`video_make` finish options) → N2 (Lab 🔞 switch) → N3 → N4.

## Not run here
The shell can't reach the GPU, ComfyUI or the internet on gandalf.

Continue: `continue NSFW flow from the 2026-11-26 N0 handoff — read the proof report`

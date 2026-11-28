# HANDOFF 2026-11-28 — mage M7: batches through Kairos, ⚡ quick look → 🎨 remake, contact sheet; Illustrious → full

Scott 02:56 "1+2+3 approved". Prior: ailab `75683d0` (M5 LoRAs→full, medium tags, sent prompt).

## 3 · Fast vs full test (ComfyUI direct, seed 1234, no LoRAs)
- **Illustrious ⚡:** cracked, patchy skies, garbled signs, cluttered rooms. A close-up face was fine (kept the freckles that full lost). **🎨 clean.**
- **Juggernaut ⚡ ≈ 🎨**, no texture. The problem is Illustrious + the Hyper-SDXL 8-step LoRA.
- Card time on gandalf: ⚡ 16–25 s, 🎨 33–38 s (**+~12 s**). Outputs `speedab_*` in ComfyUI output. Finding `m7-fast-vs-full-by-model`.
- **Acted:** local Illustrious pictures run 🎨 full (one Steps line says why) unless the batch is a ⚡ quick look. Photo models keep his ⚡ setting. Pony is UNTESTED (still follows his setting).

## M7 built — NOT committed, NOT live
**Hermes** (backups `~/hermes-forge/builds/backups/mage-M7-2026-11-28/`)
- `image_make` takes `lane` (1 | 3) + `queue_title`; `CardSlot(lane=…)` opens the Kairos ticket at that lane → 🎛 tiles show on ⏳ as **P3 "🎛 Lab batch 3 of 10"**; everything else stays P1. test_k2 +1; broker + image + server tests 121 pass.

**AI Lab**
- `batch.py`: `seed0` per batch (tile k = seed0 + k, saved on each tile); `tile_args` (seed, lane 3, "k of n"); **resume** skips tiles already made; `quick` (⚡ look, LoRAs or not); `remake` = ticked tiles' exact sent prompt + seed + model at 🎨 full, no writer; items keep `seed/model/speed/sent`; `local_speed` + `estimate(..., local, speed)` = **$0-ish + time** (PER_S ⚡ 40 / 🎨 55 Lab seconds); `contact_sheet()` (PIL, numbered tiles → `pictures/*-contact-sheet.jpg`); view has `quick/remake/sheet_path`; `norm` safe to run twice.
- `picture.py`: tile args into image_make; remake path (no writer, no tag writer, exact prompt/seed, full, its model only); ⚡ quick skips the M5 LoRA→full rule; Illustrious → full; pic keeps `seed/speed`.
- `server.py`: `_pic_local()` used by the estimate **and** the start-time cap check (local batches no longer refused at Venice prices; Hermes's own daily cap still guards any paid fallback); `POST /api/batch/sheet`.
- `web/index.html`: batch row **⚡ Quick look first** box + "🏠 on gandalf · 10 pictures · about 9 min at 🎨 full · $0"; grid: ☑ per picture tile (kept across redraws), **✅ Accept N picked**, **🎨 Remake N at full** (only for ⚡ local tiles), **🖼 Contact sheet** + 🖼 Last sheet; ⚡/🎨 mark on each tile. JS `node --check` OK.
- Tests: `tests/test_batch_m7.py` (new) + test_batch / test_local_route updated. **ailab suite 1110 pass** (1 deselected: `test_now::test_page_thumbnails_need_no_blob_urls`, 🛠 Improve page, not this work).

## Not verified
- **M7.5 live owed:** 10 pictures, 2 LoRAs, ⚡ quick → tick 3 → 🎨 remake; restart the Lab halfway → ▶ Resume keeps made tiles; contact sheet; ✅ Accept picked; ⏳ chip shows "🎛 Lab batch k of n" at P3. **Argus touch test** of the ticks and the quick box.
- Estimate speed doesn't know the model yet: an Illustrious batch with no LoRAs says ⚡ but runs 🎨 (~15 s more per picture than shown).
- Task inbox: `TASK-0001_hygiene-review` flags `ailab/pose_copy.py` as a backup — **false alarm**, it's a live module (imported by picture.py). Not closed (this shell can't move files).

## To go live (gandalf) — stage only these
```
cd ~/hermes && git add forge/projects/mcp_server.py forge/projects/mcp_images.py forge/studios/comfy/local.py forge/broker/tests/test_k2.py && git commit -m "image_make: lane + queue_title → Kairos P3 for Lab batch tiles (mage M7)" && cd ~/ailab && git add ailab/batch.py ailab/picture.py ailab/server.py ailab/web/index.html tests/test_batch.py tests/test_local_route.py tests/test_batch_m7.py && git commit -m "batch: seeds, resume, quick look + remake at full, contact sheet, local time estimate; Illustrious full (mage M7)" && git add docs/HANDOFF_2026-11-28_mage-M7-queue.md && git commit -m "docs: M7 handoff" && systemctl --user restart hermes-mcp && ~/hermes/scripts/safe_restart.sh ailab
cd ~/hermes/dist/hermes-local && python3 -c "from pathlib import Path; from hermes_local.config import load_config; from hermes_local.forge import Forge; Forge(load_config()).complete_task(Path.home()/'hermes-forge/tasks/ailab/TASK-0001_hygiene-review.json','DEFERRED',{'resolution_note':'false alarm: pose_copy.py is a live module (copy a pose), imported by picture.py'})"
```
(Second line closes the false-alarm task; checked the names `load_config` / `Forge.complete_task` in the code, not run.)

```craft
kind: picture
when: local Illustrious (anime) picture, any scene wider than a face
do: Use 🎨 full steps. The ⚡ Hyper-SDXL 8-step LoRA cracks skies, signs and busy rooms on Illustrious; on Juggernaut it looks the same as full. A face close-up is fine at ⚡.
why: 2026-11-28 seed 1234, 4 Illustrious + 2 Juggernaut prompts, ⚡ vs 🎨: Illustrious ⚡ patchy clouds + garbled signs; Juggernaut ⚡ ≈ 🎨; +12 s per picture.
```

## M7.6 — estimate knows the model (night work order)
`batch.local_speed()` / the estimate ignore the model: an Illustrious batch with no LoRAs shows ⚡ but runs 🎨. Fix: when `picture_route.first()` is local and the Look/style routes to Illustrious (use `picture_route.kind()` → "anime" → the first ready local anime model), report 🎨 full and 55 s per picture unless `quick`. Server passes the project's Look (`styles.project_look`). Add tests in `tests/test_batch_m7.py`. Do not change picture.py behaviour.

```night
{"module": "M7.6", "prompt_file": "docs/HANDOFF_2026-11-28_mage-M7-queue.md", "prompt_anchor": "## M7.6",
 "acceptance": [
  {"check": "M7 + batch tests pass", "cmd": "python3 -m pytest -q tests/test_batch_m7.py tests/test_batch.py tests/test_local_route.py", "expect": "exit 0"},
  {"check": "an anime estimate says full", "cmd": "python3 -m pytest -q tests/test_batch_m7.py -k anime_estimate", "expect": "contains: passed"}]}
```

Continue: `continue mage lessons from the 2026-11-28 M7 handoff`

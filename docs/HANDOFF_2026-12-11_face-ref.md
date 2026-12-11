# HANDOFF 2026-12-11 — 🎭 face + body for 🔞 characters (mage.space method) + touch-test fix

Scott's pick "1" after the mage.space research: cloud now, local next.

## What mage.space does (research, 2026-12-11)
- Characters = one saved face picture, no LoRA; works only on big multi-reference models (Mango, Seedream, Nano Banana…).
- **The body is NOT taken from the face picture** — their docs say to add a full-body picture as a second reference.
- Their own models are "fine-tuned for creative freedom" (method never published — base of Mango UNVERIFIED).
- Their tips: face ≥ ~⅕ of the frame; front or ¾ face, even light; a trained LoRA is still best for high volume.

## Done
- **Touch test (ailab `5e19108`):** the 12-11 run's 🎨 tap hit Chrome's address bar (header at css y≈20, measured from
  the WebView bottom). Header taps now scroll to top and measure from the WebView top; a toolbar hit → Back + carry on;
  each screen runs on its own; privacy put back after 🔞.
- **Hermes (`f13041fdd`):** `image_make finish_face_ref` — ReActor (inswapper_128) puts the face on before FaceDetailer
  + upscale. Guard: the face must be under `<hermes-data>/assets` (a library character), never an outside photo.
  `install_nsfw.sh` adds the Codeberg ReActor build (the GitHub build refuses 18+ — UNVERIFIED which build is current).
- **Lab:** Desk 🔞 + a character:
  - 🔒 Private → `venice/qwen-edit-uncensored` with picture 1 = face (anchor), picture 2 = front body view (~$0.04 each,
    price UNVERIFIED), local LUSTIFY if it refuses.
  - 🏠 Local → LUSTIFY draws, **✨ Finish** swaps the character's own face in, then face fix + 2×.
  - 🔞 Adult /charproj storyboards unchanged: Klein, never leave gandalf (existing rule + test).
- Tests: test_nsfw_flow 10, makers/charstory/charclips/picture/front door 134 pass; hermes finish 11 + guard 3.

## UNVERIFIED
- ReActor on gandalf (insightface build may need `sudo apt install build-essential python3-dev`).
- Whether inswapper's 128 px face holds up on LUSTIFY full-body shots (Mage's ⅕-of-frame rule applies here too).

## Owed on gandalf
```owed
systemctl --user restart hermes-mcp hermes-dashboard ailab
python3 ~/ailab/tools/lab_week_touch.py
python3 ~/hermes/scripts/wt.py drop hermes face-ref --kind cowork
python3 ~/hermes/scripts/wt.py drop ailab face-ref --kind cowork
```
Typed by Scott (asks before big downloads; LUSTIFY + Wan already there are skipped):
`bash ~/hermes/forge/studios/comfy/install_nsfw.sh` then `systemctl --user restart hermes-comfy`.

Open choice for Scott: should 🔞 Adult character-project storyboards also use the face + body route (cloud in 🔒, or
LUSTIFY + face swap locally) instead of Klein?

```craft
kind: picture
when: an adult picture of a library character
do: two references — the face (anchor portrait) and a front body view; locally LUSTIFY draws, then swap the face at finish
why: mage.space docs — a portrait fixes the face but not body proportions; add a full-body reference (researched 2026-12-11)
```

Continue: `continue 🎭 face + body from the 2026-12-11 face-ref handoff — first live run`

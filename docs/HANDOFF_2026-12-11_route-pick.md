# HANDOFF 2026-12-11 — 🎭 face + body vs 🧍 Klein choice, 14B unlock on the Desk, swap installer

Scott: "Give the option to use face+body vs Klein during the process. No 'lab settings' could be found in UI."

## Done
- **Choice, three places:** Desk 🔞 panel (default for every picture with a character) · ↻ "… instead" on every
  candidate set (redo the other way) · 🔞 /charproj storyboard chips (per project, Klein default — the old rule).
  `picture_make route=facebody|klein`, `nsfw.json char_route`, project `pic_route`.
- **🔓 Unlock 14B on the Desk 🔞 panel.** It only lived in ☰ → Older screens → 🧪 Workbench → ⚙️ → 🎬 Video paths.
- **Bug fixed:** Hermes marks the 14B locked in code and never clears it, so the 🔞 flow could never pick it even
  after Unlock. The Lab's own unlock now frees it (`nsfw.unlocked_models`).
- **Swap installer (hermes):** ReActor (Codeberg, no nudity check) is in place; **insightface is not** — it compiles and
  sudo is refused in the Agora Terminal (NoNewPrivileges, by design). Script now says where to run apt and prints
  "🎭 face swap: ready / NOT ready". ✨ Finish works without it and says "finished without the character's face".
- Tests: ailab nsfw/makers/charstory 48 + 140 wider; hermes finish/guard/local 39.

## Scott, in a desktop terminal (🖥 Remote screen, not Agora Terminal)
`sudo apt install build-essential python3.12-dev` then `bash ~/hermes/forge/studios/comfy/install_nsfw.sh` and look for
"🎭 face swap: ready", then `systemctl --user restart hermes-comfy`.

## Owed on gandalf
```owed
systemctl --user restart hermes-mcp hermes-dashboard ailab
python3 ~/hermes/scripts/wt.py drop hermes swap-install --kind cowork
python3 ~/hermes/scripts/wt.py drop ailab route-pick --kind cowork
```

Continue: `continue 🎭 face + body from the 2026-12-11 route-pick handoff — first live run`

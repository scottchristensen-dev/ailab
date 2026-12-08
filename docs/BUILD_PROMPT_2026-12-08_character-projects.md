# BUILD PROMPT — ✨ Improve everywhere · character drafts/versions · 🎬 Work with character (2026-12-08)

Scott's words: AI-improve button on every prompt box; after a character is built → save or adjust/change; once saved →
"work with character": a project of its own, add other characters, plan + produce sequenced image/video work (clothing,
movements, tattoos, accessories, scene type/mood, story beats) for desk buddy, video game and social/YouTube videos.
**Standing UI rule:** spaces are well organized, options and menus clearly labeled, and every menu is paired with a
real-time display of the current options and choices.

Rules carried in: bare-body first creation (scars ok; tan lines/tattoos/piercings/underwear/clothing/accessories =
later add-ons) · prompt rewrite is optional and he approves it · invented adults only, never a childlike look ·
storyboard before money · nothing merges without ✅. Token standard: short report, skip work already done.

## Modules
1. **M1 — ✨ Improve + drafts/versions** (this session).
   - ✨ one shared button (`ailab/web/improve.js`) on every box marked `data-improve="<kind>"` (character · image · video ·
     text · build). Tap → side-by-side **Your words | ✨ Improved** with added words highlighted, "⏸ set aside for later",
     "removed (looked too young)", and ✅ Use this · ↩ Keep mine · 🔁 Try again. Uses `/api/agent/rephrase mode=prompt`
     (uncensored writers first, learns from kept/tossed). New `character` kind: bare-body rules, height → proportion
     words, typo fixes; output re-filtered by `makers_chat.split_add_ons` + an adult-look filter. Tag-style prompts when the
     target model is Illustrious/Pony.
   - Hermes cast: `status` draft/saved (old cards = saved), `version`, `versions[]`; `cast_state {id, action: save |
     discard | snapshot | restore, version}`; `cast_list` hides drafts unless `drafts=true`; `cast_pin` records the version.
   - Desk: New character makes a **📝 Draft**; character panel shows status strip (📝 Draft · v1 / ✅ Saved · v2) with
     ✅ Save to library · 🔁 Remake with changes (form prefilled, keeps id, old pictures kept as v1) · 🗑 Discard (2 taps) ·
     🕘 Versions (↩ use this one). New character form gets a live **"What will be made"** card.
2. **M2 — 🎬 Work with character page:** cast (+ add characters, version-pinned), output targets (🎭 desk buddy · 🎮 game ·
   ▶️ YouTube 16:9 · 📱 social 9:16), Genre / Mood / Rating as separate menus (rating routes models, privacy, where it may
   be published), per-character project look + continuity sheet (closet add-ons: clothes, tattoos w/ placement,
   piercings, accessories, tan lines). Live summary panel beside every menu.
3. **M3 — Story + beats:** wire 📖 story.py (bible → outline → shot list) + 🎬 scene.py crew interview; mood per beat;
   🎞 storyboard pictures first.
4. **M4 — Shots → clips:** 🏃 timeline motions, Kairos queue, time + $ estimate before start, multi-character handling.
5. **M5 — Exports:** desk buddy loop (Eidolon, alpha, seamless) · game sprite sheet / Godot pack · video assembly with
   audio (voice/music/SFX switches from rebuild) → Quick Cut → Publishing (rating-gated).
6. **M6 — Character LoRA (research first):** can gandalf's card train one, time, vs reference pictures.

## M1 acceptance
- ✨ on: Desk main box, New character looks + body notes, cutaway box, wardrobe/garment boxes on the Desk.
- character improve never returns add-ons or youthful words; set-aside list shown; nothing runs until ✅ Use this.
- New character → draft (not in cast_list); Save → listed; Remake keeps id, version +1, v1 pictures restorable; Discard hides.
- Tests: hermes test_mcp_cast + new; ailab test_makers_chat + new server/improve test; Argus touch test of ✨ + strip.

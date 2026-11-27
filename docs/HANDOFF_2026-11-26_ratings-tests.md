# HANDOFF 2026-11-26 — AI Lab ratings: live checks + picture battery

Follows `HANDOFF_2026-11-25_ratings-accept-pool.md` (rounds 5–6).

## Shipped
- ailab `ad5f042` 👉 `#yours=ratings` glowing walk → Scott ran it: 🎬 Video from it uses the 🖼 Start from — **confirmed live**.
- ailab `94b99a5` 👤 Who photos give face + hair only when his words name clothes or an action (`refs.WHO_WORDS`, `who_words_needed`). 786 tests pass.
- hermes `65e0c0c8` who_stack probe · `7ad679cb` lab_battery (11 pictures, $0, local Klein, labelled sheets).

## Battery results (`~/hermes-data/assets/_probe/battery-2026-11-26-0741/`, judged by eye)
- **T1 face-only line:** plain and WITH line both wore the yellow raincoat and read the book (2 seeds). Clear clothes/action words already beat the photos; the line costs nothing and dropped the photo's coffee cup in one seed. Kept.
- **T2 photo count:** 0 photos = a stranger (glasses, thin face) → the photos really carry her face. 3 photos looks more like her (fuller face) than 1. Stacking stays.
- **T3 edit at 1 MP on the 6 GB card:** works, 38–56 s. Face and pose kept exactly; beach background clean; "red dress" → red top (close-up framing). Hermes `cd0f349d` 1 MP = **verified**.
- **T4 action:** "running on a beach" won over the photos' poses (full body, mid-stride). Clothes came from the photos (words named none) — expected.
- **Leak that survives the line:** sunglasses on her head (from photo b) show up in T1 s2, T2 3-photos, T4 both. Props in a Who photo ride along.
- who_stack judge (95 for all) is useless; the battery uses eye-judged sheets.

```craft
kind: picture
when: picking 👤 Who photos for a person (local FLUX.2 Klein)
do: use 2–3 clear face photos with no hats, sunglasses or props on the head; name the clothes and action in the words
why: battery 2026-11-26 — 3 photos held her face better than 1 and words-only drew a stranger, but the sunglasses on her head in one photo appeared in 4 of 9 Who pictures even with the face-only line; named clothes and actions always won
```

## 🕶 Props warning (Scott pick 1) — live
- ailab `efef146` check + card/Steps warning · `b590269` (other session's commit) carries the `#yours=props` walk · `f36e51d` fix: the out-of-run check never ran (stand-in run had no save(); picture.stage raised inside eyes.ask, swallowed) → `refs.Look`, page-load self-heal, failed looks shown.
- Live 09:30: b.jpg as 👤 Who → card "⚠️ 🕶 sunglasses or glasses in this photo may show up" ✅.
- Scott's run "Mara at a night market holding a paper lantern with a no facial accessories on" (flux2-klein-4b, 1 Who photo): **no sunglasses** ✅, lantern + looking up ✅, black floral dress carried from b.jpg (no clothes named — expected).
- **New finding:** Look chips (Charcoal · God rays · Serene · Rim light) did not show — the picture came out photo-like. With a 👤 Who photo on Klein, the photo's look beat the Look medium. Not fixed yet.
- Face with 1 photo is only fair (battery: 3 photos > 1).

## 🎨 Drawn Look — battery T5 + fix
- T5 (`~/hermes-data/assets/_probe/battery-2026-11-26-0939/`, hermes `739f3486`): 3 Who photos + Charcoal / Watercolor / Anime, as the Lab sends today vs style first, + no-photo control → **all six carried the style strongly**; today ≈ style first. So the Who photos are NOT what lost the Look.
- The 09:10 run (no photo, sdxl-base) was photo-like too → suspect the writer's added detail (photo phrases). The prompt Lab built was right ("charcoal drawing" in, "photograph" in the negative). The 👁 asked one loose look question and scored 100%.
- ailab `2e575e7`: drawn Look → whole writer phrases with photo words dropped (`looks.strip_photo_words`, recorded on the Steps); medium first ("A charcoal drawing — the whole picture is a charcoal drawing, not a photograph.") when a photo reference rides; 👁 adds "Is this picture a charcoal drawing, and not a photograph?". 806 tests pass.
- ailab `8167fb5` `#yours=look` walk (✕ the Start from → ▶ Start). **Live check pending.**
- UNVERIFIED: that the writer really added photo phrases (run log is in ~/.config/ailab, not shared).

```craft
kind: picture
when: a drawn Look (Charcoal, Watercolor, Anime…) and a writer model adds detail
do: keep photo words (photorealistic, 35mm, bokeh, DSLR, shot on…) out of the detail; say the medium first when a photo reference is sent
why: live 2026-11-26 — Charcoal came out photo-like twice (with and without a Who photo) while battery T5, with no writer, kept charcoal/watercolor/anime in all six pictures
```

## 🖼 Picture guard (Scott pick 1, 19:35)
- Phone 19:27: project x, chips 📝 Text + 🔧 Edit existing + 🖼 Image, a build prompt in the box → `picture_mode` is off when 🔧 (`edit` is in PAGE_TYPES) → dolphin3:8b coding agent, 24 steps, "Audit → GATE".
- ailab `483b400`: ▶ Start with 🖼 + 🔧 → card "🖼 + 🔧 Edit existing = a code job…" · 🖼 Just make the picture ⭐ (glows; drops 🔧 for the project) · 🔧 No — edit files · ✖. `picture_words` now treats 2+ build-prompt markers (ALREADY DONE, Skip what's done, GATE, permission gate, Module N…) as a build prompt and keeps the first plain sentence (or Idea/Picture/Make line, or title) + Look/Scene lines; Steps line "🧱 That was a build prompt — the picture uses only: …". Headless 393 px: guard → chips ['image'] → start sent as a picture. 813 tests pass.
- Live check pending (also verifies the drawn-Look fix `2e575e7`).

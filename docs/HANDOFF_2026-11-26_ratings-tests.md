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

```craft
kind: picture
when: a 👤 Who photo goes to local FLUX.2 Klein together with a drawn Look (Charcoal, Watercolor, Anime…)
do: expect a photo-like result; the reference's photo look beats the Look medium words
why: live 2026-11-26 09:31 test-3 — Look Charcoal + God rays + 1 Who photo → a photo-real night-market picture, no charcoal at all
```

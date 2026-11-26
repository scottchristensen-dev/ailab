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

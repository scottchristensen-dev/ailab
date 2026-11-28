# HANDOFF 2026-11-27 — mage lessons M1: 🏷 @name characters

Scott 11:05 "Proceed" on `claude/OUTLINE_2026-11-27_mage-lessons.md` (recommended order, M1 first).

## Built (ailab — NOT committed, NOT restarted)
- `ailab/handles.py` (new): `find` / `plain` / `resolve` (Hermes `cast_list`, `cast_get` only when a card lacks brief or anchor; cached per run; ≤ 3 characters) / `refs` / `who_line` / `apply` / `why`. E-mails don't count as handles. Hermes down or offline → old path, silent.
- `picture.py`: @ resolved at the start, words go on with the @ dropped; after 🎬 scene.apply the cards' look words go right after Scott's words; Steps line `🏷 @Mara — their character pictures lead the references` or `no saved character called @Zed (⭐ Make a character first)`.
- `refs.py` `for_run`: @named anchors lead, then 🎬 Production leads, then the 📌 strip (≤ 4).
- `video.py`: same @ handling; look words ride in the first-frame and clip prompts. **No reference picture for video** (makers.make_picture sends none) — words only.
- `web/index.html`: 📇 Characters → open a card → `🏷 @Name` button copies the handle (spaces removed; matching ignores spaces/case).
- `tests/test_handles.py` (new, 9 tests).

## Tests (Cowork VM, not gandalf)
handles + picture + refs + scene + cast + video_look + local_video + long_clips + server: **all pass**.
Pre-existing, not from this change (same failures with HEAD picture.py/refs.py): `test_local_route.py` 22 fail, `test_tag_prompt.py` 21 fail — `IndexError` on an empty route list in this VM (likely no local picture service / config here). Check on gandalf.

## To go live (gandalf)
```
cd ~/ailab
git add ailab/handles.py ailab/picture.py ailab/refs.py ailab/video.py ailab/web/index.html tests/test_handles.py
git commit -m "handles: 🏷 @name characters in picture/video prompts (mage M1)"
systemctl --user restart ailab
```
Live check: 📇 Characters → a card → 🏷 copy → 🖼 `@Name on a rainy street` → Steps shows 🏷 line, picture keeps the face.

## Next
M2 Edit a picture (mask inpaint / refine / outfit swap) needs Hermes-side ComfyUI workflows — **~/hermes is not connected to this session**; add it before M2.

Continue: `continue mage lessons M2 for AI Lab from the 2026-11-27 M1 handoff`

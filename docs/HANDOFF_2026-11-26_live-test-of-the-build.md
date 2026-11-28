# Handoff — live test of the 🔨 Build path · 2026-11-26

**Before:** `docs/HANDOFF_2026-11-26_improve-the-lab.md`
**Continue line (last line of this file).**

## What Scott asked
Live test of the 🔨 Build path. One tiny change only: on the 🧪 probe button, the tooltip
"Test that it answers" becomes "🧪 Test that this model answers". Nothing else.

## Plan (2 lines)
1. In `ailab/web/improve.html` change the one `title:` string on the 🧪 probe tile.
2. Prove it: old text 0 hits, new text 1 hit, the page's inline script still parses.

## What changed
- `ailab/web/improve.html` line 349 — 🧪 probe tooltip now
  `"🧪 Test that this model answers"` (was `"Test that it answers"`).
  Sent as a proposal **20261126-092151-002822**; **not live until Scott taps ✅**.
- This handoff file.

## What is proven (in my copy, before Scott's ✅)
- `grep -c 'Test that it answers'` → **0**
- `grep -c 'Test that this model answers'` → **1** (line 349)
- exactly one 🧪 in the changed title (no double emoji)
- both inline `<script>` blocks of the page pass `node --check` → **PARSE_OK**
- nothing else in the file was touched (single-string edit, exact-match anchor)

## What is left
- Scott taps ✅ on proposal **20261126-092151-002822**; the 🛡 Guard proves, saves a copy and applies it.
- After his ✅: check the 🧪 chip on the phone and on desktop. A `title:` tooltip is
  **invisible on a phone** (long-press may or may not show it) — if Scott needs the wording
  readable on the phone, the next module is to mirror it into visible small text.
- Commit: `ailab/web/improve.html` + `docs/HANDOFF_2026-11-26_live-test-of-the-build.md`,
  named paths only, one category (docs+one-line UI copy).

```night
module: "live-test-of-the-build — probe tooltip wording"
prompt_file: "docs/HANDOFF_2026-11-26_live-test-of-the-build.md"
acceptance:
  - "🧪 tile tooltip reads '🧪 Test that this model answers' on the Lab's improve page"
  - "no other string on the page changed"
```

```craft
- A tooltip (title:) is invisible on a phone. When a wording change matters to Scott on a
  phone, say so and consider repeating it in the visible small text, not only the tooltip.
- Editing a pulled copy: use the shortest unique anchor string; a long multi-attribute
  `find` can miss on quote/emoji escaping. Shortest exact fragment wins.
- `/tmp` on gandalf's card is READ-ONLY (EROFS) for `node --check` temp files — write the
  temp `.js` inside the project folder and delete it after.
```

continue: continue live-test-of-the-build from the 2026-11-26 handoff

# HANDOFF 2026-11-30 — selfbuild touch test rerun (owed from phase 6)

**Result:** `tools/selfbuild_touch.py` **31/31** on Argus (round ran, $0, built nothing). Pictures: ~/hermes-data/_tmp/touch-selfbuild/.

## Fixes (test tools only — the /selfbuild page was fine)
- `guided_touch.py`: `HINT` (default 8850). ev()/shot() always hit the AI Lab tab, so Hermes-page tests (8780) read the wrong tab ("no picture", `#msg` null). `selfbuild_touch.py` + `research_touch.py` set `GT.HINT = "8780"`.
- `selfbuild_touch.py`: teach-card check reads textContent (5 cards folded in ▸ more); 🔁 Run a round tapped where hermes-nav puts it — bar copy, or ⋯ More at phone width (page #round is hidden by the bar).
- `hx_touch.flip_theme`: closes ⋯ More with the bar's own toggle; pulling the class off made the next More tap close it.

## Open
- research_touch.py had the same 8780/8850 bug — earlier results may be from the wrong tab. Rerun: `python3 ~/ailab/tools/research_touch.py`
- `hermes-lifebots-touch.{service,timer}` never installed: `cp hermes-lifebots.*` does not match `hermes-lifebots-touch.*`. Only needed if research_touch should run by itself.

Continue: `continue master consolidation from the 2026-11-29 MASTER v2 — research_touch rerun`

## 06:30 — research_touch rerun: 38/38
`HX.tap_slot(text, page_sel, label)` (hx_touch) taps a page button wherever hermes-nav put it (bar / ⋯ More); research_touch
uses it for ← All bots. "at least one bot" now prints the count (it printed the "none yet" hint even on pass).
Both phase-6 touch tests are green: selfbuild 31/31 · research 38/38.

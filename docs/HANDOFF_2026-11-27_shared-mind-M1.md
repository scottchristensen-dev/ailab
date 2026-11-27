# HANDOFF 2026-11-27 — 🧠 shared Mind, M0 + M1 (Lab core)

Outline + locked decisions (A1 · B1 · C1): `~/hermes/docs/OUTLINE_2026-11-27_shared-mind.md` (also in the Project docs).
Scott's go for M1: 02:22.

## Built (M1, `~/ailab`)
- **`ailab/mind.py`** — one call, `mind.context(portal, ask, project, aud)` → two blocks:
  - **always** (same bytes all session): 📜 constitution · preferences · standing rules · 🗂 index of every other subject
  - **task**: what fits the ask (project rules, lab-picks, single fitting lines, craft lessons)
- **Who is asking (C1):** a model on gandalf gets everything and may open a whole subject. A hosted model gets
  constitution + preferences + standing rules + only fitting lines — no profile, no index, no whole subject, never a
  line the sensitive filter flags. An unknown caller is treated as hosted.
- **📜 Constitution:** ✨ proposes never / always / must lines from his existing rules. A line is saved only on his ✅
  (as his own `[scott]` line in the `constitution` subject, undo-able). ✗ = never asked again.
- **Portals switched:** Lab agent (+ new step `{"action":"memory","open":"NAME"}`), Ask models, Lab chat (lab brain).
- **Routes:** `GET /api/mind?ask=&project=&portal=&audience=local|cloud` · `GET /api/mind?open=NAME` ·
  `POST /api/mind/propose` · `POST /api/mind/decide {id, ok, text?}`. Memory flag off → off.
- **Matching (`memory.py`):** endings trimmed (restarts → restart), 3-letter words count as whole words (cap ≠ capture),
  one rare word is enough (Pidima), a task word in the subject's name adds a point.
- **🧠 Memory page:** 📜 Hard rules card (✅ / ✗ per proposed line, ✨ Suggest) + 🗂 "What every chat sees first".

## Proven
- `python3 -m unittest discover -s tests` → 826 run, 825 OK. The 1 failure (`test_labchat … --add-dir`) is the Cowork
  sandbox only: it has no `~/hermes` folder. Not touched by this build. **UNVERIFIED on gandalf** — expect 826 OK.
- `tests/test_mind.py` 13 OK (always block fixed bytes, hosted gets less, sensitive line never to hosted, tap-only constitution, routes).
- Baseline `~/hermes/tools/mind/baseline.py` on the scratch copy (Claude export + 3 CLAUDE.md): **17/20 → 20/20**.
  The 3 fixes were tuned on those 3 misses — the number on the real store is still unknown.
- Real HTTP against a scratch Lab: local 5,029 letters always + 8 index rows; hosted 3,384 letters, no profile; propose 17 lines.
- Page script passes `node --check`.

## Not proven
- **Real memory** (`~/.config/ailab/memory`) was never read — folder access was refused.
- **No browser or phone look at the new cards.** Argus touch test owed.
- A hosted Lab agent now gets **less** than before (no whole profile / whole matched subjects). Watch the first runs.

## Not changed
- Prompt builder still calls `memory.for_context` directly (not on the approved list).
- Lab chat's Claude Code brain still knows Scott only through CLAUDE.md.
- Another session's `ailab/web/improve.html` edit was left alone.

## Owed on gandalf (one line)
`cd ~/ailab && python3 -m unittest discover -s tests 2>&1 | tail -3; AILAB_NO_OPEN=1 bash tools/ailab-open.sh; cd ~/hermes && python3 tools/mind/baseline.py`
Then 🧠 Memory → 📜 Hard rules → ✨ → ✅ / ✗ each line → Argus touch test of the two new cards.

## Left
- **M2 Portals** — Iris Research chat, talk-back, call mode call `/api/mind` through the Lab bridge (cached always block
  when the Lab is down); MCP tool for Claude sessions. Needs Scott's go — it changes what hosted models are sent.
- **M3 Now** — 📎 picture in Lab chat → local vision → dated lines. **M4** archive search. **M5** nightly Reflector.
- No `night` block on purpose: M2 is gated on Scott.

```craft
kind: build
when: matching what Scott asked against saved lines or names
do: trim word endings, treat words under 5 letters as whole words, and let one rare name match on its own
why: 2026-11-27 Mind baseline — 3 of 20 asks missed ("restarts" vs "restart", "cap", "Pidima"); 20/20 after
```

continue: continue shared Mind from the 2026-11-27 handoff — M2

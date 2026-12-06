# HANDOFF 2026-12-05 — Character library batch + anatomy trial (parked by Scott)

Scott 19:13: "call content creation done for now" — routing + UI next.

## Done
- **111 women in the library** (+ Kofi, + test character Testa): 10 (Vera…Tess) + 100 from
  `~/hermes-data/_tmp/women100/make_women.py` (v2 plan, log `log_v2.jsonl`, 100/100 done, 0 failed). All 🏠 Local,
  local/flux2-klein-4b, $0, ages 18–28 for the 100. 14 first-run characters hidden (`removed: true`, files kept) —
  ethnicity ignored + contradictory body words.
- **Anatomy base set — trial only, nothing in the library yet** (`~/hermes-data/_tmp/anatomy_trial/`):
  winner = ONE picture holding all four views (`turn.py`, 16:9, Klein, Claude's prompt) — same body in every view,
  textbook style; Klein adds plain underwear on its own (non-sexual base for cutaways). Flaw: the 4th figure comes out
  as a 2nd back view → plan was to mirror the left view for the right. Losers: separate pictures per view (clothes and
  body drift), anchor as reference (pulls the t-shirt back), **Juggernaut (sexualized nudes, ignores the brief — never
  use it for anatomy)**; its 8 trial files are in `_to_delete/`.
- Router (switchboard Make lane under 🏠 Local) picked `ollama/dolphin3:8b`; its anatomy prompts were wordier and less
  consistent than Claude's.

## When content resumes
Run the turnaround on all 111 (≈50 min) → crop 4 views → anatomy layer, 🟡 until sister ✅ — or 10 first for her.
Photoreal nude anatomy images: declined (Claude won't write them); medical-illustration style is the path.
Body-type spread of the 100 came out narrower than planned (fewer plus-size/pear) — the turnaround shows shape better.

```craft
kind: anatomy
when: making multi-view anatomy references of one character
do: put all views in ONE picture ("reference sheet, the same adult shown four times side by side … front, left side,
  back, right side"), 16:9, local/flux2-klein-4b, no reference picture; mirror the left view for the right side
why: 2026-12-05 trial on Eleni — separate pictures drifted (clothes changed per view); one sheet kept the body identical
  in all views; the anchor photo as reference pulled clothing back in; Juggernaut ignored the medical brief
```

```craft
kind: character
when: writing a batch of character briefs
do: pick ethnicity first and draw skin tone, hair and name from the same group; pick a body type and only bust/waist/hip
  words that fit it
why: 2026-12-05 first 8 of the 100 — a random "short natural afro" on "Irish" and "Lebanese" overrode the ethnicity,
  and "plus-size, very slim waist" contradicted itself; v2 grouped picks matched every brief in the 100
```

Continue: `continue characters from the 2026-12-05 characters-anatomy handoff`

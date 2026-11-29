<!-- HERMES_BLOCK_START -->
<!-- HERMES_BLOCK_START v2 (condensed 2026-09-01 — do NOT restamp the v1 fat block) -->
# CLAUDE.md — ailab

**Project:** `ailab` · **Risk tier:** LOW · **Task inbox:** `~/hermes-forge/tasks/ailab/`

## First action this session (not optional)

Read every `"status": "PENDING"` file in the task inbox above. Execute if useful
and safe, defer with a logged reason, or flag a conflict to Scott. Hermes tasks
are pre-approved — bias toward executing. On finish, call
`Forge.complete_task(path, status)` (sets status **and** moves to `archive/` in
one operation). Never invent task files. Only then start Scott's work.

## Then read current state — in this order, earlier file wins

1. **`~/hermes/SESSION-LEDGER.md`** — canonical current state. Read fully.
   Section 1 is instruction; everything below it is history, not actionable.
2. **`~/hermes/HERMES_IRIS_MIND.md`** — full-system reference, ~131 KB.
   **Consult by section, do not read whole.** Route via its Appendix C Quick
   Index or `grep -n '^## §' ` to find the §N you need, then read that range
   only. Reading it end-to-end burns ~20% of a context window.

`HERMES.md` and `docs/HERMES_ARCHITECTURE.md` = original design intent (*why*,
not *what is deployed*) — check against the ledger before trusting a claim.
`~/hermes/docs/archive/` holds superseded docs; never use them as current state.

## Night tail

Stopping mid-build? End the handoff with a fenced `night` block naming one next
module, its `prompt_file` and `acceptance[]` — the night builds nothing without it.
Format: `~/hermes/prompts/HERMES_SESSION_INIT.md` § Night tail. Never on HIGH/BUSINESS.

## Hard rules

Never break this project. Respect the risk tier. Credentials stay in Vault —
never plaintext. Log every task outcome. **Never `git add -A`** — stage named
paths, one category per commit.

**Handoffs live on gandalf** (Scott 2026-11-28): save every handoff as `~/<repo>/docs/HANDOFF_<YYYY-MM-DD>_<topic>.md` and commit it
with the work — Cowork writes it through the device shell. A claude.ai Project copy (`claude/`) is optional; a Project-only
handoff is invisible to Sessions, Survey, the Craft Book and Night Shift.

**Reporting:** `~/hermes/docs/TOKEN_EFFICIENCY_STANDARD.md` governs verbosity in
every project — no preamble, no narration, no closing summary, diffs not whole
files, one-line status. It governs verbosity, never completeness.

Full preamble, rationale and the deployment model: `~/hermes/prompts/HERMES_SESSION_INIT.md`
(canonical source — this block is a pointer to it, not a copy).

<!-- Add project-specific instructions for Claude below this line. -->
<!-- HERMES_BLOCK_END -->
<!-- HERMES_BLOCK_END -->

## 📓 Craft tail — every session teaches the Lab (Scott 2026-11-25)

Learned something about making pictures / clips / stories / builds come out right? End the handoff with a fenced
`craft` block (`kind:` · `when:` · `do:` · `why:` with the evidence). The Lab files it as a proposed Craft Book note.
Format: `~/hermes/prompts/HERMES_SESSION_INIT.md` § Craft tail · code `ailab/craft.py`. A fix made in code still gets
its note when a writer model or a later build needs to know it. New maker (anything that writes a prompt)? Route its
writer through `makers.write(..., craft="<kind>")` and send its 👁 result to `picture._craft_seen`.

## Shared folder stays on master — work in your own worktree (Scott 2026-11-28)

`~/ailab` is shared by every session (Lab chats, terminal, Cowork). **Never switch branches or start a branch in it** —
the guard switches it straight back and refuses commits off `master`. Work in a private worktree instead:

    python3 ~/hermes/scripts/wt.py open  ailab <short-name>                  # prints your folder — edit + commit there
    python3 ~/hermes/scripts/wt.py merge ailab <short-name> --test "<tests>"  # one merge lane into master

Same for `~/hermes` (`wt.py open hermes …`). Before any commit in a main folder: `cat .git/HEAD` = `refs/heads/master`.

# HANDOFF 2026-11-27 — 🗄 shared Mind, M4 (archive search)

Outline: `~/hermes/docs/OUTLINE_2026-11-27_shared-mind.md` · M3: `~/ailab/docs/HANDOFF_2026-11-27_shared-mind-M3.md`.
M3 proven live by Scott 03:56 ("That works. Continue") — 📎 → thumbnails → Claude Code saw the screenshot.

## Built
`~/ailab`
- **`ailab/archive.py`** — one SQLite FTS5 index (`~/.config/ailab/mind/archive.db`, porter stemming) over
  `~/hermes/docs`, `~/hermes/prompts`, `~/ailab/docs` (never `docs/archive/`), Iris Research chats and Lab chats.
  Docs split at headings into ≤ 1,400-letter pieces; chats one piece per exchange. Read-only on every source.
  Updates itself on each search (stat per file; re-reads only changed files; drops deleted ones).
- **Who sees what (C1):** gandalf model → docs + chats. Hosted → **docs only**, never a sensitive piece.
- **Lab agent:** new step `{"action":"memory","search":"WORDS"}` (hint in its 🗂 index line).
- **Route:** `GET /api/mind?search=…&audience=local|cloud&limit=1..12`.
- **🧠 Memory page → 🗄 Earlier work** card: type 3+ letters → hits with 📄 / 💬 / 🛠, file, date, snippet.

`~/hermes`
- `forge/mind/client.py` `search()` — same rules; a hosted caller drops any non-doc hit even if the Lab sent one.
- **MCP tool `mind_search {query, limit}`** — hosted audience: handoffs / outlines / plans only.

## Proven (Cowork sandbox, real folders read-only)
- Real index on gandalf's files: **888 files in 1.9 s first, 0.03 s after**; searches 13–22 ms.
  "kairos disk guard 40 GB" → K3, K0-K1, KC handoffs · "Pidima ROM" → pidima handoff. Hosted search → docs only.
- Lab 841 OK (5 new `tests/test_archive.py`) · Hermes 137 passed (1 new: hosted search never gets chats).
- Memory page script passes `node --check`.

## Not proven
- No browser / phone look at 🗄 Earlier work → Argus touch test owed.
- Ranking is keyword (OR of words, BM25): "why did the auto title test fail" found nothing useful — that fix lives
  in a commit message, not a handoff. Embeddings only if real asks keep missing (outline M4 rule).
- **Iris Research chat has no search tool yet** — another session had `forge/research_chat/session.py` + `tools.py`
  open and uncommitted (hermes_jobs / follow-through), so I did not touch them. Next: add a `memory_search` tool there
  that calls `forge.mind.client.search("iris-chat", q, local=<ollama>)`.

## Owed on gandalf
```
cd ~/ailab && python3 -m unittest discover -s tests 2>&1 | tail -3 && AILAB_NO_OPEN=1 bash tools/ailab-open.sh
cd ~/hermes && python3 -m pytest -q forge/mind/tests forge/projects/tests/test_mcp_server.py && systemctl --user restart hermes-daemon
```
Then 🧠 Memory → 🗄 Earlier work → "kairos disk" → K-handoffs listed. Argus touch test of the card.

## Left
- Iris `memory_search` tool (after the other session commits) · **M5** nightly Reflector + fresh Claude export.
- More Now sources: Iris share sheet / phone screen recorder, HIL desktop capture.
- Small: "🧠 used" under Iris answers; prompt builder → Mind; trim the ~1,000-letter budget overshoot.
- No `night` block: M5 changes memory on its own schedule and needs Scott's go.

continue: continue shared Mind from the 2026-11-27 handoff — M5

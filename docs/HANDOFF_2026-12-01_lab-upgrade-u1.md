# HANDOFF 2026-12-01 — Lab upgrade U1: ✦ front door (built, not yet live)

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u0.md`. Scott: "3 then 1" (fix the 4 tests, then build U1 from the approved mockup).

## Built
- **🧪 4 drifted asserts** (`6fd754b`): test_now, test_rebuild ×2, test_simplify follow the shipped code. No code bug behind any of them.
- **✦ `ailab/web/home.html`** — the front door. One box · 6 chips (Picture, Video, App, Game, Story, Ask) · project pill · ⚡/🧠 · model-tier pill
  (✨ Auto + Hermes's ladder) · 🎤 · latest 3 results **folded** (personal content one tap away) · gold "✋ N things need you" line (decision cards).
  Result card: live status line with seconds → piece → ✏️ Change (edit) · 🎲 4 more (variations) · 🎬 Bring to life (animate) · ⬇ Full size; video: 🔁 Another · ➕ longer.
  ☰ = full-height sheet, 3 groups (Your work / Maker tools / The Lab itself) + 🔎 find box. Reaches every Lab page.
- **Routes (`server.py`)**: `/` = front door · `/workbench` (+ `/index.html`, `/?p=…`) = old workbench · `/make` unchanged.
  Old `/#memory`, `/#settings` links: the door forwards any `#…` to `/workbench#…`. Workbench top bar has ✦ back to the door.
- Picture / Video use the same Hermes engine as `/make` (`/api/guided/make`, `make/op`, `make/job`, `make/library`, `projects`, `decide`). App / Game / Story / Ask → Guided with the words pre-filled.
- Tests: `tests/test_front_door.py` (9 new); 5 old tests now ask for `/workbench`. **1221 pass, 0 fail** (Cowork VM, `TMPDIR=/tmp/t HERMES_ROOT=~/hermes`).

## UNVERIFIED (nothing was seen in a browser)
- The page has not been opened live: the Lab needs a restart for the new routes. No Argus touch test yet → **not "done"**.
- `make/op` job results are assumed to poll like `make` jobs (`out.path`, `out.kind`). `projects` list key assumed `projects`. `&project=` on the Guided link may be ignored.
- Left out of the mockup on purpose (no API yet): ⭐ stars + ✅ Keep on Make-box results (every result is already saved to the Library), ＋ attach, the numbered "what next" card (its two actions are buttons on the result card instead). 📖 Story goes to Guided, not the workbench Story tool.

## Scott, on gandalf
```owed
bash ~/hermes/scripts/safe_restart.sh ailab
bash ~/ailab/docs/owed_2026-12-01_drop-worktrees.sh
python3 ~/hermes/scripts/wt.py drop ailab labup
```
Then open the Lab on the phone: front door shows · make one picture · ✏️ Change it · ☰ → Workbench → ✦ back.
Undo if needed: in `ailab/server.py` delete the two `home.html` lines under "front door" and restart — `/` is the workbench again.

## Left
U1b (stars/Keep API on Make results, ＋ attach, what-next card) → U2 split index.html → U3 builder engine → U4 game lane → U5 media lane → U6 proof prompts.

```craft
kind: build
when: moving what a page's root URL serves
do: grep the tests for req("/") and urlopen(base + "/") first, and check the old page for history.replaceState(…, "/") — it will silently land on the new page after a refresh
why: 2026-12-01 front door — 5 tests read the workbench at "/", and index.html rewrote /?p=… to "/" (would have shown the door instead of the picked project)
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

# HANDOFF 2026-12-05 — 🧍 Body views (medical, no clothing step)

Scott 2026-12-05: medical work skips the wardrobe; clothing is added later, only for clothing modeling. Answer **2**: the
4-view set saves to the 🧍 **Body** layer (no sister check; cutaways in 🩺 Anatomy keep theirs).

## Done (worktree `ailab-body-views`)
- `ailab/makers_chat.py` — new maker `body_views {id, views?}`: front/left/back/right, 9:16, reference = character,
  brief's clothing words stripped, clinical prompt → `body` layer tagged `medical` + `view-<v>`. One failed view keeps the rest.
  `_ref` now prefers the newest `view-front` body picture (a side/back view is a weak identity ref).
- `ailab/web/desk.js` — character page: 🧍 Body views (4) is the main button, 🩺 Anatomy view second, 👗 Dress (clothing
  modeling) third. Make menu: 🩺 Medical body views picker. Wardrobe's empty-tick error points to Body views.
- `tests/test_makers_chat.py` — 3 tests (12/12 pass).

## Not done
- Hermes `forge/chat/makeract.py` doesn't list `body_views` yet → the chat can't propose it as a button.
- Full ailab suite from the Cowork worktree: unrelated failures from tests that look for a sibling `hermes` folder
  (`…/worktrees/hermes/forge/studios/comfy/prompt_dialect.py`). Run the merge lane on gandalf.
- Touch test on Argus phone.

## Owed on gandalf
    python3 ~/hermes/scripts/wt.py merge ailab body-views --test "tests/test_makers_chat.py"
    systemctl --user restart ailab   # or however the Lab is restarted

```craft
kind: picture
when: making a medical base body set of a character
do: use the newest view-front body picture as the identity reference, not the newest body picture
why: body_views saves front/left/back/right in that order, so "newest" would be a right-side profile — weak for identity
```

---

# Part 2 (same day) — 👕 garments as assets + 👥 batch + auto 4 views (Scott "3")

Needs the Hermes branch `cowork/garments` merged FIRST (new tools `wardrobe_pic`, `wardrobe_set`, `cast_closet`).

## Done — ailab (branch cowork/body-views)
- `garment_make {id}` → the garment alone, no person (1:1) → Hermes `wardrobe_pic`.
- `character_dress` hands up to 3 garment pictures to the model after the character's front view.
- `character_make` auto-runs the 4 body views (`views:false` skips; New-character sheet has the tick, on by default).
- `cast_batch {count 1-12, mix women|mostly women|any, cap $ (default 3), notes, seed}` — varied heritage / height /
  build / hair, all "healthy", ages 21–55, names de-duplicated; stops at the cap (local = $0).
- `server.py` `/api/makers/wardrobe` POST `op`: add (default) · set · closet.
- Desk: Wardrobe shows garment thumbnails or a 👕 button, ⭐ per-character closet toggle, "⭐ only" filter, ⇄ Move ticked ⭐
  to another character, new items auto-⭐ + auto 👕 picture. 👥 Batch in the Make menu and Characters list.
- Tests: tests/test_makers_chat.py 15/15; desk/front-door/improve/craft 76/76.

## Done — hermes (branch cowork/garments)
- `forge/projects/mcp_wardrobe.py`: wardrobe_pic, wardrobe_set (edit/remove), closet (add/drop/move), wardrobe_list
  `closet=` filter + `pic_abs`. `mcp_server.py` registers them. `forge/chat/makeract.py`: body_views, garment_make,
  cast_batch buttons; rule says medical = no clothing.
- Tests: test_mcp_wardrobe + test_chat_makeract + test_mcp_server 49 pass.

## Not done / unverified
- Full suites not run (Cowork VM disk full). Run both merge lanes on gandalf.
- Touch test on the Argus phone (Wardrobe rows now hold 5 controls — check the narrow width).
- Garment-picture → dress quality is untested with real models; FLUX.2 Klein multi-ref order (person first) is an assumption.

## Owed on gandalf
    python3 ~/hermes/scripts/wt.py merge hermes garments --test "forge/projects/tests/test_mcp_wardrobe.py forge/chat/tests/test_chat_makeract.py"
    python3 ~/hermes/scripts/wt.py merge ailab body-views --test "tests/test_makers_chat.py tests/test_desk.py"
    # then restart Hermes and the AI Lab services

```craft
kind: picture
when: dressing a character with a wardrobe item that has its own garment picture
do: send the character's front view first, then the garment pictures, and say "clothing exactly as in the other reference pictures"
why: reference order is how the model tells identity from clothing; untested on real models yet — check the first live renders
```

---

# Part 3 (same day, 19:53) — merged

- Hermes `cowork/garments` → master `c32ad3e` (wardrobe + makeract + mcp_server tests pass).
- AI Lab `cowork/body-views` → master `e4d155c` (test_makers_chat + test_desk pass).
- Full AI Lab suite from Cowork: ~24 failures, all in agent/compare/workflow/codecheck/long_clips/lab-keys —
  `No space left on device: /tmp/ailab-run-…` (Cowork VM disk 100%), none in the merged files. Re-run on gandalf.

## Owed on gandalf
    systemctl --user restart hermes-mcp hermes-dashboard ailab
    cd ~/ailab && python3 -m pytest -q tests        # confirm the Cowork-only failures are gone
    python3 ~/hermes/scripts/wt.py drop hermes garments && python3 ~/hermes/scripts/wt.py drop ailab body-views

## Still not done
- Touch test on the Argus phone: Wardrobe rows (5 controls) at narrow width; 🧍 Body views / 👥 Batch buttons.
- First live dress render with a garment picture — check the person-first reference order holds.

Continue: `continue body views + garments from the 2026-12-05 handoff part 3`

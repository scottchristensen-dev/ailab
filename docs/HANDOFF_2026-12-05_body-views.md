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

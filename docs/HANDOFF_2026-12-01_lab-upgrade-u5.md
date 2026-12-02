# HANDOFF 2026-12-01 — Lab upgrade U5: media lane (built + merged; live proof waits on restarts)

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u4.md`. Scott: "1. be sure the system is ready to accept the api key and has a
link with instructions" (U5.1 + U5.2 + U5.4 now, U5.3 switch-only until he signs up).

## Built (merged to master)
- **U5.3 ☁️ keys ready** — hermes `1cfd14b97` (merge `52114dfd2`):
  - 🔑 Keys rows **TensorDock** + **Vast.ai** (Settings → API keys, deep link `<hermes>/#key-tensordock` / `#key-vastai`):
    ✍ Sign up button, steps checked against the providers' docs 2026-12-01 (TensorDock = Instances API v2 Bearer token from
    dashboard.tensordock.com/api; Vast = Keys page cloud.vast.ai/manage-keys/ → +New), "Open the … key page ↗" link, docs link.
    The "VERIFY the menu names" lines are gone.
  - **✔ Test key** button (`POST /api/service-key-test`, owner only): one read-only call with the saved key
    (TensorDock `GET /api/v2/instances`, Vast `GET /api/v0/users/current/`) → ✅ works / ✗ refused (401/403) / can't reach.
    Key never echoed. Save message no longer says "street map" for every service.
  - `forge.rent.status()` + MCP **`rent_status`**: hosts with key yes/no, $10/day + $50/month caps, Keys link part.
    `rents_now: false` — the host clients are still unwritten (need a real account to check the API against).
- **U5.3 Lab side** — ailab `7adbdc1`: video path **☁️ Rented graphics card (heavy clips)**, off by default. ⚙️ Settings →
  🎬 Video paths shows readiness under it (✅/○ per host, caps used, "🔑 Add the key — steps inside ↗" → Hermes row). Picked
  before renting is on → says why and makes the clip 🏠 locally (Wan 2.2 5B), $0.
- **U5.1 🎞 storyboard before money** — ailab `1cbd21a`: `ailab/storyboard.py`. 📖 Story: after all shot pictures, one card
  ✅ Make the clips ⭐ · 🔁 Remake shot N · 🖼 Stop at the pictures (stop = no clips, no film). 🎬 video runs: first frame →
  ✅ Bring it to life ⭐ · 🔁 Make another first picture · 🖼 Keep the picture only. Only when ❓ Ask me first is on (page
  default), cfg `storyboard` ≠ false, never on Night/Day lanes. Answers kept per round (restart-safe).
- **U5.2 🧾 recipes as forms** — ailab `7ce31fb` (merge `c344b4b`): `ailab/recipes.py`, one file `<lab home>/recipes.json`
  `{"version":1,"recipes":[{id,kind,name,icon,values,at}]}` — kinds story / rebuild / clip; idea words never saved; same name
  = update. 💾 Save as recipe + recipe chips (✕ delete) on the 📖 Story and 🎬 Rebuild forms and the new **🎞 One clip** form
  (Stage → ✨ Start from one of these). One clip's picks answer the video run's Length/Shape/Start-from ahead of time
  (`Run(answers=…)`, `/api/agent/start` `clip:{…}`) — the only stop is the 🎞 tap.
- Tests: hermes test_service_key_test_20261201 (3), test_rent +1 · ailab test_storyboard (4), test_recipes (4), test_rent_path (3),
  test_art_forms updated for the frame tap. ailab suite 1275 pass, 1 fail = test_compare secret scan (Cowork worktree, as before).

## Not built (said plainly)
- Renting itself (host clients) — after Scott saves + ✔ Tests a key, a session writes the TensorDock client against his account.
- 🧭 Capture recipes keep their own screen (they already were forms); Rebuild/Story forms existed — U5.2 added saving, not new forms.

## Scott, on gandalf
```owed
systemctl --user restart hermes-dashboard     # 🔑 Keys rows + ✔ Test key
systemctl --user restart hermes-mcp           # rent_status
systemctl --user restart ailab                # storyboard, recipes, ☁️ path
python3 ~/hermes/scripts/wt.py drop hermes rentkeys
python3 ~/hermes/scripts/wt.py drop ailab u5
python3 ~/hermes/scripts/wt.py drop ailab u5hand
systemctl --user restart hermes-mcp           # 🎙 narrate is back (b3dceaf2e)
systemctl --user restart hermes-dashboard     # TensorDock sign-up button
systemctl --user restart ailab                # first-frame wording, Keys link
python3 ~/hermes/scripts/wt.py drop ailab u5fix
python3 ~/hermes/scripts/wt.py drop ailab u5live
python3 ~/hermes/scripts/wt.py drop hermes signup
python3 ~/hermes/scripts/wt.py drop hermes narrate
```

## U5.4 live (18:35–18:55, after Scott's restarts)
- **🔑 Keys** (Hermes :8780, `#key-tensordock`): row opens, ○ no key, ✍ Sign up, 4 steps, key page link, docs note. ✔ Test key
  shows once a key is saved (not seen — no key yet). Sign-up button now dashboard.tensordock.com (hermes `c51e6e30a`; /register
  was unchecked). Lab `/api/rent_status` live: both hosts ○, $0.37 of $10 today, $0 of $50.
- **🎞 One clip** (project `u5-media-proof`, form picks via `clip:{…}` + ask_first): no length/shape/start questions; first-frame
  card came up; ✅ → 🏠 Wan 2.2 5B clip, 5 s, **531 s, $0**, 👁 100%. (First frame was Venice lustify $0.01 — the existing picture route.)
- **📖 ⚡ Short** (🆓 clips): 6 shots → **board card** (✅ · 🔁 shot 1–6 · 🖼) → 🔁 shot 1 (it showed a basket of extra puppies) →
  remade locally $0, 👁 100% → board again → ✅ → 18 s film, $0.022 total.
- **🧾 recipe in the UI**: 🎞 One clip form → 8 s · Wide · 🏠 5B → 💾 "Wide 8s local" → changed the form → tapped the chip → all three back.
- Fixes from the run: ailab `849f28e` (first-frame card says 🖼 Keep the picture only; ☁️ Keys link falls back to Hermes on
  :8780 when `hermes_url` is empty — it was, so the box showed text instead of a button).
- **Found + fixed, older bug:** every 📖 Story film was silent — Voice profile V2 (`56b24bc36`) rewrote `mcp_voice.py` and dropped
  `t_narrate`. Restored (hermes `b3dceaf2e`); test_mcp_voice 3/3 (was one of the "voice" fails on master). **Needs hermes-mcp restart.**
- Slow spot (not a bug): the Story's 👁 checks waited ~4 min while the 🏠 clip held the 6 GB card — run media one at a time.
- **Argus touch test of the forms still owed.**

## Left
- Argus touch test (🎞 One clip form, board card, recipe chips) · a Story with narration after the hermes-mcp restart.
- Then U6 weekly proof prompts.

```craft
kind: build
when: a media run is about to spend slow GPU time or money on clips
do: show the pictures first (storyboard.gate / first_frame) and wait for one tap — ✅ / 🔁 remake one / 🖼 stop
why: 2026-12-01 U5.1 — local clips take up to an hour each and Venice clips cost money; a bad first frame wasted both before
```

Continue: `continue Lab upgrade from the 2026-12-01 handoff`

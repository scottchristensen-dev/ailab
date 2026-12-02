# HANDOFF 2026-12-02 — Lab upgrade follow-ups (Scott "1, 2, 3 go")

Continues `docs/HANDOFF_2026-12-01_lab-upgrade-u6.md` (U0–U6 complete).

## 1 · Argus touch test of ⚙️ Settings → 🧪 Weekly proof — passed, one fix
- Phone 393 × 722: box fits (scrollWidth 393, no sideways scroll), all 6 lanes ✅ (w49), ↻ + ▶ Run now 44 px, no console errors.
- Real tap on ↻ Document → "⏳ running…" → re-run finished ($0.0003).
- **Fix** ailab `92bd15c` (merge `3780667`): ↻ sat wherever the text wrapped (left/middle/right per row) → its own right-hand
  column (all six at x=383) + aria-label. Seen live after reload (JS is read per load, no restart).
- Note, not fixed: Lab-wide `.note` text is 16.15 px (under the 17 px floor) — whole-Lab style, not this box.

## 2 · TensorDock — waiting on Scott's sign-up
- Hermes `/api/service-keys`: tensordock ○ no key, vastai ○ no key → the rent client is still unwritten (U5 rule: write it
  against the real account).
- v2 endpoints found 2026-12-02 (docs at dashboard.tensordock.com/api/docs; the create body is only partly shown — verify on
  the account): base `https://dashboard.tensordock.com/api/v2`, `Authorization: Bearer` · `GET /locations` ·
  `GET /hostnodes?location=&minRamGb=` · `GET /hostnodes/{uuid}` (ports) · `POST /instances` (hostnode id + port forward) ·
  `GET /instances/{id}` (status, ipAddress, portForwards) · `POST /instances/{id}/start|stop` · `DELETE /instances/{id}`.
  Rate limit 100/min. Billing while stopped: UNVERIFIED.
- Next session once the key is ✔ Tested: Module 1 read-only (locations/hostnodes → cheapest 4090 price in ☁️ rentBox), then
  create → run → delete behind the $10/day + $50/month caps, shadow first.

## 3 · Proof-project tidy — built + merged
- ailab `0c9257b` + `be90f43`: `proof.tidy()` — after each weekly set, `proof-<YYYY>-w<NN>…` projects older than 4 weeks move to
  `~/hermes-data/ailab/_to_delete/proof/` and leave the projects list (`store.forget`). Never rm. Test: test_proof Tidy (13 OK).
- First real move: Sunday 2026-12-27 (w49 projects pass 4 weeks). Needs an ailab restart to load.

## 4 · Lightning AI as the safe-work host (Scott "1", 03:20 — TensorDock isn't taking new sign-ups)
- hermes `5b7b3376d` (merge `1018030`): 🔑 Keys row **lightning** (`#key-lightning`): User ID + API key, steps (log-in link by
  email → Settings → Keys), ✔ Test key = HTTP Basic `user:key` → `GET https://lightning.ai/v1/memberships?filterByUserId=true`
  (endpoint from a community REST reference — UNVERIFIED until his test). TensorDock row notes "⏸ not taking new sign-ups".
- `forge/rent/hosts.py`: lightning `nude_ok=None` (public ToS is an order-form contract, no content rules found) → **safe work
  only, never Lane B**; ORDER_SFW = lightning → vastai → tensordock (free monthly credits first). Price None (shown after login).
- **Lane B (adult art) has no rental host now** — TensorDock stays its only host until it reopens; Lane B runs locally.
- ailab `aa5e757`: ☁️ rent box says "price shows in your account" for a host with no known price.
- Tests: hermes test_service_key_test_20261201 +1, test_service_keys, forge/rent (8) — all pass.
- Next once his Lightning key ✔ Tests: read its GPU price list + Studio/job API on the account, then the client (shadow first, caps).

## 5 · TensorDock = Lightning AI; SaladCloud = the adult-art host (Scott "1", 03:39)
- Scott: TensorDock's sign-up lands on Lightning AI's log-in. Confirmed: Voltage Park bought TensorDock 2025-03, Lightning AI
  merged with Voltage Park 2026-01 (runs as Lightning AI). TensorDock's 2024 AUP no longer relied on.
- Lightning's log-in email never arrived (Gmail search of the connected account, 2 days, found nothing; spam not searchable).
- hermes `2c2907d81` (merge `f0e672a`): 🔑 Keys — **tensordock row removed**, Lightning row = "Lightning AI / TensorDock"
  (grey, safe work), **salad row** (`#key-salad`): organization name + API key, ✔ Test key = `Salad-Api-Key` header →
  `GET https://api.salad.com/api/public/organizations/{org}/gpu-classes` (docs.salad.com — UNVERIFIED until his test).
  `forge/rent/hosts.py`: salad `nude_ok=True` (ToS 2026-09-29 bans CSAM only; Salad runs an opt-in adult-workload node type),
  ORDER_B = salad, ORDER_SFW = lightning → salad → vastai. Vast.ai stays grey ("obscene" undefined, ToS 2026-09-01).
- ailab `4873880`: 🎬 rented path text names Lightning AI / SaladCloud / Vast.ai, adult art only on SaladCloud.
- Salad trade-off: jobs run in isolated containers on other people's gaming PCs — less private than a data centre; private
  content still stays on gandalf (place() rule).
- Tests: hermes test_service_key_test_20261201 (+1 salad), test_service_keys, forge/rent (8) · ailab test_rent_path — pass.
- Next once a Salad key ✔ Tests: container-group client (ComfyUI/Wan image → job → fetch → delete group), shadow first, caps.

## 6 · SaladCloud key + client S1/S2 (Scott "1", 04:12)
- Salad account: organization `erasmus`; key saved in 🔑 Keys; ✔ Test key ✅ 200 at 04:09 (after hermes `17ffdef`: the org box
  refused 7-letter names — `_NAME` pattern). First paste was the wrong key kind → 401; the account key starts `salad_cloud_user_`.
- hermes `fca4308`: `forge/rent/salad.py` + 11 tests (forge/rent 19 pass).
  S1 `snapshot()` read-only: gpu-classes → cheapest single-GPU ≥ 24 GB at the chosen priority (high-demand last), quotas,
  projects (path UNVERIFIED) → `~/hermes-data/rent/salad_snapshot.json`; `rent.status()` shows its price + GPU in ☁️.
  S2 `run_clip()`: plan only unless `salad_settings.json` armed=true or live=True; caps (budget.check) before any POST;
  container group = image + bash boot (Python downloads the Wan 5B files → ComfyUI --listen 0.0.0.0:8188), gateway auth on,
  readiness /system_stats; same graph as gandalf (`video.build`); short polls (gateway 100 s limit); **DELETE in finally**;
  `reap()` deletes leftover hermes-clip-* first; spend recorded from running time × price. Lane B needs `lane_b` too; only
  wan22-5b on rented cards (the adult 14B GGUF needs ComfyUI-GGUF on the card — S4).
- Facts used (docs.salad.com 2026-12-02): GPU price includes vCPU/RAM; no charge while allocating/downloading the image;
  per-second while running. UNVERIFIED: projects list path, DELETE path, image tag, /opt/ComfyUI inside it — S3 checks them.
- Blocked here: Hermes's /api/term/run from this session was refused by the auto-safety check → Scott runs the live steps.

## S3 · live proof — Scott runs (stopped here for his credit check)
```s3
cd ~/hermes && python3 -m forge.rent.salad check          # $0 — prices, quotas, project 'hermes', image tag
# if it prints a newer base tag:  python3 -m forge.rent.salad image <tag>
# Salad portal: Billing & Usage → add ~$5; create project "hermes" if check says False
cd ~/hermes && python3 -m forge.rent.salad proof --yes    # one 3 s safe clip, ≤ the plan's est_usd_max, then deletes
cd ~/hermes && python3 -m forge.rent.salad reap           # should say nothing of ours was running
```
If `check` says "No SaladCloud key" from a plain terminal, Vault isn't reachable there — give Claude that line.

## Scott, on gandalf
```owed
systemctl --user restart ailab hermes-dashboard hermes-mcp; for w in "ailab proofui" "ailab prooftidy" "ailab u7hand" "ailab u7hand2" "ailab rentlit" "hermes lightning" "hermes salad" "ailab salad" "ailab u7hand3" "hermes saladorg" "hermes saladclient" "ailab u7hand4"; do python3 ~/hermes/scripts/wt.py drop $w; done
```

## Left
- Lightning (= TensorDock, safe work only): log in (email link — check spam / resend) → Settings → Keys → User ID + new API key "Hermes" → Hermes 🔑 Keys → Lightning AI → Save → ✔ Test key.
- SaladCloud: portal.salad.com → organization → credit → API key → Hermes 🔑 Keys → SaladCloud (org + key) → Save → ✔ Test key.
- Monday 2026-12-07: read the first scheduled scorecard (⚙️ → 🧪 Weekly proof).

Continue: `continue Lab upgrade from the 2026-12-02 handoff`

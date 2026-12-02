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

## Scott, on gandalf
```owed
systemctl --user restart ailab hermes-dashboard hermes-mcp; for w in "ailab proofui" "ailab prooftidy" "ailab u7hand" "ailab u7hand2" "ailab rentlit" "hermes lightning"; do python3 ~/hermes/scripts/wt.py drop $w; done
```

## Left
- Lightning: log in (email link) → Settings → Keys → User ID + new API key "Hermes" → Hermes 🔑 Keys → Lightning AI → Save → ✔ Test key.
- TensorDock: closed to new sign-ups — retry later (Lane B only host).
- Monday 2026-12-07: read the first scheduled scorecard (⚙️ → 🧪 Weekly proof).

Continue: `continue Lab upgrade from the 2026-12-02 handoff`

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

## Scott, on gandalf
```owed
systemctl --user restart ailab; for w in "ailab proofui" "ailab prooftidy" "ailab u7hand"; do python3 ~/hermes/scripts/wt.py drop $w; done
```

## Left
- TensorDock: sign up → add credit → API token "Hermes" → Hermes 🔑 Keys → Save → ✔ Test key.
- Monday 2026-12-07: read the first scheduled scorecard (⚙️ → 🧪 Weekly proof).

Continue: `continue Lab upgrade from the 2026-12-02 handoff`

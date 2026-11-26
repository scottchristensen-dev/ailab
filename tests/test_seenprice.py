"""💲 Seen prices + money-limit finish (2026-11-26, live run 58e8e0b480: $0.02 real, stopped by a $0.48 fallback guess)."""
from __future__ import annotations

from ailab import seenprice
from ailab.spend import SpendBlocked
from pathlib import Path

from tests import test_agent, test_lab
from tests.test_agent import Brain, act
from tests.test_workflow import OK, W

MSG = [{"role": "user", "content": "x"}]


class SeenPrice(test_lab.Base):
    mcp_route, clab = test_lab.Connected.mcp_route, test_lab.Connected.clab   # borrow, don't re-run its tests

    def setUp(self):
        super().setUp()
        self.tok = Path(self.tmp.name) / "ailab.token"
        self.tok.write_text("hermes-token-xyz")
        self.hermes = {"spent": 0.0, "cap": 2.0, "tools": []}

    def test_unpriced_model_uses_what_it_really_cost(self):
        lab, _ = self.clab()
        with self.assertRaises(SpendBlocked):                       # fallback ($75/Mtok out) → 2000 tok ≈ $0.15
            lab.chat({"name": "d"}, "openrouter", "x/m", MSG, 2000, cap_usd=0.05)
        seenprice.record("openrouter", "x/m", 0.002, 9000, 1000)    # real: $0.002 for 10k tokens
        r = lab.chat({"name": "d"}, "openrouter", "x/m", MSG, 2000, cap_usd=0.05)
        self.assertEqual(r.text, "via hermes")

    def test_priced_replies_teach_the_rate_and_small_samples_do_not(self):
        self.assertIsNone(seenprice.rate("p", "m"))
        seenprice.record("p", "m", 0.0001, 10, 5)                   # 15 tokens — not a rate yet
        self.assertIsNone(seenprice.rate("p", "m"))
        seenprice.record("p", "m", 0.0, 5000, 5000)                 # $0 → ignored
        seenprice.record("p", "m", 0.0019, 9000, 1000)
        self.assertAlmostEqual(seenprice.rate("p", "m"), 0.002 / 10015, places=12)
        est = seenprice.estimate("p", "m", [{"content": "a" * 35}], 100)
        self.assertAlmostEqual(est, round(110 * 0.002 / 10015 * seenprice.MARGIN, 6))


class MoneyLimit(test_agent.Base):
    def test_money_limit_after_passing_checks_is_done(self):
        r = self.run_agent(Brain([W, OK, OK], usd=0.2), agent_cap_usd=0.5)
        self.assertEqual(r.state, "done", r.why)
        self.assertIn("money limit", r.why)

    def test_money_limit_without_proof_stays_capped(self):
        r = self.run_agent(Brain([W, act(action="list")], usd=0.2), agent_cap_usd=0.5)
        self.assertEqual(r.state, "capped", r.why)

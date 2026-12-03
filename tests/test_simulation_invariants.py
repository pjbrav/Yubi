"""End-to-end system invariants over full simulated sessions."""

import random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from mm.agents.aegis import AegisAgent
from mm.agents.base import Strategy
from mm.agents.baselines import ASMM, NaiveMM
from mm.core.types import CancelOrder, PlaceOrder, Side
from mm.eval.metrics import strategy_metrics
from mm.sim.market import Market
from mm.sim.scenarios import SCENARIOS, MarketParams, params_for


@pytest.mark.parametrize("scenario", sorted(SCENARIOS) + ["random"])
def test_zero_violations_every_scenario_head_to_head(scenario):
    """Conservation, book integrity, and Aegis inventory ceilings at every step."""
    strategies = [AegisAgent(), NaiveMM(), ASMM(session_steps=1200)]
    m = Market(params_for(scenario, 99, 1200), strategies, seed=99, book_check_every=1).run()
    assert m.violations == []
    assert sum(m.cash.values()) == 0 and sum(m.pos.values()) == 0
    tr = m.traces["aegis"]
    assert max(abs(x) for x in tr.inventory) <= 100
    assert tr.errors == 0


def test_determinism_same_seed_same_result():
    def run():
        m = Market(params_for("toxic", 5, 800), [AegisAgent()], seed=5).run()
        return m.cash["aegis"], m.pos["aegis"], m.traces["aegis"].mtm, m.total_fills
    assert run() == run()


def test_common_random_numbers_exogenous_path_identical():
    p = params_for("volatile", 3, 600)
    a = Market(p, [AegisAgent()], seed=3).run()
    b = Market(p, [NaiveMM()], seed=3).run()
    assert a.values == b.values  # same fundamental path regardless of strategy


class ChaosMonkey(Strategy):
    """Adversarial participant: garbage, crossing, oversized, foreign cancels, exceptions."""

    name = "chaos"
    max_position = 0  # makes no promise

    def __init__(self, seed):
        self.rng = random.Random(seed)

    def on_observation(self, obs):
        r = self.rng
        if r.random() < 0.05:
            raise RuntimeError("boom")
        acts = []
        for _ in range(r.randint(0, 6)):
            u = r.random()
            if u < 0.3:
                acts.append(CancelOrder(r.randint(1, 10_000)))  # mostly other people's ids
            elif u < 0.5:
                acts.append(PlaceOrder(Side.BUY, r.choice([0, -5, 10**12, 9_999.5, 10_000]), r.choice([0, 1, 10**9])))
            else:
                side = Side.BUY if r.random() < 0.5 else Side.SELL
                px = int(obs.book.mid or 10_000) + r.randint(-8, 8)
                acts.append(PlaceOrder(side, px, r.randint(1, 30), post_only=r.random() < 0.5))
        return acts


def test_exchange_and_aegis_survive_adversarial_participant():
    m = Market(params_for("toxic", 11, 1000), [AegisAgent(), ChaosMonkey(11)], seed=11,
               book_check_every=1).run()
    assert m.violations == []
    assert m.traces["chaos"].errors > 0          # it did crash, venue kept running
    assert max(abs(x) for x in m.traces["aegis"].inventory) <= 100


env = st.builds(
    MarketParams,
    n_steps=st.just(400),
    sigma=st.floats(0.05, 6.0),
    drift=st.floats(-0.5, 0.5),
    jump_prob=st.floats(0, 0.1),
    jump_mean=st.floats(1, 200),
    noise_rate=st.floats(0, 6),
    noise_size=st.floats(1, 30),
    informed_rate=st.floats(0, 3),
    informed_edge=st.floats(0.1, 5),
    informed_size=st.floats(1, 40),
    snipers=st.booleans(),
    momentum_rate=st.floats(0, 2),
    lp_lag=st.floats(0.02, 1.0),
    lp_noise=st.floats(0, 8),
    lp_half_spread=st.floats(0.5, 20),
    lp_levels=st.integers(1, 10),
    lp_size=st.integers(1, 40),
    regime_switch_prob=st.floats(0, 0.1),
    crisis_start=st.floats(0.1, 0.5),
    crisis_end=st.floats(0.5, 0.9),
    crisis_jump=st.floats(-500, 500),
    crisis_lp_mult=st.floats(1, 10),
)


@settings(max_examples=25)
@given(p=env, seed=st.integers(0, 10**6))
def test_stress_random_extreme_environments(p, seed):
    """Out-of-distribution stress: extreme params never break an invariant."""
    m = Market(p, [AegisAgent(), NaiveMM()], seed=seed).run()
    assert m.violations == []
    mt = strategy_metrics(m, "aegis")
    assert mt["max_abs_inventory"] <= 100 and mt["errors"] == 0

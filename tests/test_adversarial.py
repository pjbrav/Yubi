"""Economic behaviour under adversarial flow (statistical, paired, fixed seeds)."""

import statistics

from mm.agents.aegis import AegisAgent
from mm.agents.baselines import ASMM, NaiveMM
from mm.eval.metrics import paired_test
from mm.sim.market import Market
from mm.sim.scenarios import params_for

SEEDS = range(500, 506)   # disjoint from dev seeds used while building the agent
N = 2000


def _pnl(scenario, make):
    out = []
    for s in SEEDS:
        strat = make()
        m = Market(params_for(scenario, s, N), [strat], seed=s).run()
        out.append(m.final_pnl(strat.name))
    return out


def test_aegis_beats_naive_and_as_under_toxic_flow():
    a = _pnl("toxic", AegisAgent)
    n = _pnl("toxic", NaiveMM)
    s = _pnl("toxic", lambda: ASMM(session_steps=N))
    assert paired_test(a, n)["mean_diff"] > 0
    assert paired_test(a, s)["mean_diff"] > 0
    assert statistics.fmean(a) > 0


def test_aegis_survives_trend_where_naive_bleeds():
    a = _pnl("trending", AegisAgent)
    n = _pnl("trending", NaiveMM)
    assert statistics.fmean(a) > 0 and paired_test(a, n)["win_rate"] >= 0.8


def test_inventory_mean_reverts_under_one_sided_flow():
    """Trend + momentum pushes inventory one way; skew must keep it far from the cap."""
    ag = AegisAgent()
    m = Market(params_for("trending", 7, N), [ag], seed=7).run()
    inv = m.traces["aegis"].inventory
    assert statistics.fmean(abs(x) for x in inv) < 0.5 * ag.max_position


def test_toxicity_is_detected_and_priced():
    """In a toxic market, Aegis's realised edge per lot vs the TRUE value stays positive."""
    from mm.eval.metrics import strategy_metrics

    edges = []
    for s in SEEDS:
        ag = AegisAgent()
        m = Market(params_for("toxic", s, N), [ag], seed=s).run()
        edges.append(strategy_metrics(m, "aegis")["edge_per_lot"])
    assert statistics.fmean(edges) > 0

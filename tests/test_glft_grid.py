"""The hftbacktest GLFT grid baseline: faithful calibration, warm-up, declared exposure."""

import math
import random

import pytest

from mm.agents.baselines import GLFTGridMM
from mm.core.types import BookSnapshot, Observation, PlaceOrder, Side, Trade
from mm.sim.market import Market
from mm.sim.scenarios import params_for

BOOK = BookSnapshot(((9998, 10),), ((10002, 10),))


def obs(step, trades=(), position=0, open_orders=()):
    return Observation(step, BOOK, tuple(trades), (), position, 0, tuple(open_orders))


def reference_intensity(depths):
    """hftbacktest's measure_trading_intensity, verbatim (out[:tick] += 1)."""
    out = [0] * 500
    max_tick = 0
    for d in depths:
        if not math.isfinite(d):
            continue
        tick = round(d / 0.5) - 1
        if tick < 0 or tick >= len(out):
            continue
        for j in range(tick):
            out[j] += 1
        max_tick = max(max_tick, tick)
    return out[:max_tick]


def test_intensity_matches_hftbacktest_reference():
    rng = random.Random(7)
    depths = [rng.choice([-math.inf, math.nan, rng.uniform(-2, 40)]) for _ in range(3000)]
    g = GLFTGridMM(warmup=1)
    g.depths = depths
    g.mid_chg = [0.0] * len(depths)
    g._calibrate(len(depths) - 1)
    ref = reference_intensity(depths)[:70]
    lam = [x / (len(depths) / 10) for x in ref]
    xs = [i + 0.5 for i in range(len(lam))]
    n, sx, sy = len(xs), sum(xs), sum(math.log(x) for x in lam)
    slope = (n * sum(x * math.log(y) for x, y in zip(xs, lam)) - sx * sy) / (n * sum(x * x for x in xs) - sx ** 2)
    assert g.k == pytest.approx(-slope)
    assert g.A == pytest.approx(math.exp((sy - slope * sx) / n))


def test_no_quotes_before_calibration():
    g = GLFTGridMM(warmup=300)
    for t in range(299):
        acts = g.on_observation(obs(t, [Trade(10003, 1, Side.BUY), Trade(9997, 1, Side.SELL)]))
        assert not [a for a in acts if isinstance(a, PlaceOrder)]


def test_grid_is_post_only_and_gated_by_position():
    g = GLFTGridMM(warmup=10)
    rng = random.Random(1)
    for t in range(60):
        g.on_observation(obs(t, [Trade(10002 + rng.randint(0, 6), 1, Side.BUY), Trade(9998 - rng.randint(0, 6), 1, Side.SELL)]))
    acts = [a for a in g.on_observation(obs(60)) if isinstance(a, PlaceOrder)]
    assert acts and all(a.post_only for a in acts)
    assert all(a.price < 10002 for a in acts if a.side is Side.BUY)
    assert all(a.price > 9998 for a in acts if a.side is Side.SELL)
    long_ = [a for a in g.on_observation(obs(61, position=g.pos_gate)) if isinstance(a, PlaceOrder)]
    assert {a.side for a in long_} == {Side.SELL}


@pytest.mark.parametrize("scenario", ["calm", "toxic", "trending", "random"])
def test_declared_exposure_never_breached(scenario):
    m = Market(params_for(scenario, 11, 1500), [GLFTGridMM()], seed=11, book_check_every=1).run()
    assert m.violations == []
    assert max(abs(x) for x in m.traces["glft_grid"].inventory) <= GLFTGridMM().max_position

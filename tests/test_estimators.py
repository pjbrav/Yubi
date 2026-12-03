"""Online estimators recover known parameters from synthetic data."""

import math
import random

import pytest

from mm.agents.aegis.estimators import (
    VPIN,
    FlowImbalance,
    IntensityEstimator,
    MarkoutTracker,
    OrderFlowImbalance,
    VolatilityEstimator,
    microprice,
)
from mm.core.types import BookSnapshot, OwnFill, Side, Trade

B, S = Side.BUY, Side.SELL


def test_volatility_recovers_true_sigma():
    rng = random.Random(1)
    est = VolatilityEstimator(halflife=200, floor=0.01, jump_z=6, jump_min=100)
    x = 1000.0
    for _ in range(5000):
        x += rng.gauss(0, 1.7)
        est.update(x)
    assert est.sigma == pytest.approx(1.7, rel=0.15)


def test_jump_detection():
    est = VolatilityEstimator(30, 0.25, 4, 3)
    for i in range(100):
        est.update(1000 + (i % 2) * 0.5)
    est.update(1030)
    assert est.last_jump and est.jumps == 1


def test_intensity_k_from_exponential_depths():
    rng = random.Random(2)
    est = IntensityEstimator(500, 0.01, 10, 0.01, 100)
    true_k = 0.4
    for _ in range(4000):
        trades = tuple(Trade(int(round(1000 + rng.expovariate(true_k))), 1, B) for _ in range(2))
        est.update(trades, 1000.0)
    assert est.A == pytest.approx(2.0, rel=0.05)
    assert est.k == pytest.approx(true_k, rel=0.2)


def test_flow_and_vpin_detect_one_sided_flow():
    f, v = FlowImbalance(5), VPIN(10, 5)
    for _ in range(100):
        tr = (Trade(100, 3, B),)
        f.update(tr)
        v.update(tr)
    assert f.value == pytest.approx(1.0) and v.value == pytest.approx(1.0)


def test_vpin_low_for_balanced_flow():
    v = VPIN(20, 10)
    for i in range(400):
        v.update((Trade(100, 5, B), Trade(100, 5, S)))
    assert v.value < 0.1


def test_ofi_sign():
    o = OrderFlowImbalance(3)
    o.update(BookSnapshot(((99, 10),), ((101, 10),)))
    for _ in range(5):  # bids build up, asks get eaten
        o.update(BookSnapshot(((99, 30),), ((101, 2),)))
        o.update(BookSnapshot(((99, 10),), ((101, 10),)))
    o.update(BookSnapshot(((100, 10),), ((101, 1),)))
    assert o.value > 0


def test_microprice_leans_toward_thin_side():
    mp = microprice(BookSnapshot(((99, 90),), ((101, 10),)))
    assert 100 < mp < 101


def test_markout_penalty_zero_under_pure_noise_and_positive_under_adverse():
    rng = random.Random(3)
    noise, adverse = MarkoutTracker(5, 30), MarkoutTracker(5, 30)
    mid = 1000.0
    for t in range(3000):
        mid += rng.gauss(0, 1)
        if t % 3 == 0:
            side = B if rng.random() < 0.5 else S
            noise.on_fills(t, (OwnFill(t, t, side, int(mid), 1),), mid)
            # adverse: we always buy right before a drop
            adverse.on_fills(t, (OwnFill(t, t, B, int(mid), 1),), mid + 3.0)
        noise.update(t, mid)
        adverse.update(t, mid)
    assert noise.penalty(B) < 0.5 and noise.penalty(S) < 0.5
    assert adverse.penalty(B) > 1.0


def test_markout_penalty_decays_in_time_without_fills():
    m = MarkoutTracker(1, 5, time_halflife=10)
    for t in range(20):
        m.on_fills(t, (OwnFill(t, t, B, 100, 1),), 105.0 + (t % 2))
        m.update(t, 100.0)
    p0 = m.penalty(B)
    m.update(200, 100.0)
    assert p0 > 1 and m.penalty(B) < p0 * 0.01 + 1e-9
    assert math.isfinite(m.std_error(B))

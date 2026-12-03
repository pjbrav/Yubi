"""GLFT pricing: closed-form correctness and monotonicity properties."""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from mm.agents.aegis.pricing import competitive_adjust, glft_coefficients, quote_prices, to_ticks

pos = st.floats(0.01, 5.0, allow_nan=False)


def test_glft_matches_hand_computation():
    g, s, A, k = 0.05, 1.0, 1.0, 0.5
    c1, c2 = glft_coefficients(g, s, A, k)
    assert c1 == pytest.approx(math.log(1 + g / k) / g)
    assert c2 == pytest.approx(s * math.sqrt(g / (2 * A * k) * (1 + g / k) ** (1 + k / g)))


def test_glft_small_gamma_limit_is_one_over_k():
    # gamma -> 0: risk-neutral dealer quotes 1/k (the monopolist markup)
    c1, _ = glft_coefficients(1e-6, 1.0, 1.0, 0.5)
    assert c1 == pytest.approx(2.0, rel=1e-4)


def test_glft_rejects_bad_params():
    for args in [(0, 1, 1, 1), (0.1, 1, 0, 1), (0.1, 1, 1, 0), (0.1, -1, 1, 1)]:
        with pytest.raises(ValueError):
            glft_coefficients(*args)


@given(g=pos, s=pos, A=pos, k=pos)
def test_glft_monotonicity(g, s, A, k):
    c1, c2 = glft_coefficients(g, s, A, k)
    assert c1 > 0 and c2 >= 0 and math.isfinite(c2)
    # more volatility -> more inventory penalty
    assert glft_coefficients(g, s * 2, A, k)[1] >= c2
    # more order flow -> faster inventory turnover -> smaller penalty
    assert glft_coefficients(g, s, A * 2, k)[1] <= c2 + 1e-12


@given(fair=st.floats(100, 1e6), q=st.floats(-50, 50), c1=st.floats(0, 20), c2=st.floats(0, 5),
       eb=st.floats(-5, 20), ea=st.floats(-5, 20))
def test_quotes_are_ordered_and_skew_against_inventory(fair, q, c1, c2, eb, ea):
    bid, ask = quote_prices(fair, q, c1, c2, eb, ea, 1.0, 60.0, 40.0)
    assert bid < ask
    assert ask - bid >= 2.0 - 1e-9       # min half spread respected
    b0, a0 = quote_prices(fair, 0.0, c1, c2, eb, ea, 1.0, 60.0, 40.0)
    if q > 0:   # long -> both quotes move down (sell more eagerly)
        assert bid <= b0 + 1e-9 and ask <= a0 + 1e-9
    if q < 0:
        assert bid >= b0 - 1e-9 and ask >= a0 - 1e-9


@given(b=st.floats(1, 1e6), w=st.floats(0, 100))
def test_tick_rounding_never_tightens(b, w):
    bi, ai = to_ticks(b, b + w)
    assert bi <= b and ai >= b + w and ai > bi


@given(r=st.floats(1000, 2000), eb=st.floats(0.5, 10), ea=st.floats(0.5, 10),
       sb=st.integers(990, 2010), spread=st.integers(1, 10))
def test_competitive_adjust_respects_required_edge(r, eb, ea, sb, spread):
    bid0, ask0 = r - 30, r + 30
    bid, ask = competitive_adjust(bid0, ask0, r, eb, ea, sb, sb + spread)
    # never more aggressive than required edge, never more passive than the model
    assert bid <= max(bid0, r - eb) + 1e-9 and bid >= bid0
    assert ask >= min(ask0, r + ea) - 1e-9 and ask <= ask0
    assert bid < ask

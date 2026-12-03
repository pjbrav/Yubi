"""Optimal quoting: Gueant-Lehalle-Fernandez-Tapia (GLFT) closed form.

Avellaneda-Stoikov (2008) solve the dealer's HJB for CARA utility with Poisson
fills of intensity A*exp(-k*delta). Their finite-horizon quotes blow up / decay
with (T - t), which is unnatural for a continuously operating desk.
Gueant, Lehalle & Fernandez-Tapia (2013) give the *stationary* (T -> inf)
asymptotic solution, used in practice by dealers:

    delta_bid(q) ~= c1 + (2q + 1)/2 * c2
    delta_ask(q) ~= c1 - (2q - 1)/2 * c2

    c1 = (1/gamma) * ln(1 + gamma/k)
    c2 = sigma * sqrt( gamma / (2 A k) * (1 + gamma/k)^(1 + k/gamma) )

with q measured in quote-size units. Equivalently:
reservation price r = fair - q*c2, half-spread h = c1 + c2/2.
"""

from __future__ import annotations

import math


def glft_coefficients(gamma: float, sigma: float, A: float, k: float) -> tuple[float, float]:
    if gamma <= 0 or A <= 0 or k <= 0 or sigma < 0:
        raise ValueError("gamma, A, k must be > 0 and sigma >= 0")
    x = gamma / k
    c1 = math.log1p(x) / gamma
    # (1 + x)^(1 + 1/x) computed in log-space for numerical stability
    log_term = (1.0 + 1.0 / x) * math.log1p(x)
    c2 = sigma * math.sqrt(gamma / (2.0 * A * k) * math.exp(log_term))
    return c1, c2


def quote_prices(
    fair: float,
    q_lots: float,
    c1: float,
    c2: float,
    extra_bid: float,
    extra_ask: float,
    min_half: float,
    max_half: float,
    max_skew: float,
) -> tuple[float, float]:
    """Continuous bid/ask before tick rounding. Always returns bid < ask."""
    skew = q_lots * c2
    skew = max(-max_skew, min(max_skew, skew))
    r = fair - skew
    half = max(min_half, min(max_half, c1 + 0.5 * c2))
    bid = r - half - max(0.0, extra_bid)
    ask = r + half + max(0.0, extra_ask)
    return bid, ask


def competitive_adjust(
    bid: float,
    ask: float,
    reservation: float,
    min_edge_bid: float,
    min_edge_ask: float,
    street_bid: int | None,
    street_ask: int | None,
) -> tuple[float, float]:
    """Join/improve the street's touch when it still pays our required edge.

    GLFT's k is estimated from where trades print, which is mostly where the
    *other* liquidity sits, so its spread tends to sit just behind the touch
    and the agent starves of benign flow. In a competitive book, fills go to
    the touch. We therefore move *up to* the touch (improving by one tick if
    the street spread is >= 3 ticks) but never closer to the reservation price
    than the required edge (min half-spread + adverse-selection overlays).
    The model quote is a floor on passiveness, never loosened.
    """
    if street_bid is not None and street_ask is not None:
        improve = 1 if street_ask - street_bid >= 3 else 0
        cb = street_bid + improve
        ca = street_ask - improve
        bid = max(bid, min(float(cb), reservation - min_edge_bid))
        ask = min(ask, max(float(ca), reservation + min_edge_ask))
    return bid, ask


def to_ticks(bid: float, ask: float) -> tuple[int, int]:
    """Round *away* from fair (never tighter than the model asked for)."""
    b = math.floor(bid)
    a = math.ceil(ask)
    if a <= b:  # only possible with degenerate inputs; keep a 1-tick market
        a = b + 1
    return b, a

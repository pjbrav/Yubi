"""Online, O(1)-per-update market-state estimators.

All estimators are exponentially weighted so they adapt to regime changes
without storing history, and all are robust to missing/degenerate input
(they simply hold their last value).

References
----------
* Volatility: RiskMetrics-style EWMA of squared mid changes.
* Fill intensity  lambda(delta) = A * exp(-k * delta): Avellaneda & Stoikov
  (2008); estimated here by exponential MLE on trade depth (k = 1/E[depth]).
* Order-flow imbalance: Cont, Kukanov & Stoikov (2014), "The price impact of
  order book events".
* VPIN: Easley, Lopez de Prado & O'Hara (2012), "Flow toxicity and liquidity
  in a high-frequency world" (volume-clock buckets, |B - S| / V).
* Markouts: standard dealer practice - mid move after our fill, signed against
  us, is the realised adverse-selection cost of that fill.
"""

from __future__ import annotations

import math
from collections import deque

from mm.core.types import BookSnapshot, OwnFill, Side, Trade


def ewma_alpha(halflife: float) -> float:
    if halflife <= 0:
        return 1.0
    return 1.0 - 0.5 ** (1.0 / halflife)


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def microprice(book: BookSnapshot) -> float:
    """Imbalance-weighted mid (Stoikov 2018's first-order microprice)."""
    (bp, bq), (ap, aq) = book.bids[0], book.asks[0]
    tot = bq + aq
    if tot <= 0:
        return (bp + ap) / 2.0
    return (bp * aq + ap * bq) / tot


class VolatilityEstimator:
    """EWMA of squared mid increments, plus a jump detector."""

    def __init__(self, halflife: float, floor: float, jump_z: float, jump_min: float):
        self.a = ewma_alpha(halflife)
        self.floor = floor
        self.jump_z = jump_z
        self.jump_min = jump_min
        self.var: float | None = None
        self.prev: float | None = None
        self.last_jump = False
        self.jumps = 0

    @property
    def sigma(self) -> float:
        if self.var is None:
            return self.floor
        return max(self.floor, math.sqrt(self.var))

    def update(self, mid: float) -> None:
        self.last_jump = False
        if self.prev is not None:
            d = mid - self.prev
            sig = self.sigma
            if abs(d) > max(self.jump_z * sig, self.jump_min):
                self.last_jump = True
                self.jumps += 1
            d2 = d * d
            self.var = d2 if self.var is None else self.var + self.a * (d2 - self.var)
        self.prev = mid


class IntensityEstimator:
    """Estimates A (trades/step) and k (1/ticks) of lambda(d)=A*exp(-k d)."""

    def __init__(self, halflife: float, k_min: float, k_max: float, a_min: float, a_max: float):
        self.a = ewma_alpha(halflife)
        self.k_bounds = (k_min, k_max)
        self.a_bounds = (a_min, a_max)
        self.rate = 1.0          # prior: one trade per step
        self.mean_depth = 2.0    # prior: trades occur 2 ticks from mid

    def update(self, trades: tuple[Trade, ...], ref_mid: float | None) -> None:
        self.rate += self.a * (len(trades) - self.rate)
        if ref_mid is None or not trades:
            return
        # per-trade update of mean depth, bounded weight per step
        for tr in trades:
            depth = abs(tr.price - ref_mid)
            self.mean_depth += self.a * (max(depth, 0.5) - self.mean_depth)

    @property
    def A(self) -> float:
        return clamp(self.rate, *self.a_bounds)

    @property
    def k(self) -> float:
        return clamp(1.0 / max(self.mean_depth, 1e-9), *self.k_bounds)


class FlowImbalance:
    """EWMA signed aggressor volume / EWMA total volume, in [-1, 1]."""

    def __init__(self, halflife: float):
        self.a = ewma_alpha(halflife)
        self.signed = 0.0
        self.total = 0.0

    def update(self, trades: tuple[Trade, ...]) -> None:
        s = 0
        v = 0
        for tr in trades:
            s += int(tr.aggressor) * tr.qty
            v += tr.qty
        self.signed += self.a * (s - self.signed)
        self.total += self.a * (v - self.total)

    @property
    def value(self) -> float:
        if self.total <= 1e-12:
            return 0.0
        return clamp(self.signed / self.total, -1.0, 1.0)


class OrderFlowImbalance:
    """Best-level OFI (Cont-Kukanov-Stoikov), normalised by EWMA |e|."""

    def __init__(self, halflife: float):
        self.a = ewma_alpha(halflife)
        self.prev: BookSnapshot | None = None
        self.e = 0.0
        self.abs_e = 0.0

    def update(self, book: BookSnapshot) -> None:
        p = self.prev
        self.prev = book
        if p is None or not p.is_two_sided:
            return
        (pb, qb), (pa, qa) = book.bids[0], book.asks[0]
        (pb0, qb0), (pa0, qa0) = p.bids[0], p.asks[0]
        e = 0
        if pb >= pb0:
            e += qb
        if pb <= pb0:
            e -= qb0
        if pa <= pa0:
            e -= qa
        if pa >= pa0:
            e += qa0
        self.e += self.a * (e - self.e)
        self.abs_e += self.a * (abs(e) - self.abs_e)

    @property
    def value(self) -> float:
        if self.abs_e <= 1e-12:
            return 0.0
        return clamp(self.e / self.abs_e, -1.0, 1.0)


class VPIN:
    """Volume-synchronised probability of informed trading (volume clock)."""

    def __init__(self, n_buckets: int, bucket_min: int):
        self.n = n_buckets
        self.bucket_min = bucket_min
        self.bucket_size = float(bucket_min)
        self.buy = 0.0
        self.sell = 0.0
        self.imbalances: deque[float] = deque(maxlen=n_buckets)
        self.vol_rate = 0.0
        self._a = ewma_alpha(50.0)

    def update(self, trades: tuple[Trade, ...]) -> None:
        step_vol = 0
        for tr in trades:
            q = float(tr.qty)
            step_vol += tr.qty
            while q > 0:
                room = self.bucket_size - (self.buy + self.sell)
                take = q if q < room else room
                if tr.aggressor is Side.BUY:
                    self.buy += take
                else:
                    self.sell += take
                q -= take
                if self.buy + self.sell >= self.bucket_size - 1e-9:
                    self.imbalances.append(abs(self.buy - self.sell) / self.bucket_size)
                    self.buy = self.sell = 0.0
                    # adapt bucket to ~5 steps of volume (volume clock)
                    self.bucket_size = max(float(self.bucket_min), 5.0 * self.vol_rate)
        self.vol_rate += self._a * (step_vol - self.vol_rate)

    @property
    def value(self) -> float:
        if not self.imbalances:
            return 0.0
        return sum(self.imbalances) / len(self.imbalances)


class MarkoutTracker:
    """Measures realised adverse selection of our own fills, per side.

    For a fill on side s at mid m0, the adverse markout at horizon H is
    s * (m_H - m0): negative means price moved against us after we traded.
    """

    def __init__(self, horizon: int, halflife: float, time_halflife: float = 300.0):
        self.h = horizon
        self.a = ewma_alpha(halflife)
        # Decay toward zero in *time* as well as per fill: otherwise a burst of
        # bad markouts widens quotes, fills stop, and the penalty can never
        # decay (an absorbing "starvation" state).
        self.decay = 0.5 ** (1.0 / time_halflife)
        self.last_step: int | None = None
        self.pending: deque[tuple[int, Side, int, int, float]] = deque()
        self.ewma = {Side.BUY: 0.0, Side.SELL: 0.0}
        self.ewm2 = {Side.BUY: 0.0, Side.SELL: 0.0}   # EWMA of squared samples
        self.n = {Side.BUY: 0, Side.SELL: 0}
        self.total_adverse = 0.0    # qty-weighted, tick-lots
        self.total_edge = 0.0       # qty-weighted realised edge at horizon
        self.total_qty = 0
        self.matured = 0

    def on_fills(self, step: int, fills: tuple[OwnFill, ...], mid: float) -> None:
        for f in fills:
            self.pending.append((step, f.side, f.price, f.qty, mid))

    def update(self, step: int, mid: float, clip: float = math.inf) -> None:
        if self.last_step is not None and step > self.last_step:
            f = self.decay ** (step - self.last_step)
            self.ewma[Side.BUY] *= f
            self.ewma[Side.SELL] *= f
        self.last_step = step
        while self.pending and self.pending[0][0] + self.h <= step:
            _, side, px, qty, m0 = self.pending.popleft()
            s = int(side)
            adverse = s * (mid - m0)
            # winsorise: an unpredictable jump is not evidence of *informed*
            # flow; let it move the estimate but not dominate it
            sample = max(-clip, min(clip, adverse))
            self.ewma[side] += self.a * (sample - self.ewma[side])
            self.ewm2[side] += self.a * (sample * sample - self.ewm2[side])
            self.n[side] += 1
            self.total_adverse += adverse * qty
            self.total_edge += s * (mid - px) * qty
            self.total_qty += qty
            self.matured += 1

    def std_error(self, side: Side) -> float:
        """Standard error of the EWMA mean (effective n of an EWMA = (2-a)/a)."""
        n = self.n[side]
        if n < 2:
            return math.inf
        var = max(0.0, self.ewm2[side] - self.ewma[side] ** 2)
        n_eff = min(float(n), (2.0 - self.a) / self.a)
        return math.sqrt(var / n_eff)

    def penalty(self, side: Side, z: float = 1.0) -> float:
        """Ticks of extra half-spread warranted on ``side`` (>= 0).

        ``max(0, -mean)`` of a *noisy* mean is biased upward (pure noise would
        widen quotes half of the time). Only adverse selection that is
        significant at ``z`` standard errors is priced, and only the excess.
        """
        se = self.std_error(side)
        if math.isinf(se):
            return 0.0
        return max(0.0, -self.ewma[side] - z * se)

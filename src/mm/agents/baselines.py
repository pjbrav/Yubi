"""Reference strategies used as benchmarks / opponents.

* ``NaiveMM``  - symmetric fixed spread around the mid, cancel/replace every
  step, hard inventory cap. The "textbook" first attempt.
* ``ASMM``     - classical Avellaneda-Stoikov (2008) with EWMA volatility and
  fixed k, inventory skew, no toxicity defences (Hummingbot-style AS).
* ``TouchMM``  - joins the best bid and best ask every step with a hard
  inventory cap: the simplest "pure market making" bot, and the strongest
  naive competitor for queue-driven fills on real 1-tick-spread markets.
* ``GLFTGridMM`` - port of hftbacktest's published example
  ``gridtrading_glft_mm`` (GLFT quotes calibrated online, laid out as a
  20-order grid per side). The strongest real-product baseline on recorded
  Binance data.
"""

from __future__ import annotations

import math

from mm.agents.base import Strategy
from mm.core.types import Action, CancelOrder, Observation, PlaceOrder, Side


def _capped_quotes(
    obs: Observation, bid: int, ask: int, size: int, max_pos: int
) -> list[Action]:
    acts: list[Action] = [CancelOrder(o.order_id) for o in obs.open_orders]
    bb, ba = obs.book.best_bid, obs.book.best_ask
    pos = obs.position
    if bb is None or ba is None:
        return acts
    bid = min(bid, ba - 1)
    ask = max(ask, bb + 1)
    qb = min(size, max_pos - pos)
    qa = min(size, max_pos + pos)
    if qb > 0 and bid >= 1:
        acts.append(PlaceOrder(Side.BUY, bid, qb))
    if qa > 0:
        acts.append(PlaceOrder(Side.SELL, ask, qa))
    return acts


class NaiveMM(Strategy):
    def __init__(self, name: str = "naive", half_spread: int = 2, size: int = 5, max_position: int = 100):
        self.name = name
        self.h = half_spread
        self.size = size
        self.max_position = max_position

    def on_observation(self, obs: Observation) -> list[Action]:
        mid = obs.book.mid
        if mid is None:
            return [CancelOrder(o.order_id) for o in obs.open_orders]
        return _capped_quotes(
            obs, math.floor(mid - self.h), math.ceil(mid + self.h), self.size, self.max_position
        )


class ASMM(Strategy):
    def __init__(
        self,
        name: str = "avellaneda",
        gamma: float = 0.05,
        k: float = 0.5,
        horizon_steps: float = 50.0,
        session_steps: int = 3000,
        size: int = 5,
        max_position: int = 100,
        vol_halflife: float = 30.0,
    ):
        self.name = name
        self.gamma = gamma
        self.k = k
        self.horizon = horizon_steps
        self.T = session_steps
        self.size = size
        self.max_position = max_position
        self.a = 1.0 - 0.5 ** (1.0 / vol_halflife)
        self.var = 1.0
        self.prev: float | None = None

    def on_observation(self, obs: Observation) -> list[Action]:
        mid = obs.book.mid
        if mid is None:
            return [CancelOrder(o.order_id) for o in obs.open_orders]
        if self.prev is not None:
            d = mid - self.prev
            self.var += self.a * (d * d - self.var)
        self.prev = mid
        tau = self.horizon * max(0.0, (self.T - obs.step) / self.T)
        q = obs.position / self.size
        g, s2 = self.gamma, max(self.var, 0.0625)
        r = mid - q * g * s2 * tau
        spread = g * s2 * tau + (2.0 / g) * math.log1p(g / self.k)
        half = max(1.0, spread / 2.0)
        return _capped_quotes(
            obs, math.floor(r - half), math.ceil(r + half), self.size, self.max_position
        )


class TouchMM(Strategy):
    def __init__(self, name: str = "touch", size: int = 5, max_position: int = 100):
        self.name = name
        self.size = size
        self.max_position = max_position

    def on_observation(self, obs: Observation) -> list[Action]:
        bb, ba = obs.book.best_bid, obs.book.best_ask
        if bb is None or ba is None:
            return [CancelOrder(o.order_id) for o in obs.open_orders]
        want = {Side.BUY: bb, Side.SELL: ba}
        acts: list[Action] = []
        live = {Side.BUY: 0, Side.SELL: 0}
        for o in obs.open_orders:   # keep orders already at the touch (queue priority)
            if o.price == want[o.side] and live[o.side] == 0:
                live[o.side] = o.qty
            else:
                acts.append(CancelOrder(o.order_id))
        pos = obs.position
        room = {Side.BUY: self.max_position - pos, Side.SELL: self.max_position + pos}
        for side in (Side.BUY, Side.SELL):
            if live[side] > room[side]:
                acts.extend(CancelOrder(o.order_id) for o in obs.open_orders
                            if o.side == side and o.price == want[side])
                live[side] = 0
            q = min(self.size, room[side])
            if live[side] == 0 and q > 0:
                acts.append(PlaceOrder(side, want[side], q))
        return acts


class GLFTGridMM(Strategy):
    """Port of hftbacktest's example ``gridtrading_glft_mm``
    (``examples/GLFT Market Making Model and Grid Trading.ipynb``, nkaz001/hftbacktest
    at commit 5f3ec40). Logic and parameters are unchanged: gamma = 0.05, delta = 1,
    adj1 = 1, adj2 = 0.05, a grid of 20 orders per side spaced by the rounded
    half-spread, and new orders only while |position| < 20 orders.

    Adaptations, each the smallest that makes it run here:
    * ``order_qty`` is 5 lots, Aegis's quote size (the example uses 1 unit).
    * The example calibrates A, k and volatility on a 10-minute window
      (6000 steps of 100 ms) and does not quote before that. Simulator sessions
      are 3000 steps, so the window expands from ``warmup`` steps up to 6000.
      Its time unit (1 s = 10 steps) is kept.
    * Prices are integer ticks; orders are post-only, as the example's GTX.
    * ``max_position`` declares the exposure the example's own gate can reach:
      20 orders of inventory plus a full resting grid, i.e. 2 x 20 x order_qty.
    """

    def __init__(self, name: str = "glft_grid", order_qty: int = 5, grid_num: int = 20,
                 max_orders: int = 20, warmup: int = 300, window: int = 6000):
        self.name = name
        self.order_qty = order_qty
        self.grid_num = grid_num
        self.pos_gate = max_orders * order_qty
        self.max_position = 2 * self.pos_gate
        self.warmup = warmup
        self.window = window
        self.gamma, self.delta, self.adj1, self.adj2 = 0.05, 1.0, 1.0, 0.05
        self.depths: list[float] = []
        self.mid_chg: list[float] = []
        self.mid: float | None = None
        self.A = self.k = self.vol = math.nan

    # --- calibration (measure_trading_intensity + linear_regression of the example)
    def _calibrate(self, t: int) -> None:
        w = min(t + 1, self.window)
        hist = [0] * 500                    # events whose arrival-depth index is exactly j
        max_tick = 0
        for d in self.depths[-w:]:
            if not math.isfinite(d):
                continue
            tick = round(d / 0.5) - 1
            if tick < 0 or tick >= 500:
                continue
            hist[tick] += 1                 # example: out[:tick] += 1
            max_tick = max(max_tick, tick)
        lam, acc = [0.0] * max_tick, 0
        for j in range(max_tick - 1, -1, -1):
            acc += hist[j + 1] if j + 1 < 500 else 0
            lam[j] = acc
        if len(lam) > 2:
            lam = [x / (w / 10) for x in lam[:70]]
            xs = [i + 0.5 for i in range(len(lam))]
            ys = [math.log(x) for x in lam]
            n = len(xs)
            sx, sy = sum(xs), sum(ys)
            sx2 = sum(x * x for x in xs)
            sxy = sum(x * y for x, y in zip(xs, ys))
            slope = (n * sxy - sx * sy) / (n * sx2 - sx ** 2)
            self.A = math.exp((sy - slope * sx) / n)
            self.k = -slope
        chg = [c for c in self.mid_chg[-w:] if math.isfinite(c)]
        if chg:
            m = sum(chg) / len(chg)
            self.vol = math.sqrt(sum((c - m) ** 2 for c in chg) / len(chg)) * math.sqrt(10)

    def _coeff(self) -> tuple[float, float]:
        xi = g = self.gamma
        d, A, k = self.delta, self.A, self.k
        c1 = 1 / (xi * d) * math.log(1 + xi * d / k)
        c2 = math.sqrt(g / (2 * A * d * k) * ((1 + xi * d / k) ** (k / (xi * d) + 1)))
        return c1, c2

    def on_observation(self, obs: Observation) -> list[Action]:
        bb, ba = obs.book.best_bid, obs.book.best_ask
        if bb is None or ba is None:
            return [CancelOrder(o.order_id) for o in obs.open_orders]
        if self.mid is not None:            # market orders' arrival depth from the mid
            depth = -math.inf
            for tr in obs.trades:
                depth = max(depth, tr.price - self.mid if tr.aggressor is Side.BUY else self.mid - tr.price)
            self.depths.append(depth)
        else:
            self.depths.append(math.nan)
        prev, self.mid = self.mid, (bb + ba) / 2.0
        self.mid_chg.append(self.mid - prev if prev is not None else math.nan)
        t = len(self.mid_chg) - 1
        if t % 50 == 0 and t >= self.warmup - 1:
            self._calibrate(t)
        ok = all(math.isfinite(v) for v in (self.A, self.k, self.vol)) and self.A > 0 and self.k > 0
        if not ok:
            return [CancelOrder(o.order_id) for o in obs.open_orders]

        c1, c2 = self._coeff()
        half = (c1 + self.delta / 2 * c2 * self.vol) * self.adj1
        skew = c2 * self.vol * self.adj2
        pos = obs.position
        r = self.mid - skew * pos / self.order_qty
        bid = min(round(r - half), bb)
        ask = max(round(r + half), ba)
        gi = max(round(half), 1)
        bid = math.floor(bid / gi) * gi
        ask = math.ceil(ask / gi) * gi
        new_bids = {bid - i * gi for i in range(self.grid_num)} if pos < self.pos_gate else set()
        new_asks = {ask + i * gi for i in range(self.grid_num)} if pos > -self.pos_gate else set()
        new_bids = {p for p in new_bids if 1 <= p < ba}
        new_asks = {p for p in new_asks if p > bb}

        acts: list[Action] = []
        have = {Side.BUY: set(), Side.SELL: set()}
        for o in obs.open_orders:
            want = new_bids if o.side is Side.BUY else new_asks
            if o.price in want and o.price not in have[o.side]:
                have[o.side].add(o.price)
            else:
                acts.append(CancelOrder(o.order_id))
        acts += [PlaceOrder(Side.BUY, p, self.order_qty) for p in sorted(new_bids - have[Side.BUY], reverse=True)]
        acts += [PlaceOrder(Side.SELL, p, self.order_qty) for p in sorted(new_asks - have[Side.SELL])]
        return acts

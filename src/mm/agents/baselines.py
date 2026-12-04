"""Reference strategies used as benchmarks / opponents.

* ``NaiveMM``  - symmetric fixed spread around the mid, cancel/replace every
  step, hard inventory cap. The "textbook" first attempt.
* ``ASMM``     - classical Avellaneda-Stoikov (2008) with EWMA volatility and
  fixed k, inventory skew, no toxicity defences (Hummingbot-style AS).
* ``TouchMM``  - joins the best bid and best ask every step with a hard
  inventory cap: the simplest "pure market making" bot, and the strongest
  naive competitor for queue-driven fills on real 1-tick-spread markets.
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

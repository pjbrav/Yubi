"""Discrete-event market simulator with adversarial order flow.

One step = one exchange "tick" (think ~100 ms). Event order within a step is
chosen so that market makers are always *one step stale* relative to the
fundamental value V, which is what creates adverse selection:

  1. V moves: diffusion + drift + compound-Poisson jumps (+ crisis shock)
  2. Snipers (latency arbitrageurs) pick off any quote mispriced vs. new V
  3. Takers arrive in random order: noise (uninformed), informed (trade only
     with edge vs V), momentum (chase recent mid moves)
  4. Background liquidity provider re-centres its ladder on a lagged, noisy
     estimate of V (it can *take* stale MM quotes when repricing)
  5. Market makers observe and act, in a random order each step

Independent RNG streams per component give *common random numbers*: when the
same (params, seed) is run with different strategies, the exogenous flow is
identical, so PnL differences are attributable to the strategy and paired
statistical tests are valid.

Ledger is exact integer arithmetic; conservation (sum cash == 0,
sum position == 0) is checked every step.
"""

from __future__ import annotations

import math
import random
import time
from collections import deque
from dataclasses import dataclass, field

from mm.agents.base import Strategy
from mm.core.types import (
    CancelOrder,
    Fill,
    Observation,
    OwnFill,
    PlaceOrder,
    Side,
    Trade,
)
from mm.exchange.order_book import OrderBook
from mm.sim.scenarios import MarketParams

ENV_OWNERS = ("lp", "noise", "informed", "sniper", "momentum")


def poisson(rng: random.Random, lam: float) -> int:
    if lam <= 0:
        return 0
    if lam > 30:  # normal approximation, never hit with default ranges
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    L = math.exp(-lam)
    k, p = 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def geometric(rng: random.Random, mean: float) -> int:
    if mean <= 1.0:
        return 1
    p = 1.0 / mean
    u = rng.random()
    return 1 + int(math.log(1.0 - u) / math.log(1.0 - p))


@dataclass
class FillRecord:
    step: int
    side: Side
    price: int
    qty: int
    counterparty: str
    fundamental: float


@dataclass
class StrategyTrace:
    name: str
    max_position: int
    mtm: list[float] = field(default_factory=list)
    inventory: list[int] = field(default_factory=list)
    fills: list[FillRecord] = field(default_factory=list)
    errors: int = 0
    actions: int = 0


class Market:
    def __init__(
        self,
        params: MarketParams,
        strategies: list[Strategy],
        seed: int,
        invariant_every: int = 1,
        book_check_every: int = 50,
    ):
        names = [s.name for s in strategies]
        if len(set(names)) != len(names) or set(names) & set(ENV_OWNERS):
            raise ValueError("strategy names must be unique and not reserved")
        self.p = params
        self.strategies = strategies
        self.book = OrderBook()
        base = seed * 1_000_003
        self.rng_v = random.Random(base + 1)
        self.rng_noise = random.Random(base + 2)
        self.rng_inf = random.Random(base + 3)
        self.rng_lp = random.Random(base + 4)
        self.rng_mom = random.Random(base + 5)
        self.rng_order = random.Random(base + 6)
        self.rng_regime = random.Random(base + 7)

        self.V = params.v0
        self.lp_est = params.v0
        self.toxic_regime = False
        self.cash: dict[str, int] = {n: 0 for n in (*names, *ENV_OWNERS)}
        self.pos: dict[str, int] = {n: 0 for n in (*names, *ENV_OWNERS)}
        self._strat_names = set(names)
        self._fill_buf: dict[str, list[OwnFill]] = {n: [] for n in names}
        self._trade_buf: dict[str, list[Trade]] = {n: [] for n in names}
        self.traces = {s.name: StrategyTrace(s.name, s.max_position) for s in strategies}
        self.mids: list[float] = []
        self.values: list[float] = []
        self._mid_hist: deque[float] = deque(maxlen=max(2, params.momentum_lookback + 1))
        self.violations: list[str] = []
        self.invariant_every = invariant_every
        self.book_check_every = book_check_every
        self.t = 0
        n = params.n_steps
        self.crisis = (
            (int(params.crisis_start * n), int(params.crisis_end * n))
            if 0 <= params.crisis_start < params.crisis_end
            else None
        )
        self.wall_time = 0.0
        self.total_fills = 0

    # ---------------------------------------------------------------- ledger
    def _settle(self, fills: tuple[Fill, ...]) -> None:
        for f in fills:
            maker_side = f.aggressor.opposite
            buyer, seller = (f.taker, f.maker) if f.aggressor is Side.BUY else (f.maker, f.taker)
            notional = f.price * f.qty
            self.pos[buyer] += f.qty
            self.cash[buyer] -= notional
            self.pos[seller] -= f.qty
            self.cash[seller] += notional
            self.total_fills += 1
            tr = Trade(f.price, f.qty, f.aggressor)
            for n in self._strat_names:
                self._trade_buf[n].append(tr)
            if f.maker in self._strat_names:
                self._fill_buf[f.maker].append(OwnFill(f.fill_id, f.maker_order_id, maker_side, f.price, f.qty))
                self.traces[f.maker].fills.append(
                    FillRecord(self.t, maker_side, f.price, f.qty, f.taker, self.V))
            if f.taker in self._strat_names:
                self._fill_buf[f.taker].append(OwnFill(f.fill_id, f.taker_order_id, f.aggressor, f.price, f.qty))
                self.traces[f.taker].fills.append(
                    FillRecord(self.t, f.aggressor, f.price, f.qty, f.maker, self.V))

    # ------------------------------------------------------------ components
    def _in_crisis(self) -> bool:
        return self.crisis is not None and self.crisis[0] <= self.t < self.crisis[1]

    def _move_fundamental(self) -> None:
        p = self.p
        if p.regime_switch_prob > 0 and self.rng_regime.random() < p.regime_switch_prob:
            self.toxic_regime = not self.toxic_regime
        dv = p.drift + p.sigma * self.rng_v.gauss(0.0, 1.0)
        if self.rng_v.random() < p.jump_prob:
            j = self.rng_v.expovariate(1.0 / max(p.jump_mean, 1e-9))
            dv += j if self.rng_v.random() < 0.5 else -j
        if self.crisis is not None and self.t == self.crisis[0]:
            dv += p.crisis_jump
        self.V = max(50.0, self.V + dv)

    def _snipers(self) -> None:
        if not self.p.snipers:
            return
        edge = 3.0
        ba, bb = self.book.best_ask(), self.book.best_bid()
        if ba is not None and ba < self.V - edge:
            r = self.book.submit_ioc("sniper", Side.BUY, self.p.sniper_max_qty, math.floor(self.V - edge))
            self._settle(r.fills)
        if bb is not None and bb > self.V + edge:
            r = self.book.submit_ioc("sniper", Side.SELL, self.p.sniper_max_qty, math.ceil(self.V + edge))
            self._settle(r.fills)

    def _takers(self) -> None:
        p = self.p
        arrivals: list[str] = []
        arrivals += ["noise"] * poisson(self.rng_noise, p.noise_rate)
        inf_rate = p.informed_rate * (p.toxic_informed_mult if self.toxic_regime else 1.0)
        arrivals += ["informed"] * poisson(self.rng_inf, inf_rate)
        if p.momentum_rate > 0:
            arrivals += ["momentum"] * poisson(self.rng_mom, p.momentum_rate)
        self.rng_order.shuffle(arrivals)
        for kind in arrivals:
            if kind == "noise":
                side = Side.BUY if self.rng_noise.random() < 0.5 else Side.SELL
                r = self.book.submit_ioc("noise", side, geometric(self.rng_noise, p.noise_size))
                self._settle(r.fills)
            elif kind == "informed":
                q = geometric(self.rng_inf, p.informed_size)
                ba, bb = self.book.best_ask(), self.book.best_bid()
                if ba is not None and self.V - ba >= p.informed_edge:
                    r = self.book.submit_ioc("informed", Side.BUY, q, math.floor(self.V - p.informed_edge))
                    self._settle(r.fills)
                elif bb is not None and bb - self.V >= p.informed_edge:
                    r = self.book.submit_ioc("informed", Side.SELL, q, math.ceil(self.V + p.informed_edge))
                    self._settle(r.fills)
            else:  # momentum
                q = geometric(self.rng_mom, p.noise_size)
                if len(self._mid_hist) >= 2:
                    d = self._mid_hist[-1] - self._mid_hist[0]
                    if d != 0:
                        side = Side.BUY if d > 0 else Side.SELL
                        r = self.book.submit_ioc("momentum", side, q)
                        self._settle(r.fills)

    def _liquidity_provider(self) -> None:
        p = self.p
        target = self.V + p.lp_noise * self.rng_lp.gauss(0.0, 1.0)
        self.lp_est += p.lp_lag * (target - self.lp_est)
        half = p.lp_half_spread + 0.5 * p.sigma
        size = p.lp_size
        if self._in_crisis():
            half *= p.crisis_lp_mult
            size = max(1, size // 3)
        top_bid = math.floor(self.lp_est - half)
        top_ask = math.ceil(self.lp_est + half)
        if top_ask <= top_bid:
            top_ask = top_bid + 1
        desired = {(Side.BUY, top_bid - i) for i in range(p.lp_levels) if top_bid - i >= 1}
        desired |= {(Side.SELL, top_ask + i) for i in range(p.lp_levels)}
        have = set()
        for o in self.book.open_orders("lp"):
            key = (o.side, o.price)
            if key in desired and key not in have:
                have.add(key)
            else:
                self.book.cancel(o.order_id, "lp")
        # place missing levels nearest-first; LP is NOT post-only: it can
        # take stale MM quotes while repricing (another adverse channel)
        for side in (Side.BUY, Side.SELL):
            keys = sorted((k for k in desired - have if k[0] is side),
                          key=lambda k: -k[1] if side is Side.BUY else k[1])
            for _, px in keys:
                r = self.book.submit_limit("lp", side, px, size, post_only=False)
                self._settle(r.fills)

    def _market_makers(self) -> None:
        order = list(self.strategies)
        self.rng_order.shuffle(order)
        snap = None
        for s in order:
            n = s.name
            if snap is None:
                snap = self.book.snapshot(5)
            obs = Observation(
                step=self.t,
                book=snap,
                trades=tuple(self._trade_buf[n]),
                fills=tuple(self._fill_buf[n]),
                position=self.pos[n],
                cash=self.cash[n],
                open_orders=self.book.open_orders(n),
            )
            self._trade_buf[n].clear()
            self._fill_buf[n].clear()
            tr = self.traces[n]
            try:
                actions = s.on_observation(obs)
            except Exception:  # a crashing agent must not take down the venue
                tr.errors += 1
                self.book.cancel_all(n)
                continue
            for a in actions or ():
                tr.actions += 1
                if isinstance(a, CancelOrder):
                    if self.book.cancel(a.order_id, n):
                        snap = None
                elif isinstance(a, PlaceOrder):
                    r = self.book.submit_limit(n, a.side, a.price, a.qty, post_only=a.post_only)
                    if r.order_id is not None:
                        snap = None
                    self._settle(r.fills)

    # ------------------------------------------------------------ invariants
    def _check(self) -> None:
        if sum(self.cash.values()) != 0 or sum(self.pos.values()) != 0:
            self.violations.append(f"t={self.t} conservation broken")
        for s in self.strategies:
            lim = s.max_position
            if lim <= 0:
                continue
            pos = self.pos[s.name]
            buys = sells = 0
            for o in self.book.open_orders(s.name):
                if o.side is Side.BUY:
                    buys += o.qty
                else:
                    sells += o.qty
            if abs(pos) > lim:
                self.violations.append(f"t={self.t} {s.name} |position| {pos} > {lim}")
            if pos + buys > lim or pos - sells < -lim:
                self.violations.append(f"t={self.t} {s.name} worst-case exposure breach")
        if self.book_check_every and self.t % self.book_check_every == 0:
            for e in self.book.check_invariants():
                self.violations.append(f"t={self.t} book: {e}")

    # ------------------------------------------------------------------ run
    def step(self) -> None:
        self.book.step = self.t
        self._move_fundamental()
        self._snipers()
        self._takers()
        self._liquidity_provider()
        self._market_makers()
        mid = self.book.snapshot(1).mid
        mid = self.V if mid is None else mid
        self._mid_hist.append(mid)
        self.mids.append(mid)
        self.values.append(self.V)
        for n, tr in self.traces.items():
            tr.mtm.append(self.cash[n] + self.pos[n] * mid)
            tr.inventory.append(self.pos[n])
        if self.invariant_every and self.t % self.invariant_every == 0:
            self._check()
        self.t += 1

    def run(self) -> "Market":
        t0 = time.perf_counter()
        for _ in range(self.p.n_steps):
            self.step()
        for e in self.book.check_invariants():
            self.violations.append(f"final book: {e}")
        self.wall_time = time.perf_counter() - t0
        return self

    def final_pnl(self, name: str) -> float:
        """Mark-to-fundamental PnL (true economic value, tick-lots)."""
        return self.cash[name] + self.pos[name] * self.V

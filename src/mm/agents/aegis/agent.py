"""Aegis market-making agent.

Decision pipeline per observation (all O(1) in history length):

  observe -> validate -> ledger/reconcile -> update estimators
          -> fair value (microprice + flow alpha)
          -> GLFT reservation price & half-spread (inventory-aware)
          -> adverse-selection overlays (markouts, VPIN, jump cooldown)
          -> size scaling under toxicity
          -> RiskManager.shape -> reconcile vs live orders
          -> RiskManager.pre_trade_check -> actions
"""

from __future__ import annotations

import time

from mm.agents.aegis.config import AegisConfig
from mm.agents.aegis.estimators import (
    VPIN,
    FlowImbalance,
    IntensityEstimator,
    MarkoutTracker,
    OrderFlowImbalance,
    VolatilityEstimator,
    clamp,
    microprice,
)
from mm.agents.aegis.order_manager import FillLedger, reconcile
from mm.agents.aegis.pricing import competitive_adjust, glft_coefficients, quote_prices, to_ticks
from mm.agents.aegis.risk import Quote, RiskManager
from mm.agents.base import Strategy
from mm.core.types import Action, BookSnapshot, CancelOrder, Observation, Side


def exclude_own(book: BookSnapshot, open_orders) -> BookSnapshot:
    """Remove our own resting liquidity from the public book.

    Otherwise mid/microprice/OFI become self-referential: once we quote inside
    the street, the "market" mid is our own mid and the agent chases itself.
    """
    if not open_orders:
        return book
    own: dict[tuple[Side, int], int] = {}
    for o in open_orders:
        own[(o.side, o.price)] = own.get((o.side, o.price), 0) + o.qty

    def strip(levels, side):
        out = []
        for px, q in levels:
            q2 = q - own.get((side, px), 0)
            if q2 > 0:
                out.append((px, q2))
        return tuple(out)

    return BookSnapshot(strip(book.bids, Side.BUY), strip(book.asks, Side.SELL))


def _book_valid(book: BookSnapshot) -> bool:
    if not book.is_two_sided:
        return False
    bb, ba = book.bids[0], book.asks[0]
    if bb[0] >= ba[0] or bb[1] <= 0 or ba[1] <= 0:
        return False
    return True


class AegisAgent(Strategy):
    def __init__(self, cfg: AegisConfig | None = None, name: str = "aegis"):
        self.cfg = cfg or AegisConfig()
        self.name = name
        self.max_position = self.cfg.max_position
        c = self.cfg
        self.vol = VolatilityEstimator(c.vol_halflife, c.vol_floor, c.jump_z, c.jump_min_ticks)
        self.intensity = IntensityEstimator(c.intensity_halflife, c.k_min, c.k_max, c.a_min, c.a_max)
        self.flow = FlowImbalance(c.flow_halflife)
        self.ofi = OrderFlowImbalance(c.ofi_halflife)
        self.vpin = VPIN(c.vpin_buckets, c.vpin_bucket_min)
        self.markouts = MarkoutTracker(c.markout_horizon, c.markout_halflife)
        self.ledger = FillLedger()
        self.risk = RiskManager(c)
        self.prev_mid: float | None = None
        self.vpin_longrun: float | None = None
        self._vpin_lr_a = 1.0 - 0.5 ** (1.0 / c.vpin_longrun_halflife)
        self.cooldown = 0
        self.stale_count = 0
        self.reconcile_breaks = 0
        self.latencies_ns: list[int] = []
        self.last_state: dict = {}

    # ------------------------------------------------------------------ API
    def on_observation(self, obs: Observation) -> list[Action]:
        t0 = time.perf_counter_ns()
        actions = self._decide(obs)
        self.latencies_ns.append(time.perf_counter_ns() - t0)
        return actions

    # ------------------------------------------------------------- internal
    def _cancel_all(self, obs: Observation) -> list[Action]:
        acts: list[Action] = [CancelOrder(o.order_id) for o in obs.open_orders]
        return acts[: self.cfg.max_actions_per_step]

    def _decide(self, obs: Observation) -> list[Action]:
        cfg = self.cfg
        venue_book = obs.book
        book = exclude_own(venue_book, obs.open_orders)

        # 1. ledger: idempotent fill application, then reconcile with venue
        fresh = self.ledger.apply(obs.fills)
        if self.ledger.position != obs.position or self.ledger.cash != obs.cash:
            self.reconcile_breaks += 1
            self.ledger.resync(obs.position, obs.cash)
        position = obs.position  # venue is the source of truth

        # 2. data validation: a broken/one-sided/crossed book => flatten quotes
        if not _book_valid(book):
            self.stale_count += 1
            return self._cancel_all(obs)
        self.stale_count = 0
        mid = book.mid
        assert mid is not None

        # 3. estimators
        self.vol.update(mid)
        self.intensity.update(obs.trades, self.prev_mid)
        self.flow.update(obs.trades)
        self.ofi.update(book)
        self.vpin.update(obs.trades)
        # Fills happened *between* observations, so the reference mid is the
        # pre-fill mid (prev_mid), not the current one - using the current mid
        # would hide the part of the adverse move that already happened.
        ref_mid = self.prev_mid if self.prev_mid is not None else mid
        self.markouts.on_fills(obs.step, fresh, ref_mid)
        clip = max(3.0, 3.0 * self.vol.sigma * cfg.markout_horizon ** 0.5)
        self.markouts.update(obs.step, mid, clip)
        self.prev_mid = mid
        self.risk.update_pnl(obs.cash + position * mid)

        if self.vol.last_jump:
            self.cooldown = cfg.jump_cooldown
        elif self.cooldown > 0:
            self.cooldown -= 1

        sigma = self.vol.sigma
        A, k = self.intensity.A, self.intensity.k
        c1, c2 = glft_coefficients(cfg.gamma, sigma, A, k)

        # 4. fair value: microprice + bounded short-horizon flow alpha
        alpha_units = cfg.alpha_flow * self.flow.value + cfg.alpha_ofi * self.ofi.value
        alpha = clamp(alpha_units, -cfg.alpha_cap_sigmas, cfg.alpha_cap_sigmas) * max(sigma, 1.0)
        fair = microprice(book) + alpha

        # 5. adverse-selection overlays
        # VPIN of purely random flow is not zero (finite buckets), so toxicity
        # is measured relative to max(static floor, slow long-run VPIN).
        # Persistent toxicity is priced by markouts; VPIN reacts to *changes*.
        v = self.vpin.value
        if self.vpin.imbalances:
            self.vpin_longrun = v if self.vpin_longrun is None else (
                self.vpin_longrun + self._vpin_lr_a * (v - self.vpin_longrun))
        base = max(cfg.vpin_baseline, self.vpin_longrun or 0.0)
        vpin_excess = max(0.0, v - base)
        common = cfg.vpin_coef * vpin_excess * sigma
        if self.cooldown > 0:
            common += cfg.jump_widen_sigmas * sigma
        extra_bid = common + min(cfg.markout_cap, cfg.markout_coef * self.markouts.penalty(Side.BUY))
        extra_ask = common + min(cfg.markout_cap, cfg.markout_coef * self.markouts.penalty(Side.SELL))

        q_lots = position / cfg.base_size
        bid_f, ask_f = quote_prices(
            fair, q_lots, c1, c2, extra_bid, extra_ask,
            cfg.min_half_spread, cfg.max_half_spread, cfg.max_skew_ticks,
        )
        reservation = fair - max(-cfg.max_skew_ticks, min(cfg.max_skew_ticks, q_lots * c2))
        if cfg.join_touch:
            bid_f, ask_f = competitive_adjust(
                bid_f, ask_f, reservation,
                cfg.min_half_spread + extra_bid, cfg.min_half_spread + extra_ask,
                book.best_bid, book.best_ask,
            )
        bid_px, ask_px = to_ticks(bid_f, ask_f)

        # 6. size: shrink under toxicity / after jumps (less inventory at risk)
        tox_score = 2.0 * vpin_excess + (0.5 if self.cooldown > 0 else 0.0)
        frac = clamp(1.0 - tox_score, cfg.toxic_size_floor, 1.0)
        size = max(cfg.min_size, int(round(cfg.base_size * frac)))

        desired: dict[Side, Quote | None] = {Side.BUY: Quote(bid_px, size), Side.SELL: Quote(ask_px, size)}
        if cfg.min_street_spread and book.best_ask - book.best_bid < cfg.min_street_spread:
            for side in (Side.BUY, Side.SELL):
                if position * int(side) >= 0:     # would add to (or open) inventory
                    desired[side] = None
        shaped = self.risk.shape(desired, position, book)
        actions = reconcile(shaped, obs.open_orders, cfg.reprice_hysteresis)
        actions = self.risk.pre_trade_check(actions, position, obs.open_orders, mid)

        self.last_state = {
            "mid": mid, "fair": fair, "sigma": sigma, "A": A, "k": k, "c1": c1, "c2": c2,
            "vpin": self.vpin.value, "flow": self.flow.value, "ofi": self.ofi.value,
            "cooldown": self.cooldown, "bid": shaped[Side.BUY], "ask": shaped[Side.SELL],
        }
        return actions

    def diagnostics(self) -> dict:
        return {
            "halted": self.risk.halted,
            "halt_reason": self.risk.halt_reason,
            "blocked_orders": self.risk.blocked_orders,
            "rate_limited": self.risk.rate_limited,
            "reconcile_breaks": self.reconcile_breaks,
            "duplicate_fills_ignored": self.ledger.duplicates,
            "jumps_detected": self.vol.jumps,
            "markout_adverse_per_lot": (
                self.markouts.total_adverse / self.markouts.total_qty if self.markouts.total_qty else 0.0
            ),
        }

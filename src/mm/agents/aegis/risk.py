"""Risk layer: limits that hold *regardless* of what the pricing model says.

Two independent stages (defence in depth):

1. ``shape``  - turns the model's desired quotes into admissible quotes
   (inventory caps, reduce-only mode, fat-finger band, no-cross).
2. ``pre_trade_check`` - a final gate over the concrete action list. It
   re-derives worst-case exposure from the venue's open-order view and drops
   any order that *could* breach a limit if every resting order on that side
   were filled. Even a buggy pricing/order-management layer cannot push the
   agent past its limits.

Guaranteed invariants
---------------------
R1  position + (all live buy qty)  <= max_position
R2  position - (all live sell qty) >= -max_position
    (hence |position| <= max_position after any sequence of fills)
R3  every order is post-only, integer, qty in [1, max_order_size],
    price within ``price_band_ticks`` of the mid
R4  at most ``max_actions_per_step`` messages per decision (cancels first)
R5  once the kill switch trips it stays tripped (latched) and only
    inventory-reducing quotes are allowed
"""

from __future__ import annotations

from dataclasses import dataclass

from mm.agents.aegis.config import AegisConfig
from mm.core.types import Action, BookSnapshot, CancelOrder, OpenOrder, PlaceOrder, Side


@dataclass(frozen=True, slots=True)
class Quote:
    price: int
    qty: int


class RiskManager:
    def __init__(self, cfg: AegisConfig):
        self.cfg = cfg
        self.peak_mtm: float | None = None
        self.halted = False
        self.halt_reason = ""
        self.blocked_orders = 0
        self.rate_limited = 0

    # ---------------------------------------------------------- kill switch
    def update_pnl(self, mtm: float) -> None:
        if self.peak_mtm is None or mtm > self.peak_mtm:
            self.peak_mtm = mtm
        if self.halted:
            return
        if self.peak_mtm - mtm > self.cfg.max_drawdown:
            self.trip("max_drawdown")
        elif mtm < -self.cfg.max_loss:
            self.trip("max_loss")

    def trip(self, reason: str) -> None:
        if not self.halted:
            self.halted = True
            self.halt_reason = reason

    # ----------------------------------------------------------- stage 1
    def shape(
        self, desired: dict[Side, Quote | None], position: int, book: BookSnapshot
    ) -> dict[Side, Quote | None]:
        cfg = self.cfg
        mid = book.mid
        bb, ba = book.best_bid, book.best_ask
        out: dict[Side, Quote | None] = {}
        for side in (Side.BUY, Side.SELL):
            q = desired.get(side)
            if q is None or mid is None or bb is None or ba is None:
                out[side] = None
                continue
            price, qty = q.price, q.qty
            cap = cfg.max_position - position if side is Side.BUY else cfg.max_position + position
            if self.halted:
                reducing = (side is Side.BUY and position < 0) or (side is Side.SELL and position > 0)
                cap = min(cap, abs(position)) if reducing else 0
            qty = min(qty, cap, cfg.max_order_size)
            # post-only: never cross the opposite touch
            if side is Side.BUY:
                price = min(price, ba - 1)
            else:
                price = max(price, bb + 1)
            if qty <= 0 or price < 1 or abs(price - mid) > cfg.price_band_ticks:
                out[side] = None
                continue
            out[side] = Quote(int(price), int(qty))
        b, a = out.get(Side.BUY), out.get(Side.SELL)
        if b is not None and a is not None and b.price >= a.price:  # defensive; see pricing
            out[Side.BUY] = out[Side.SELL] = None
        return out

    # ----------------------------------------------------------- stage 2
    def pre_trade_check(
        self,
        actions: list[Action],
        position: int,
        open_orders: tuple[OpenOrder, ...],
        mid: float | None,
    ) -> list[Action]:
        cfg = self.cfg
        cancels = [a for a in actions if isinstance(a, CancelOrder)]
        places = [a for a in actions if isinstance(a, PlaceOrder)]
        cancel_ids = {c.order_id for c in cancels}

        live = list(open_orders)
        if not cfg.assume_cancel_latency:
            live = [o for o in live if o.order_id not in cancel_ids]
        buy_exp = sum(o.qty for o in live if o.side is Side.BUY)
        sell_exp = sum(o.qty for o in live if o.side is Side.SELL)

        out: list[Action] = []
        budget = cfg.max_actions_per_step
        for c in cancels:
            if budget <= 0:
                self.rate_limited += 1
                continue
            out.append(c)
            budget -= 1
        for p in places:
            if budget <= 0:
                self.rate_limited += 1
                continue
            if not self._order_ok(p, mid):
                self.blocked_orders += 1
                continue
            if p.side is Side.BUY:
                if position + buy_exp + p.qty > cfg.max_position:
                    self.blocked_orders += 1
                    continue
                if self.halted and (position >= 0 or buy_exp + p.qty > -position):
                    self.blocked_orders += 1
                    continue
                buy_exp += p.qty
            else:
                if position - sell_exp - p.qty < -cfg.max_position:
                    self.blocked_orders += 1
                    continue
                if self.halted and (position <= 0 or sell_exp + p.qty > position):
                    self.blocked_orders += 1
                    continue
                sell_exp += p.qty
            out.append(p)
            budget -= 1
        return out

    def _order_ok(self, p: PlaceOrder, mid: float | None) -> bool:
        cfg = self.cfg
        if type(p.price) is not int or type(p.qty) is not int:  # noqa: E721
            return False
        if not p.post_only:
            return False
        if not (1 <= p.qty <= cfg.max_order_size) or p.price < 1:
            return False
        if mid is None or abs(p.price - mid) > cfg.price_band_ticks:
            return False
        return True

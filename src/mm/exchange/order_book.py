"""Deterministic price-time-priority limit order book (central limit order book).

Data-structure choice
---------------------
* ``dict[price -> deque[Order]]`` per side: O(1) FIFO at a level (time priority).
* A sorted ``list[int]`` of active prices per side maintained with ``bisect``:
  insert/remove is O(L) in the number of *levels* (typically < 50), best price
  is O(1). For the level counts seen in a single-instrument book this beats a
  heap with lazy deletion in CPython because list memmove is C-speed.
* ``dict[order_id -> Order]``: O(1) cancel.
* ``dict[owner -> set[order_id]]``: O(1) per-owner open-order queries.

Invariants (asserted by ``check_invariants`` and property tests)
----------------------------------------------------------------
I1  The book is never crossed after an operation completes (best_bid < best_ask).
I2  Every resting order has qty > 0; empty levels are removed.
I3  Level index and order index are mutually consistent.
I4  An order can never be filled for more than its remaining quantity
    (no double fills): sum(fills for order) <= orig_qty.
I5  Self-trade prevention: an owner never trades with itself.
I6  Post-only orders never take liquidity.
"""

from __future__ import annotations

from bisect import bisect_left, insort
from collections import deque

from mm.core.types import (
    BookSnapshot,
    Fill,
    OpenOrder,
    Order,
    OrderStatus,
    Side,
    SubmitResult,
)

MAX_PRICE = 10**9
MAX_QTY = 10**7


class OrderBook:
    def __init__(self) -> None:
        self._levels: dict[Side, dict[int, deque[Order]]] = {Side.BUY: {}, Side.SELL: {}}
        # ascending sorted price lists; best bid = bids[-1], best ask = asks[0]
        self._prices: dict[Side, list[int]] = {Side.BUY: [], Side.SELL: []}
        self._orders: dict[int, Order] = {}
        self._by_owner: dict[str, set[int]] = {}
        self._next_order_id = 1
        self._next_fill_id = 1
        self._seq = 0
        self.step = 0
        self.self_trade_cancels = 0

    # ------------------------------------------------------------------ queries
    def best_bid(self) -> int | None:
        p = self._prices[Side.BUY]
        return p[-1] if p else None

    def best_ask(self) -> int | None:
        p = self._prices[Side.SELL]
        return p[0] if p else None

    def snapshot(self, depth: int = 5) -> BookSnapshot:
        bids = []
        for px in reversed(self._prices[Side.BUY][-depth:]):
            bids.append((px, sum(o.qty for o in self._levels[Side.BUY][px])))
        asks = []
        for px in self._prices[Side.SELL][:depth]:
            asks.append((px, sum(o.qty for o in self._levels[Side.SELL][px])))
        return BookSnapshot(tuple(bids), tuple(asks))

    def open_orders(self, owner: str) -> tuple[OpenOrder, ...]:
        ids = self._by_owner.get(owner)
        if not ids:
            return ()
        out = []
        for oid in sorted(ids):
            o = self._orders[oid]
            out.append(OpenOrder(o.order_id, o.side, o.price, o.qty))
        return tuple(out)

    def resting_totals(self, owner: str) -> tuple[int, int]:
        """(total resting buy qty, total resting sell qty) of ``owner``."""
        buys = sells = 0
        ids = self._by_owner.get(owner)
        if ids:
            orders = self._orders
            for oid in ids:
                o = orders[oid]
                if o.side is Side.BUY:
                    buys += o.qty
                else:
                    sells += o.qty
        return buys, sells

    def get_order(self, order_id: int) -> Order | None:
        return self._orders.get(order_id)

    def __len__(self) -> int:
        return len(self._orders)

    # --------------------------------------------------------------- mutations
    def submit_limit(
        self, owner: str, side: Side, price: int, qty: int, post_only: bool = False
    ) -> SubmitResult:
        err = self._validate(side, price, qty)
        if err:
            return SubmitResult(OrderStatus.REJECTED, None, (), err)
        if post_only and self._would_cross(side, price):
            return SubmitResult(OrderStatus.REJECTED, None, (), "post_only_would_cross")
        oid = self._new_order_id()
        fills, remaining = self._match(owner, oid, side, qty, price)
        if remaining == 0:
            return SubmitResult(OrderStatus.FILLED, oid, tuple(fills))
        self._rest(Order(oid, owner, side, price, remaining, qty, self._next_seq()))
        return SubmitResult(OrderStatus.ACCEPTED, oid, tuple(fills))

    def submit_ioc(
        self, owner: str, side: Side, qty: int, limit_price: int | None = None
    ) -> SubmitResult:
        """Immediate-or-cancel; ``limit_price=None`` is a market order."""
        if limit_price is None:
            limit_price = MAX_PRICE if side is Side.BUY else 1
        err = self._validate(side, limit_price, qty)
        if err:
            return SubmitResult(OrderStatus.REJECTED, None, (), err)
        oid = self._new_order_id()
        fills, remaining = self._match(owner, oid, side, qty, limit_price)
        if remaining == 0:
            st = OrderStatus.FILLED
        elif fills:
            st = OrderStatus.PARTIAL_IOC
        else:
            st = OrderStatus.EXPIRED_IOC
        return SubmitResult(st, oid, tuple(fills))

    def cancel(self, order_id: int, owner: str | None = None) -> bool:
        o = self._orders.get(order_id)
        if o is None or (owner is not None and o.owner != owner):
            return False
        self._remove_resting(o)
        return True

    def cancel_all(self, owner: str) -> int:
        ids = list(self._by_owner.get(owner, ()))
        for oid in ids:
            self._remove_resting(self._orders[oid])
        return len(ids)

    # ---------------------------------------------------------------- internal
    @staticmethod
    def _validate(side: Side, price: int, qty: int) -> str:
        if not isinstance(side, Side):
            return "bad_side"
        if type(price) is not int or type(qty) is not int:  # noqa: E721 (reject bool/float)
            return "non_integer"
        if not (1 <= price <= MAX_PRICE):
            return "price_out_of_range"
        if not (1 <= qty <= MAX_QTY):
            return "qty_out_of_range"
        return ""

    def _would_cross(self, side: Side, price: int) -> bool:
        if side is Side.BUY:
            ba = self.best_ask()
            return ba is not None and price >= ba
        bb = self.best_bid()
        return bb is not None and price <= bb

    def _new_order_id(self) -> int:
        oid = self._next_order_id
        self._next_order_id += 1
        return oid

    def _next_seq(self) -> int:
        self._seq += 1
        return self._seq

    def _match(
        self, owner: str, taker_oid: int, side: Side, qty: int, limit: int
    ) -> tuple[list[Fill], int]:
        fills: list[Fill] = []
        opp = side.opposite
        prices = self._prices[opp]
        levels = self._levels[opp]
        remaining = qty
        while remaining > 0 and prices:
            best = prices[-1] if opp is Side.BUY else prices[0]
            if (side is Side.BUY and best > limit) or (side is Side.SELL and best < limit):
                break
            queue = levels[best]
            while remaining > 0 and queue:
                maker = queue[0]
                if maker.owner == owner:
                    # I5 self-trade prevention: cancel the resting (passive) order
                    self.self_trade_cancels += 1
                    self._remove_resting(maker)
                    if best not in levels:  # level vanished
                        break
                    continue
                q = maker.qty if maker.qty < remaining else remaining
                maker.qty -= q
                remaining -= q
                fills.append(
                    Fill(
                        self._next_fill_id, self.step, maker.owner, owner,
                        maker.order_id, taker_oid, best, q, side,
                    )
                )
                self._next_fill_id += 1
                if maker.qty == 0:
                    self._remove_resting(maker)
            # loop re-reads best price (level may have been deleted)
        return fills, remaining

    def _rest(self, o: Order) -> None:
        levels = self._levels[o.side]
        q = levels.get(o.price)
        if q is None:
            q = deque()
            levels[o.price] = q
            insort(self._prices[o.side], o.price)
        q.append(o)
        self._orders[o.order_id] = o
        self._by_owner.setdefault(o.owner, set()).add(o.order_id)

    def _remove_resting(self, o: Order) -> None:
        levels = self._levels[o.side]
        q = levels[o.price]
        q.remove(o)  # O(n) at the level, n is small; head removal is the common case
        if not q:
            del levels[o.price]
            prices = self._prices[o.side]
            del prices[bisect_left(prices, o.price)]
        del self._orders[o.order_id]
        s = self._by_owner[o.owner]
        s.discard(o.order_id)
        if not s:
            del self._by_owner[o.owner]

    # -------------------------------------------------------------- invariants
    def check_invariants(self) -> list[str]:
        errs: list[str] = []
        bb, ba = self.best_bid(), self.best_ask()
        if bb is not None and ba is not None and bb >= ba:
            errs.append(f"I1 crossed book bid={bb} ask={ba}")
        n = 0
        for side in (Side.BUY, Side.SELL):
            if sorted(self._levels[side]) != self._prices[side]:
                errs.append(f"I3 price index mismatch on {side.name}")
            last_seq = {}
            for px, q in self._levels[side].items():
                if not q:
                    errs.append(f"I2 empty level {side.name}@{px}")
                for o in q:
                    n += 1
                    if o.qty <= 0 or o.qty > o.orig_qty:
                        errs.append(f"I2/I4 bad qty on order {o.order_id}")
                    if o.price != px or o.side is not side:
                        errs.append(f"I3 order {o.order_id} on wrong level")
                    if self._orders.get(o.order_id) is not o:
                        errs.append(f"I3 order {o.order_id} missing from index")
                    if last_seq.get(px, -1) >= o.seq:
                        errs.append(f"time priority violated at {px}")
                    last_seq[px] = o.seq
        if n != len(self._orders):
            errs.append("I3 order index size mismatch")
        return errs

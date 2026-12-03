"""Order management: fill ledger (idempotent) and quote reconciliation."""

from __future__ import annotations

from collections import deque

from mm.agents.aegis.risk import Quote
from mm.core.types import Action, CancelOrder, OpenOrder, OwnFill, PlaceOrder, Side


class FillLedger:
    """Position/cash from our own fills, idempotent under duplicate delivery.

    Duplicate or replayed fill messages (a real failure mode of FIX drop-copies
    and websocket reconnects) must never double-count inventory. Fill ids are
    remembered in a bounded window; anything at or below the eviction
    watermark is treated as already seen.
    """

    def __init__(self, window: int = 8192):
        self.position = 0
        self.cash = 0
        self._seen: set[int] = set()
        self._order: deque[int] = deque()
        self._window = window
        self._watermark = 0
        self.duplicates = 0

    def apply(self, fills: tuple[OwnFill, ...]) -> tuple[OwnFill, ...]:
        fresh = []
        for f in fills:
            if f.fill_id in self._seen or f.fill_id <= self._watermark:
                self.duplicates += 1
                continue
            self._seen.add(f.fill_id)
            self._order.append(f.fill_id)
            if len(self._order) > self._window:
                old = self._order.popleft()
                self._seen.discard(old)
                self._watermark = max(self._watermark, old)
            s = int(f.side)
            self.position += s * f.qty
            self.cash -= s * f.price * f.qty
            fresh.append(f)
        return tuple(fresh)

    def resync(self, position: int, cash: int) -> None:
        self.position = position
        self.cash = cash


def reconcile(
    desired: dict[Side, Quote | None],
    open_orders: tuple[OpenOrder, ...],
    hysteresis: int,
) -> list[Action]:
    """Minimal diff from live orders to desired quotes (cancels before places).

    A live order is *kept* (preserving queue priority) only if it is at the
    desired price or *more passive* by at most ``hysteresis`` ticks, and its
    size does not exceed the desired size. We never keep an order that is more
    aggressive than the model wants - that is exactly the stale quote toxic
    flow picks off.
    """
    cancels: list[Action] = []
    places: list[Action] = []
    for side in (Side.BUY, Side.SELL):
        mine = [o for o in open_orders if o.side is side]
        want = desired.get(side)
        keep: OpenOrder | None = None
        if want is not None:
            for o in mine:
                passive_by = (want.price - o.price) if side is Side.BUY else (o.price - want.price)
                if 0 <= passive_by <= hysteresis and o.qty <= want.qty and 2 * o.qty >= want.qty:
                    keep = o
                    break
        for o in mine:
            if o is not keep:
                cancels.append(CancelOrder(o.order_id))
        if want is not None and keep is None:
            places.append(PlaceOrder(side, want.price, want.qty, post_only=True))
    return cancels + places

"""Replay a strategy against a real-market tape with a conservative,
queue-aware fill model.

This follows the methodology of open-source HFT backtesters (``hftbacktest``,
Nautilus) for top-of-book data:

* **Latency.** A strategy decides at the end of each ``step_ms`` interval on
  everything seen so far. Its orders and cancels reach the venue
  ``latency_ms`` later. Until then an order is not live, and an order being
  cancelled can still fill.
* **Post-only.** A buy at or above the best ask (a sell at or below the best
  bid) on arrival is rejected, as the exchange would reject it.
* **Queue position (risk-averse model).**
  * An order joining the touch queues behind the whole displayed size.
  * An order improving the touch has nothing ahead of it.
  * An order behind the touch has unknown depth ahead, so it cannot fill
    until its price becomes the touch.
  * The queue ahead shrinks only through trades at our price, or when the
    displayed size drops below it. Cancellations ahead of us are never
    assumed to help.
* **Fills.**
  * A trade *through* our price fills us up to the traded size.
  * A trade *at* our price fills us only for the volume left after the queue
    ahead.
  * A book that crosses our price fills us at our price, up to the size
    displayed there.
  * Fills are credited in whole agent lots; fractions of a lot are dropped,
    which is conservative.
* **No market impact.** Our orders are virtual and do not consume real
  liquidity. ``tape.lot_steps`` keeps them small relative to the queue so
  this stays credible.

Everything is integer (ticks, quantity steps, lots), so the ledger is exact
and its invariants are checked on every fill.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field

from mm.agents.base import Strategy
from mm.core.types import (
    BookSnapshot, CancelOrder, Observation, OpenOrder, OwnFill, PlaceOrder, Side, Trade,
)
from mm.replay.tape import BOOK, Tape


SIDE_OF = {1: Side.BUY, -1: Side.SELL}   # aggressor code -> Side (the tape stores +1 / -1)


@dataclass(slots=True)
class _VOrder:
    oid: int
    side: Side
    price: int
    steps_left: int          # remaining size in exchange quantity steps
    queue: int | None        # steps ahead of us at our price; None = unknown (behind touch)
    carry: int = 0           # filled steps not yet credited as a whole lot


@dataclass(slots=True)
class FillRec:
    t_ms: int
    step: int
    side: Side
    price: int
    lots: int
    mid: float


@dataclass
class ReplayResult:
    name: str
    lot: int
    step_ms: int
    latency_ms: int
    fills: list[FillRec] = field(default_factory=list)
    mids: list[float] = field(default_factory=list)       # per step end
    mtm: list[float] = field(default_factory=list)        # tick-lots, per step end
    inventory: list[int] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    errors: int = 0
    actions: int = 0
    rejected: int = 0
    latencies_ns: list[int] = field(default_factory=list)
    position: int = 0
    cash: int = 0
    first_error: str = ""


def replay(strategy: Strategy, tape: Tape, lot: int, step_ms: int = 250,
           latency_ms: int = 25) -> ReplayResult:
    if not (0 <= latency_ms < step_ms):
        raise ValueError("need 0 <= latency_ms < step_ms (orders land before the next decision)")
    if lot < 1:
        raise ValueError("lot must be >= 1 quantity step")
    res = ReplayResult(strategy.name, lot, step_ms, latency_ms)
    limit = strategy.max_position
    orders: dict[int, _VOrder] = {}
    pending: deque[tuple[int, object, int]] = deque()  # (arrival_ms, action, venue order id), FIFO
    book: list[int] | None = None                # [bid, bid_qty, ask, ask_qty]
    next_oid = 1
    next_fill = 1
    step_fills: list[OwnFill] = []
    step_trades: list[Trade] = []
    k = 0

    def credit(o: _VOrder, steps: int, t: int) -> None:
        nonlocal next_fill
        steps = min(steps, o.steps_left)
        if steps <= 0:
            return
        o.steps_left -= steps
        o.carry += steps
        lots = o.carry // lot
        o.carry -= lots * lot
        if lots:
            res.position += int(o.side) * lots
            res.cash -= int(o.side) * o.price * lots
            mid = (book[0] + book[2]) / 2.0 if book else float(o.price)
            res.fills.append(FillRec(t, k, o.side, o.price, lots, mid))
            step_fills.append(OwnFill(next_fill, o.oid, o.side, o.price, lots))
            next_fill += 1
            if abs(res.position) > limit:
                res.violations.append(f"t={t} |position| {res.position} > limit {limit}")
        if o.steps_left < lot:                   # cannot fill another whole lot
            orders.pop(o.oid, None)

    def arrive(t_now: int) -> None:
        while pending and pending[0][0] <= t_now:
            _, act, oid = pending.popleft()
            if isinstance(act, CancelOrder):
                orders.pop(act.order_id, None)
                continue
            if not isinstance(act, PlaceOrder):
                res.rejected += 1
                continue
            ok = (type(act.price) is int and type(act.qty) is int and act.price > 0 and act.qty > 0
                  and book is not None)
            if ok:
                bid, bq, ask, aq = book
                if act.side is Side.BUY:
                    ok = act.price < ask
                    q = bq if act.price == bid else (0 if act.price > bid else None)
                else:
                    ok = act.price > bid
                    q = aq if act.price == ask else (0 if act.price < ask else None)
            if not ok:
                res.rejected += 1
                continue
            orders[oid] = _VOrder(oid, act.side, act.price, act.qty * lot, q)

    def on_book(t: int, bid: int, bq: int, ask: int, aq: int) -> None:
        if not orders:
            return
        for o in list(orders.values()):
            if o.side is Side.BUY:
                if ask <= o.price:            # a seller now quotes at/through us: at most its size
                    credit(o, aq, t)
                elif bid == o.price:
                    o.queue = bq if o.queue is None else min(o.queue, bq)
                elif bid < o.price:
                    o.queue = 0
            else:
                if bid >= o.price:
                    credit(o, bq, t)
                elif ask == o.price:
                    o.queue = aq if o.queue is None else min(o.queue, aq)
                elif ask > o.price:
                    o.queue = 0

    def on_trade(t: int, px: int, q: int, agg: int) -> None:
        if not orders:
            return
        hit = Side.BUY if agg == -1 else Side.SELL   # a sell aggressor hits resting buys
        for o in list(orders.values()):
            if o.side is not hit:
                continue
            through = px < o.price if hit is Side.BUY else px > o.price
            if through:                    # we were ahead of that liquidity: up to the print size
                credit(o, q, t)
            elif px == o.price and o.queue is not None:
                if q <= o.queue:
                    o.queue -= q
                else:
                    avail = q - o.queue
                    o.queue = 0
                    credit(o, avail, t)

    ev = tape.events
    i = 0
    n_steps = (tape.t_end - tape.t_start) // step_ms
    for k in range(n_steps):
        t_end = tape.t_start + (k + 1) * step_ms
        while i < len(ev) and ev[i][0] < t_end:
            e = ev[i]
            if pending and pending[0][0] <= e[0]:
                arrive(e[0])
            if e[1] == BOOK:
                book = [e[2], e[3], e[4], e[5]]
                on_book(e[0], *book)
            else:
                step_trades.append(Trade(e[2], max(1, e[3] // lot), SIDE_OF[e[4]]))
                on_trade(e[0], e[2], e[3], e[4])
            i += 1
        arrive(t_end)

        if book is not None:
            snap = BookSnapshot(((book[0], max(1, book[1] // lot)),), ((book[2], max(1, book[3] // lot)),))
            mid = (book[0] + book[2]) / 2.0
        else:
            snap, mid = BookSnapshot((), ()), (res.mids[-1] if res.mids else 0.0)
        obs = Observation(
            step=k, book=snap, trades=tuple(step_trades), fills=tuple(step_fills),
            position=res.position, cash=res.cash,
            open_orders=tuple(OpenOrder(o.oid, o.side, o.price, o.steps_left // lot)
                              for o in orders.values() if o.steps_left >= lot),
        )
        step_trades, step_fills = [], []
        t0 = time.perf_counter_ns()
        try:
            acts = strategy.on_observation(obs) or []
        except Exception as exc:  # a crashing strategy is flattened, never the harness
            res.errors += 1
            if res.errors == 1:
                res.first_error = f"step {k}: {type(exc).__name__}: {exc}"
            acts = [CancelOrder(o.oid) for o in orders.values()]
        res.latencies_ns.append(time.perf_counter_ns() - t0)
        for a in acts:
            res.actions += 1
            oid = 0
            if isinstance(a, PlaceOrder):
                oid, next_oid = next_oid, next_oid + 1
            pending.append((t_end + latency_ms, a, oid))
        res.mids.append(mid)
        res.mtm.append(res.cash + res.position * mid)
        res.inventory.append(res.position)
    return res

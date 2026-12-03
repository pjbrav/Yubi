"""Core value types shared by the exchange, the simulator and the strategies.

Design rules
------------
* Prices are ``int`` ticks, quantities are ``int`` lots, cash is ``int``
  tick-lots. The ledger is therefore exact and conservation can be asserted
  with ``==`` rather than with a tolerance.
* Everything that crosses a component boundary is an immutable
  ``frozen`` dataclass so a strategy can never mutate exchange state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum


class Side(IntEnum):
    BUY = 1
    SELL = -1

    @property
    def opposite(self) -> "Side":
        return Side.SELL if self is Side.BUY else Side.BUY


class OrderStatus(Enum):
    ACCEPTED = "accepted"          # rested (possibly after partial fills)
    FILLED = "filled"              # fully executed on arrival
    PARTIAL_IOC = "partial_ioc"    # IOC partially filled, remainder discarded
    EXPIRED_IOC = "expired_ioc"    # IOC, nothing executable
    REJECTED = "rejected"          # failed validation / post-only would cross


@dataclass(slots=True)
class Order:
    """A resting order inside the book (mutable; owned by the exchange only)."""

    order_id: int
    owner: str
    side: Side
    price: int
    qty: int          # remaining quantity
    orig_qty: int
    seq: int          # arrival sequence -> time priority


@dataclass(frozen=True, slots=True)
class Fill:
    fill_id: int
    step: int
    maker: str
    taker: str
    maker_order_id: int
    taker_order_id: int
    price: int
    qty: int
    aggressor: Side   # side of the taker


@dataclass(frozen=True, slots=True)
class SubmitResult:
    status: OrderStatus
    order_id: int | None
    fills: tuple[Fill, ...] = ()
    reason: str = ""


@dataclass(frozen=True, slots=True)
class BookSnapshot:
    """Top-of-book depth. ``bids`` best-first (descending), ``asks`` ascending."""

    bids: tuple[tuple[int, int], ...]
    asks: tuple[tuple[int, int], ...]

    @property
    def best_bid(self) -> int | None:
        return self.bids[0][0] if self.bids else None

    @property
    def best_ask(self) -> int | None:
        return self.asks[0][0] if self.asks else None

    @property
    def is_two_sided(self) -> bool:
        return bool(self.bids) and bool(self.asks)

    @property
    def mid(self) -> float | None:
        if not self.is_two_sided:
            return None
        return (self.bids[0][0] + self.asks[0][0]) / 2.0


@dataclass(frozen=True, slots=True)
class Trade:
    """Public tape print (anonymous)."""

    price: int
    qty: int
    aggressor: Side


@dataclass(frozen=True, slots=True)
class OwnFill:
    """A fill as seen by the maker that owns the resting order."""

    fill_id: int
    order_id: int
    side: Side        # side of OUR order
    price: int
    qty: int


@dataclass(frozen=True, slots=True)
class OpenOrder:
    order_id: int
    side: Side
    price: int
    qty: int


@dataclass(frozen=True, slots=True)
class Observation:
    """Everything a strategy may see at a decision point.

    ``position``/``cash``/``open_orders`` are the exchange's authoritative view
    (a drop-copy). Strategies keep their own ledger from ``fills`` and must
    reconcile against this.
    """

    step: int
    book: BookSnapshot
    trades: tuple[Trade, ...]
    fills: tuple[OwnFill, ...]
    position: int
    cash: int
    open_orders: tuple[OpenOrder, ...]
    meta: dict = field(default_factory=dict)


# --------------------------------------------------------------------------
# Actions a strategy can emit
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PlaceOrder:
    side: Side
    price: int
    qty: int
    post_only: bool = True


@dataclass(frozen=True, slots=True)
class CancelOrder:
    order_id: int


Action = PlaceOrder | CancelOrder

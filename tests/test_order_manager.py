"""Fill ledger idempotence and quote reconciliation."""

from hypothesis import given
from hypothesis import strategies as st

from mm.agents.aegis.order_manager import FillLedger, reconcile
from mm.agents.aegis.risk import Quote
from mm.core.types import CancelOrder, OpenOrder, OwnFill, PlaceOrder, Side

B, S = Side.BUY, Side.SELL


def test_duplicate_and_replayed_fills_are_not_double_counted():
    led = FillLedger()
    f1 = OwnFill(1, 10, B, 100, 3)
    f2 = OwnFill(2, 11, S, 102, 1)
    assert led.apply((f1, f2)) == (f1, f2)
    assert led.apply((f1,)) == () and led.apply((f2, f1)) == ()
    assert (led.position, led.cash) == (2, -300 + 102)
    assert led.duplicates == 3


def test_ledger_window_watermark():
    led = FillLedger(window=4)
    for i in range(1, 11):
        led.apply((OwnFill(i, i, B, 100, 1),))
    assert led.position == 10
    led.apply((OwnFill(2, 2, B, 100, 1),))          # evicted from window, below watermark
    assert led.position == 10


@given(st.lists(st.tuples(st.integers(1, 30), st.sampled_from([B, S]), st.integers(90, 110),
                          st.integers(1, 9)), max_size=60))
def test_ledger_equals_unique_fill_sum_under_any_redelivery(stream):
    led = FillLedger()
    truth: dict[int, tuple] = {}
    for fid, side, px, q in stream:
        truth.setdefault(fid, (side, px, q))
        canon = truth[fid]
        led.apply((OwnFill(fid, fid, canon[0], canon[1], canon[2]),))
    pos = sum(int(s) * q for s, _, q in truth.values())
    cash = -sum(int(s) * p * q for s, p, q in truth.values())
    assert (led.position, led.cash) == (pos, cash)


def test_reconcile_keeps_order_at_same_price_for_queue_priority():
    live = (OpenOrder(1, B, 99, 5), OpenOrder(2, S, 101, 5))
    acts = reconcile({B: Quote(99, 5), S: Quote(101, 5)}, live, hysteresis=1)
    assert acts == []


def test_reconcile_never_keeps_more_aggressive_order():
    live = (OpenOrder(1, B, 100, 5),)
    acts = reconcile({B: Quote(99, 5), S: None}, live, hysteresis=3)
    assert acts == [CancelOrder(1), PlaceOrder(B, 99, 5)]


def test_reconcile_keeps_slightly_more_passive_within_hysteresis():
    live = (OpenOrder(1, B, 98, 5),)
    assert reconcile({B: Quote(99, 5)}, live, hysteresis=1) == []
    assert reconcile({B: Quote(100, 5)}, live, hysteresis=1) == [CancelOrder(1), PlaceOrder(B, 100, 5)]


def test_reconcile_cancels_duplicates_and_oversize():
    live = (OpenOrder(1, S, 101, 5), OpenOrder(2, S, 101, 5), OpenOrder(3, S, 105, 9))
    acts = reconcile({S: Quote(101, 4)}, live, hysteresis=1)
    # 5 > 4 desired -> no order is kept; all cancelled, one new placed
    assert set(a.order_id for a in acts if isinstance(a, CancelOrder)) == {1, 2, 3}
    assert acts[-1] == PlaceOrder(S, 101, 4)


def test_reconcile_cancels_before_placing():
    live = (OpenOrder(1, B, 90, 5),)
    acts = reconcile({B: Quote(95, 5), S: Quote(105, 5)}, live, hysteresis=0)
    kinds = [type(a) for a in acts]
    assert kinds == [CancelOrder, PlaceOrder, PlaceOrder]

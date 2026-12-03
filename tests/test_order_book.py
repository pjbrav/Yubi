"""Matching engine: unit + property-based invariant tests."""

from hypothesis import given
from hypothesis import strategies as st

from mm.core.types import OrderStatus, Side
from mm.exchange.order_book import OrderBook

B, S = Side.BUY, Side.SELL


def test_price_time_priority():
    ob = OrderBook()
    a = ob.submit_limit("a", S, 101, 5).order_id
    b = ob.submit_limit("b", S, 101, 5).order_id
    c = ob.submit_limit("c", S, 100, 5).order_id
    r = ob.submit_ioc("t", B, 12)
    assert [(f.maker_order_id, f.price, f.qty) for f in r.fills] == [(c, 100, 5), (a, 101, 5), (b, 101, 2)]
    assert ob.get_order(b).qty == 3
    assert ob.check_invariants() == []


def test_fills_at_maker_price_and_partial_rest():
    ob = OrderBook()
    ob.submit_limit("m", S, 100, 3)
    r = ob.submit_limit("t", B, 105, 10)
    assert r.status is OrderStatus.ACCEPTED
    assert [(f.price, f.qty) for f in r.fills] == [(100, 3)]
    assert ob.best_bid() == 105 and ob.get_order(r.order_id).qty == 7
    assert ob.best_ask() is None


def test_post_only_rejects_when_crossing_and_never_takes():
    ob = OrderBook()
    ob.submit_limit("m", S, 100, 3)
    r = ob.submit_limit("x", B, 100, 1, post_only=True)
    assert r.status is OrderStatus.REJECTED and not r.fills
    assert ob.submit_limit("x", B, 99, 1, post_only=True).status is OrderStatus.ACCEPTED


def test_ioc_statuses():
    ob = OrderBook()
    assert ob.submit_ioc("t", B, 5).status is OrderStatus.EXPIRED_IOC
    ob.submit_limit("m", S, 100, 3)
    assert ob.submit_ioc("t", B, 5).status is OrderStatus.PARTIAL_IOC
    ob.submit_limit("m", S, 100, 3)
    assert ob.submit_ioc("t", B, 3).status is OrderStatus.FILLED
    ob.submit_limit("m", S, 103, 3)
    assert ob.submit_ioc("t", B, 3, limit_price=102).status is OrderStatus.EXPIRED_IOC
    assert len(ob) == 1  # IOC never rests


def test_self_trade_prevention_cancels_resting():
    ob = OrderBook()
    own = ob.submit_limit("me", S, 100, 5).order_id
    other = ob.submit_limit("x", S, 100, 5).order_id
    r = ob.submit_ioc("me", B, 5)
    assert all(f.maker != "me" for f in r.fills)
    assert ob.get_order(own) is None and ob.get_order(other) is None
    assert ob.self_trade_cancels == 1


def test_cancel_ownership_and_idempotence():
    ob = OrderBook()
    oid = ob.submit_limit("a", B, 99, 1).order_id
    assert not ob.cancel(oid, "b")       # cannot cancel someone else's order
    assert ob.cancel(oid, "a")
    assert not ob.cancel(oid, "a")       # second cancel is a no-op
    assert not ob.cancel(123456)
    assert ob.best_bid() is None and ob.check_invariants() == []


def test_validation_rejects_bad_inputs():
    ob = OrderBook()
    for px, q in [(0, 1), (-5, 1), (100, 0), (100, -1), (100.5, 1), (100, 1.0), (True, 1), (100, True)]:
        assert ob.submit_limit("a", B, px, q).status is OrderStatus.REJECTED
    assert ob.submit_ioc("a", B, 0).status is OrderStatus.REJECTED
    assert len(ob) == 0


def test_snapshot_aggregates_levels():
    ob = OrderBook()
    ob.submit_limit("a", B, 99, 2)
    ob.submit_limit("b", B, 99, 3)
    ob.submit_limit("a", B, 98, 1)
    ob.submit_limit("a", S, 101, 4)
    snap = ob.snapshot(5)
    assert snap.bids == ((99, 5), (98, 1)) and snap.asks == ((101, 4),)
    assert snap.mid == 100.0


# ----------------------------------------------------------- property tests
op = st.one_of(
    st.tuples(st.just("limit"), st.sampled_from("abc"), st.sampled_from([B, S]),
              st.integers(90, 110), st.integers(1, 20), st.booleans()),
    st.tuples(st.just("ioc"), st.sampled_from("abc"), st.sampled_from([B, S]),
              st.integers(1, 40), st.one_of(st.none(), st.integers(90, 110))),
    st.tuples(st.just("cancel"), st.integers(0, 60)),
)


@given(st.lists(op, min_size=1, max_size=150))
def test_book_invariants_hold_under_random_flow(ops):
    """I1-I6 after every operation; exact quantity conservation per order."""
    ob = OrderBook()
    submitted: dict[int, int] = {}
    filled: dict[int, int] = {}
    cancelled: set[int] = set()
    for o in ops:
        if o[0] == "limit":
            _, who, side, px, q, po = o
            r = ob.submit_limit(who, side, px, q, post_only=po)
            if po:
                assert not r.fills, "I6 post-only took liquidity"
            if r.order_id is not None:
                submitted[r.order_id] = q
        elif o[0] == "ioc":
            _, who, side, q, lim = o
            r = ob.submit_ioc(who, side, q, lim)
            assert r.order_id is None or ob.get_order(r.order_id) is None, "IOC rested"
            if r.order_id is not None:
                submitted[r.order_id] = q
        else:
            if ob.cancel(o[1]):
                cancelled.add(o[1])
            r = None
        if r is not None:
            for f in r.fills:
                assert f.maker != f.taker, "I5 self trade"
                assert f.qty > 0
                filled[f.maker_order_id] = filled.get(f.maker_order_id, 0) + f.qty
                filled[f.taker_order_id] = filled.get(f.taker_order_id, 0) + f.qty
        assert ob.check_invariants() == []
    for oid, q in submitted.items():
        assert filled.get(oid, 0) <= q, "I4 over-fill / double fill"
        resting = ob.get_order(oid)
        if resting is not None:
            assert resting.qty + filled.get(oid, 0) == q, "quantity not conserved"

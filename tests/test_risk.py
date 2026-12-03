"""Risk layer: hard limits hold for ANY action list the upstream layers emit."""

from hypothesis import given
from hypothesis import strategies as st

from mm.agents.aegis.config import AegisConfig
from mm.agents.aegis.risk import Quote, RiskManager
from mm.core.types import BookSnapshot, CancelOrder, OpenOrder, PlaceOrder, Side

B, S = Side.BUY, Side.SELL
BOOK = BookSnapshot(((999, 10),), ((1001, 10),))


def rm(**kw):
    return RiskManager(AegisConfig(**kw))


def test_shape_caps_inventory_and_clamps_to_no_cross():
    r = rm(max_position=10)
    out = r.shape({B: Quote(1005, 8), S: Quote(1003, 8)}, position=6, book=BOOK)
    assert out[B] == Quote(1000, 4)     # capped qty, clamped below best ask
    assert out[S] == Quote(1003, 8)     # sell side may use the full 16 of room


def test_shape_never_emits_self_crossing_pair():
    r = rm()
    out = r.shape({B: Quote(1005, 5), S: Quote(995, 5)}, 0, BOOK)   # both clamp to 1000
    assert out[B] is None and out[S] is None


def test_shape_drops_fat_finger_prices():
    r = rm(price_band_ticks=50)
    out = r.shape({B: Quote(900, 5), S: Quote(1001, 5)}, 0, BOOK)
    assert out[B] is None and out[S] == Quote(1001, 5)


def test_pre_trade_blocks_worst_case_breach_counting_live_orders():
    r = rm(max_position=10)
    live = (OpenOrder(1, B, 990, 6),)
    acts = [PlaceOrder(B, 995, 5)]
    assert r.pre_trade_check(acts, position=0, open_orders=live, mid=1000) == []
    assert r.blocked_orders == 1


def test_cancel_latency_assumption():
    live = (OpenOrder(1, B, 990, 6),)
    acts = [CancelOrder(1), PlaceOrder(B, 995, 5)]
    conservative = rm(max_position=10, assume_cancel_latency=True)
    assert conservative.pre_trade_check(acts, 0, live, 1000) == [CancelOrder(1)]
    optimistic = rm(max_position=10, assume_cancel_latency=False)
    assert optimistic.pre_trade_check(acts, 0, live, 1000) == acts


def test_rate_limit_prioritises_cancels():
    r = rm(max_actions_per_step=2)
    acts = [CancelOrder(1), CancelOrder(2), PlaceOrder(B, 995, 1)]
    assert r.pre_trade_check(acts, 0, (), 1000) == acts[:2]
    assert r.rate_limited == 1


def test_rejects_non_integer_and_taker_orders():
    r = rm()
    bad = [PlaceOrder(B, 995.0, 1), PlaceOrder(B, 995, 1, post_only=False), PlaceOrder(B, 995, 0),
           PlaceOrder(B, 0, 1), PlaceOrder(B, 995, 10**6)]
    assert r.pre_trade_check(bad, 0, (), 1000) == []


def test_kill_switch_latches_and_allows_only_reduction():
    r = rm(max_drawdown=100, max_loss=10**9)
    r.update_pnl(1000)
    r.update_pnl(850)
    assert r.halted and r.halt_reason == "max_drawdown"
    r.update_pnl(5000)                   # recovery does not un-halt
    assert r.halted
    out = r.shape({B: Quote(999 - 1, 5), S: Quote(1001, 5)}, position=3, book=BOOK)
    assert out[B] is None and out[S] == Quote(1001, 3)
    # flat & halted -> nothing at all
    flat = r.shape({B: Quote(998, 5), S: Quote(1002, 5)}, position=0, book=BOOK)
    assert flat[B] is None and flat[S] is None
    assert r.pre_trade_check([PlaceOrder(B, 998, 1)], 0, (), 1000) == []


def test_max_loss_trips():
    r = rm(max_drawdown=10**9, max_loss=500)
    r.update_pnl(-501)
    assert r.halted and r.halt_reason == "max_loss"


actions = st.lists(st.one_of(
    st.builds(PlaceOrder, st.sampled_from([B, S]), st.integers(900, 1100), st.integers(-3, 30),
              st.booleans()),
    st.builds(CancelOrder, st.integers(1, 6)),
), max_size=12)
live_orders = st.lists(st.builds(OpenOrder, st.integers(1, 6), st.sampled_from([B, S]),
                                 st.integers(950, 1050), st.integers(1, 20)), max_size=4)


@given(acts=actions, pos=st.integers(-100, 100), live=live_orders, halted=st.booleans(),
       latency=st.booleans())
def test_invariant_worst_case_exposure_never_exceeds_limit(acts, pos, live, halted, latency):
    """R1/R2/R3/R4/R5 for arbitrary (even nonsensical) upstream actions."""
    cfg = AegisConfig(max_position=100, assume_cancel_latency=latency, max_actions_per_step=8)
    r = RiskManager(cfg)
    if halted:
        r.trip("test")
    live = tuple({o.order_id: o for o in live}.values())
    out = r.pre_trade_check(acts, pos, live, 1000.0)
    assert len(out) <= cfg.max_actions_per_step
    cancelled = {a.order_id for a in out if isinstance(a, CancelOrder)}
    # exposure after execution, conservatively keeping cancelled orders live
    buys = sum(o.qty for o in live if o.side is B and (latency or o.order_id not in cancelled))
    sells = sum(o.qty for o in live if o.side is S and (latency or o.order_id not in cancelled))
    new = [a for a in out if isinstance(a, PlaceOrder)]
    nb = sum(a.qty for a in new if a.side is B)
    ns = sum(a.qty for a in new if a.side is S)
    for a in new:
        assert a.post_only and 1 <= a.qty <= cfg.max_order_size and abs(a.price - 1000) <= cfg.price_band_ticks
    if nb:
        assert pos + buys + nb <= cfg.max_position
    if ns:
        assert pos - sells - ns >= -cfg.max_position
    if halted:
        assert nb == 0 or (pos < 0 and buys + nb <= -pos)
        assert ns == 0 or (pos > 0 and sells + ns <= pos)

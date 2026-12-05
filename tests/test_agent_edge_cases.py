"""Aegis behaviour on degenerate, malformed and adversarial observations."""

from hypothesis import given
from hypothesis import strategies as st

from mm.agents.aegis import AegisAgent, AegisConfig
from mm.agents.aegis.agent import exclude_own
from mm.core.types import BookSnapshot, CancelOrder, Observation, OpenOrder, OwnFill, PlaceOrder, Side, Trade

B, S = Side.BUY, Side.SELL
GOOD = BookSnapshot(((9998, 10), (9997, 10)), ((10002, 10), (10003, 10)))


def obs(step=0, book=GOOD, trades=(), fills=(), position=0, cash=0, open_orders=()):
    return Observation(step, book, tuple(trades), tuple(fills), position, cash, tuple(open_orders))


def places(acts):
    return [a for a in acts if isinstance(a, PlaceOrder)]


def test_quotes_two_sided_on_normal_book():
    acts = AegisAgent().on_observation(obs())
    p = places(acts)
    assert {a.side for a in p} == {B, S}
    bid = next(a for a in p if a.side is B)
    ask = next(a for a in p if a.side is S)
    assert bid.price < ask.price and bid.price < 10002 and ask.price > 9998
    assert all(a.post_only for a in p)


def test_empty_one_sided_and_crossed_books_cancel_everything():
    live = (OpenOrder(7, B, 9990, 5), OpenOrder(8, S, 10010, 5))
    for book in [BookSnapshot((), ()), BookSnapshot(((9998, 5),), ()),
                 BookSnapshot(((10005, 5),), ((10000, 5),)), BookSnapshot(((9998, 0),), ((10002, 5),))]:
        acts = AegisAgent().on_observation(obs(book=book, open_orders=live))
        assert acts == [CancelOrder(7), CancelOrder(8)]


def test_own_liquidity_excluded_from_reference_book():
    book = BookSnapshot(((9999, 5), (9998, 10)), ((10001, 5), (10002, 10)))
    mine = (OpenOrder(1, B, 9999, 5), OpenOrder(2, S, 10001, 5))
    ex = exclude_own(book, mine)
    assert ex.bids == ((9998, 10),) and ex.asks == ((10002, 10),)


def test_at_max_long_only_sells():
    cfg = AegisConfig(max_position=20)
    acts = AegisAgent(cfg).on_observation(obs(position=20, cash=-20 * 10000))
    assert {a.side for a in places(acts)} == {S}


def test_inventory_skews_quotes_down_when_long():
    flat = places(AegisAgent().on_observation(obs()))
    long_ = places(AegisAgent().on_observation(obs(position=60, cash=-600000)))
    fb = next(a.price for a in flat if a.side is B)
    lb = next(a.price for a in long_ if a.side is B)
    assert lb < fb


def test_duplicate_fill_messages_do_not_corrupt_state():
    ag = AegisAgent()
    f = OwnFill(1, 3, B, 9998, 5)
    ag.on_observation(obs(step=0))
    ag.on_observation(obs(step=1, fills=[f], position=5, cash=-49990))
    ag.on_observation(obs(step=2, fills=[f], position=5, cash=-49990))
    d = ag.diagnostics()
    assert d["duplicate_fills_ignored"] == 1 and d["reconcile_breaks"] == 0
    assert ag.ledger.position == 5


def test_position_break_resyncs_to_venue():
    ag = AegisAgent()
    ag.on_observation(obs(step=0))
    ag.on_observation(obs(step=1, position=7, cash=-70000))   # fill we never saw
    assert ag.reconcile_breaks == 1 and ag.ledger.position == 7


def test_drawdown_kill_switch_moves_to_reduce_only():
    ag = AegisAgent(AegisConfig(max_drawdown=1000, max_loss=10**9))
    ag.on_observation(obs(step=0, position=10, cash=-100000))
    crash = BookSnapshot(((9800, 10),), ((9802, 10),))
    acts = ag.on_observation(obs(step=1, book=crash, position=10, cash=-100000))
    assert ag.risk.halted
    assert {a.side for a in places(acts)} <= {S}
    assert sum(a.qty for a in places(acts)) <= 10


def test_jump_triggers_defensive_widening():
    calm = AegisAgent()
    for t in range(60):
        calm.on_observation(obs(step=t))
    width_before = calm.last_state["ask"].price - calm.last_state["bid"].price
    jumped = BookSnapshot(((10038, 10),), ((10042, 10),))
    calm.on_observation(obs(step=61, book=jumped))
    assert calm.cooldown > 0
    width_after = calm.last_state["ask"].price - calm.last_state["bid"].price
    assert width_after >= width_before


def test_prices_near_one_tick_floor():
    book = BookSnapshot(((1, 5),), ((3, 5),))
    acts = AegisAgent().on_observation(obs(book=book))
    assert all(a.price >= 1 for a in places(acts))


levels = st.lists(st.tuples(st.integers(1, 20000), st.integers(0, 50)), max_size=5)


@given(bids=levels, asks=levels, pos=st.integers(-100, 100),
       trades=st.lists(st.tuples(st.integers(1, 20000), st.integers(1, 50), st.sampled_from([B, S])), max_size=5))
def test_agent_never_violates_limits_on_arbitrary_observations(bids, asks, pos, trades):
    """Fuzz: garbage books, any inventory -> only post-only, bounded, in-limit orders."""
    cfg = AegisConfig()
    ag = AegisAgent(cfg)
    book = BookSnapshot(tuple(sorted(bids, reverse=True)), tuple(sorted(asks)))
    for t in range(3):
        acts = ag.on_observation(obs(step=t, book=book, position=pos, cash=0,
                                     trades=[Trade(*x) for x in trades]))
        assert len(acts) <= cfg.max_actions_per_step
        p = places(acts)
        nb = sum(a.qty for a in p if a.side is B)
        ns = sum(a.qty for a in p if a.side is S)
        assert pos + nb <= cfg.max_position and pos - ns >= -cfg.max_position
        for a in p:
            assert a.post_only and type(a.price) is int and a.price >= 1 and 1 <= a.qty <= cfg.max_order_size
        if book.is_two_sided and book.bids[0][0] < book.asks[0][0]:
            for a in p:
                assert (a.side is B and a.price < book.asks[0][0]) or (a.side is S and a.price > book.bids[0][0])


TIGHT = BookSnapshot(((9999, 10), (9998, 10)), ((10000, 10), (10001, 10)))   # 1-tick street spread
TWO = BookSnapshot(((9999, 10), (9998, 10)), ((10001, 10), (10002, 10)))     # 2-tick street spread


def test_spread_gate_on_by_default_and_open_at_wide_spread():
    assert AegisConfig().min_street_spread == 3
    off = AegisAgent(AegisConfig(min_street_spread=0))
    assert {a.side for a in places(off.on_observation(obs(book=TIGHT)))} == {B, S}
    assert places(AegisAgent().on_observation(obs(book=TWO))) == []                 # 2 ticks: gated
    two = AegisAgent(AegisConfig(min_street_spread=2))
    assert {a.side for a in places(two.on_observation(obs(book=TWO)))} == {B, S}
    assert {a.side for a in places(AegisAgent().on_observation(obs()))} == {B, S}   # 4-tick spread


def test_spread_gate_keeps_only_inventory_reducing_quotes():
    cfg = AegisConfig(min_street_spread=2)
    assert places(AegisAgent(cfg).on_observation(obs(book=TIGHT))) == []          # flat: nothing
    long_ = places(AegisAgent(cfg).on_observation(obs(book=TIGHT, position=10, cash=-99990)))
    assert {a.side for a in long_} == {S}
    short = places(AegisAgent(cfg).on_observation(obs(book=TIGHT, position=-10, cash=99990)))
    assert {a.side for a in short} == {B}


def test_spread_gate_cancels_resting_inventory_adding_quotes():
    cfg = AegisConfig(min_street_spread=2)
    live = (OpenOrder(1, B, 9998, 5), OpenOrder(2, S, 10001, 5))
    acts = AegisAgent(cfg).on_observation(obs(book=TIGHT, open_orders=live))
    assert set(acts) == {CancelOrder(1), CancelOrder(2)}

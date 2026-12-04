"""Real-data replay: fill-model rules, latency, ledger exactness and loader
validation. Each rule of the conservative fill model has a hand-checked case."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from mm.agents.aegis import AegisAgent
from mm.agents.base import Strategy
from mm.core.types import CancelOrder, Observation, PlaceOrder, Side
from mm.replay.engine import replay
from mm.replay.tape import BOOK, TRADE, Tape, load, lot_steps, segments

DATA = Path(__file__).resolve().parents[1] / "data" / "real"


def tape(events, minutes=1) -> Tape:
    return Tape({"symbol": "TEST", "date": "2024-01-01", "start_utc": "00:00", "minutes": minutes,
                 "tick_size": "0.01", "qty_step": "1"}, tuple(events), 0, minutes * 60_000)


def B(t, bid=100, bq=10, ask=101, aq=10):
    return (t, BOOK, bid, bq, ask, aq)


def T(t, px, q, agg):
    return (t, TRADE, px, q, agg)


class Script(Strategy):
    """Emits fixed actions at fixed decision steps; records what it saw."""

    def __init__(self, plan: dict[int, list], max_position: int = 100):
        self.name, self.plan, self.max_position = "script", plan, max_position
        self.seen: list[Observation] = []

    def on_observation(self, obs):
        self.seen.append(obs)
        return [a(obs) if callable(a) else a for a in self.plan.get(obs.step, [])]


def run(events, plan, lot=1, step_ms=100, latency_ms=10, minutes=1, max_position=100):
    s = Script(plan, max_position)
    return replay(s, tape(events, minutes), lot, step_ms, latency_ms), s


def test_join_touch_waits_for_queue_ahead():
    # bid queue 10 ahead of us; 9 traded -> nothing; next 3 -> we get 2
    ev = [B(0), T(150, 100, 9, -1), T(160, 100, 3, -1)]
    r, _ = run(ev, {0: [PlaceOrder(Side.BUY, 100, 5)]})
    assert [(f.side, f.price, f.lots) for f in r.fills] == [(Side.BUY, 100, 2)]
    assert r.position == 2 and r.cash == -200


def test_improving_the_touch_has_no_queue():
    ev = [B(0), T(150, 100, 3, -1)]
    r, _ = run(ev, {0: [PlaceOrder(Side.SELL, 101, 5)]})   # at the ask: 10 ahead
    assert r.fills == []
    ev = [B(0, bid=100, ask=103), T(150, 102, 3, 1)]
    r, _ = run(ev, {0: [PlaceOrder(Side.SELL, 102, 5)]})   # inside the spread
    assert [(f.price, f.lots) for f in r.fills] == [(102, 3)]


def test_trade_through_fills_up_to_the_print_size():
    ev = [B(0), T(150, 99, 3, -1), T(160, 99, 9, -1)]
    r, _ = run(ev, {0: [PlaceOrder(Side.BUY, 100, 5)]})
    assert [f.lots for f in r.fills] == [3, 2]


def test_book_crossing_fills_at_most_displayed_size():
    ev = [B(0), B(150, bid=98, ask=100, aq=2)]
    r, _ = run(ev, {0: [PlaceOrder(Side.BUY, 100, 5)]})
    assert r.position == 2


def test_book_crossing_our_price_fills_us():
    ev = [B(0), B(150, bid=98, ask=100)]
    r, _ = run(ev, {0: [PlaceOrder(Side.BUY, 100, 4)]})
    assert r.position == 4 and r.fills[0].price == 100


def test_behind_touch_never_fills_until_it_becomes_the_touch():
    ev = [B(0), T(150, 100, 50, -1), B(200, bid=99, bq=7, ask=100), T(250, 99, 7, -1), T(260, 99, 2, -1)]
    r, _ = run(ev, {0: [PlaceOrder(Side.BUY, 99, 5)]})
    # trade at 100 does not reach us; at 99 we queue behind 7 displayed, then get 2
    assert r.position == 2


def test_post_only_reject_on_arrival():
    r, _ = run([B(0)], {0: [PlaceOrder(Side.BUY, 101, 5), PlaceOrder(Side.SELL, 100, 5)]})
    assert r.rejected == 2 and r.fills == []


def test_order_is_not_live_during_latency():
    # decision at t=100, latency 30 -> live from t=130; trade at 120 misses us
    ev = [B(0, bid=100, ask=103), T(120, 99, 5, -1), T(140, 99, 5, -1)]
    r, _ = run(ev, {0: [PlaceOrder(Side.BUY, 101, 1)]}, latency_ms=30)
    assert len(r.fills) == 1 and r.fills[0].t_ms == 140


def test_cancel_can_lose_the_race():
    # order live; cancel sent at t=200 lands at t=230; a trade at 210 still fills us
    ev = [B(0, bid=100, ask=103), T(210, 99, 5, -1)]
    plan = {0: [PlaceOrder(Side.BUY, 101, 2)],
            1: [lambda o: CancelOrder(o.open_orders[0].order_id)]}
    r, _ = run(ev, plan, latency_ms=30)
    assert r.position == 2


def test_partial_lots_are_not_credited():
    ev = [B(0, bid=100, ask=103), T(150, 101, 7, -1)]
    r, _ = run(ev, {0: [PlaceOrder(Side.BUY, 101, 2)]}, lot=5)   # 7 steps -> 1 lot of 5
    assert r.position == 1


def test_open_orders_and_fills_are_reported_to_the_strategy():
    ev = [B(0, bid=100, ask=103), T(150, 101, 1, -1)]
    _, s = run(ev, {0: [PlaceOrder(Side.BUY, 101, 3)]})
    obs = s.seen[1]
    assert [(f.side, f.price, f.qty) for f in obs.fills] == [(Side.BUY, 101, 1)]
    assert [(o.side, o.price, o.qty) for o in obs.open_orders] == [(Side.BUY, 101, 2)]
    assert obs.position == 1


def test_latency_must_be_below_decision_interval():
    with pytest.raises(ValueError):
        run([B(0)], {}, step_ms=100, latency_ms=100)


def test_crashing_strategy_is_flattened():
    class Boom(Strategy):
        name, max_position = "boom", 10

        def on_observation(self, obs):
            if obs.step:
                raise RuntimeError("bug")
            return [PlaceOrder(Side.BUY, 101, 1)]

    r = replay(Boom(), tape([B(0, bid=100, ask=103), T(250, 99, 9, -1)]), 1, 100, 10)
    assert r.errors > 0 and r.position == 0 and "bug" in r.first_error


@settings(max_examples=25, deadline=None)
@given(st.lists(st.tuples(st.integers(0, 3), st.integers(-3, 3), st.integers(1, 40),
                          st.sampled_from([1, -1])), min_size=50, max_size=400),
       st.integers(1, 3), st.sampled_from([0, 10, 90]))
def test_aegis_never_breaches_limit_and_ledger_is_exact(moves, lot, latency):
    ev, mid, t = [], 1000, 0
    for kind, dm, q, agg in moves:
        t += 37
        mid = max(10, mid + dm)
        if kind == 0:
            ev.append(B(t, bid=mid, bq=q, ask=mid + 1 + (q % 3), aq=q + 1))
        else:
            ev.append(T(t, mid + (1 if agg == 1 else 0), q, agg))
    tp = tape(ev, minutes=1)
    agent = AegisAgent()
    r = replay(agent, tp, lot, 100, latency)
    assert r.violations == [] and r.errors == 0
    assert all(abs(x) <= agent.max_position for x in r.inventory)
    assert r.position == sum(int(f.side) * f.lots for f in r.fills)
    assert r.cash == -sum(int(f.side) * f.price * f.lots for f in r.fills)


def test_loader_validates_and_segments_partition(tmp_path):
    hdr = {"symbol": "X", "date": "2024-01-01", "start_utc": "00:00", "minutes": 2,
           "tick_size": "0.1", "qty_step": "1"}
    p = tmp_path / "x.csv.gz"
    rows = ["B,0,100,10,101,10", "T,30000,100,2,-1", "B,61000,99,5,101,5", "T,90000,101,1,1",
            "B,100000,101,5,101,5"]  # last row is locked -> dropped
    p.write_bytes(gzip.compress(("# " + json.dumps(hdr) + "\n" + "\n".join(rows) + "\n").encode()))
    t = load(p)
    assert len(t.events) == 4
    segs = segments(t, 1)
    assert [(s.t_start, s.t_end) for s in segs] == [(0, 60000), (60000, 120000)]
    assert segs[1].events[0][:2] == (60000, BOOK)        # carried-in book state
    assert lot_steps(t) >= 1
    bad = tmp_path / "bad.csv.gz"
    bad.write_bytes(gzip.compress(("# " + json.dumps(hdr) + "\nT,5,100,2,-1\nT,4,100,2,-1\n").encode()))
    with pytest.raises(ValueError):
        load(bad)


@pytest.mark.skipif(not any(DATA.glob("*.csv.gz")), reason="no real tapes committed")
def test_real_tape_smoke():
    path = sorted(DATA.glob("*.csv.gz"))[0]
    t = load(path)
    seg = segments(t, 2)[0]
    agent = AegisAgent()
    r = replay(agent, seg, lot_steps(t), 250, 25)
    assert r.errors == 0 and r.violations == []
    assert max(abs(x) for x in r.inventory) <= agent.max_position

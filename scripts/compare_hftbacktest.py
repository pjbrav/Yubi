"""Optional study: Aegis vs hftbacktest's published market-making examples, run
inside hftbacktest's own engine on the repo's recorded Binance tapes.

Not part of `make run` (hftbacktest and numba are not project dependencies).
Reproduce:

    python -m venv .venv-hbt && .venv-hbt/Scripts/pip install hftbacktest==2.4.4   # or .venv-hbt/bin/pip
    .venv-hbt/Scripts/python scripts/compare_hftbacktest.py            # ~1 min, writes sample_reports/hftbacktest/
    .venv-hbt/Scripts/python scripts/compare_hftbacktest.py --portcheck   # port vs original, see below

Data: data/real (5 Mar 2024) and data/real_holdout (12, 20 Mar 2024), converted to
hftbacktest events (top-of-book deltas + every aggTrade).

Strategies (same engine, data and latency):
  * hbt_glft_grid  - `gridtrading_glft_mm` from "GLFT Market Making Model and Grid Trading"
                     (nkaz001/hftbacktest, commit 5f3ec40), logic unchanged; order_qty
                     scaled to Aegis's quote size (5 lots).
  * hbt_queue_mm   - first `mm_strategy` of "Queue-Based Market Making in Large Tick Size
                     Assets", logic unchanged, same scaling.
  * aegis, aegis_no_gate, aegis_no_join - Aegis via a pure-Python adapter (250 ms decisions).

Engine: constant 25 ms order entry/response latency, zero feed latency, no partial fills,
fees 0 (applied afterwards). Queue models: the examples' power_prob_queue_model(2.0) and
the pessimistic risk_adverse_queue_model.

PnL is measured from minute 10 to minute 60 of every tape (the GLFT example needs a
10-minute calibration window before it quotes), marked to the mid, in USDT.

--portcheck runs the simulator port `mm.agents.baselines.GLFTGridMM` (with the original
6000-step window) through the adapter next to the original njit code.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from numba import njit, uint64
from numba.typed import Dict

from hftbacktest import (BacktestAsset, HashMapMarketDepthBacktest, BUY_EVENT, SELL_EVENT, DEPTH_EVENT,
                         TRADE_EVENT, EXCH_EVENT, LOCAL_EVENT, GTX, LIMIT, BUY, SELL, event_dtype)
from hftbacktest.order import NEW, PARTIALLY_FILLED

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from mm.replay.tape import load, lot_steps, BOOK  # noqa: E402
from mm.agents.aegis import AegisAgent, AegisConfig  # noqa: E402
from mm.core.types import (BookSnapshot, CancelOrder, Observation, OpenOrder, OwnFill,  # noqa: E402
                           PlaceOrder, Side, Trade)

NS = 1_000_000
T0 = 1_000 * NS            # avoid timestamp 0
WARM_MS = 10 * 60_000      # PnL window starts at minute 10
LAT = 25 * NS


# ----------------------------------------------------------------------------- data
def to_events(tape) -> np.ndarray:
    tick = float(tape.meta["tick_size"]); step = float(tape.meta["qty_step"])
    out = []
    pb = pa = None
    F = EXCH_EVENT | LOCAL_EVENT
    for e in tape.events:
        ts = T0 + e[0] * NS
        if e[1] == BOOK:
            _, _, bid, bq, ask, aq = e
            # delete the stale level first so the depth never crosses
            if pb is not None and pb != bid:
                out.append((F | DEPTH_EVENT | BUY_EVENT, ts, ts, pb * tick, 0.0, 0, 0, 0.0))
            if pa is not None and pa != ask:
                out.append((F | DEPTH_EVENT | SELL_EVENT, ts, ts, pa * tick, 0.0, 0, 0, 0.0))
            out.append((F | DEPTH_EVENT | BUY_EVENT, ts, ts, bid * tick, bq * step, 0, 0, 0.0))
            out.append((F | DEPTH_EVENT | SELL_EVENT, ts, ts, ask * tick, aq * step, 0, 0, 0.0))
            pb, pa = bid, ask
        else:
            _, _, px, q, agg = e
            out.append((F | TRADE_EVENT | (BUY_EVENT if agg == 1 else SELL_EVENT), ts, ts, px * tick, q * step, 0, 0, 0.0))
    return np.array(out, dtype=event_dtype)


def make_hbt(tape, arr, queue: str):
    a = (BacktestAsset().data([arr]).linear_asset(1.0)
         .constant_order_latency(LAT, LAT)
         .no_partial_fill_exchange()
         .trading_value_fee_model(0.0, 0.0)
         .tick_size(float(tape.meta["tick_size"])).lot_size(float(tape.meta["qty_step"]))
         .last_trades_capacity(100_000))
    a = a.power_prob_queue_model(2.0) if queue == "power2" else a.risk_adverse_queue_model()
    return HashMapMarketDepthBacktest([a])


# ------------------------------------------------- hftbacktest examples (verbatim logic)
@njit
def measure_trading_intensity(order_arrival_depth, out):
    max_tick = 0
    for depth in order_arrival_depth:
        if not np.isfinite(depth):
            continue
        tick = round(depth / .5) - 1
        if tick < 0 or tick >= len(out):
            continue
        out[:tick] += 1
        max_tick = max(max_tick, tick)
    return out[:max_tick]


@njit
def linear_regression(x, y):
    sx = np.sum(x); sy = np.sum(y); sx2 = np.sum(x ** 2); sxy = np.sum(x * y)
    w = len(x)
    slope = (w * sxy - sx * sy) / (w * sx2 - sx ** 2)
    intercept = (sy - slope * sx) / w
    return slope, intercept


@njit
def compute_coeff(xi, gamma, delta, A, k):
    inv_k = np.divide(1, k)
    c1 = 1 / (xi * delta) * np.log(1 + xi * delta * inv_k)
    c2 = np.sqrt(np.divide(gamma, 2 * A * delta * k) * ((1 + xi * delta * inv_k) ** (k / (xi * delta) + 1)))
    return c1, c2


@njit
def gridtrading_glft_mm(hbt, order_qty, eq, warm_ns):
    asset_no = 0
    tick_size = hbt.depth(asset_no).tick_size
    arrival_depth = np.full(100_000, np.nan, np.float64)
    mid_price_chg = np.full(100_000, np.nan, np.float64)
    t = 0
    prev_mid_price_tick = np.nan
    mid_price_tick = np.nan
    tmp = np.zeros(500, np.float64)
    ticks = np.arange(len(tmp)) + 0.5
    A = np.nan; k = np.nan; volatility = np.nan
    gamma = 0.05; delta = 1; adj1 = 1; adj2 = 0.05
    max_position = 20 * order_qty          # example: order_qty=1, max_position=20
    grid_num = 20
    max_abs_pos = 0.0
    while hbt.elapse(100_000_000) == 0:
        if not np.isnan(mid_price_tick):
            depth = -np.inf
            for last_trade in hbt.last_trades(asset_no):
                trade_price_tick = last_trade.px / tick_size
                if last_trade.ev & BUY_EVENT == BUY_EVENT:
                    depth = np.nanmax(np.array([trade_price_tick - mid_price_tick, depth]))
                else:
                    depth = np.nanmax(np.array([mid_price_tick - trade_price_tick, depth]))
            arrival_depth[t] = depth
        hbt.clear_last_trades(asset_no)
        hbt.clear_inactive_orders(asset_no)
        depth = hbt.depth(asset_no)
        position = hbt.position(asset_no)
        orders = hbt.orders(asset_no)
        best_bid_tick = depth.best_bid_tick
        best_ask_tick = depth.best_ask_tick
        prev_mid_price_tick = mid_price_tick
        mid_price_tick = (best_bid_tick + best_ask_tick) / 2.0
        mid_price_chg[t] = mid_price_tick - prev_mid_price_tick
        if t % 50 == 0:
            if t >= 6_000 - 1:
                tmp[:] = 0
                lambda_ = measure_trading_intensity(arrival_depth[t + 1 - 6_000:t + 1], tmp)
                if len(lambda_) > 2:
                    lambda_ = lambda_[:70] / 600
                    x = ticks[:len(lambda_)]
                    y = np.log(lambda_)
                    k_, logA = linear_regression(x, y)
                    A = np.exp(logA)
                    k = -k_
                volatility = np.nanstd(mid_price_chg[t + 1 - 6_000:t + 1]) * np.sqrt(10)
        c1, c2 = compute_coeff(gamma, gamma, delta, A, k)
        half_spread_tick = (c1 + delta / 2 * c2 * volatility) * adj1
        skew = c2 * volatility * adj2
        reservation_price_tick = mid_price_tick - skew * position / order_qty   # position in example lots
        bid_price_tick = np.minimum(np.round(reservation_price_tick - half_spread_tick), best_bid_tick)
        ask_price_tick = np.maximum(np.round(reservation_price_tick + half_spread_tick), best_ask_tick)
        bid_price = bid_price_tick * tick_size
        ask_price = ask_price_tick * tick_size
        grid_interval = max(np.round(half_spread_tick) * tick_size, tick_size)
        bid_price = np.floor(bid_price / grid_interval) * grid_interval
        ask_price = np.ceil(ask_price / grid_interval) * grid_interval
        new_bid_orders = Dict.empty(np.uint64, np.float64)
        if position < max_position and np.isfinite(bid_price):
            for i in range(grid_num):
                bid_price_tick = round(bid_price / tick_size)
                new_bid_orders[uint64(bid_price_tick)] = bid_price
                bid_price -= grid_interval
        new_ask_orders = Dict.empty(np.uint64, np.float64)
        if position > -max_position and np.isfinite(ask_price):
            for i in range(grid_num):
                ask_price_tick = round(ask_price / tick_size)
                new_ask_orders[uint64(ask_price_tick)] = ask_price
                ask_price += grid_interval
        order_values = orders.values()
        while order_values.has_next():
            order = order_values.get()
            if order.cancellable:
                if ((order.side == BUY and order.order_id not in new_bid_orders)
                        or (order.side == SELL and order.order_id not in new_ask_orders)):
                    hbt.cancel(asset_no, order.order_id, False)
        for order_id, order_price in new_bid_orders.items():
            if order_id not in orders:
                hbt.submit_buy_order(asset_no, order_id, order_price, order_qty, GTX, LIMIT, False)
        for order_id, order_price in new_ask_orders.items():
            if order_id not in orders:
                hbt.submit_sell_order(asset_no, order_id, order_price, order_qty, GTX, LIMIT, False)
        t += 1
        record(hbt, eq, warm_ns)
        max_abs_pos = max(max_abs_pos, abs(position))
    return max_abs_pos


@njit
def queue_mm(hbt, order_qty, eq, warm_ns):
    asset_no = 0
    tick_size = hbt.depth(asset_no).tick_size
    grid_num = 10
    max_position = grid_num * order_qty
    half_spread = tick_size * 0.49
    grid_interval = tick_size
    skew_adj = 1.0
    max_abs_pos = 0.0
    while hbt.elapse(100_000_000) == 0:
        hbt.clear_inactive_orders(asset_no)
        depth = hbt.depth(asset_no)
        position = hbt.position(asset_no)
        orders = hbt.orders(asset_no)
        best_bid = depth.best_bid
        best_ask = depth.best_ask
        best_bid_qty = depth.bid_qty_at_tick(depth.best_bid_tick)
        best_ask_qty = depth.ask_qty_at_tick(depth.best_ask_tick)
        book_pressure = (best_bid * best_ask_qty + best_ask * best_bid_qty) / (best_bid_qty + best_ask_qty)
        skew = half_spread / grid_num * skew_adj
        normalized_position = position / order_qty
        reservation_price = book_pressure - skew * normalized_position
        bid_price = np.minimum(reservation_price - half_spread, best_bid)
        ask_price = np.maximum(reservation_price + half_spread, best_ask)
        bid_price = np.floor(bid_price / grid_interval) * grid_interval
        ask_price = np.ceil(ask_price / grid_interval) * grid_interval
        new_bid_orders = Dict.empty(np.uint64, np.float64)
        if position < max_position and np.isfinite(bid_price):
            for i in range(grid_num):
                bid_price_tick = round(bid_price / tick_size)
                new_bid_orders[uint64(bid_price_tick)] = bid_price
                bid_price -= grid_interval
        new_ask_orders = Dict.empty(np.uint64, np.float64)
        if position > -max_position and np.isfinite(ask_price):
            for i in range(grid_num):
                ask_price_tick = round(ask_price / tick_size)
                new_ask_orders[uint64(ask_price_tick)] = ask_price
                ask_price += grid_interval
        order_values = orders.values()
        while order_values.has_next():
            order = order_values.get()
            if order.cancellable:
                if ((order.side == BUY and order.order_id not in new_bid_orders)
                        or (order.side == SELL and order.order_id not in new_ask_orders)):
                    hbt.cancel(asset_no, order.order_id, False)
        for order_id, order_price in new_bid_orders.items():
            if order_id not in orders:
                hbt.submit_buy_order(asset_no, order_id, order_price, order_qty, GTX, LIMIT, False)
        for order_id, order_price in new_ask_orders.items():
            if order_id not in orders:
                hbt.submit_sell_order(asset_no, order_id, order_price, order_qty, GTX, LIMIT, False)
        record(hbt, eq, warm_ns)
        max_abs_pos = max(max_abs_pos, abs(position))
    return max_abs_pos


@njit
def record(hbt, eq, warm_ns):
    # eq = [equity at warm-up end, value traded at warm-up end, latest equity, latest value traded, flag]
    d = hbt.depth(0)
    mid = (d.best_bid + d.best_ask) / 2.0
    sv = hbt.state_values(0)
    e = sv.balance + sv.position * mid
    if eq[4] == 0 and hbt.current_timestamp >= warm_ns:
        eq[0] = e; eq[1] = sv.trading_value; eq[4] = 1
    eq[2] = e; eq[3] = sv.trading_value


# ------------------------------------------------------------- Aegis adapter (pure Python)
def run_aegis(hbt, tape, lot, cfg, eq, warm_ns, step_ns=250 * NS, agent=None):
    tick = float(tape.meta["tick_size"]); lotq = lot * float(tape.meta["qty_step"])
    agent = agent or AegisAgent(cfg, name="aegis")
    filled_seen: dict[int, float] = {}       # order id -> qty already credited
    next_oid, next_fill = 1, 1
    pos_lots, cash = 0, 0
    max_abs, k = 0, 0
    while hbt.elapse(step_ns) == 0:
        d = hbt.depth(0)
        bb, ba = d.best_bid_tick, d.best_ask_tick
        bq = d.bid_qty_at_tick(bb) / lotq; aq = d.ask_qty_at_tick(ba) / lotq
        trades = []
        for tr in hbt.last_trades(0):
            side = Side.BUY if (int(tr['ev']) & BUY_EVENT) == BUY_EVENT else Side.SELL
            trades.append(Trade(int(round(tr['px'] / tick)), max(1, int(round(tr['qty'] / lotq))), side))
        hbt.clear_last_trades(0)
        fills, open_orders = [], []
        vals = hbt.orders(0).values()
        while vals.has_next():
            o = vals.get()
            done = o.qty - o.leaves_qty
            prev = filled_seen.get(o.order_id, 0.0)
            if done > prev + 1e-12:
                lots = int(round((done - prev) / lotq))
                filled_seen[o.order_id] = done
                if lots:
                    s = Side.BUY if o.side == BUY else Side.SELL
                    px = int(o.price_tick)
                    fills.append(OwnFill(next_fill, int(o.order_id), s, px, lots)); next_fill += 1
                    pos_lots += int(s) * lots; cash -= int(s) * px * lots
            if o.status in (NEW, PARTIALLY_FILLED) and o.leaves_qty > 1e-12:
                s = Side.BUY if o.side == BUY else Side.SELL
                open_orders.append(OpenOrder(int(o.order_id), s, int(o.price_tick), int(round(o.leaves_qty / lotq))))
        hbt.clear_inactive_orders(0)
        book = BookSnapshot(((bb, max(1, int(bq))),), ((ba, max(1, int(aq))),)) if ba > bb else BookSnapshot((), ())
        obs = Observation(k, book, tuple(trades), tuple(fills), pos_lots, cash, tuple(open_orders))
        for a in agent.on_observation(obs):
            if isinstance(a, PlaceOrder):
                oid, next_oid = next_oid, next_oid + 1
                fn = hbt.submit_buy_order if a.side is Side.BUY else hbt.submit_sell_order
                fn(0, oid, a.price * tick, a.qty * lotq, GTX, LIMIT, False)
            elif isinstance(a, CancelOrder):
                hbt.cancel(0, a.order_id, False)
        record(hbt, eq, warm_ns)
        max_abs = max(max_abs, abs(pos_lots)); k += 1
    # fills that arrived after the last decision step are not seen by the agent; count them before checking
    vals = hbt.orders(0).values()
    while vals.has_next():
        o = vals.get()
        done = o.qty - o.leaves_qty
        prev = filled_seen.get(o.order_id, 0.0)
        if done > prev + 1e-12:
            pos_lots += (1 if o.side == BUY else -1) * int(round((done - prev) / lotq))
    assert abs(hbt.position(0) / lotq - pos_lots) < 1e-6, ("adapter ledger out of sync", hbt.position(0) / lotq, pos_lots)
    return max_abs * lotq


# ------------------------------------------------------------------------------ driver
def one(path: str, strat: str, queue: str) -> dict:
    tape = load(path); lot = lot_steps(tape)
    arr = to_events(tape)
    hbt = make_hbt(tape, arr, queue)
    eq = np.zeros(5)
    warm = T0 + WARM_MS * NS
    lotq = lot * float(tape.meta["qty_step"])
    if strat == "hbt_glft_grid":
        mx = gridtrading_glft_mm(hbt, 5 * lotq, eq, warm)
    elif strat == "hbt_queue_mm":
        mx = queue_mm(hbt, 5 * lotq, eq, warm)
    elif strat == "aegis":
        mx = run_aegis(hbt, tape, lot, AegisConfig(), eq, warm)
    elif strat == "aegis_no_gate":
        mx = run_aegis(hbt, tape, lot, AegisConfig(min_street_spread=0), eq, warm)
    elif strat == "aegis_no_join":
        mx = run_aegis(hbt, tape, lot, AegisConfig(join_touch=False), eq, warm)
    else:
        raise ValueError(strat)
    hbt.close()
    return {"tape": Path(path).name, "symbol": tape.meta["symbol"], "date": tape.meta["date"],
            "strategy": strat, "queue": queue, "pnl": float(eq[2] - eq[0]), "value": float(eq[3] - eq[1]),
            "max_pos_lots": float(mx / lotq)}


def portcheck() -> None:
    from mm.agents.baselines import GLFTGridMM
    tapes = sorted((REPO / "data" / "real").glob("*.csv.gz"))[::3] + sorted((REPO / "data" / "real_holdout").glob("*.csv.gz"))[::3]
    for p in tapes:
        tape = load(p); lot = lot_steps(tape); lotq = lot * float(tape.meta["qty_step"])
        out = []
        for which in ("original", "port"):
            arr = to_events(tape)   # must outlive the engine: it is read through a raw pointer
            hbt = make_hbt(tape, arr, "power2"); eq = np.zeros(5)
            if which == "original":
                gridtrading_glft_mm(hbt, 5 * lotq, eq, T0 + WARM_MS * NS)
            else:
                run_aegis(hbt, tape, lot, None, eq, T0 + WARM_MS * NS, step_ns=100 * NS, agent=GLFTGridMM(warmup=6000))
            hbt.close()
            out.append(eq[2] - eq[0])
        print(f"{p.name:40s} original PnL {out[0]:8.2f} | port PnL {out[1]:8.2f}")


def report(res: list[dict]) -> str:
    import math
    import statistics as st
    S = ["aegis", "aegis_no_gate", "aegis_no_join", "hbt_glft_grid", "hbt_queue_mm"]
    L = ["# Aegis vs hftbacktest's published examples (hftbacktest 2.4.4 engine)", "",
         "PnL in USDT per one-hour tape, minutes 10-60, marked to the mid; edge = PnL / value traded.",
         "Fee columns apply a 0.5 bps maker rebate or Binance's 2 bps retail maker fee to the value traded.", ""]
    for q in ("power2", "riskaverse"):
        for split, dates in (("development day (5 Mar 2024)", {"2024-03-05"}),
                             ("held-out days (12 and 20 Mar 2024)", {"2024-03-12", "2024-03-20"})):
            rows = [r for r in res if r["queue"] == q and r["date"] in dates]
            by = {s: {r["tape"]: r for r in rows if r["strategy"] == s} for s in S}
            tapes = sorted(by["aegis"])
            L += [f"## Queue model `{q}`, {split}, {len(tapes)} tapes", "",
                  "| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |",
                  "|---|---|---|---|---|---|---|"]
            for s in S:
                p = [by[s][t]["pnl"] for t in tapes]; v = sum(by[s][t]["value"] for t in tapes)
                h = 2.0 * st.stdev(p) / math.sqrt(len(p))
                L.append(f"| {s} | {st.mean(p):.2f} ± {h:.2f} | {v:,.0f} | {sum(p) / v * 1e4 if v else 0:.2f} | "
                         f"{(sum(p) + 0.5e-4 * v) / len(p):.2f} | {(sum(p) - 2e-4 * v) / len(p):.2f} | "
                         f"{max(by[s][t]['max_pos_lots'] for t in tapes):.0f} |")
            L += ["", "| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |", "|---|---|---|---|"]
            for o in S[1:]:
                d = [by["aegis"][t]["pnl"] - by[o][t]["pnl"] for t in tapes]
                sd = st.stdev(d); m = st.mean(d)
                L.append(f"| {o} | {m:+.2f} | {m / (sd / math.sqrt(len(d))) if sd else 0:+.2f} | "
                         f"{sum(x > 0 for x in d) / len(d):.0%} |")
            L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    import json
    from concurrent.futures import ProcessPoolExecutor
    if "--portcheck" in sys.argv:
        portcheck()
        sys.exit()
    tapes = sorted((REPO / "data" / "real").glob("*.csv.gz")) + sorted((REPO / "data" / "real_holdout").glob("*.csv.gz"))
    strats = ["aegis", "aegis_no_gate", "aegis_no_join", "hbt_glft_grid", "hbt_queue_mm"]
    jobs = [(str(p), s, q) for q in ("power2", "riskaverse") for p in tapes for s in strats]
    with ProcessPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(one, *zip(*jobs)))
    out = REPO / "sample_reports" / "hftbacktest"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (out / "summary.md").write_text(report(res), encoding="utf-8")
    print(f"{len(res)} runs -> {out / 'summary.md'}")

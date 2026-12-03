"""Performance metrics computed from a finished :class:`Market`.

Definitions (all in tick-lots unless stated):

* ``pnl``            cash + position * V_T   (marked to the true fundamental)
* ``sharpe``         mean/std of PnL increments over 100-step buckets,
                     scaled by sqrt(#buckets) -> a per-session information ratio
* ``max_drawdown``   max peak-to-trough of the mid-marked equity curve
* ``toxic_share``    fraction of our filled volume whose counterparty was an
                     informed trader, sniper or the repricing LP
* ``edge_per_lot``   side * (V_at_fill - price): value captured vs the truth at
                     the moment of the fill (negative => adversely selected)
* ``spread_per_lot`` side * (mid_prev - price): nominal spread captured
"""

from __future__ import annotations

import math
import statistics

from mm.sim.market import Market

TOXIC = {"informed", "sniper", "lp"}
BUCKET = 100


def sharpe(curve: list[float], bucket: int = BUCKET) -> float:
    pts = curve[::bucket]
    if len(pts) < 3:
        return 0.0
    inc = [b - a for a, b in zip(pts, pts[1:])]
    sd = statistics.pstdev(inc)
    if sd <= 1e-12:
        return 0.0
    return statistics.fmean(inc) / sd * math.sqrt(len(inc))


def max_drawdown(curve: list[float]) -> float:
    peak = -math.inf
    mdd = 0.0
    for x in curve:
        if x > peak:
            peak = x
        dd = peak - x
        if dd > mdd:
            mdd = dd
    return mdd


def percentile(xs: list[float], q: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    i = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return s[i]


def strategy_metrics(m: Market, name: str) -> dict:
    tr = m.traces[name]
    vol = sum(f.qty for f in tr.fills)
    toxic_vol = sum(f.qty for f in tr.fills if f.counterparty in TOXIC)
    edge = sum(int(f.side) * (f.fundamental - f.price) * f.qty for f in tr.fills)
    spread = 0.0
    for f in tr.fills:
        ref = m.mids[f.step - 1] if f.step >= 1 else m.values[0]
        spread += int(f.side) * (ref - f.price) * f.qty
    inv = tr.inventory
    strat = next(s for s in m.strategies if s.name == name)
    lat = getattr(strat, "latencies_ns", None) or []
    out = {
        "pnl": m.final_pnl(name),
        "sharpe": sharpe(tr.mtm),
        "max_drawdown": max_drawdown(tr.mtm),
        "volume": vol,
        "n_fills": len(tr.fills),
        "toxic_share": toxic_vol / vol if vol else 0.0,
        "edge_per_lot": edge / vol if vol else 0.0,
        "spread_per_lot": spread / vol if vol else 0.0,
        "mean_abs_inventory": statistics.fmean(abs(x) for x in inv) if inv else 0.0,
        "max_abs_inventory": max((abs(x) for x in inv), default=0),
        "final_inventory": m.pos[name],
        "max_position_limit": tr.max_position,
        "errors": tr.errors,
        "actions": tr.actions,
        "latency_p50_us": percentile(lat, 0.50) / 1000.0,
        "latency_p99_us": percentile(lat, 0.99) / 1000.0,
    }
    out.update({f"diag_{k}": v for k, v in strat.diagnostics().items()})
    return out


def mean_ci(xs: list[float]) -> tuple[float, float]:
    """Mean and 95% half-width (Student t)."""
    n = len(xs)
    if n == 0:
        return 0.0, 0.0
    mu = statistics.fmean(xs)
    if n < 2:
        return mu, 0.0
    return mu, t95(n - 1) * statistics.stdev(xs) / math.sqrt(n)


def t95(df: int) -> float:
    """Two-sided 95% Student-t critical value (Cornish-Fisher expansion)."""
    z = 1.959963984540054
    g1 = (z**3 + z) / 4
    g2 = (5 * z**5 + 16 * z**3 + 3 * z) / 96
    g3 = (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / 384
    return z + g1 / df + g2 / df**2 + g3 / df**3


def paired_test(a: list[float], b: list[float]) -> dict:
    """Paired comparison a - b (valid under common random numbers)."""
    d = [x - y for x, y in zip(a, b)]
    mu, hw = mean_ci(d)
    sd = statistics.stdev(d) if len(d) > 1 else 0.0
    tstat = mu / (sd / math.sqrt(len(d))) if sd > 0 else 0.0
    return {
        "mean_diff": mu,
        "ci95": hw,
        "t_stat": tstat,
        "win_rate": sum(1 for x in d if x > 0) / len(d) if d else 0.0,
        "n": len(d),
    }

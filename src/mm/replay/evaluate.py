"""Real-data evaluation: every tape in ``data/real`` is cut into disjoint
segments, each strategy trades every segment from a cold start, and results
are compared *paired by segment* (same market for every strategy).

Metrics follow desk practice for passive market making:

* **PnL in quote currency** (USDT), marked to the mid at the segment's end.
* **Captured spread (bps):** side·(mid at fill − fill price), per unit of
  notional.
* **Markouts at 1 s, 5 s and 30 s (bps):** side·(mid at t+h − fill price).
  Captured spread minus the 30 s markout is the adverse selection paid.
* **Edge (bps)** = PnL / traded notional: the highest maker fee the
  strategy can pay and still break even. It is compared with Binance USD-M
  maker fees: 2 bps for the retail tier, 0 to −0.5 bps for rebate tiers.
* **Risk:** Sharpe on 1-minute PnL increments, max drawdown, max inventory
  against the limit, and invariant violations.

No strategy parameter was changed after looking at this data. The agent
configuration is the one frozen on the simulator, so every tape is out of
sample.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from mm.eval.metrics import max_drawdown, mean_ci, paired_test, percentile, sharpe
from mm.eval.registry import make
from mm.eval.runner import available_cpus
from mm.replay.engine import ReplayResult, replay
from mm.replay.tape import Tape, load, lot_steps, segments

DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "real"
# days recorded after the agent was frozen on DATA_DIR; never used for any decision
HOLDOUT_DIR = Path(__file__).resolve().parents[3] / "data" / "real_holdout"
STRATEGIES = ["aegis", "touch", "naive", "avellaneda", "aegis_no_gate", "aegis_no_toxicity", "aegis_no_join"]
LATENCY_SWEEP = [5, 25, 100, 200]
LATENCY_STRATEGIES = ["aegis", "touch"]
MARKOUT_S = (1, 5, 30)
RETAIL_MAKER_BPS = 2.0


@lru_cache(maxsize=None)
def _tape(path: str) -> tuple[Tape, int]:
    t = load(path)
    return t, lot_steps(t)


@lru_cache(maxsize=None)
def _segments(path: str, minutes: int) -> list[Tape]:
    return segments(_tape(path)[0], minutes)


def metrics(r: ReplayResult, tape: Tape) -> dict:
    meta = tape.meta
    unit = float(Decimal(meta["tick_size"]) * Decimal(meta["qty_step"]) * r.lot)  # quote per tick-lot
    steps_per_s = 1000 // r.step_ms
    notional_tl = sum(f.price * f.lots for f in r.fills)            # tick-lots
    lots = sum(f.lots for f in r.fills)

    def bps(x: float) -> float:
        return x / notional_tl * 1e4 if notional_tl else 0.0

    spread = sum(int(f.side) * (f.mid - f.price) * f.lots for f in r.fills)
    out = {
        "pnl": r.mtm[-1] * unit if r.mtm else 0.0,
        "notional": notional_tl * unit,
        "volume_lots": lots,
        "n_fills": len(r.fills),
        "spread_bps": bps(spread),
        "edge_bps": bps(r.mtm[-1]) if r.mtm else 0.0,
        "sharpe": sharpe(r.mtm, bucket=60 * steps_per_s),
        "max_drawdown": max_drawdown(r.mtm) * unit,
        "max_abs_inventory": max((abs(x) for x in r.inventory), default=0),
        "limit": None,
        "violations": len(r.violations),
        "errors": r.errors,
        "rejected": r.rejected,
        "latency_p50_us": percentile(r.latencies_ns, 0.50) / 1000.0,
        "latency_p99_us": percentile(r.latencies_ns, 0.99) / 1000.0,
    }
    n = len(r.mids)
    for h in MARKOUT_S:
        hs = h * steps_per_s
        mk = sum(int(f.side) * (r.mids[min(f.step + hs, n - 1)] - f.price) * f.lots for f in r.fills)
        out[f"markout_{h}s_bps"] = bps(mk)
    out["adverse_bps"] = out["spread_bps"] - out[f"markout_{MARKOUT_S[-1]}s_bps"]
    out["net_retail_pnl"] = out["pnl"] - out["notional"] * RETAIL_MAKER_BPS / 1e4
    return out


def run_job(job: dict) -> dict:
    seg = _segments(job["path"], job["minutes"])[job["seg"]]
    lot = _tape(job["path"])[1]
    n_steps = (seg.t_end - seg.t_start) // job["step_ms"]
    strat = make(job["strategy"], n_steps)
    r = replay(strat, seg, lot, job["step_ms"], job["latency_ms"])
    m = metrics(r, seg)
    m["limit"] = strat.max_position
    return {**job, "label": seg.label, "symbol": seg.meta["symbol"], "metrics": m,
            "first_error": r.first_error, "violation_samples": r.violations[:5]}


def expand(paths: list[Path], minutes: int, step_ms: int, latency_ms: int,
           latency_sweep: bool = True) -> list[dict]:
    jobs: list[dict] = []
    for p in paths:
        for s in range(len(_segments(str(p), minutes))):
            base = {"path": str(p), "seg": s, "minutes": minutes, "step_ms": step_ms}
            for name in STRATEGIES:
                jobs.append({**base, "strategy": name, "latency_ms": latency_ms, "suite": "main"})
            # the main run already covers latency_ms; replaying it would only duplicate it
            for lat in (LATENCY_SWEEP if latency_sweep else ()):
                if lat == latency_ms:
                    continue
                for name in LATENCY_STRATEGIES:
                    jobs.append({**base, "strategy": name, "latency_ms": lat, "suite": "latency"})
    return jobs


def _summ(rows: list[dict], key: str) -> tuple[float, float]:
    return mean_ci([r["metrics"][key] for r in rows])


def aggregate(results: list[dict]) -> dict:
    main = [r for r in results if r["suite"] == "main"]
    by: dict[str, dict[str, list[dict]]] = {}
    for r in main:
        by.setdefault(r["strategy"], {}).setdefault(r["symbol"], []).append(r)
    keys = ["pnl", "net_retail_pnl", "edge_bps", "spread_bps", "markout_1s_bps", "markout_5s_bps",
            "markout_30s_bps", "adverse_bps", "sharpe", "max_drawdown", "notional"]
    table: dict = {}
    for name, per_sym in by.items():
        allr = [r for rs in per_sym.values() for r in rs]
        row = {k: _summ(allr, k) for k in keys}
        row["per_symbol_pnl"] = {s: _summ(rs, "pnl") for s, rs in sorted(per_sym.items())}
        row["n"] = len(allr)
        row["win_frac_positive"] = sum(1 for r in allr if r["metrics"]["pnl"] > 0) / len(allr)
        row["max_abs_inventory"] = max(r["metrics"]["max_abs_inventory"] for r in allr)
        row["limit"] = allr[0]["metrics"]["limit"]
        table[name] = row

    def pnl_by_seg(rows: list[dict]) -> dict[tuple[str, int], float]:
        return {(r["path"], r["seg"]): r["metrics"]["pnl"] for r in rows}

    paired: dict = {}
    a = pnl_by_seg([r for r in main if r["strategy"] == "aegis"])
    for other in STRATEGIES[1:]:
        b = pnl_by_seg([r for r in main if r["strategy"] == other])
        common = sorted(set(a) & set(b))
        if common:
            paired[other] = paired_test([a[c] for c in common], [b[c] for c in common])

    lat: dict = {}
    swept = any(x["suite"] == "latency" for x in results)
    # the main run is the sweep's point at the main latency (it is not replayed twice)
    for r in (x for x in results if x["suite"] == "latency"
              or (swept and x["suite"] == "main" and x["strategy"] in LATENCY_STRATEGIES)):
        lat.setdefault(r["strategy"], {}).setdefault(r["latency_ms"], []).append(r)
    latency = {s: {str(l): {"pnl": _summ(rs, "pnl"), "edge_bps": _summ(rs, "edge_bps"),
                            "adverse_bps": _summ(rs, "adverse_bps")}
                   for l, rs in sorted(d.items())} for s, d in lat.items()}
    return {
        "table": table, "paired_vs_aegis": paired, "latency": latency,
        "total_violations": sum(r["metrics"]["violations"] for r in results),
        # the agent under test must never breach; baselines are reported, not enforced
        "agent_violations": sum(r["metrics"]["violations"] for r in results if r["strategy"].startswith("aegis")),
        "violations_by_strategy": {
            f"{s} @ {l} ms": n for (s, l), n in sorted(_count_violations(results).items()) if n},
        "total_errors": sum(r["metrics"]["errors"] for r in results),
        "violation_samples": [v for r in results for v in r["violation_samples"]][:10],
        "error_samples": [r["first_error"] for r in results if r["first_error"]][:5],
    }


def _count_violations(results: list[dict]) -> dict[tuple[str, int], int]:
    c: dict[tuple[str, int], int] = {}
    for r in results:
        k = (r["strategy"], r["latency_ms"])
        c[k] = c.get(k, 0) + r["metrics"]["violations"]
    return c


def evaluate(out_dir: str | Path, data_dir: str | Path = DATA_DIR, minutes: int = 10,
             step_ms: int = 250, latency_ms: int = 25, workers: int | None = None,
             latency_sweep: bool = True) -> dict:
    paths = sorted(Path(data_dir).glob("*.csv.gz"))
    if not paths:
        raise SystemExit(f"no tapes in {data_dir}; run scripts/fetch_binance.py first")
    jobs = expand(paths, minutes, step_ms, latency_ms, latency_sweep)
    t0 = time.perf_counter()
    workers = workers or available_cpus()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(run_job, jobs, chunksize=max(1, len(jobs) // (workers * 4))))
    else:
        results = [run_job(j) for j in jobs]
    agg = aggregate(results)
    tapes = []
    for p in paths:
        t, lot = _tape(str(p))
        m = t.meta
        tapes.append({"file": p.name, "symbol": m["symbol"], "date": m["date"], "start_utc": m["start_utc"],
                      "minutes": m["minutes"], "tick_size": m["tick_size"], "qty_step": m["qty_step"],
                      "lot_qty": str(Decimal(m["qty_step"]) * lot), "n_trades": m["n_trades"],
                      "n_book": m["n_book"], "sources": m["sources"]})
    agg.update({"tapes": tapes, "n_jobs": len(jobs), "elapsed_s": time.perf_counter() - t0,
                "workers": workers, "segment_minutes": minutes, "step_ms": step_ms,
                "latency_ms": latency_ms, "retail_maker_bps": RETAIL_MAKER_BPS})
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(agg, indent=1, default=str), encoding="utf-8")
    (out / "summary.md").write_text(summary_markdown(agg), encoding="utf-8")
    return agg


def _f(ci: tuple[float, float], d: int = 2) -> str:
    return f"{ci[0]:,.{d}f} ± {ci[1]:,.{d}f}"


def summary_markdown(agg: dict) -> str:
    L = ["# Real-market replay (Binance USD-M perpetuals)", ""]
    L.append(f"{agg['n_jobs']} replays, {agg['segment_minutes']}-minute segments, decisions every "
             f"{agg['step_ms']} ms, order latency {agg['latency_ms']} ms. Aegis position-limit "
             f"violations: **{agg['agent_violations']}**; strategy errors: **{agg['total_errors']}**.")
    if agg["violations_by_strategy"]:
        L.append("")
        L.append("Baseline limit breaches (cancel/replace that ignores in-flight orders): "
                 + ", ".join(f"{k}: {v}" for k, v in agg["violations_by_strategy"].items()) + ".")
    L += ["", "| Tape | Tick | Lot | Trades | Book updates |", "|---|---|---|---|---|"]
    for t in agg["tapes"]:
        L.append(f"| {t['symbol']} {t['date']} {t['start_utc']} UTC, {t['minutes']} min | {t['tick_size']} | "
                 f"{t['lot_qty']} | {t['n_trades']:,} | {t['n_book']:,} |")
    L += ["", "## Per strategy (mean ± 95% CI over segments)", "",
          "| Strategy | PnL (USDT) | Edge (bps) | Spread (bps) | Markout 1s / 5s / 30s (bps) | Adverse (bps) "
          "| Net @ 2 bps fee | Sharpe | Max DD | Max inv |", "|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in agg["table"].items():
        L.append(f"| {name} | {_f(r['pnl'])} | {_f(r['edge_bps'])} | {_f(r['spread_bps'])} | "
                 f"{r['markout_1s_bps'][0]:.2f} / {r['markout_5s_bps'][0]:.2f} / {r['markout_30s_bps'][0]:.2f} | "
                 f"{_f(r['adverse_bps'])} | {_f(r['net_retail_pnl'])} | {r['sharpe'][0]:.2f} | "
                 f"{r['max_drawdown'][0]:,.2f} | {r['max_abs_inventory']}/{r['limit']} |")
    L += ["", "## Aegis minus each strategy (paired by segment)", "",
          "| vs | Mean diff (USDT) | t | Aegis wins | n |", "|---|---|---|---|---|"]
    for other, t in agg["paired_vs_aegis"].items():
        L.append(f"| {other} | {t['mean_diff']:,.2f} ± {t['ci95']:,.2f} | {t['t_stat']:.2f} | "
                 f"{t['win_rate']:.0%} | {t['n']} |")
    L += ["", "## PnL by symbol (USDT)", "", "| Strategy | " + " | ".join(
        sorted(next(iter(agg["table"].values()))["per_symbol_pnl"])) + " |",
          "|---" * (1 + len(next(iter(agg["table"].values()))["per_symbol_pnl"])) + "|"]
    for name, r in agg["table"].items():
        L.append(f"| {name} | " + " | ".join(_f(v) for _, v in sorted(r["per_symbol_pnl"].items())) + " |")
    if not agg["latency"]:
        return "\n".join(L) + "\n"
    L += ["", "## Latency sensitivity (order latency in ms)", "",
          "| Strategy | Latency | PnL (USDT) | Edge (bps) | Adverse (bps) |", "|---|---|---|---|---|"]
    for s, d in agg["latency"].items():
        for lat, v in d.items():
            L.append(f"| {s} | {lat} | {_f(v['pnl'])} | {_f(v['edge_bps'])} | {_f(v['adverse_bps'])} |")
    return "\n".join(L) + "\n"

"""Command-line entry point.

    python -m mm all       [--spec data/eval_spec.json] [--out reports] [--workers N]
    python -m mm eval      [--spec ...] [--out ...] [--workers N]
    python -m mm bench     [--out ...]
    python -m mm serve-stdio
    python -m mm run       --scenario toxic --seed 1 --strategies aegis naive [--h2h]
    python -m mm replay    [--data DIR] [--out reports] [--workers N]   (default: data/real, data/real_holdout)

Exit code is non-zero if any invariant violation was observed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_SPEC = Path(__file__).resolve().parents[2] / "data" / "eval_spec.json"


def _print_eval(agg: dict, out: Path) -> None:
    print(f"\n== evaluation: {agg['total_runs']} runs, {agg['sim_steps_total']:,} steps, "
          f"{agg['elapsed_s']:.1f}s on {agg['workers']} workers ==")
    for suite, data in agg["suites"].items():
        print(f"\n[{suite}] ({data['mode']})")
        for sc, per in data["summary"].items():
            row = "  ".join(f"{n}={s['pnl_mean']:>9,.0f}+/-{s['pnl_ci95']:<7,.0f}" for n, s in per.items())
            print(f"  {sc:<14} {row}")
        for other, per in (data.get("paired_vs_aegis") or {}).items():
            t = per.get("__pooled__")
            if t:
                print(f"  aegis - {other:<18} pooled diff={t['mean_diff']:>9,.0f} +/-{t['ci95']:,.0f} "
                      f"t={t['t_stat']:.2f} win-rate={t['win_rate']:.0%} (n={t['n']})")
    print(f"\ninvariant violations: {agg['total_violations']}")
    print(f"reports: {out / 'summary.md'}, {out / 'dashboard.html'}, {out / 'results.json'}")


def _print_replay(r: dict, out: Path) -> None:
    print(f"\n== real-market replay: {r['n_jobs']} replays of {len(r['tapes'])} Binance tapes, "
          f"{r['segment_minutes']}-min segments, {r['latency_ms']} ms latency, {r['elapsed_s']:.1f}s ==")
    print(f"  {'strategy':<18}{'PnL USDT':>16}{'edge bps':>10}{'spread':>8}{'mk30s':>8}{'adverse':>9}{'net@2bps':>12}")
    for name, t in r["table"].items():
        print(f"  {name:<18}{t['pnl'][0]:>9,.2f}+/-{t['pnl'][1]:<5,.2f}{t['edge_bps'][0]:>9.2f}"
              f"{t['spread_bps'][0]:>8.2f}{t['markout_30s_bps'][0]:>8.2f}{t['adverse_bps'][0]:>9.2f}"
              f"{t['net_retail_pnl'][0]:>12,.2f}")
    for other, t in r["paired_vs_aegis"].items():
        print(f"  aegis - {other:<18} diff={t['mean_diff']:>8,.2f} +/-{t['ci95']:,.2f} USDT "
              f"t={t['t_stat']:.2f} win-rate={t['win_rate']:.0%} (n={t['n']})")
    if r["violations_by_strategy"]:
        print("  baseline limit breaches under latency: "
              + ", ".join(f"{k}: {v}" for k, v in r["violations_by_strategy"].items()))
    print(f"  aegis limit violations: {r['agent_violations']}, strategy errors: {r['total_errors']}; "
          f"report: {out / 'summary.md'}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mm", description="Aegis adversarial market-making agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("all", "eval"):
        p = sub.add_parser(name)
        p.add_argument("--spec", default=str(DEFAULT_SPEC))
        p.add_argument("--out", default="reports")
        p.add_argument("--workers", type=int, default=None)
    pb = sub.add_parser("bench")
    pb.add_argument("--out", default="reports")
    sub.add_parser("serve-stdio")
    pr = sub.add_parser("run")
    pr.add_argument("--scenario", default="toxic")
    pr.add_argument("--seed", type=int, default=1)
    pr.add_argument("--steps", type=int, default=3000)
    pr.add_argument("--strategies", nargs="+", default=["aegis"])
    pr.add_argument("--h2h", action="store_true", help="all strategies in one book")
    pp = sub.add_parser("replay", help="replay strategies on recorded Binance market data")
    pp.add_argument("--data", default=None)
    pp.add_argument("--out", default="reports")
    pp.add_argument("--workers", type=int, default=None)
    pp.add_argument("--segment-minutes", type=int, default=10)
    pp.add_argument("--step-ms", type=int, default=250)
    pp.add_argument("--latency-ms", type=int, default=25)
    a = ap.parse_args(argv)

    if a.cmd == "serve-stdio":
        from mm.adapters.stdio import serve
        serve()
        return 0

    if a.cmd == "run":
        from mm.eval.metrics import strategy_metrics
        from mm.eval.registry import make
        from mm.sim.market import Market
        from mm.sim.scenarios import params_for

        groups = [a.strategies] if a.h2h else [[s] for s in a.strategies]
        bad = 0
        for g in groups:
            m = Market(params_for(a.scenario, a.seed, a.steps), [make(s, a.steps) for s in g], a.seed).run()
            bad += len(m.violations)
            for s in g:
                print(json.dumps({"strategy": s, **strategy_metrics(m, s)}, default=str))
        return 1 if bad else 0

    out = Path(a.out)
    rc = 0
    if a.cmd in ("all", "eval"):
        from mm.eval.runner import evaluate

        agg = evaluate(a.spec, out, a.workers)
        _print_eval(agg, out)
        rc = 1 if agg["total_violations"] else 0
    if a.cmd in ("all", "replay"):
        from mm.replay.evaluate import DATA_DIR, HOLDOUT_DIR, evaluate as replay_eval

        kw = {}
        if a.cmd == "replay":
            kw = {"minutes": a.segment_minutes, "step_ms": a.step_ms, "latency_ms": a.latency_ms}
        if getattr(a, "data", None):
            runs = [(Path(a.data), "real", True)]
        else:  # the development day, then the held-out days (latency sweep: dev day only)
            runs = [(DATA_DIR, "real", True), (HOLDOUT_DIR, "real_holdout", False)]
        for data, sub_dir, sweep in runs:
            if any(Path(data).glob("*.csv.gz")):
                r = replay_eval(out / sub_dir, data, workers=a.workers, latency_sweep=sweep, **kw)
                print(f"\n[{sub_dir}: {Path(data).name}]")
                _print_replay(r, out / sub_dir)
                rc = rc or (1 if r["agent_violations"] or r["total_errors"] else 0)
            else:
                print(f"\n(no real-market tapes in {data}; skipping replay)")
    if a.cmd in ("all", "bench"):
        from mm.eval.bench import run_bench

        b = run_bench(out)
        me, al = b["matching_engine"], b["agent_latency"]
        print(f"\n== benchmarks ({b['env']['implementation']} {b['env']['python']}) ==")
        print(f"  matching engine: {me['ops_per_sec']:,.0f} ops/s ({me['mean_ns_per_op']:,.0f} ns/op)")
        print(f"  aegis decision latency: p50={al['p50_us']:.1f}us p99={al['p99_us']:.1f}us "
              f"p99.9={al['p999_us']:.1f}us max={al['max_us']:.1f}us")
        print(f"  end-to-end simulator: {al['sim_steps_per_sec']:,.0f} steps/s")
        rc = rc or (1 if al["violations"] else 0)
    return rc


if __name__ == "__main__":
    sys.exit(main())

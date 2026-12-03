"""Command-line entry point.

    python -m mm all       [--spec data/eval_spec.json] [--out reports] [--workers N]
    python -m mm eval      [--spec ...] [--out ...] [--workers N]
    python -m mm bench     [--out ...]
    python -m mm serve-stdio
    python -m mm run       --scenario toxic --seed 1 --strategies aegis naive [--h2h]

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

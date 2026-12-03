"""Evaluation harness: expands a JSON spec into jobs, runs them in parallel,
aggregates with confidence intervals and paired tests.

Spec format (see ``data/eval_spec.json``)::

    {
      "n_steps": 3000,
      "suites": [
        {"name": "...", "mode": "isolated" | "head_to_head",
         "scenarios": ["calm", ..., "random"],
         "seeds": [first, last],                 # inclusive range
         "strategies": ["aegis", "naive", ...],
         "overrides": {"sigma": 2.0}}            # optional MarketParams overrides
      ]
    }

``isolated``: each strategy trades alone against the environment, with common
random numbers across strategies (paired comparison).
``head_to_head``: all strategies quote in the *same* book and compete for flow.
"""

from __future__ import annotations

import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from mm.eval.metrics import mean_ci, paired_test, strategy_metrics
from mm.eval.registry import make
from mm.sim.market import Market
from mm.sim.scenarios import params_for

CURVE_STRIDE = 30


def load_spec(path: str | Path) -> dict:
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(spec, dict) or not isinstance(spec.get("suites"), list):
        raise ValueError("spec must be an object with a 'suites' list")
    for s in spec["suites"]:
        for key in ("name", "scenarios", "seeds", "strategies"):
            if key not in s:
                raise ValueError(f"suite missing {key!r}: {s}")
        if s.get("mode", "isolated") not in ("isolated", "head_to_head"):
            raise ValueError(f"bad mode in suite {s['name']}")
    return spec


def expand_jobs(spec: dict) -> list[dict]:
    n = int(spec.get("n_steps", 3000))
    jobs = []
    for suite in spec["suites"]:
        lo, hi = suite["seeds"]
        mode = suite.get("mode", "isolated")
        for sc in suite["scenarios"]:
            for seed in range(int(lo), int(hi) + 1):
                groups = [list(suite["strategies"])] if mode == "head_to_head" else [
                    [s] for s in suite["strategies"]]
                for strats in groups:
                    jobs.append({
                        "suite": suite["name"], "mode": mode, "scenario": sc, "seed": seed,
                        "n_steps": n, "strategies": strats,
                        "overrides": suite.get("overrides") or {},
                        "keep_curve": seed == int(lo),
                    })
    return jobs


def run_job(job: dict) -> dict:
    params = params_for(job["scenario"], job["seed"], job["n_steps"], job["overrides"])
    strategies = [make(s, job["n_steps"]) for s in job["strategies"]]
    m = Market(params, strategies, seed=job["seed"]).run()
    res = {k: job[k] for k in ("suite", "mode", "scenario", "seed", "strategies")}
    res["wall_time_s"] = m.wall_time
    res["steps"] = params.n_steps
    res["violations"] = m.violations[:20]
    res["n_violations"] = len(m.violations)
    res["metrics"] = {s.name: strategy_metrics(m, s.name) for s in strategies}
    if job["keep_curve"]:
        res["curves"] = {
            "mid": m.mids[::CURVE_STRIDE],
            "fundamental": m.values[::CURVE_STRIDE],
            **{f"pnl:{n}": tr.mtm[::CURVE_STRIDE] for n, tr in m.traces.items()},
            **{f"inv:{n}": tr.inventory[::CURVE_STRIDE] for n, tr in m.traces.items()},
        }
    return res


def available_cpus() -> int:
    """CPUs actually usable: honours affinity masks and cgroup v2/v1 CPU quotas
    (``os.cpu_count()`` reports host CPUs inside a ``--cpus``-limited container)."""
    n = os.cpu_count() or 1
    if hasattr(os, "sched_getaffinity"):
        n = len(os.sched_getaffinity(0)) or n
    quota = None
    try:
        q, p = Path("/sys/fs/cgroup/cpu.max").read_text().split()[:2]
        if q != "max":
            quota = int(q) / int(p)
    except (OSError, ValueError):
        try:
            q = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us").read_text())
            p = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us").read_text())
            if q > 0:
                quota = q / p
        except (OSError, ValueError):
            pass
    if quota:
        n = min(n, max(1, int(quota + 0.5)))
    return max(1, min(32, n))


def run_all(jobs: list[dict], workers: int | None = None) -> list[dict]:
    workers = workers or available_cpus()
    if workers <= 1:
        return [run_job(j) for j in jobs]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        # map preserves input order -> deterministic aggregation
        return list(ex.map(run_job, jobs, chunksize=max(1, len(jobs) // (workers * 4))))


# ------------------------------------------------------------------ aggregation
def aggregate(results: list[dict]) -> dict:
    out: dict = {"suites": {}, "total_violations": 0, "total_runs": len(results)}
    for r in results:
        out["total_violations"] += r["n_violations"]
    by_suite: dict[str, list[dict]] = {}
    for r in results:
        by_suite.setdefault(r["suite"], []).append(r)
    for suite, rs in by_suite.items():
        table: dict = {}
        pnl_by: dict[tuple[str, str], dict[int, float]] = {}
        for r in rs:
            for name, mt in r["metrics"].items():
                cell = table.setdefault(r["scenario"], {}).setdefault(name, {"runs": []})
                cell["runs"].append(mt)
                pnl_by.setdefault((r["scenario"], name), {})[r["seed"]] = mt["pnl"]
        summary: dict = {}
        for sc, per in table.items():
            for name, cell in per.items():
                runs = cell["runs"]
                pm, pci = mean_ci([x["pnl"] for x in runs])
                summary.setdefault(sc, {})[name] = {
                    "n": len(runs),
                    "pnl_mean": pm, "pnl_ci95": pci,
                    "sharpe_mean": mean_ci([x["sharpe"] for x in runs])[0],
                    "max_dd_mean": mean_ci([x["max_drawdown"] for x in runs])[0],
                    "edge_per_lot": mean_ci([x["edge_per_lot"] for x in runs])[0],
                    "toxic_share": mean_ci([x["toxic_share"] for x in runs])[0],
                    "volume_mean": mean_ci([x["volume"] for x in runs])[0],
                    "max_abs_inv": max(x["max_abs_inventory"] for x in runs),
                    "limit": runs[0]["max_position_limit"],
                    "win_frac_positive": sum(1 for x in runs if x["pnl"] > 0) / len(runs),
                    "latency_p50_us": mean_ci([x["latency_p50_us"] for x in runs])[0],
                    "latency_p99_us": max(x["latency_p99_us"] for x in runs),
                    "kill_switch_trips": sum(1 for x in runs if x.get("diag_halted")),
                    "errors": sum(x["errors"] for x in runs),
                }
        # paired tests vs aegis, per scenario and pooled
        tests: dict = {}
        names = sorted({n for per in table.values() for n in per})
        if "aegis" in names and rs[0]["mode"] == "isolated":
            for other in names:
                if other == "aegis":
                    continue
                pooled_a, pooled_b = [], []
                for sc in table:
                    a, b = pnl_by.get((sc, "aegis"), {}), pnl_by.get((sc, other), {})
                    common = sorted(set(a) & set(b))
                    if not common:
                        continue
                    xa, xb = [a[s] for s in common], [b[s] for s in common]
                    tests.setdefault(other, {})[sc] = paired_test(xa, xb)
                    pooled_a += xa
                    pooled_b += xb
                if pooled_a:
                    tests.setdefault(other, {})["__pooled__"] = paired_test(pooled_a, pooled_b)
        out["suites"][suite] = {"mode": rs[0]["mode"], "summary": summary, "paired_vs_aegis": tests}
    return out


def evaluate(spec_path: str | Path, out_dir: str | Path, workers: int | None = None) -> dict:
    from mm.eval.report import write_reports

    spec = load_spec(spec_path)
    jobs = expand_jobs(spec)
    t0 = time.perf_counter()
    results = run_all(jobs, workers)
    elapsed = time.perf_counter() - t0
    agg = aggregate(results)
    agg["elapsed_s"] = elapsed
    agg["n_jobs"] = len(jobs)
    agg["sim_steps_total"] = sum(r["steps"] for r in results)
    agg["workers"] = workers or available_cpus()
    curves = [r for r in results if "curves" in r]
    write_reports(agg, curves, spec, Path(out_dir))
    return agg

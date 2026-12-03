"""Micro/macro benchmarks: matching-engine throughput, agent decision latency,
end-to-end simulation throughput."""

from __future__ import annotations

import json
import platform
import random
import sys
import time
from pathlib import Path

from mm.agents.aegis import AegisAgent
from mm.core.types import Side
from mm.eval.metrics import percentile
from mm.exchange.order_book import OrderBook
from mm.sim.market import Market
from mm.sim.scenarios import params_for


def bench_matching(n_ops: int = 200_000, seed: int = 7) -> dict:
    rng = random.Random(seed)
    book = OrderBook()
    live: list[int] = []
    t0 = time.perf_counter()
    fills = 0
    for _ in range(n_ops):
        u = rng.random()
        if u < 0.55:
            side = Side.BUY if rng.random() < 0.5 else Side.SELL
            px = 10_000 + (rng.randint(-15, 2) if side is Side.BUY else rng.randint(-2, 15))
            r = book.submit_limit("p%d" % rng.randint(0, 9), side, px, rng.randint(1, 10))
            fills += len(r.fills)
            if r.order_id is not None and book.get_order(r.order_id):
                live.append(r.order_id)
        elif u < 0.9 and live:
            i = rng.randrange(len(live))
            live[i], live[-1] = live[-1], live[i]
            book.cancel(live.pop())
        else:
            side = Side.BUY if rng.random() < 0.5 else Side.SELL
            fills += len(book.submit_ioc("taker", side, rng.randint(1, 20)).fills)
    dt = time.perf_counter() - t0
    assert not book.check_invariants()
    return {"ops": n_ops, "seconds": dt, "ops_per_sec": n_ops / dt, "fills": fills,
            "mean_ns_per_op": dt / n_ops * 1e9}


def bench_agent(n_steps: int = 6000, seed: int = 3) -> dict:
    agent = AegisAgent()
    m = Market(params_for("volatile", seed, n_steps), [agent], seed=seed).run()
    lat = agent.latencies_ns
    return {
        "decisions": len(lat),
        "p50_us": percentile(lat, 0.50) / 1e3,
        "p90_us": percentile(lat, 0.90) / 1e3,
        "p99_us": percentile(lat, 0.99) / 1e3,
        "p999_us": percentile(lat, 0.999) / 1e3,
        "max_us": max(lat) / 1e3,
        "sim_steps_per_sec": n_steps / m.wall_time,
        "violations": len(m.violations),
    }


def run_bench(out_dir: Path) -> dict:
    res = {
        "env": {"python": sys.version.split()[0], "implementation": platform.python_implementation(),
                "machine": platform.machine(), "system": platform.system()},
        "matching_engine": bench_matching(),
        "agent_latency": bench_agent(),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "bench.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res

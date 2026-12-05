# Aegis: Adversarial Market-Making Agent (Yubi Problem 3)

Aegis is an automated market maker that earns the spread and resists adverse
selection and toxic order flow. It ships with:

* a deterministic price-time-priority exchange,
* an adversarial market simulator (informed traders, latency snipers, momentum
  traders, a repricing liquidity provider, jumps, flash crashes and regime switches),
* an evaluation harness covering in-sample, out-of-sample, ablation and
  head-to-head suites,
* an invariant-driven test suite.

Runtime dependencies: **none** (pure Python 3.11 standard library).

## One-command run

```bash
make run
```

`make run` runs the 100-test invariant suite, all four simulator evaluation
suites (342 sessions, 1.03 M steps), the real-market replay on recorded
Binance data (a development day and two held-out days), and the benchmarks. Reports go to
`./reports/`. It picks the runtime automatically, through `scripts/run.sh`:

| Path | When | What it does |
|---|---|---|
| **Docker** (preferred) | the Docker engine is reachable | builds the pinned image (`python:3.11.9-slim-bookworm`) and runs it |
| **Local** (fallback) | no Docker | creates `.venv` with Python 3.11 and installs the hash-locked test deps (`--require-hashes`) |

Both paths run the same `scripts/run_all.sh` with the same environment
(`PYTHONHASHSEED=0`, derandomised Hypothesis). Force one with
`make run-docker` / `make run-local`, or with `MM_MODE=docker|local sh scripts/run.sh`
when `make` is not installed.

Measured on a 16-core Windows laptop: Docker path about **40 s** with a cached
image (the very first build adds the base-image pull); local path about **40 s**.
On GitHub's 4-core runners (slower and noisy) the last runs took 108 to 158 s with Docker and 86 to 105 s without. CI (`.github/workflows/ci.yml`) runs both paths
on a clean Ubuntu runner on every push and fails if either exceeds 3 minutes.

Without `make` or Git Bash (Windows PowerShell 5.1 has no `&&`):

```powershell
docker build -t aegis-mm:1.0.0 .; if ($?) { docker run --rm -v "${PWD}/reports:/app/reports" aegis-mm:1.0.0 }
```

The test suite runs alongside the evaluation (it uses one core, the evaluation
uses all of them), and its report is printed after it. The process exits
non-zero if any test fails or any invariant violation is observed, so CI can
gate on it directly.

## What you get

| file | content |
|---|---|
| `reports/dashboard.html` | Self-contained dashboard with KPI tiles, PnL bars with 95% CIs, equity, inventory and price curves per scenario |
| `reports/summary.md` | Every table: PnL ± CI, Sharpe, max drawdown, edge/lot, toxic share, inventory vs. limit, paired tests |
| `reports/results.json` | Raw aggregates plus the exact spec used |
| `reports/bench.json` | Matching-engine throughput, agent decision-latency percentiles, simulator steps/s |
| `reports/real/summary.md` | Real-market replay, development day: PnL, markouts, adverse selection, edge vs. fees, latency sweep |
| `reports/real_holdout/summary.md` | The same on two held-out days (used only to check fixed decisions) |

`reports/` is output-only (untracked). The repo ships `sample_reports/` from the
default run, plus `sample_reports/full/` from the larger spec, so you can read
the results without running anything.

## Architecture and execution flow

```
                       ┌──────────────────────── Market (sim/market.py) ────────────────────────┐
 per step t:           │ 1 fundamental V: diffusion + drift + jumps (+crisis shock, regimes)    │
                       │ 2 snipers hit any quote mispriced vs new V   ┐                         │
                       │ 3 noise / informed / momentum takers         ├─► OrderBook (exchange/) │
                       │ 4 background LP re-centres on lagged V       ┘   price-time priority,  │
                       │ 5 market makers act (random order each step)     STP, post-only, IOC   │
                       │ 6 exact integer ledger + invariant checks every step                   │
                       └───────────────▲──────────────────────────────┬──────────────────────────┘
                                       │ actions (place/cancel)        │ Observation (book, tape, own
                                       │                               ▼ fills, position, open orders)
┌───────────────────────────────── AegisAgent (agents/aegis/) ──────────────────────────────────────┐
│ FillLedger (idempotent) ─► reconcile vs venue ─► validate book ─► strip own liquidity             │
│ Estimators (O(1), EWMA): σ + jump detector · fill intensity A,k · flow imbalance · OFI · VPIN ·   │
│                          per-side markouts (significance-adjusted, winsorised, time-decayed)      │
│ Fair value = microprice + bounded flow/OFI alpha                                                  │
│ GLFT stationary quotes: reservation = fair − q·c2, half-spread = c1 + c2/2                         │
│ Overlays: markout penalty per side · VPIN excess · jump cool-down · size shrink under toxicity    │
│ Edge-constrained touch joining (never closer to reservation than the required edge)               │
│ Spread gate: below a 3-tick street spread, only inventory-reducing quotes                         │
│ RiskManager.shape (caps, reduce-only, no-cross, fat-finger) ─► reconcile (keep queue priority)    │
│ RiskManager.pre_trade_check: independent worst-case-exposure gate, rate limit, kill switch        │
└───────────────────────────────────────────────────────────────────────────────────────────────────┘
```

The design rationale, all formulas and the full list of invariants are in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The market-making literature and
industry practice the agent draws on are mapped component by component in
[docs/RESEARCH.md](docs/RESEARCH.md).

## Repository layout

```
src/mm/
  core/types.py            immutable value types; int ticks / int lots (exact ledger)
  exchange/order_book.py   CLOB matching engine + check_invariants()
  agents/base.py           Strategy interface (pure function of Observation)
  agents/aegis/            config, estimators, pricing (GLFT), risk, order_manager, agent
  agents/baselines.py      NaiveMM (fixed spread), ASMM (Avellaneda-Stoikov), TouchMM, GLFTGridMM (hftbacktest's example)
  sim/scenarios.py         scenario *distributions* + wide out-of-sample generator
  sim/market.py            adversarial multi-agent simulator, common random numbers
  eval/                    registry (incl. ablations), runner (parallel), metrics, report, bench
  adapters/stdio.py        JSON-lines tournament adapter (fail-safe)
  replay/                  real-market replay: tape loader, queue-aware fill engine, evaluation
tests/                     100 tests: unit, Hypothesis property tests, fuzzing, chaos agent, stress, replay fill rules
data/eval_spec.json        default evaluation spec (time-boxed); eval_spec_full.json (more seeds)
data/real/                 recorded Binance USD-M excerpts, development day (SHA-256-verified source)
data/real_holdout/         two held-out days, used only for final checks
data/real_confirm/         two more untouched days that confirmed the 3-tick gate (make replay-confirm)
scripts/fetch_binance.py   rebuilds data/real from data.binance.vision (stdlib only)
scripts/run.sh             `make run`: Docker if reachable, else hash-locked local venv
scripts/run_all.sh         shared entrypoint: tests -> evaluation -> benchmarks
scripts/compare_hftbacktest.py  optional: Aegis vs hftbacktest's examples in hftbacktest's own engine
.github/workflows/ci.yml   clean-machine check of both paths, 3-minute budget enforced
```

## Other commands

Run these inside the container, or locally with `PYTHONPATH=src`:

```bash
python -m mm run --scenario toxic --seed 3 --strategies aegis naive avellaneda --h2h   # one session, JSON metrics
python -m mm eval --spec data/eval_spec_full.json --out reports/full                  # bigger study
python -m mm bench                                                                    # latency/throughput only
python -m mm replay --latency-ms 100                                                  # real-data replay, slower venue
MM_SPEC=my_spec.json MM_WORKERS=4 sh scripts/run_all.sh                                # custom data
```

**Real-market data.** `data/real/` (5 Mar 2024) and `data/real_holdout/`
(12 and 20 Mar 2024) hold one-hour excerpts of Binance USD-M perpetual
futures (top of book plus every trade). They are rebuilt by
`make fetch-data` from data.binance.vision, with each source file checked
against Binance's SHA-256. To test another day or symbol, run
`python scripts/fetch_binance.py --date YYYY-MM-DD --symbols XUSDT --windows HH:MM/60 --out my_tapes`
and then `python -m mm replay --data my_tapes`. Fill rules and their
limits are in `docs/ARCHITECTURE.md §7`.

**Comparison with a real product.** hftbacktest is the open-source
backtester HFT practitioners use. `scripts/compare_hftbacktest.py` runs its two
published market-making examples (GLFT grid; queue-based maker for large-tick
assets), unchanged, inside its own engine on the same tapes, next to Aegis.
It is optional because hftbacktest is not a dependency (`pip install hftbacktest==2.4.4`).
Results are in `sample_reports/hftbacktest/summary.md`. On the held-out days,
the GLFT grid beats Aegis (+3.4 USDT per tape, t = 2.4) while carrying about
4× the inventory; Aegis beats the queue-based example (+29.1, t = 3.6). The
GLFT grid is also ported as a simulator baseline (`glft_grid`), where Aegis
beats it in-sample (+16.2k, t = 9.8) and in 80% of unseen markets.

**Evaluating against your own data.** Copy `data/eval_spec.json` and change the
scenarios, seed ranges or `overrides` (any `MarketParams` field, such as
`{"sigma": 4, "informed_rate": 1.5}`). Scenario names are `calm`, `volatile`,
`toxic`, `jumpy`, `trending`, `flash_crash`, `regime_switch` and `random`.
`random` is the wide-support out-of-sample generator.

## Tournament integration (bonus track)

The agent is a pure function `Observation -> list[Action]`
(`agents/base.py`), so it can be hosted by any harness. A language-agnostic
bridge is included:

```bash
docker run --rm -i aegis-mm:1.0.0 python -m mm serve-stdio
```

It reads one JSON observation per line and writes one JSON action list per
line. The format is in `src/mm/adapters/stdio.py`. A malformed input returns
`cancel_all` (fail-safe, never fail-open). Integer prices and quantities are
enforced at the boundary.

## Reproducibility

* Base image is pinned to `python:3.11.9-slim-bookworm`.
* Runtime dependencies: none. Test dependencies come from a hash-locked
  closure (`requirements-dev.lock`, installed with `--require-hashes`).
* Seeds are explicit. Every simulator component has its own RNG stream.
  `PYTHONHASHSEED=0`. Hypothesis is derandomised.
* Determinism is itself a test (`test_determinism_same_seed_same_result`).
* `.gitattributes` forces LF line endings, so a Windows checkout cannot break
  the shell entrypoint.

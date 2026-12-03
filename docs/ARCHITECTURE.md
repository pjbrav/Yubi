# Architecture & design notes

This document is the long-form companion to `SUBMISSION.md`. It covers every
formula, design decision and invariant that comes up in a technical defense.

## 1. Units and exactness

* Price is an `int` in ticks. Quantity is an `int` in lots. Cash is an `int` in tick-lots.
* Floats appear only in *estimates*: σ, A, k, VPIN, fair value. They never appear in the ledger.
* Consequence: cash and position conservation across all participants is
  asserted with `==` at every step, not with a tolerance. A float ledger
  drifts, and a tolerance can hide a real one-lot bug.

## 2. Exchange (`exchange/order_book.py`)

| Structure | Why |
|---|---|
| `dict[price] -> deque[Order]` per side | FIFO inside a level gives time priority; head pop is O(1) |
| `list[int]` of active prices, kept sorted with `bisect` | Best price is O(1). Insert or delete is O(L) for L levels (L < 50), and memmove in C beats a heap with lazy deletion in CPython |
| `dict[order_id] -> Order` | O(1) cancel |
| `dict[owner] -> set[order_id]` | O(1) open orders per participant |

Order types:
* limit (optionally post-only, rejected if it would cross);
* IOC with optional limit (a market order is IOC with no limit).

Self-trade prevention is *cancel-passive*.

Inputs are validated: strict `int` (rejects `bool` and `float`), price in
[1, 1e9] and quantity in [1, 1e7]. Bad input is **rejected**, never raised,
so an adversarial participant cannot crash the venue.

`check_invariants()` checks:
* I1: the book is not crossed;
* I2: no empty levels or zero-quantity orders;
* I3: the indices agree with each other;
* I4: no order filled beyond its quantity;
* FIFO sequence ordering.

I5 (no self-trade) and I6 (post-only never takes) are enforced in code and
covered by property tests.

## 3. Simulator (`sim/market.py`)

Order of events within one step:

1. **Fundamental V:** `dV = μ + σ·Z + J·1{U<p_jump}` with `|J| ~ Exp(mean)` and a
   random sign. This is followed by an optional one-off crisis shock and Markov
   regime switching between benign and toxic flow.
2. **Snipers:** they buy every ask below `V − 3` and sell every bid above `V + 3`,
   up to a cap. This is latency arbitrage against stale quotes.
3. **Takers, in random order:**
   * **noise:** Poisson arrivals, geometric sizes, random side, market orders;
   * **informed:** trade only when `|V − touch| ≥ edge`, with an IOC limited at `V ∓ edge`;
   * **momentum:** follow the sign of the mid change over a lookback window.
4. **Background liquidity provider:**
   * keeps a ladder around `lp_est ← lp_est + λ·(V + noise − lp_est)`, a lagged and noisy view of V;
   * its half-spread widens with σ and by a multiplier during a crisis;
   * it is **not** post-only, so when it reprices it takes stale maker quotes (one more adverse channel);
   * it reconciles by diff, so its queue position survives between steps.
5. **Market makers act** in a random permutation (fair in head-to-head). A
   strategy that raises an exception has its orders cancelled and the venue
   keeps running.

**Common random numbers.** Each component draws from its own `random.Random`
stream (V, noise, informed, LP, momentum, ordering, regime). The same
(params, seed) therefore gives the same exogenous path for every strategy
(this is tested). PnL differences are attributable to the strategy, and a
*paired* t-test is valid, which gives much tighter CIs than unpaired comparison.

**Metrics.** PnL is marked to the true fundamental V_T, not the mid, so a
strategy cannot look good by pushing the mid at the end. Edge per lot is
`side·(V_fill − price)`, the value captured against the truth.

## 4. Agent (`agents/aegis/`)

### 4.1 Estimators (all O(1) per update)

| Estimator | Formula and notes |
|---|---|
| Volatility | EWMA of (Δmid)². The jump flag fires when `|Δmid| > max(z·σ, min_ticks)` |
| Fill intensity | `λ(δ) = A·e^{−kδ}`. A is an EWMA of trades per step. k is the exponential MLE, k = 1/E[depth of trade from mid], clamped |
| Flow imbalance | EWMA of signed aggressor volume divided by EWMA of volume, in [−1, 1] |
| OFI | Cont–Kukanov–Stoikov best-level OFI `e_t`, normalised by EWMA of abs(e) |
| VPIN | Volume-clock buckets, sized adaptively at about 5 steps of volume; mean of abs(B−S)/V over the last n buckets |
| Markouts | For every own fill: adverse = `side·(mid_{t+H} − mid_pre-fill)`. Per-side EWMA of the mean and of the second moment |

**Markout penalty:**

```
penalty = max(0, −mean − z·SE),   SE = sqrt(var / n_eff),   n_eff = (2 − a)/a
```

Samples are winsorised at `3σ√H`, and the estimate decays toward 0 in
**time** (half-life of 300 steps) as well as per fill.

### 4.2 Fair value

```
fair = microprice + clip(1.5·flow + 0.5·OFI, ±3) · max(σ, 1)
microprice = (bid·q_ask + ask·q_bid) / (q_bid + q_ask)
```

All book inputs are computed **after removing the agent's own resting
liquidity** (`exclude_own`). Without that step the agent's quotes would move
its own reference price and create a feedback loop.

### 4.3 Optimal quotes: GLFT

Avellaneda–Stoikov's finite-horizon quotes depend on (T − t), which makes no
sense for a desk that runs continuously. GLFT give the ergodic (T → ∞)
approximation:

```
c1 = ln(1 + γ/k) / γ
c2 = σ · sqrt( γ/(2Ak) · (1 + γ/k)^(1 + k/γ) )      (computed in log space)
reservation r = fair − clip(q·c2, ±max_skew),   q = position / base_size
half-spread  h = clip(c1 + c2/2, min_half, max_half)
bid = r − h − extra_bid,   ask = r + h + extra_ask
```

Sanity limits that are tested:
* as γ → 0, c1 → 1/k (the monopolist markup);
* c2 increases with σ and decreases with A.

### 4.4 Toxicity overlays

```
vpin_excess = max(0, VPIN − max(0.35, VPIN_longrun))
common      = 3·vpin_excess·σ + 1.5·σ·1{jump cool-down}
extra_side  = common + min(25, markout_penalty(side))
size        = round(base · clip(1 − 2·vpin_excess − 0.5·1{cool-down}, 0.3, 1))
```

VPIN of purely random flow over finite buckets is not zero. It is therefore
measured against an adaptive long-run baseline: VPIN detects *changes* in
toxicity, and markouts price its persistent level.

### 4.5 Edge-constrained touch joining

k is estimated from where trades print, which is mostly where *other*
liquidity sits. The GLFT spread therefore ends up just behind the touch, and
the agent starves (about 4× fewer fills, measured).

The fix: move each quote up to the street's touch, improving it by one tick if
the street spread is ≥ 3 ticks, **but never closer to r than
`min_half + extra_side`**. The model quote is a floor on how passive the agent
can be and is never loosened. The ablation measures this component at
+10.8k PnL per session (t = 13).

### 4.6 Risk (`risk.py`): defence in depth

**Stage 1, `shape`:**
* inventory caps per side;
* reduce-only mode when halted;
* post-only clamp (`bid ≤ best_ask − 1`);
* fat-finger band around the mid;
* drop both sides if they would self-cross.

**Stage 2, `pre_trade_check`:** an independent gate over the concrete action list.
* It rebuilds worst-case exposure from the **venue's** open-order view.
* With `assume_cancel_latency` (the default), cancelled orders still count as
  live, which is correct on a real venue where a cancel may lose the race
  against a fill.
* It then admits places only while R1/R2 hold, enforces post-only and integer
  types, and applies the message budget with cancels first.

**Kill switch:** a drawdown from the mark-to-market peak, or an absolute loss,
**latches** the agent into reduce-only quoting.

### 4.7 Order management

* **`FillLedger`:** idempotent under duplicate or replayed fills. It uses a
  bounded set of seen ids plus an eviction watermark. On a mismatch with the
  venue's position it counts a reconcile break and resyncs to the venue, which
  is the source of truth.
* **`reconcile`:** a minimal diff that keeps a resting order (and its queue
  priority) only if the order:
  * is at the desired price or **more passive** by at most the hysteresis;
  * is not larger than the desired size.

  An order that is more aggressive than the model wants is never kept: that is
  exactly the stale quote toxic flow picks off.

## 5. Invariant catalogue

| ID | Invariant | Enforced by | Verified by |
|---|---|---|---|
| I1–I4 | Book integrity, FIFO, no over-fill | `OrderBook` | `check_invariants` every 50 steps (every step in tests); Hypothesis random streams |
| I5 | No self-trade | STP in `_match` | unit test + property test |
| I6 | Post-only never takes | `_would_cross` | property test |
| C1 | Σcash = 0, Σposition = 0 (exact) | integer ledger | simulator every step |
| R1/R2 | Worst-case exposure ≤ limit | `pre_trade_check` | simulator every step; Hypothesis on arbitrary action lists |
| R3 | Order sanity (post-only, int, band, size) | `_order_ok` | Hypothesis, agent fuzzing |
| R4 | Message rate | `pre_trade_check` | unit + Hypothesis |
| R5 | Kill switch latched, reduce-only | `RiskManager` | unit tests |
| L1 | Fills applied exactly once | `FillLedger` | Hypothesis redelivery test |
| D1 | Determinism | seeded streams, no wall-clock in decisions | test |

**Mutation check.** Each of the following was disabled in turn, and the suite
failed every time:
* the buy-exposure check;
* self-trade prevention;
* fill dedupe;
* post-only;
* the inventory cap in `shape`.

## 6. Scalability: where it breaks at 10×

| Bottleneck | Measured | Remediation |
|---|---|---|
| CPython matching engine | about 11–13 µs/op, 78–88k ops/s | Rust core with a fixed-range array ladder (O(1) level access) and incremental level totals |
| Snapshot rebuilt per maker per step | O(depth × orders at level) | maintained level aggregates plus delta feeds |
| Agent hot path | p50 32–35 µs, p99 77–108 µs (object allocation) | PyO3 or Rust estimators, preallocated buffers |
| Evaluation | embarrassingly parallel; 20 s for 556 sessions on 16 cores | shard jobs across nodes (k8s jobs or Ray); deterministic per job |
| Multi-instrument | n/a | one agent per instrument plus a shared risk aggregator in risk units; multi-asset GLFT (Guéant 2017) |

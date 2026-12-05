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

### 4.5b Spread gate (`min_street_spread = 3`)

When the street spread (own orders excluded) is narrower than 3 ticks, the
agent keeps only quotes that *reduce* inventory. Half a tick is less than the adverse move
that typically follows a fill there: on the development day, Aegis fills taken
at a 1-tick spread lost 0.95 ticks per lot after 30 s, while fills at wider
spreads were about break-even (−0.05). The gate was fixed on that day, then
tested on two later days it had never seen (§7): +1.19 USDT per segment,
t = 8.0, better on all six symbol-days. It never fires in isolated simulator
runs (the street spread there is ≥ 3 ticks) and is neutral in crowded
head-to-head runs (+148 tick-lots, t = 1.3).

The threshold was then raised from 2 to 3 ticks. That choice was screened on
the dev and held-out days (held out: +0.34 USDT per segment, t = 6.4), so
those days were no longer clean evidence for it. The rule for confirming it was
set *before* looking: it had to beat the 2-tick gate with t > 2 on two further
untouched days (26 and 28 Mar 2024, `data/real_confirm/`). It did: +0.094 USDT
per segment, t = 4.6, edge −0.48 → −0.22 bps, never worse on any symbol-day.
In the simulator it changes nothing in isolated runs and is neutral
head-to-head (Aegis still has the highest mean in all 8 scenarios).

Two other ideas were tested and rejected on the same evidence: deciding
faster (100 ms or 50 ms steps) bought more toxic fills and lost money
(t = −1.2 and −2.2), and a queue-imbalance filter showed no effect (t = −0.5).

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
| CPython matching engine | about 10–13 µs/op, 78–100k ops/s | Rust core with a fixed-range array ladder (O(1) level access) and incremental level totals |
| Snapshot rebuilt per maker per step | O(depth × orders at level) | maintained level aggregates plus delta feeds |
| Agent hot path | p50 32–35 µs, p99 77–108 µs (object allocation) | PyO3 or Rust estimators, preallocated buffers |
| Evaluation | embarrassingly parallel; 20 s for 556 sessions on 16 cores | shard jobs across nodes (k8s jobs or Ray); deterministic per job |
| Multi-instrument | n/a | one agent per instrument plus a shared risk aggregator in risk units; multi-asset GLFT (Guéant 2017) |

## 7. Real-market replay (`replay/`)

The simulator tests behaviour against adversaries we can control. The replay
tests the same, unchanged agent against **recorded Binance USD-M perpetual
futures data** that it was never tuned on.

**Data** (`scripts/fetch_binance.py`):
* Binance public daily files from data.binance.vision: `bookTicker` (every
  best bid/offer change) and `aggTrades` (every print, with its aggressor side).
* Every zip is checked against Binance's published SHA-256 before use.
* `data/real/` is the **development day** (5 Mar 2024). `data/real_holdout/`
  holds **two held-out days** (12 and 20 Mar 2024) downloaded only after the
  spread gate was fixed. They were later used to screen the 3-tick threshold,
  so `data/real_confirm/` (26 and 28 Mar 2024) holds two more days used only
  to confirm that one decision (`make replay-confirm`). `make run`
  replays the dev and held-out days and reports them separately (the latency sweep runs on the
  development day only, to stay inside the 3-minute budget).
* The committed excerpts store integer ticks and quantity
  steps. Tick size and quantity step are inferred from the data (GCD of all
  observed values), and book states are thinned to 100 ms.

**Fill model** (`replay/engine.py`) follows the conservative conventions of
open-source HFT backtesters (hftbacktest's risk-averse queue model):

| Rule | Treatment |
|---|---|
| Latency | Decisions every 250 ms. Orders and cancels land 25 ms later. A cancel in flight can still be filled. |
| Post-only | Rejected if it would cross on arrival |
| Joining the touch | Queue behind the entire displayed size |
| Improving the touch | Nothing ahead |
| Behind the touch | Cannot fill until the price becomes the touch (depth is unknown) |
| Queue advance | Only through trades at our price, or the displayed size shrinking below our queue. Cancellations ahead are never assumed. |
| Fills | Trade through our price: up to the traded size. Trade at our price: only the excess over the queue. Book crossing our price: up to the displayed size. Whole lots only. |
| Market impact | None: orders are virtual. A lot is 1/100 of the median touch size, so our orders stay small relative to the queue. |

**Metrics** follow desk practice:
* PnL in USDT;
* captured spread and markouts at 1 s, 5 s and 30 s, in bps of notional;
* adverse selection = captured spread − 30 s markout;
* edge in bps (the maker fee at which the strategy breaks even), compared
  with Binance's retail maker fee of 2 bps;
* Sharpe on 1-minute increments, max drawdown, max inventory.

Segments are 10 minutes from a cold start, paired across strategies by
segment. A latency sweep (5, 25, 100 and 200 ms) shows how much edge
survives slower infrastructure.

**Results** (25 ms latency; PnL in USDT per 10-minute segment; edge in bps):

| | Dev day (54 segments) | Held-out days (108) | Confirmation days (108) |
|---|---|---|---|
| Aegis | +0.09 PnL, −0.49 bps | −0.25 PnL, −0.50 bps | −0.04 PnL, −0.22 bps |
| Aegis, 2-tick gate (previous default) | +0.04, −0.70 | −0.59, −0.73 | −0.13, −0.48 |
| Aegis without spread gate | −0.80, −1.01 | −1.79, −1.15 | −0.84, −1.04 |
| Avellaneda–Stoikov | −0.75, −0.43 | −0.65, −1.05 | −0.32, −0.99 |
| Touch-joiner | −19.35, −2.07 | −6.90, −1.35 | −3.04, −0.93 |
| Naive | −11.39, −2.61 | −1.62, −1.73 | −0.18, −0.64 |

Aegis now beats Avellaneda–Stoikov on both unseen sets: +0.40 USDT per segment
held out (t = 6.6) and +0.28 on the confirmation days (t = 6.0).

No passive strategy profits after Binance's 2 bps retail fee: half a tick is
0.36 bps (TRX) to 1.17 bps (NEAR). Touch joining, worth +10.8k in the
simulator, slightly hurts on real data (−0.10 USDT per segment held out,
t = −2.9); it is kept because the simulator and tournament reward competing
for flow, and the gate already removes its worst fills.

**Independent check.** Running Aegis inside hftbacktest's own engine on the same
held-out tapes gave an edge of −0.79 bps with the earlier 2-tick gate (this
replay: −0.73) and −0.83 bps with the 3-tick gate (this replay: −0.50; less
agreement, so treat the replay's edge as the optimistic side), and the result
barely changes between hftbacktest's probabilistic and risk-averse queue
models. See `scripts/compare_hftbacktest.py` and README, "Comparison with a
real product".

**What it cannot show:**
* market impact and queue displacement by our own size;
* hidden or iceberg liquidity;
* fee or rebate tiers beyond the flat comparison;
* behaviour of other makers reacting to us.

These are the same limits any top-of-book replay has.

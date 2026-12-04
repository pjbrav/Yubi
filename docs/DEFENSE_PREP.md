# Defense prep: likely questions and grounded answers

**Q: How do you know the agent isn't overfitted to your simulator?**
1. Scenarios are *distributions*: every seed draws new parameters.
2. The out-of-sample suite uses a separate generator (`random_environment`)
   with much wider ranges and seeds 10001+, none of which were looked at during
   development (dev seeds were 1–8).
3. Every agent parameter is a structural preference (risk aversion,
   half-lives, safety bounds). Market state is estimated online.
4. The results hold out of sample: the advantage is *larger* there (+17.5k vs
   +11.4k against Naive).
5. The test suite also runs 25 Hypothesis-generated extreme environments,
   checking invariants rather than PnL.

**Q: Your simulator is your own. Isn't evaluation circular?**
Partly, and that is why the claims are split:
* **Safety claims** (limits, no double fills, conservation) are *structural*.
  They hold for any input stream: they are property-tested on arbitrary action
  lists and fuzzed observations, independent of the simulator.
* **Profitability claims** are relative (paired against the baselines under
  common random numbers) and are reported with CIs.
* **Real data:** the same agent, with its configuration frozen, is replayed on
  recorded Binance perpetual futures (`python -m mm replay`). See the next
  question for what that shows. The live tournament is the final
  out-of-sample test, and the stdio adapter is ready for it.

**Q: Aegis loses money on real data. Isn't that a failure?**
Every passive strategy loses before fees on those tapes, because the
conditions are hostile to slow makers:
* one-tick spreads (about 0.8 to 1.4 bps);
* decisions every 250 ms;
* a conservative queue model that only advances on trades.

The adverse selection paid (about 1.8 bps over 30 s) exceeds the spread
captured. That is what the industry expects: one-tick crypto books are a
queue-priority game won by microsecond infrastructure and maker rebates.

What the replay *does* show:
* Aegis loses half as much per traded dollar as the simple touch-joiner
  (edge −1.0 vs −2.1 bps) and beats it by +18.6 USDT per segment (t = 2.8).
* The toxicity layer is significantly positive on real flow (t = 2.4).
* Aegis never breaches its position limit. The touch-joiner and the
  fixed-spread maker breach theirs 23 to 113 times once cancels take time to land.

What I would change for a real desk: faster decisions (event-driven, not
250 ms), a minimum-edge filter that stops quoting when the expected markout
exceeds the spread, and calibration to the venue's fee tier. I did **not**
re-tune on this data, because that would overfit the test set.

**Q: Why GLFT and not Avellaneda–Stoikov?**
AS quotes depend on the time remaining (T − t). For a continuously running
desk that is an artefact: spreads collapse toward the session end. GLFT is the
T → ∞ (ergodic) solution of the same control problem, in closed form. AS is
included as a baseline, and Aegis beats it by +16.7k OOS (t = 10.5).

**Q: Why did the toxicity layer barely help mean PnL in the simulator?**
* In this simulator the informed flow is partly pre-priced by the
  microprice/flow alpha. Touch joining also already demands a minimum edge.
* The overlays measurably raise edge per lot (2.92 → 3.88) and cut toxic fill
  share (0.11 → 0.08) out of sample.
* Their mean-PnL effect is +1.3k at t = 2.0. They are insurance against
  *smarter* adversaries than the ones simulated, which is what the live round
  is likely to contain.

On **real** Binance flow the same layer is significantly positive (+3.3 USDT
per segment, t = 2.4, 81% of segments). Real toxic flow is better at
picking off stale quotes than the simulated adversaries are.

The report states both results rather than inflating either.

**Q: What if the venue has latency and your cancel doesn't land?**
`assume_cancel_latency=True` (the default) counts orders being cancelled as
still live in the worst-case exposure check. The cost: near the limit, a
cancel-replace defers the new order by one step. R1/R2 then hold even if every
in-flight cancel loses the race against a fill.

**Q: A fill arrives twice, or a fill is missed?**
* **Twice:** `FillLedger` dedupes by id, so it is never double-counted (tested).
* **Missed:** the ledger disagrees with the venue's drop-copy position. The
  agent counts a reconcile break and resyncs to the venue (tested).

**Q: The book goes one-sided or crossed (bad feed)?**
The agent cancels every resting order and does not quote until the book is
valid again (tested for empty, one-sided, crossed and zero-size books).

**Q: An opponent spoofs depth to move your microprice?**
* The alpha is clipped at ±3σ.
* The agent never quotes inside its required edge around the reservation price.
* Fat-finger bands cap absurd prices.
* Depth-based signals carry little weight (OFI 0.5 vs flow 1.5), because trade
  flow costs money to fake and depth does not.

**Q: Change a constraint live, e.g. "max position is now 30, and no quotes wider than 6 ticks"?**
* `AegisConfig(max_position=30, max_half_spread=3)` is all it takes.
* The worst-case gate scales automatically, and the invariant tests are
  parameterised on the config.
* For per-scenario stress use `--spec` with `overrides`, for example
  `{"informed_rate": 2.0}`.

**Q: What breaks first at 10× load?**
The CPython matching engine (12 µs/op) and per-maker snapshot construction. See
`ARCHITECTURE.md §6` for the remediation table.

**Q: Why discrete time?**
* **Pros:** reproducibility, and a clean causal ordering in which makers are
  always one step stale, which is the adverse selection we want to stress.
* **Cost:** no intra-step queue races.

An event-driven engine with latency distributions is the next step; the
`OrderBook` already works unchanged under event-driven use.

**Submission Header:** Problem 3 – Adversarial Market-Making Agent
**Candidate Name:** Parth Jaiswal
**Institution & Roll Identifier:** Vellore Institute of Technology (VIT) | 23BRS1323
**GitHub Repository Link:** https://github.com/pjbrav/Yubi
**Target Commit Hash:** _[SHA]_

## 1. Problem Definition
A market maker earns the spread from uninformed flow but faces **adverse selection** (informed traders and snipers hit quotes just before the price moves) and **inventory risk** (one-sided flow builds positions that trends and jumps punish). Goal: profitable quoting under hard limits against unseen regimes and opponents.

## 2. Solution Approach with Use Case
1. `make run` (pinned container, or a hash-locked virtualenv without Docker) runs 74 tests, simulates 374 sessions and writes reports in about 35 s; CI checks both.
2. The agent sees only venue data (book, tape, own fills and orders) and returns place/cancel actions; `serve-stdio` (JSON lines) plugs it into a tournament harness.

**Trade-offs:** makers act one step stale (realistic latency); integer-only ledger, zero dependencies (exact conservation); scenarios are parameter distributions with disjoint, wider out-of-sample (OOS) seeds (no overfitting); pending cancels count as live (latency-safe limits, fewer fills).

## 3. User Interface Design
CLI (`run`, `eval`, `bench`, `serve-stdio`), an offline HTML dashboard (KPIs, PnL with CIs, equity and inventory curves), JSON and Markdown reports.

## 4. System Architecture & Technical Approach
* **Quoting:** the stationary GLFT closed form (Guéant–Lehalle–Fernandez-Tapia).
  * Reservation price: `fair − q·c₂`. Half-spread: `c₁ + c₂/2`.
  * `c₁ = ln(1+γ/k)/γ` and `c₂ = σ·√(γ/(2Ak)·(1+γ/k)^(1+k/γ))`.
  * σ, A, k: online O(1) EWMA estimators.
* **Fair value:** microprice plus bounded flow-imbalance and OFI alpha, after stripping the agent's own liquidity.
* **Toxicity overlays:** per-side markout penalty (significance-adjusted, winsorised, time-decayed), VPIN excess, jump cool-down and size reduction.
* **Touch joining:** quotes move up to the street's touch only while the required edge holds.
* **Engine:** price → FIFO deque, bisect-sorted price list. **Evaluation:** parallel, common random numbers (valid paired tests).

## 5. Invariants, Concurrency & Edge Conditions
An independent pre-trade gate guarantees, and the simulator checks every step:
* `pos + Σlive_buys ≤ L` and `pos − Σlive_sells ≥ −L`, hence `|pos| ≤ L`;
* post-only, integer, price-banded orders and a message cap;
* a latched kill switch (reduce-only afterwards) and idempotent fills;
* conservation, an uncrossed book, price-time priority, no over-fills or self-trades, determinism.

**Concurrency:** the agent is single-threaded and deterministic; cancel-versus-fill races are covered by counting pending cancels as live; evaluation processes share nothing.

Tests: Hypothesis properties, fuzzed observations, degenerate books, duplicated/missed fills, a chaos agent, 25 extreme environments. Mutation tests (disabling STP, post-only, dedupe, risk caps) are all caught.

## 6. Empirical Benchmarks & Performance Metrics
**Environment:** 16-core Windows laptop, CPython 3.11.9. Sessions: 3000 steps, jump-diffusion fundamental, Poisson takers. PnL is in tick-lots, marked to the true value, mean ± 95% CI over 556 runs. Invariant violations: **0**.

| Suite | Aegis − Naive | Aegis − Avellaneda–Stoikov |
|---|---|---|
| In-sample (56 pairs) | +11,393 ± 3,444 (t=6.6, 88% wins) | +8,128 ± 1,372 (t=11.9, 96% wins) |
| **OOS (60 unseen)** | **+17,523 ± 4,719** (t=7.4, 93% wins) | **+16,651 ± 3,167** (t=10.5, 97% wins) |

* **OOS PnL / drawdown:** Aegis 28.3k / 1.8k; Naive 10.8k / 10.7k; AS 11.7k / 0.8k.
* **Head-to-head (shared book):** Aegis has the highest mean in all 8 scenarios; the confidence intervals overlap in 3.
* **Ablation:**
  * Touch joining is worth +10.8k (t=13.1).
  * Toxicity overlays raise OOS edge per lot 2.92 → 3.88 and cut toxic fill share 0.11 → 0.08; PnL effect is small (+1.3k, t=2.0): insurance, not alpha.
* **Latency (range over repeated runs):** p50 32–35 µs, p99 77–108 µs per decision; engine 78–88k ops/s.

## 7. Trade-Off Analysis & Scalability Limits
**Trade-offs:** Python favours auditability over throughput; discrete time cannot model intra-step queue races; one quote level per side gives up volume.

**At 10×:**
* Engine (~12 µs/op) is the bottleneck → Rust array-indexed tick ladder.
* Snapshots and object churn limit agent latency → delta feeds, PyO3 hot path.
* Multiple instruments → shared risk aggregator, multi-asset GLFT.

## 8. AI Assistance Audit Log
**Tool:** Claude Opus 5.5 (Claude Code) for code, tests and docs.

**AI flaws caught and fixed:**
1. **Wrong markout reference.** Markouts were measured from the post-fill mid, which hid adverse moves. Fixed to use the pre-fill mid.
2. **Biased, absorbing penalty.** `max(0, −mean)` widened quotes on noise; wide quotes stopped fills, so it never decayed. Fixed with a 1-SE threshold, winsorising and time decay.
3. **Pure GLFT starved fills.** A circular k estimate cost about 4× in fills. Fixed with touch joining.

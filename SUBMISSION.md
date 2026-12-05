**Submission Header:** Problem 3 – Adversarial Market-Making Agent
**Candidate Name:** Parth Jaiswal
**Institution & Roll Identifier:** Vellore Institute of Technology (VIT) | 23BRS1323
**GitHub Repository Link:** https://github.com/pjbrav/Yubi
**Target Commit Hash:** ef0d7fef2ed75b98fa210439c2185966095e2484

## 1. Problem Definition
A market maker earns the spread from uninformed flow but faces **adverse selection** (informed traders and snipers hit quotes just before moves) and **inventory risk** (one-sided flow builds positions that trends and jumps punish). Goal: profitable quoting under hard limits against unseen regimes and opponents.

## 2. Solution Approach with Use Case
1. `make run` (pinned container, or hash-locked virtualenv without Docker) runs 90 tests, 374 simulated sessions and 756 real-data replays in about 50 s; CI checks both.
2. The agent sees only venue data (book, tape, own fills/orders) and returns place/cancel actions; `serve-stdio` (JSON lines) plugs into tournaments.

**Trade-offs:** makers act one step stale (realistic latency); integer-only ledger, zero dependencies (exact conservation); scenario distributions with disjoint, wider out-of-sample (OOS) seeds; pending cancels count as live (latency-safe limits, fewer fills).

## 3. User Interface Design
CLI (`run`, `eval`, `replay`, `bench`, `serve-stdio`), offline HTML dashboard (KPIs, PnL with CIs, equity/inventory curves), JSON/Markdown reports.

## 4. System Architecture & Technical Approach
* **Quoting:** the stationary GLFT closed form (Guéant–Lehalle–Fernandez-Tapia).
  * Reservation price: `fair − q·c₂`. Half-spread: `c₁ + c₂/2`.
  * `c₁ = ln(1+γ/k)/γ` and `c₂ = σ·√(γ/(2Ak)·(1+γ/k)^(1+k/γ))`.
  * σ, A, k: online O(1) EWMA estimators.
* **Fair value:** microprice plus bounded flow/OFI alpha, own liquidity stripped.
* **Toxicity overlays:** per-side markout penalty (significance-adjusted, decaying), VPIN excess, jump cool-down, size cuts.
* **Touch joining:** quotes join the street's touch only while the required edge holds.
* **Engine:** price → FIFO deque, bisect-sorted price list. **Evaluation:** parallel, common random numbers (valid paired tests).
* **Real-data replay:** Binance top-of-book and trades with latency and a risk-averse queue model (hftbacktest-style).

## 5. Invariants, Concurrency & Edge Conditions
An independent pre-trade gate guarantees, and the simulator checks every step:
* `pos + Σlive_buys ≤ L` and `pos − Σlive_sells ≥ −L`, hence `|pos| ≤ L`;
* post-only, integer, price-banded orders and a message cap;
* a latched kill switch (reduce-only afterwards) and idempotent fills;
* conservation, an uncrossed book, price-time priority, no over-fills or self-trades, determinism.

**Concurrency:** single-threaded deterministic agent; cancel/fill races covered by counting pending cancels as live.

Tests: Hypothesis properties, fuzzed observations, degenerate books, duplicated/missed fills, a chaos agent, 25 extreme environments, replay fill rules. Seven deliberate rule-breaking mutations are all caught.

## 6. Empirical Benchmarks & Performance Metrics
**Environment:** 16-core Windows laptop, CPython 3.11.9. Simulator: 3000-step sessions, jump-diffusion fundamental, Poisson takers; PnL in tick-lots marked to true value, mean ± 95% CI over 556 runs. Violations: **0**.

| Suite | Aegis − Naive | Aegis − Avellaneda–Stoikov |
|---|---|---|
| In-sample (56 pairs) | +11,393 ± 3,444 (t=6.6, 88% wins) | +8,128 ± 1,372 (t=11.9, 96% wins) |
| **OOS (60 unseen)** | **+17,523 ± 4,719** (t=7.4, 93% wins) | **+16,651 ± 3,167** (t=10.5, 97% wins) |

* **Head-to-head:** highest mean in all 8 scenarios (CIs overlap in 3).
* **Ablation:**
  * Touch joining is worth +10.8k (t=13.1).
  * Toxicity overlays raise OOS edge/lot 2.92 → 3.88; PnL effect small (+1.3k, t=2.0).
* **Latency:** p50 ≈ 33 µs, p99 < 110 µs per decision; engine 80–100k ops/s.

**Real Binance data** (TRX/AAVE/NEAR perpetuals; calm, busy, crash hours of 5 Mar 2024; 54 segments; 25 ms latency; config untouched):
* Nobody profits before fees at 1-tick spreads. Edge: Aegis −1.0 bps, touch −2.1, naive −2.6.
* Aegis beats touch-joining +18.6 USDT/segment (t=2.8); ties Avellaneda–Stoikov, which barely trades.
* Toxicity overlays now pay (t=2.4); touch joining slightly hurts (t=−1.9).
* Baselines breach limits under latency 23–113 times; Aegis never.

## 7. Trade-Off Analysis & Scalability Limits
**Trade-offs:** Python trades throughput for auditability; discrete time misses intra-step queue races; one level per side gives up volume.

**At 10×:**
* Engine (~12 µs/op) → Rust array-indexed tick ladder.
* Snapshots, object churn → delta feeds, PyO3 hot path.
* Many instruments → shared risk aggregator, multi-asset GLFT.

## 8. AI Assistance Audit Log
**Tool:** Claude Opus 5.5 (Claude Code) for code, tests and docs.

**AI flaws caught and fixed:**
1. **Wrong markout reference.** Markouts used the post-fill mid, hiding adverse moves; fixed to the pre-fill mid.
2. **Absorbing penalty.** `max(0, −mean)` widened quotes on noise, stopping fills, so it never decayed. Fixed: 1-SE threshold, winsorising, time decay.
3. **Optimistic replay fills.** A trade through our price filled the whole order, even when smaller. Fixed: capped at traded/displayed size, tested.

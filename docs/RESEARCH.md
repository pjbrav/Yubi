# What the best market makers do, and where each idea lives in Aegis

Aegis does not invent a new theory. It combines the techniques that published
research and production market makers rely on, and it is explicit about which
idea sits in which file.

| Source | Idea | Where in Aegis |
|---|---|---|
| Ho & Stoll (1981); Avellaneda & Stoikov (2008), *High-frequency trading in a limit order book* | The dealer's inventory-risk control problem: reservation price `s − qγσ²(T−t)`, Poisson fills with intensity `A·e^{−kδ}` | `ASMM` baseline (`agents/baselines.py`); the A, k intensity model in `estimators.py` |
| Guéant, Lehalle & Fernandez-Tapia (2013), *Dealing with the inventory risk* | Stationary closed-form quotes (`c1`, `c2`); the "GLFT formulas" used by bank dealers | `pricing.glft_coefficients` |
| Hummingbot's Avellaneda market-making strategy (open-source production bot) | Online estimation of σ and of the trading intensity (A, k) instead of fixed parameters | `VolatilityEstimator`, `IntensityEstimator` |
| Glosten & Milgrom (1985); Kyle (1985) | The spread must cover the expected loss to informed traders | markout penalty and VPIN overlay (`agent.py §5`) |
| Easley, López de Prado & O'Hara (2012), *Flow toxicity and liquidity in a high-frequency world* | VPIN: volume-clock order imbalance as a real-time toxicity gauge | `estimators.VPIN` (adaptive bucket size and baseline) |
| Cont, Kukanov & Stoikov (2014), *The price impact of order book events* | Order-flow imbalance (OFI) predicts short-horizon price changes | `estimators.OrderFlowImbalance` → fair-value alpha |
| Stoikov (2018), *The micro-price* | An imbalance-weighted mid is a better fair value than the mid | `estimators.microprice` |
| Cartea, Jaimungal & Penalva (2015), *Algorithmic and HF Trading* | Adverse-selection-aware quoting; short-term alpha in quotes; inventory penalties | alpha term plus per-side asymmetric widening |
| Budish, Cramton & Shim (2015), *The HFT arms race* | Stale-quote sniping after public news is the dominant adverse-selection channel for makers | `snipers` in the simulator; jump cool-down in the agent |
| Dealer markout analysis (standard desk practice) | Measure PnL from mid moves after each fill; widen the side that is getting picked off | `MarkoutTracker` (per-side, significance-adjusted) |
| Exchange and broker pre-trade risk controls (e.g. SEC Rule 15c3-5 "market access rule") | Hard pre-trade limits independent of strategy logic: credit and position caps, fat-finger price bands, message throttles, kill switch | `RiskManager.pre_trade_check` |
| hftbacktest (open-source HFT backtester) and its risk-averse queue model | Replay recorded order-book and trade data with latency and conservative queue position; judge makers by markouts, not just PnL | `replay/engine.py`, `replay/evaluate.py`; its published GLFT grid example is the `glft_grid` baseline, and `scripts/compare_hftbacktest.py` runs Aegis against its examples in its own engine |
| Queue-position economics (e.g. Moallemi & Yuan) | Resting orders keep their time priority: do not cancel and replace without a reason | `reconcile` with passive-only hysteresis |

## Lessons we applied

1. **Inventory control beats prediction.** The naive maker in our trending and
   flash-crash scenarios loses everything to inventory. GLFT skew alone fixes
   most of this.
2. **Competing for flow matters more than squeezing the spread.** Touch joining
   was the single largest gain in the ablation (+10.8k per session).
3. **Toxicity defences are insurance.** In our ablation they raise edge per lot
   and lower toxic fill share. Their mean-PnL gain is small. Real desks treat
   them the same way, as protection against the rare session that ends a
   strategy.
4. **Every adaptive defence needs a way out.** A widening rule that depends on
   fills can lock itself in: no fills means no update. Time decay, not only
   per-event decay, avoids that absorbing state.
5. **Never trust a noisy estimate through a `max(0, ·)`.** It is biased upward.
   Price only effects that are statistically significant.
6. **Real one-tick markets are harder than any simulator.** On recorded
   Binance data every passive strategy loses before fees at 250 ms decision
   speed. What separates them is how *much* adverse selection they absorb
   and whether their risk limits survive cancel latency.
7. **Choose when to trade, not only where to quote.** Refusing new inventory
   at a 1-tick spread improved real-data PnL on held-out days (t = 8.0),
   and widening that to 3 ticks helped again on two further untouched days
   (t = 4.6), while reacting faster made things worse. Test fixes on data you did not
   look at: an attractive imbalance pattern in bucketed fills failed the
   paired test.
8. **Compare against someone else's code, in someone else's engine.** The
   published hftbacktest GLFT grid beat Aegis on real data by quoting deep and
   accepting 4× the inventory, a style my own baselines did not cover. In the
   adversarial simulator the same strategy lost badly, which shows how much a
   benchmark verdict depends on the market it is run in.

## Second screen of candidate improvements

Each candidate was run against the default agent with paired seeds and
segments: simulator on fresh seeds (28 scenario runs, 30 random markets, 24
crowded head-to-head books), the dev day (54 segments) and the held-out days
(108). Differences are mean candidate − Aegis (t-statistic).

| Candidate | Sim scenarios | Sim random | Real dev | Real held out | Verdict |
|---|---|---|---|---|---|
| Adaptive joining (join only while joined fills earn ≥ 0) | −3.8k (−4.8) | −10.2k (−5.5) | +0.45 (+2.8) | +0.13 (+3.7) | rejected: small real gain, large sim cost |
| Passive ladder, 2 deeper levels | −2.2k (−4.8) | −0.7k (−0.3) | +0.90 (+2.0) | −0.42 (−5.8) | rejected: dev gain reverses held out |
| Passive ladder, 1 deeper level | −1.1k (−3.3) | +1.8k (+1.2) | +0.70 (+1.4) | −0.45 (−7.2) | rejected: same |
| Keep orders up to 3 ticks passive | −3.0k (−15.6) | −2.8k (−6.9) | +0.06 (+0.7) | +0.05 (+1.9) | rejected |
| Markout horizon 30 steps | −1.5k (−2.6) | −6.1k (−4.8) | +0.28 (+1.1) | +0.02 (+0.9) | rejected |
| Markout coefficient 2 | −1.0k (−3.2) | −2.6k (−4.1) | +0.67 (+2.6) | +0.07 (+2.8) | rejected: sim cost |
| Risk aversion γ = 0.1 | −0.8k (−4.4) | −1.5k (−4.4) | −0.44 (−1.4) | −0.00 (−0.2) | rejected |
| Risk aversion γ = 0.02 | +0.8k (+2.3) | +1.3k (+2.5) | +0.50 (+1.0) | +0.03 (+1.7) | not adopted: hits the inventory cap more often |
| Quote size 3 | −4.0k (−12.9) | −10.3k (−8.1) | +0.04 (+0.1) | +0.28 (+6.5) | rejected: trades less, earns less |
| **Spread gate 3 ticks** | 0 (identical) | 0 (identical) | +0.04 (+0.2) | +0.34 (+6.4) | **adopted after confirmation** |

The held-out days had been used in this screen, so the 3-tick gate was
confirmed on two more days downloaded afterwards (26 and 28 Mar 2024,
`data/real_confirm/`), with the pass rule (t > 2 against the 2-tick gate) set
before running: +0.094 USDT per segment, t = 4.6 (108 segments), never worse
on any symbol-day. In crowded head-to-head simulator books it is neutral
(−108 tick-lots, t = −0.5).

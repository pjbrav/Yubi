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
   while reacting faster made things worse. Test fixes on data you did not
   look at: an attractive imbalance pattern in bucketed fills failed the
   paired test.
8. **Compare against someone else's code, in someone else's engine.** The
   published hftbacktest GLFT grid beat Aegis on real data by quoting deep and
   accepting 4× the inventory, a style my own baselines did not cover. In the
   adversarial simulator the same strategy lost badly, which shows how much a
   benchmark verdict depends on the market it is run in.

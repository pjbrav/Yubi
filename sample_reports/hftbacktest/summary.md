# Aegis vs hftbacktest's published examples (hftbacktest 2.4.4 engine)

PnL in USDT per one-hour tape, minutes 10-60, marked to the mid; edge = PnL / value traded.
Fee columns apply a 0.5 bps maker rebate or Binance's 2 bps retail maker fee to the value traded.

## Queue model `power2`, development day (5 Mar 2024), 9 tapes

| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |
|---|---|---|---|---|---|---|
| aegis | 2.34 ± 10.45 | 646,105 | 0.33 | 5.93 | -12.01 | 68 |
| aegis_no_gate | 1.35 ± 10.77 | 1,164,686 | 0.10 | 7.82 | -24.53 | 78 |
| aegis_no_join | 4.32 ± 9.03 | 421,997 | 0.92 | 6.67 | -5.06 | 58 |
| hbt_glft_grid | 3.36 ± 4.26 | 272,663 | 1.11 | 4.88 | -2.70 | 195 |
| hbt_queue_mm | -80.30 ± 70.48 | 5,819,188 | -1.24 | -47.97 | -209.61 | 145 |

| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |
|---|---|---|---|
| aegis_no_gate | +1.00 | +0.81 | 67% |
| aegis_no_join | -1.98 | -1.32 | 11% |
| hbt_glft_grid | -1.02 | -0.30 | 22% |
| hbt_queue_mm | +82.64 | +2.20 | 89% |

## Queue model `power2`, held-out days (12 and 20 Mar 2024), 18 tapes

| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |
|---|---|---|---|---|---|---|
| aegis | -2.34 ± 1.52 | 534,559 | -0.79 | -0.86 | -8.28 | 33 |
| aegis_no_gate | -6.96 ± 3.22 | 1,526,780 | -0.82 | -2.72 | -23.92 | 50 |
| aegis_no_join | -1.36 ± 0.99 | 365,667 | -0.67 | -0.35 | -5.43 | 24 |
| hbt_glft_grid | 2.29 ± 2.43 | 287,164 | 1.43 | 3.09 | -0.90 | 125 |
| hbt_queue_mm | -30.20 ± 16.78 | 6,895,796 | -0.79 | -11.05 | -106.82 | 100 |

| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |
|---|---|---|---|
| aegis_no_gate | +4.62 | +4.03 | 100% |
| aegis_no_join | -0.98 | -2.74 | 11% |
| hbt_glft_grid | -4.63 | -2.84 | 11% |
| hbt_queue_mm | +27.86 | +3.55 | 94% |

## Queue model `riskaverse`, development day (5 Mar 2024), 9 tapes

| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |
|---|---|---|---|---|---|---|
| aegis | 2.43 ± 10.52 | 647,746 | 0.34 | 6.03 | -11.96 | 68 |
| aegis_no_gate | 1.66 ± 11.17 | 1,157,144 | 0.13 | 8.09 | -24.05 | 82 |
| aegis_no_join | 4.05 ± 9.09 | 425,416 | 0.86 | 6.42 | -5.40 | 58 |
| hbt_glft_grid | 3.36 ± 4.26 | 272,663 | 1.11 | 4.88 | -2.70 | 195 |
| hbt_queue_mm | -80.18 ± 70.85 | 5,803,721 | -1.24 | -47.93 | -209.15 | 145 |

| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |
|---|---|---|---|
| aegis_no_gate | +0.77 | +0.73 | 67% |
| aegis_no_join | -1.62 | -1.12 | 11% |
| hbt_glft_grid | -0.93 | -0.27 | 22% |
| hbt_queue_mm | +82.61 | +2.18 | 89% |

## Queue model `riskaverse`, held-out days (12 and 20 Mar 2024), 18 tapes

| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |
|---|---|---|---|---|---|---|
| aegis | -2.31 ± 1.48 | 532,305 | -0.78 | -0.83 | -8.22 | 33 |
| aegis_no_gate | -6.68 ± 3.06 | 1,520,571 | -0.79 | -2.45 | -23.57 | 50 |
| aegis_no_join | -1.37 ± 0.99 | 366,258 | -0.67 | -0.35 | -5.44 | 24 |
| hbt_glft_grid | 2.29 ± 2.43 | 287,164 | 1.44 | 3.09 | -0.90 | 125 |
| hbt_queue_mm | -30.20 ± 16.81 | 6,881,348 | -0.79 | -11.08 | -106.66 | 100 |

| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |
|---|---|---|---|
| aegis_no_gate | +4.37 | +4.19 | 100% |
| aegis_no_join | -0.94 | -2.87 | 11% |
| hbt_glft_grid | -4.60 | -2.85 | 11% |
| hbt_queue_mm | +27.89 | +3.55 | 94% |


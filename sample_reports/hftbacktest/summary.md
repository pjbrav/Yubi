# Aegis vs hftbacktest's published examples (hftbacktest 2.4.4 engine)

PnL in USDT per one-hour tape, minutes 10-60, marked to the mid; edge = PnL / value traded.
Fee columns apply a 0.5 bps maker rebate or Binance's 2 bps retail maker fee to the value traded.

## Queue model `power2`, development day (5 Mar 2024), 9 tapes

| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |
|---|---|---|---|---|---|---|
| aegis | 1.78 ± 8.14 | 495,673 | 0.32 | 4.53 | -9.24 | 53 |
| aegis_no_gate | 1.35 ± 10.77 | 1,164,686 | 0.10 | 7.82 | -24.53 | 78 |
| aegis_no_join | 5.36 ± 9.43 | 296,908 | 1.62 | 7.01 | -1.24 | 43 |
| hbt_glft_grid | 3.36 ± 4.26 | 272,663 | 1.11 | 4.88 | -2.70 | 195 |
| hbt_queue_mm | -80.30 ± 70.48 | 5,819,188 | -1.24 | -47.97 | -209.61 | 145 |

| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |
|---|---|---|---|
| aegis_no_gate | +0.43 | +0.27 | 44% |
| aegis_no_join | -3.58 | -2.84 | 11% |
| hbt_glft_grid | -1.58 | -0.74 | 22% |
| hbt_queue_mm | +82.08 | +2.22 | 89% |

## Queue model `power2`, held-out days (12 and 20 Mar 2024), 18 tapes

| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |
|---|---|---|---|---|---|---|
| aegis | -1.13 ± 0.87 | 245,925 | -0.83 | -0.44 | -3.86 | 28 |
| aegis_no_gate | -6.96 ± 3.22 | 1,526,780 | -0.82 | -2.72 | -23.92 | 50 |
| aegis_no_join | -0.79 ± 0.66 | 201,066 | -0.71 | -0.23 | -3.03 | 22 |
| hbt_glft_grid | 2.29 ± 2.43 | 287,164 | 1.43 | 3.09 | -0.90 | 125 |
| hbt_queue_mm | -30.20 ± 16.78 | 6,895,796 | -0.79 | -11.05 | -106.82 | 100 |

| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |
|---|---|---|---|
| aegis_no_gate | +5.83 | +4.26 | 100% |
| aegis_no_join | -0.34 | -1.47 | 22% |
| hbt_glft_grid | -3.42 | -2.38 | 11% |
| hbt_queue_mm | +29.08 | +3.59 | 94% |

## Queue model `riskaverse`, development day (5 Mar 2024), 9 tapes

| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |
|---|---|---|---|---|---|---|
| aegis | 1.83 ± 8.12 | 491,791 | 0.33 | 4.56 | -9.10 | 53 |
| aegis_no_gate | 1.66 ± 11.17 | 1,157,144 | 0.13 | 8.09 | -24.05 | 82 |
| aegis_no_join | 5.33 ± 9.38 | 306,196 | 1.57 | 7.03 | -1.48 | 43 |
| hbt_glft_grid | 3.36 ± 4.26 | 272,663 | 1.11 | 4.88 | -2.70 | 195 |
| hbt_queue_mm | -80.18 ± 70.85 | 5,803,721 | -1.24 | -47.93 | -209.15 | 145 |

| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |
|---|---|---|---|
| aegis_no_gate | +0.17 | +0.09 | 56% |
| aegis_no_join | -3.50 | -2.79 | 11% |
| hbt_glft_grid | -1.53 | -0.72 | 22% |
| hbt_queue_mm | +82.00 | +2.21 | 89% |

## Queue model `riskaverse`, held-out days (12 and 20 Mar 2024), 18 tapes

| Strategy | PnL (mean ± 95% CI) | Value traded | Edge (bps) | With rebate | With retail fee | Max position (lots) |
|---|---|---|---|---|---|---|
| aegis | -1.17 ± 0.92 | 251,833 | -0.83 | -0.47 | -3.97 | 28 |
| aegis_no_gate | -6.68 ± 3.06 | 1,520,571 | -0.79 | -2.45 | -23.57 | 50 |
| aegis_no_join | -0.80 ± 0.66 | 200,810 | -0.71 | -0.24 | -3.03 | 22 |
| hbt_glft_grid | 2.29 ± 2.43 | 287,164 | 1.44 | 3.09 | -0.90 | 125 |
| hbt_queue_mm | -30.20 ± 16.81 | 6,881,348 | -0.79 | -11.08 | -106.66 | 100 |

| Aegis minus | Mean diff (USDT/tape) | t | Aegis better |
|---|---|---|---|
| aegis_no_gate | +5.51 | +4.34 | 100% |
| aegis_no_join | -0.37 | -1.46 | 22% |
| hbt_glft_grid | -3.46 | -2.38 | 11% |
| hbt_queue_mm | +29.03 | +3.58 | 94% |


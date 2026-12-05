# Real-market replay (Binance USD-M perpetuals)

810 replays, 10-minute segments, decisions every 250 ms, order latency 25 ms. Aegis position-limit violations: **0**; strategy errors: **0**.

Baseline limit breaches (cancel/replace that ignores in-flight orders): naive @ 25 ms: 23, touch @ 25 ms: 46, touch @ 100 ms: 54, touch @ 200 ms: 113.

| Tape | Tick | Lot | Trades | Book updates |
|---|---|---|---|---|
| AAVEUSDT 2024-03-05 11:00 UTC, 60 min | 0.01 | 0.1 | 4,732 | 14,851 |
| AAVEUSDT 2024-03-05 16:00 UTC, 60 min | 0.01 | 0.1 | 31,169 | 24,612 |
| AAVEUSDT 2024-03-05 19:00 UTC, 60 min | 0.01 | 0.1 | 41,001 | 23,380 |
| NEARUSDT 2024-03-05 11:00 UTC, 60 min | 0.001 | 8 | 4,796 | 17,453 |
| NEARUSDT 2024-03-05 16:00 UTC, 60 min | 0.001 | 5 | 30,961 | 31,380 |
| NEARUSDT 2024-03-05 19:00 UTC, 60 min | 0.001 | 4 | 44,722 | 29,919 |
| TRXUSDT 2024-03-05 11:00 UTC, 60 min | 0.00001 | 285 | 2,147 | 16,641 |
| TRXUSDT 2024-03-05 16:00 UTC, 60 min | 0.00001 | 174 | 8,114 | 22,138 |
| TRXUSDT 2024-03-05 19:00 UTC, 60 min | 0.00001 | 137 | 22,544 | 22,967 |

## Per strategy (mean ± 95% CI over segments)

| Strategy | PnL (USDT) | Edge (bps) | Spread (bps) | Markout 1s / 5s / 30s (bps) | Adverse (bps) | Net @ 2 bps fee | Sharpe | Max DD | Max inv |
|---|---|---|---|---|---|---|---|---|---|
| aegis | 0.04 ± 1.96 | -0.70 ± 0.39 | 0.74 ± 0.42 | -0.71 / -1.01 / -0.63 | 1.37 ± 0.41 | -2.36 ± 1.91 | -1.32 | 1.94 | 56/100 |
| touch | -19.35 ± 11.29 | -2.07 ± 0.65 | 0.19 ± 0.21 | -1.37 / -1.47 / -1.78 | 1.96 ± 0.67 | -31.97 ± 13.38 | -1.55 | 22.32 | 105/100 |
| naive | -11.39 ± 9.82 | -2.61 ± 1.99 | 1.34 ± 0.32 | -1.23 / -1.08 / -1.70 | 3.04 ± 0.76 | -15.19 ± 11.11 | -0.67 | 15.30 | 105/100 |
| avellaneda | -0.75 ± 0.33 | -0.43 ± 0.67 | 1.47 ± 0.40 | -0.91 / -0.76 / -0.99 | 2.46 ± 0.56 | -2.48 ± 0.84 | -1.12 | 1.34 | 34/100 |
| aegis_no_gate | -0.80 ± 2.41 | -1.01 ± 0.39 | 0.73 ± 0.40 | -1.01 / -1.15 / -1.10 | 1.83 ± 0.35 | -4.98 ± 2.40 | -1.85 | 3.52 | 61/100 |
| aegis_no_toxicity | -2.09 ± 0.93 | -1.11 ± 0.36 | 0.54 ± 0.26 | -0.83 / -1.24 / -1.03 | 1.56 ± 0.45 | -5.51 ± 2.37 | -1.68 | 2.60 | 40/100 |
| aegis_no_join | 0.54 ± 1.80 | -0.54 ± 0.55 | 1.02 ± 0.58 | -0.72 / -0.87 / -0.39 | 1.41 ± 0.50 | -0.94 ± 1.64 | -0.87 | 1.31 | 51/100 |

## Aegis minus each strategy (paired by segment)

| vs | Mean diff (USDT) | t | Aegis wins | n |
|---|---|---|---|---|
| touch | 19.39 ± 12.91 | 3.01 | 94% | 54 |
| naive | 11.44 ± 11.55 | 1.99 | 61% | 54 |
| avellaneda | 0.79 ± 2.01 | 0.79 | 44% | 54 |
| aegis_no_gate | 0.84 ± 0.59 | 2.87 | 85% | 54 |
| aegis_no_toxicity | 2.13 ± 2.09 | 2.05 | 56% | 54 |
| aegis_no_join | -0.50 ± 0.43 | -2.31 | 15% | 54 |

## PnL by symbol (USDT)

| Strategy | AAVEUSDT | NEARUSDT | TRXUSDT |
|---|---|---|---|
| aegis | -0.57 ± 2.18 | 1.50 ± 5.68 | -0.80 ± 1.44 |
| touch | -15.19 ± 10.95 | -37.88 ± 32.15 | -4.97 ± 4.17 |
| naive | -11.52 ± 12.11 | -19.85 ± 28.17 | -2.81 ± 4.38 |
| avellaneda | -1.42 ± 0.54 | -0.61 ± 0.75 | -0.22 ± 0.27 |
| aegis_no_gate | -0.91 ± 2.46 | 0.06 ± 6.94 | -1.55 ± 2.41 |
| aegis_no_toxicity | -3.28 ± 1.53 | -1.88 ± 1.54 | -1.12 ± 1.89 |
| aegis_no_join | 0.48 ± 2.62 | 1.56 ± 5.04 | -0.43 ± 0.84 |

## Latency sensitivity (order latency in ms)

| Strategy | Latency | PnL (USDT) | Edge (bps) | Adverse (bps) |
|---|---|---|---|---|
| aegis | 5 | 0.51 ± 2.55 | -0.56 ± 0.45 | 1.37 ± 0.37 |
| aegis | 25 | 0.04 ± 1.96 | -0.70 ± 0.39 | 1.37 ± 0.41 |
| aegis | 100 | -0.97 ± 1.23 | -0.78 ± 0.32 | 1.38 ± 0.43 |
| aegis | 200 | -1.76 ± 1.06 | -0.90 ± 0.26 | 1.42 ± 0.47 |
| touch | 5 | -18.87 ± 10.71 | -2.00 ± 0.60 | 1.98 ± 0.67 |
| touch | 25 | -19.35 ± 11.29 | -2.07 ± 0.65 | 1.96 ± 0.67 |
| touch | 100 | -17.88 ± 10.66 | -2.49 ± 0.87 | 2.12 ± 0.77 |
| touch | 200 | -16.26 ± 9.33 | -2.84 ± 1.03 | 2.16 ± 0.72 |

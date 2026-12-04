# Real-market replay (Binance USD-M perpetuals)

756 replays, 10-minute segments, decisions every 250 ms, order latency 25 ms. Aegis position-limit violations: **0**; strategy errors: **0**.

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
| aegis | -0.80 ± 2.41 | -1.01 ± 0.39 | 0.73 ± 0.40 | -1.01 / -1.15 / -1.10 | 1.83 ± 0.35 | -4.98 ± 2.40 | -1.85 | 3.52 | 61/100 |
| touch | -19.35 ± 11.29 | -2.07 ± 0.65 | 0.19 ± 0.21 | -1.37 / -1.47 / -1.78 | 1.96 ± 0.67 | -31.97 ± 13.38 | -1.55 | 22.32 | 105/100 |
| naive | -11.39 ± 9.82 | -2.61 ± 1.99 | 1.34 ± 0.32 | -1.23 / -1.08 / -1.70 | 3.04 ± 0.76 | -15.19 ± 11.11 | -0.67 | 15.30 | 105/100 |
| avellaneda | -0.75 ± 0.33 | -0.43 ± 0.67 | 1.47 ± 0.40 | -0.91 / -0.76 / -0.99 | 2.46 ± 0.56 | -2.48 ± 0.84 | -1.12 | 1.34 | 34/100 |
| aegis_no_toxicity | -4.04 ± 1.53 | -1.26 ± 0.23 | 0.47 ± 0.24 | -1.13 / -1.24 / -1.31 | 1.78 ± 0.30 | -10.14 ± 3.38 | -2.47 | 4.82 | 55/100 |
| aegis_no_join | -0.07 ± 2.01 | -0.89 ± 0.54 | 1.06 ± 0.55 | -0.93 / -1.02 / -0.89 | 1.95 ± 0.36 | -2.86 ± 1.89 | -1.41 | 2.59 | 61/100 |

## Aegis minus each strategy (paired by segment)

| vs | Mean diff (USDT) | t | Aegis wins | n |
|---|---|---|---|---|
| touch | 18.55 ± 13.27 | 2.80 | 83% | 54 |
| naive | 10.60 ± 11.93 | 1.78 | 44% | 54 |
| avellaneda | -0.05 ± 2.46 | -0.04 | 17% | 54 |
| aegis_no_toxicity | 3.25 ± 2.67 | 2.43 | 81% | 54 |
| aegis_no_join | -0.73 ± 0.76 | -1.94 | 30% | 54 |

## PnL by symbol (USDT)

| Strategy | AAVEUSDT | NEARUSDT | TRXUSDT |
|---|---|---|---|
| aegis | -0.91 ± 2.46 | 0.06 ± 6.94 | -1.55 ± 2.41 |
| touch | -15.19 ± 10.95 | -37.88 ± 32.15 | -4.97 ± 4.17 |
| naive | -11.52 ± 12.11 | -19.85 ± 28.17 | -2.81 ± 4.38 |
| avellaneda | -1.42 ± 0.54 | -0.61 ± 0.75 | -0.22 ± 0.27 |
| aegis_no_toxicity | -4.13 ± 1.61 | -5.73 ± 2.82 | -2.27 ± 3.48 |
| aegis_no_join | 0.51 ± 3.29 | 0.13 ± 5.44 | -0.84 ± 1.13 |

## Latency sensitivity (order latency in ms)

| Strategy | Latency | PnL (USDT) | Edge (bps) | Adverse (bps) |
|---|---|---|---|---|
| aegis | 5 | -0.57 ± 2.68 | -0.98 ± 0.42 | 1.84 ± 0.34 |
| aegis | 25 | -0.80 ± 2.41 | -1.01 ± 0.39 | 1.83 ± 0.35 |
| aegis | 100 | -1.77 ± 1.63 | -1.11 ± 0.32 | 1.70 ± 0.34 |
| aegis | 200 | -3.44 ± 1.63 | -1.43 ± 0.27 | 1.74 ± 0.40 |
| touch | 5 | -18.87 ± 10.71 | -2.00 ± 0.60 | 1.98 ± 0.67 |
| touch | 25 | -19.35 ± 11.29 | -2.07 ± 0.65 | 1.96 ± 0.67 |
| touch | 100 | -17.88 ± 10.66 | -2.49 ± 0.87 | 2.12 ± 0.77 |
| touch | 200 | -16.26 ± 9.33 | -2.84 ± 1.03 | 2.16 ± 0.72 |

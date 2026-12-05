# Evaluation summary

* runs: **414**, simulated steps: **1,242,000**, wall time: **18.4s** on 16 worker(s)
* invariant violations across all runs: **0**
* PnL in tick-lots, marked to the true fundamental at session end; mean +/- 95% CI across seeds

## Suite `in_sample` (isolated)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| calm | aegis | 11,772 +/- 1,817 | 25.78 | 174 | 1.94 | 0.00 | 37/100 | 1.00 |
| calm | naive | 8,673 +/- 2,965 | 6.05 | 1,202 | 1.75 | 0.00 | 100/100 | 1.00 |
| calm | avellaneda | 7,831 +/- 1,652 | 20.69 | 159 | 1.92 | 0.00 | 54/100 | 1.00 |
| volatile | aegis | 17,097 +/- 5,233 | 9.08 | 791 | 2.42 | 0.17 | 43/100 | 1.00 |
| volatile | naive | 5,653 +/- 9,414 | 0.72 | 7,783 | 0.26 | 0.33 | 100/100 | 0.67 |
| volatile | avellaneda | 4,028 +/- 1,631 | 6.44 | 794 | 0.76 | 0.29 | 54/100 | 1.00 |
| toxic | aegis | 12,271 +/- 1,486 | 10.32 | 542 | 1.95 | 0.11 | 49/100 | 1.00 |
| toxic | naive | 5,460 +/- 7,399 | 1.41 | 4,129 | 0.74 | 0.21 | 100/100 | 0.67 |
| toxic | avellaneda | 6,341 +/- 1,170 | 8.48 | 567 | 1.23 | 0.16 | 77/100 | 1.00 |
| jumpy | aegis | 5,891 +/- 3,445 | 2.21 | 2,048 | 1.11 | 0.06 | 37/100 | 1.00 |
| jumpy | naive | -3,441 +/- 13,702 | -0.26 | 16,552 | -0.28 | 0.16 | 100/100 | 0.50 |
| jumpy | avellaneda | 3,501 +/- 1,842 | 2.32 | 768 | 1.00 | 0.12 | 34/100 | 1.00 |
| trending | aegis | 16,933 +/- 3,369 | 12.77 | 687 | 2.06 | 0.02 | 53/100 | 1.00 |
| trending | naive | -18,386 +/- 9,812 | -2.75 | 20,771 | 1.37 | 0.04 | 100/100 | 0.00 |
| trending | avellaneda | 6,578 +/- 987 | 9.87 | 540 | 1.60 | 0.04 | 65/100 | 1.00 |
| flash_crash | aegis | 22,788 +/- 3,816 | 5.64 | 466 | 2.89 | 0.02 | 53/100 | 1.00 |
| flash_crash | naive | 7,943 +/- 5,967 | 1.84 | 5,366 | 1.26 | 0.08 | 100/100 | 1.00 |
| flash_crash | avellaneda | 9,228 +/- 967 | 8.49 | 404 | 1.74 | 0.09 | 92/100 | 1.00 |
| regime_switch | aegis | 12,705 +/- 1,678 | 12.68 | 437 | 2.08 | 0.03 | 45/100 | 1.00 |
| regime_switch | naive | 7,728 +/- 4,437 | 1.83 | 3,179 | 1.09 | 0.09 | 100/100 | 1.00 |
| regime_switch | avellaneda | 6,168 +/- 948 | 10.02 | 421 | 1.44 | 0.06 | 79/100 | 1.00 |

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| avellaneda | calm | 3,941 +/- 790 | 12.81 | 1.00 | 6 |
| avellaneda | volatile | 13,070 +/- 4,035 | 8.32 | 1.00 | 6 |
| avellaneda | toxic | 5,930 +/- 1,689 | 9.02 | 1.00 | 6 |
| avellaneda | jumpy | 2,390 +/- 4,816 | 1.27 | 0.67 | 6 |
| avellaneda | trending | 10,356 +/- 3,881 | 6.85 | 1.00 | 6 |
| avellaneda | flash_crash | 13,560 +/- 3,253 | 10.70 | 1.00 | 6 |
| avellaneda | regime_switch | 6,537 +/- 1,652 | 10.16 | 1.00 | 6 |
| avellaneda | **pooled** | 7,969 +/- 1,557 | 10.34 | 0.95 | 42 |
| naive | calm | 3,099 +/- 2,406 | 3.31 | 1.00 | 6 |
| naive | volatile | 11,445 +/- 11,068 | 2.66 | 0.83 | 6 |
| naive | toxic | 6,811 +/- 8,430 | 2.07 | 0.83 | 6 |
| naive | jumpy | 9,332 +/- 16,759 | 1.43 | 0.67 | 6 |
| naive | trending | 35,319 +/- 13,013 | 6.97 | 1.00 | 6 |
| naive | flash_crash | 14,844 +/- 5,901 | 6.46 | 1.00 | 6 |
| naive | regime_switch | 4,977 +/- 5,900 | 2.17 | 0.67 | 6 |
| naive | **pooled** | 12,261 +/- 4,231 | 5.85 | 0.86 | 42 |

## Suite `out_of_sample` (isolated)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| random | aegis | 30,418 +/- 6,787 | 10.53 | 1,958 | 2.90 | 0.07 | 98/100 | 0.95 |
| random | naive | 12,035 +/- 6,187 | 2.52 | 10,528 | 0.86 | 0.14 | 100/100 | 0.78 |
| random | avellaneda | 13,032 +/- 4,227 | 9.90 | 764 | 1.31 | 0.14 | 65/100 | 0.90 |
| random | glft_grid | 20,685 +/- 26,260 | 1.07 | 12,196 | 2.70 | 0.21 | 162/200 | 0.65 |

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| avellaneda | random | 17,386 +/- 4,282 | 8.21 | 0.95 | 40 |
| avellaneda | **pooled** | 17,386 +/- 4,282 | 8.21 | 0.95 | 40 |
| glft_grid | random | 9,732 +/- 25,203 | 0.78 | 0.82 | 40 |
| glft_grid | **pooled** | 9,732 +/- 25,203 | 0.78 | 0.82 | 40 |
| naive | random | 18,383 +/- 6,465 | 5.75 | 0.93 | 40 |
| naive | **pooled** | 18,383 +/- 6,465 | 5.75 | 0.93 | 40 |

## Suite `ablation` (isolated)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| toxic | aegis | 11,274 +/- 1,257 | 9.38 | 561 | 1.91 | 0.08 | 53/100 | 1.00 |
| toxic | aegis_no_toxicity | 11,676 +/- 1,275 | 10.56 | 776 | 1.68 | 0.10 | 62/100 | 1.00 |
| toxic | aegis_no_alpha | 11,484 +/- 802 | 9.48 | 677 | 1.82 | 0.09 | 59/100 | 1.00 |
| toxic | aegis_no_join | 3,185 +/- 1,759 | 3.83 | 514 | 1.84 | 0.10 | 35/100 | 1.00 |
| jumpy | aegis | 458 +/- 5,180 | 0.80 | 3,577 | 0.84 | 0.07 | 36/100 | 0.50 |
| jumpy | aegis_no_toxicity | 2,083 +/- 5,315 | 1.52 | 2,843 | 0.49 | 0.10 | 28/100 | 0.67 |
| jumpy | aegis_no_alpha | -814 +/- 4,070 | 0.20 | 3,510 | 0.31 | 0.09 | 58/100 | 0.17 |
| jumpy | aegis_no_join | -5,272 +/- 2,673 | -2.11 | 5,697 | -2.86 | 0.20 | 28/100 | 0.00 |
| trending | aegis | 17,318 +/- 1,455 | 10.18 | 755 | 2.13 | 0.02 | 51/100 | 1.00 |
| trending | aegis_no_toxicity | 15,841 +/- 1,514 | 14.37 | 589 | 1.93 | 0.03 | 41/100 | 1.00 |
| trending | aegis_no_alpha | 16,826 +/- 1,615 | 12.01 | 673 | 2.09 | 0.03 | 47/100 | 1.00 |
| trending | aegis_no_join | 5,477 +/- 1,135 | 5.05 | 693 | 1.90 | 0.04 | 36/100 | 1.00 |
| random | aegis | 33,102 +/- 19,241 | 10.72 | 2,160 | 3.82 | 0.11 | 58/100 | 1.00 |
| random | aegis_no_toxicity | 27,854 +/- 22,760 | 8.99 | 3,745 | 2.66 | 0.14 | 67/100 | 0.83 |
| random | aegis_no_alpha | 32,401 +/- 21,082 | 10.01 | 2,595 | 3.72 | 0.11 | 69/100 | 1.00 |
| random | aegis_no_join | 17,683 +/- 15,115 | 5.57 | 1,410 | 4.34 | 0.12 | 49/100 | 0.83 |

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| aegis_no_alpha | toxic | -210 +/- 572 | -0.94 | 0.33 | 6 |
| aegis_no_alpha | jumpy | 1,272 +/- 2,443 | 1.34 | 0.50 | 6 |
| aegis_no_alpha | trending | 492 +/- 932 | 1.36 | 0.67 | 6 |
| aegis_no_alpha | random | 701 +/- 3,560 | 0.51 | 0.50 | 6 |
| aegis_no_alpha | **pooled** | 564 +/- 867 | 1.35 | 0.50 | 24 |
| aegis_no_join | toxic | 8,090 +/- 878 | 23.67 | 1.00 | 6 |
| aegis_no_join | jumpy | 5,730 +/- 2,954 | 4.98 | 1.00 | 6 |
| aegis_no_join | trending | 11,841 +/- 1,266 | 24.01 | 1.00 | 6 |
| aegis_no_join | random | 15,419 +/- 7,468 | 5.30 | 1.00 | 6 |
| aegis_no_join | **pooled** | 10,270 +/- 2,211 | 9.61 | 1.00 | 24 |
| aegis_no_toxicity | toxic | -402 +/- 1,180 | -0.87 | 0.17 | 6 |
| aegis_no_toxicity | jumpy | -1,625 +/- 847 | -4.93 | 0.00 | 6 |
| aegis_no_toxicity | trending | 1,477 +/- 1,103 | 3.44 | 0.83 | 6 |
| aegis_no_toxicity | random | 5,248 +/- 8,487 | 1.59 | 0.67 | 6 |
| aegis_no_toxicity | **pooled** | 1,175 +/- 1,978 | 1.23 | 0.42 | 24 |

## Suite `head_to_head` (head_to_head)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| calm | aegis | 6,664 +/- 1,814 | 14.23 | 159 | 1.50 | 0.00 | 50/100 | 1.00 |
| calm | naive | 422 +/- 2,451 | 1.76 | 1,317 | 1.44 | 0.01 | 94/100 | 0.75 |
| calm | avellaneda | 192 +/- 615 | 1.66 | 285 | 1.32 | 0.03 | 28/100 | 0.75 |
| calm | glft_grid | 6,582 +/- 5,179 | 5.24 | 1,200 | 1.27 | 0.01 | 106/200 | 1.00 |
| volatile | aegis | -542 +/- 5,744 | -0.26 | 3,266 | -0.07 | 0.38 | 43/100 | 0.25 |
| volatile | naive | -10,442 +/- 8,862 | -0.90 | 15,642 | -1.02 | 0.47 | 100/100 | 0.00 |
| volatile | avellaneda | -4,812 +/- 1,370 | -5.24 | 4,829 | -1.43 | 0.53 | 74/100 | 0.00 |
| volatile | glft_grid | -5,122 +/- 8,006 | -1.19 | 7,737 | -3.72 | 0.58 | 106/200 | 0.00 |
| toxic | aegis | 4,553 +/- 1,936 | 2.40 | 1,736 | 1.23 | 0.17 | 69/100 | 1.00 |
| toxic | naive | -5,146 +/- 8,191 | -0.61 | 9,029 | -0.82 | 0.34 | 100/100 | 0.00 |
| toxic | avellaneda | -1,459 +/- 1,080 | -1.45 | 1,688 | -0.61 | 0.37 | 100/100 | 0.00 |
| toxic | glft_grid | -3,077 +/- 2,920 | -1.01 | 5,417 | -7.93 | 0.47 | 107/200 | 0.00 |
| jumpy | aegis | 1,084 +/- 4,259 | 0.50 | 3,287 | 0.46 | 0.09 | 58/100 | 0.50 |
| jumpy | naive | -9,553 +/- 24,033 | -0.44 | 18,296 | -1.69 | 0.21 | 100/100 | 0.25 |
| jumpy | avellaneda | -2,943 +/- 340 | -2.98 | 2,999 | -2.77 | 0.26 | 40/100 | 0.00 |
| jumpy | glft_grid | -8,168 +/- 15,294 | -0.74 | 14,339 | -23.24 | 0.78 | 103/200 | 0.25 |
| trending | aegis | 15,283 +/- 11,589 | 5.76 | 1,054 | 1.31 | 0.05 | 70/100 | 1.00 |
| trending | naive | -28,949 +/- 28,418 | -3.50 | 31,896 | 0.57 | 0.08 | 100/100 | 0.00 |
| trending | avellaneda | -340 +/- 1,918 | 0.02 | 1,185 | 0.41 | 0.09 | 62/100 | 0.25 |
| trending | glft_grid | -27,204 +/- 23,213 | -3.30 | 28,856 | -0.84 | 0.15 | 118/200 | 0.00 |
| flash_crash | aegis | 3,479 +/- 434 | 1.67 | 2,196 | 1.03 | 0.10 | 62/100 | 1.00 |
| flash_crash | naive | -351 +/- 12,441 | 0.43 | 8,096 | 0.28 | 0.16 | 100/100 | 0.75 |
| flash_crash | avellaneda | 1,164 +/- 5,494 | -0.06 | 1,195 | 1.34 | 0.18 | 91/100 | 0.25 |
| flash_crash | glft_grid | -4,158 +/- 12,916 | -0.42 | 9,100 | -5.35 | 0.23 | 119/200 | 0.25 |
| regime_switch | aegis | 4,611 +/- 638 | 2.98 | 1,302 | 1.26 | 0.10 | 49/100 | 1.00 |
| regime_switch | naive | -3,723 +/- 4,678 | -0.48 | 7,924 | -0.36 | 0.21 | 100/100 | 0.00 |
| regime_switch | avellaneda | -590 +/- 978 | -0.67 | 882 | -0.49 | 0.21 | 62/100 | 0.00 |
| regime_switch | glft_grid | -3,661 +/- 7,251 | -0.74 | 7,156 | -3.98 | 0.29 | 114/200 | 0.25 |
| random | aegis | 8,382 +/- 14,465 | 1.71 | 4,125 | 0.90 | 0.20 | 52/100 | 0.75 |
| random | naive | 2,767 +/- 37,369 | 0.34 | 20,629 | 0.57 | 0.21 | 100/100 | 0.50 |
| random | avellaneda | 1,333 +/- 6,834 | 0.55 | 1,639 | 0.39 | 0.27 | 44/100 | 0.75 |
| random | glft_grid | -9,045 +/- 22,969 | -0.69 | 16,289 | -8.86 | 0.38 | 154/200 | 0.25 |


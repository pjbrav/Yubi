# Evaluation summary

* runs: **342**, simulated steps: **1,026,000**, wall time: **29.7s** on 4 worker(s)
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
| random | aegis | 33,684 +/- 8,029 | 11.70 | 1,679 | 3.01 | 0.07 | 98/100 | 0.97 |
| random | naive | 14,797 +/- 6,632 | 3.04 | 8,986 | 1.02 | 0.13 | 100/100 | 0.80 |
| random | avellaneda | 15,566 +/- 5,200 | 11.56 | 661 | 1.59 | 0.13 | 65/100 | 0.97 |
| random | glft_grid | 28,497 +/- 34,885 | 1.36 | 11,413 | 5.52 | 0.18 | 132/200 | 0.70 |

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| avellaneda | random | 18,118 +/- 5,022 | 7.38 | 0.97 | 30 |
| avellaneda | **pooled** | 18,118 +/- 5,022 | 7.38 | 0.97 | 30 |
| glft_grid | random | 5,187 +/- 33,443 | 0.32 | 0.80 | 30 |
| glft_grid | **pooled** | 5,187 +/- 33,443 | 0.32 | 0.80 | 30 |
| naive | random | 18,886 +/- 5,940 | 6.50 | 0.93 | 30 |
| naive | **pooled** | 18,886 +/- 5,940 | 6.50 | 0.93 | 30 |

## Suite `ablation` (isolated)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| toxic | aegis | 11,814 +/- 1,597 | 10.25 | 545 | 1.92 | 0.10 | 53/100 | 1.00 |
| toxic | aegis_no_toxicity | 11,879 +/- 2,217 | 11.46 | 696 | 1.70 | 0.11 | 62/100 | 1.00 |
| toxic | aegis_no_alpha | 11,878 +/- 592 | 10.26 | 642 | 1.83 | 0.11 | 59/100 | 1.00 |
| toxic | aegis_no_join | 3,838 +/- 2,725 | 4.48 | 495 | 2.08 | 0.11 | 35/100 | 1.00 |
| jumpy | aegis | 1,810 +/- 7,578 | 1.57 | 3,043 | 1.01 | 0.07 | 36/100 | 0.50 |
| jumpy | aegis_no_toxicity | 3,903 +/- 7,226 | 2.48 | 2,238 | 0.63 | 0.10 | 28/100 | 0.75 |
| jumpy | aegis_no_alpha | 417 +/- 6,443 | 0.87 | 2,942 | 0.59 | 0.09 | 32/100 | 0.25 |
| jumpy | aegis_no_join | -4,712 +/- 4,581 | -1.86 | 5,097 | -2.26 | 0.19 | 28/100 | 0.00 |
| trending | aegis | 17,660 +/- 1,831 | 10.68 | 781 | 2.18 | 0.02 | 46/100 | 1.00 |
| trending | aegis_no_toxicity | 16,601 +/- 595 | 15.52 | 480 | 1.99 | 0.03 | 41/100 | 1.00 |
| trending | aegis_no_alpha | 16,981 +/- 1,650 | 12.59 | 744 | 2.14 | 0.02 | 38/100 | 1.00 |
| trending | aegis_no_join | 5,430 +/- 2,200 | 5.13 | 747 | 2.12 | 0.04 | 34/100 | 1.00 |
| random | aegis | 33,663 +/- 22,195 | 14.48 | 1,650 | 3.81 | 0.08 | 49/100 | 1.00 |
| random | aegis_no_toxicity | 33,405 +/- 22,783 | 12.64 | 1,715 | 3.09 | 0.10 | 58/100 | 1.00 |
| random | aegis_no_alpha | 34,741 +/- 22,161 | 13.69 | 1,501 | 3.81 | 0.08 | 56/100 | 1.00 |
| random | aegis_no_join | 17,814 +/- 17,120 | 7.49 | 1,121 | 4.74 | 0.08 | 43/100 | 1.00 |

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| aegis_no_alpha | toxic | -65 +/- 1,013 | -0.20 | 0.50 | 4 |
| aegis_no_alpha | jumpy | 1,393 +/- 3,939 | 1.12 | 0.50 | 4 |
| aegis_no_alpha | trending | 679 +/- 1,535 | 1.40 | 0.75 | 4 |
| aegis_no_alpha | random | -1,078 +/- 1,811 | -1.88 | 0.25 | 4 |
| aegis_no_alpha | **pooled** | 233 +/- 871 | 0.57 | 0.50 | 16 |
| aegis_no_join | toxic | 7,976 +/- 1,427 | 17.65 | 1.00 | 4 |
| aegis_no_join | jumpy | 6,523 +/- 3,917 | 5.26 | 1.00 | 4 |
| aegis_no_join | trending | 12,229 +/- 810 | 47.69 | 1.00 | 4 |
| aegis_no_join | random | 15,848 +/- 13,075 | 3.83 | 1.00 | 4 |
| aegis_no_join | **pooled** | 10,644 +/- 2,893 | 7.84 | 1.00 | 16 |
| aegis_no_toxicity | toxic | -66 +/- 2,028 | -0.10 | 0.25 | 4 |
| aegis_no_toxicity | jumpy | -2,093 +/- 579 | -11.43 | 0.00 | 4 |
| aegis_no_toxicity | trending | 1,058 +/- 1,667 | 2.01 | 0.75 | 4 |
| aegis_no_toxicity | random | 258 +/- 3,343 | 0.24 | 0.50 | 4 |
| aegis_no_toxicity | **pooled** | -211 +/- 910 | -0.49 | 0.38 | 16 |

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


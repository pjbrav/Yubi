# Evaluation summary

* runs: **342**, simulated steps: **1,026,000**, wall time: **17.1s** on 16 worker(s)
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
| calm | aegis | 6,642 +/- 2,151 | 17.15 | 109 | 1.53 | 0.00 | 49/100 | 1.00 |
| calm | naive | 1,352 +/- 726 | 1.81 | 965 | 1.41 | 0.01 | 100/100 | 1.00 |
| calm | avellaneda | 343 +/- 593 | 2.09 | 174 | 1.30 | 0.03 | 24/100 | 1.00 |
| calm | glft_grid | 7,075 +/- 5,023 | 4.78 | 1,273 | 1.29 | 0.01 | 107/200 | 1.00 |
| volatile | aegis | 213 +/- 4,688 | -0.01 | 3,190 | -0.00 | 0.38 | 41/100 | 0.50 |
| volatile | naive | -10,702 +/- 9,294 | -0.97 | 16,445 | -1.01 | 0.47 | 100/100 | 0.00 |
| volatile | avellaneda | -4,981 +/- 1,490 | -5.37 | 5,018 | -1.53 | 0.55 | 77/100 | 0.00 |
| volatile | glft_grid | -7,261 +/- 9,479 | -1.36 | 8,814 | -3.47 | 0.57 | 105/200 | 0.25 |
| toxic | aegis | 4,541 +/- 1,926 | 2.23 | 1,755 | 1.25 | 0.17 | 58/100 | 1.00 |
| toxic | naive | -3,530 +/- 8,414 | -0.34 | 8,255 | -0.85 | 0.35 | 100/100 | 0.25 |
| toxic | avellaneda | -1,387 +/- 981 | -1.33 | 1,640 | -0.63 | 0.37 | 100/100 | 0.00 |
| toxic | glft_grid | -2,801 +/- 2,332 | -0.90 | 5,325 | -7.80 | 0.49 | 107/200 | 0.00 |
| jumpy | aegis | 1,579 +/- 4,240 | 0.52 | 2,915 | 0.48 | 0.08 | 57/100 | 0.75 |
| jumpy | naive | -11,531 +/- 23,798 | -0.67 | 19,516 | -1.70 | 0.20 | 100/100 | 0.25 |
| jumpy | avellaneda | -2,950 +/- 282 | -2.76 | 3,065 | -2.85 | 0.26 | 43/100 | 0.00 |
| jumpy | glft_grid | -8,437 +/- 17,553 | -0.74 | 14,325 | -24.47 | 0.82 | 102/200 | 0.25 |
| trending | aegis | 14,984 +/- 10,265 | 5.62 | 1,173 | 1.31 | 0.06 | 77/100 | 1.00 |
| trending | naive | -29,489 +/- 25,363 | -3.65 | 32,180 | 0.53 | 0.09 | 100/100 | 0.00 |
| trending | avellaneda | -32 +/- 2,042 | 0.09 | 1,135 | 0.41 | 0.10 | 55/100 | 0.50 |
| trending | glft_grid | -27,258 +/- 21,899 | -3.42 | 28,904 | -0.79 | 0.15 | 119/200 | 0.00 |
| flash_crash | aegis | 4,490 +/- 1,192 | 2.51 | 1,573 | 1.09 | 0.10 | 54/100 | 1.00 |
| flash_crash | naive | 1,388 +/- 14,572 | 0.55 | 7,636 | 0.34 | 0.16 | 100/100 | 0.75 |
| flash_crash | avellaneda | 480 +/- 3,081 | 0.08 | 1,605 | 1.04 | 0.19 | 100/100 | 0.50 |
| flash_crash | glft_grid | -4,250 +/- 9,806 | -0.49 | 10,171 | -5.69 | 0.23 | 130/200 | 0.25 |
| regime_switch | aegis | 4,606 +/- 1,104 | 3.08 | 1,183 | 1.31 | 0.10 | 49/100 | 1.00 |
| regime_switch | naive | -4,020 +/- 3,129 | -0.52 | 7,921 | -0.21 | 0.19 | 100/100 | 0.00 |
| regime_switch | avellaneda | -542 +/- 685 | -0.70 | 853 | -0.43 | 0.21 | 62/100 | 0.00 |
| regime_switch | glft_grid | -2,136 +/- 10,399 | -0.65 | 7,009 | -3.81 | 0.28 | 119/200 | 0.25 |
| random | aegis | 6,573 +/- 16,879 | 1.22 | 5,699 | 0.89 | 0.20 | 52/100 | 0.75 |
| random | naive | -1,825 +/- 41,583 | 0.34 | 23,132 | 0.57 | 0.21 | 100/100 | 0.50 |
| random | avellaneda | 1,240 +/- 7,207 | 0.43 | 1,719 | 0.30 | 0.27 | 44/100 | 0.50 |
| random | glft_grid | -7,114 +/- 22,428 | -0.41 | 14,077 | -5.64 | 0.38 | 151/200 | 0.25 |


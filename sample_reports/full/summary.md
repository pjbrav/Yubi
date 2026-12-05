# Evaluation summary

* runs: **672**, simulated steps: **2,016,000**, wall time: **34.1s** on 16 worker(s)
* invariant violations across all runs: **0**
* PnL in tick-lots, marked to the true fundamental at session end; mean +/- 95% CI across seeds

## Suite `in_sample` (isolated)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| calm | aegis | 13,144 +/- 2,452 | 27.13 | 152 | 1.93 | 0.00 | 39/100 | 1.00 |
| calm | naive | 10,164 +/- 3,113 | 7.32 | 1,033 | 1.79 | 0.00 | 100/100 | 1.00 |
| calm | avellaneda | 8,818 +/- 1,892 | 22.73 | 136 | 1.96 | 0.00 | 60/100 | 1.00 |
| calm | glft_grid | 9,011 +/- 2,946 | 5.26 | 1,379 | 2.21 | 0.01 | 121/200 | 1.00 |
| volatile | aegis | 19,439 +/- 5,189 | 10.38 | 760 | 2.77 | 0.15 | 44/100 | 1.00 |
| volatile | naive | 7,619 +/- 7,162 | 1.12 | 7,004 | 0.41 | 0.32 | 100/100 | 0.75 |
| volatile | avellaneda | 4,666 +/- 1,496 | 7.45 | 716 | 0.83 | 0.28 | 54/100 | 1.00 |
| volatile | glft_grid | 189 +/- 8,968 | 0.16 | 9,344 | 0.07 | 0.32 | 112/200 | 0.50 |
| toxic | aegis | 12,031 +/- 1,151 | 10.83 | 504 | 1.97 | 0.11 | 49/100 | 1.00 |
| toxic | naive | 5,921 +/- 5,177 | 1.53 | 3,953 | 0.79 | 0.21 | 100/100 | 0.75 |
| toxic | avellaneda | 6,428 +/- 1,001 | 9.88 | 672 | 1.28 | 0.16 | 100/100 | 1.00 |
| toxic | glft_grid | 2,640 +/- 4,834 | 1.03 | 5,054 | 0.22 | 0.23 | 112/200 | 0.50 |
| jumpy | aegis | 5,667 +/- 2,347 | 2.24 | 1,805 | 1.07 | 0.07 | 37/100 | 1.00 |
| jumpy | naive | -1,681 +/- 11,106 | 0.06 | 16,176 | -0.34 | 0.16 | 100/100 | 0.50 |
| jumpy | avellaneda | 3,078 +/- 1,463 | 2.30 | 781 | 0.87 | 0.13 | 34/100 | 1.00 |
| jumpy | glft_grid | -11,058 +/- 7,599 | -0.91 | 18,827 | -14.60 | 0.51 | 126/200 | 0.12 |
| trending | aegis | 17,061 +/- 2,394 | 12.71 | 648 | 2.09 | 0.02 | 53/100 | 1.00 |
| trending | naive | -15,724 +/- 8,212 | -2.42 | 18,637 | 1.37 | 0.04 | 100/100 | 0.00 |
| trending | avellaneda | 6,971 +/- 903 | 10.16 | 578 | 1.62 | 0.04 | 65/100 | 1.00 |
| trending | glft_grid | -16,045 +/- 9,657 | -2.52 | 18,991 | 1.39 | 0.07 | 115/200 | 0.12 |
| flash_crash | aegis | 22,534 +/- 2,616 | 5.85 | 444 | 2.85 | 0.02 | 53/100 | 1.00 |
| flash_crash | naive | 8,393 +/- 4,451 | 1.80 | 6,071 | 1.23 | 0.08 | 100/100 | 1.00 |
| flash_crash | avellaneda | 9,461 +/- 747 | 8.67 | 437 | 1.79 | 0.09 | 92/100 | 1.00 |
| flash_crash | glft_grid | 1,649 +/- 5,723 | 0.54 | 9,932 | 0.38 | 0.10 | 140/200 | 0.50 |
| regime_switch | aegis | 12,689 +/- 1,182 | 13.60 | 399 | 2.08 | 0.03 | 45/100 | 1.00 |
| regime_switch | naive | 8,122 +/- 3,054 | 2.25 | 2,784 | 1.14 | 0.08 | 100/100 | 1.00 |
| regime_switch | avellaneda | 6,248 +/- 733 | 10.98 | 429 | 1.49 | 0.06 | 79/100 | 1.00 |
| regime_switch | glft_grid | 2,571 +/- 4,865 | 1.31 | 4,877 | 0.97 | 0.11 | 110/200 | 0.75 |

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| avellaneda | calm | 4,326 +/- 800 | 12.78 | 1.00 | 8 |
| avellaneda | volatile | 14,774 +/- 3,899 | 8.96 | 1.00 | 8 |
| avellaneda | toxic | 5,603 +/- 1,257 | 10.53 | 1.00 | 8 |
| avellaneda | jumpy | 2,589 +/- 3,280 | 1.87 | 0.75 | 8 |
| avellaneda | trending | 10,089 +/- 2,740 | 8.70 | 1.00 | 8 |
| avellaneda | flash_crash | 13,073 +/- 2,343 | 13.19 | 1.00 | 8 |
| avellaneda | regime_switch | 6,441 +/- 1,313 | 11.59 | 1.00 | 8 |
| avellaneda | **pooled** | 8,128 +/- 1,372 | 11.87 | 0.96 | 56 |
| glft_grid | calm | 4,134 +/- 1,593 | 6.13 | 1.00 | 8 |
| glft_grid | volatile | 19,250 +/- 9,976 | 4.56 | 0.88 | 8 |
| glft_grid | toxic | 9,391 +/- 5,039 | 4.41 | 1.00 | 8 |
| glft_grid | jumpy | 16,725 +/- 9,342 | 4.23 | 0.88 | 8 |
| glft_grid | trending | 33,106 +/- 11,566 | 6.77 | 1.00 | 8 |
| glft_grid | flash_crash | 20,885 +/- 5,344 | 9.24 | 1.00 | 8 |
| glft_grid | regime_switch | 10,118 +/- 5,240 | 4.56 | 1.00 | 8 |
| glft_grid | **pooled** | 16,230 +/- 3,314 | 9.81 | 0.96 | 56 |
| naive | calm | 2,980 +/- 1,727 | 4.08 | 1.00 | 8 |
| naive | volatile | 11,820 +/- 7,890 | 3.54 | 0.88 | 8 |
| naive | toxic | 6,110 +/- 5,834 | 2.48 | 0.88 | 8 |
| naive | jumpy | 7,348 +/- 12,925 | 1.34 | 0.62 | 8 |
| naive | trending | 32,784 +/- 10,168 | 7.62 | 1.00 | 8 |
| naive | flash_crash | 14,141 +/- 4,608 | 7.25 | 1.00 | 8 |
| naive | regime_switch | 4,567 +/- 4,052 | 2.66 | 0.75 | 8 |
| naive | **pooled** | 11,393 +/- 3,444 | 6.63 | 0.88 | 56 |

## Suite `out_of_sample` (isolated)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| random | aegis | 28,346 +/- 4,938 | 9.88 | 1,849 | 2.88 | 0.07 | 98/100 | 0.97 |
| random | naive | 10,823 +/- 4,698 | 2.15 | 10,714 | 0.83 | 0.15 | 100/100 | 0.75 |
| random | avellaneda | 11,695 +/- 3,074 | 9.34 | 757 | 1.30 | 0.15 | 77/100 | 0.88 |
| random | glft_grid | 24,139 +/- 26,247 | 1.09 | 12,583 | 2.02 | 0.24 | 162/200 | 0.65 |

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| avellaneda | random | 16,651 +/- 3,167 | 10.52 | 0.97 | 60 |
| avellaneda | **pooled** | 16,651 +/- 3,167 | 10.52 | 0.97 | 60 |
| glft_grid | random | 4,207 +/- 25,525 | 0.33 | 0.80 | 60 |
| glft_grid | **pooled** | 4,207 +/- 25,525 | 0.33 | 0.80 | 60 |
| naive | random | 17,523 +/- 4,719 | 7.43 | 0.93 | 60 |
| naive | **pooled** | 17,523 +/- 4,719 | 7.43 | 0.93 | 60 |

## Suite `ablation` (isolated)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| toxic | aegis | 12,024 +/- 974 | 11.93 | 436 | 1.93 | 0.08 | 53/100 | 1.00 |
| toxic | aegis_no_toxicity | 12,323 +/- 904 | 13.35 | 589 | 1.73 | 0.09 | 62/100 | 1.00 |
| toxic | aegis_no_alpha | 12,303 +/- 890 | 12.19 | 512 | 1.83 | 0.09 | 59/100 | 1.00 |
| toxic | aegis_no_join | 3,694 +/- 1,060 | 5.38 | 445 | 1.91 | 0.09 | 38/100 | 1.00 |
| jumpy | aegis | 2,686 +/- 3,451 | 1.50 | 2,958 | 0.94 | 0.07 | 47/100 | 0.70 |
| jumpy | aegis_no_toxicity | 3,489 +/- 3,074 | 1.97 | 2,464 | 0.61 | 0.09 | 31/100 | 0.80 |
| jumpy | aegis_no_alpha | 966 +/- 2,659 | 0.62 | 3,238 | 0.47 | 0.08 | 58/100 | 0.50 |
| jumpy | aegis_no_join | -3,610 +/- 2,194 | -1.48 | 4,498 | -2.46 | 0.18 | 28/100 | 0.10 |
| trending | aegis | 17,608 +/- 1,491 | 11.05 | 667 | 2.11 | 0.02 | 53/100 | 1.00 |
| trending | aegis_no_toxicity | 15,954 +/- 829 | 16.67 | 487 | 1.92 | 0.03 | 41/100 | 1.00 |
| trending | aegis_no_alpha | 17,294 +/- 1,477 | 13.35 | 595 | 2.08 | 0.02 | 47/100 | 1.00 |
| trending | aegis_no_join | 5,659 +/- 955 | 5.73 | 574 | 2.00 | 0.04 | 36/100 | 1.00 |
| random | aegis | 40,576 +/- 16,694 | 9.62 | 1,829 | 3.88 | 0.08 | 78/100 | 1.00 |
| random | aegis_no_toxicity | 36,024 +/- 17,797 | 8.79 | 2,727 | 2.92 | 0.11 | 72/100 | 0.90 |
| random | aegis_no_alpha | 40,025 +/- 17,412 | 9.09 | 2,067 | 3.82 | 0.08 | 85/100 | 1.00 |
| random | aegis_no_join | 23,824 +/- 14,252 | 5.49 | 1,444 | 4.96 | 0.09 | 49/100 | 0.90 |

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| aegis_no_alpha | toxic | -279 +/- 387 | -1.63 | 0.30 | 10 |
| aegis_no_alpha | jumpy | 1,720 +/- 1,445 | 2.69 | 0.70 | 10 |
| aegis_no_alpha | trending | 314 +/- 569 | 1.25 | 0.60 | 10 |
| aegis_no_alpha | random | 551 +/- 1,861 | 0.67 | 0.40 | 10 |
| aegis_no_alpha | **pooled** | 576 +/- 577 | 2.02 | 0.50 | 40 |
| aegis_no_join | toxic | 8,330 +/- 555 | 33.93 | 1.00 | 10 |
| aegis_no_join | jumpy | 6,296 +/- 1,629 | 8.74 | 1.00 | 10 |
| aegis_no_join | trending | 11,949 +/- 915 | 29.53 | 1.00 | 10 |
| aegis_no_join | random | 16,752 +/- 4,610 | 8.22 | 1.00 | 10 |
| aegis_no_join | **pooled** | 10,832 +/- 1,677 | 13.07 | 1.00 | 40 |
| aegis_no_toxicity | toxic | -300 +/- 621 | -1.09 | 0.20 | 10 |
| aegis_no_toxicity | jumpy | -803 +/- 1,549 | -1.17 | 0.10 | 10 |
| aegis_no_toxicity | trending | 1,654 +/- 1,217 | 3.07 | 0.90 | 10 |
| aegis_no_toxicity | random | 4,551 +/- 4,699 | 2.19 | 0.70 | 10 |
| aegis_no_toxicity | **pooled** | 1,276 +/- 1,296 | 1.99 | 0.47 | 40 |

## Suite `head_to_head` (head_to_head)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| calm | aegis | 6,645 +/- 994 | 13.20 | 189 | 1.50 | 0.00 | 50/100 | 1.00 |
| calm | naive | -488 +/- 3,856 | 1.23 | 2,415 | 1.29 | 0.02 | 100/100 | 0.67 |
| calm | avellaneda | 214 +/- 472 | 1.95 | 362 | 1.08 | 0.04 | 30/100 | 0.67 |
| calm | glft_grid | 5,476 +/- 4,620 | 4.62 | 1,845 | 1.19 | 0.02 | 137/200 | 0.83 |
| volatile | aegis | -1,331 +/- 3,534 | -0.65 | 3,726 | -0.10 | 0.39 | 43/100 | 0.17 |
| volatile | naive | -8,792 +/- 7,227 | -0.78 | 14,620 | -0.99 | 0.46 | 100/100 | 0.17 |
| volatile | avellaneda | -4,983 +/- 795 | -4.98 | 4,990 | -1.51 | 0.55 | 74/100 | 0.00 |
| volatile | glft_grid | -5,894 +/- 5,269 | -1.14 | 8,248 | -3.53 | 0.59 | 112/200 | 0.00 |
| toxic | aegis | 4,657 +/- 1,117 | 2.52 | 1,610 | 1.18 | 0.18 | 69/100 | 1.00 |
| toxic | naive | -4,026 +/- 5,380 | -0.41 | 8,259 | -0.83 | 0.37 | 100/100 | 0.17 |
| toxic | avellaneda | -1,335 +/- 630 | -1.71 | 1,609 | -0.73 | 0.41 | 100/100 | 0.00 |
| toxic | glft_grid | -2,936 +/- 2,063 | -0.87 | 5,628 | -5.62 | 0.43 | 110/200 | 0.00 |
| jumpy | aegis | 1,960 +/- 3,300 | 0.72 | 2,888 | 0.39 | 0.09 | 58/100 | 0.67 |
| jumpy | naive | -9,469 +/- 14,945 | -0.60 | 18,750 | -1.60 | 0.21 | 100/100 | 0.33 |
| jumpy | avellaneda | -3,298 +/- 1,279 | -2.76 | 3,421 | -2.62 | 0.27 | 40/100 | 0.00 |
| jumpy | glft_grid | -9,788 +/- 8,314 | -1.10 | 15,977 | -28.10 | 0.80 | 103/200 | 0.17 |
| trending | aegis | 13,585 +/- 7,020 | 5.43 | 928 | 1.29 | 0.07 | 70/100 | 1.00 |
| trending | naive | -25,768 +/- 17,950 | -3.33 | 28,559 | 0.44 | 0.10 | 100/100 | 0.00 |
| trending | avellaneda | -325 +/- 1,161 | 0.01 | 1,062 | 0.25 | 0.12 | 66/100 | 0.33 |
| trending | glft_grid | -25,289 +/- 12,889 | -3.16 | 27,231 | -0.87 | 0.16 | 118/200 | 0.00 |
| flash_crash | aegis | 3,960 +/- 1,654 | 1.83 | 1,944 | 0.98 | 0.11 | 62/100 | 1.00 |
| flash_crash | naive | -1,275 +/- 8,373 | 0.54 | 9,178 | 0.19 | 0.17 | 100/100 | 0.67 |
| flash_crash | avellaneda | 535 +/- 3,005 | -0.31 | 1,190 | 0.61 | 0.19 | 91/100 | 0.17 |
| flash_crash | glft_grid | -6,975 +/- 8,100 | -0.63 | 11,435 | -4.93 | 0.23 | 132/200 | 0.17 |
| regime_switch | aegis | 4,710 +/- 379 | 2.96 | 1,332 | 1.23 | 0.10 | 49/100 | 1.00 |
| regime_switch | naive | -1,979 +/- 3,744 | -0.21 | 7,104 | -0.38 | 0.21 | 100/100 | 0.33 |
| regime_switch | avellaneda | -643 +/- 511 | -0.86 | 924 | -0.56 | 0.22 | 62/100 | 0.00 |
| regime_switch | glft_grid | -3,333 +/- 4,296 | -0.68 | 6,762 | -3.14 | 0.27 | 114/200 | 0.33 |
| random | aegis | 8,235 +/- 10,462 | 1.68 | 3,973 | 0.94 | 0.15 | 64/100 | 0.67 |
| random | naive | 1,008 +/- 20,772 | 0.26 | 18,884 | 0.33 | 0.16 | 100/100 | 0.50 |
| random | avellaneda | 888 +/- 5,017 | 0.55 | 2,186 | 0.21 | 0.21 | 44/100 | 0.67 |
| random | glft_grid | -12,495 +/- 13,099 | -1.09 | 18,896 | -10.10 | 0.34 | 154/200 | 0.17 |


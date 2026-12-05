# Evaluation summary

* runs: **556**, simulated steps: **1,668,000**, wall time: **20.7s** on 16 worker(s)
* invariant violations across all runs: **0**
* PnL in tick-lots, marked to the true fundamental at session end; mean +/- 95% CI across seeds

## Suite `in_sample` (isolated)

| scenario | strategy | PnL mean +/- CI | Sharpe | MaxDD | edge/lot | toxic share | max abs inv / limit | P(PnL>0) |
|---|---|---|---|---|---|---|---|---|
| calm | aegis | 13,144 +/- 2,452 | 27.13 | 152 | 1.93 | 0.00 | 39/100 | 1.00 |
| calm | naive | 10,164 +/- 3,113 | 7.32 | 1,033 | 1.79 | 0.00 | 100/100 | 1.00 |
| calm | avellaneda | 8,818 +/- 1,892 | 22.73 | 136 | 1.96 | 0.00 | 60/100 | 1.00 |
| volatile | aegis | 19,439 +/- 5,189 | 10.38 | 760 | 2.77 | 0.15 | 44/100 | 1.00 |
| volatile | naive | 7,619 +/- 7,162 | 1.12 | 7,004 | 0.41 | 0.32 | 100/100 | 0.75 |
| volatile | avellaneda | 4,666 +/- 1,496 | 7.45 | 716 | 0.83 | 0.28 | 54/100 | 1.00 |
| toxic | aegis | 12,031 +/- 1,151 | 10.83 | 504 | 1.97 | 0.11 | 49/100 | 1.00 |
| toxic | naive | 5,921 +/- 5,177 | 1.53 | 3,953 | 0.79 | 0.21 | 100/100 | 0.75 |
| toxic | avellaneda | 6,428 +/- 1,001 | 9.88 | 672 | 1.28 | 0.16 | 100/100 | 1.00 |
| jumpy | aegis | 5,667 +/- 2,347 | 2.24 | 1,805 | 1.07 | 0.07 | 37/100 | 1.00 |
| jumpy | naive | -1,681 +/- 11,106 | 0.06 | 16,176 | -0.34 | 0.16 | 100/100 | 0.50 |
| jumpy | avellaneda | 3,078 +/- 1,463 | 2.30 | 781 | 0.87 | 0.13 | 34/100 | 1.00 |
| trending | aegis | 17,061 +/- 2,394 | 12.71 | 648 | 2.09 | 0.02 | 53/100 | 1.00 |
| trending | naive | -15,724 +/- 8,212 | -2.42 | 18,637 | 1.37 | 0.04 | 100/100 | 0.00 |
| trending | avellaneda | 6,971 +/- 903 | 10.16 | 578 | 1.62 | 0.04 | 65/100 | 1.00 |
| flash_crash | aegis | 22,534 +/- 2,616 | 5.85 | 444 | 2.85 | 0.02 | 53/100 | 1.00 |
| flash_crash | naive | 8,393 +/- 4,451 | 1.80 | 6,071 | 1.23 | 0.08 | 100/100 | 1.00 |
| flash_crash | avellaneda | 9,461 +/- 747 | 8.67 | 437 | 1.79 | 0.09 | 92/100 | 1.00 |
| regime_switch | aegis | 12,689 +/- 1,182 | 13.60 | 399 | 2.08 | 0.03 | 45/100 | 1.00 |
| regime_switch | naive | 8,122 +/- 3,054 | 2.25 | 2,784 | 1.14 | 0.08 | 100/100 | 1.00 |
| regime_switch | avellaneda | 6,248 +/- 733 | 10.98 | 429 | 1.49 | 0.06 | 79/100 | 1.00 |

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

Paired test, Aegis minus other (common random numbers):

| vs | scope | mean diff +/- CI | t-stat | Aegis win rate | n |
|---|---|---|---|---|---|
| avellaneda | random | 16,651 +/- 3,167 | 10.52 | 0.97 | 60 |
| avellaneda | **pooled** | 16,651 +/- 3,167 | 10.52 | 0.97 | 60 |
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
| calm | aegis | 10,015 +/- 1,544 | 18.59 | 208 | 1.54 | 0.00 | 53/100 | 1.00 |
| calm | naive | 1,492 +/- 3,801 | 1.63 | 2,761 | 1.58 | 0.01 | 100/100 | 0.83 |
| calm | avellaneda | 1,736 +/- 1,020 | 9.36 | 268 | 1.51 | 0.01 | 35/100 | 1.00 |
| volatile | aegis | -432 +/- 3,430 | -0.30 | 3,066 | -0.01 | 0.37 | 43/100 | 0.33 |
| volatile | naive | -3,917 +/- 8,961 | -0.09 | 11,254 | -0.73 | 0.43 | 100/100 | 0.33 |
| volatile | avellaneda | -3,947 +/- 641 | -5.15 | 4,027 | -1.26 | 0.51 | 71/100 | 0.00 |
| toxic | aegis | 5,180 +/- 1,120 | 3.19 | 1,500 | 1.24 | 0.17 | 58/100 | 1.00 |
| toxic | naive | -1,528 +/- 6,289 | 0.05 | 8,166 | -0.43 | 0.31 | 100/100 | 0.33 |
| toxic | avellaneda | -809 +/- 712 | -0.55 | 1,178 | -0.29 | 0.35 | 100/100 | 0.17 |
| jumpy | aegis | 1,757 +/- 3,941 | 0.63 | 2,811 | 0.51 | 0.09 | 55/100 | 0.50 |
| jumpy | naive | -11,691 +/- 15,288 | -0.78 | 21,112 | -1.49 | 0.20 | 100/100 | 0.17 |
| jumpy | avellaneda | -2,695 +/- 986 | -2.69 | 2,852 | -2.41 | 0.26 | 49/100 | 0.00 |
| trending | aegis | 14,262 +/- 6,696 | 5.66 | 1,006 | 1.34 | 0.06 | 75/100 | 1.00 |
| trending | naive | -24,247 +/- 18,440 | -3.18 | 27,499 | 0.76 | 0.08 | 100/100 | 0.00 |
| trending | avellaneda | 309 +/- 669 | 0.67 | 928 | 0.58 | 0.10 | 70/100 | 0.83 |
| flash_crash | aegis | 5,127 +/- 2,092 | 2.98 | 1,834 | 1.07 | 0.10 | 59/100 | 1.00 |
| flash_crash | naive | 2,065 +/- 9,617 | 0.69 | 8,464 | 0.44 | 0.15 | 100/100 | 0.67 |
| flash_crash | avellaneda | 391 +/- 1,000 | 0.72 | 810 | 0.59 | 0.17 | 97/100 | 0.50 |
| regime_switch | aegis | 6,105 +/- 791 | 4.22 | 987 | 1.34 | 0.09 | 47/100 | 1.00 |
| regime_switch | naive | 36 +/- 3,761 | 0.10 | 6,423 | 0.22 | 0.14 | 100/100 | 0.50 |
| regime_switch | avellaneda | -109 +/- 280 | 0.07 | 738 | -0.08 | 0.19 | 72/100 | 0.33 |
| random | aegis | 6,460 +/- 9,476 | 1.26 | 4,384 | 0.93 | 0.14 | 59/100 | 0.67 |
| random | naive | 2,537 +/- 28,291 | 0.31 | 21,517 | 0.48 | 0.16 | 100/100 | 0.50 |
| random | avellaneda | 1,748 +/- 4,993 | 1.65 | 1,683 | 0.31 | 0.20 | 61/100 | 0.67 |


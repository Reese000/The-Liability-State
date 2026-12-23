# Phase 9: all tables

Written by `report_phase9.py` from `compare_phase9.json`. Do not edit. What it means is in [RESULTS.md](../RESULTS.md).

20 seeds, 200 random draws of all inputs, 28 variants. US dollars of 2025 per adult and year with growth taken out, mean of years 31 to 40.

## Every system, main run

| System | Median income | Median income less the value of extra effort | Median spending | Income of the lowest tenth | Spending of the lowest tenth | Poor by income | Poor by spending | Inequality of income (Gini) | Median wealth | Wealth share of the top 1% | Output per adult | Harm not paid for | Poor by income, 65 and older | Hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LS_B | 87,880 | 73,890 | 81,290 | 22,440 | 22,780 | 12.7% | 11.2% | 0.451 | 243,500 | 20.3% | 167,000 | 16.0% | 41.8% | 1.39 |
| Singapore | 87,360 | 75,750 | 77,480 | 23,960 | 24,510 | 10.8% | 10.0% | 0.429 | 348,100 | 17.6% | 163,000 | 17.9% | 32.2% | 1.34 |
| LS_A | 84,650 | 70,620 | 79,350 | 18,140 | 18,620 | 15.5% | 14.0% | 0.472 | 238,800 | 20.3% | 164,300 | 16.0% | 41.3% | 1.39 |
| Mutualist | 84,620 | 70,600 | 79,330 | 18,140 | 18,610 | 15.5% | 14.0% | 0.472 | 238,800 | 20.3% | 164,300 | 16.0% | 41.3% | 1.39 |
| Georgist_B | 82,880 | 68,570 | 79,460 | 16,300 | 17,620 | 17.5% | 14.8% | 0.485 | 162,400 | 23.5% | 161,800 | 41.0% | 50.7% | 1.39 |
| UBI_VAT | 81,460 | 71,730 | 76,220 | 22,620 | 23,060 | 12.7% | 10.9% | 0.453 | 252,500 | 19.6% | 159,500 | 40.9% | 32.3% | 1.30 |
| Georgist_A | 80,900 | 66,270 | 77,270 | 12,200 | 13,110 | 19.6% | 18.2% | 0.505 | 207,500 | 21.5% | 162,600 | 41.0% | 45.9% | 1.39 |
| Laissez_Faire | 80,030 | 66,960 | 76,030 | 13,330 | 14,090 | 18.7% | 17.0% | 0.497 | 225,800 | 20.5% | 160,100 | 41.1% | 42.2% | 1.37 |
| India | 77,910 | 70,090 | 75,000 | 26,310 | 26,300 | 9.2% | 8.1% | 0.414 | 193,200 | 20.6% | 147,500 | 43.7% | 10.0% | 1.28 |
| Worker_Coop | 73,420 | 73,850 | 70,450 | 33,370 | 33,370 | 4.9% | 4.5% | 0.302 | 121,400 | 22.9% | 114,700 | 40.9% | 4.6% | 0.99 |
| China | 68,980 | 64,570 | 65,280 | 25,610 | 25,620 | 9.1% | 8.2% | 0.394 | 119,400 | 24.6% | 129,300 | 28.1% | 11.2% | 1.20 |
| US | 68,050 | 68,050 | 65,400 | 30,310 | 30,370 | 7.9% | 6.6% | 0.358 | 102,300 | 25.1% | 115,300 | 40.9% | 4.1% | 1.00 |
| South_Korea | 64,260 | 62,440 | 60,920 | 27,330 | 27,260 | 10.5% | 9.3% | 0.373 | 148,400 | 22.4% | 126,100 | 19.6% | 14.3% | 1.08 |
| Japan | 62,950 | 62,800 | 60,060 | 26,680 | 26,690 | 12.3% | 10.7% | 0.387 | 113,100 | 24.7% | 118,900 | 19.6% | 10.1% | 1.02 |
| UK | 61,760 | 63,570 | 59,130 | 29,150 | 29,230 | 10.0% | 8.4% | 0.334 | 100,900 | 25.7% | 107,700 | 18.1% | 6.6% | 0.90 |
| Nordic | 55,160 | 60,600 | 53,060 | 30,040 | 30,130 | 13.7% | 11.3% | 0.319 | 81,360 | 27.1% | 95,840 | 20.0% | 5.9% | 0.73 |
| Germany | 51,070 | 56,310 | 49,120 | 23,790 | 23,890 | 21.2% | 19.9% | 0.400 | 75,300 | 27.1% | 104,700 | 19.6% | 13.4% | 0.81 |
| Brazil | 49,690 | 53,980 | 49,500 | 28,640 | 29,490 | 27.9% | 25.4% | 0.392 | 19,970 | 31.3% | 92,250 | 23.1% | 7.8% | 0.82 |
| France | 42,110 | 51,680 | 40,890 | 23,300 | 23,440 | 34.2% | 33.7% | 0.366 | 41,060 | 30.4% | 82,710 | 19.6% | 18.9% | 0.61 |

## LS_A against every other system

"better" or "worse": the same side wins at least 95% of the seeds in every variant. "flips": each side wins in at least one variant. "open": anything else.

| Against | Median income | Median income less the value of extra effort | Median spending | Income of the lowest tenth | Spending of the lowest tenth | Poor by income | Poor by spending | Inequality of income (Gini) | Median wealth | Wealth share of the top 1% | Output per adult | Harm not paid for | Harm caused |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LS_B | holds, reversed (0 better, 29 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | open (0 better, 28 worse, 1 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | flips (5 better, 3 worse, 21 unclear) | flips (5 better, 1 worse, 23 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | open (0 better, 0 worse, 29 unclear) | open (0 better, 0 worse, 29 unclear) |
| Singapore | flips (2 better, 27 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (23 better, 2 worse, 4 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (1 better, 27 worse, 1 unclear) | flips (1 better, 27 worse, 1 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (20 better, 5 worse, 4 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| Mutualist | open (27 better, 0 worse, 2 unclear) | open (27 better, 0 worse, 2 unclear) | open (27 better, 0 worse, 2 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | open (1 better, 0 worse, 28 unclear) | open (8 better, 0 worse, 21 unclear) | flips (22 better, 1 worse, 6 unclear) | open (9 better, 0 worse, 20 unclear) | flips (13 better, 1 worse, 15 unclear) | better | open (0 better, 1 worse, 28 unclear) | flips (28 better, 1 worse, 0 unclear) |
| Georgist_B | flips (25 better, 2 worse, 2 unclear) | flips (26 better, 1 worse, 2 unclear) | flips (3 better, 7 worse, 19 unclear) | flips (26 better, 1 worse, 2 unclear) | flips (26 better, 2 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (24 better, 2 worse, 3 unclear) | flips (27 better, 2 worse, 0 unclear) | better | better | flips (26 better, 2 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) |
| UBI_VAT | flips (24 better, 3 worse, 2 unclear) | flips (1 better, 24 worse, 4 unclear) | flips (25 better, 2 worse, 2 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 27 worse, 1 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (25 better, 3 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | flips (28 better, 1 worse, 0 unclear) |
| Georgist_A | flips (26 better, 1 worse, 2 unclear) | open (27 better, 0 worse, 2 unclear) | flips (24 better, 2 worse, 3 unclear) | better | better | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | better | open (27 better, 0 worse, 2 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (23 better, 3 worse, 3 unclear) | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) |
| Laissez_Faire | open (28 better, 0 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | open (27 better, 0 worse, 2 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (26 better, 1 worse, 2 unclear) | flips (24 better, 2 worse, 3 unclear) | flips (20 better, 3 worse, 6 unclear) | flips (28 better, 1 worse, 0 unclear) | open (28 better, 0 worse, 1 unclear) | better |
| India | flips (25 better, 1 worse, 3 unclear) | flips (12 better, 5 worse, 12 unclear) | flips (25 better, 3 worse, 1 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | open (0 better, 27 worse, 2 unclear) | open (0 better, 28 worse, 1 unclear) | open (0 better, 28 worse, 1 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | open (28 better, 0 worse, 1 unclear) | flips (21 better, 2 worse, 6 unclear) | better | better | better |
| Worker_Coop | flips (26 better, 1 worse, 2 unclear) | flips (2 better, 24 worse, 3 unclear) | flips (26 better, 2 worse, 1 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | open (28 better, 0 worse, 1 unclear) | better | open (28 better, 0 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| China | open (27 better, 0 worse, 2 unclear) | open (26 better, 0 worse, 3 unclear) | open (27 better, 0 worse, 2 unclear) | flips (1 better, 27 worse, 1 unclear) | flips (1 better, 27 worse, 1 unclear) | open (0 better, 28 worse, 1 unclear) | flips (1 better, 28 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | open (28 better, 0 worse, 1 unclear) | better | flips (28 better, 1 worse, 0 unclear) | flips (28 better, 1 worse, 0 unclear) |
| US | flips (28 better, 1 worse, 0 unclear) | flips (21 better, 3 worse, 5 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 27 worse, 1 unclear) | flips (1 better, 27 worse, 1 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | open (28 better, 0 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| South_Korea | better | flips (28 better, 1 worse, 0 unclear) | better | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (2 better, 26 worse, 1 unclear) | flips (2 better, 26 worse, 1 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| Japan | open (28 better, 0 worse, 1 unclear) | open (26 better, 0 worse, 3 unclear) | open (28 better, 0 worse, 1 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (3 better, 25 worse, 1 unclear) | flips (3 better, 26 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| UK | flips (28 better, 1 worse, 0 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 27 worse, 1 unclear) | flips (1 better, 27 worse, 1 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 27 unclear) |
| Nordic | flips (28 better, 1 worse, 0 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (5 better, 20 worse, 4 unclear) | flips (3 better, 24 worse, 2 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 27 unclear) |
| Germany | better | better | better | flips (2 better, 26 worse, 1 unclear) | flips (2 better, 26 worse, 1 unclear) | flips (24 better, 3 worse, 2 unclear) | flips (23 better, 3 worse, 3 unclear) | flips (1 better, 28 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 27 unclear) |
| Brazil | better | better | better | holds, reversed (0 better, 29 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | flips (26 better, 1 worse, 2 unclear) | flips (21 better, 3 worse, 5 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| France | better | better | better | flips (2 better, 26 worse, 1 unclear) | flips (2 better, 26 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 27 unclear) |

### LS_A against the US rules: variants that change the answer

| Outcome | Better in | Worse in | Unclear in |
|---|---|---|---|
| Median income | 28 variants | hours_fixed | 0 |
| Median income less the value of extra effort | 21 variants | hours_fixed, hours_low, no_pollution_fee | hours_as_measured, open_capital_liability, police_double, random, rich_return |
| Median spending | 28 variants | hours_fixed | 0 |
| Income of the lowest tenth | services_nothing | 28 variants | 0 |
| Spending of the lowest tenth | services_nothing | 28 variants | 0 |
| Poor by income | services_nothing | 27 variants | services_half |
| Poor by spending | services_nothing | 27 variants | services_half |
| Inequality of income (Gini) | 0 | 29 variants | 0 |
| Median wealth | 29 variants | 0 | 0 |
| Wealth share of the top 1% | 29 variants | 0 | 0 |
| Output per adult | 29 variants | 0 | 0 |
| Harm not paid for | 28 variants | 0 | claims_as_us |
| Harm caused | 27 variants | claims_as_us | random |

## LS_B against every other system

"better" or "worse": the same side wins at least 95% of the seeds in every variant. "flips": each side wins in at least one variant. "open": anything else.

| Against | Median income | Median income less the value of extra effort | Median spending | Income of the lowest tenth | Spending of the lowest tenth | Poor by income | Poor by spending | Inequality of income (Gini) | Median wealth | Wealth share of the top 1% | Output per adult | Harm not paid for | Harm caused |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Singapore | flips (11 better, 6 worse, 12 unclear) | flips (2 better, 22 worse, 5 unclear) | flips (26 better, 1 worse, 2 unclear) | flips (4 better, 24 worse, 1 unclear) | flips (3 better, 24 worse, 2 unclear) | flips (4 better, 25 worse, 0 unclear) | flips (4 better, 23 worse, 2 unclear) | flips (1 better, 27 worse, 1 unclear) | open (0 better, 28 worse, 1 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (25 better, 3 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| Mutualist | better | better | better | better | better | open (28 better, 0 worse, 1 unclear) | better | better | flips (3 better, 5 worse, 21 unclear) | flips (1 better, 5 worse, 23 unclear) | better | open (0 better, 1 worse, 28 unclear) | flips (28 better, 1 worse, 0 unclear) |
| Georgist_B | better | better | flips (27 better, 1 worse, 1 unclear) | better | better | better | better | better | better | open (28 better, 0 worse, 1 unclear) | flips (27 better, 2 worse, 0 unclear) | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) |
| UBI_VAT | open (27 better, 0 worse, 2 unclear) | flips (24 better, 2 worse, 3 unclear) | open (26 better, 0 worse, 3 unclear) | flips (3 better, 5 worse, 21 unclear) | flips (3 better, 9 worse, 17 unclear) | flips (3 better, 6 worse, 20 unclear) | flips (3 better, 8 worse, 18 unclear) | flips (6 better, 6 worse, 17 unclear) | flips (2 better, 25 worse, 2 unclear) | flips (2 better, 26 worse, 1 unclear) | flips (26 better, 2 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | flips (28 better, 1 worse, 0 unclear) |
| Georgist_A | better | better | open (28 better, 0 worse, 1 unclear) | better | better | better | better | better | flips (26 better, 1 worse, 2 unclear) | flips (24 better, 2 worse, 3 unclear) | flips (26 better, 2 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) |
| Laissez_Faire | better | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | better | better | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | flips (22 better, 2 worse, 5 unclear) | flips (4 better, 3 worse, 22 unclear) | flips (28 better, 1 worse, 0 unclear) | open (28 better, 0 worse, 1 unclear) | better |
| India | open (27 better, 0 worse, 2 unclear) | flips (25 better, 1 worse, 3 unclear) | flips (25 better, 1 worse, 3 unclear) | flips (1 better, 26 worse, 2 unclear) | flips (2 better, 26 worse, 1 unclear) | flips (1 better, 26 worse, 2 unclear) | flips (1 better, 26 worse, 2 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | open (27 better, 0 worse, 2 unclear) | flips (8 better, 3 worse, 18 unclear) | better | better | better |
| Worker_Coop | flips (27 better, 1 worse, 1 unclear) | flips (8 better, 9 worse, 12 unclear) | flips (26 better, 1 worse, 2 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | open (27 better, 0 worse, 2 unclear) | better | open (28 better, 0 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| China | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | flips (2 better, 25 worse, 2 unclear) | flips (3 better, 26 worse, 0 unclear) | flips (1 better, 26 worse, 2 unclear) | flips (1 better, 26 worse, 2 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | open (28 better, 0 worse, 1 unclear) | better | flips (28 better, 1 worse, 0 unclear) | flips (28 better, 1 worse, 0 unclear) |
| US | flips (28 better, 1 worse, 0 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (1 better, 27 worse, 1 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (2 better, 27 worse, 0 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | open (28 better, 0 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| South_Korea | better | flips (28 better, 1 worse, 0 unclear) | better | flips (2 better, 26 worse, 1 unclear) | flips (2 better, 26 worse, 1 unclear) | flips (3 better, 23 worse, 3 unclear) | flips (3 better, 22 worse, 4 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | open (26 better, 0 worse, 3 unclear) | better | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| Japan | better | better | better | flips (2 better, 26 worse, 1 unclear) | flips (3 better, 26 worse, 0 unclear) | flips (4 better, 11 worse, 14 unclear) | flips (4 better, 11 worse, 14 unclear) | flips (1 better, 28 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| UK | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (1 better, 27 worse, 1 unclear) | flips (1 better, 27 worse, 1 unclear) | flips (2 better, 24 worse, 3 unclear) | flips (2 better, 25 worse, 2 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 27 unclear) |
| Nordic | open (28 better, 0 worse, 1 unclear) | open (28 better, 0 worse, 1 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (2 better, 27 worse, 0 unclear) | flips (8 better, 8 worse, 13 unclear) | flips (5 better, 10 worse, 14 unclear) | holds, reversed (0 better, 29 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 27 unclear) |
| Germany | better | better | better | flips (3 better, 21 worse, 5 unclear) | flips (3 better, 20 worse, 6 unclear) | flips (25 better, 2 worse, 2 unclear) | flips (24 better, 2 worse, 3 unclear) | flips (1 better, 28 worse, 0 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 27 unclear) |
| Brazil | better | better | better | flips (1 better, 28 worse, 0 unclear) | flips (1 better, 28 worse, 0 unclear) | flips (27 better, 1 worse, 1 unclear) | flips (21 better, 3 worse, 5 unclear) | open (0 better, 28 worse, 1 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (27 better, 1 worse, 1 unclear) |
| France | better | better | better | flips (4 better, 16 worse, 9 unclear) | flips (3 better, 11 worse, 15 unclear) | flips (28 better, 1 worse, 0 unclear) | flips (28 better, 1 worse, 0 unclear) | open (0 better, 28 worse, 1 unclear) | better | better | better | flips (27 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 27 unclear) |

### LS_B against the US rules: variants that change the answer

| Outcome | Better in | Worse in | Unclear in |
|---|---|---|---|
| Median income | 28 variants | hours_fixed | 0 |
| Median income less the value of extra effort | 27 variants | hours_fixed | random |
| Median spending | 28 variants | hours_fixed | 0 |
| Income of the lowest tenth | services_nothing | 27 variants | services_half |
| Spending of the lowest tenth | services_half, services_nothing | 27 variants | 0 |
| Poor by income | services_half, services_nothing | 27 variants | 0 |
| Poor by spending | services_half, services_nothing | 27 variants | 0 |
| Inequality of income (Gini) | 0 | 29 variants | 0 |
| Median wealth | 29 variants | 0 | 0 |
| Wealth share of the top 1% | 29 variants | 0 | 0 |
| Output per adult | 29 variants | 0 | 0 |
| Harm not paid for | 28 variants | 0 | claims_as_us |
| Harm caused | 27 variants | claims_as_us | random |

## The variants

| Name | What it asks | Median income LS_A | LS_B | US |
|---|---|---|---|---|
| cartel | insurers collude in the first years | 84,650 | 87,880 | 68,050 |
| claims_as_us | the Liability State gets US claims and US deterrence | 84,650 | 87,890 | 68,050 |
| claims_full | every injury caused by somebody is paid for, as the book promises | 84,620 | 87,840 | 68,050 |
| full_harm | awards also pay for lost quality of life | 84,160 | 87,380 | 68,000 |
| hours_as_measured | hours respond 0.6 times as much, which fits the hours of nine countries best | 76,460 | 79,540 | 68,050 |
| hours_fixed | taxes and benefits do not change hours | 63,170 | 65,610 | 68,050 |
| hours_high | hours respond more and may pass every measured country | 89,260 | 92,380 | 68,050 |
| hours_low | hours respond less and never pass those of China | 72,940 | 76,000 | 68,050 |
| inheritance_tax | half of each estate is handed out equally, as one chapter says | 86,240 | 88,950 | 68,050 |
| land_low | land is worth the lower published total | 84,280 | 86,550 | 67,670 |
| land_price_fixed | a land tax does not lower land prices | 86,080 | 87,880 | 68,050 |
| ls_costs_high | defence and courts cost more | 83,950 | 87,370 | 68,050 |
| main | every input at its main value | 84,650 | 87,880 | 68,050 |
| no_pollution_fee | the Liability State does not charge polluters | 80,790 | 84,900 | 68,050 |
| no_unemployment_cover | no compulsory cover against losing a job | 84,800 | 88,010 | 68,050 |
| open_capital | capital moves to where owners keep most | 83,770 | 87,270 | 68,030 |
| open_capital_liability | the same, and unlimited liability costs owners 2 points a year | 81,320 | 86,010 | 68,030 |
| other_state_full | all other state spending is worth its cost | 84,650 | 87,880 | 68,050 |
| pensions_honoured | land-tax systems pay the pensions earned before the start | 85,240 | 88,540 | 68,050 |
| police_by_income | people pay for private police in proportion to their income | 84,970 | 88,270 | 68,050 |
| police_by_land | the land tax pays for police, prisons and fire services | 84,030 | 87,840 | 68,050 |
| police_double | private police cost twice as much as in the US | 82,430 | 85,680 | 68,050 |
| police_free | nobody pays for police, prisons and fire services in the systems without a real budget | 86,840 | 90,070 | 68,050 |
| police_half | private police cost about half of what they cost in the US | 85,780 | 89,000 | 68,050 |
| rich_return | large fortunes earn more than small ones | 80,180 | 83,700 | 65,220 |
| saving_responds | people save more when the net return is higher | 85,070 | 88,030 | 68,060 |
| services_half | public services are worth half their cost | 84,220 | 87,420 | 58,800 |
| services_nothing | public services are worth nothing | 83,360 | 86,460 | 49,560 |

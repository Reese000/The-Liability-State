# Phase 9: all tables

Written by `report_phase9.py` from `compare_phase9.json`. Do not edit. What it means is in [RESULTS.md](../RESULTS.md).

20 seeds, 200 random draws of all inputs, 24 variants. US dollars of 2025 per adult and year with growth taken out, mean of years 31 to 40.

## Every system, main run

| System | Median income | Median income less the value of extra effort | Median spending | Income of the lowest tenth | Spending of the lowest tenth | Poor by income | Poor by spending | Inequality of income (Gini) | Median wealth | Wealth share of the top 1% | Output per adult | Harm not paid for | Poor by income, 65 and older | Hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LS_B | 90,080 | 76,070 | 83,280 | 24,010 | 24,310 | 11.4% | 9.9% | 0.445 | 247,800 | 20.1% | 167,400 | 16.0% | 38.9% | 1.39 |
| Singapore | 87,380 | 75,750 | 77,480 | 23,800 | 24,390 | 10.8% | 9.9% | 0.430 | 348,100 | 17.6% | 163,000 | 17.9% | 32.2% | 1.34 |
| LS_A | 86,860 | 72,810 | 81,340 | 19,780 | 20,260 | 14.0% | 12.5% | 0.465 | 242,800 | 20.1% | 164,700 | 16.0% | 39.1% | 1.39 |
| Mutualist | 86,830 | 72,790 | 81,320 | 19,770 | 20,260 | 14.1% | 12.6% | 0.465 | 242,700 | 20.1% | 164,700 | 16.0% | 39.1% | 1.39 |
| Georgist_B | 85,150 | 70,790 | 81,530 | 17,880 | 19,220 | 16.1% | 13.3% | 0.478 | 166,000 | 23.3% | 162,200 | 41.0% | 48.6% | 1.39 |
| UBI_VAT | 83,490 | 73,860 | 78,070 | 24,480 | 24,830 | 11.1% | 9.5% | 0.445 | 256,900 | 19.4% | 159,800 | 40.9% | 28.7% | 1.30 |
| Georgist_A | 83,160 | 68,500 | 79,350 | 13,850 | 14,780 | 18.1% | 16.1% | 0.497 | 211,200 | 21.3% | 163,000 | 41.0% | 44.2% | 1.39 |
| Laissez_Faire | 82,250 | 68,490 | 78,090 | 13,680 | 14,460 | 18.1% | 16.2% | 0.496 | 230,100 | 20.4% | 161,600 | 41.1% | 41.2% | 1.38 |
| India | 77,120 | 69,230 | 73,040 | 25,110 | 25,080 | 10.1% | 9.0% | 0.424 | 193,600 | 20.3% | 148,700 | 43.7% | 15.4% | 1.28 |
| Worker_Coop | 73,290 | 73,710 | 70,330 | 32,670 | 32,680 | 5.3% | 4.9% | 0.304 | 121,500 | 22.9% | 114,700 | 40.9% | 6.3% | 0.99 |
| China | 68,980 | 64,560 | 65,280 | 25,480 | 25,500 | 9.1% | 8.2% | 0.395 | 119,500 | 24.6% | 129,300 | 28.1% | 11.5% | 1.20 |
| US | 67,930 | 67,930 | 65,280 | 29,790 | 29,850 | 8.3% | 7.0% | 0.360 | 102,500 | 25.1% | 115,300 | 40.9% | 6.0% | 1.00 |
| South_Korea | 64,190 | 62,370 | 60,840 | 27,030 | 26,950 | 10.7% | 9.4% | 0.374 | 148,400 | 22.4% | 126,200 | 19.6% | 15.2% | 1.08 |
| Japan | 62,950 | 62,810 | 60,050 | 26,080 | 26,090 | 12.4% | 10.9% | 0.388 | 113,100 | 24.7% | 118,900 | 19.6% | 11.1% | 1.02 |
| UK | 61,240 | 63,170 | 58,450 | 28,240 | 28,290 | 10.8% | 9.2% | 0.342 | 101,200 | 25.6% | 107,800 | 18.1% | 10.5% | 0.90 |
| Nordic | 54,510 | 60,220 | 52,290 | 29,180 | 29,230 | 15.2% | 13.1% | 0.328 | 81,790 | 27.0% | 95,930 | 20.0% | 13.4% | 0.73 |
| Germany | 50,960 | 56,170 | 49,000 | 23,470 | 23,560 | 21.3% | 20.0% | 0.402 | 75,460 | 27.1% | 104,700 | 19.6% | 14.2% | 0.81 |
| Brazil | 49,580 | 53,870 | 49,400 | 27,930 | 28,630 | 27.9% | 25.6% | 0.396 | 20,480 | 31.3% | 92,250 | 23.1% | 9.3% | 0.82 |
| France | 42,040 | 51,620 | 40,830 | 22,860 | 22,990 | 34.3% | 33.7% | 0.368 | 41,100 | 30.4% | 82,700 | 19.6% | 19.6% | 0.61 |

## LS_A against every other system

"better" or "worse": the same side wins at least 95% of the seeds in every variant. "flips": each side wins in at least one variant. "open": anything else.

| Against | Median income | Median income less the value of extra effort | Median spending | Income of the lowest tenth | Spending of the lowest tenth | Poor by income | Poor by spending | Inequality of income (Gini) | Median wealth | Wealth share of the top 1% | Output per adult | Harm not paid for | Harm caused |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LS_B | holds, reversed (0 better, 25 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | open (0 better, 24 worse, 1 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | flips (5 better, 3 worse, 17 unclear) | flips (4 better, 1 worse, 20 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | open (0 better, 0 worse, 25 unclear) | open (0 better, 0 worse, 25 unclear) |
| Singapore | flips (6 better, 15 worse, 4 unclear) | flips (2 better, 22 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (2 better, 22 worse, 1 unclear) | flips (2 better, 22 worse, 1 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (17 better, 3 worse, 5 unclear) | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| Mutualist | open (23 better, 0 worse, 2 unclear) | open (23 better, 0 worse, 2 unclear) | open (23 better, 0 worse, 2 unclear) | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) | open (0 better, 0 worse, 25 unclear) | open (3 better, 0 worse, 22 unclear) | flips (17 better, 1 worse, 7 unclear) | open (10 better, 0 worse, 15 unclear) | flips (9 better, 1 worse, 15 unclear) | better | open (0 better, 1 worse, 24 unclear) | flips (24 better, 1 worse, 0 unclear) |
| Georgist_B | flips (21 better, 2 worse, 2 unclear) | flips (22 better, 1 worse, 2 unclear) | flips (3 better, 8 worse, 14 unclear) | flips (22 better, 1 worse, 2 unclear) | flips (22 better, 2 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) | flips (20 better, 2 worse, 3 unclear) | flips (23 better, 2 worse, 0 unclear) | better | better | flips (22 better, 2 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) |
| UBI_VAT | flips (21 better, 2 worse, 2 unclear) | flips (1 better, 21 worse, 3 unclear) | flips (21 better, 2 worse, 2 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 23 worse, 1 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 23 worse, 1 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (21 better, 3 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | flips (24 better, 1 worse, 0 unclear) |
| Georgist_A | flips (22 better, 1 worse, 2 unclear) | open (23 better, 0 worse, 2 unclear) | flips (20 better, 2 worse, 3 unclear) | better | better | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | better | open (22 better, 0 worse, 3 unclear) | flips (24 better, 1 worse, 0 unclear) | flips (19 better, 3 worse, 3 unclear) | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) |
| Laissez_Faire | open (24 better, 0 worse, 1 unclear) | open (23 better, 0 worse, 2 unclear) | open (23 better, 0 worse, 2 unclear) | better | better | open (23 better, 0 worse, 2 unclear) | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | flips (20 better, 2 worse, 3 unclear) | flips (17 better, 3 worse, 5 unclear) | flips (23 better, 2 worse, 0 unclear) | open (24 better, 0 worse, 1 unclear) | better |
| India | open (23 better, 0 worse, 2 unclear) | flips (20 better, 1 worse, 4 unclear) | open (23 better, 0 worse, 2 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (1 better, 23 worse, 1 unclear) | flips (2 better, 23 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | flips (6 better, 3 worse, 16 unclear) | better | better | better |
| Worker_Coop | flips (24 better, 1 worse, 0 unclear) | flips (3 better, 10 worse, 12 unclear) | flips (22 better, 1 worse, 2 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | open (24 better, 0 worse, 1 unclear) | better | open (24 better, 0 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| China | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | flips (1 better, 23 worse, 1 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 23 worse, 1 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | open (24 better, 0 worse, 1 unclear) | better | flips (24 better, 1 worse, 0 unclear) | flips (24 better, 1 worse, 0 unclear) |
| US | flips (24 better, 1 worse, 0 unclear) | flips (21 better, 1 worse, 3 unclear) | flips (24 better, 1 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (2 better, 23 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | better | better | open (24 better, 0 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| South_Korea | better | flips (24 better, 1 worse, 0 unclear) | better | flips (1 better, 23 worse, 1 unclear) | flips (1 better, 22 worse, 2 unclear) | flips (3 better, 21 worse, 1 unclear) | flips (3 better, 22 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| Japan | better | better | better | flips (1 better, 22 worse, 2 unclear) | flips (3 better, 22 worse, 0 unclear) | flips (4 better, 19 worse, 2 unclear) | flips (3 better, 19 worse, 3 unclear) | open (0 better, 24 worse, 1 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| UK | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (3 better, 21 worse, 1 unclear) | flips (3 better, 22 worse, 0 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 23 unclear) |
| Nordic | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | flips (1 better, 23 worse, 1 unclear) | flips (1 better, 23 worse, 1 unclear) | flips (7 better, 6 worse, 12 unclear) | flips (7 better, 8 worse, 10 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 23 unclear) |
| Germany | better | better | better | flips (3 better, 21 worse, 1 unclear) | flips (3 better, 22 worse, 0 unclear) | flips (21 better, 2 worse, 2 unclear) | flips (20 better, 2 worse, 3 unclear) | flips (1 better, 24 worse, 0 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 23 unclear) |
| Brazil | better | better | better | open (0 better, 24 worse, 1 unclear) | open (0 better, 24 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) | flips (17 better, 3 worse, 5 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| France | better | better | better | flips (3 better, 21 worse, 1 unclear) | flips (3 better, 19 worse, 3 unclear) | flips (24 better, 1 worse, 0 unclear) | flips (24 better, 1 worse, 0 unclear) | open (0 better, 24 worse, 1 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 23 unclear) |

### LS_A against the US rules: variants that change the answer

| Outcome | Better in | Worse in | Unclear in |
|---|---|---|---|
| Median income | 24 variants | hours_fixed | 0 |
| Median income less the value of extra effort | 21 variants | hours_fixed | hours_low, no_pollution_fee, random |
| Median spending | 24 variants | hours_fixed | 0 |
| Income of the lowest tenth | services_nothing | 24 variants | 0 |
| Spending of the lowest tenth | services_nothing | 24 variants | 0 |
| Poor by income | services_half, services_nothing | 23 variants | 0 |
| Poor by spending | services_half, services_nothing | 23 variants | 0 |
| Inequality of income (Gini) | 0 | 25 variants | 0 |
| Median wealth | 25 variants | 0 | 0 |
| Wealth share of the top 1% | 25 variants | 0 | 0 |
| Output per adult | 25 variants | 0 | 0 |
| Harm not paid for | 24 variants | 0 | claims_as_us |
| Harm caused | 23 variants | claims_as_us | random |

## LS_B against every other system

"better" or "worse": the same side wins at least 95% of the seeds in every variant. "flips": each side wins in at least one variant. "open": anything else.

| Against | Median income | Median income less the value of extra effort | Median spending | Income of the lowest tenth | Spending of the lowest tenth | Poor by income | Poor by spending | Inequality of income (Gini) | Median wealth | Wealth share of the top 1% | Output per adult | Harm not paid for | Harm caused |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Singapore | flips (19 better, 2 worse, 4 unclear) | flips (8 better, 5 worse, 12 unclear) | open (24 better, 0 worse, 1 unclear) | flips (8 better, 6 worse, 11 unclear) | flips (5 better, 7 worse, 13 unclear) | flips (4 better, 19 worse, 2 unclear) | flips (5 better, 6 worse, 14 unclear) | flips (1 better, 21 worse, 3 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (21 better, 3 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| Mutualist | better | better | better | better | better | open (24 better, 0 worse, 1 unclear) | better | better | flips (3 better, 5 worse, 17 unclear) | flips (1 better, 4 worse, 20 unclear) | better | open (0 better, 1 worse, 24 unclear) | flips (24 better, 1 worse, 0 unclear) |
| Georgist_B | better | better | flips (23 better, 1 worse, 1 unclear) | better | better | better | better | better | better | open (24 better, 0 worse, 1 unclear) | flips (23 better, 2 worse, 0 unclear) | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) |
| UBI_VAT | open (23 better, 0 worse, 2 unclear) | open (20 better, 0 worse, 5 unclear) | open (22 better, 0 worse, 3 unclear) | flips (2 better, 11 worse, 12 unclear) | flips (2 better, 18 worse, 5 unclear) | flips (2 better, 10 worse, 13 unclear) | flips (2 better, 10 worse, 13 unclear) | flips (4 better, 6 worse, 15 unclear) | flips (2 better, 21 worse, 2 unclear) | flips (2 better, 21 worse, 2 unclear) | flips (22 better, 2 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | flips (24 better, 1 worse, 0 unclear) |
| Georgist_A | better | better | open (24 better, 0 worse, 1 unclear) | better | better | better | better | better | flips (22 better, 1 worse, 2 unclear) | flips (21 better, 2 worse, 2 unclear) | flips (22 better, 2 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) |
| Laissez_Faire | better | better | better | better | better | open (24 better, 0 worse, 1 unclear) | better | better | flips (19 better, 2 worse, 4 unclear) | flips (4 better, 3 worse, 18 unclear) | flips (23 better, 2 worse, 0 unclear) | open (24 better, 0 worse, 1 unclear) | better |
| India | better | open (23 better, 0 worse, 2 unclear) | better | flips (5 better, 17 worse, 3 unclear) | flips (5 better, 16 worse, 4 unclear) | flips (6 better, 18 worse, 1 unclear) | flips (5 better, 17 worse, 3 unclear) | flips (1 better, 23 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | flips (5 better, 5 worse, 15 unclear) | better | better | better |
| Worker_Coop | flips (24 better, 1 worse, 0 unclear) | flips (15 better, 3 worse, 7 unclear) | flips (24 better, 1 worse, 0 unclear) | flips (1 better, 23 worse, 1 unclear) | flips (1 better, 23 worse, 1 unclear) | flips (1 better, 24 worse, 0 unclear) | flips (1 better, 23 worse, 1 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | open (24 better, 0 worse, 1 unclear) | better | open (24 better, 0 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| China | better | open (24 better, 0 worse, 1 unclear) | open (24 better, 0 worse, 1 unclear) | flips (3 better, 21 worse, 1 unclear) | flips (3 better, 20 worse, 2 unclear) | flips (1 better, 21 worse, 3 unclear) | flips (3 better, 21 worse, 1 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | open (24 better, 0 worse, 1 unclear) | better | flips (24 better, 1 worse, 0 unclear) | flips (24 better, 1 worse, 0 unclear) |
| US | open (24 better, 0 worse, 1 unclear) | open (23 better, 0 worse, 2 unclear) | flips (24 better, 1 worse, 0 unclear) | flips (2 better, 23 worse, 0 unclear) | flips (2 better, 22 worse, 1 unclear) | flips (2 better, 21 worse, 2 unclear) | flips (2 better, 22 worse, 1 unclear) | open (0 better, 24 worse, 1 unclear) | better | better | better | open (24 better, 0 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| South_Korea | better | better | better | flips (3 better, 21 worse, 1 unclear) | flips (3 better, 22 worse, 0 unclear) | flips (6 better, 17 worse, 2 unclear) | flips (6 better, 10 worse, 9 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | open (22 better, 0 worse, 3 unclear) | better | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| Japan | better | better | better | flips (3 better, 21 worse, 1 unclear) | flips (3 better, 20 worse, 2 unclear) | flips (5 better, 8 worse, 12 unclear) | flips (5 better, 7 worse, 13 unclear) | flips (1 better, 24 worse, 0 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| UK | better | better | better | flips (2 better, 22 worse, 1 unclear) | flips (3 better, 22 worse, 0 unclear) | flips (4 better, 12 worse, 9 unclear) | flips (4 better, 12 worse, 9 unclear) | holds, reversed (0 better, 25 worse, 0 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 23 unclear) |
| Nordic | better | better | better | flips (2 better, 22 worse, 1 unclear) | flips (2 better, 22 worse, 1 unclear) | flips (18 better, 4 worse, 3 unclear) | flips (17 better, 4 worse, 4 unclear) | open (0 better, 24 worse, 1 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 23 unclear) |
| Germany | better | better | better | flips (5 better, 8 worse, 12 unclear) | flips (5 better, 9 worse, 11 unclear) | flips (22 better, 2 worse, 1 unclear) | flips (22 better, 2 worse, 1 unclear) | flips (1 better, 23 worse, 1 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 23 unclear) |
| Brazil | better | better | better | flips (1 better, 21 worse, 3 unclear) | flips (1 better, 22 worse, 2 unclear) | flips (23 better, 1 worse, 1 unclear) | flips (17 better, 3 worse, 5 unclear) | open (0 better, 24 worse, 1 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (23 better, 1 worse, 1 unclear) |
| France | better | better | better | flips (11 better, 8 worse, 6 unclear) | flips (11 better, 7 worse, 7 unclear) | flips (24 better, 1 worse, 0 unclear) | flips (24 better, 1 worse, 0 unclear) | flips (1 better, 24 worse, 0 unclear) | better | better | better | flips (23 better, 1 worse, 1 unclear) | flips (1 better, 1 worse, 23 unclear) |

### LS_B against the US rules: variants that change the answer

| Outcome | Better in | Worse in | Unclear in |
|---|---|---|---|
| Median income | 24 variants | 0 | hours_fixed |
| Median income less the value of extra effort | 23 variants | 0 | hours_fixed, random |
| Median spending | 24 variants | hours_fixed | 0 |
| Income of the lowest tenth | services_half, services_nothing | 23 variants | 0 |
| Spending of the lowest tenth | services_half, services_nothing | 22 variants | inheritance_tax |
| Poor by income | services_half, services_nothing | 21 variants | inheritance_tax, pensions_honoured |
| Poor by spending | services_half, services_nothing | 22 variants | inheritance_tax |
| Inequality of income (Gini) | 0 | 24 variants | services_nothing |
| Median wealth | 25 variants | 0 | 0 |
| Wealth share of the top 1% | 25 variants | 0 | 0 |
| Output per adult | 25 variants | 0 | 0 |
| Harm not paid for | 24 variants | 0 | claims_as_us |
| Harm caused | 23 variants | claims_as_us | random |

## The variants

| Name | What it asks | Median income LS_A | LS_B | US |
|---|---|---|---|---|
| cartel | insurers collude in the first years | 86,860 | 90,080 | 67,930 |
| claims_as_us | the Liability State gets US claims and US deterrence | 86,850 | 90,100 | 67,930 |
| claims_full | every injury caused by somebody is paid for, as the book promises | 86,820 | 90,050 | 67,930 |
| full_harm | awards also pay for lost quality of life | 86,350 | 89,590 | 67,880 |
| hours_as_measured | hours respond 0.6 times as much, which fits the hours of nine countries best | 78,510 | 81,580 | 67,930 |
| hours_fixed | taxes and benefits do not change hours | 65,390 | 67,830 | 67,930 |
| hours_high | hours respond more and may pass every measured country | 91,350 | 94,430 | 67,930 |
| hours_low | hours respond less and never pass those of China | 75,150 | 78,220 | 67,930 |
| inheritance_tax | half of each estate is handed out equally, as one chapter says | 88,450 | 91,140 | 67,930 |
| land_low | land is worth the lower published total | 86,560 | 88,830 | 67,540 |
| land_price_fixed | a land tax does not lower land prices | 88,290 | 90,080 | 67,930 |
| ls_costs_high | defence and courts cost more | 86,160 | 89,590 | 67,930 |
| main | every input at its main value | 86,860 | 90,080 | 67,930 |
| no_pollution_fee | the Liability State does not charge polluters | 83,040 | 87,120 | 67,930 |
| no_unemployment_cover | no compulsory cover against losing a job | 87,040 | 90,220 | 67,930 |
| open_capital | capital moves to where owners keep most | 85,900 | 89,450 | 67,920 |
| open_capital_liability | the same, and unlimited liability costs owners 2 points a year | 83,480 | 88,220 | 67,920 |
| other_state_full | all other state spending is worth its cost | 86,860 | 90,080 | 67,930 |
| pensions_honoured | land-tax systems pay the pensions earned before the start | 87,230 | 90,510 | 67,930 |
| police_paid | the Liability State also pays US prices for police, prisons and fire services | 84,050 | 87,850 | 67,930 |
| rich_return | large fortunes earn more than small ones | 82,430 | 85,960 | 65,100 |
| saving_responds | people save more when the net return is higher | 87,220 | 90,200 | 67,950 |
| services_half | public services are worth half their cost | 86,410 | 89,500 | 58,690 |
| services_nothing | public services are worth nothing | 85,440 | 88,530 | 49,440 |

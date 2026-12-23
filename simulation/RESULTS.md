# Results

**This is a calculation from assumptions. It does not show that the Liability State would work.** The model was set up to resemble today's economies and has shown no skill at predicting how they change.

## Short answer

In the model the Liability State produces more than the United States and pays the middle adult more. It leaves the poorest tenth with less, and far more old people poor. Both come from the same rules: no tax on work, and a dividend in place of public pensions, schools and health care.

Two inputs decide this, and neither is settled:

- **How much more people work when taxes on work end.** With published estimates the model has hours rise by 39%, far beyond what those estimates were measured on, and it assumes the jobs exist. If hours do not change, the lead in middle income is gone.
- **What public services are worth to those who get them.** Valued at cost, they leave the poorest tenth better off in the United States. That turns around if they are worth less than about half their cost (3% land tax) or two thirds (budget-first land tax).

## The numbers

Years 31 to 40, average of 20 runs with different random people and luck, US dollars of 2025 per adult per year, growth taken out. `LS_A` takes a fixed 3% of the land price each year. `LS_B` sets the land tax so that it covers the state's costs and the dividend. The book uses both rules; this page does not choose.

| | LS_A | LS_B | US | Nordic | Singapore | UBI_VAT | Worker_Coop |
|---|---:|---:|---:|---:|---:|---:|---:|
| Middle adult: income | 86,900 | 90,100 | 67,900 | 54,500 | 87,400 | 83,500 | 73,300 |
| Same, less the value of extra hours | 72,800 | 76,100 | 67,900 | 60,200 | 75,800 | 73,900 | 73,700 |
| Middle adult: spending | 81,300 | 83,300 | 65,300 | 52,300 | 77,500 | 78,100 | 70,300 |
| Poorest tenth: spending | 20,300 | 24,300 | 29,800 | 29,200 | 24,400 | 24,800 | 32,700 |
| Poor (by spending) | 13% | 10% | 7% | 13% | 10% | 9% | 5% |
| Poor among people 65 and older (by income) | 39% | 39% | 6% | 13% | 32% | 29% | 6% |
| Inequality of income (Gini) | 0.47 | 0.44 | 0.36 | 0.33 | 0.43 | 0.45 | 0.30 |
| Middle adult: wealth | 242,800 | 247,800 | 102,500 | 81,800 | 348,100 | 256,900 | 121,500 |
| Wealth share of the top 1% | 20% | 20% | 25% | 27% | 18% | 19% | 23% |
| Output per adult | 164,700 | 167,400 | 115,300 | 95,900 | 163,000 | 159,800 | 114,700 |
| Harm nobody pays for (rests on an assumed claim rate) | 16% | 16% | 41% | 20% | 18% | 41% | 41% |
| Hours worked, US = 1 | 1.39 | 1.39 | 1.00 | 0.73 | 1.34 | 1.30 | 0.99 |

"Income" is after taxes, plus public services at cost, minus injuries nobody paid for. A foreign column is that country's rules applied to US people and US productivity, not that country today. "Poor" means below a line drawn for the United States. By income, old people who live off savings count as poor. Today's pensions stop at once here, because the book has no rule for people already retired; paying those already earned lowers old-age poverty to 21% and 25%. The first ten years are harder for the poorest tenth: $12,700 and $16,000, against $28,300 in the United States. All 19 systems: [output/phase9_tables.md](output/phase9_tables.md).

## Which rankings hold

There were 24 settings (the main one and 23 that change a doubtful input) and one set of 200 random draws of the inputs. A ranking **holds** if one side wins at least 95% of the runs in all 25. It **flips** if each side does so somewhere. Otherwise it is **open**. "24 of 25" means that this side wins at least 95% of the runs in 24 of them.

| Against the United States | 3% (`LS_A`) | Budget-first (`LS_B`) | What it turns on |
|---|---|---|---|
| Output per adult | holds: higher | holds: higher | |
| Wealth of the middle adult | holds: higher | holds: higher | people must save for old age themselves |
| Wealth share of the top 1% | holds: lower | holds: lower | but the model gets this figure wrong for the US |
| Income of the middle adult | flips | open | the lead goes if hours do not respond |
| Same, less the value of extra hours | flips | open | as above |
| Spending of the poorest tenth | flips: lower in 24 of 25 | flips: lower in 22 of 25 | higher only if services are worth little |
| Share of people who are poor | flips: higher in 23 of 25 | flips: higher in 22 of 25 | as above |
| Inequality of income | holds: **more unequal** | open: more unequal in 24 of 25 | |
| Harm nobody pays for | open: less in 24 of 25 | open: less in 24 of 25 | unclear if people claim as rarely as in the US |

**Against the others**

- **Hold:** higher output than under the rules of Brazil, China, France, Germany, India, Japan, the Nordic countries, South Korea and the UK, and than with worker-owned or mutual firms. Higher middle income than under those of Brazil, France, Germany, Japan and South Korea; with `LS_B` also China, India, the Nordic countries, the UK and mutual firms. Income more unequal than in China, South Korea, the UK and with worker-owned firms; with `LS_A` also Brazil, India, the Nordic countries and Singapore. The poorest tenth spends more than under laissez-faire.
- **Flip:** output against the rules of Singapore and against a basic income paid from a sales tax. Middle income against Singapore and worker-owned firms, and for `LS_A` also against the basic income. Spending of the poorest tenth against the US, the Nordic countries, the UK, Singapore and most others.
- **Cannot be concluded:** middle income of `LS_B` against the basic income, and of `LS_A` against China, India, the Nordic countries, the UK and mutual firms.
- For the poor, the best system in the main run is the one with worker-owned firms and today's US welfare state. It rests on the assumption that sharing profits costs nothing.

**Several doubts at once.** With eight inputs set against the Liability State together (hours still rise, but less), middle income is about level with the United States ($65,400 and $67,700, against $64,600), but the poorest tenth has $10,600 and $12,500, against $29,600. With six set in its favour, middle income is $92,200 and $93,800, against $59,000, and the poorest tenth has $26,100 and $27,600, against $21,000.

## The two land taxes

`LS_B` beats `LS_A` in every setting on income, spending, output, inequality and the poorest tenth. It takes about 88% of all land rent and pays the book's dividend floor, $12,700 per adult with children counted. The fixed 3% takes about 38% and pays $6,300, half the floor. Land alone is not enough for either: the state's costs and the floor come to $17,200 per adult, all land rent to about $12,000. `LS_B` reaches the floor only with the pollution fee; without it the dividend is $8,200.

## How far to trust it

- **Today's levels: partly.** One number per country is fitted (the spread of skills). Then income inequality after taxes comes out within 0.032 on average, no better than guessing the mean of the other countries (0.033). Hours worked are a little closer than the guess. Inequality among old people is missed, and so is survey poverty: the model puts the countries in the wrong order. Read every line about the poor and the old with that in mind.
- **Change over time: no.** On held-out years of 9 countries the older model has a mean error of 0.041 in the Gini; repeating the last known value gives 0.040. It does better than that in 3 of 9 countries. Predicting earlier years from the latest one is worse: 0.056 against 0.032, better in 2 of 9. Fitted and predicted figures are listed apart in [output/holdout_tables.md](output/holdout_tables.md).
- **Great wealth: no.** The older model gives the top 1% a wealth share of 4 to 8%; the Federal Reserve series says 23 to 29%. The new model (Phase 9, used for the tables above) starts at 37%, the OECD's figure for 2022, and drifts down to 24% in 40 years. The past series shows no such fall.
- **The project's pass rule AC-2** (income Gini between 0.30 and 0.48, band unchanged, now on after-tax income) covers the two older models only. Phase 6 keeps 50 of 50 random draws, Phase 8 keeps 0 of 50. In Phase 8 the Liability State is inside the band every time and the United States above it every time.
- **V1 to V9** compare small theory models with published results. V1 to V4 pass. V5 to V9 miss some targets: 3 of 6, 3 of 5, 4 of 6, 4 of 6 and 3 of 10 met.
- **The older model (Phase 8): do not quote its rankings.** Its old headline, "wealth", was a fixed $500 million. On middle income it puts the Liability State ahead of the US ($35,800 to $34,000), but only through a narrower spread of wages that has no source. With equal settings the US is ahead ($34,000 to $26,400).

## What the model cannot say

- Whether any system grows faster: growth is the same in all of them.
- How much harm liability prevents. The response is assumed. Ending safety rules does no harm here and insurers never fail; both favour the Liability State. In a separate test (V6) every insurer fails at the first catastrophe.
- How many injured people would claim from an injurer's insurer. No source gives it; New Zealand's rates are used.
- What private police, prisons and fire services would cost. The book gives no price. The figures above charge the Liability State nothing for them, which favours it; one of the 24 settings does charge.
- What roads, research and administration are worth. They count as nothing, and only the other countries are taxed for them, not the United States or the Liability State.

Method: [PHASE9.md](PHASE9.md). Open points, failing checks and conflicts with the book: [LANE-NOTES.md](LANE-NOTES.md). Decisions: D43 onward in [../DECISIONS.md](../DECISIONS.md).

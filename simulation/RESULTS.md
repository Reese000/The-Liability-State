# Results

**This is a calculation from assumptions. It does not show that the Liability State would work.** The model was set up to resemble today's economies and has shown no skill at predicting how they change.

## Short answer

In the model the Liability State produces more than the United States and pays the middle adult more. It leaves the poorest tenth with less, and far more old people poor. Both come from the same rules: no tax on work, and a dividend in place of public pensions, schools and health care.

Two inputs decide this, and neither is settled:

- **How much more people work when taxes on work end.** With published estimates the model has hours rise by 39%, far beyond what those estimates were measured on, and it assumes the jobs exist. If hours do not change, the United States is ahead in middle income of both land-tax rates. The 3% rate needs about 21% of that rise to draw level, the budget-first rate 9%.
- **What public services are worth to those who get them.** Valued at cost, they leave the poorest tenth better off in the United States. That turns around if they are worth less than about 34% of their cost (3% land tax) or 57% (budget-first land tax).

**What changed since the version of commit 486ea72**

- People under the Liability State now pay for private police, prisons and fire services. That takes about $2,200 a year from the middle adult and $1,600 to $1,700 from the poorest tenth. One answer became clearer with it: if hours do not respond, the United States is now ahead in middle income of both land-tax rates. Before, the budget-first rate was about level with it.
- Insurers can fail, in a separate run of one large accident ([below](#one-accident-larger-than-insurers-can-pay)).
- Public pensions no longer follow private pension rates, and nobody gets less than the legal minimum. That makes old people in the United States less poor in the model, and the budget-first rate is now more unequal than the United States in every setting (before: not in all). The model now fits measured income inequality better than a simple guess does. It still puts the countries in the wrong order on poverty.

## The numbers

Years 31 to 40, average of 20 runs with different random people and luck, US dollars of 2025 per adult per year, growth taken out. `LS_A` takes a fixed 3% of the land price each year. `LS_B` sets the land tax so that it covers the state's costs and the dividend. The book uses both rules; this page does not choose.

| | LS_A | LS_B | US | Nordic | Singapore | UBI_VAT | Worker_Coop |
|---|---:|---:|---:|---:|---:|---:|---:|
| Middle adult: income | 84,600 | 87,900 | 68,000 | 55,200 | 87,400 | 81,500 | 73,400 |
| Same, less the value of extra hours | 70,600 | 73,900 | 68,000 | 60,600 | 75,800 | 71,700 | 73,800 |
| Middle adult: spending | 79,400 | 81,300 | 65,400 | 53,100 | 77,500 | 76,200 | 70,400 |
| Poorest tenth: spending | 18,600 | 22,800 | 30,400 | 30,100 | 24,500 | 23,100 | 33,400 |
| Poor (by spending) | 14% | 11% | 7% | 11% | 10% | 11% | 4% |
| Poor among people 65 and older (by income) | 41% | 42% | 4% | 6% | 32% | 32% | 5% |
| Same (by spending) | 33% | 31% | 3% | 4% | 23% | 26% | 3% |
| Inequality of income (Gini) | 0.47 | 0.45 | 0.36 | 0.32 | 0.43 | 0.45 | 0.30 |
| Middle adult: wealth | 238,800 | 243,500 | 102,300 | 81,400 | 348,100 | 252,500 | 121,400 |
| Wealth share of the top 1% | 20% | 20% | 25% | 27% | 18% | 20% | 23% |
| Output per adult | 164,300 | 167,000 | 115,300 | 95,800 | 163,000 | 159,500 | 114,700 |
| Harm nobody pays for (rests on an assumed claim rate) | 16% | 16% | 41% | 20% | 18% | 41% | 41% |
| Hours worked, US = 1 | 1.39 | 1.39 | 1.00 | 0.73 | 1.34 | 1.30 | 0.99 |

"Income" is after taxes, plus public services at cost, minus injuries nobody paid for. A foreign column is that country's rules applied to US people and US productivity, not that country today. "Poor" means below a line drawn for the United States. By income, old people who live off savings count as poor. Today's pensions stop at once here, because the book has no rule for people already retired; paying those already earned lowers old-age poverty by income to 22% and 26%. Every citizen under the Liability State pays $1,540 a year, children included (about $1,950 per adult), for private police, prisons and fire services, what the United States spends on them now. The first ten years are harder for the poorest tenth: $11,200 and $14,600, against $29,300 in the United States. All 19 systems: [output/phase9_tables.md](output/phase9_tables.md).

## Which rankings hold

There were 28 settings (the main one and 27 that change a doubtful input) and one set of 200 random draws of the inputs. A ranking **holds** if one side wins at least 95% of the runs in all 29. It **flips** if each side does so somewhere. Otherwise it is **open**. "24 of 29" means that this side wins at least 95% of the runs in 24 of them.

| Against the United States | 3% (`LS_A`) | Budget-first (`LS_B`) | What it turns on |
|---|---|---|---|
| Output per adult | holds: higher | holds: higher | |
| Wealth of the middle adult | holds: higher | holds: higher | people must save for old age themselves |
| Wealth share of the top 1% | holds: lower | holds: lower | but the model gets this figure wrong for the US |
| Income of the middle adult | flips: higher in 28 of 29 | flips: higher in 28 of 29 | lower if hours do not respond |
| Same, less the value of extra hours | flips: higher in 21 of 29 | flips: higher in 27 of 29 | as above; for `LS_A` also if they respond little or if there is no pollution fee |
| Spending of the poorest tenth | flips: lower in 28 of 29 | flips: lower in 27 of 29 | higher only if services are worth little |
| Share of people who are poor | flips: higher in 27 of 29 | flips: higher in 27 of 29 | as above |
| Inequality of income | holds: **more unequal** | holds: **more unequal** | |
| Harm nobody pays for | open: less in 28 of 29 | open: less in 28 of 29 | unclear if people claim as rarely as in the US |

**Against the others**

The names stand for a country's rules or for a kind of system. The two Georgist systems are in the tables only.

| | Holds | Flips | Open |
|---|---|---|---|
| Output higher than | Brazil, China, France, Germany, India, Japan, the Nordic countries, South Korea, the UK, mutual firms and worker-owned firms | Singapore, laissez-faire and the basic income | none |
| Middle income higher than, both land taxes | Brazil, France, Germany and South Korea | Singapore and worker-owned firms | China |
| Same, `LS_A` only | none | India, the Nordic countries, the UK and the basic income | Japan, laissez-faire and mutual firms |
| Same, `LS_B` only | Japan, laissez-faire and mutual firms | none | India, the Nordic countries, the UK and the basic income |
| Income more unequal than, both land taxes | China, India, the Nordic countries, South Korea, the UK and worker-owned firms | Germany and the basic income | none |
| Same, `LS_A` only | Brazil, France, Japan and Singapore | laissez-faire and mutual firms | none |
| Same, `LS_B` only | none | Japan and Singapore | Brazil, France and laissez-faire |

One ranking is in no cell because it goes the other way: `LS_B` is less unequal than mutual firms in every setting. `LS_A` and mutual firms produce the same in the main run ($164,300).

- Spending of the poorest tenth: little holds. `LS_B` is higher than laissez-faire and mutual firms; `LS_A` is lower than Brazil's rules. Against the other countries, the basic income and worker-owned firms, both land taxes give less in the main run. A few settings turn that around, mostly those where services are worth little or half of each inheritance is shared out.
- For the poor, the best system in the main run is the one with worker-owned firms and today's US welfare state. It rests on the assumption that sharing profits costs nothing.

**Several doubts at once.** With seven inputs set against the Liability State together (hours still rise, but less), middle income is $66,000 and $68,200, against $64,700 in the United States. Less the value of extra hours it is $57,900 and $60,300, so behind the United States. The poorest tenth has $10,900 and $12,800, against $30,100. With seven set in its favour, middle income is $92,300 and $93,900, against $59,100, and the poorest tenth has $26,300 and $27,800, against $21,500.

## The two land taxes

`LS_B` beats `LS_A` in every setting on income, spending, output, inequality and the poorest tenth. It takes about 88% of all land rent and pays the book's dividend floor, $12,700 per adult with children counted. The fixed 3% takes about 38% and pays $6,300, half the floor. Land alone is not enough for either: the state's costs and the floor come to $17,200 per adult, all land rent to about $12,000. `LS_B` reaches the floor only with the pollution fee; without it the dividend is $8,100.

## One accident larger than insurers can pay

The yearly comparison has no such accidents, and no source says how often they come. A separate run gives what one of them would do in the year it happens. Size is in shares of a year's US output; the Deepwater Horizon spill cost 0.4%, US opioid deaths and addiction about 5% in 2017, the financial crisis of 2007 to 2009 at least 40%. The figures are the change in the middle adult's income that year.

| Size of the claims | US | `LS_A`, cover goes on | `LS_B`, cover goes on | `LS_A`, firms wait 3 months | `LS_B`, firms wait 3 months |
|---|---:|---:|---:|---:|---:|
| 5% | −4% | −2% | −2% | −26% | −26% |
| 10% | −8% | −6% | −6% | −38% | −38% |
| 20% | −15% | −15% | −17% | −44% | −49% |

**What decides this is whether firms may go on working after their insurer fails.** With claims of 10%, the middle adult loses 6% of a year's income under either land tax if they may, and 38% if they must wait three months for a new insurer. In the United States the loss is 8%. The book says both things: a firm may not operate without cover, and cover carries over when an insurer fails. Three months is a guess; one and six were tried too. If cover goes on, the Liability State loses less than the United States from accidents of up to 5%, and at 10% and more it cannot be concluded who loses more: if victims' own health and sick-pay cover rests on the same insurers, the United States loses less. If firms must wait, the Liability State loses more at every size. That assumes that some insurers fail as soon as some of their capital is gone; if none fails before all of it is gone, an accident of 2% stops nobody and the Liability State loses less. If cover goes on, claims are paid in full up to 16% of a year's US output with the 3% tax and 25% with the budget-first tax (12% and 20% if firms must wait, 12% in the United States), because the state's dividend is the last reserve. The book also has a rule that cuts all claims in proportion; it pays 66% of them at 10%.

## How far to trust it

- **Today's levels: partly.** One number per country is fitted (the spread of skills). Then income inequality after taxes comes out within 0.025 on average; guessing the mean of the other countries gives 0.033. Hours worked are a little closer than the guess, and so, barely, is inequality among old people (0.049 against 0.051). Survey poverty is missed (0.052 against 0.040): the model puts the countries in the wrong order. Read every line about the poor and the old with that in mind.
- **Change over time: no.** On held-out years of 9 countries the older model has a mean error of 0.041 in the Gini; repeating the last known value gives 0.040. It does better than that in 3 of 9 countries. Predicting earlier years from the latest one is worse: 0.056 against 0.032, better in 2 of 9. Fitted and predicted figures are listed apart in [output/holdout_tables.md](output/holdout_tables.md).
- **Great wealth: no.** The older model gives the top 1% a wealth share of 4 to 8%; the Federal Reserve series says 23 to 29%. The new model (Phase 9, used for the tables above) starts at 37%, the OECD's figure for 2022, and drifts down to 24% in 40 years. The past series shows no such fall.
- **The project's pass rule AC-2** (income Gini between 0.30 and 0.48, band unchanged, now on after-tax income) covers the two older models only. A random draw counts only if both systems, the Liability State and the United States, are inside the band. In Phase 6 all 50 draws count. In Phase 8 none does, because the United States is above the band every time (the Liability State is inside it every time).
- **V1 to V9** compare small theory models with published results. V1 to V4 pass. V5 to V9 miss some targets: 3 of 6, 3 of 5, 4 of 6, 4 of 6 and 3 of 10 met.
- **The older model (Phase 8): do not quote its rankings.** Its old headline, "wealth", was a fixed $500 million. On middle income it puts the Liability State ahead of the US ($35,800 to $34,000), but only through a narrower spread of wages that has no source. With equal settings the US is ahead ($34,000 to $26,400).

## What the model cannot say

- Whether any system grows faster: growth is the same in all of them.
- How much harm liability prevents. The response is assumed. Ending safety rules does no harm here, which favours the Liability State.
- How often an accident ruins the insurers. The yearly comparison has none, which favours the Liability State if its firms must stop when their insurer fails.
- How many injured people would claim from an injurer's insurer. No source gives it; New Zealand's rates are used.
- What private police, prisons and fire services would cost. The book gives no price. The figures above charge every citizen the same, what the United States spends now. Five of the 28 settings change that: half the cost, twice the cost, nothing, a bill in line with income, or the land tax pays.
- What roads, research and administration are worth. They count as nothing, and only the other countries are taxed for them, not the United States or the Liability State.

Method: [PHASE9.md](PHASE9.md). Open points, failing checks and conflicts with the book: [LANE-NOTES.md](LANE-NOTES.md). Decisions: D43 onward in [../DECISIONS.md](../DECISIONS.md).

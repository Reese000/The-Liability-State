# Phase 9: the model used for the comparison

`comparison_phase9.py` compares systems of rules in a closed economy whose books balance. This page says what it does, what it was checked against, and what it cannot tell. The results are in [RESULTS.md](RESULTS.md).

## Why a new model

Phase 8 could not carry a comparison (D43 to D55 and `LANE-NOTES.md`):

- It pays wages from an outside account of a fixed size. With 200 workers, or 960 steps instead of 480, the account runs dry and incomes collapse.
- Households never spend, and output does not depend on how much people work.
- Tax money is paid out again and also counted as services.
- Each system has its own settings for education and wages, most without a source. Once they are made equal, most of the Liability State's lead disappears.
- Courts pay at once, and three of the Liability State's own switches do nothing.

## What it does

2,000 adults, one step per year, 40 years, in US dollars of 2025 per adult with growth taken out.

1. **People** differ in skill, age, wealth and luck. All systems get the same people and the same luck. Each person who dies is replaced by a young one who inherits.
2. **Output** comes from work, capital and land. People work more or less when taxes, benefits and other income change, with elasticities from published studies.
3. **Everything produced is somebody's income**: wages, business income, land rent, taxes, or the cost of injuries and pollution. All income is spent, saved or taxed. The run stops if a year is off by more than one part in a billion.
4. **Taxes and spending** of the countries are their measured shares of GDP: income tax by income level, VAT, corporate tax, pensions, cash help, and services in kind. The levy closes the budget. A state pension is never less than the country's legal minimum (OECD, *Pensions at a Glance 2025*); the rest of the pension money follows lifetime pay.
5. **Injuries** happen at measured US rates. A legal system decides how many are claimed, how many are paid, what lawyers take, and how much injurers are deterred.
6. **Savings** build up capital. Large differences in wealth come from skill, luck and inheritance.

Every rule is one row in `data/phase9_rules.csv`: 600 rows, of which 265 have a fetched source, 172 are computed from sourced figures, 161 are labelled `assumption`, and 2 come from the book.

## The systems

| Name | Rules |
|---|---|
| `LS_A` | Liability State, fixed 3% land tax on the price of land |
| `LS_B` | Liability State, budget-first rate: the tax is set to pay state costs plus a $10,000 floor per citizen |
| `Mutualist` | `LS_A` with the Mutualist liability rules (the same numbers here) |
| `Georgist_A`, `Georgist_B` | the same two land taxes with US liability law |
| `Laissez_Faire` | minimal state, no dividend, no liability system |
| `UBI_VAT` | US-size basic income paid by a VAT, US liability law |
| `Worker_Coop` | US budget; workers own the income of capital |
| 11 countries | United States, Nordic average, Germany, France, United Kingdom, Japan, South Korea, Singapore, China, India, Brazil |

The book gives both land-tax rules, so both are run. They are not the same system: see RESULTS.md.

**The countries are rules, not places.** "Germany" means US people, US skills and US technology under German taxes, transfers and law. The result does not say how rich Germany is.

## What it measures

The headline is `median_net_income`: what the middle adult has in a year from work, property and the state, after all taxes, with public services counted at cost, plus compensation, less losses from injury. `median_less_effort` takes off the value of extra hours, because more work is not free. The others: consumption, the poorest tenth, poverty against one fixed US line, Gini, wealth of the median adult and the top 1%, output, harm done, and harm left unpaid.

## Checks

`python3 test_phase9.py` (13 code checks, all pass): books balance in all 19 systems, a leak is noticed, the dividend and the pensions add up, switches do something, the result does not depend on hash order.

`python3 validate_phase9.py` compares with measured figures of up to nine countries. One number, the spread of skills, is fitted per country to the market-income Gini. The rest is predicted. The bar is a simple guess (the mean of the other countries).

| Measure | Model error | Simple guess | Result |
|---|---|---|---|
| Gini of disposable income | .025 | .033 | predicted |
| Same, working age | .023 | .026 | predicted |
| Hours worked | .075 | .088 | predicted; the model overstates the differences |
| Same, old people | .049 | .051 | predicted, barely; the model overstates it by .049 on average |
| Survey poverty | .052 | .040 | **missed**, and the order of countries is wrong (correlation -.50) |
| US top 10% wealth share over 40 years | .745 to .635 | stays | **drifts down** |
| US top 1% wealth share over 40 years | .370 to .236 | stays | **drifts down** |

So the model may be used for the income distribution and, with care, for hours and for the old. **It has not earned trust on poverty across countries or on top wealth shares.** Nothing was tuned to remove these misses.

The figures for the old were .096 (missed) before the pension rule was corrected (D62). The old rule used rates that include private company pensions and knew no minimum. The new one takes the public rates and the legal minimum from the OECD tables. Poverty among people 65 and older is now off by 5 points on average instead of 10. Sweden (24% in the model, 9% measured), France (13%, 6%) and Norway (8%, 4%) are still too high (measured: `poverty_survey_old` in `data/phase9_actuals.csv`). Brazil spoils the order of countries: the model has nobody poor there, the measured figure is 19%.

Hours: published elasticities make hours differ more between countries than they do. Six tenths of them fits best (error .043). That factor was found by looking at the answer, so it is a variant (`hours_as_measured`), not the main run.

## Limits that matter for the comparison

**These favour the Liability State:**

- Nobody is harmed by the loss of rules that work before the damage (inspection, licensing, drug approval). Not modelled.
- State spending other than cash, services, defence and order (roads, research, administration) is counted as worth nothing to people. The other countries pay for it in the model. The United States does not: its taxes do not even cover the rest, so nothing is charged and nothing is counted. Variant: `other_state_full`, which changes nothing for the United States.
- Its extra hours are far outside the range the elasticities were measured in, and sit near the cap.
- 85% of businesses are insured (the share of US drivers who are), though the book gives no figure, and in the yearly comparison insurers never fail. One accident too large for them is a separate test, below.
- Land taxation lowers the price of land. The owners' loss appears in wealth, but people do not spend less because of it.
- The hours people work under a land tax assume jobs exist for them.

**These count against it:**

- The run starts with today's fortunes and today's old people. Years 31 to 40 are still partly a transition.
- Freedom, choice between compacts and competition between courts have no value in the numbers.
- Saving does not respond to the net return in the main run. Variant: `saving_responds`.
- Harm by polluters that no law charges today is counted, but not in "harm left unpaid".

**These can go either way:**

- Police, prisons and fire services are private in the book, which gives no price. In the main run every citizen of the systems that live from a land tax (the Liability State, the mutualist and the Georgist ones) pays what these services cost in the United States today, $1,540 a year, and parents pay for their children. In the other systems the state pays. Variants: `police_half` and `police_double` (the services cost half or twice as much), `police_free` (nobody pays, in any system without a real budget), `police_by_income` (the bill grows with income), `police_by_land` (the land tax pays). Whether private police would cost more or less, or protect the poor as well, is not known.
- How many injured people claim and are paid under the Liability State is an assumption: the claim rates of New Zealand, where payment does not depend on proving fault. That number decides the result on unpaid harm. Variants: `claims_full` (the book's promise), `claims_as_us`.
- The share of lost pay covered by the book's unemployment insurance (45%) is a guess.
- What happens to pensions already earned is not in the book. Main run: they end. Variant: `pensions_honoured`.
- US direct taxes include the property tax, and years differ between data sets (2019 to 2024).
- Public services are the same amount for every adult.
- `Worker_Coop` does well because the model assumes that sharing capital income costs nothing in efficiency. That is an assumption, not a finding.

## One accident larger than insurers can pay

`catastrophe_phase9.py` lets one accident happen in year 31 and follows ten years. Its harm is the same number of dollars in every system, from 1% to 20% of a year's US output, and falls on 10% of adults. For scale: the Deepwater Horizon spill cost BP [about $65 billion](https://maritime-executive.com/article/bp-s-deepwater-horizon-costs-reach-65-billion), about 0.4% of a year's US output. The opioid epidemic cost [$1,021 billion in 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC8091480), lost lives included, about 5%.

**Who pays.** What victims get from their own cover (health care, sick pay) is paid in full by others, out of a levy on pay, as in any other year. Claims against the firm at fault are the ones that can fail. In every system the capital of all US property and casualty insurers pays them first: $1,266 billion, or 1.3 times their yearly premiums ([NAIC, 2025](https://content.naic.org/sites/default/files/2025-annual-property-and-casualty-and-title-insurance-industries-analysis-report.pdf)). Then comes a levy of 2% of premiums on insured firms, the usual cap of US guaranty funds. After that the book is not of one mind, so three versions are run:

| Version | After capital and levy | Do firms stop work? | Where the book says so |
|---|---|---|---|
| `waterfall` | the dividend of all citizens, up to all of it | no | `4_Critiques_and_Risks/16_insurer_cascade.md` ("Waterfall layers 4–6 keep policies paying through insurer failure") |
| `waterfall_stop` | the same | yes, for 3 months, if their insurer failed | the danger the same chapter describes ("coverage-as-license means economy-wide operating shutdown") and says the waterfall prevents |
| `proportional` | nobody: every claim is cut | yes, the same | `2_Laws_and_Functions/07_defense_military.md` ("every policy pays a proportional fraction of its face value") |

The United States has the first two payers and no stop.

**What is assumed.** The three months are a guess; 1 and 6 are tried too. After the Australian insurer HIH failed in 2001, finding new cover ["was not a quick process"](https://treasury.gov.au/publication/economic-roundup-issue-1-2015/economic-roundup-issue-1/the-hih-claims-support-scheme/3-aftermath-of-the-hih-collapse) and no page gives a number. Insurers fail in proportion to the capital that is gone. If instead none fails until all capital is gone, an accident of 2% stops nobody. Left out, in every system: reinsurance, catastrophe bonds, money from managers, and help from the government. The book puts the first three between capital and dividend and gives no amounts; each would raise the size that can be paid in full. Whether own cover really holds is not known either. If it rests on the same insurers (test `own_cover_same_insurers`), the United States fails earlier and its middle adult loses less than the Liability State's, so which of the two loses more when nobody stops is open for accidents of 10% and more.

## Running it

```
python3 compare_phase9.py                    28 variants x 20 seeds and 200 random draws (about 30 minutes)
python3 compare_phase9.py --seeds 2 --draws 0 --variants main hours_fixed
python3 catastrophe_phase9.py                one accident larger than insurers can pay (about 1 minute)
python3 breakeven_phase9.py                  where the answer against the US turns over, and all doubts at once
python3 validate_phase9.py
```

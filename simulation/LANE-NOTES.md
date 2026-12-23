# Working notes: making the comparison mean something

Branch `cloud/liability-sim-20261223`. Decisions are in `DECISIONS.md` from D43. Results are in `RESULTS.md`. This file holds ordinary choices, open points, checks that fail, and conflicts between the book and the code.

## Choices
- Adults, not only workers, are the population for income figures. Retirees have no income in Phase 8, so they raise every income Gini there.
- The specification gives the post-fiscal Gini band twice: [0.30, 0.48] in 7.4.2 and 0.30 to 0.45 at line 604. The code uses 7.4.2. It was not changed.
- `requirements.txt` pins only packages the code imports.
- Bug fixes are made whichever system they help. None is chosen by its effect on a ranking.
- The Phase 8 values were not changed to match the sources (D50). The variant `measured` uses the measured ones.
- The countries in Phase 9 are the tax, benefit and court rules of that country on American people and American productivity. "Germany" there means "Americans under German rules".

## Values in Phase 9 that are guesses or that decide a result
All are in `data/phase9_rules.csv` with their range. The sensitivity runs draw every one of them from its range.

| Value | Used | Range | Where it comes from |
|---|---|---|---|
| Share of losses an injured person claims under the Liability State | 0.70 at work, 0.67 elsewhere | 0.25 to 1, 0.35 to 1 | New Zealand's no-fault scheme. The book promises 1. No source measures claims against an injurer's insurer. |
| How much people change their hours when take-home pay changes | 0.3 and 0.26, income effect 0.11, cap 1.328 | cap 1.13 to 1.5 | published estimates. This decides the median income gain. |
| Income an unemployed person gets from mutual aid under the Liability State | 0.45 of the wage for 1 year | 0 to 0.7, 1 to 3 years | a guess. The book makes the cover mandatory and gives no amount. |
| Extra price while insurers form a cartel | 0.14 for 66 months | 0 to 0.233, 44 to 120 months | average cartel overcharge and duration |
| Cost of the Liability State's own government | $3,547 per citizen | $2,811 to $3,927 | US defence and courts, 2025 |
| Fewer injuries when the injurer pays | -0.2% injuries per 1% more of the harm paid | 0 to 0.5 | assumption. No fitting source. Harm avoided is therefore an assumption, not a finding. |
| Price of private police, prisons and fire services | $1,540 per citizen a year | $750 to $2,310 | what the US pays for them today. The book gives no price. |
| Months a firm waits after its insurer has failed | 0 and 3 | 1 and 6 tried | a guess. Used only for one very large accident. |
| Yearly growth | 0.022 | 0.017 to 0.025 | Federal Reserve projection, December 2026. The same in every system, so no system can win or lose by growth. |
| Singapore's state pension | 0.2 of the wage for low earners, 0 for the rest | 0 to 0.1 for average earners | assumption for a means-tested payment |

Slow courts and injurers without money have no rule of their own in Phase 9. They can only lower the share of claims that is paid. The variant `claims_as_us` (the Liability State gets US claims and US deterrence) is the bad case for both. In the main run 15% of firms break the insurance rule (`mandate_compliance`, the share of US drivers without cover), and 49% of the claims against them are paid (`award_paid_in_full`, UK employment awards). Both are proxies.

## Checks that fail, kept as findings
`run_checks.py` runs 46 checks. It marks each of these as known and still exits non-zero.

Code checks:
- `test_money_creation.py`: the wealth effect (0.51%) is below its 1% threshold.
- `test_loan_repayment.py`: outstanding principal is not lower with repayment on.

Checks against real data or a set target:
- `test_china_india_validation.py`: the spread of China's Gini over seeds is above the 0.015 limit. Over 24 seeds the unmodified code also exceeds it (0.0165). The earlier pass came from using only 5 seeds.
- `test_pareto_validation.py`: "Pure_Georgist on frontier" fails (10 of 11).
- `test_final_summary.py`: 8 of 9. The US Gini falls from 0.229 to 0.130; it should rise.
- `validate_montecarlo.py` (AC-2): Phase 8 keeps 0 of 50 draws, Phase 6 keeps 50 of 50.
- `validate_holdout.py`: no better than a naive forecast.
- `validate_top1_share.py`: top-1% wealth share far too low.
- `validate_phase9.py`: 3 of 7 targets missed: poverty in household surveys, and the drift of the top 10% and top 1% wealth shares. Inequality among the old was the fourth until the pension rule was corrected (D62).
- `validate_backtest.py`, `validate_backtest_historical.py`, `validate_kuznets.py` (0 of 21), `validate_laffer.py` (peak at 0.55 to 0.70, band 0.25 to 0.45), `check_backtests_with_mechs.py` (7 of 9; France and India have the wrong trend).
- V5 (3 of 6), V6 (3 of 5), V7 (4 of 6), V8 (4 of 6), V9 (3 of 10).

Not part of `run_checks.py`:
- `simulation/scripts/audit_consistency.py`: 6 of 81 fail. Six terms are missing in the mechanics document: insurance premium, insurance claim, court fee, filing fee, court award, guild dues. Wording only.

## Open points in the older runners
Phase 8 and Phase 9 do not have these faults unless the line says so. Results of the older runners should not be quoted.
- `comparison_phase4.py:106`, `comparison_phase5.py:170` and `comparison_phase6.py:348` skip a wage without a message when the outside account `sys` is empty. Phase 8 did the same until D56.
- Phase 4, Phase 5, `expand_metrics.py` and the `validate_*` scripts with their own loop still compare one month of wages with all transfers ever received (fixed in Phase 6 to 8, D49).
- An accident hits a worker with probability 0.02 a month. That is about 10 times the real rate.
- The import-displacement rate is a yearly rate applied monthly. It is off in Phase 8.
- `src/mechanics/courts.py`: court noise in version 3 has no seed.
- `runner.py` charges the 3% land tax at every step, not once a year.
- The insurance code in `src/` has no 15% limit on market share, no assigned-risk pool and no cartel. Its insurer-failure branch is never reached.
- `run_calibrated_comparison.py` reads `output/system_comparison.json`, which is deleted. Run `run_system_comparison.py` first.
- The country backtests were tuned to the figures they are checked against. Their passes are fits, not predictions.
- The old wellbeing score is 0.665 + 0.15 x freedom + 0.1 x (1 - Gini). It mostly restates its own inputs.

## Open points in Phase 8
- Wages and business returns come from the outside account `sys`. Output does not react to work, and land rent is never anybody's income.
- Two systems on the same seed share the same people, not the same later random events.
- A court case is won with probability `enforcement_quality` squared.
- The Nordic `union_premium` of 1.15 raises every wage and has no source. Its carbon tax is about twice the real one.
- Real VAT is left out for Nordic, Singapore, China and India. China and India use the US minimum wage and health share.
- The US is taxed at a flat rate, Nordic by US-style brackets.
- `wire_lvt_evasion` is off everywhere, so nobody evades the land tax.
- `use_events` is off for four hypothetical systems only.
- These settings are never read: `agricultural_lvt_rate`, `buyer_frequency`, `learning_rate`, `compact_voting`, `foreign_ownership_allowed`, `migration_enabled`, `use_adversarial`, `use_pooled_insurance`, `use_endogenous_tfp`, `use_compacts`. Most of what makes the Liability State different is therefore not in Phase 8.
- `Dual_Compact_LS` gives the same results as `LS_Full`. Count them as one system.

## Limits in the specification not checked
`specs/VALIDATION_FRAMEWORK.md` 7.4.2 also gives a market-income Gini of 0.40 to 0.60, a top-10% wealth share of 30% to 60% and a bottom-tenth to median consumption ratio of at least 0.40. Section 1.3 asks for predictions to be registered before a run. AC-2 names only the first band, so only that one decides which draws are kept.

## Book and code disagree (for Reese)
The chapters were not edited. Each row is a choice only Reese can make.

| Topic | One place says | Another place says | In the simulation |
|---|---|---|---|
| Size of the dividend | "A fixed national amount (e.g., $10K/year)" (`2_Laws_and_Functions/01_economic_architecture.md:44`) | "The Dividend is never a fixed dollar amount" (`4_Critiques_and_Risks/01_fiscal_gap.md:35`) | Phase 9 pays what is left after state costs and reports the gap to $10,000. No rule says who pays the gap. |
| Land-tax rate | "Total Land Value" (`2_Laws_and_Functions/10_taxation.md:38`) | "3% LVT" (`2_Laws_and_Functions/10_taxation.md:143`) | Both are run: LS_A is the fixed 3%, LS_B the budget-first rate. |
| Who carries extra spending | "If government shrinks, taxes drop automatically" (`2_Laws_and_Functions/10_taxation.md:43`) | "reduction in the Citizen Dividend" (`2_Laws_and_Functions/10_taxation.md:46`) | With the formula the tax moves; with a fixed rate the dividend moves. It cannot be both. |
| What is locked | "Total Land Value" (`2_Laws_and_Functions/10_taxation.md:38`) | "constitutionally locked" (`2_Laws_and_Functions/10_taxation.md:45`) | A locked formula lets the rate move; a locked number does not. |
| Tax base | "land rental value" (`2_Laws_and_Functions/01_economic_architecture.md:15`) | "Total Land Value" (`2_Laws_and_Functions/10_taxation.md:38`) | A budget-first rate on the price of land (about 10%) is higher than the yearly rent it is meant to come from (about 5% of the price). |
| How much rent is taken | "100% extraction" (`2_Laws_and_Functions/10_taxation.md:35`) | "100% LVT" (`3_Implementation/04_pilot_programs.md:30`) | Not run. |
| Size of the land base | "~$1.2T/year" (`4_Critiques_and_Risks/01_fiscal_gap.md:16`) | "$100T" (`2_Laws_and_Functions/12_monetary_system.md:86`) | With $1.2T a $10,000 floor for every citizen (about $3.4T) cannot be paid. $100T is two to four times the measured price: $47.3T (main run) or $24.1T (variant). |
| Revenue sources | "no income tax, no corporate tax, no VAT" (`2_Laws_and_Functions/01_economic_architecture.md:11`) | "## Tobin Tax" (`2_Laws_and_Functions/10_taxation.md:235`) | The tax chapter also has an inheritance tax of 50% or more (:178) and a "Taxable Income" column (:291). Phase 9 uses land tax and pollution fees only. |
| Work | "doesn't discourage work or investment" (`2_Laws_and_Functions/01_economic_architecture.md:23`) | "Can survive without working" (`2_Laws_and_Functions/09_social_services.md:36`) | The dividend has the measured income effect on hours, like any unearned income. |
| Pollution fees | "flow into **National Trust**" (`2_Laws_and_Functions/01_economic_architecture.md:35`) | "removing them from the Dividend pool" (`4_Critiques_and_Risks/09_dividend_trap.md:42`) | Phase 9 pays the fees into the dividend, as the first text says. |
| How a victim is paid | "Insurance pays victim immediately" (`1_Ideology/01_core_principles.md:122`) | "files suit (with litigation bond)" (`2_Laws_and_Functions/00_overview.md:82`) | Phase 9 pays in the year of the injury, for the share of losses that people claim. The main run uses New Zealand's claim rates (0.70 at work, 0.67 elsewhere). Full payment is the variant `claims_full`. |
| Access to courts | "Courts enforce full compensation" (`2_Laws_and_Functions/09_social_services.md:51`) | "Litigation Bond" (`4_Critiques_and_Risks/04_justice_access.md:16`) | Same as above. US claim rates are the variant `claims_as_us`. |
| Who picks the court | "Businesses agree to specific courts" (`2_Laws_and_Functions/04_legal_system.md:25`) | "Injured party picks from whitelist" (`2_Laws_and_Functions/04_legal_system.md:211`) | No effect: court bias is not modelled. |
| Loser pays | "100% of the defendant's legal bills" (`2_Laws_and_Functions/05_fraud_prevention.md:21`) | "Asymmetric Loser Pays" (`4_Critiques_and_Risks/07_mitigations.md:59`) | No rule is given for the asymmetric version. |
| Appeals | "competing DRO" (`2_Laws_and_Functions/04_legal_system.md:413`) | "Government courts handle only" (`3_Implementation/01_transition_plan.md:85`) | No effect. |
| Limited liability | "pierced only for knowing negligence" (`1_Ideology/01_core_principles.md:48`) | "Unlimited Personal Liability" (`4_Critiques_and_Risks/02_capital_formation.md:28`) | Phase 9 lets every paid claim reach the victim. The cost of capital under unlimited liability is a variant. |
| Subsidiaries | "Each subsidiary quarantines liability" (`2_Laws_and_Functions/01_economic_architecture.md:123`) | "No limited liability for controlling parties" (`1_Ideology/05_case_study_2008.md:48`) | Not modelled. |
| Coverage limits | "Victims are paid immediately" (`1_Ideology/01_core_principles.md:31`) | "Every insurance policy has coverage limits" (`2_Laws_and_Functions/07_defense_military.md:379`) | The book names no payer above the limit when the injurer has no money. |
| Who can join the assigned-risk pool | "Anyone can get basic coverage" (`4_Critiques_and_Risks/03_insurance_cartel.md:90`) | "denied coverage by 3 insurers" (`2_Laws_and_Functions/07_defense_military.md:439`) | Not modelled. |
| Operating without insurance | "automatic license revocation" (`1_Ideology/01_core_principles.md:53`) | "Grace period before insurance required" (`4_Critiques_and_Risks/03_insurance_cartel.md:130`) | Phase 9 has 85% of firms insured, the share of US drivers who are. |
| When insurers cannot pay | "proportional fraction of its face value" (`2_Laws_and_Functions/07_defense_military.md:381`) | "No layer is skippable" (`4_Critiques_and_Risks/16_insurer_cascade.md:49`) | Both are run in `catastrophe_phase9.py`. No text says how long a firm may work after its insurer has failed, and that decides more than who pays. |
| First owners of land | "Homesteaded" (`5_Future_Ideas/05_theoretical_deep_dives.md:75`) | "one-time land redistribution" (`4_Critiques_and_Risks/15_class_warfare.md:57`) | Phase 9 keeps present ownership and compensates nobody. |
| Refusing a land offer | "**15%** of offer price" (`2_Laws_and_Functions/10_taxation.md:77`) | "20% penalty to refuse" (`4_Critiques_and_Risks/07_mitigations.md:109`) | Not modelled. The patent rules differ the same way (2/03_investment_engine.md:165 against :177). |
| Child dividend | "locked until age 18" (`1_Ideology/02_goals_and_values.md:52`) | "Every child receives dedicated Dividend portion" (`2_Laws_and_Functions/09_social_services.md:122`) | Phase 9 pays children the same amount. It is saved with the parents' wealth and cannot be spent. |
| Risk of a fiscal gap | "Medium" (`4_Critiques_and_Risks/00_overview.md:46`) | "actually close the fiscal gap" (`5_Future_Ideas/04_open_questions.md:17`) | 4/07_mitigations.md:132 calls the remaining risk low. The numbers here agree with the open question. |
| Shares in the market | "Traditional public trading is effectively eliminated" (`2_Laws_and_Functions/02_financial_system.md:17`) | "Index Fund Mutuals" (`4_Critiques_and_Risks/02_capital_formation.md:30`) | Phase 9 lets people save in businesses in every system. |
| Inheritance tax | "High inheritance tax (50%+)" (`2_Laws_and_Functions/10_taxation.md:178`) | "no income tax, no corporate tax, no VAT" (`2_Laws_and_Functions/01_economic_architecture.md:11`) | An inheritance tax is not among the three revenue sources. Phase 9 leaves it out of the main run and shows it as a variant. |
| Moral hazard | "Moral Hazard Eliminated" (`2_Laws_and_Functions/01_economic_architecture.md:112`) | "Every insurance policy has coverage limits" (`2_Laws_and_Functions/07_defense_military.md:379`) | Losses above the limit are not priced, so the incentive is not complete. |
| Full compensation | "Courts enforce full compensation" (`2_Laws_and_Functions/09_social_services.md:51`) | "caps non-economic damages at $500K" (`2_Laws_and_Functions/06_political_structure.md:248`) | No cap in the main run. Payment in full is a variant, not the main run. |
| Landless citizens | "minimum property stake" (`4_Critiques_and_Risks/15_class_warfare.md:57`) | "where >75% of the popul" (`4_Critiques_and_Risks/15_class_warfare.md:69`) | About a third of US households own no home or other land, so the 75% condition is met there. |
| Pensions already promised | "Legacy welfare programs continue during phase-in" (`3_Implementation/00_overview.md:60`) | "Dividend replaces all distinct welfare programs" (`2_Laws_and_Functions/01_economic_architecture.md:167`) | No text says what happens to people who are already retired. Main run: pensions end at once. Variant: earned pensions are paid. |
| Limited liability, third version | "pierced only for knowing negligence" (`1_Ideology/01_core_principles.md:48`) | "if and only if they have zero voting rights" (`2_Laws_and_Functions/02_financial_system.md:55`) | `3_Implementation/02_modern_america.md:112` goes further: nobody is shielded "by corporate structure". Same handling as the row above. |
| Form of inheritance tax | "paid in equity, not forcing asset sales" (`1_Ideology/02_goals_and_values.md:51`) | "no income tax, no corporate tax, no VAT" (`2_Laws_and_Functions/01_economic_architecture.md:11`) | The variant takes a share of the estate, whatever it is made of. |
| Who pays for defence | "Defense" in the land-tax formula (`2_Laws_and_Functions/10_taxation.md:38`) | "constitutional skim of 10% of compact-level LVT revenue" (`2_Laws_and_Functions/06_political_structure.md:318`) | Phase 9 pays measured US defence and court costs ($3,547 per citizen) from the land tax. |
| Police | "Private security + liability" (`3_Implementation/02_modern_america.md:96`) | the land-tax formula names no police (`2_Laws_and_Functions/10_taxation.md:38`) | No price and no payer are given. Main run: every citizen pays the present US cost, $1,540 a year. Variants: nobody pays (`police_free`), the bill grows with income (`police_by_income`), the land tax pays (`police_by_land`). |
| Dividend target | "$5,000+/yr" (`3_Implementation/01_transition_plan.md:202`) | "e.g., $10K/year" (`2_Laws_and_Functions/01_economic_architecture.md:44`) | The floor is $10,000 per citizen. |
| Arithmetic | "75 + 10 = 85" (`2_Laws_and_Functions/12_monetary_system.md:185`) | the table in the same chapter uses land -20% and patents/spectrum -90% | 75% land after an IP crash plus 25% x (1 - 0.9) is 77.5, not 85. Not modelled. |

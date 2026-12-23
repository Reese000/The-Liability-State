# Working notes: making the comparison mean something

Branch `cloud/liability-sim-20261223`. Decisions are in `DECISIONS.md` from D43. This file holds ordinary choices, open points and conflicts between the book and the code.

## Choices
- Adults, not only workers, are the population for income figures. Retirees have no income in the model, so they raise every income Gini.
- The specification gives the post-fiscal Gini band twice: [0.30, 0.48] in 7.4.2 and 0.30 to 0.45 at line 604. The code uses 7.4.2. It was not changed.
- `requirements.txt` pins only packages the code imports.
- Bug fixes are made whichever system they help. None is chosen by its effect on a ranking.

## Checks that fail, kept as findings
- `test_pareto_validation.py`: "Pure_Georgist on frontier" fails.
- `test_china_india_validation.py`: spread of China's Gini over seeds is above the 0.015 limit. Over 24 seeds the unmodified code also exceeds it (0.0165), so the earlier pass came from using only 5 seeds.
- `test_money_creation.py`: the wealth effect (0.51%) is below its 1% threshold.
- `validate_montecarlo.py`, Phase 8: 0 of 50 draws kept.

## Book and code disagree (for Reese)
- The README lists `12_monetary_system.md`; the check in `scripts/validate_new_docs.py` does not find it as expected.

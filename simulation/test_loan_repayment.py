"""Loan repayment and the ledger's loan record.

Checks the ledger's borrow / repay / write_off on small cases, then runs Phase 8 with
lending on: repayment off (nothing repaid), repayment on, a one-month term that forces
arrears, and a very long term that lets almost nothing fall due. Exit code 1 if any check fails.
Run from simulation/:  python -B test_loan_repayment.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import comparison_phase8 as c8
from comparison_phase6 import gen_population
from src.core.ledger import EntityType, LedgerEngine

FAILS: list[str] = []


def check(desc: str, ok: bool) -> None:
    """Print one check and remember a failure."""
    print(("PASS " if ok else "FAIL ") + desc)
    if not ok:
        FAILS.append(desc)


def run(**extra: object) -> dict:
    """Phase 8, US_Style, seed 42, money creation on so that loans are made."""
    cfg = dict(c8.PHASE8_CONFIGS['US_Style'], money_creation_rate=1000.0, **extra)
    w, r, b = gen_population(42)
    return c8.run_phase8(w, r, b, 42, cfg)


def ledger_checks() -> None:
    """borrow / repay / write_off on a two-entity ledger."""
    led = LedgerEngine(step_log=False)
    firm = led.register_entity('firm', EntityType.BUSINESS, initial_cash=10.0)
    bank = led.register_entity('bank', EntityType.SYSTEM, initial_cash=100.0)
    led.transfer('bank', 'firm', 'loan', 50.0)
    led.borrow('firm', 50.0, 'bank')
    check('borrowing leaves both net worths unchanged', firm.net_worth == 10.0 and bank.net_worth == 100.0)
    led.transfer('firm', 'bank', 'loan_repay', 20.0)
    led.repay('firm', 20.0, 'bank')
    led.write_off('firm', 5.0, 'bank')
    check('issued - repaid - written off = outstanding',
          led.loans_issued - led.loans_repaid - led.loans_written_off == led.outstanding() == 25.0)
    check('write-off moves net worth from lender to borrower', firm.net_worth == 15.0 and bank.net_worth == 95.0)
    check('cash is still conserved', led.check_cash_conservation()[0])
    try:
        led.repay('firm', 26.0, 'bank')
        check('repaying more than owed is refused', False)
    except ValueError:
        check('repaying more than owed is refused', True)


def common_checks(name: str, res: dict) -> None:
    """Identity and conservation checks that every Phase 8 run must meet."""
    sl = res['shadow_ledger']
    gap = (res['loan_principal_issued'] - res['loan_principal_repaid']
           - res['loan_principal_written_off'] - res['loan_principal_outstanding'])
    tol = 0.05 + 1e-9 * res['loan_principal_issued']
    check(f'{name}: run completed', res['completed'])
    check(f'{name}: loans were issued', res['loan_principal_issued'] > 0)
    check(f'{name}: issued - repaid - written off = outstanding (gap {gap:.4f})', abs(gap) <= tol)
    check(f"{name}: shadow identity gap {sl['loan_identity_gap']}", abs(sl['loan_identity_gap']) <= tol)
    check(f'{name}: shadow totals match', all(
        abs(sl[f'loans_{k}'] - res[f'loan_principal_{k}']) <= tol
        for k in ('issued', 'repaid', 'written_off', 'outstanding')))
    check(f"{name}: per-business shadow drift {sl['loan_drift_max']}", sl['loan_drift_max'] <= tol)
    check(f'{name}: no flow violations, no cash drift',
          res['flow_violations'] == 0 and sl['drift_steps'] == 0 and sl['conservation_fail_steps'] == 0)


KEYS = ('loan_principal_issued', 'loan_principal_repaid', 'loan_principal_outstanding',
        'loan_interest_paid', 'loan_arrears_principal', 'loan_arrears_interest',
        'loan_missed_payments', 'loan_defaults', 'wealth', 'net_worth')

ledger_checks()
runs = {'off': run(), 'on': run(loan_repayment=True),
        'on, 1-month term': run(loan_repayment=True, loan_term_months=1),
        'on, 100000-month term': run(loan_repayment=True, loan_term_months=100_000)}
for label, result in runs.items():
    print(f'\n[{label}] ' + ', '.join(f'{k}={result[k]}' for k in KEYS))
    common_checks(label, result)
off, on, short, long = runs.values()
for label, r in list(runs.items())[1:]:
    tol = 0.05 + 1e-9 * r['loan_principal_issued']
    check(f'{label}: outstanding = overdue + not yet due',
          abs(r['loan_principal_outstanding'] - r['loan_arrears_principal']
              - r['loan_principal_not_yet_due']) <= tol)
    check(f'{label}: interest charged = paid + unpaid',
          abs(r['loan_interest_charged'] - r['loan_interest_paid'] - r['loan_arrears_interest']) <= tol)
# Each month at most 1/term of the principal issued falls due, so repaid <= issued * months / term.
check('100000-month term: no more repaid than has fallen due',
      long['loan_principal_repaid'] <= long['loan_principal_issued'] * c8.STEPS / 100_000 + 0.05)
check('1-month term: defaults are counted',
      0 < short['loan_defaults'] <= short['loan_missed_payments'])
check('switch off: nothing repaid, no interest, no arrears',
      off['loan_principal_repaid'] == off['loan_interest_paid'] == off['loan_missed_payments'] == 0
      and off['loan_principal_outstanding'] == off['loan_principal_issued'])
check('switch on: principal and interest are paid', on['loan_principal_repaid'] > 0 and on['loan_interest_paid'] > 0)
# Fails as of writing: repaid money returns to the bank and is lent again, so far more is
# issued with repayment on. Kept as written; it is a result, not a bookkeeping error.
check('switch on: less principal outstanding than with it off',
      on['loan_principal_outstanding'] < off['loan_principal_outstanding'])
check('arrears are no larger than the principal owed',
      all(r['loan_arrears_principal'] <= r['loan_principal_outstanding'] + 0.05 for r in runs.values()))
check('1-month term: missed payments are counted and arrears stay owed',
      short['loan_missed_payments'] > 0 and short['loan_arrears_principal'] + short['loan_arrears_interest'] > 0)

print(f'\n{len(FAILS)} failed')
sys.exit(1 if FAILS else 0)

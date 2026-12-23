#!/usr/bin/env python3
"""Run every check of the simulation with one command.

    python3 run_checks.py                 all checks
    python3 run_checks.py --quick         the code checks only (about a minute)
    python3 run_checks.py --only holdout top1_share

Two kinds of check:
  code    the programs do what they say: money is conserved, invariants hold,
          a mechanism does something when it is switched on, every parameter
          has a row in data/parameter_sources.csv.
  target  the model agrees with something outside it: a theory result (V1 to
          V9), a country's history, a band from specs/VALIDATION_FRAMEWORK.md.

Exit code: 1 if a code check fails or any check crashes or runs out of time,
2 if only targets are missed, 0 if everything passes.

A failure that is already written down in LANE-NOTES.md is marked "known" in
the list. It still counts as a failure and still changes the exit code.
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, NamedTuple, Tuple

HERE = Path(__file__).resolve().parent


class Check(NamedTuple):
    name: str
    kind: str                    # 'code' or 'target'
    command: Tuple[str, ...]     # relative to this directory
    known: str = ''              # why it fails today, when it does
    timeout: int = 900


def _c(name: str, *args: str, known: str = '', kind: str = 'code') -> Check:
    return Check(Path(name).stem, kind, (name, *args), known)


def _t(name: str, *args: str, known: str = '') -> Check:
    return _c(name, *args, known=known, kind='target')


CHECKS: List[Check] = [
    # Accounting and invariants
    _c('test_invariants.py'),
    _c('test_invariants_phase6.py'),
    _c('test_cash_conservation.py'),
    _c('test_flow_conservation.py'),
    _c('test_money_creation_rates.py'),
    _c('test_money_creation.py', known='wealth effect below its own 1% threshold'),
    _c('test_injury_claims.py'),
    _c('test_phase9.py'),
    _c('test_loan_repayment.py',
       known='outstanding principal is not lower with repayment on'),
    _c('check_parameter_sources.py'),
    # Mechanisms
    _c('test_harberger_bridge.py'),
    _c('test_missing_mechanisms.py'),
    _c('test_new_inequality.py'),
    _c('test_phase6_externalities.py'),
    _c('test_reinvest_full.py'),
    _c('test_iter1.py'),
    _c('test_calibration_mapping.py'),
    _c('test_import_displacement.py'),
    _c('test_phase4_dynamics.py'),
    _c('validate_elasticities.py'),
    _c('validate_new_models.py'),
    _c('validate_stress.py'),                # fails when a run crashes or gives no number
    _c('validate_intergen.py'),
    # V1 to V9: the project's rules against published theory results
    _t('validation/v1_adverse_selection.py'),
    _t('validation/v2_lvt_efficiency.py'),
    _t('validation/v3_tort_deterrence.py'),
    _t('validation/v4_harberger.py'),
    _t('validation/v5_dividend.py', known='3 of 6 targets met'),
    _t('validation/v6_insurance_solvency.py', known='3 of 5 targets met'),
    _t('validation/v7_fraud_stack.py', known='4 of 6 targets met'),
    _t('validation/v8_court_throughput.py', known='4 of 6 targets met'),
    _t('validation/v9_guild_power.py', known='3 of 10 targets met'),
    # History. The fitted ones say how well the model was tuned, not how well
    # it predicts; validate_holdout.py is the test of prediction.
    _t('run_all_backtests.py'),
    _t('test_iter5_final.py'),
    _t('check_backtests_with_mechs.py', known='7 of 9 trends'),
    _t('validate_backtest.py', known='misses its own targets'),
    _t('validate_backtest_historical.py', known='misses its own targets'),
    _t('test_final_summary.py', known='United States trend has the wrong sign'),
    _t('test_china_india_validation.py',
       known='spread of the China Gini over seeds is above its limit'),
    _t('validate_kuznets.py', known='0 of 21'),
    _t('validate_laffer.py', known='misses its own targets'),
    _t('test_pareto_validation.py', known='10 of 11'),
    _t('validate_montecarlo.py',
       known='AC-2: Phase 8 keeps no draw inside the income Gini band'),
    _t('validate_holdout.py', known='no better than a naive forecast'),
    _t('validate_top1_share.py', known='top-1% wealth share far too low'),
    _t('validate_phase9.py',
       known='old people come out too unequal, survey poverty is wrong, wealth shares drift down'),
]

# Scripts with a test's name that are not in the list, and why.
LEFT_OUT = {
    'validate_100.py': 'checks the wording of 100_improvements.md, not the model',
    'validate_sensitivity.py': 'a study with no pass mark; see regenerate_output.py',
}


def unlisted() -> List[str]:
    """Test scripts that no check runs and that LEFT_OUT does not explain."""
    listed = {c.command[0] for c in CHECKS} | set(LEFT_OUT)
    listed |= {p.name for p in HERE.glob('validate_*_backtest.py')}  # run_all_backtests
    listed.add('validate_backtest_us_fix.py')                        # run_all_backtests
    found = [p.name for pattern in ('test_*.py', 'validate_*.py')
             for p in HERE.glob(pattern)]
    return sorted(set(found) - listed)


def run_one(check: Check) -> Tuple[Check, str, float, str]:
    """Run one check; return it with its status, seconds and last lines."""
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
               MKL_NUM_THREADS='1', PYTHONPATH=str(HERE))
    env.setdefault('PYTHONHASHSEED', '0')
    start = time.time()
    try:
        done = subprocess.run([sys.executable, *check.command], cwd=HERE, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, timeout=check.timeout)
    except subprocess.TimeoutExpired:
        return check, 'timeout', time.time() - start, ''
    seconds = time.time() - start
    output = done.stdout.strip()
    if done.returncode == 0:
        status = 'pass'
    elif done.returncode < 0 or 'Traceback (most recent call last)' in output:
        status = 'crash'
    else:
        status = 'fail'
    return check, status, seconds, '\n'.join(output.splitlines()[-15:])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    parser.add_argument('--quick', action='store_true', help='code checks only')
    parser.add_argument('--only', nargs='+', metavar='NAME',
                        help='run checks whose name contains one of these words')
    parser.add_argument('--verbose', action='store_true',
                        help='show the last lines of every failing check')
    args = parser.parse_args()

    chosen = [c for c in CHECKS
              if (not args.quick or c.kind == 'code')
              and (not args.only or any(word in c.name for word in args.only))]
    if not chosen:
        print('No check matches.')
        return 1
    if unlisted():
        print('Add to CHECKS or explain in LEFT_OUT: ' + ', '.join(unlisted()))
        return 1

    results = []
    with ThreadPoolExecutor(args.jobs) as pool:
        for check, status, seconds, tail in pool.map(run_one, chosen):
            note = ''
            if status != 'pass':
                note = f'known: {check.known}' if check.known and status == 'fail' else 'NEW'
            elif check.known:
                note = f'passes now; was listed as: {check.known}'
            print(f'{status:8}{check.kind:8}{check.name:34}{seconds:6.0f}s  {note}', flush=True)
            if tail and status != 'pass' and (args.verbose or note == 'NEW'):
                print('    ' + tail.replace('\n', '\n    '), flush=True)
            results.append((check, status, note))

    broken = [c.name for c, s, _ in results
              if s in ('crash', 'timeout') or (s == 'fail' and c.kind == 'code')]
    missed = [c.name for c, s, _ in results if s == 'fail' and c.kind == 'target']
    new = [c.name for c, s, n in results if n == 'NEW']
    print(f'\n{len(results)} checks: {len(results) - len(broken) - len(missed)} pass, '
          f'{len(broken)} code failures, {len(missed)} targets missed')
    if broken:
        print('Code failures: ' + ', '.join(broken))
    if missed:
        print('Targets missed: ' + ', '.join(missed))
    if new:
        print('Not seen before: ' + ', '.join(new))
    return 1 if broken else 2 if missed else 0


if __name__ == '__main__':
    sys.exit(main())

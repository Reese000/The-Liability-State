#!/usr/bin/env python3
"""Invariants that must hold for every system and seed, in Phase 4 and Phase 8.
(Phase 6 has its own file, test_invariants_phase6.py.)

Phase 4: total wealth >= 0, Gini in [0, 1], min <= mean <= max, dividend >= 0,
         all 480 steps run, mean wealth > 0, result keys present.
Phase 8: the same, and also
         money conservation: the balance change of every step equals the declared
           external credits (flow_violations == 0), and the shadow ledger agrees;
         no run was cut short (completed, run_error);
         every household cash flow has a class (unclassified_flows is empty);
         harm shares and income Ginis in [0, 1]; finite headline metric;
         the same seed gives the same result twice.

Usage: python test_invariants.py [--system LS_Full] [--seed 42] [--jobs 3]
Importing this file runs nothing.
"""
import argparse, copy, logging, math, multiprocessing as mp, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

import comparison_phase4 as p4
import comparison_phase8 as p8

KEYS = ('name', 'wealth', 'gini', 'w_mean', 'w_min', 'w_max', 'div', 'steps')


def common(r):
    yield 'total wealth >= 0', r['wealth'] >= 0, r['wealth']
    yield 'Gini in [0,1]', 0 <= r['gini'] <= 1, r['gini']
    yield 'min <= mean <= max', r['w_min'] <= r['w_mean'] <= r['w_max'], (r['w_min'], r['w_mean'], r['w_max'])
    yield 'dividend >= 0', r['div'] >= 0, r['div']
    yield 'steps == 480', r['steps'] == 480, r['steps']
    yield 'mean wealth > 0', r['w_mean'] > 0, r['w_mean']
    for k in KEYS:
        yield f'has key {k}', k in r, ''


def phase8_only(r):
    yield 'run completed', r['completed'] and r['run_error'] is None, r['run_error']
    yield 'money conserved each step', r['flow_violations'] == 0, (r['flow_violations'], r['flow_residual_max'])
    sh = r['shadow_ledger']
    yield 'shadow ledger agrees', sh['drift_steps'] == 0 and sh['conservation_fail_steps'] == 0, sh
    yield 'every household flow classified', not r['unclassified_flows'], r['unclassified_flows']
    yield 'headline finite', math.isfinite(r['median_net_income']), r['median_net_income']
    for k in ('gini_market_income', 'gini_post_fiscal_income', 'gini_final_income',
              'harm_uncompensated_share', 'poverty_share', 'net_worth_top1_share'):
        yield f'{k} in [0,1]', 0 <= r[k] <= 1, r[k]


def job(a):
    phase, system, seed = a
    logging.disable(logging.CRITICAL)
    if phase == 4:
        r = p4.run_phase4(*copy.deepcopy(p4.gen_population(seed)), seed, p4.SYSTEM_CONFIGS[system])
        checks = list(common(r))
    else:
        r = p8.run_phase8(*p8.gen_population(seed), seed, p8.PHASE8_CONFIGS[system])
        checks = list(common(r)) + list(phase8_only(r))
        if system in ('LS_Full', 'US_Style'):
            again = p8.run_phase8(*p8.gen_population(seed), seed, p8.PHASE8_CONFIGS[system])
            checks.append(('same seed, same result', repr(r) == repr(again), ''))
    return a, [(n, bool(ok), str(d)) for n, ok, d in checks]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--system')
    ap.add_argument('--seed', type=int)
    ap.add_argument('--jobs', type=int, default=3)
    a = ap.parse_args(argv)
    seeds = [a.seed] if a.seed is not None else [42, 43, 44]
    jobs = [(ph, s, sd) for ph, cfgs in ((8, p8.PHASE8_CONFIGS), (4, p4.SYSTEM_CONFIGS))
            for s in cfgs if a.system in (None, s) for sd in seeds]
    if not jobs:
        print(f'Unknown system: {a.system}')
        return 1
    total = failed = 0
    with mp.Pool(a.jobs) as pool:
        for (ph, s, sd), checks in pool.imap(job, jobs, chunksize=1):
            for name, ok, detail in checks:
                total += 1
                if not ok:
                    failed += 1
                    print(f'  FAIL Phase {ph} {s} seed {sd}: {name} {detail}')
    print(f'{total - failed}/{total} invariants passed over {len(jobs)} runs')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())

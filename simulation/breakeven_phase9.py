#!/usr/bin/env python3
"""Where the comparison with the United States turns over.

    python3 breakeven_phase9.py [--seeds 5] [--jobs 1] [--out output/breakeven_phase9.json]

compare_phase9.py shows that two inputs decide most answers: how much people change their hours
when taxes and dividends change, and what public services are worth to the people who get them.
This script moves each of them from nothing to the full value of the main run, and says at which
share the Liability State stops being ahead (or starts to be). A share is a straight-line
interpolation between two steps of the scan, of the mean over the seeds.

It also runs all doubts at once: the variants of compare_phase9.py that count against the
Liability State together, and those that count for it together. The variants change one thing at a
time, so they cannot show what several doubts do together.
"""
import argparse
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import compare_phase9 as C
import comparison_phase9 as M
import numpy as np

STEPS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.6, 0.8, 1.0)
HOURS = ('hours_elasticity_intensive', 'hours_elasticity_extensive', 'income_effect')
SCANS = {'hours_response': 'share of the published response of hours to taxes and other income',
         'service_value': 'worth of public services as a share of their cost'}
JOINT = {
    'against': ('hours_as_measured', 'claims_as_us', 'open_capital_liability', 'rich_return', 'land_low',
                'other_state_full', 'cartel'),
    'for': ('hours_high', 'services_half', 'claims_full', 'saving_responds', 'land_price_fixed', 'pensions_honoured',
            'police_free'),
}
RIVALS = ('US', 'Nordic', 'Singapore', 'UBI_VAT')
SHOW = ('median_net_income', 'median_less_effort', 'median_consumption', 'bottom_tenth', 'consumption_tenth',
        'poverty_absolute', 'poverty_consumption', 'gini_net', 'output')


def job(args):
    scan, step, seed, base = args
    if scan == 'hours_response':
        changes, opts = {(p, 'all'): base[p] * step for p in HOURS}, {}
    else:
        changes, opts = {}, {'service_value': step}
    _, res = C.run_seed((seed, changes, opts, None, (*C.OURS, 'US'), (1,)))
    return {s: {k: res[s][k][1] for k in (*SHOW, 'hours')} for s in res}


def joint_job(args):
    name, seed = args
    changes, opts = {}, {}
    for v in JOINT[name]:
        changes.update(C.resolve(C.VARIANTS[v][0], C.ranges())); opts.update(C.VARIANTS[v][1])
    _, res = C.run_seed((seed, changes, opts, None, (*C.OURS, *RIVALS), (1,)))
    return {s: {k: res[s][k][1] for k in (*C.OUTCOMES, 'hours')} for s in res}


def crossings(steps, gaps):
    """The steps at which a gap changes sign, in rising order. A gap of exactly nothing is passed over."""
    p = [(s, g) for s, g in zip(steps, gaps) if g]
    return [round(a + (b - a) * x / (x - y), 3) for (a, x), (b, y) in zip(p, p[1:]) if x * y < 0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seeds', type=int, default=5); ap.add_argument('--jobs', type=int, default=1)
    ap.add_argument('--out', default=os.path.join(M.HERE, 'output', 'breakeven_phase9.json'))
    a = ap.parse_args()
    with open(M.RULES, newline='') as f:
        base = {r['param']: float(r['value']) for r in csv.DictReader(f) if r['param'] in HOURS and r['scope'] == 'all'}
    work = [(scan, step, seed, base) for scan in SCANS for step in STEPS for seed in range(1, a.seeds + 1)]
    with ProcessPoolExecutor(a.jobs) as ex:
        done = dict(zip([w[:3] for w in work], ex.map(job, work)))
        cases = [(name, seed) for name in JOINT for seed in range(1, a.seeds + 1)]
        joint = dict(zip(cases, ex.map(joint_job, cases)))
    out = {'seeds': a.seeds, 'years': '31-40', 'steps': STEPS, 'scans': {}, 'joint': {}}
    for scan, what in SCANS.items():
        mean = {s: {k: [C.sig(np.mean([done[scan, st, sd][s][k] for sd in range(1, a.seeds + 1)])) for st in STEPS]
                    for k in (*SHOW, 'hours')} for s in (*C.OURS, 'US')}
        ahead = {s: {k: crossings(STEPS, [C.OUTCOMES[k] * (x - y) for x, y in zip(mean[s][k], mean['US'][k])])
                     for k in SHOW} for s in C.OURS}
        better = {s: {k: [bool(C.OUTCOMES[k] * (x - y) > 0) for x, y in zip(mean[s][k], mean['US'][k])] for k in SHOW}
                  for s in C.OURS}
        out['scans'][scan] = {'what': what, 'means': mean, 'turns_over_at': ahead, 'better_than_US': better}
        print(f'\n{scan}: {what}')
        print('%-22s %-34s %s' % ('', 'ahead of the US at', 'turns over at'))
        for s in C.OURS:
            for k in SHOW:
                where = ' '.join(f'{st:g}' for st, ok in zip(STEPS, better[s][k]) if ok) or 'none'
                print('%-5s%-20s %-34s %s' % (s, k, where, ahead[s][k] or 'never'))
    for name, parts in JOINT.items():
        runs = [joint[name, sd] for sd in range(1, a.seeds + 1)]
        mean = {s: {k: C.sig(np.mean([r[s][k] for r in runs])) for k in runs[0][s]} for s in runs[0]}
        share = {f'{s} vs {x}': {k: round(float(np.mean([C.OUTCOMES[k] * (r[s][k] - r[x][k]) > 0 for r in runs])), 3)
                                 for k in C.OUTCOMES} for s in C.OURS for x in RIVALS}
        out['joint'][name] = {'variants': parts, 'means': mean, 'share_of_seeds_better': share}
        print(f'\nall doubts {name} the Liability State at once: ' + ', '.join(parts))
        print('%-10s' % '' + ' '.join('%14s' % k[:14] for k in SHOW))
        for s in mean:
            print('%-10s' % s + ' '.join(('%14.0f' if mean[s][k] > 10 else '%14.3f') % mean[s][k] for k in SHOW))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(out, f, indent=1, sort_keys=True); f.write('\n')
    print('\nwritten to', os.path.relpath(a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Does Phase 9 predict countries it was not fitted to?

    python3 validate_phase9.py [--seeds 6] [--jobs 4] [--out output/validate_phase9.json]

For each of ten countries the model gets that country's own taxes, benefits, services and
share of old people, plus one fitted number: the spread of earnings that gives its measured
Gini of market income at working age. Everything else stays at the US value. It then
predicts five figures it has not seen (data/phase9_actuals.csv): the Gini of disposable
income for all, for working age and for the old, the poverty rate, and hours worked.

The rule, written before the first run: a measure counts as predicted if the mean error over
the nine countries other than the US is smaller than the error of a guess that uses no model:
  Ginis    the country's own market Gini times the mean ratio of the other countries
  poverty  the mean of the other countries
  hours    the mean of the other countries
The US row is shown but not counted: its hours are 1 by construction.

A last check looks at drift. The US starts with the measured wealth shares of 2022. After 40
years without a change of rules the shares of the top 10% and top 1% should still be within
5 points of the start.

Exit code: 0 = every measure predicted and no drift, 2 = a target is missed, 1 = crash.
"""
import argparse
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import comparison_phase9 as M
import numpy as np

ACTUALS = os.path.join(M.HERE, 'data', 'phase9_actuals.csv')
COUNTRIES = ('US', 'Sweden', 'Denmark', 'Norway', 'UK', 'Germany', 'France', 'Japan', 'South Korea', 'Brazil')
MEASURES = ('gini_disposable', 'gini_disposable_working', 'gini_disposable_old', 'poverty_survey', 'hours')
DRIFT = 0.05


def actuals():
    out = {}
    with open(ACTUALS, newline='') as f:
        for r in csv.DictReader(f):
            out.setdefault(r['measure'], {})[r['country']] = float(r['value'])
    us = out['hours']['US']
    out['hours'] = {c: h / us for c, h in out['hours'].items()}
    return out


def predict(job):
    country, seeds = job
    R = M.Rules(); old = R('old_share', country); spec = dict(budget=country, harm=country)
    sigma = M.fit_sigma(R, range(900, 904), country, own_people=True, old_share=old)
    got = [M.Economy(R, M.Panel(s, R, sigma, old, years=1), spec, dict(saving_scale=1.0), own_people=True).step(0) for s in seeds]
    return country, dict(sigma=sigma, **{m: float(np.mean([g[m] for g in got])) for m in MEASURES})


def drift(seeds):
    """US wealth shares in the first and the last year."""
    R = M.Rules(); cal = M.fit(R)
    runs = [M.Economy(R, M.Panel(s, R, cal['sigma']), 'US', cal).run() for s in seeds]
    return {k: [float(np.mean([r[k][y] for r in runs])) for y in (0, -1)] for k in ('top10_wealth', 'top1_wealth')}


def guesses(act, measure):
    """The guess without a model for each country, from the other countries only."""
    a = act[measure]
    if not measure.startswith('gini'):
        return {c: float(np.mean([a[o] for o in COUNTRIES if o != c])) for c in COUNTRIES}
    market = {c: M.Rules()('gini_market_working', c) for c in COUNTRIES}
    return {c: market[c] * float(np.mean([a[o] / market[o] for o in COUNTRIES if o != c])) for c in COUNTRIES}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--seeds', type=int, default=6); ap.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    ap.add_argument('--out', default=os.path.join(M.HERE, 'output', 'validate_phase9.json'))
    a = ap.parse_args()
    act, seeds = actuals(), range(1, a.seeds + 1)
    with ProcessPoolExecutor(a.jobs) as ex:
        later = ex.submit(drift, seeds)
        got = dict(ex.map(predict, [(c, seeds) for c in COUNTRIES])); moved = later.result()
    table, missed = {}, []
    for m in MEASURES:
        guess = guesses(act, m); others = [c for c in COUNTRIES if c != 'US']
        rows = {c: dict(measured=act[m][c], model=round(got[c][m], 4), guess=round(guess[c], 4)) for c in COUNTRIES}
        err = {k: float(np.mean([abs(rows[c][k] - act[m][c]) for c in others])) for k in ('model', 'guess')}
        bias = float(np.mean([rows[c]['model'] - act[m][c] for c in others]))
        order = float(np.corrcoef([rows[c]['model'] for c in others], [act[m][c] for c in others])[0, 1])
        ok = err['model'] < err['guess']; missed += [] if ok else [m]
        table[m] = dict(countries=rows, mean_error=round(err['model'], 4), mean_error_guess=round(err['guess'], 4),
                        bias=round(bias, 4), correlation=round(order, 3), predicted=ok)
        print('%-24s error %.3f, guess %.3f, bias %+.3f, correlation %+.2f  %s' % (
            m, err['model'], err['guess'], bias, order, 'predicted' if ok else 'MISSED'))
        print('    ' + '  '.join('%s %.2f/%.2f' % (c, rows[c]['model'], rows[c]['measured']) for c in COUNTRIES))
    for k, (first, last) in moved.items():
        ok = abs(last - first) <= DRIFT; missed += [] if ok else [k]
        print('%-24s year 1 %.3f, year 40 %.3f  %s' % (k + ' (US)', first, last, 'steady' if ok else 'DRIFTS'))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(dict(seeds=a.seeds, fitted={c: round(got[c]['sigma'], 4) for c in COUNTRIES}, measures=table,
                       us_wealth_shares={k: [round(x, 4) for x in v] for k, v in moved.items()}, missed=missed), f, indent=1, sort_keys=True)
        f.write('\n')
    print('%d of %d targets missed' % (len(missed), len(MEASURES) + len(moved)))
    return 2 if missed else 0


if __name__ == '__main__':
    sys.exit(main())

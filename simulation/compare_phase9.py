#!/usr/bin/env python3
"""Compare the Phase 9 systems on the same people and the same luck.

    python3 compare_phase9.py                          all variants, 20 seeds, 200 random draws
    python3 compare_phase9.py --seeds 4 --draws 0 --variants main hours_none

Every seed gives all systems one Panel (comparison_phase9.Panel): the same 2,000 adults with
the same skills, jobs, accidents, heirs and luck in every year. Only the rules differ.

Each variant changes one doubtful input, fits the two free numbers to the US again (see
comparison_phase9.fit) and reruns every system. 'random' changes all doubtful inputs at once:
one position between the lowest and the highest value of every parameter that has a range.

For each pair of systems and each outcome the output gives the share of seeds in which the
first system is better. A ranking
    holds   the same side wins at least 95% of the seeds in every variant
    flips   one side wins at least 95% in one variant and the other side in another
    open    anything else.
The seeds vary people and luck. The variants vary what we do not know about the inputs. Neither
covers what the model leaves out (PHASE9.md, "Limits").

Exit code: 0 = all runs completed, 1 = a run failed.
"""
import argparse
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import comparison_phase9 as M   # sets OPENBLAS_NUM_THREADS before numpy is loaded
import numpy as np

HOLD = 0.95
OUT = os.path.join(M.HERE, 'output', 'compare_phase9.json')
OURS = ('LS_A', 'LS_B')

# outcome: +1 if more is better, -1 if less is better
OUTCOMES = dict(median_net_income=1, median_less_effort=1, median_consumption=1, bottom_tenth=1,
                consumption_tenth=1, poverty_absolute=-1, poverty_consumption=-1, gini_net=-1,
                median_wealth=1, top1_wealth=-1, output=1, harm_uncompensated=-1, harm_caused=-1)
ALSO = ('poverty_old', 'poverty_consumption_old', 'mean_net_income', 'mean_less_harm', 'hours', 'capital_output',
        'top10_wealth', 'revenue_share', 'services', 'other_state_spending', 'dividend', 'land_tax', 'pollution_fee',
        'rent', 'floor_shortfall', 'state_costs_unpaid', 'land_price', 'levy', 'gini_disposable')

# name: (changes to the rules table, switches, what it asks)
VARIANTS = {
    'main': ({}, {}, 'every input at its main value'),
    'services_half': ({}, dict(service_value=0.5), 'public services are worth half their cost'),
    'services_nothing': ({}, dict(service_value=0.0), 'public services are worth nothing'),
    'other_state_full': ({}, dict(other_value=1.0), 'all other state spending is worth its cost'),
    'hours_fixed': ({('hours_elasticity_intensive', 'all'): 0, ('hours_elasticity_extensive', 'all'): 0,
                     ('income_effect', 'all'): 0}, {}, 'taxes and benefits do not change hours'),
    'hours_low': ({('hours_elasticity_extensive', 'all'): 0.14, ('hours_cap', 'all'): 1.13}, {},
                  'hours respond less and never pass those of China'),
    'hours_high': ({('hours_elasticity_intensive', 'all'): 0.38, ('hours_cap', 'all'): 1.5}, {},
                   'hours respond more and may pass every measured country'),
    'saving_responds': ({}, dict(saving_elasticity=0.5), 'people save more when the net return is higher'),
    'open_capital': ({}, dict(open_capital=True), 'capital moves to where owners keep most'),
    'open_capital_liability': ({('liability_cost_of_capital', 'all'): 0.02}, dict(open_capital=True),
                               'the same, and unlimited liability costs owners 2 points a year'),
    'land_low': ({('land_value_per_adult', 'all'): 'low'}, {}, 'land is worth the lower published total'),
    'land_price_fixed': ({}, dict(land_capitalised=False), 'a land tax does not lower land prices'),
    'claims_as_us': ({}, dict(ls_harm='US'), 'the Liability State gets US claims and US deterrence'),
    'full_harm': ({}, dict(full_harm=True), 'awards also pay for lost quality of life'),
    'no_pollution_fee': ({}, dict(price_pollution=False), 'the Liability State does not charge polluters'),
    'ls_costs_high': ({('state_cost_per_citizen', 'LS'): 'high'}, {}, 'defence and courts cost more'),
    'police_free': ({}, dict(security='nobody'), 'nobody pays for police, prisons and fire services in the systems without a real budget'),
    'police_half': ({('security_per_citizen', 'LS'): 'low'}, {}, 'private police cost about half of what they cost in the US'),
    'police_double': ({('security_per_citizen', 'LS'): 'high'}, {}, 'private police cost twice as much as in the US'),
    'police_by_income': ({}, dict(security='income'), 'people pay for private police in proportion to their income'),
    'police_by_land': ({}, dict(security='state'), 'the land tax pays for police, prisons and fire services'),
    'hours_as_measured': ({('hours_elasticity_intensive', 'all'): 0.18, ('hours_elasticity_extensive', 'all'): 0.156}, {},
                          'hours respond 0.6 times as much, which fits the hours of nine countries best'),
    'claims_full': ({(p, s): 1 for p in ('fault_paid_work', 'fault_paid_other') for s in ('LS', 'Mutualist')}, {},
                    'every injury caused by somebody is paid for, as the book promises'),
    'cartel': ({}, dict(cartel=True), 'insurers collude in the first years'),
    'no_unemployment_cover': ({}, dict(unemployment_cover=False), 'no compulsory cover against losing a job'),
    'pensions_honoured': ({}, dict(pensions_honoured=True), 'land-tax systems pay the pensions earned before the start'),
    'rich_return': ({}, dict(rich_return=True), 'large fortunes earn more than small ones'),
    'inheritance_tax': ({}, dict(inheritance_tax=0.5), 'half of each estate is handed out equally, as one chapter says'),
}


def ranges():
    """{param: [(scope, low, high)]} for every parameter with a range."""
    out = {}
    with open(M.RULES, newline='') as f:
        for r in csv.DictReader(f):
            if r['low'] or r['high']:
                v = float(r['value'])
                out.setdefault(r['param'], []).append((r['scope'], float(r['low'] or v), float(r['high'] or v)))
    return out


def resolve(changes, table):
    """Replace 'low' and 'high' by the numbers in the table."""
    out = {}
    for (param, scope), v in changes.items():
        if v in ('low', 'high'):
            low, high = next((a, b) for s, a, b in table[param] if s == scope)
            v = low if v == 'low' else high
        out[param, scope] = v
    return out


def random_changes(draw, table):
    """One position per parameter, used for every country, so that a doubt moves them together."""
    u = np.random.RandomState([draw, 777]).random_sample(len(table))
    return {(p, scope): low + x * (high - low) for p, x in zip(sorted(table), u) for scope, low, high in table[p]}


def run_seed(job):
    """All systems on one seed. Returns {system: {outcome: [years 1-10, years 31-40]}}."""
    seed, changes, opts, cal, systems, fit_seeds = job
    rules = M.Rules(changes=changes)
    cal = cal or M.fit(rules, opts, fit_seeds)
    panel = M.Panel(seed, rules, cal['sigma'])
    us = M.Economy(rules, panel, 'US', cal, opts).run(); lines = M.poverty_lines(us)
    res = {}
    for s in systems:
        r = M.Economy(rules, panel, s, cal, opts, poverty_line=lines).run()
        res[s] = {k: [float(r[k][:10].mean()), float(r[k][-10:].mean())] for k in (*OUTCOMES, *ALSO)}
    return cal, res


def fit_job(job):
    changes, opts = job
    return M.fit(M.Rules(changes=changes), opts)


def wins(runs, a, b, key, when):
    """Share of seeds in which a is better than b, ties counted as half."""
    d = OUTCOMES[key] * np.array([r[a][key][when] - r[b][key][when] for r in runs])
    tie = np.abs(d) <= 1e-9 * max(1e-9, abs(runs[0][a][key][when]))
    return float(np.where(tie, 0.5, d > 0).mean())


def verdict(shares):
    v = list(shares)
    if min(v) >= HOLD:
        return 'holds'
    if max(v) <= 1 - HOLD:
        return 'holds, reversed'
    if max(v) >= HOLD and min(v) <= 1 - HOLD:
        return 'flips'
    return 'open'


def sig(x):
    return float('%.4g' % x)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--seeds', type=int, default=20); ap.add_argument('--first-seed', type=int, default=1)
    ap.add_argument('--draws', type=int, default=200, help='random draws of all doubtful inputs')
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    ap.add_argument('--variants', nargs='*', default=list(VARIANTS)); ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    table, systems = ranges(), list(M.SYSTEMS)
    spec = {v: (resolve(VARIANTS[v][0], table), VARIANTS[v][1]) for v in a.variants}
    seeds = range(a.first_seed, a.first_seed + a.seeds)
    with ProcessPoolExecutor(a.jobs) as ex:
        cals = dict(zip(spec, ex.map(fit_job, spec.values())))
        jobs = [(s, *spec[v], cals[v], systems, None) for v in spec for s in seeds]
        jobs += [(a.first_seed + d, random_changes(d, table), {}, None, systems, range(900, 902)) for d in range(a.draws)]
        done = [r for _, r in ex.map(run_seed, jobs)]
    runs = {v: done[i * a.seeds:(i + 1) * a.seeds] for i, v in enumerate(spec)}
    if a.draws:
        runs['random'] = done[len(spec) * a.seeds:]
    means = {v: {s: {k: [sig(np.mean([r[s][k][w] for r in rs])) for w in (0, 1)] for k in (*OUTCOMES, *ALSO)}
                 for s in systems} for v, rs in runs.items()}
    pairs = [(x, y) for x in OURS for y in systems if x != y and not (x == 'LS_B' and y == 'LS_A')]
    share = {f'{x} vs {y}': {k: {v: round(wins(rs, x, y, k, 1), 3) for v, rs in runs.items()} for k in OUTCOMES}
             for x, y in pairs}
    out = dict(seeds=[a.first_seed, a.seeds], draws=a.draws, hold=HOLD, periods=['years 1-10', 'years 31-40'],
               variants={v: VARIANTS[v][2] for v in spec}, fitted=cals, better={k: 'more' if d > 0 else 'less' for k, d in OUTCOMES.items()},
               means=means, wins_years_31_40=share,
               verdicts={p: {k: verdict(w.values()) for k, w in d.items()} for p, d in share.items()})
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(out, f, indent=1, sort_keys=True); f.write('\n')
    m = means[next(iter(means))]
    print('years 31-40, %s, US dollars of 2025 per adult' % next(iter(means)))
    print('%-14s %9s %9s %9s %8s %7s %7s %7s' % ('system', 'median', '-effort', 'consumed', 'low 10%', 'poor', 'gini', 'output'))
    for s in sorted(systems, key=lambda s: -m[s]['median_net_income'][1]):
        g = lambda k: m[s][k][1]
        print('%-14s %9.0f %9.0f %9.0f %8.0f %6.1f%% %7.3f %7.0f' % (s, g('median_net_income'), g('median_less_effort'), g(
            'median_consumption'), g('consumption_tenth'), 100 * g('poverty_consumption'), g('gini_net'), g('output')))
    print('written to', os.path.relpath(a.out))
    import report_phase9
    report_phase9.main(['--data', a.out, '--out', os.path.join(os.path.dirname(a.out), 'phase9_tables.md')])


if __name__ == '__main__':
    sys.exit(main())

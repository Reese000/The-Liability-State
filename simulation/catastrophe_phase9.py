#!/usr/bin/env python3
"""One accident that insurers cannot pay for, in the Liability State and in the US.

    python3 catastrophe_phase9.py                 20 seeds, about 1 minute on one processor

The yearly comparison (compare_phase9.py) has ordinary accidents only, and its insurers never fail.
The book makes insurance a condition of doing business, so one very large accident is the test
that matters: chapter 16_insurer_cascade.md calls it the insurer cascade. This script lets one
accident happen in year 31 and follows ten years.

What pays the liability claims here, in the chapter's order: insurers' own capital, a levy (charged to
insured firms, as in the US guaranty funds; the chapter says an industry pool), then the dividend of
every citizen ('waterfall'; cover goes on, so nobody stops working). Not counted: reinsurance and
catastrophe bonds, in any system; the private wealth of insurers' managers, which the chapter puts
before the dividend and gives no figure for; its cap on what the dividend may lose; help from the US
government. Chapter 07_defense_military.md says something else: every claim is cut in proportion
('proportional'; that firms whose insurer failed must then find a new one before they may work again
follows from chapter 16, "coverage-as-license"). Both are run.
What victims get from their own cover (health care, sick pay) comes from others and is paid in full;
the test 'own_cover_same_insurers' drops that.

The dollars of harm are the same in every system. So is the share of adults who are hurt.
Exit code: 0; the figures are a result, not a check.
"""
import argparse
import copy
import json
import os
from concurrent.futures import ProcessPoolExecutor

import compare_phase9 as C
import comparison_phase9 as M
import numpy as np

OUT = os.path.join(M.HERE, 'output', 'catastrophe_phase9.json')
CAL = os.path.join(M.HERE, 'output', 'compare_phase9.json')
WHEN, HURT = 30, 0.10                            # year index; share of adults hurt (assumption)
SIZES = (0.01, 0.02, 0.05, 0.10, 0.20)            # harm as a share of a year's US output
ALL = ('capital', 'levy', 'dividend')
DESIGNS = {                                       # name: (what pays, do firms stop, what it means)
    'waterfall': (ALL, False, 'insurers, a levy on firms, then the dividend; cover goes on'),
    'waterfall_stop': (ALL, True, 'the same, but firms whose insurer failed must wait for a new one'),
    'proportional': (('capital',), True, 'claims are cut in proportion; firms whose insurer failed must wait'),
}
TESTS = {                                         # one input at a time: (size, changes to the rules, to the accident)
    'capital_low': (0.10, {('insurer_capital_ratio', 'all'): 1.0}, {}),
    'capital_high': (0.10, {('insurer_capital_ratio', 'all'): 1.61}, {}),
    'capital_of_these_lines_only': (0.10, {}, dict(pool='lines')),
    'own_cover_same_insurers': (0.10, {}, dict(own='pool')),
    'few_hurt': (0.10, {}, dict(hurt=0.01)), 'many_hurt': (0.10, {}, dict(hurt=0.5)),
    'stop_1_month': (0.10, {('insurer_stop_months', 'LS'): 1}, {}),
    'stop_6_months': (0.10, {('insurer_stop_months', 'LS'): 6}, {}),
    'stop_small_accident_fail_late': (0.02, {}, dict(fail='late')),
}
SHOW = ('median_net_income', 'median_less_effort', 'poverty_consumption', 'output')


def branch(E, rules, event):
    """A copy of an economy that goes its own way from here. Budgets and people stay shared."""
    F = copy.copy(E); F.R, F.o = rules, dict(E.o, event=event)
    for k, v in vars(E).items():
        if isinstance(v, np.ndarray) or k == 'rates':
            setattr(F, k, copy.deepcopy(v))
    return F


def follow(E, rules, event, years):
    F = branch(E, rules, event); rows = [F.step(t) for t in range(WHEN, years)]
    return {k: [float(r[k]) for r in rows] for k in SHOW}, F.insurers


def job(work):
    """All cases of one seed: {case: ({outcome: ten years}, what happened to insurers)}."""
    seed, cal, years = work
    rules = M.Rules(); panel = M.Panel(seed, rules, cal['sigma'], years=years); res = {}; lines = None
    for s in ('US', *C.OURS):
        E = M.Economy(rules, panel, s, cal, poverty_line=lines)
        before = [E.step(t) for t in range(WHEN)]
        if s == 'US':                             # poverty lines come from the US without the accident
            rest = [branch(E, rules, None)]; rest = [rest[0].step(t) for t in range(WHEN, years)]
            lines = E.line = M.poverty_lines({k: np.array([r[k] for r in before + rest]) for k in before[0]})
        res[s] = follow(E, rules, None, years)
        for d, (layers, stops, _) in (DESIGNS.items() if s != 'US' else (('us', (('capital', 'levy'), False, '')),)):
            def go(size, changes, **more):
                r = M.Rules(changes=changes) if changes else rules
                stop = r('insurer_stop_months', 'LS') if stops else 0
                return follow(E, r, dict(dict(year=WHEN, size=size, hurt=HURT, layers=layers, stop=stop), **more), years)
            for size in SIZES:
                res[s, d, size] = go(size, {})
            for name, (size, changes, more) in TESTS.items():
                if stops or not name.startswith('stop'):
                    res[s, d, name] = go(size, changes, **more)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seeds', type=int, default=20); ap.add_argument('--jobs', type=int, default=1)
    ap.add_argument('--fitted', default=CAL); ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    with open(a.fitted) as f:
        cal = json.load(f)['fitted']['main']
    with ProcessPoolExecutor(a.jobs) as ex:
        runs = list(ex.map(job, [(s, cal, M.YEARS) for s in range(1, a.seeds + 1)]))
    mean = lambda f: float(np.mean([f(r) for r in runs])); R = M.Rules()
    base = {s: {k: mean(lambda r: np.mean(r[s][0][k])) for k in SHOW} for s in ('US', *C.OURS)}
    out = dict(seeds=a.seeds, year=WHEN + 1, hurt=HURT, us_output_per_adult=R('gdp_per_adult'), without_accident=base,
               designs={d: x[2] for d, x in DESIGNS.items()}, cases={}, pays_in_full_up_to={})
    for case in runs[0]:
        if isinstance(case, str):
            continue
        s, d, what = case; y = {}
        ins = {k: mean(lambda r: r[case][1][k]) for k in runs[0][case][1]}
        for k in SHOW:
            change = [np.array(r[case][0][k]) - np.array(r[s][0][k]) for r in runs]
            y[k + '_first_year'] = float(np.mean([c[0] for c in change]))
            y[k + '_ten_years'] = float(np.mean([c.sum() for c in change]))
        y['output_lost_share'] = -y['output_first_year'] / mean(lambda r: r[s][0]['output'][0])
        for k in ('median_net_income',):
            y[k + '_share'] = y[k + '_first_year'] / mean(lambda r: r[s][0][k][0])
        y.update({k: ins[k] for k in ('claims_paid', 'loss_paid', 'stopped')})
        y['capital_lost_share'] = ins['from_capital'] / ins['capital']
        y['dividend_cut_share'] = ins['dividend_cut'] / ins['dividend_before'] if ins['dividend_before'] else 0.0
        y['due'], y['capital'], y['levy'] = ins['due'], ins['capital'], ins['levy']
        if what == SIZES[-1]:                     # the largest accident these layers can pay in full; the
            layers = DESIGNS[d][0] if d in DESIGNS else ('capital', 'levy')      # dividend is that of a year in
            room = ins['capital'] * (1 + ('levy' in layers) * R('insurer_levy_cap') / R('insurer_capital_ratio'))
            out['pays_in_full_up_to'].setdefault(s, {})[d] = C.sig(              # which every insurer has failed
                what * (room + ('dividend' in layers) * ins['dividend_before']) / ins['due'])
        out['cases'].setdefault(s, {}).setdefault(d, {})[str(what)] = {k: C.sig(v) for k, v in y.items()}
    # how often such an accident would have to come to use up what the Liability State is ahead by
    for s in C.OURS:
        for d in DESIGNS:
            for size in SIZES:
                x, u = out['cases'][s][d][str(size)], out['cases']['US']['us'][str(size)]
                for k in ('median_net_income', 'median_less_effort'):
                    lead = base[s][k] - base['US'][k]; extra = u[k + '_ten_years'] - x[k + '_ten_years']
                    x['lead_gone_if_every_n_years_' + k] = C.sig(max(0.0, extra) / lead) if lead > 0 else None
    premiums = {s: out['cases'][s][d]['capital_of_these_lines_only']['capital'] / R('insurer_capital_ratio')
                for s, d in (('US', 'us'), ('LS_A', 'waterfall'), ('LS_B', 'waterfall'))}
    out['ordinary_failures_per_adult'] = {s: C.sig(R('insurer_failure_rate') * p) for s, p in premiums.items()}
    out['premiums_of_these_lines_per_adult'] = {s: C.sig(p) for s, p in premiums.items()}
    head = ('claims_paid', 'loss_paid', 'capital_lost_share', 'dividend_cut_share', 'output_lost_share',
            'median_net_income_share', 'poverty_consumption_first_year')
    print('%-5s%-15s%-30s' % ('', '', 'accident') + ' '.join('%11s' % h.replace('_share', '').replace('_first_year', '')[:11] for h in head) + '  every n years')
    for s, by in out['cases'].items():
        for d, sizes in by.items():
            for what, y in sizes.items():
                print('%-5s%-15s%-30s' % (s, d, what) + ' '.join('%11.3f' % y[h] for h in head)
                      + '  %s' % y.get('lead_gone_if_every_n_years_median_net_income', ''))
    print('claims are paid in full up to', out['pays_in_full_up_to'])
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(out, f, indent=1, sort_keys=True); f.write('\n')
    print('written to', os.path.relpath(a.out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

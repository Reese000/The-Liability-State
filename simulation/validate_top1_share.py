#!/usr/bin/env python3
"""validate_top1_share.py - top 1% share of net worth: model against Fed data.

Data: data/wealth_share_top1_fred_WFRBST01134.csv (Fed Distributional Financial
Accounts via FRED, quarterly from 1989; DECISIONS.md D41). Model: US_Style in
comparison_phase8.run_phase8, one step per month, from January 1990 to the last
quarter in the data. A quarter is read at the end of its third month.

Pre-registered rule. The mean over seeds of measure (a), with inheritance on,
must be within 5 percentage points of the data at 1990, 2000, 2010, 2020 and
the last quarter, AND its change from 1990 to the last quarter must have the
same sign as the data's. Exit 0 if both hold, 2 if not, 1 on a code error.
Nothing is fitted to the target.

Measures:
  a  households only (workers and retirees), net worth = cash + land, as
     household_metrics.py defines it. Businesses belong to nobody in the model.
  b  business net worth (cash + land + capital; US_Style has no loans) is given
     to owners, the richest households. The top 1% of households gets the Fed
     DFA share of corporate equities and mutual funds held by the top 1%
     (FRED WFRBST01122), the next 9% gets the share of the 90th-99th group
     (FRED WFRBSN09149), the other 90% get the rest; inside a group the split
     follows household net worth. Using listed-equity shares for all model
     businesses is an assumption.
  b_all_to_top1  upper bound: the top 1% owns every business.

Population: gen_population() makes 50 workers and 15 retirees, so 16 copies with
different seeds are joined (1040 households, 160 businesses). The model starts
its public cash pool ('sys') at a fixed 500 million whatever the population. At
1040 households it runs dry and wages stop, so the pool is scaled by the number
of copies: the extra cash is added once, at the end of month 1. This shows up as
exactly one flow-check violation, which is checked.

Run time grows faster than the population. Measured for one run of 441 months:
65 households about 1 s, 1040 about 12 to 20 s, 2080 about 60 s.

Inheritance "on" is US_Style as configured (inheritance_flow_fraction 0.01, a
yearly transfer). "Off" sets it to 0. The other path, the one-time transfer
under inheritance_rate, is already 0.0 for US_Style, so the override in
validate_backtest_historical.py changes nothing in this config.

Usage:
    python validate_top1_share.py [--jobs N] [--seeds 1 2 3 4 5]
"""
import argparse
import csv
import json
import logging
import os
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Sequence, Tuple

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'src'))
sys.path.insert(0, HERE)
import comparison_phase8 as p8
from household_metrics import HouseholdLedger, top_share

DATA = os.path.join(HERE, 'data', 'wealth_share_top1_fred_WFRBST01134.csv')
OUT = os.path.join(HERE, 'output', 'top1_share.json')
BLOCKS = 16
SYS_PER_BLOCK = 500_000_000  # the model's own starting pool for one population
TOLERANCE_PP = 5.0
DATES = ('1990-01-01', '2000-01-01', '2010-01-01', '2020-01-01')
# date -> (top 1%, 90th-99th) share of corporate equities and mutual funds, percent.
# FRED WFRBST01122 and WFRBSN09149, fetched December 2026.
OWNERSHIP = {'1990-01-01': (42.7, 38.0), '2000-01-01': (43.1, 38.2),
             '2010-01-01': (48.3, 37.1), '2020-01-01': (52.6, 35.1),
             '2026-07-01': (46.8, 41.6)}


def load_data() -> Dict[str, float]:
    """Quarter start date -> top 1% share of net worth, percent."""
    with open(DATA, newline='') as f:
        return {r['date']: float(r['value_pct_of_net_worth_top1']) for r in csv.DictReader(f)}


def month_of(date: str) -> int:
    """Model step at the end of the quarter that starts on `date` (step 1 = Jan 1990)."""
    year, month = int(date[:4]), int(date[5:7])
    return (year - 1990) * 12 + month + 2


def gen_large_population(seed: int, blocks: int = BLOCKS) -> Tuple[list, list, list]:
    """Join `blocks` calls of gen_population with distinct seeds and unique ids."""
    workers: list = []
    retirees: list = []
    businesses: list = []
    for k in range(blocks):
        w, r, b = p8.gen_population(seed * 1000 + k)
        for target, items, prefix in ((workers, w, 'w'), (retirees, r, 'r'), (businesses, b, 'b')):
            for e in items:
                e['id'] = f'{prefix}{len(target):05d}'
                target.append(e)
    return workers, retirees, businesses


def with_businesses(households: Sequence[float], business_total: float,
                    top1: float, next9: float) -> np.ndarray:
    """Give `business_total` to households by wealth rank; `top1`, `next9` are fractions."""
    x = np.sort(np.asarray(households, dtype=float))[::-1].copy()
    n1 = max(1, round(0.01 * len(x)))
    n10 = max(n1 + 1, round(0.10 * len(x)))
    for lo, hi, share in ((0, n1, top1), (n1, n10, next9), (n10, len(x), 1.0 - top1 - next9)):
        group = np.maximum(x[lo:hi], 0.0)
        x[lo:hi] += business_total * share * group / group.sum()
    return x


class _Errors(logging.Handler):
    """Collect logged errors: the model logs a failed mechanism and carries on."""

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)
        self.messages: List[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def run_one(job: Tuple[int, str, Dict[str, Any], List[str]]) -> Dict[str, Any]:
    """One run. `job` = (seed, label, config overrides, dates to read)."""
    seed, label, overrides, dates = job
    logging.disable(logging.INFO)
    errors = _Errors()
    logging.getLogger().addHandler(errors)
    steps = {month_of(d): d for d in dates}
    cfg = dict(p8.PHASE8_CONFIGS['US_Style'], **overrides)
    workers, retirees, businesses = gen_large_population(seed)
    snaps: Dict[str, Dict[str, float]] = {}
    flows = {'wage': 0.0, 'capital': 0.0, 'paid_out': 0.0}
    households = {e['id'] for e in workers + retirees}

    class Tally(HouseholdLedger):
        def flow(self, fr: str, to: str, tag: str, amt: float) -> None:
            if to in households and tag == 'wage':
                flows['wage'] += amt
            if to in households and tag == 'capital_income':
                flows['capital'] += amt
            if fr in households and to not in households:
                flows['paid_out'] += amt
            super().flow(fr, to, tag, amt)

    original = p8.apply_missing_mechanisms

    def snapshot(config, rng, w, r, b, bal, land, step, metrics, observer=None):
        out = original(config, rng, w, r, b, bal, land, step, metrics, observer=observer)
        if step == 1:
            bal['sys'] += (BLOCKS - 1) * SYS_PER_BLOCK
        if step in steps:
            date = steps[step]
            nw = [bal[e['id']] + land[e['id']] for e in w + r]
            firms = sum(bal[e['id']] + land[e['id']] + e['capital'] for e in b)
            top1, next9 = (v / 100 for v in OWNERSHIP[date])
            earn = [e['monthly'] for e in w]
            snaps[date] = {
                'a': 100 * top_share(nw, 0.01),
                'b': 100 * top_share(with_businesses(nw, firms, top1, next9), 0.01),
                'b_all_to_top1': 100 * top_share(with_businesses(nw, firms, 1.0, 0.0), 0.01),
                'business_to_household_net_worth': firms / sum(nw),
                'top1_share_of_wage_rates': 100 * top_share(earn, 0.01),
                'wage_rate_p99_to_median': float(np.percentile(earn, 99) / np.median(earn)),
                'sys_pool_millions': bal['sys'] / 1e6,
            }
        return out

    saved = (p8.STEPS, p8.SHADOW_LEDGER, p8.HouseholdLedger)
    try:
        p8.STEPS = max(steps)
        p8.SHADOW_LEDGER = False  # an audit copy only; off to save time
        p8.HouseholdLedger = Tally
        p8.apply_missing_mechanisms = snapshot
        res = p8.run_phase8(workers, retirees, businesses, seed, cfg)
    finally:
        p8.STEPS, p8.SHADOW_LEDGER, p8.HouseholdLedger = saved
        p8.apply_missing_mechanisms = original
        logging.getLogger().removeHandler(errors)
    if not res.get('completed') or errors.messages:
        raise RuntimeError(f"run {label} seed {seed}: {res.get('run_error') or errors.messages[:3]}")
    if res['flow_violations'] != 1 or res['loan_principal_outstanding'] != 0:
        raise RuntimeError(f"run {label} seed {seed}: unexpected cash flow or loans")
    return {'seed': seed, 'label': label, 'snaps': snaps,
            'kept_share_of_income': 1.0 - flows['paid_out'] / (flows['wage'] + flows['capital']),
            'households': len(households)}


def rounded(value: Any) -> Any:
    """Round every float in a nested structure to 3 places."""
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return round(float(value), 3) if isinstance(value, float) else value


def main() -> int:
    """Run all seeds, write the JSON report, return the exit code."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--jobs', type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument('--seeds', type=int, nargs='+', default=[1, 2, 3, 4, 5])
    try:
        args = ap.parse_args()
    except SystemExit as e:  # argparse exits 2 on a bad argument; 2 means a missed target here
        return 1 if e.code else 0
    if len(set(args.seeds)) < 5 or len(set(args.seeds)) != len(args.seeds):
        raise ValueError('at least 5 seeds are needed, all distinct')
    actual = load_data()
    last = max(actual)
    dates = list(DATES) + [last]
    if last not in OWNERSHIP:
        raise ValueError(f'no ownership shares for {last}; add them to OWNERSHIP')
    cases = {'inheritance_on': {}, 'inheritance_off': {'inheritance_flow_fraction': 0.0}}
    jobs = [(s, label, ov, dates) for label, ov in cases.items() for s in args.seeds]
    n_jobs = max(1, min(4, args.jobs))
    if n_jobs == 1:
        runs = [run_one(j) for j in jobs]
    else:
        with ProcessPoolExecutor(n_jobs) as pool:
            runs = list(pool.map(run_one, jobs))

    report: Dict[str, Any] = {
        'seeds': args.seeds, 'households': runs[0]['households'], 'months': month_of(last),
        'actual_pct': {d: actual[d] for d in dates}, 'tolerance_pp': TOLERANCE_PP,
        'cases': {}}
    for label in cases:
        group = [r for r in runs if r['label'] == label]
        keys = group[0]['snaps'][dates[0]].keys()
        mean = {d: {k: float(np.mean([r['snaps'][d][k] for r in group])) for k in keys}
                for d in dates}
        case: Dict[str, Any] = {
            'by_date': mean,
            'kept_share_of_income': float(np.mean([r['kept_share_of_income'] for r in group]))}
        for m in ('a', 'b', 'b_all_to_top1'):
            error = {d: mean[d][m] - actual[d] for d in dates}
            sim_change = mean[last][m] - mean[dates[0]][m]
            act_change = actual[last] - actual[dates[0]]
            level_ok = all(abs(e) <= TOLERANCE_PP for e in error.values())
            sign_ok = bool(np.sign(sim_change) == np.sign(act_change))
            case[m] = {
                'simulated_pct': {d: mean[d][m] for d in dates},
                'seed_min_pct': {d: min(r['snaps'][d][m] for r in group) for d in dates},
                'seed_max_pct': {d: max(r['snaps'][d][m] for r in group) for d in dates},
                'level_error_pp': error, 'change_simulated_pp': sim_change,
                'change_actual_pp': act_change, 'level_ok': level_ok, 'sign_ok': sign_ok,
                'pass': level_ok and sign_ok}
        report['cases'][label] = case
    on, off = report['cases']['inheritance_on'], report['cases']['inheritance_off']
    report['inheritance_on_minus_off_pp'] = {
        m: {d: on[m]['simulated_pct'][d] - off[m]['simulated_pct'][d] for d in dates}
        for m in ('a', 'b', 'b_all_to_top1')}
    passed = on['a']['pass']
    report['pass'] = passed

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        json.dump(rounded(report), f, indent=2, sort_keys=True)
        f.write('\n')
    for label, case in report['cases'].items():
        for m in ('a', 'b', 'b_all_to_top1'):
            c = case[m]
            print(f"{label} {m}: " + ' '.join(
                f"{d[:4]} {c['simulated_pct'][d]:.1f}/{actual[d]:.1f}" for d in dates)
                + f" change {c['change_simulated_pp']:+.1f}/{c['change_actual_pp']:+.1f}"
                + (' PASS' if c['pass'] else ' MISS'))
    print('PASS' if passed else 'TARGET MISSED (pre-registered rule, measure a)')
    return 0 if passed else 2


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)

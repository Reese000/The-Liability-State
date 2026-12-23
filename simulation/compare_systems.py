#!/usr/bin/env python3
"""Paired comparison of the Phase 8 systems.

Every seed gives all systems the same 50 workers, 15 retirees and 10 businesses, so a
difference between two systems on one seed comes from the systems and not from the people.

Variants:
  configured    the settings as they are in PHASE8_CONFIGS.
  equal_us      every setting that differs between systems and is not a policy (see POLICY)
                gets US_Style's value in every system.
  equal_ls      the same with LS_Full's value.
  equal_random  the same with a value drawn once per seed and shared by all systems, uniform
                between the lowest and the highest value configured for any system.
  measured      equal_us, and the five real systems also get measured tax, transfer, union
                and saving rates (MEASURED). The invented systems have nothing to measure.
                Every system gets the measured labour response to transfers (MEASURED_ALL).

A setting stays with its system only if it is a rule that the system is defined by. Claims about
how well a rule works (corruption, court quality, detection, overhead) have no source for the
invented systems, so they count as unsourced and are made equal.

Reading the result: for each pair of systems and each outcome the table gives the share of seeds
in which the first is better. A ranking "holds" when the same side wins at least 95% of the seeds
in every variant, "flips" when one side wins at least 95% in one variant and the other side in
another, and is "open" otherwise. The seeds vary people and luck, and equal_random also varies the
unsourced settings. Neither covers errors in the model's own rules.

Exit code: 0 = all runs completed, 1 = a run failed.
"""
import argparse
import copy
import json
import logging
import multiprocessing as mp
import os
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import comparison_phase8 as p8  # noqa: E402
from comparison_phase6 import gen_population  # noqa: E402

# Rules a system is defined by. Everything else that differs is made equal.
POLICY = {
    'system_name', 'tax_type', 'lvt_rate', 'agricultural_lvt_rate', 'income_tax_rate',
    'corp_tax_rate', 'vat_rate', 'use_vat', 'welfare_rate', 'use_progressive_tax',
    'top_marginal_surcharge', 'top_surcharge_threshold', 'carbon_tax_rate', 'child_benefit_taper',
    'cpf_rate', 'minimum_wage', 'wage_ratio_cap', 'use_harberger', 'use_worker_coop',
    'use_dual_compact', 'use_compacts', 'compact_voting', 'constitutional_amendment_rate',
    'foreign_ownership_allowed', 'migration_enabled', 'use_adversarial', 'use_pooled_insurance',
    'reserve_requirement', 'union_coverage',
}
# Settings that only mean something together: drawn from one system as a set.
BUNDLES = [
    ('use_structural_gap', 'structural_gap_groups', 'structural_gap_multipliers',
     'structural_gap_recurrence'),
    ('use_super_wealthy', 'super_wealthy_multiplier', 'super_wealthy_fraction'),
    ('use_immigrant_labor', 'immigrant_share', 'immigrant_wage_penalty'),
    ('use_power_law_wealth', 'power_law_exponent', 'wealth_tail_fraction'),
    ('capital_income_concentration', 'capital_income_top_share'),
    ('forced_reinvestment', 'reinvestment_rate', 'idle_cash_threshold'),
]
# Side effects of a policy: only where the policy exists.
ONLY_WITH = {'cpf_rate': ('cpf_liquidity_trap', 'cpf_demand_suppression',
                          'cpf_housing_feedback', 'cpf_opportunity_cost')}

# income_tax_rate is all taxes over GDP, welfare_rate is cash transfers over taxes, both from
# data/holdout (latest year with both). The rate is an average, so brackets and surcharge are off.
# union_coverage, corp_tax_rate and cpf_rate are in data/parameter_sources.csv.
# Not measured, so assumed: Singapore's and India's cash transfers.
MEASURED = {
    'US_Style': {'income_tax_rate': 0.2545, 'welfare_rate': 0.336, 'union_coverage': 0.112},
    'Nordic': {'income_tax_rate': 0.4081, 'welfare_rate': 0.27, 'union_coverage': 0.85,
               'corp_tax_rate': 0.206, 'use_progressive_tax': False, 'top_marginal_surcharge': 0.0,
               'carbon_tax_rate': 0.016, 'cpf_rate': 0.025},
    'Singapore': {'income_tax_rate': 0.1356, 'union_coverage': 0.181, 'carbon_tax_rate': 0.0008},
    'China': {'income_tax_rate': 0.2210, 'welfare_rate': 0.256, 'union_coverage': 0.45,
              'cpf_rate': 0.08, 'minimum_wage': 0.0},
    'India': {'income_tax_rate': 0.1732, 'corp_tax_rate': 0.2517, 'cpf_rate': 0.24,
              'minimum_wage': 0.0},
}

# Earnings lost per unit of unearned income: 0.11 in Swedish lottery data (NBER WP 21762). American
# lottery data give about 0.5 (NBER WP 29000), above the model's own upper limit of 0.15.
MEASURED_ALL = {'income_effect_labor': 0.11}

# outcome -> +1 when more is better, -1 when less is better
OUTCOMES = {
    'median_net_income': 1, 'median_final_income': 1, 'median_net_worth': 1,
    'output_per_adult': 1, 'bottom_decile_to_median': 1, 'gini_post_fiscal_income': -1,
    'poverty_share': -1, 'harm_uncompensated_share': -1,
}
KEEP = list(OUTCOMES) + ['gini_market_income', 'net_worth_top10_share', 'in_kind_per_adult',
                         'revenue_per_adult', 'completed', 'run_error']
VARIANTS = ['configured', 'equal_us', 'equal_ls', 'equal_random', 'measured']
HOLD = 0.95
RANDOM_OFFSET = 900001  # keeps the draw of the settings apart from the draw of the people


def differing_keys(configs):
    """Settings that are not policies and do not have one value in all systems."""
    keys = sorted(set().union(*configs.values()) - POLICY)
    return [k for k in keys
            if len({json.dumps(c.get(k), sort_keys=True, default=str) for c in configs.values()}) > 1]


def common_values(configs, variant, seed):
    """The one value each differing setting gets in this variant."""
    keys = differing_keys(configs)
    if variant in ('equal_us', 'measured', 'equal_ls'):
        src = configs['LS_Full' if variant == 'equal_ls' else 'US_Style']
        return {k: copy.deepcopy(src.get(k)) for k in keys}
    rng = np.random.default_rng(RANDOM_OFFSET + seed)
    names = sorted(configs)
    out = {}
    for bundle in BUNDLES:
        if any(k in keys for k in bundle):
            src = configs[names[int(rng.integers(len(names)))]]
            out.update({k: copy.deepcopy(src.get(k)) for k in bundle})
    for k in keys:
        if k in out:
            continue
        vals = [c.get(k) for c in configs.values()]
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals) \
                and not k.startswith('use_'):
            out[k] = float(rng.uniform(min(vals), max(vals)))
        else:
            out[k] = copy.deepcopy(vals[int(rng.integers(len(vals)))])
    return out


def build(configs, variant, seed):
    """Settings of every system for one variant and seed."""
    cfgs = {s: copy.deepcopy(c) for s, c in configs.items()}
    if variant == 'configured':
        return cfgs
    common = common_values(configs, variant, seed)
    for s, c in cfgs.items():
        c.update(copy.deepcopy(common))
        if variant == 'measured':
            c.update(MEASURED_ALL)
            c.update(MEASURED.get(s, {}))
        for rule, effects in ONLY_WITH.items():
            if not c.get(rule):
                c.update({k: 0.0 for k in effects})
    return cfgs


def one(job):
    variant, system, seed = job
    logging.disable(logging.CRITICAL)
    p8.SHADOW_LEDGER = False  # a check, not part of the model: same results without it
    cfg = build(p8.PHASE8_CONFIGS, variant, seed)[system]
    r = p8.run_phase8(*gen_population(seed), seed, cfg)
    if r.get('unpaid_from_sys'):
        raise RuntimeError(f'{variant} {system} seed {seed}: wages or returns were not paid, see DECISIONS.md D56')
    return variant, system, seed, {k: r.get(k) for k in KEEP}


def pair(data, a, b, outcome, seeds):
    """Share of seeds in which a is better than b, and the mean paired difference a - b."""
    d = np.array([data[a][s][outcome] - data[b][s][outcome] for s in seeds], dtype=float)
    good = d * OUTCOMES[outcome]
    se = float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else 0.0
    return {'share_better': float(np.mean((good > 0) + 0.5 * (good == 0))),
            'mean_difference': float(d.mean()), 'standard_error': se}


def verdict(shares):
    if all(x >= HOLD for x in shares):
        return 'holds'
    if all(x <= 1 - HOLD for x in shares):
        return 'holds, reversed'
    if any(x >= HOLD for x in shares) and any(x <= 1 - HOLD for x in shares):
        return 'flips'
    return 'open'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--seeds', type=int, default=50)
    ap.add_argument('--first-seed', type=int, default=5000)
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    ap.add_argument('--systems', default='')
    ap.add_argument('--variants', default=','.join(VARIANTS))
    ap.add_argument('--reference', default='LS_Full')
    ap.add_argument('--out', default=os.path.join(HERE, 'output', 'compare_systems.json'))
    a = ap.parse_args()
    systems = a.systems.split(',') if a.systems else \
        [s for s in p8.PHASE8_CONFIGS if s != 'Dual_Compact_LS']  # identical to LS_Full (D49)
    variants = a.variants.split(',')
    seeds = list(range(a.first_seed, a.first_seed + a.seeds))
    jobs = [(v, s, sd) for v in variants for s in systems for sd in seeds]
    runs = {v: {s: {} for s in systems} for v in variants}
    with mp.Pool(a.jobs) as pool:
        for v, s, sd, r in pool.imap_unordered(one, jobs, chunksize=4):
            runs[v][s][sd] = r
    failed = [(v, s, sd, runs[v][s][sd]['run_error']) for v, s, sd in jobs
              if not runs[v][s][sd]['completed']]
    bad = [(v, s, sd, o) for v, s, sd in jobs for o in OUTCOMES if runs[v][s][sd].get(o) is None]
    if failed or bad:
        print(f'{len(failed)} runs failed, {len(bad)} outcomes missing: {(failed + bad)[:5]}')
        return 1

    means = {v: {s: {o: float(np.mean([runs[v][s][sd][o] for sd in seeds])) for o in KEEP[:-2]}
                 for s in systems} for v in variants}
    ref = a.reference
    pairs = {o: {b: {v: pair(runs[v], ref, b, o, seeds) for v in variants}
                 for b in systems if b != ref} for o in OUTCOMES}
    verdicts = {o: {b: verdict([pairs[o][b][v]['share_better'] for v in variants])
                    for b in pairs[o]} for o in OUTCOMES}
    result = {'seeds': seeds, 'systems': systems, 'variants': variants, 'reference': ref,
              'made_equal': differing_keys(p8.PHASE8_CONFIGS), 'policy': sorted(POLICY),
              'measured': MEASURED, 'hold_threshold': HOLD, 'means': means, 'pairs': pairs,
              'verdicts': verdicts,
              'runs': {v: {s: {str(sd): runs[v][s][sd] for sd in seeds} for s in systems}
                       for v in variants}}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(result, f, indent=1, sort_keys=True)
        f.write('\n')

    fmt = lambda x: f'{x:,.0f}' if abs(x) >= 100 else f'{x:.3f}'  # noqa: E731
    for v in variants:
        print(f'\n{v}: means over {len(seeds)} seeds')
        print('system'.ljust(20) + ''.join(o[:17].rjust(19) for o in OUTCOMES))
        for s in sorted(systems, key=lambda s: -means[v][s]['median_net_income']):
            print(s.ljust(20) + ''.join(fmt(means[v][s][o]).rjust(19) for o in OUTCOMES))
    print(f'\nShare of seeds in which {ref} is better ({", ".join(variants)}), and the verdict')
    for o in OUTCOMES:
        print(o)
        for b in pairs[o]:
            sh = ' '.join(f"{pairs[o][b][v]['share_better']:5.2f}" for v in variants)
            print(f'  {b.ljust(20)}{sh}  {verdicts[o][b]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

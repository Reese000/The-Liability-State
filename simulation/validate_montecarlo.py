#!/usr/bin/env python3
"""Monte Carlo uncertainty quantification (AC-2) for Phase 6 and Phase 8.

Draws the numeric policy parameters from uniform [default×0.5, default×1.5],
runs 50 paired samples each for LS_Full and US_Style, and reports means, 95% CI
and the share of draws in which LS_Full beats US_Style.

The prior-predictive band (0.30 to 0.48) is defined in
specs/VALIDATION_FRAMEWORK.md 7.4.2 on income after LVT and dividend. Until D46
it was applied to the Gini of worker cash balances. It is now applied to
gini_post_fiscal_income; the old count is still printed next to it.

Usage:
    python validate_montecarlo.py            # both phases
    python validate_montecarlo.py 8          # one phase

Output:
    stdout: text report
    output/montecarlo_results.json: full results
Exit code: 0 if at least one draw is kept in every phase, 2 if a phase keeps none.
"""

import sys, os, copy, json, time, math, random
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, os.path.dirname(__file__))

# ─── Reduce steps for speed ───────────────────────────────
from multiprocessing import Pool

import comparison_phase6 as _cp6
import comparison_phase8 as _cp8
_cp6.STEPS = 120
_cp8.STEPS = 120

from comparison_phase6 import gen_population
RUNNERS = {
    6: (_cp6.run_phase6, _cp6.PHASE6_CONFIGS),
    8: (_cp8.run_phase8, _cp8.PHASE8_CONFIGS),
}

N_SAMPLES = 50
SEED = 42
STEPS = 120

# Prior-predictive Gini band (post-fiscal income), VALIDATION_FRAMEWORK.md 7.4.2. Not loosened.
GINI_BAND = (0.30, 0.48)
BAND_METRIC = 'gini_post_fiscal_income'   # same concept as the band (D46)
OLD_BAND_METRIC = 'gini'                  # worker cash balances, what AC-2 used before

# The first metric is the headline (D43). 'wealth' stays as a side column.
METRICS = ['median_net_income', 'median_net_worth', 'gini_post_fiscal_income',
           'gini_market_income', 'harm_uncompensated_share', 'output_per_adult',
           'gini', 'net_worth', 'wellbeing', 'wealth']
LOWER_IS_BETTER = {'gini_post_fiscal_income', 'gini_market_income',
                   'harm_uncompensated_share', 'gini'}
SYSTEMS = ['LS_Full', 'US_Style']

# ─── All numeric Phase 6 parameters to vary ──────────────
ALL_NUMERIC_PARAMS = [
    # Phase 4 base
    'lvt_rate', 'income_tax_rate', 'corp_tax_rate', 'welfare_rate',
    'union_premium', 'cpf_rate', 'wage_ratio_cap', 'vat_rate',
    # Phase 4 dynamics
    'corruption_level', 'income_effect_labor', 'admin_overhead',
    'economies_of_scale', 'monopoly_markup_max', 'banking_multiplier',
    'interest_rate', 'inheritance_rate', 'enforcement_quality',
    'detection_probability_base', 'information_asymmetry',
    # Phase 5
    'harberger_buyer_frequency', 'harberger_learning_rate',
    'agricultural_lvt_rate', 'minimum_wage',
    'constitutional_amendment_rate', 'bank_initial_reserve',
    # Phase 6 (no additional numeric params beyond bool flags)
]

# Bool/string params that are NOT varied
# 'tax_type', 'system_name', 'use_adversarial', 'use_pooled_insurance',
# 'use_events', 'use_worker_coop', 'use_vat', 'use_harberger',
# 'foreign_ownership_allowed', 'migration_enabled', 'compact_voting',
# 'wire_lvt_evasion', 'use_families'


def draw_unit_factors(draw_index):
    """Uniform [0.5, 1.5] factor per numeric param, one vector per draw.

    Seeded by draw index, not by system, so LS_Full and US_Style get the
    same factor vector for draw i.
    """
    rng = np.random.RandomState(SEED + 1000 + draw_index)
    return {param: rng.uniform(0.5, 1.5) for param in ALL_NUMERIC_PARAMS}


def draw_random_config(base_config, factors):
    """Scale each numeric param's default by the draw's factor (default x [0.5, 1.5]).

    Non-numeric params are copied verbatim.
    """
    cfg = copy.deepcopy(base_config)
    for param in ALL_NUMERIC_PARAMS:
        if param not in cfg:
            continue
        default_val = cfg[param]
        if not isinstance(default_val, (int, float)):
            continue
        if default_val == 0:
            # If default is 0, range is also 0 to avoid degenerate [0, 0]
            cfg[param] = 0.0
        else:
            cfg[param] = default_val * factors[param]
    return cfg


def in_band(sample, metric=BAND_METRIC):
    """True if the sample completed and its Gini is inside GINI_BAND."""
    return sample is not None and GINI_BAND[0] <= sample[metric] <= GINI_BAND[1]


def one_draw(job):
    """Run every system on draw i with the same factors, population and seed."""
    phase, i = job
    run, configs = RUNNERS[phase]
    factors = draw_unit_factors(i)
    out = {}
    for sys_name in SYSTEMS:
        cfg = draw_random_config(configs[sys_name], factors)
        cfg['system_name'] = sys_name
        workers, retirees, businesses = gen_population(SEED)[:3]
        # the runner -> src/ modules draw from the global random module; seed it per draw
        random.seed(SEED + 2000 + i)
        r = run(workers, retirees, businesses, SEED, cfg)
        if not r.get('completed'):
            print(f"    draw {i+1} {sys_name} did not complete: {r.get('run_error')}")
            out[sys_name] = None
            continue
        out[sys_name] = {m: float(r[m]) for m in METRICS}
    return out


def run_montecarlo(phase):
    """Run the paired draws for one phase and return the result dict."""
    t0 = time.time()

    systems = SYSTEMS
    results = {sys_name: [] for sys_name in systems}
    n_excluded = 0
    filter_failures = {sys_name: 0 for sys_name in systems}

    with Pool(min(4, os.cpu_count() or 1)) as pool:
        draws = pool.map(one_draw, [(phase, i) for i in range(N_SAMPLES)], chunksize=1)
    n_failed_runs = sum(1 for d in draws for s in systems if d[s] is None)
    old_kept = sum(1 for d in draws if all(in_band(d[s], OLD_BAND_METRIC) for s in systems))
    for draw_samples in draws:
        # Joint prior-predictive filter: a draw is kept only if every system
        # passes, so the pairs stay aligned
        passes = {sys_name: in_band(draw_samples[sys_name]) for sys_name in systems}
        if all(passes.values()):
            for sys_name in systems:
                results[sys_name].append(draw_samples[sys_name])
        else:
            n_excluded += 1
            for sys_name in systems:
                if not passes[sys_name]:
                    filter_failures[sys_name] += 1

    n_kept = len(results[systems[0]])
    print(f"  Draws kept: {n_kept}/{N_SAMPLES}, excluded: {n_excluded}  "
          + "  ".join(f"{s} outside the band: {filter_failures[s]}" for s in systems))
    print(f"  Same band on worker cash balances (the pre-D46 basis): {old_kept}/{N_SAMPLES} kept")
    ranges = {}
    for sys_name in systems:
        vals = [d[sys_name][BAND_METRIC] for d in draws if d[sys_name]]
        ranges[sys_name] = {'min': round(min(vals), 4), 'median': round(float(np.median(vals)), 4),
                            'max': round(max(vals), 4)}
        print(f"  {sys_name} {BAND_METRIC}: {ranges[sys_name]}")
    # Every draw, kept or not: the comparison without the filter.
    all_draws = {}
    for metric in METRICS:
        pairs = [(d['LS_Full'][metric], d['US_Style'][metric]) for d in draws
                 if d['LS_Full'] and d['US_Style']]
        wins = sum((a < b) if metric in LOWER_IS_BETTER else (a > b) for a, b in pairs)
        ties = sum(a == b for a, b in pairs)
        all_draws[metric] = {
            'ls_mean': round(float(np.mean([a for a, _ in pairs])), 4),
            'us_mean': round(float(np.mean([b for _, b in pairs])), 4),
            'ls_std': round(float(np.std([a for a, _ in pairs], ddof=1)), 4),
            'us_std': round(float(np.std([b for _, b in pairs], ddof=1)), 4),
            'ls_better': wins, 'ties': ties, 'pairs': len(pairs)}
    meta = {
        'phase': phase, 'n_samples': N_SAMPLES, 'n_draws_kept': n_kept,
        'n_draws_excluded': n_excluded, 'filter_failures_by_system': filter_failures,
        'n_failed_runs': n_failed_runs, 'gini_band': list(GINI_BAND),
        'band_metric': BAND_METRIC, 'band_metric_range': ranges,
        'n_draws_kept_on_old_cash_basis': old_kept, 'seed': SEED, 'steps': STEPS,
    }

    if n_kept == 0:
        # Sourced band excludes every draw: no comparison on zero draws
        print("  OPEN FINDING: prior-predictive filter excludes 100% of draws under the sourced band; comparison not run.")
        return {
            'metadata': meta,
            'all_draws': all_draws,
            'status': 'open finding: filter excludes 100% of draws under sourced band; comparison on kept draws not run',
        }

    elapsed = time.time() - t0

    # ─── Compute statistics ──────────────────────────────────
    metrics = METRICS
    stats = {}

    for sys_name in systems:
        sys_results = results[sys_name]
        stats[sys_name] = {}
        for metric in metrics:
            vals = [r[metric] for r in sys_results]
            if not vals:
                stats[sys_name][metric] = {
                    'mean': 0, 'ci_95_low': 0, 'ci_95_high': 0,
                    'std': 0, 'n': 0,
                }
                continue
            mean = float(np.mean(vals))
            std = float(np.std(vals, ddof=1))
            n = len(vals)
            # 95% CI using normal approximation (large n)
            z = 1.96
            ci_low = mean - z * std / math.sqrt(n)
            ci_high = mean + z * std / math.sqrt(n)
            stats[sys_name][metric] = {
                'mean': round(mean, 4),
                'ci_95_low': round(ci_low, 4),
                'ci_95_high': round(ci_high, 4),
                'std': round(std, 4),
                'n': n,
            }

    # ─── Probability LS_Full > US_Style for each metric ──────
    prob_ls_better = {}
    for metric in metrics:
        ls_vals = [r[metric] for r in results['LS_Full']]
        us_vals = [r[metric] for r in results['US_Style']]
        n_pairs = min(len(ls_vals), len(us_vals))
        if n_pairs == 0:
            prob_ls_better[metric] = 0.5
            continue
        if metric in LOWER_IS_BETTER:
            better_count = sum(1 for i in range(n_pairs)
                               if ls_vals[i] < us_vals[i])
        else:
            better_count = sum(1 for i in range(n_pairs)
                               if ls_vals[i] > us_vals[i])
        prob_ls_better[metric] = round(better_count / n_pairs, 4)

    # ─── Print report ────────────────────────────────────────
    print()
    print("=" * 90)
    print(f"  MONTE CARLO UNCERTAINTY QUANTIFICATION — Phase {phase}")
    print("=" * 90)
    print(f"  Systems: LS_Full, US_Style")
    print(f"  Samples per system: {N_SAMPLES}")
    print(f"  Steps: {STEPS}  |  Seed: {SEED}")
    print(f"  Parameters varied: {len(ALL_NUMERIC_PARAMS)} numeric config keys")
    print(f"  Range: [default × 0.5, default × 1.5]")
    print(f"  Time: {elapsed:.1f}s")
    print()

    for sys_name in systems:
        print(f"  ── {sys_name} ──")
        print(f"  {'Metric':<26} {'Mean':>10} {'95% CI Low':>12} {'95% CI High':>13} {'Std':>10} {'N':>5}")
        print(f"  {'-'*26} {'-'*10} {'-'*12} {'-'*13} {'-'*10} {'-'*5}")
        for metric in metrics:
            s = stats[sys_name][metric]
            print(f"  {metric:<26} {s['mean']:>10.4f} {s['ci_95_low']:>12.4f} {s['ci_95_high']:>13.4f} {s['std']:>10.4f} {s['n']:>5}")
        print()

    print(f"  ── Probability LS_Full outperforms US_Style ──")
    print(f"  {'Metric':<26} {'P(LS > US)':>12}")
    print(f"  {'-'*26} {'-'*12}")
    for metric in metrics:
        p = prob_ls_better[metric]
        direction = "lower is better" if metric in LOWER_IS_BETTER else "higher is better"
        print(f"  {metric:<26} {p:>10.4f}  ({direction})")
    print()

    # ─── Build output ────────────────────────────────────────
    result = {
        'metadata': {
            **meta,
            'n_params_varied': len(ALL_NUMERIC_PARAMS),
            'varying_params': ALL_NUMERIC_PARAMS,
        },
        'all_draws': all_draws,
        'systems': {
            sys_name: {
                metric: stats[sys_name][metric]
                for metric in metrics
            }
            for sys_name in systems
        },
        'prob_LS_Full_better': prob_ls_better,
        # Raw sample data
        'samples': {
            sys_name: [
                {metric: r[metric] for metric in metrics}
                for r in results[sys_name]
            ]
            for sys_name in systems
        },
    }

    return result


def main():
    phases = [int(a) for a in sys.argv[1:]] or [6, 8]
    print(f"  LS_Full vs US_Style, {N_SAMPLES} paired draws, {STEPS} steps, "
          f"{len(ALL_NUMERIC_PARAMS)} parameters x [0.5, 1.5]")
    result = {}
    for phase in phases:
        print(f"\n  Phase {phase}")
        result[f'phase{phase}'] = run_montecarlo(phase)

    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
    os.makedirs(output_dir, exist_ok=True)
    outpath = os.path.join(output_dir, 'montecarlo_results.json')
    with open(outpath, 'w') as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write('\n')
    print("  Saved: output/montecarlo_results.json")
    return 0 if all(r['metadata']['n_draws_kept'] for r in result.values()) else 2


if __name__ == '__main__':
    sys.exit(main())

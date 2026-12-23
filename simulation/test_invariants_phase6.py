#!/usr/bin/env python3
"""Phase 6 invariant tests — all Phase 4/5 invariants + Phase 6-specific checks.

Invariants tested:
1-7: All Phase 4/5 invariants (from test_invariants.py)
8. Net worth >= 0
9. Net worth Gini in [0, 1]
10. Net worth mean > 0
11. Wellbeing in [0, 1]
12. Child count is 0 when use_families=False, 20 when True
13. Family Gini in [0, 1]
14. Determinism — same seed, same config → identical results
15. Toggle independence — evasion/families toggles don't crash

All runs must also complete (completed, run_error).
Exit code: 0 if every check passed, 1 otherwise.

Usage: python test_invariants_phase6.py [--system LS_Full] [--seed 42]
"""
import argparse, copy, multiprocessing as mp, os, sys
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import comparison_phase6 as p6
from comparison_phase6 import run_phase6, gen_population, PHASE6_CONFIGS
import numpy as np

PASS = 0; FAIL = 0; TOTAL_INV = 0
def check(desc: str, cond: bool, detail: str = '') -> None:
    """Count one invariant and print it if it fails."""
    global PASS, FAIL, TOTAL_INV
    TOTAL_INV += 1
    if cond: PASS += 1
    else: FAIL += 1; print(f'  ✗ FAIL: {desc} {detail}')

def check_completed(desc: str, r: dict) -> None:
    """Check that a run was not cut short."""
    check(f'{desc}: run completed', r['completed'] and r['run_error'] is None,
          f'run_error={r["run_error"]}')

def run_with_child_ids(seed: int, cfg: dict) -> tuple:
    """Run Phase 6 and also return the ids of the children it created.

    The result has no ids, so they are read from the call to compute_family_gini.
    The list is empty if that call never happens.
    """
    ids = []
    original = p6.compute_family_gini

    def record(children, workers, bal):
        ids.extend(c['id'] for c in children)
        return original(children, workers, bal)

    p6.compute_family_gini = record
    try:
        r = run_phase6(*copy.deepcopy(gen_population(seed)[:3]), seed, cfg)
    finally:
        p6.compute_family_gini = original
    return r, ids

def run_checks_for(job: tuple) -> tuple:
    """All checks of one (system, seed). Returns (passed, failed, total) and prints failures."""
    global PASS, FAIL, TOTAL_INV
    PASS = FAIL = TOTAL_INV = 0
    sys_name, seed = job
    cfg = PHASE6_CONFIGS[sys_name]
    pop = gen_population(seed)
    r = run_phase6(*copy.deepcopy(pop[:3]), seed, cfg)

    check_completed(f'{sys_name} s{seed}', r)

    # ── Phase 4/5 invariants ──────────────────────────
    check(f'{sys_name} s{seed}: total wealth >= 0', r['wealth'] >= 0)
    check(f'{sys_name} s{seed}: Gini in [0,1]', 0 <= r['gini'] <= 1,
          f'gini={r["gini"]:.4f}')
    check(f'{sys_name} s{seed}: min <= mean <= max',
          r['w_min'] <= r['w_mean'] <= r['w_max'],
          f'{r["w_min"]:.0f} <= {r["w_mean"]:.0f} <= {r["w_max"]:.0f}')
    check(f'{sys_name} s{seed}: Dividend >= 0', r['div'] >= 0,
          f'div={r["div"]:.2f}')
    check(f'{sys_name} s{seed}: steps == 480', r['steps'] == 480,
          f'steps={r["steps"]}')
    check(f'{sys_name} s{seed}: mean wealth > 0', r['w_mean'] > 0,
          f'${r["w_mean"]:,.0f}')
    for k in ['name', 'wealth', 'gini', 'w_mean', 'w_min', 'w_max',
              'div', 'steps', 'gini_by_decade', 'migration_count',
              'policy_path']:
        check(f'{sys_name} s{seed}: has key {k}', k in r)

    # ── Phase 6 invariants ────────────────────────────
    check(f'{sys_name} s{seed}: has net_worth', 'net_worth' in r,
          f'net_worth={r.get("net_worth", "MISSING")}')
    check(f'{sys_name} s{seed}: net_worth >= 0', r.get('net_worth', -1) >= 0,
          f'${r.get("net_worth",0):,.0f}')
    check(f'{sys_name} s{seed}: net_worth_gini in [0,1]',
          0 <= r.get('net_worth_gini', -1) <= 1,
          f'nw_gini={r.get("net_worth_gini", -1):.4f}')
    check(f'{sys_name} s{seed}: net_worth_mean > 0',
          r.get('net_worth_mean', 0) > 0,
          f'${r.get("net_worth_mean",0):,.0f}')
    check(f'{sys_name} s{seed}: has wellbeing', 'wellbeing' in r,
          f'wellbeing={r.get("wellbeing", "MISSING")}')
    check(f'{sys_name} s{seed}: wellbeing in [0,1]',
          0 <= r.get('wellbeing', -1) <= 1,
          f'wb={r.get("wellbeing", -1):.4f}')
    check(f'{sys_name} s{seed}: child_count == 0 (default)',
          r.get('child_count', -1) == 0,
          f'children={r.get("child_count", -1)}')
    check(f'{sys_name} s{seed}: family_gini == 0 (default)',
          r.get('family_gini', -1) == 0.0,
          f'family_gini={r.get("family_gini", -1):.4f}')

    # ── Family mode invariants (separate run) ─────────
    cfg_f = copy.deepcopy(cfg)
    cfg_f['use_families'] = True
    r_f, child_ids = run_with_child_ids(seed, cfg_f)
    check_completed(f'{sys_name} s{seed} FAMILY', r_f)
    check(f'{sys_name} s{seed} FAMILY: child_count == 20',
          r_f.get('child_count', -1) == 20,
          f'children={r_f.get("child_count", -1)}')
    check(f'{sys_name} s{seed} FAMILY: family_gini in [0,1]',
          0 <= r_f.get('family_gini', -1) <= 1,
          f'family_gini={r_f.get("family_gini", -1):.4f}')
    check(f'{sys_name} s{seed} FAMILY: has c* children IDs',
          bool(child_ids) and all(str(k).startswith(f'c{seed}_') for k in child_ids),
          f'ids={child_ids[:3]}')

    # ── Evasion mode runs without crash ───────────────
    cfg_e = copy.deepcopy(cfg)
    cfg_e['wire_lvt_evasion'] = True
    r_e = run_phase6(*copy.deepcopy(pop[:3]), seed, cfg_e)
    check_completed(f'{sys_name} s{seed} EVASION', r_e)
    check(f'{sys_name} s{seed} EVASION: runs without error',
          r_e.get('steps', 0) == 480,
          f'steps={r_e.get("steps", 0)}')

    # ── Combined families + evasion ───────────────────
    cfg_both = copy.deepcopy(cfg)
    cfg_both['use_families'] = True
    cfg_both['wire_lvt_evasion'] = True
    r_both = run_phase6(*copy.deepcopy(pop[:3]), seed, cfg_both)
    check_completed(f'{sys_name} s{seed} BOTH', r_both)
    check(f'{sys_name} s{seed} BOTH: runs without error',
          r_both.get('steps', 0) == 480,
          f'steps={r_both.get("steps", 0)}')
    check(f'{sys_name} s{seed} BOTH: children present',
          r_both.get('child_count', -1) == 20,
          f'children={r_both.get("child_count", -1)}')
    check(f'{sys_name} s{seed} BOTH: family_gini in [0,1]',
          0 <= r_both.get('family_gini', -1) <= 1,
          f'family_gini={r_both.get("family_gini", -1):.4f}')
    return PASS, FAIL, TOTAL_INV


def main(argv: list = None) -> int:
    """Run all invariants; return 0 if every one passed, else 1."""
    global PASS, FAIL, TOTAL_INV
    ap = argparse.ArgumentParser()
    ap.add_argument('--system', choices=sorted(PHASE6_CONFIGS))
    ap.add_argument('--seed', type=int)
    ap.add_argument('--jobs', type=int, default=3)
    a = ap.parse_args(argv)
    systems = [a.system] if a.system else list(PHASE6_CONFIGS)
    seeds = [a.seed] if a.seed is not None else [42, 43, 44]
    print(f'Testing {len(systems)} systems x {len(seeds)} seeds = {len(systems)*len(seeds)} runs')
    print('Invariants: Phase 4/5 + Phase 6 (net worth, wellbeing, families, evasion)')
    with mp.Pool(a.jobs) as pool:
        parts = pool.map(run_checks_for, [(s, sd) for s in systems for sd in seeds], chunksize=1)

    # ── Cross-seed determinism (separate) ────────────────────────
    PASS = FAIL = TOTAL_INV = 0
    print('\n--- Cross-seed checks ---')
    # Determinism: two runs with same seed+config produce identical results
    pop_42 = gen_population(42)
    r_a = run_phase6(*copy.deepcopy(pop_42[:3]), 42,
                     {'system_name': 'det_test', 'tax_type': 'lvt',
                      'use_harberger': False, 'use_families': True,
                      'wire_lvt_evasion': True})
    r_b = run_phase6(*copy.deepcopy(pop_42[:3]), 42,
                     {'system_name': 'det_test', 'tax_type': 'lvt',
                      'use_harberger': False, 'use_families': True,
                      'wire_lvt_evasion': True})
    check_completed('Determinism first run', r_a)
    check_completed('Determinism second run', r_b)
    for key in ['gini', 'w_mean', 'net_worth', 'net_worth_gini', 'wellbeing',
                'child_count', 'family_gini']:
        check(f'Determinism: {key} matches',
              r_a.get(key) == r_b.get(key),
              f'{r_a.get(key)} vs {r_b.get(key)}')

    PASS += sum(p[0] for p in parts); FAIL += sum(p[1] for p in parts); TOTAL_INV += sum(p[2] for p in parts)
    print(f'\n{"="*60}')
    print(f'  {PASS}/{TOTAL_INV} invariants passed  {"✅ ALL OK" if FAIL==0 else f"❌ {FAIL} FAILED"}')
    print(f'{"="*60}')
    return 0 if FAIL == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

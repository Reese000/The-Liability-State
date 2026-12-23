#!/usr/bin/env python3
"""End-to-end 13-system comparison + Pareto validation.
Validates: (1) 13 systems produce valid output, (2) Pareto frontier computed,
(3) China/India are dominated, (4) LS cluster systems on frontier.

Usage: python test_pareto_validation.py [--jobs 3] [--cache DIR]
--cache keeps each (system, seed) run in DIR, keyed on the simulation source and
the config, so an interrupted or repeated call reuses it. Writes nothing else.
Exit code: 0 = all checks passed; 1 = a check failed, or a run raised or did
not complete."""
import sys, os, copy, hashlib, pickle, argparse, multiprocessing as mp
from pathlib import Path
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, os.path.dirname(__file__))
import logging
logging.basicConfig(level=logging.WARNING)
from comparison_phase8 import run_phase8, gen_population, PHASE8_CONFIGS

SEEDS = list(range(1, 6))
HERE = Path(__file__).resolve().parent


def source_digest() -> str:
    """Hash every simulation source file and the numpy version."""
    h = hashlib.sha256(np.__version__.encode())
    for path in sorted(HERE.glob('*.py')) + sorted(HERE.glob('src/**/*.py')):
        if path.name != Path(__file__).name:
            h.update(str(path.relative_to(HERE)).encode() + path.read_bytes())
    return h.hexdigest()


def run_one(job: tuple[str, int, str | None]) -> tuple[str, int, dict]:
    """Run one (system, seed), or load it from the cache directory."""
    name, seed, path = job
    if path and os.path.exists(path):
        with open(path, 'rb') as f:
            return name, seed, pickle.load(f)
    w, r, b = gen_population(seed)
    res = run_phase8(w, r, b, seed, copy.deepcopy(PHASE8_CONFIGS[name]))
    if path and completed(res):
        tmp = f'{path}.{os.getpid()}'
        with open(tmp, 'wb') as f:
            pickle.dump(res, f)
        os.replace(tmp, path)
    return name, seed, res


def completed(res: dict) -> bool:
    """True if the run reached the last step without an error."""
    return bool(res.get('completed')) and not res.get('run_error') and 'error' not in res


def run_all(jobs: int, cache: str | None) -> dict[str, list[dict]]:
    """Run every system on every seed in a process pool."""
    digest = ''
    if cache:
        os.makedirs(cache, exist_ok=True)
        digest = source_digest()

    def cache_path(name: str, seed: int) -> str | None:
        if not cache:
            return None
        key = f'{digest}|{name}|{seed}|{sorted(PHASE8_CONFIGS[name].items())!r}'
        return os.path.join(cache, hashlib.sha256(key.encode()).hexdigest() + '.pkl')

    todo = [(n, s, cache_path(n, s)) for n in sorted(PHASE8_CONFIGS) for s in SEEDS]
    results: dict[str, list[dict]] = {n: [] for n in sorted(PHASE8_CONFIGS)}
    with mp.Pool(jobs) as pool:
        for name, _seed, res in pool.imap(run_one, todo, chunksize=1):
            results[name].append(res)
    return results


def main(argv: list[str] | None = None) -> int:
    """Run the comparison and the Pareto checks. Return the exit code."""
    ap = argparse.ArgumentParser(description="13-system Pareto validation.")
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--cache', help='directory for reusable run results')
    args = ap.parse_args(argv)

    pass_count, fail_count = 0, 0

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal pass_count, fail_count
        if cond:
            pass_count += 1
            print(f"  PASS: {name}")
        else:
            fail_count += 1
            print(f"  FAIL: {name} -- {detail}")

    # Step 1: Generate 13-system comparison data
    print("=== 13-SYSTEM COMPARISON (5 seeds) ===")
    results = run_all(args.jobs, args.cache)
    cut_short = [(n, s, r.get('run_error') or r.get('error'))
                 for n, rs in results.items() for s, r in zip(SEEDS, rs) if not completed(r)]
    if cut_short:
        for n, s, reason in cut_short:
            print(f"  FAIL: run did not complete: {n} seed {s}: {reason}")
        return 1

    # Step 2: Build Pareto analysis
    systems = {}
    for sn, rs in results.items():
        systems[sn] = {
            'mean': np.mean([r['w_mean'] for r in rs]),
            'gini': np.mean([r['gini'] for r in rs]),
            'crra': np.mean([r['crra_welfare'] for r in rs]),
        }

    metrics = ['mean', 'crra']
    antimetrics = ['gini']

    def dominates(a: str, b: str) -> int:
        """1 if a beats b on all three metrics, -1 if b beats a, else 0."""
        sa, sb = systems[a], systems[b]
        a_b = all(sa[m] > sb[m] for m in metrics) and all(sa[m] < sb[m] for m in antimetrics)
        b_a = all(sb[m] > sa[m] for m in metrics) and all(sb[m] < sa[m] for m in antimetrics)
        if a_b: return 1
        if b_a: return -1
        return 0

    names = sorted(systems.keys())
    pareto_front = [a for a in names if not any(dominates(b, a) == 1 for b in names if b != a)]

    # Print results
    print(f"\n{'System':<22} {'Mean$':>10} {'Gini':>8} {'CRRA':>8} {'Frontier':>9}")
    print("-" * 60)
    for name in names:
        s = systems[name]
        f = "FRONTIER" if name in pareto_front else "DOMINATED"
        print(f"{name:<22} ${s['mean']:>7,.0f}  {s['gini']:.4f}  {s['crra']:.4f}  {f}")

    # Step 3: Validate Pareto frontier
    print("\n=== PARETO VALIDATION ===")
    ls_systems = ['LS_Full', 'Mutualist_LS', 'Dual_Compact_LS']
    check("China is dominated", 'China' not in pareto_front)
    check("India is dominated", 'India' not in pareto_front)
    check("US_Style is dominated", 'US_Style' not in pareto_front)
    check("Nordic is dominated", 'Nordic' not in pareto_front)
    check("LS_Full on frontier", 'LS_Full' in pareto_front)
    check("Mutualist_LS on frontier", 'Mutualist_LS' in pareto_front)
    check("Pure_Georgist on frontier", 'Pure_Georgist' in pareto_front)
    check("Worker_Coop on frontier", 'Worker_Coop' in pareto_front)
    check("Singapore on frontier", 'Singapore' in pareto_front)
    check("At least 8 on frontier (of 13)", len(pareto_front) >= 8,
          f"actual={len(pareto_front)}")
    check("13 systems total", len(names) == 13)

    total = pass_count + fail_count
    print(f"\nResults: {pass_count} passed, {fail_count} failed out of {total}")
    if fail_count == 0:
        print("ALL PARETO VALIDATION PASSED")
    return 1 if fail_count else 0


if __name__ == '__main__':
    sys.exit(main())

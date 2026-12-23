#!/usr/bin/env python3
"""Write every file in output/ again, and check that the numbers do not depend on hash order.

    python3 regenerate_output.py                     run every writer once
    python3 regenerate_output.py --check             run each three times, with PYTHONHASHSEED 0, 1 and 2
    python3 regenerate_output.py --only stress       one or a few of them
    python3 regenerate_output.py --list              what writes what

A file that no line below names does not belong in output/; the script says so.
Exit code: 1 if a writer crashes, leaves a file unwritten, or gives other bytes
under another hash seed. A missed target (exit code 1 or 2 of a check that still
wrote its file) is run_checks.py's business and is only shown here.
"""

import argparse
import hashlib
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'output'
COUNTRIES = ('brazil', 'china', 'france', 'germany', 'india', 'japan', 'sk', 'uk')

# name: (command, files it writes). The ones at the top take longest.
WRITERS = {
    'compare_phase9': ('compare_phase9.py', 'compare_phase9.json phase9_tables.md'),
    'breakeven_phase9': ('breakeven_phase9.py', 'breakeven_phase9.json'),
    'catastrophe_phase9': ('catastrophe_phase9.py', 'catastrophe_phase9.json'),
    'compare_systems': ('compare_systems.py', 'compare_systems.json'),
    'holdout': ('validate_holdout.py', 'holdout.json holdout_tables.md'),
    'top1_share': ('validate_top1_share.py', 'top1_share.json'),
    'sensitivity': ('validate_sensitivity.py', 'sensitivity_results.json'),
    'montecarlo': ('validate_montecarlo.py', 'montecarlo_results.json'),
    'validate_phase9': ('validate_phase9.py', 'validate_phase9.json'),
    'stress': ('validate_stress.py', 'stress_test_results.json'),
    'all_backtests': ('run_all_backtests.py --write', 'all_backtest_results.json'),
    'mechs': ('check_backtests_with_mechs.py --write', 'backtests_with_mechs.json'),
    'historical': ('validate_backtest_historical.py --write', 'backtest_historical.json'),
    'us_fix': ('validate_backtest_us_fix.py --write', 'backtest_us_fix.json'),
    'backtest': ('validate_backtest.py --write', 'backtest_results.json'),
    'kuznets': ('validate_kuznets.py --write', 'kuznets_data.json kuznets_curve.png'),
    'laffer': ('validate_laffer.py --write', 'laffer_curve.png'),
    'intergen': ('validate_intergen.py --write', 'intergen_gini.json intergen_gini.png'),
    **{c: (f'validate_{c}_backtest.py --write', f'{c}_backtest_results.json') for c in COUNTRIES},
}


def run(name, seed):
    """Run one writer; returns (name, exit code, seconds, {file: hash}, end of its output)."""
    command, files = WRITERS[name]
    start = time.time()
    p = subprocess.run([sys.executable, *command.split()], cwd=HERE, capture_output=True, text=True,
                       env={**os.environ, 'PYTHONHASHSEED': str(seed), 'OPENBLAS_NUM_THREADS': '1', 'MPLBACKEND': 'Agg'})
    hashes = {}
    for f in files.split():
        path = OUT / f
        fresh = path.exists() and path.stat().st_mtime >= start - 1
        hashes[f] = hashlib.sha256(path.read_bytes()).hexdigest()[:12] if fresh else None
    return name, p.returncode, time.time() - start, hashes, (p.stderr or p.stdout)[-600:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true'); ap.add_argument('--list', action='store_true')
    ap.add_argument('--only', nargs='+', choices=WRITERS); ap.add_argument('--skip', nargs='+', choices=WRITERS, default=[])
    ap.add_argument('--jobs', type=int, default=1, help='writers at a time; the first four use several processes themselves')
    a = ap.parse_args()
    if a.list:
        for name, (command, files) in WRITERS.items():
            print(f'{name:16} {command:42} {files}')
        return 0
    names = [n for n in (a.only or WRITERS) if n not in a.skip]
    seeds = (0, 1, 2) if a.check else (0,)
    first, bad = {}, 0
    for seed in seeds:                               # one seed after the other: they write the same files
        with ThreadPoolExecutor(a.jobs) as ex:
            for name, code, secs, hashes, tail in ex.map(lambda n: run(n, seed), names):
                same = first.setdefault(name, hashes) == hashes
                ok = same and all(hashes.values())
                bad += not ok
                word = 'ok' if ok else ('NOT WRITTEN' if same else 'DIFFERS from hash seed 0')
                print(f'seed {seed}  {name:16} exit {code}  {secs:6.0f}s  {word}', flush=True)
                if not all(hashes.values()):
                    print('    ' + tail.replace('\n', '\n    '))
    named = {f for _, files in WRITERS.values() for f in files.split()} | {'README.md'}
    for f in sorted(p.name for p in OUT.iterdir() if p.name not in named):
        print(f'no writer: output/{f}'); bad += 1
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

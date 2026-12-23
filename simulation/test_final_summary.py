#!/usr/bin/env python3
"""Summary of the historical backtests for all 9 countries, computed from runs.

Eight countries use the periods and checks of their validate_<country>_backtest.py
(level error of each period and the trend). The US uses validate_backtest.py
(rising wealth and rising Gini). No threshold is defined here.

The country settings were fitted to the targets they are checked against, so a
pass shows that the fit holds, not that the model predicts.

Exit code: 0 if every country passes and every run completed, 1 otherwise.
Writes no files.
"""
import contextlib
import importlib
import io
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, 'src'))

import validate_backtest as us_backtest

# country -> (module name, check function name)
COUNTRIES = {
    'Brazil': ('validate_brazil_backtest', 'validate_brazil'),
    'China': ('validate_china_backtest', 'validate_china'),
    'France': ('validate_france_backtest', 'validate_france'),
    'Germany': ('validate_germany_backtest', 'validate_germany'),
    'India': ('validate_india_backtest', 'validate_india'),
    'Japan': ('validate_japan_backtest', 'validate_japan'),
    'South_Korea': ('validate_sk_backtest', 'validate_sk'),
    'UK': ('validate_uk_backtest', 'validate_uk'),
}


def summarize_country(module_name: str, check_name: str) -> dict:
    """Run every period of one country once, then apply that country's own checks.

    Returns a dict with 'passed', 'trend', 'levels' and 'note'.
    """
    mod = importlib.import_module(module_name)
    runs = {}
    for year in mod.YEARS:
        cfg = mod.PERIODS[year]
        runs[cfg['system_name']] = mod.run_phase8(*mod.gen_population(42), 42, cfg)
    ginis = [runs[mod.PERIODS[y]['system_name']]['gini'] for y in mod.YEARS]
    cut_short = [f"{name}: {r['run_error']}" for name, r in runs.items()
                 if not r['completed'] or r['run_error']]

    # The check function stops at its first failed assert; give it the runs above.
    original = mod.run_phase8
    mod.run_phase8 = lambda w, r, b, seed, cfg: runs[cfg['system_name']]
    note = ''
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            getattr(mod, check_name)()
    except AssertionError as e:
        note = str(e)
    finally:
        mod.run_phase8 = original
    if cut_short:
        note = 'run did not complete: ' + '; '.join(cut_short)

    steps = [mod.classify_trend(b - a) for a, b in zip(ginis, ginis[1:])]
    trend = mod.classify_trend(ginis[-1] - ginis[0])
    if module_name == 'validate_china_backtest':
        trend = '/'.join(steps)
    levels = ', '.join(f"{y}s {g:.3f} (target {mod.PERIODS[y]['gini_actual']:.2f})"
                       for y, g in zip(mod.YEARS, ginis))
    return {'passed': not note, 'trend': trend, 'levels': levels, 'note': note}


def summarize_us() -> dict:
    """Run the chained US backtest and report its own pass or fail result."""
    with contextlib.redirect_stdout(io.StringIO()):
        result = us_backtest.run_backtest()
    done = len(result['full_trajectory']['step'])
    total = result['metadata']['total_steps']
    gini = result['stylized_facts']['gini_rise']
    verdict = result['pass_fail']
    note = ''
    if done != total:
        note = f'run did not complete: {done} of {total} steps'
    elif not verdict['overall_pass']:
        note = (f"rising wealth {verdict['rising_wealth']}, "
                f"rising Gini {verdict['rising_gini']}")
    trend = 'RISING' if verdict['rising_gini'] else 'NOT RISING'
    levels = f"start {gini['initial_gini']:.3f}, end {gini['final_gini']:.3f}"
    return {'passed': not note, 'trend': trend, 'levels': levels, 'note': note}


def main() -> int:
    """Print the summary; return 0 if every country passed, else 1."""
    if not __debug__:
        print("FAIL: the country checks are asserts; do not run with -O")
        return 1
    rows = {name: summarize_country(*spec) for name, spec in COUNTRIES.items()}
    rows['US'] = summarize_us()

    print("=" * 70)
    print(f"FINAL SUMMARY: ALL {len(rows)} COUNTRIES (seed 42)")
    print("=" * 70)
    for name, row in sorted(rows.items()):
        print(f"{name:<12} {'PASS' if row['passed'] else 'FAIL':<5} {row['trend']}")
        print(f"    Gini: {row['levels']}")
        if row['note']:
            print(f"    Failed: {row['note']}")
    print("-" * 70)
    passed = sum(row['passed'] for row in rows.values())
    print(f"TOTAL: {passed}/{len(rows)} passing")
    return 0 if passed == len(rows) else 1


if __name__ == '__main__':
    sys.exit(main())

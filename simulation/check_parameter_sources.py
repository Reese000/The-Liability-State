#!/usr/bin/env python3
"""Every value a Phase 8 system runs with must have a row in data/parameter_sources.csv.

The table has one row per parameter, system and period, with the page it came from or
the label 'assumption'. This check fails when a value in PHASE8_CONFIGS has no row, when
the row was written for another value, or when a 'sourced' row names no page.

    python3 check_parameter_sources.py            # check, exit 1 on a gap
    python3 check_parameter_sources.py --summary  # also count the labels
"""
import collections
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TABLE = os.path.join(HERE, 'data', 'parameter_sources.csv')
LABELS = {'sourced', 'source_disagrees', 'assumption'}
ON_OFF = 'use_'   # switches choose which mechanism runs; they are design, not data


def load():
    with open(TABLE, newline='') as f:
        return list(csv.DictReader(f))


def same(text, value):
    try:
        return abs(float(text) - float(value)) < 1e-9
    except (TypeError, ValueError):
        return str(text) == str(value)


def main():
    from comparison_phase8 import PHASE8_CONFIGS
    rows, bad = load(), []
    by_key = collections.defaultdict(list)
    for r in rows:
        if r['status'] not in LABELS:
            bad.append(f"{r['param']} / {r['scope']}: unknown label {r['status']!r}")
        if r['status'] != 'assumption' and not r['source_url'].startswith('http'):
            bad.append(f"{r['param']} / {r['scope']}: '{r['status']}' without a page")
        by_key[(r['param'], r['scope'])].append(r)
    used = 0
    for system, cfg in PHASE8_CONFIGS.items():
        for key, value in sorted(cfg.items()):
            if key == 'system_name' or key.startswith(ON_OFF):
                continue
            used += 1
            hits = by_key.get((key, system), [])
            if not hits:
                bad.append(f"{key} / {system}: no row")
            elif not any(same(r['value_in_code'], value) for r in hits):
                bad.append(f"{key} / {system}: the code has {value!r}, the table {hits[0]['value_in_code']!r}")
    if '--summary' in sys.argv:
        for scope in ('system', 'country'):
            c = collections.Counter(r['status'] for r in rows if r['kind'] == scope)
            print(scope, dict(c))
    print(f"{used} values in {len(PHASE8_CONFIGS)} systems, {len(rows)} rows, {len(bad)} problems")
    for b in bad[:40]:
        print('  ' + b)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

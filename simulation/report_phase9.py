#!/usr/bin/env python3
"""Turn output/compare_phase9.json into tables people can read: output/phase9_tables.md.

    python3 report_phase9.py [--data output/compare_phase9.json] [--out output/phase9_tables.md]
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LABEL = dict(median_net_income='Median income', median_less_effort='Median income less the value of extra effort',
             median_consumption='Median spending', bottom_tenth='Income of the lowest tenth',
             consumption_tenth='Spending of the lowest tenth', poverty_absolute='Poor by income',
             poverty_consumption='Poor by spending', gini_net='Inequality of income (Gini)',
             median_wealth='Median wealth', top1_wealth='Wealth share of the top 1%', output='Output per adult',
             harm_uncompensated='Harm not paid for', harm_caused='Harm caused')
PERCENT = ('poverty_absolute', 'poverty_consumption', 'top1_wealth', 'harm_uncompensated', 'poverty_old')
OURS = ('LS_A', 'LS_B')


def show(key, v):
    if v is None:
        return 'n/a'
    if key in PERCENT:
        return f'{100 * v:.1f}%'
    if key.startswith('gini'):
        return f'{v:.3f}'
    return f'{v:,.0f}'


def table(head, rows):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
                     + ['| ' + ' | '.join(r) + ' |' for r in rows]) + '\n'


def split(shares, hold):
    """(variants where the first system is ahead, where it is behind, where neither is clear)"""
    ahead = [v for v, s in shares.items() if s >= hold]
    behind = [v for v, s in shares.items() if s <= 1 - hold]
    return ahead, behind, [v for v in shares if v not in ahead and v not in behind]


def names(variants):
    return ', '.join(variants) if 0 < len(variants) <= 8 else str(len(variants)) + (' variants' if variants else '')


def reading(shares, verdict, hold):
    ahead, behind, unclear = split(shares, hold)
    if verdict == 'holds':
        return 'better' if ahead else 'worse'
    if max(shares.values()) == min(shares.values()) == 0.5:
        return 'same'
    return f'{verdict} ({len(ahead)} better, {len(behind)} worse, {len(unclear)} unclear)'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(HERE, 'output', 'compare_phase9.json'))
    ap.add_argument('--out', default=os.path.join(HERE, 'output', 'phase9_tables.md'))
    a = ap.parse_args(argv)
    with open(a.data) as f:
        d = json.load(f)
    hold, wins = d['hold'], d['wins_years_31_40']
    keys = [k for k in LABEL if k in d['better']]
    main_means = d['means']['main']
    systems = sorted(main_means, key=lambda s: -main_means[s]['median_net_income'][1])
    out = ['# Phase 9: all tables', '',
           'Written by `report_phase9.py` from `compare_phase9.json`. Do not edit. What it means is in [RESULTS.md](../RESULTS.md).',
           '', f"{len(d['seeds'])} seeds, {d['draws']} random draws of all inputs, {len(d['variants'])} variants. "
           'US dollars of 2025 per adult and year with growth taken out, mean of years 31 to 40.', '',
           '## Every system, main run', '']
    cols = [k for k in keys if k != 'harm_caused'] + ['poverty_old', 'hours']
    name = dict(LABEL, poverty_old='Poor by income, 65 and older', hours='Hours')
    out.append(table(['System'] + [name[k] for k in cols],
                     [[s] + [f'{main_means[s][k][1]:.2f}' if k == 'hours' else show(k, main_means[s][k][1])
                             for k in cols] for s in systems]))
    for ls in OURS:
        out += [f'## {ls} against every other system', '',
                f'"better" or "worse": the same side wins at least {hold:.0%} of the seeds in every variant. '
                '"flips": each side wins in at least one variant. "open": anything else.', '']
        rows = [s for s in systems if f'{ls} vs {s}' in wins]
        out.append(table(['Against'] + [LABEL[k] for k in keys],
                         [[s] + [reading(wins[f'{ls} vs {s}'][k], d['verdicts'][f'{ls} vs {s}'][k], hold)
                                 for k in keys] for s in rows]))
        us = f'{ls} vs US'
        out += [f'### {ls} against the US rules: variants that change the answer', '']
        rows = []
        for k in keys:
            ahead, behind, unclear = split(wins[us][k], hold)
            rows.append([LABEL[k], names(ahead), names(behind), names(unclear)])
        out.append(table(['Outcome', 'Better in', 'Worse in', 'Unclear in'], rows))
    out += ['## The variants', '', table(['Name', 'What it asks', 'Median income LS_A', 'LS_B', 'US'], [
        [v, q] + [show('median_net_income', d['means'][v][s]['median_net_income'][1]) for s in ('LS_A', 'LS_B', 'US')]
        for v, q in sorted(d['variants'].items())])]
    with open(a.out, 'w') as f:
        f.write('\n'.join(out).rstrip('\n') + '\n')
    print(f'{a.out}: {len(systems)} systems')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

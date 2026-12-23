#!/usr/bin/env python3
"""Holdout backtest of the Phase 8 model on country data.

The validate_*_backtest.py scripts set wage_dispersion_mult by hand for each
period next to the target Gini, so they are fits. Here the multiplier is fitted
on training data only and the model then predicts data it has not seen.

Inputs (data/holdout/*.json), one common setting for every country and year:
  income_tax_rate = tax_gdp (flat income tax, tax_type 'income')
  welfare_rate    = cash_transfers_gdp / tax_gdp, capped at 1
  unemployment_rate = unemployment
  all other keys: PHASE8_DEFAULTS plus the module's neutral values.
The only fitted number is wage_dispersion_mult, on [1, 10] (the range the
model accepts). The outcome is gini_disposable_income.

Years: the years with a disposable Gini where every input exists within 2 years
(nearest year, the earlier one on a tie); up to 5 of them spread over the range.

Tests:
  A forward:  fit on the first year, predict all later years.
  B backward: fit on the last year, predict all earlier years.
  C leave one country out: one multiplier such that the mean model Gini of the
    other countries' latest years equals their mean actual Gini; predict this
    country's latest year.
Baselines: A and B "no change from the fitted year"; C "mean of the other
countries".

Pre-registered rule (written before the first run): the model shows skill only
if its mean absolute error over all held-out points (pooled) is strictly below
the baseline's in A, in B and in C.

Change (for sign and correlation):
  A, B: predicted = model(year) - model(fitted year); actual = data(year) -
        data(fitted year).
  C:    predicted = model - mean of the others; actual = data - that mean.
gini_market_income is compared where a market series exists. It is reported
only and is not part of the rule (the market series use other income concepts).

Fit seeds are 1 and 2, prediction seeds 11 to 15, 120 steps per run.

Exit code: 0 = skill shown, 2 = not shown, 1 = code or data error.
"""
import argparse
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Optional, Sequence, Tuple

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'src'))
sys.path.insert(0, HERE)

import comparison_phase8 as p8  # noqa: E402

STEPS = 120
p8.STEPS = STEPS
p8.SHADOW_LEDGER = False  # an observer only; off for speed

DATA_DIR = os.path.join(HERE, 'data', 'holdout')
OUT_PATH = os.path.join(HERE, 'output', 'holdout.json')
FIT_SEEDS = (1, 2)
PRED_SEEDS = (11, 12, 13, 14, 15)
BOUNDS = (1.0, 10.0)
HALVINGS = 7
MAX_YEARS = 5
MAX_GAP = 2
INPUT_KEYS = ('tax_gdp', 'cash_transfers_gdp', 'unemployment')

Inputs = Tuple[float, float, float]        # income_tax_rate, welfare_rate, unemployment_rate
RunKey = Tuple[Inputs, float, int]         # inputs, multiplier, seed
Cache = Dict[RunKey, Tuple[float, float]]  # -> (gini disposable, gini market)


def nearest(series: Dict[int, float], year: int) -> Optional[int]:
    """Year of `series` closest to `year` within MAX_GAP, or None."""
    near = [y for y in series if abs(y - year) <= MAX_GAP]
    return min(near, key=lambda y: (abs(y - year), y)) if near else None


def spread(years: Sequence[int]) -> List[int]:
    """Up to MAX_YEARS of `years`, spread evenly over their range."""
    if len(years) <= MAX_YEARS:
        return list(years)
    picked = {min(years, key=lambda y: (abs(y - t), y))
              for t in np.linspace(years[0], years[-1], MAX_YEARS)}
    return sorted(picked)


def load_countries() -> Tuple[Dict[str, List[dict]], Dict[str, str]]:
    """Read the data files. Returns (points per country, excluded countries)."""
    countries: Dict[str, List[dict]] = {}
    excluded: Dict[str, str] = {}
    for fname in sorted(os.listdir(DATA_DIR)):
        if not fname.endswith('.json'):
            continue
        with open(os.path.join(DATA_DIR, fname), encoding='utf-8') as f:
            raw = json.load(f)
        name = raw['country']
        series = {k: {int(e['year']): float(e['value']) for e in v}
                  for k, v in raw['series'].items()}
        gini = series.get('gini_disposable', {})
        market = series.get('gini_market', {})
        usable = [y for y in sorted(gini)
                  if all(nearest(series.get(k, {}), y) is not None for k in INPUT_KEYS)]
        if len(usable) < 2:
            missing = [k for k in ('gini_disposable',) + INPUT_KEYS if not series.get(k)]
            excluded[name] = ('no data for ' + ', '.join(missing) if missing
                              else 'fewer than 2 years with all inputs')
            continue
        points = []
        for year in spread(usable):
            used = {k: nearest(series[k], year) for k in INPUT_KEYS}
            tax, cash, unemp = (series[k][used[k]] for k in INPUT_KEYS)
            if not (0 < tax < 1 and 0 <= unemp < 1 and cash >= 0):
                raise ValueError(f'{name} {year}: input out of range {tax} {cash} {unemp}')
            market_year = nearest(market, year)
            points.append({
                'year': year, 'gini': gini[year], 'input_years': used,
                'inputs': (tax, min(1.0, cash / tax), unemp),
                'welfare_cap_binds': cash / tax > 1.0,
                'market_year': market_year,
                'market': None if market_year is None else market[market_year],
            })
        countries[name] = points
    return countries, excluded


def config_for(inputs: Inputs, mult: float) -> dict:
    """The common config with one year's inputs and the multiplier."""
    tax, welfare, unemp = inputs
    return dict(
        p8.PHASE8_DEFAULTS, system_name='holdout', tax_type='income',
        use_progressive_tax=False, economies_of_scale=p8._NEUTRAL_EOS,
        monopoly_markup_max=p8._NEUTRAL_MMM, banking_multiplier=p8._NEUTRAL_BNK,
        inheritance_rate=p8._NEUTRAL_IHR, income_tax_rate=tax, welfare_rate=welfare,
        unemployment_rate=unemp, wage_dispersion_mult=mult)


def simulate(key: RunKey) -> Tuple[float, float]:
    """One run. Returns (Gini of disposable income, Gini of market income)."""
    inputs, mult, seed = key
    res = p8.run_phase8(*p8.gen_population(seed), seed, config_for(inputs, mult))
    if not res.get('completed'):
        raise RuntimeError(f'run failed: {key}: {res.get("run_error") or res.get("error")}')
    return res['gini_disposable_income'], res['gini_market_income']


def run_missing(keys: Sequence[RunKey], cache: Cache,
                pool: Optional[ProcessPoolExecutor]) -> None:
    """Run every key not yet in the cache."""
    todo = sorted(set(keys) - set(cache))
    results = pool.map(simulate, todo) if pool else map(simulate, todo)
    cache.update(zip(todo, results))


def mean_gini(cache: Cache, inputs: Inputs, mult: float, seeds: Sequence[int],
              which: int = 0) -> float:
    """Mean over seeds of one Gini (0 disposable, 1 market)."""
    return float(np.mean([cache[(inputs, mult, s)][which] for s in seeds]))


def solve(fits: Dict[str, List[dict]], cache: Cache,
          pool: Optional[ProcessPoolExecutor]) -> Dict[str, dict]:
    """Bisect the multiplier for every fit, in shared rounds.

    Each fit is a list of training points; the root is where the mean of
    (model Gini - actual Gini) over them is zero.
    """
    def errors(mults: Dict[str, float]) -> Dict[str, float]:
        run_missing([(pt['inputs'], m, s) for n, m in mults.items()
                     for pt in fits[n] for s in FIT_SEEDS], cache, pool)
        return {n: float(np.mean([mean_gini(cache, pt['inputs'], m, FIT_SEEDS) - pt['gini']
                                  for pt in fits[n]])) for n, m in mults.items()}

    low = errors({n: BOUNDS[0] for n in fits})
    high = errors({n: BOUNDS[1] for n in fits})
    out: Dict[str, dict] = {}
    bracket = {}
    for n in fits:
        if low[n] >= 0:
            out[n] = {'mult': BOUNDS[0], 'bound': 'low'}
        elif high[n] <= 0:
            out[n] = {'mult': BOUNDS[1], 'bound': 'high'}
        else:
            bracket[n] = [BOUNDS[0], low[n], BOUNDS[1], high[n]]
    for _ in range(HALVINGS):
        mid = {n: (b[0] + b[2]) / 2 for n, b in bracket.items()}
        for n, err in errors(mid).items():
            i = 0 if err < 0 else 2
            bracket[n][i:i + 2] = [mid[n], err]
    for n, (lo, e_lo, hi, e_hi) in bracket.items():
        out[n] = {'mult': round(lo - e_lo * (hi - lo) / (e_hi - e_lo), 3), 'bound': None}
    return out


def build_cases(countries: Dict[str, List[dict]]) -> List[dict]:
    """Every held-out point of tests A, B and C with its training points."""
    cases = []
    for name, pts in countries.items():
        others = [p[-1] for n, p in countries.items() if n != name]
        for test, train, held in (('A', pts[0], pts[1:]), ('B', pts[-1], pts[:-1])):
            for pt in held:
                cases.append({'test': test, 'country': name, 'fit': f'{test}:{name}',
                              'train': [train], 'point': pt})
        cases.append({'test': 'C', 'country': name, 'fit': f'C:{name}',
                      'train': others, 'point': pts[-1]})
    return cases


def predict(cases: List[dict], fitted: Dict[str, dict], cache: Cache,
            pool: Optional[ProcessPoolExecutor]) -> List[dict]:
    """Predict every case with the prediction seeds and score it."""
    keys = []
    for c in cases:
        m = fitted[c['fit']]['mult']
        pts = [c['point']] + (c['train'] if c['test'] != 'C' else [])
        keys += [(pt['inputs'], m, s) for pt in pts for s in PRED_SEEDS]
    run_missing(keys, cache, pool)
    rows = []
    for c in cases:
        m, pt = fitted[c['fit']]['mult'], c['point']
        model = mean_gini(cache, pt['inputs'], m, PRED_SEEDS)
        base = float(np.mean([t['gini'] for t in c['train']]))
        if c['test'] == 'C':
            model_change = model - base
            fit_year = None
        else:
            train = c['train'][0]
            model_change = model - mean_gini(cache, train['inputs'], m, PRED_SEEDS)
            fit_year = train['year']
        actual_change = pt['gini'] - base
        row = {
            'test': c['test'], 'country': c['country'], 'year': pt['year'],
            'fit_year': fit_year, 'actual': pt['gini'], 'model': model,
            'baseline': base, 'model_error': abs(model - pt['gini']),
            'baseline_error': abs(base - pt['gini']),
            'predicted_change': model_change, 'actual_change': actual_change,
            'sign_right': bool(np.sign(model_change) == np.sign(actual_change)),
        }
        if pt['market'] is not None:
            market = mean_gini(cache, pt['inputs'], m, PRED_SEEDS, 1)
            row.update({'market_actual': pt['market'], 'market_model': market,
                        'market_model_error': abs(market - pt['market'])})
            base_years = [t for t in c['train'] if t['market'] is not None]
            if base_years:
                mbase = float(np.mean([t['market'] for t in base_years]))
                row['market_baseline_error'] = abs(mbase - pt['market'])
        rows.append(row)
    return rows


def score(rows: List[dict]) -> dict:
    """Pooled errors, sign hits, correlation and per-country results of one test."""
    by_country = {}
    for name in sorted({r['country'] for r in rows}):
        sub = [r for r in rows if r['country'] == name]
        model = float(np.mean([r['model_error'] for r in sub]))
        base = float(np.mean([r['baseline_error'] for r in sub]))
        by_country[name] = {'points': len(sub), 'model_mae': model, 'baseline_mae': base,
                            'model_beats_baseline': model < base,
                            'signs_right': sum(r['sign_right'] for r in sub)}
    x = [r['predicted_change'] for r in rows]
    y = [r['actual_change'] for r in rows]
    corr = float(np.corrcoef(x, y)[0, 1]) if np.std(x) > 0 and np.std(y) > 0 else None
    market = [r for r in rows if 'market_baseline_error' in r]
    return {
        'points': len(rows),
        'model_mae': float(np.mean([r['model_error'] for r in rows])),
        'baseline_mae': float(np.mean([r['baseline_error'] for r in rows])),
        'countries': len(by_country),
        'countries_model_beats_baseline': sum(v['model_beats_baseline']
                                              for v in by_country.values()),
        'signs_right': sum(r['sign_right'] for r in rows),
        'change_correlation': corr,
        'market_points': len(market),
        'market_model_mae': (float(np.mean([r['market_model_error'] for r in market]))
                             if market else None),
        'market_baseline_mae': (float(np.mean([r['market_baseline_error'] for r in market]))
                                if market else None),
        'by_country': by_country,
    }


def rounded(obj: object) -> object:
    """Round every float in a nested structure to 4 decimals."""
    if isinstance(obj, float):
        return round(obj, 4)
    if isinstance(obj, dict):
        return {k: rounded(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(v) for v in obj]
    return obj


def report(countries: Dict[str, List[dict]], excluded: Dict[str, str],
           fitted: List[dict], rows: List[dict], tests: Dict[str, dict]) -> None:
    """Print inputs, fitted values, predictions and errors in separate tables."""
    for name, why in excluded.items():
        print(f'Excluded: {name} ({why})')
    print('\nINPUTS (year used for tax / cash / unemployment)')
    for name, pts in countries.items():
        for pt in pts:
            tax, wel, unemp = pt['inputs']
            used = '/'.join(str(pt['input_years'][k]) for k in INPUT_KEYS)
            cap = '  welfare cap binds' if pt['welfare_cap_binds'] else ''
            print(f'  {name:<15}{pt["year"]}  tax={tax:.3f} welfare={wel:.3f} '
                  f'unemp={unemp:.3f}  [{used}]{cap}')
    print('\nFITTED wage_dispersion_mult (training data only)')
    for f in fitted:
        year = 'others, latest' if f['fit_year'] is None else str(f['fit_year'])
        bound = f'  HIT {f["bound"].upper()} BOUND' if f['bound'] else ''
        print(f'  {f["test"]}  {f["country"]:<15}{year:<16}{f["mult"]:>7.3f}{bound}')
    print('\nPREDICTED Gini of disposable income (held-out points)')
    print('     country        year  actual  model  base   err_m  err_b  sign')
    for r in rows:
        print(f'  {r["test"]}  {r["country"]:<15}{r["year"]}  {r["actual"]:.3f}  '
              f'{r["model"]:.3f}  {r["baseline"]:.3f}  {r["model_error"]:.3f}  '
              f'{r["baseline_error"]:.3f}  {"yes" if r["sign_right"] else "no"}')
    for test, s in tests.items():
        print(f'\nTEST {test} by country (mean absolute error)')
        for name, v in s['by_country'].items():
            print(f'  {name:<15} model={v["model_mae"]:.4f} baseline={v["baseline_mae"]:.4f} '
                  f'signs {v["signs_right"]}/{v["points"]}'
                  f'{"  model better" if v["model_beats_baseline"] else ""}')
        corr = s['change_correlation']
        print(f'  OVERALL model={s["model_mae"]:.4f} baseline={s["baseline_mae"]:.4f} '
              f'on {s["points"]} points; model better in '
              f'{s["countries_model_beats_baseline"]}/{s["countries"]} countries; '
              f'signs {s["signs_right"]}/{s["points"]}; change correlation '
              f'{"n/a" if corr is None else format(corr, ".3f")}')
        if s['market_points']:
            print(f'  market income (not in the rule): model={s["market_model_mae"]:.4f} '
                  f'baseline={s["market_baseline_mae"]:.4f} on {s["market_points"]} points')


def write_tables(d: dict, path: str) -> None:
    """The same results for people to read: what was fitted and what was predicted, apart."""
    names = {'A': 'A, fitted on the first year, later years predicted',
             'B': 'B, fitted on the last year, earlier years predicted',
             'C': 'C, fitted on the other eight countries, this country predicted'}
    bound = {'low': 'at the lower limit', 'high': 'at the upper limit', None: ''}
    row = lambda cells: '| ' + ' | '.join(str(c) for c in cells) + ' |'
    head = lambda *cells: [row(cells), row(['---'] * len(cells))]
    out = ['# Holdout backtest of the Phase 8 model', '',
           'Written by `validate_holdout.py` from the same run as `holdout.json`. The outcome is the Gini of disposable income. '
           'The simple guess is "no change" in A and B, and the mean of the other countries in C.', '',
           f'**{"Skill shown" if d["skill_shown"] else "No skill shown"}** (rule: {d["rule"]}). Not run: '
           + '; '.join(f'{c} ({why})' for c, why in sorted(d['excluded'].items())) + '.', '',
           '## Fitted', '', 'One number per line, the spread of wages. It was chosen to meet the Gini of the fit year, so these years test nothing.', '',
           *head('Test', 'Country', 'Fit year', 'Spread of wages', 'Limit reached')]
    out += [row([f['test'], f['country'], f['fit_year'] or 'none', f'{f["mult"]:.3f}', bound[f['bound']]]) for f in d['fitted']]
    out += ['', '## Predicted: mean error', '',
            *head('Test', 'Country', 'Years predicted', 'Model error', 'Error of the simple guess', 'Model better', 'Direction right')]
    for t in 'ABC':
        s = d['tests'][t]
        out += [row([t, c, v['points'], f'{v["model_mae"]:.3f}', f'{v["baseline_mae"]:.3f}', 'yes' if v['model_beats_baseline'] else 'no',
                     f'{v["signs_right"]} of {v["points"]}']) for c, v in sorted(s['by_country'].items())]
        out.append(row([t, '**all**', s['points'], f'**{s["model_mae"]:.3f}**', f'**{s["baseline_mae"]:.3f}**',
                        f'{s["countries_model_beats_baseline"]} of {s["countries"]}', f'{s["signs_right"]} of {s["points"]}']))
    for t in 'ABC':
        out += ['', f'## Predicted, test {names[t]}', '', *head('Country', 'Year', 'Actual', 'Model', 'Simple guess', 'Model error', 'Error of the guess')]
        out += [row([r['country'], r['year'], *(f'{r[k]:.3f}' for k in ('actual', 'model', 'baseline', 'model_error', 'baseline_error'))])
                for r in d['predicted'] if r['test'] == t]
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')


def run(jobs: int) -> int:
    """Fit, predict, report and write the result file. Returns the exit code."""
    countries, excluded = load_countries()
    if len(countries) < 2:
        raise ValueError('need at least 2 usable countries')
    cases = build_cases(countries)
    fits = {c['fit']: c['train'] for c in cases}
    cache: Cache = {}
    pool = ProcessPoolExecutor(max_workers=jobs) if jobs > 1 else None
    try:
        solved = solve(fits, cache, pool)
        rows = predict(cases, solved, cache, pool)
    finally:
        if pool:
            pool.shutdown()
    fitted = []
    for key, val in solved.items():
        test, name = key.split(':', 1)
        fit_year = None if test == 'C' else fits[key][0]['year']
        fitted.append(dict(val, test=test, country=name, fit_year=fit_year))
    fitted.sort(key=lambda f: (f['test'], f['country']))
    rows.sort(key=lambda r: (r['test'], r['country'], r['year']))
    tests = {t: score([r for r in rows if r['test'] == t]) for t in ('A', 'B', 'C')}
    skill = all(s['model_mae'] < s['baseline_mae'] for s in tests.values())
    report(countries, excluded, fitted, rows, tests)

    result = {
        'rule': 'skill if pooled model MAE < baseline MAE in A, B and C',
        'skill_shown': skill,
        'settings': {'steps': STEPS, 'fit_seeds': FIT_SEEDS, 'prediction_seeds': PRED_SEEDS,
                     'mult_bounds': BOUNDS},
        'excluded': excluded, 'inputs': countries, 'fitted': fitted,
        'predicted': rows, 'tests': tests,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(rounded(result), f, indent=1, sort_keys=True)
        f.write('\n')
    write_tables(rounded(result), os.path.join(os.path.dirname(OUT_PATH), 'holdout_tables.md'))
    print(f'\nVERDICT: {"skill shown" if skill else "NO skill shown"} under the rule '
          f'({len(cache)} simulation runs)')
    return 0 if skill else 2


def main() -> int:
    """Parse arguments and run; any error gives exit code 1."""
    parser = argparse.ArgumentParser(description='Holdout backtest of the Phase 8 model.')
    parser.add_argument('--jobs', type=int, default=1, help='worker processes')
    try:
        args = parser.parse_args()
    except SystemExit as e:
        return 0 if e.code == 0 else 1
    start = time.time()
    try:
        code = run(max(1, args.jobs))
    except Exception:
        traceback.print_exc()
        return 1
    print(f'elapsed {time.time() - start:.0f} s', file=sys.stderr)
    return code


if __name__ == '__main__':
    sys.exit(main())

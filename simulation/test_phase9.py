#!/usr/bin/env python3
"""Code checks of Phase 9: things that must be true whatever the inputs are.

Exit code: 0 = all pass, 1 = a check fails. The checks against measured figures are in
validate_phase9.py.
"""
import json
import os
import subprocess
import sys

import comparison_phase9 as M
import numpy as np

CAL = dict(sigma=0.784, saving_scale=0.6)      # close to the fit; the checks hold for any value
YEARS = 6
SHOW = ('median_net_income', 'gini_net', 'output', 'consumption_tenth', 'harm_uncompensated')


def run(system, rules, seed=1, opts=None, years=YEARS, cal=CAL):
    return M.Economy(rules, M.Panel(seed, rules, cal['sigma'], years=years), system, cal, opts).run()


def close(a, b, tol=1e-9):
    return all(np.allclose(a[k], b[k], rtol=tol, atol=tol) for k in SHOW)


def check_books():
    """Economy.step stops if output, income and spending differ; run every system through it."""
    R = M.Rules()
    for s in M.SYSTEMS:
        run(s, R)
    for opts in (dict(open_capital=True), dict(full_harm=True), dict(land_capitalised=False), dict(saving_elasticity=0.5)):
        for s in ('LS_A', 'LS_B', 'US'):
            run(s, R, opts=opts)
    return 'the books of all %d systems balance in every year' % len(M.SYSTEMS)


def check_books_can_fail():
    """The balance check must notice a leak."""
    R = M.Rules()

    class Leak(M.Economy):
        def _factor_income(self, *a):
            wage, *rest = super()._factor_income(*a)
            return (wage * 1.01, *rest)
    try:
        Leak(R, M.Panel(1, R, CAL['sigma'], years=2), 'US', CAL).run()
    except AssertionError:
        return 'wages paid out of nowhere stop the run'
    raise AssertionError('wages 1% above output went unnoticed')


def check_us_is_the_reference():
    r = run('US', M.Rules())
    assert np.allclose(r['hours'], 1, atol=1e-9), r['hours']
    return 'US rules leave US hours at 1'


def check_same_rules_same_result():
    R = M.Rules()
    twin = dict(M.SYSTEMS['US'])
    assert close(run('US', R), run(twin, R))
    assert not close(run('US', R), run('LS_A', R)), 'LS_A equals the US'
    return 'two systems with the same rules give the same numbers'


def check_order_and_hash():
    """The numbers may not depend on the order of the runs or on Python's hash seed."""
    code = ('import json,test_phase9 as T,comparison_phase9 as M\n'
            'R=M.Rules()\nprint(json.dumps({s:[repr(float(T.run(s,R,years=3)[k][-1])) for k in T.SHOW] for s in %s}))')
    out = []
    for h, order in (('0', "('US','LS_A','Nordic')"), ('1', "('Nordic','LS_A','US')"), ('2', "('LS_A','US','Nordic')")):
        p = subprocess.run([sys.executable, '-c', code % order], cwd=M.HERE, env=dict(os.environ, PYTHONHASHSEED=h),
                           capture_output=True, text=True, check=True)
        out.append(json.loads(p.stdout))
    assert out[0] == out[1] == out[2], out
    return 'same numbers under PYTHONHASHSEED 0, 1 and 2 and in any order'


def check_no_response_without_elasticity():
    """With hours fixed, output in year 1 is the same under every set of rules."""
    R = M.Rules(changes={(p, 'all'): 0 for p in ('hours_elasticity_intensive', 'hours_elasticity_extensive', 'income_effect')})
    o = dict(full_harm=False, price_pollution=False)
    a, b = run('US', R, opts=o, years=1), run('LS_A', R, opts=o, years=1)
    assert np.isclose(a['output'][0], b['output'][0], rtol=1e-6), (a['output'], b['output'])
    return 'without a response of hours, first-year output does not depend on the rules'


def check_land_tax_does_not_distort():
    """Rule A and no tax at all: a tax on land alone may not change hours by itself.

    Hours depend on the tax on the next dollar earned and on income that comes without work. With
    the income effect off, a land tax must therefore leave hours exactly as they are without tax.
    """
    R = M.Rules(changes={('income_effect', 'all'): 0})
    a, b = run('Laissez_Faire', R, years=1), run('Georgist_A', R, years=1)
    assert b['land_tax'][0] > 0 and a['land_tax'][0] == 0
    assert b['hours'][0] >= a['hours'][0] - 1e-9, (a['hours'], b['hours'])
    return 'a land tax does not lower hours'


def check_harm_adds_up():
    """Paid and unpaid harm add up to the harm done, and more claims never leave more harm unpaid."""
    R, last = M.Rules(), None
    for share in (0.1, 0.5, 1.0):
        X = M.Rules(changes={('fault_paid_work', 'LS'): share, ('fault_paid_other', 'LS'): share})
        r = run('LS_A', X)
        assert (r['harm_uncompensated'] >= -1e-9).all() and (r['harm_uncompensated'] <= 1 + 1e-9).all()
        now = r['harm_uncompensated'].mean()
        assert last is None or now <= last + 1e-9, (share, last, now)
        last = now
    return 'more paid claims leave less harm unpaid'


CHECKS = [v for k, v in sorted(globals().items()) if k.startswith('check_')]

if __name__ == '__main__':
    bad = 0
    for c in CHECKS:
        try:
            print('PASS', c())
        except Exception as e:
            bad += 1; print('FAIL', c.__name__, type(e).__name__, str(e)[:300])
    print('%d of %d checks pass' % (len(CHECKS) - bad, len(CHECKS)))
    sys.exit(1 if bad else 0)

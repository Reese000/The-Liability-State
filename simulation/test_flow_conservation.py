"""Declared-flow conservation for Phase 8 (D20 / D21).

Every change in total bal is either an xf transfer (zero-sum) or an external
credit declared through credit_ext. Per step, the residual must be ~0.
Checks:
  1. Baseline, bridge on, money creation off: 0 violations.
  2. Baseline, bridge on, money creation on: 0 violations, declared credit > 0.
  3. Injected unlogged write in a temp copy: violations > 0 (the check can see drift).
Run from simulation/:  python -B test_flow_conservation.py
"""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

RUN = r'''
import sys, json
sys.path.insert(0, sys.argv[1])
import comparison_phase8 as c8
from comparison_phase6 import gen_population
cfg = c8.PHASE8_CONFIGS['Pure_Georgist'].copy()
cfg['use_harberger'] = True
cfg['money_creation_rate'] = float(sys.argv[2])
w, r, b = gen_population(42)
res = c8.run_phase8([dict(d) for d in w], [dict(d) for d in r], [dict(d) for d in b], 42, cfg)
print(json.dumps({'viol': res['flow_violations'], 'max': res['flow_residual_max'], 'ext': res['declared_external_credit'], 'wealth': res['wealth']}))
'''

def run(sim_dir, money):
    out = subprocess.run([sys.executable, '-B', '-c', RUN, sim_dir, str(money)],
                         capture_output=True, text=True, cwd=sim_dir)
    if out.returncode != 0:
        raise SystemExit('run failed: ' + out.stderr[-800:])
    import json
    return json.loads(out.stdout.strip().splitlines()[-1])

failures = []
base = run(HERE, 0.0)
print('baseline no creation', base)
if base['viol'] != 0: failures.append('baseline no creation has violations')
on = run(HERE, 1000.0)
print('baseline with creation', on)
if on['viol'] != 0: failures.append('creation run has violations')
if on['ext'] <= 0: failures.append('creation run declared no external credit')
if abs((on['wealth'] - base['wealth']) - on['ext']) > 1.0: failures.append('declared credit does not equal wealth change: ' + str((on['wealth'] - base['wealth'], on['ext'])))

tmp = tempfile.mkdtemp(prefix='flowdrift_')
try:
    src = open(os.path.join(HERE, 'comparison_phase8.py'), encoding='utf-8').read().replace('\r\n', '\n')
    marker = '        _flow_check()\n'
    i = src.index(marker, src.index('for step in range(1, STEPS + 1):'))
    src = src[:i + len(marker)] + "        bal['sys'] += 1000.0  # injected unlogged write (test)\n" + src[i + len(marker):]
    os.makedirs(os.path.join(tmp, 'drift'), exist_ok=True)
    open(os.path.join(tmp, 'drift', 'comparison_phase8.py'), 'w', encoding='utf-8').write(src)
    for name in os.listdir(HERE):
        if name.endswith('.py') and name != 'comparison_phase8.py':
            shutil.copy(os.path.join(HERE, name), os.path.join(tmp, 'drift', name))
    shutil.copytree(os.path.join(HERE, 'src'), os.path.join(tmp, 'drift', 'src'), dirs_exist_ok=True)
    drift = run(os.path.join(tmp, 'drift'), 0.0)
    print('injected drift', drift)
    if drift['viol'] <= 0: failures.append('injected unlogged write was not detected')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

if failures:
    print('FAIL', failures)
    sys.exit(1)
print('PASS flow conservation: baseline 0, creation run 0 with declared credit, injected drift detected')

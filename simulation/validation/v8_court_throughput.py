#!/usr/bin/env python3
"""
V8 -- Court System Throughput and Docket Dynamics
=================================================

Spec: VALIDATION_FRAMEWORK.md section 6.4 (with sections 1.1 to 1.3 and 10).

Harms arrive each tick. The harmed party decides whether to file, from the
expected award, the fee, the legal costs and the expected wait. After filing,
the two parties settle if their expected values leave room for a deal.
Unsettled cases queue in the FIFO courts of src/mechanics/courts.py. The loser
of a judgment decides whether an appeal is worth its cost. So the fee and
settlement elasticities are results of the run, not inputs.

Rules taken from the book (2_Laws_and_Functions): the loser pays 100% of the
winner's legal costs (04, "Loser Pays"; 05, Mechanism 1); an appeal goes to a
competing court (04). The chapters give no court deadlines and no filing fee.
The litigation bond (05, Mechanism 2) is returned and can be insured, and its
$10k is given as an example, so it is not modelled as a cost.

Pre-registration: the parameter block and seed list below were written before
the first run. Changes made after that (bug fixes only; parameters, seeds and
thresholds untouched):
  - Appeal decision: one term of the loser-pays fee shift was missing, against
    the rule stated above. Fixed. The first run gave an appeal rate of 0.996.
    The appeal decisions are also computed in one batch now (speed only), and
    the equilibrium line prints two more diagnostics.

How to read the result:
  - Parties hold noisy, independent views of case strength. Waiting lowers
    the discounted award and adds costs, so the sign of the settlement
    response follows from these assumptions. The size is a result.
  - T2 is judged on the mean over paired seeds against the range in the spec
    table. A bootstrap 95% interval is printed. The spec asks for N=100 runs;
    this stage uses 30 to stay within one minute.
  - Court.tick measures a case's age from filing, so a congested court
    finishes up to max_docket_size cases per tick. That is used as capacity.
  - Appealing parties keep their pre-trial view of the case. They do not learn
    from the ruling, which likely overstates appeals. Left as pre-registered.
  - Court.accept_appeal is not used (it counts a re-heard case twice), so
    appeals are counted at the decision to appeal and are not re-heard.
    Re-hearings therefore add no load to the courts.
  - Later change, to a self-check only: check_mirror() did not call
    forecast(), so it could not catch a mismatch. It does now. No measured
    value changed.

Exit code: 0 all criteria pass, 2 a criterion is missed, 1 code error.
"""

from __future__ import annotations

import math
import random
import sys
import traceback
from pathlib import Path

import numpy as np

_SIM = Path(__file__).resolve().parent.parent
if str(_SIM) not in sys.path:
    sys.path.insert(0, str(_SIM))

from src.mechanics.courts import Case, Court, CourtSystem, Verdict


# ═══════════════════════════════════════════════════════════════════════
#  Parameters (pre-registered)
# ═══════════════════════════════════════════════════════════════════════

SEEDS: list[int] = list(range(8000, 8030))  # assumption: 30 paired seeds

TICKS = 500                # spec 6.4.2: T=500
HARM_RATE = 40.0           # assumption: mean harms per tick (Poisson)
CLAIM = 1000.0             # assumption: one claim size; all money scales with it
FEE_RATE = 0.03            # courts.py: default filing_fee_rate
FEE_RATE_LOW = 0.02        # assumption: low arm of the fee test
FEE_RATE_HIGH = 0.04       # assumption: high arm (courts.py caps the fee at 5%)
LEGAL_COST_RATE = 0.10     # courts.py: legal fees per side = 10% of claim
TIME_COST_RATE = 0.005     # assumption: each side's cost per tick of waiting, share of claim
DISCOUNT_PER_TICK = 0.002  # assumption: a tick is about a week, about 10% a year
BELIEF_SD = 0.15           # assumption: error in a party's view of the liability score
FAIRNESS = 0.8             # courts.py: default fairness_factor
SPEED = 3.0                # courts.py: default speed_factor (least ticks per case)
CASES_PER_COURT = 1        # assumption: max_docket_size (K); courts.py default is 10
N_BASE = 10                # spec 6.4.3: N_courts=10
N_HALF = 5                 # spec 6.4.3: N_courts=5
N_OVERLOAD = 2             # assumption: few courts, so filings exceed capacity
EVIDENCE_RANGE = (0.2, 1.0)    # courts.py: 0.2 is the least evidence accepted
NEGLIGENCE_RANGE = (0.0, 0.5)  # assumption: plaintiff's own fault
WILLFUL_SHARE = 0.10       # assumption: share of harms done willfully
OVERLOAD_WINDOW = 50       # assumption: ticks used to measure queue growth
CONVERGE_WINDOW = 100      # assumption: compare the last two windows of this length
CONVERGE_TOL = 0.10        # assumption: steady if their mean backlog differs by <= 10%
BOOTSTRAP_N = 5000         # assumption: resamples for the T2 intervals

# Spec 6.4.3 thresholds
FEE_ELASTICITY_RANGE = (-0.5, -0.05)
P_MAX = 0.05
APPEAL_MAX = 0.10

# courts.py constants mirrored for the parties' forecasts (checked in run()).
_PRECEDENT = 0.5
_NOISE_WIDTH = (1.0 - FAIRNESS) * 0.4


# ═══════════════════════════════════════════════════════════════════════
#  Parties' forecasts
# ═══════════════════════════════════════════════════════════════════════

_Z, _ZW = np.polynomial.hermite_e.hermegauss(9)
_ZW = _ZW / _ZW.sum()
_U = (np.arange(20) + 0.5) / 20 - 0.5          # court noise, midpoint grid
_WEIGHTS = np.outer(_ZW, np.full(20, 1 / 20))  # (belief node, noise node)


def forecast(score_view: np.ndarray, evidence: np.ndarray, willful: np.ndarray,
             belief_sd: float = BELIEF_SD) -> dict[str, np.ndarray]:
    """What a party expects from trial, given its view of the liability score.

    Returns arrays: award (expected damages), win (chance of a plaintiff
    verdict), lose (chance of a defendant verdict).
    """
    q = score_view[:, None, None] + belief_sd * _Z[None, :, None]
    q = np.clip(np.clip(q, 0, 1) + _NOISE_WIDTH * _U[None, None, :], 0, 1)
    win, lose = q >= 0.6, q < 0.3
    full = CLAIM * (0.5 + 0.5 * evidence) * np.where(willful, 2.0 + 2.0 * evidence, 1.0)
    award = np.where(win, full[:, None, None],
                     np.where(lose, 0.0, CLAIM * q * 0.5))
    return {
        'award': (award * _WEIGHTS).sum(axis=(1, 2)),
        'win': (win * _WEIGHTS).sum(axis=(1, 2)),
        'lose': (lose * _WEIGHTS).sum(axis=(1, 2)),
    }


def liability_score(ev: np.ndarray, care: np.ndarray, fore: np.ndarray,
                    neg: np.ndarray) -> np.ndarray:
    """The liability score of courts.py before court noise and with no bias."""
    return np.clip(0.4 * ev + 0.3 * (1 - care) + 0.2 * fore
                   + 0.1 * _PRECEDENT - 0.2 * neg, 0, 1)


def draw_harms(seed: int) -> list[dict[str, np.ndarray]]:
    """Draw every tick's harms and both parties' forecasts for one seed.

    The same draws are used in every scenario, which pairs the comparisons.
    """
    rng = np.random.default_rng(seed)
    counts = rng.poisson(HARM_RATE, TICKS)
    n = int(counts.sum())
    ev = rng.uniform(*EVIDENCE_RANGE, n)
    care = rng.uniform(0, 1, n)
    fore = rng.uniform(0, 1, n)
    neg = rng.uniform(*NEGLIGENCE_RANGE, n)
    willful = rng.random(n) < WILLFUL_SHARE
    score = liability_score(ev, care, fore, neg)
    view_p = np.clip(score + rng.normal(0, BELIEF_SD, n), 0, 1)
    view_d = np.clip(score + rng.normal(0, BELIEF_SD, n), 0, 1)
    data = {'ev': ev, 'care': care, 'fore': fore, 'neg': neg, 'willful': willful,
            'view_p': view_p, 'view_d': view_d}
    for tag, view in (('p', view_p), ('d', view_d)):
        for key, val in forecast(view, ev, willful).items():
            data[f'{tag}_{key}'] = val
    cuts = np.cumsum(counts)[:-1]
    split = {k: np.split(v, cuts) for k, v in data.items()}
    return [{k: split[k][t] for k in split} for t in range(TICKS)]


def appeals(verdict: np.ndarray, damages: np.ndarray, evidence: np.ndarray,
            willful: np.ndarray, view_p: np.ndarray, view_d: np.ndarray) -> np.ndarray:
    """Which judged cases are appealed by a side that expects it to pay.

    A side appeals if it did not fully win and the expected change in damages
    and legal costs beats the appeal bond of courts.py, lost when the result
    does not improve. A round of fees costs a side nothing if it wins, one fee
    on a split and two if it loses (loser pays). The re-hearing re-allocates
    the first round's costs and adds a second round.
    """
    legal = LEGAL_COST_RATE * CLAIM
    bond = np.maximum(damages * 0.20, CLAIM * 0.05)
    result = np.zeros(len(verdict), bool)
    for view, is_p in ((view_p, True), (view_d, False)):
        f = forecast(view, evidence, willful)
        mine, theirs = (f['win'], f['lose']) if is_p else (f['lose'], f['win'])
        i_won = Verdict.PLAINTIFF_WINS if is_p else Verdict.DEFENDANT_WINS
        i_lost = Verdict.DEFENDANT_WINS if is_p else Verdict.PLAINTIFF_WINS
        lost = verdict == i_lost.value
        paid = np.where(lost, 2 * legal, legal)
        round_cost = legal * (1 - mine + theirs)
        change = (f['award'] - damages) * (1 if is_p else -1)
        p_better = np.where(lost, 1 - theirs, mine)
        gain = change + paid - 2 * round_cost
        result |= (verdict != i_won.value) & (gain > (1 - p_better) * bond)
    return result


# ═══════════════════════════════════════════════════════════════════════
#  One run
# ═══════════════════════════════════════════════════════════════════════

def simulate(harms: list[dict[str, np.ndarray]], seed: int, n_courts: int,
             fee_rate: float = FEE_RATE) -> dict:
    """Run one scenario for TICKS ticks and return its measures."""
    random.seed(seed)           # courts.py draws its noise from `random`
    system = CourtSystem()
    for i in range(n_courts):
        court = Court(f'c{i}', filing_fee_rate=fee_rate, speed_factor=SPEED,
                      fairness_factor=FAIRNESS)
        court.max_docket_size = CASES_PER_COURT
        system.register_court(court)
    courts = list(system.courts.values())
    capacity = n_courts * CASES_PER_COURT
    fee = courts[0].calculate_filing_fee(CLAIM)
    legal = LEGAL_COST_RATE * CLAIM

    backlog = np.zeros(TICKS)
    queued = np.zeros(TICKS)
    filed = settled = 0
    judged: list[tuple] = []
    views: dict[str, tuple[float, float]] = {}
    for t, h in enumerate(harms):
        waiting = sum(len(c.backlog) for c in courts)
        wait = SPEED + waiting / capacity          # public docket information
        disc = math.exp(-DISCOUNT_PER_TICK * wait)
        delay_cost = TIME_COST_RATE * CLAIM * wait

        # Filing: go to trial only if it is worth more than nothing.
        value_p = (disc * h['p_award'] + h['p_win'] * (legal + fee)
                   - h['p_lose'] * legal - legal - delay_cost)
        files = value_p - fee > 0
        # Settlement: the fee is sunk. Deal if the most the defendant would
        # pay is at least the least the plaintiff would take.
        cost_d = (disc * h['d_award'] + h['d_win'] * (legal + fee)
                  - h['d_lose'] * legal + legal + delay_cost)
        deal = files & (cost_d >= value_p)
        filed += int(files.sum())
        settled += int(deal.sum())

        for i in np.nonzero(files & ~deal)[0]:
            case = Case(
                case_id=f'{t}-{i}', plaintiff='p', defendant='d',
                claimed_amount=CLAIM, evidence_strength=float(h['ev'][i]),
                defendant_due_care=float(h['care'][i]),
                foreseeability=float(h['fore'][i]),
                comparative_negligence=float(h['neg'][i]),
                willful=bool(h['willful'][i]))
            court = min(courts, key=lambda c: len(c.backlog) + len(c.docket))
            ok, msg = system.route_case(case, court.court_id, step=t)
            if not ok:
                raise RuntimeError(msg)
            views[case.case_id] = (float(h['view_p'][i]), float(h['view_d'][i]))
            queued[t] += 1

        for court in courts:
            for case in court.tick(t):
                view_p, view_d = views.pop(case.case_id)
                judged.append((case.verdict.value, case.damages_awarded,
                               case.evidence_strength, case.willful,
                               view_p, view_d))
        backlog[t] = sum(len(c.backlog) + len(c.docket) for c in courts)

    cols = [np.array(c) for c in zip(*judged)]
    appeal_rate = float(appeals(*cols).mean()) if judged else 0.0
    last = backlog[-CONVERGE_WINDOW:].mean()
    prev = backlog[-2 * CONVERGE_WINDOW:-CONVERGE_WINDOW].mean()
    w = OVERLOAD_WINDOW
    return {
        'slope': float(np.polyfit(np.arange(w), backlog[:w], 1)[0]),
        'inflow_early': float(queued[:w].mean()),
        'capacity': capacity,
        'backlog': float(backlog[TICKS // 2:].mean()),
        'filings': float(filed),
        'settle_rate': settled / filed if filed else 0.0,
        'appeal_rate': appeal_rate,
        'drift': float(abs(last - prev) / max((last + prev) / 2, capacity)),
        'signed_drift': float((last - prev) / max((last + prev) / 2, capacity)),
    }


# ═══════════════════════════════════════════════════════════════════════
#  Statistics
# ═══════════════════════════════════════════════════════════════════════

def paired_t_greater(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """One-sided paired t-test of mean(a - b) > 0. Returns (t, p).

    Uses P(T > t) = integral of cos^(df-1) from atan(t / sqrt(df)) to pi/2,
    divided by the integral from -pi/2 to pi/2.
    """
    d = np.asarray(a, float) - np.asarray(b, float)
    n = len(d)
    sd = d.std(ddof=1)
    if sd == 0:
        mean = d.mean()
        return (math.copysign(math.inf, mean) if mean else 0.0,
                0.0 if mean > 0 else 1.0)
    t = float(d.mean() / (sd / math.sqrt(n)))

    def area(lo: float) -> float:
        k = 20000
        step = (math.pi / 2 - lo) / k
        x = lo + step * (np.arange(k) + 0.5)
        return float((np.cos(x) ** (n - 2)).sum() * step)

    return t, area(math.atan(t / math.sqrt(n - 1))) / area(-math.pi / 2)


def bootstrap_ci(x: np.ndarray) -> tuple[float, float]:
    """95% bootstrap interval of the mean."""
    rng = np.random.default_rng(0)
    means = x[rng.integers(0, len(x), (BOOTSTRAP_N, len(x)))].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def arc_change(new: np.ndarray, old: np.ndarray) -> np.ndarray:
    """Midpoint percentage change, safe when one side is zero."""
    mid = (new + old) / 2
    return np.divide(new - old, mid, out=np.zeros_like(mid), where=mid != 0)


def check_mirror() -> None:
    """Confirm the parties' forecast matches courts.py when there is no noise.

    Calls liability_score() and forecast() themselves. The cases sit further
    from the verdict cut-offs than the forecast's noise can reach.
    """
    court = Court('probe', fairness_factor=1.0)
    for ev, care, willful in ((0.9, 0.1, True), (0.5, 0.6, False), (0.2, 1.0, False)):
        case = Case('x', 'p', 'd', CLAIM, evidence_strength=ev,
                    defendant_due_care=care, willful=willful)
        court._adjudicate(case, 1)
        score = liability_score(np.array([ev]), np.array([care]),
                                np.array([case.foreseeability]),
                                np.array([case.comparative_negligence]))
        f = forecast(score, np.array([ev]), np.array([willful]), belief_sd=0.0)
        legal = 0.0 if case.verdict == Verdict.SPLIT else LEGAL_COST_RATE * CLAIM
        pairs = ((f['award'][0], case.damages_awarded),
                 (f['win'][0], case.verdict == Verdict.PLAINTIFF_WINS),
                 (f['lose'][0], case.verdict == Verdict.DEFENDANT_WINS),
                 (legal, case.legal_costs))
        if any(abs(mine - court_value) > 1e-6 for mine, court_value in pairs):
            raise AssertionError('forecast() no longer matches courts.py')


# ═══════════════════════════════════════════════════════════════════════
#  Stage
# ═══════════════════════════════════════════════════════════════════════

def run(seeds: list[int] | None = None) -> dict:
    """Run all scenarios over the seeds and judge the six criteria."""
    seeds = list(SEEDS if seeds is None else seeds)
    if len(seeds) < 2:
        raise ValueError('at least two seeds are needed')
    check_mirror()
    arms = {'base': (N_BASE, FEE_RATE), 'half': (N_HALF, FEE_RATE),
            'over': (N_OVERLOAD, FEE_RATE), 'fee_lo': (N_BASE, FEE_RATE_LOW),
            'fee_hi': (N_BASE, FEE_RATE_HIGH)}
    rows: dict[str, list[dict]] = {k: [] for k in arms}
    for seed in seeds:
        harms = draw_harms(seed)
        for name, (n_courts, fee_rate) in arms.items():
            rows[name].append(simulate(harms, seed, n_courts, fee_rate))

    def col(arm: str, key: str) -> np.ndarray:
        return np.array([r[key] for r in rows[arm]], float)

    criteria: list[dict] = []

    def add(name: str, tier: str, value: float, threshold: str, passed: bool,
            note: str) -> None:
        criteria.append({'name': name, 'tier': tier, 'value': float(value),
                         'threshold': threshold, 'passed': bool(passed),
                         'note': note})

    slope, inflow = col('over', 'slope'), col('over', 'inflow_early')
    cap = rows['over'][0]['capacity']
    add('Backlog growth', 'T1', slope.mean(), 'd(backlog)/dt > 0',
        bool((inflow > cap).all() and (slope > 0).all()),
        f'cases/tick, ticks 0-{OVERLOAD_WINDOW}; min {slope.min():.3f}; '
        f'queue inflow {inflow.mean():.1f} vs capacity {cap}')

    d_settle = arc_change(col('half', 'settle_rate'), col('base', 'settle_rate'))
    d_back = arc_change(col('half', 'backlog'), col('base', 'backlog'))
    elast = d_settle / d_back if (d_back != 0).all() else np.full(len(seeds), np.nan)
    add('Settlement elasticity', 'T1', elast.mean(), '> 0',
        bool(np.isfinite(elast).all() and elast.mean() > 0
             and d_back.mean() > 0),
        f"settle rate {col('base', 'settle_rate').mean():.3f} -> "
        f"{col('half', 'settle_rate').mean():.3f}, backlog "
        f"{col('base', 'backlog').mean():.1f} -> {col('half', 'backlog').mean():.1f}")

    d_fee = (FEE_RATE_HIGH - FEE_RATE_LOW) / ((FEE_RATE_HIGH + FEE_RATE_LOW) / 2)
    fee_el = arc_change(col('fee_hi', 'filings'), col('fee_lo', 'filings')) / d_fee
    lo, hi = bootstrap_ci(fee_el)
    add('Filing fee elasticity', 'T2', fee_el.mean(), 'in [-0.5, -0.05]',
        FEE_ELASTICITY_RANGE[0] <= fee_el.mean() <= FEE_ELASTICITY_RANGE[1],
        f"95% CI [{lo:.4f}, {hi:.4f}]; filings {col('fee_lo', 'filings').mean():.0f}"
        f" -> {col('fee_hi', 'filings').mean():.0f}")

    b5, b10 = col('half', 'backlog'), col('base', 'backlog')
    t, p = paired_t_greater(b5, b10)
    add('Capacity scaling', 'T1', p, 'Backlog_5 > Backlog_10, p < 0.05',
        p < P_MAX and b5.mean() > b10.mean(),
        f'value is p; backlog {b5.mean():.1f} vs {b10.mean():.1f}, t={t:.1f}')

    drift = {a: col(a, 'drift') for a in arms}
    worst = max(d.max() for d in drift.values())
    add('Litigation equilibrium', 'T1', worst, f'drift <= {CONVERGE_TOL}',
        worst <= CONVERGE_TOL,
        'worst relative change in mean backlog, all runs; per arm '
        + ', '.join(f'{a} {d.max():.3f}' for a, d in drift.items())
        + f'; runs over limit {sum(int((d > CONVERGE_TOL).sum()) for d in drift.values())}'
        + f'/{len(seeds) * len(arms)}; mean signed change '
        + f"{np.mean([col(a, 'signed_drift').mean() for a in arms]):+.4f}")

    appeal = col('base', 'appeal_rate')
    lo, hi = bootstrap_ci(appeal)
    add('Judgment quality', 'T2', appeal.mean(), '<= 0.10 appealed',
        appeal.mean() <= APPEAL_MAX,
        f"95% CI [{lo:.4f}, {hi:.4f}]; N=5 {col('half', 'appeal_rate').mean():.4f}")

    return {'stage': 'V8', 'criteria': criteria}


def main() -> int:
    """Print one PASS/FAIL line per criterion and return the exit code."""
    try:
        result = run(SEEDS)
    except Exception:
        traceback.print_exc()
        return 1
    print(f'V8 -- Court throughput and docket dynamics ({len(SEEDS)} paired seeds, '
          f'{TICKS} ticks)')
    for c in result['criteria']:
        print(f"{'PASS' if c['passed'] else 'FAIL'} [{c['tier']}] {c['name']}: "
              f"measured {c['value']:.4g}, threshold {c['threshold']} "
              f"({c['note']})")
    n_ok = sum(c['passed'] for c in result['criteria'])
    print(f"{n_ok}/{len(result['criteria'])} criteria passed")
    return 0 if n_ok == len(result['criteria']) else 2


if __name__ == '__main__':
    sys.exit(main())

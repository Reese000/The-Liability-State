#!/usr/bin/env python3
"""
V6 — Insurance Solvency and Catastrophic Risk
=============================================

Spec reference: VALIDATION_FRAMEWORK.md §6.2 (and §1.1-1.3, §10).

What InsuranceMarket does here: pricing (price_policy), dynamic pricing
(adjust_pricing), premium collection, claim payment and the move of policies
away from a failed insurer (transfer_policies_from_failed).

What it cannot do, and what this module adds:
  - Default. check_bankruptcy() needs total reserves below zero for several
    steps, but InsurancePool.pay_claim() never pays more than the reserves,
    so reserves stay at zero or above and that path is never reached. Here an
    insurer defaults on the first tick it cannot pay a bill in full. The
    market has no public "mark as failed" call, so _failed_insurers is used.
  - Repricing. A policy keeps its purchase premium, so the new multiplier
    from adjust_pricing() is applied to each policy every tick here.
  - Catastrophes and reinsurance. Both are added here.

Each insurer's 100 agents are held as 4 cohort policies of 25 agents (same
totals, far fewer ledger rows). Money is in units of 0.01 of the spec's, so
the market's premium floor of 1 does not bind.

Catastrophe and reinsurance terms (stated before the first run):
  - 1, 2 or 3 catastrophes per 2000 ticks (p_cat = 0.001 per tick on
    average); each hits every agent with L_cat = 5 x the ordinary loss.
  - "p_cat > premium_loading" is read as: expected catastrophe loss per tick
    (p_cat x L_cat) is larger than the loading margin per tick.
  - Premiums price ordinary plus catastrophe expected loss, times 1.3.
  - Reinsurance: per insurer and tick, 90% of claims above a retention, no
    upper limit, reinsurer never fails. Price: 1.5 x expected recovery.
- The market prices on each pool's loss ratio, so the reinsurance price counts
  as a loss and a recovery reduces it (net loss ratio). This keeps the pool's
  own identity: reserves = seed + premiums_collected - claims_paid.

Reading of "pool diversification" (stated before the first run): insurer loss
is the loss per insured agent. "Below 1" is tested on ordinary losses alone;
"about 1" is tested on ordinary plus catastrophe losses and means at least 0.5
(within a factor of 2, the T1 rule of §1.2).

The criteria use the market's own dynamic pricing. Runs with the price held
fixed, and with no catastrophe, are printed as information only.

Changes after the first run (one, an accounting defect; no parameter or
threshold changed): the reinsurance price was taken from reserves but kept out
of claims_paid, and recoveries were not netted, so the market never priced the
cost of reinsurance. Before the change the reinsured default rate was 0.95 (cut
0.05, reinsurance_effectiveness failed); after it, 0.00 (cut 1.0, it passes).
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_SIM_ROOT = os.path.abspath(os.path.join(_HERE, '..'))
if _SIM_ROOT not in sys.path:
    sys.path.insert(0, _SIM_ROOT)

from src.core.ledger import LedgerEngine, EntityType
from src.mechanics.insurance import InsuranceMarket


# ═══════════════════════════════════════════════════════════════════════
#  Parameters and seeds (pre-registered, §1.3)
# ═══════════════════════════════════════════════════════════════════════

SEEDS = list(range(6000, 6020))   # assumption: 20 paired seeds

N_AGENTS = 500          # spec §6.2.2
N_INSURERS = 5          # spec §6.2.2
N_TICKS = 2000          # spec §6.2.2
P_LOSS = 0.01           # spec §6.2.2
LOSS = 1000.0           # spec §6.2.2 (10), in units of 0.01
P_CAT = 0.001           # assumption, from "1-3 events" in 2000 ticks (spec §6.2.2)
CAT_COUNTS = (1, 2, 3)  # spec §6.2.2, assumption: equal chance
L_CAT = 5000.0          # assumption: 5 x ordinary loss
LOADING = 1.30          # assumption: the InsuranceMarket default
COHORTS = 4             # assumption: cohort policies per insurer
START_RESERVE = 250_000.0   # assumption: half of one insurer's catastrophe loss
RE_RETENTION = 5.0      # assumption: retention, in expected ordinary claims per tick
RE_SHARE = 0.90         # assumption: share of the excess that is reinsured
RE_LOADING = 1.50       # assumption: reinsurance price / expected recovery
WINDOW = 10             # spec §6.2.3 ("for 10 ticks")

PREMIUM_RATIO_MIN = 1.3     # spec §6.2.3
REINSURANCE_CUT_MIN = 0.50  # spec §6.2.3
CORRELATED_MIN = 0.5        # assumption: meaning of "about 1" (§1.2, factor of 2)


# ═══════════════════════════════════════════════════════════════════════
#  Simulation
# ═══════════════════════════════════════════════════════════════════════

@dataclass
class RunResult:
    """Outcome of one simulated market."""

    default_rate: float
    premium_ratios: list[float]   # after/before, one per event with survivors
    hhi_changes: list[float]      # HHI(after) - HHI(before), same events
    events: int
    events_without_market: int    # no insurer left to measure after the event
    market_bankruptcies: int      # found by the market's own check_bankruptcy
    balanced: bool


def draw_losses(seed: int, catastrophes: bool = True) -> tuple[np.ndarray, list[int]]:
    """Return ordinary loss flags [tick, agent] and catastrophe ticks for a seed."""
    rng = np.random.default_rng(seed)
    hits = rng.random((N_TICKS, N_AGENTS)) < P_LOSS
    count = int(rng.choice(CAT_COUNTS))
    ticks = rng.choice(np.arange(WINDOW, N_TICKS - WINDOW), size=count, replace=False)
    return hits, sorted(int(t) for t in ticks) if catastrophes else []


def simulate(seed: int, reinsurance: bool, dynamic_pricing: bool = True,
             catastrophes: bool = True) -> RunResult:
    """Run one market for N_TICKS. Arms with the same seed share all losses."""
    hits, cat_ticks = draw_losses(seed, catastrophes)
    cohort_size = N_AGENTS // (N_INSURERS * COHORTS)
    cohort_hits = hits.reshape(N_TICKS, N_INSURERS * COHORTS, cohort_size).sum(axis=2)

    ledger = LedgerEngine(step_log=False)
    market = InsuranceMarket(ledger, audit_probability=0.0, base_rate=1.0,
                             loading_factor=LOADING)
    ledger.register_entity('reinsurer', EntityType.INSURER, initial_cash=1e9)

    insurers = [f'insurer_{i}' for i in range(N_INSURERS)]
    for ins in insurers:
        # The market seeds each pool with 30% of the capital given.
        market.register_insurer(ins, initial_capital=START_RESERVE / 0.30)

    # Cover limit is twice the catastrophe loss so that it never binds.
    coverage = 2.0 * cohort_size * L_CAT
    risk = cohort_size * (P_LOSS * LOSS + P_CAT * L_CAT) / coverage
    cohorts = [f'cohort_{k}' for k in range(N_INSURERS * COHORTS)]
    for k, name in enumerate(cohorts):
        market.register_agent(name, true_risk=risk, initial_cash=1e9)
        market.purchase_policy(name, insurers[k // COHORTS], coverage)

    expected_ordinary = cohort_size * P_LOSS * LOSS          # per cohort and tick
    re_price = RE_LOADING * RE_SHARE * cohort_size * P_CAT * L_CAT

    premium_path = np.full(N_TICKS, np.nan)   # mean premium per insured agent
    hhi_path = np.full(N_TICKS, np.nan)
    bankruptcies = 0
    cats = set(cat_ticks)

    for t in range(N_TICKS):
        alive = [i for i in insurers if not market.is_insurer_failed(i)]
        if not alive:
            break
        paid = market.collect_premiums()
        premium_path[t] = sum(r['premium'] for r in paid) / (len(paid) * cohort_size)

        books: dict[str, list[int]] = {i: [] for i in alive}
        for k, name in enumerate(cohorts):
            record = market.policies[name]
            if record.is_active:
                books[record.insurer_id].append(k)

        defaulted: set[str] = set()
        cat_loss = cohort_size * L_CAT if t in cats else 0.0
        for ins, book in books.items():
            pool = market.pools[market.insurers[ins]['pool_ids'][0]]
            claims = {k: float(cohort_hits[t, k]) * LOSS + cat_loss for k in book}
            if reinsurance:
                cost = re_price * len(book)
                ok, amount = pool.pay_claim(cost)
                ledger.transfer(ins, 'reinsurer', 'reinsurance_premium', amount)
                if not ok:
                    defaulted.add(ins)
                excess = sum(claims.values()) - RE_RETENTION * expected_ordinary * len(book)
                if ok and excess > 0:
                    recovery = RE_SHARE * excess
                    pool.reserves += recovery
                    pool.claims_paid -= recovery   # losses are net of recoveries
                    ledger.transfer('reinsurer', ins, 'reinsurance_recovery', recovery)
            for k, amount in claims.items():
                if amount > 0:
                    result = market.file_claim(cohorts[k], amount)
                    if result['status'] != 'paid_in_full':
                        defaulted.add(ins)

        bankruptcies += len(market.check_bankruptcy())
        if defaulted:
            market._failed_insurers.update(defaulted)
            market.transfer_policies_from_failed()

        if dynamic_pricing:
            market.adjust_pricing()
            for name in cohorts:
                record = market.policies[name]
                if record.is_active:
                    record.premium = market.price_policy(
                        record.insurer_id, name, record.coverage_limit)

        counts = np.array([
            market.pools[market.insurers[i]['pool_ids'][0]].policy_count
            for i in insurers if not market.is_insurer_failed(i)
        ], dtype=float)
        if counts.sum() > 0:
            hhi_path[t] = float(((counts / counts.sum()) ** 2).sum())

    ratios: list[float] = []
    changes: list[float] = []
    lost = 0
    for t in cat_ticks:
        before = premium_path[t - WINDOW:t]
        # The premium set after tick t is first collected at t + 1.
        after = premium_path[t + 1:t + 1 + WINDOW]
        if np.isnan(before).any() or np.isnan(after).any() or np.isnan(hhi_path[t + WINDOW]):
            lost += 1
            continue
        ratios.append(float(after.mean() / before.mean()))
        changes.append(float(hhi_path[t + WINDOW] - hhi_path[t - 1]))

    failed = sum(market.is_insurer_failed(i) for i in insurers)
    balanced, _ = ledger.check_cash_conservation()
    return RunResult(failed / N_INSURERS, ratios, changes, len(cat_ticks), lost,
                     bankruptcies, balanced)


def diversification(seeds: list[int]) -> tuple[float, float, float]:
    """
    StdDev(insurer loss per insured) / StdDev(agent loss), mean over seeds,
    for ordinary losses, ordinary plus catastrophe, and catastrophe alone.
    """
    out: list[tuple[float, float, float]] = []
    for seed in seeds:
        hits, cat_ticks = draw_losses(seed)
        ordinary = hits * LOSS
        cat = np.zeros_like(ordinary)
        cat[cat_ticks, :] = L_CAT
        ratios = []
        for losses in (ordinary, ordinary + cat, cat):
            per_insurer = losses.reshape(N_TICKS, N_INSURERS, -1).mean(axis=2)
            ratios.append(float(per_insurer.std(axis=0).mean() / losses.std(axis=0).mean()))
        out.append((ratios[0], ratios[1], ratios[2]))
    a, b, c = np.mean(out, axis=0)
    return float(a), float(b), float(c)


def paired_sign_flip_p(a: list[float], b: list[float], n_perm: int = 100_000) -> float:
    """One-sided paired sign-flip test of mean(a - b) > 0."""
    diff = np.asarray(a) - np.asarray(b)
    signs = np.random.default_rng(0).choice((-1.0, 1.0), size=(n_perm, diff.size))
    extreme = (signs @ diff >= diff.sum() - 1e-12).sum()
    return float((extreme + 1) / (n_perm + 1))


# ═══════════════════════════════════════════════════════════════════════
#  Criteria
# ═══════════════════════════════════════════════════════════════════════

def _mean(values: list[float]) -> float:
    """Mean, or NaN for an empty list (a NaN never passes a threshold)."""
    return float(np.mean(values)) if values else float('nan')


def run(seeds: list[int] = SEEDS) -> dict:
    """
    Run V6. Returns {"stage", "criteria": [...]} plus an "info" dict of
    figures that do not gate the result.
    """
    bare = [simulate(s, reinsurance=False) for s in seeds]
    covered = [simulate(s, reinsurance=True) for s in seeds]

    rate_bare = [r.default_rate for r in bare]
    rate_cov = [r.default_rate for r in covered]
    no_re, with_re = _mean(rate_bare), _mean(rate_cov)
    cut = 1.0 - with_re / no_re if no_re > 0 else float('nan')
    independent, mixed, cat_only = diversification(seeds)
    premium_ratio = _mean([x for r in bare for x in r.premium_ratios])
    hhi_change = _mean([x for r in bare for x in r.hhi_changes])

    def crit(name: str, tier: str, value: object, threshold: str, passed: bool) -> dict:
        return {'name': name, 'tier': tier, 'value': value,
                'threshold': threshold, 'passed': bool(passed)}

    criteria = [
        crit('solvency_failure_without_reinsurance', 'T1', no_re,
             'default rate > 0', no_re > 0),
        crit('pool_diversification', 'T1',
             {'independent': independent, 'with_correlated': mixed},
             f'independent < 1; with correlated >= {CORRELATED_MIN}',
             independent < 1 and mixed >= CORRELATED_MIN),
        crit('premium_cyclicality', 'T1', premium_ratio,
             f'after/before >= {PREMIUM_RATIO_MIN}', premium_ratio >= PREMIUM_RATIO_MIN),
        crit('reinsurance_effectiveness', 'T2', cut,
             f'default rate cut >= {REINSURANCE_CUT_MIN}', cut >= REINSURANCE_CUT_MIN),
        crit('market_concentration', 'T1', hhi_change,
             'HHI change after event > 0', hhi_change > 0),
    ]

    info: dict[str, object] = {
        'default_rate_without_reinsurance': no_re,
        'default_rate_with_reinsurance': with_re,
        'paired_p_reinsurance_lowers_defaults': paired_sign_flip_p(rate_bare, rate_cov),
        'catastrophe_only_diversification_ratio': cat_only,
        'events': sum(r.events for r in bare),
        'events_with_no_market_left': sum(r.events_without_market for r in bare),
        'bankruptcies_found_by_check_bankruptcy': sum(
            r.market_bankruptcies for r in bare + covered),
        'ledger_balanced': all(r.balanced for r in bare + covered),
    }
    fixed_bare = [simulate(s, False, dynamic_pricing=False) for s in seeds]
    fixed_cov = [simulate(s, True, dynamic_pricing=False) for s in seeds]
    calm = [simulate(s, False, catastrophes=False) for s in seeds]
    info['fixed_price_default_rate_without_reinsurance'] = _mean(
        [r.default_rate for r in fixed_bare])
    info['fixed_price_default_rate_with_reinsurance'] = _mean(
        [r.default_rate for r in fixed_cov])
    info['no_catastrophe_default_rate_dynamic_price'] = _mean(
        [r.default_rate for r in calm])

    return {'stage': 'V6', 'criteria': criteria, 'info': info}


def _fmt(value: object) -> str:
    """Short text form of a criterion or info value."""
    if isinstance(value, dict):
        return ', '.join(f'{k}={_fmt(v)}' for k, v in value.items())
    if isinstance(value, float):
        return f'{value:.4g}'
    return str(value)


def main() -> int:
    """Print the V6 report. Exit 0 all pass, 2 a criterion missed, 1 code error."""
    try:
        result = run(SEEDS)
    except Exception:
        import traceback
        traceback.print_exc()
        return 1

    print(f'V6 — Insurance solvency and catastrophic risk ({len(SEEDS)} paired seeds)')
    for c in result['criteria']:
        print(f"  {'PASS' if c['passed'] else 'FAIL'}  [{c['tier']}] {c['name']}: "
              f"value {_fmt(c['value'])} | threshold {c['threshold']}")
    print('Information only:')
    for key, value in result['info'].items():
        print(f'  {key}: {_fmt(value)}')
    return 0 if all(c['passed'] for c in result['criteria']) else 2


if __name__ == '__main__':
    sys.exit(main())

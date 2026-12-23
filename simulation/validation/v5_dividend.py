#!/usr/bin/env python3
"""
V5 — Citizen's Dividend and Wealth Redistribution
==================================================

Spec reference: VALIDATION_FRAMEWORK.md §6.1 (with §1.1-1.3 and §10).

Three regimes, same seeds, same shocks, same land tax and total spending:
  none      : the land-tax money is kept as public spending outside households
              (it still buys goods, so it counts in aggregate demand).
  dividend  : the same money is paid to every household in equal shares.
  means     : the same money is paid as welfare, max(0, G - taper * earnings).
              G is adjusted each tick so that spending matches the dividend.

Household choice (one tick at a time): pick hours h on a grid to maximise
    c^(1-g)/(1-g) + alpha * (1-h)^beta,   c = (1-s)*income(h) + kappa*wealth
(§10.1 utility, honesty term zero). The welfare taper is the only implicit
tax; no labour response is typed in. The saving rule (s, kappa) is a rule of
thumb, not a solved life-cycle plan.

Money: the land tax and the equal payout go through the project's ledger,
LVTEngine and TrustEngine (Alliance skim 0: §6.1.2 sends the whole tax to the
dividend pool). Land does not change, so one ledger step per run gives the bill
and dividend of every tick. Household choice is this file's own (WorkerAgent's
labour rule has no income effect, so it cannot test a dividend).

Demand channel: the wage moves with last tick's demand (consumption plus public
spending), relative to its burn-in mean, with power MU. Without some such
channel a dividend cannot act on output through demand at all.

Measurement choices (fixed before the first run):
  * Δ labour = total hours against the "none" regime, window MEASURE.
  * Gini(wealth) = mean over window MEASURE, one value per seed.
  * Consumption floor = lowest household consumption in the recession window.
  * StdDev(GDP) over all ticks after burn-in, recession included.
  * Willingness to pay (WTP) = money per tick a member could give up and still
    be as well off as outside the compact (no land tax, no dividend), at the
    same wealth, job state and land. Pass = mean WTP > 0 in every wealth fifth.

Limits: land ownership does not change over time; prices, rents and land values
do not respond to the dividend; WTP is a one-tick comparison.

What follows from the assumptions (read the passes with this in mind):
  * Gini and floor: an equal payment added to unequal incomes narrows wealth
    and lifts the lowest consumption; the size depends on HOME_INCOME, the tax
    level and the saving rule.
  * WTP equals dividend minus tax for every household, so its mean is zero and
    "positive in every fifth" cannot pass: the compact gives nothing else here.
  * Means-tested labour: it also falls by more than 5% with TAPER = 0, so this
    line does not show the effect of means testing by itself.
  * The labour row of §6.1.3 needs both of its lines to pass.

Exit code: 0 all T1/T2 criteria pass, 2 a criterion is missed, 1 code error.

Changes after the first run: the tax and dividend now come from the project's
engines instead of typed-in amounts, and a non-finite value is a code error.
No parameter or threshold changed.
"""

from __future__ import annotations

import math
import sys
import traceback
from pathlib import Path

import numpy as np

SIM_ROOT = Path(__file__).resolve().parent.parent
if str(SIM_ROOT) not in sys.path:
    sys.path.insert(0, str(SIM_ROOT))

from src.core.ledger import EntityType, LedgerEngine  # noqa: E402
from src.mechanics.lvt import LVTEngine, TrustEngine  # noqa: E402

# ═══════════════════════════════════════════════════════════════════════
#  Parameters (pre-registered, §1.3)
# ═══════════════════════════════════════════════════════════════════════

SEEDS: list[int] = list(range(1000, 1020))  # assumption: 20 paired seeds
N_AGENTS = 500          # spec §6.1.2
N_TICKS = 500           # spec §6.1.2; one tick is read as a month (assumption)
GAMMA = 1.5             # spec §10.1
ALPHA = 0.3             # spec §10.1
BETA = 0.8              # spec §10.1
HOURS_GRID = 101        # assumption: hours in [0, 1] in steps of 0.01
SAVE_RATE = 0.10        # assumption: share of income saved
KAPPA = 0.02            # assumption: share of wealth spent per tick
REF_HOURS = 0.5         # assumption: a median worker with no transfers works about this
# Full-time median wage that makes REF_HOURS the first-order choice (money unit).
WAGE = ((1 - SAVE_RATE) ** (1 - GAMMA) * REF_HOURS ** (-GAMMA)
        / (ALPHA * BETA * (1 - REF_HOURS) ** (BETA - 1))) ** (1 / (GAMMA - 1))
SKILL_SIGMA = 0.6       # assumption: log-normal spread of skill (median 1)
LAND_SIGMA = 1.5        # assumption: log-normal spread of land holdings
LAND_SKILL_CORR = 0.5   # assumption: correlation of log land and log skill
LVT_PER_HEAD = 0.10 * WAGE * REF_HOURS  # assumption: 10% of median earnings
LVT_SHARE_OF_RENT = 0.5 # assumption: the tax takes half of land rent
HOME_INCOME = 0.05 * WAGE * REF_HOURS   # assumption: income floor outside markets
TAPER = 0.5             # assumption: welfare lost per unit of earnings
JOB_LOSS = 0.015        # assumption: chance per tick of losing a job
JOB_FIND = 0.25         # assumption: chance per tick of finding one
REC_JOB_LOSS = 0.030    # assumption: same, in recession
REC_JOB_FIND = 0.15     # assumption: same, in recession
REC_PRODUCTIVITY = 0.90 # assumption: productivity factor in recession
RECESSION = (300, 360)  # assumption: recession ticks [start, end)
SHOCK_RHO = 0.9         # assumption: persistence of log productivity
SHOCK_SD = 0.01         # assumption: size of productivity shocks
MU = 0.5                # assumption: response of the wage to demand
DEMAND_BASE = (50, 100) # assumption: ticks that set the normal demand level
BURN = 100              # assumption: ticks dropped before measuring
MEASURE = (100, 300)    # assumption: calm window for Gini and labour

REGIMES = ("none", "dividend", "means")
HOURS = np.linspace(0.0, 1.0, HOURS_GRID)
LEISURE_U = ALPHA * (1.0 - HOURS) ** BETA


# ═══════════════════════════════════════════════════════════════════════
#  Model
# ═══════════════════════════════════════════════════════════════════════

def choose(wage: np.ndarray, other: np.ndarray, wealth: np.ndarray,
           guarantee: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Best hours for each household.

    wage is the full-time earning (0 if jobless), other is income that does not
    depend on hours, guarantee is the welfare G (0 outside the means regime).
    Returns (hours, income, consumption, utility).
    """
    earn = wage[:, None] * HOURS[None, :]
    income = earn + other[:, None]
    if guarantee > 0:
        income = income + np.maximum(0.0, guarantee - TAPER * earn)
    cons = (1 - SAVE_RATE) * income + KAPPA * wealth[:, None]
    util = cons ** (1 - GAMMA) / (1 - GAMMA) + LEISURE_U[None, :]
    best = np.argmax(util, axis=1)
    rows = np.arange(len(wage))
    return HOURS[best], income[rows, best], cons[rows, best], util[rows, best]


def gini(x: np.ndarray) -> float:
    """Gini coefficient of non-negative values."""
    s = np.sort(x)
    n = len(s)
    total = s.sum()
    if total <= 0:
        return 0.0
    return float((2 * np.arange(1, n + 1) - n - 1) @ s / (n * total))


def tax_and_dividend(rent: np.ndarray) -> tuple[np.ndarray, float]:
    """One tick of land tax and equal payout through the project's engines.

    rent is each household's land rent. Returns (tax bills, dividend per head).
    """
    ledger = LedgerEngine()
    ledger.register_entity("national_trust", EntityType.TRUST)
    ledger.register_entity("alliance", EntityType.ALLIANCE)
    ids = [f"h{i}" for i in range(len(rent))]
    for cid, value in zip(ids, rent):
        ledger.register_entity(cid, EntityType.CITIZEN).land_value = float(value)
    ledger.begin_step()
    bills = LVTEngine(ledger, rate=LVT_SHARE_OF_RENT).collect(ids)
    paid = TrustEngine(ledger, skim_rate=0.0).distribute(ids, sum(bills.values()))
    if not ledger.close_step()["balanced"]:
        raise RuntimeError("ledger does not balance")
    return np.array([bills[c] for c in ids]), float(paid["per_capita"])


def willingness_to_pay(wage: np.ndarray, rent: np.ndarray, tax: np.ndarray,
                       dividend: float, wealth: np.ndarray) -> np.ndarray:
    """Money per tick each member would give up rather than leave the compact."""
    outside = choose(wage, HOME_INCOME + rent, wealth, 0.0)[3]
    inside_other = HOME_INCOME + rent - tax + dividend
    lo = -rent - dividend        # paying lo (a gain) always beats outside
    hi = inside_other.copy()         # giving up all non-wage income
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        inside = choose(wage, inside_other - mid, wealth, 0.0)[3]
        lo = np.where(inside >= outside, mid, lo)
        hi = np.where(inside >= outside, hi, mid)
    return 0.5 * (lo + hi)


def simulate(seed: int, regime: str) -> dict:
    """Run one seed under one regime and return its summary measures."""
    rng = np.random.default_rng(seed)
    z_skill = rng.standard_normal(N_AGENTS)
    z_land = (LAND_SKILL_CORR * z_skill
              + math.sqrt(1 - LAND_SKILL_CORR ** 2) * rng.standard_normal(N_AGENTS))
    skill = np.exp(SKILL_SIGMA * z_skill)
    land = np.exp(LAND_SIGMA * z_land)
    land /= land.mean()
    shocks = rng.standard_normal(N_TICKS)
    job_draws = rng.random((N_TICKS, N_AGENTS))

    rent = LVT_PER_HEAD * land / LVT_SHARE_OF_RENT
    tax, dividend = tax_and_dividend(rent)
    base = HOME_INCOME + rent - tax
    budget = dividend * N_AGENTS
    public = budget if regime == "none" else 0.0

    wealth = np.zeros(N_AGENTS)
    employed = np.ones(N_AGENTS, dtype=bool)
    guarantee = 3 * LVT_PER_HEAD if regime == "means" else 0.0
    log_z = 0.0
    demand_prev, demand_norm = 0.0, 0.0
    base_demand: list[float] = []
    gdp = np.zeros(N_TICKS)
    hours_sum = np.zeros(N_TICKS)
    spend = np.zeros(N_TICKS)
    ginis: list[float] = []
    floor = math.inf
    wtp = np.zeros(N_AGENTS)
    wtp_wealth = np.zeros(N_AGENTS)

    for t in range(N_TICKS):
        rec = RECESSION[0] <= t < RECESSION[1]
        loss, find = (REC_JOB_LOSS, REC_JOB_FIND) if rec else (JOB_LOSS, JOB_FIND)
        employed = np.where(employed, job_draws[t] >= loss, job_draws[t] < find)
        log_z = SHOCK_RHO * log_z + SHOCK_SD * shocks[t]
        price = math.exp(log_z) * (REC_PRODUCTIVITY if rec else 1.0)
        if t >= DEMAND_BASE[1]:
            price *= (demand_prev / demand_norm) ** MU
        wage = WAGE * skill * price * employed

        other = base + (dividend if regime == "dividend" else 0.0)
        hours, income, cons, _ = choose(wage, other, wealth, guarantee)

        if regime == "dividend":
            spend[t] = budget
        elif regime == "means":
            paid = np.maximum(0.0, guarantee - TAPER * wage * hours)
            spend[t] = paid.sum()
            guarantee = max(0.0, guarantee + 0.5 * (budget - spend[t])
                            / max(int((paid > 0).sum()), 1))
        else:
            spend[t] = public

        if t == MEASURE[1] - 1 and regime == "dividend":
            wtp = willingness_to_pay(wage, rent, tax, dividend, wealth)
            wtp_wealth = wealth.copy()

        wealth = wealth + income - cons
        gdp[t] = float(wage @ hours)
        hours_sum[t] = hours.sum()
        demand_prev = float(cons.sum()) + public
        if DEMAND_BASE[0] <= t < DEMAND_BASE[1]:
            base_demand.append(demand_prev)
            demand_norm = sum(base_demand) / len(base_demand)
        if MEASURE[0] <= t < MEASURE[1]:
            ginis.append(gini(wealth))
        if rec:
            floor = min(floor, float(cons.min()))

    order = np.argsort(wtp_wealth, kind="stable")
    calm = slice(*MEASURE)
    return {
        "gini": float(np.mean(ginis)),
        "hours": float(hours_sum[calm].mean()),
        "floor": floor,
        "gdp_sd": float(gdp[BURN:].std(ddof=1)),
        "gdp_mean": float(gdp[BURN:].mean()),
        "spend": float(spend[calm].mean() / budget),
        "wtp_fifths": [float(wtp[part].mean()) / LVT_PER_HEAD
                       for part in np.array_split(order, 5)],
        "wtp_positive": float((wtp > 0).mean()),
    }


# ═══════════════════════════════════════════════════════════════════════
#  Statistics
# ═══════════════════════════════════════════════════════════════════════

def paired_t_less(a: list[float], b: list[float]) -> float:
    """One-sided paired t-test p-value for mean(a - b) < 0."""
    d = np.asarray(a) - np.asarray(b)
    n = len(d)
    mean, sd = float(d.mean()), float(d.std(ddof=1))
    if sd == 0:
        return 0.0 if mean < 0 else 1.0
    t = mean / (sd / math.sqrt(n))
    df = n - 1
    # P(T < t) = integral of the Student density; x = sqrt(df)*tan(u).
    const = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(math.pi)
    upper = math.atan(t / math.sqrt(df))
    u = np.linspace(-math.pi / 2, upper, 20001)
    y = np.cos(u) ** (df - 1)
    return float(const * (y.sum() - 0.5 * (y[0] + y[-1])) * (u[1] - u[0]))


# ═══════════════════════════════════════════════════════════════════════
#  Stage
# ═══════════════════════════════════════════════════════════════════════

def evaluate(seeds: list[int]) -> tuple[dict, list[dict]]:
    """Simulate every seed and regime; return (raw results, criteria)."""
    if len(seeds) < 2:
        raise ValueError("need at least two seeds for a paired test")
    res = {r: [simulate(s, r) for s in seeds] for r in REGIMES}

    def col(regime: str, key: str) -> np.ndarray:
        return np.array([x[key] for x in res[regime]])

    g_div, g_none = col("dividend", "gini"), col("none", "gini")
    p = paired_t_less(list(g_div), list(g_none))
    d_div = float((col("dividend", "hours") / col("none", "hours") - 1).mean())
    d_means = float((col("means", "hours") / col("none", "hours") - 1).mean())
    floor_ratio = float((col("dividend", "floor") / col("none", "floor")).mean())
    sd_ratio = float((col("dividend", "gdp_sd") / col("none", "gdp_sd")).mean())
    fifths = np.array([x["wtp_fifths"] for x in res["dividend"]]).mean(axis=0)

    for label, v in (("labour dividend", d_div), ("labour means", d_means),
                     ("floor", floor_ratio), ("gdp sd", sd_ratio),
                     ("gini", float((g_div - g_none).mean())),
                     ("p", p), ("wtp", float(fifths.min()))):
        if not math.isfinite(v):
            raise RuntimeError(f"non-finite value: {label}")

    def crit(name: str, tier: str, value: float, threshold: str, passed: bool) -> dict:
        return {"name": name, "tier": tier, "value": float(value),
                "threshold": threshold, "passed": bool(passed)}

    criteria = [
        crit("Inequality: Gini(dividend) - Gini(none)", "T1",
             (g_div - g_none).mean(), f"< 0 with p < 0.05 (p = {p:.2g})",
             (g_div - g_none).mean() < 0 and p < 0.05),
        crit("Labour change, dividend vs none", "T1", d_div,
             "|change| <= 0.02", abs(d_div) <= 0.02),
        crit("Labour change, means-tested vs none", "T1", d_means,
             "|change| >= 0.05", abs(d_means) >= 0.05),
        crit("Recession consumption floor, dividend / none", "T1",
             floor_ratio, ">= 1.5", floor_ratio >= 1.5),
        crit("StdDev(GDP), dividend / none", "T2", sd_ratio,
             "<= 0.85", sd_ratio <= 0.85),
        crit("Membership WTP, lowest wealth-fifth mean (in dividends)", "T1",
             fifths.min(), "> 0 in every fifth", bool((fifths > 0).all())),
    ]
    return res, criteria


def run(seeds: list[int]) -> dict:
    """Return the stage result as {"stage", "criteria"}."""
    return {"stage": "V5", "criteria": evaluate(seeds)[1]}


def main() -> int:
    """Run the stage and print one line per criterion."""
    try:
        res, criteria = evaluate(SEEDS)
    except Exception:
        traceback.print_exc()
        return 1

    print(f"V5 — Citizen's Dividend  ({len(SEEDS)} paired seeds, "
          f"{N_AGENTS} households, {N_TICKS} ticks)")
    for c in criteria:
        print(f"{'PASS' if c['passed'] else 'FAIL'}  [{c['tier']}] {c['name']}: "
              f"{c['value']:.4f}  (threshold {c['threshold']})")

    print("\nContext (not criteria), means over seeds:")
    for r in REGIMES:
        m = {k: np.mean([x[k] for x in res[r]])
             for k in ("gini", "hours", "floor", "gdp_sd", "gdp_mean", "spend")}
        print(f"  {r:9s} Gini {m['gini']:.4f}  hours {m['hours']:.1f}  "
              f"floor {m['floor']:.2f}  GDP mean {m['gdp_mean']:.0f} "
              f"sd {m['gdp_sd']:.0f} (sd/mean {m['gdp_sd'] / m['gdp_mean']:.4f})  "
              f"spend/budget {m['spend']:.4f}")
    fifths = np.array([x["wtp_fifths"] for x in res["dividend"]]).mean(axis=0)
    print("  WTP by wealth fifth, poorest first (in dividends): "
          + ", ".join(f"{v:+.3f}" for v in fifths))
    print(f"  Share of households with WTP > 0: "
          f"{np.mean([x['wtp_positive'] for x in res['dividend']]):.3f}")

    return 0 if all(c["passed"] for c in criteria) else 2


if __name__ == "__main__":
    sys.exit(main())

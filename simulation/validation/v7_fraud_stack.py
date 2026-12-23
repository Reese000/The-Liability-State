#!/usr/bin/env python3
"""
V7 — Fraud Prevention Stack Validation
=======================================

N agents face one fraud opportunity per tick (premium evasion, insurance
fraud, Harberger under-declaration or contract breach). Five mechanisms
(audit, whistleblower, staking, forced sale, reputation) act only through
the detection probability or the penalty. Honest agents can be penalised
by mistake.

Decision rule (spec §6.3.2 "B > P_det x Pen, modulated by theta", with the
additive honesty cost of §10.1 taken as theta x B):

    commit if (1 - theta) * B > (P_perceived - Q) * Pen

Q is the chance that the same agent is penalised in that tick when honest,
so a false positive weakens deterrence. P_perceived is P_det times a fixed
lognormal error per agent (bounded rationality).

Engine: the project has no class for the five mechanisms. This script has its
own model and does not use StrategyController (src/adversarial/controller.py),
whose decision rule differs, so the results say nothing about that class.

By construction: theta scales B down, and each mechanism only adds detection
or penalty (plus a small false-penalty risk). The signs of the honesty,
whistleblower, redundancy and monotonicity results follow from this.

Spec §1.2 names N=100 runs for T2 tests; this script uses 12 seeds.

Pre-registration (spec §1.3): the parameter block and seed list below were
written before the first run.

Spec reference: VALIDATION_FRAMEWORK.md §6.3 (and §1.1-1.3, §10)
Exit code: 0 all criteria pass, 2 a criterion is missed, 1 code error.
"""

from __future__ import annotations

import itertools
import sys
import traceback

import numpy as np

# ═══════════════════════════════════════════════════════════════════════
#  Parameters (pre-registered)
# ═══════════════════════════════════════════════════════════════════════

SEEDS = list(range(7001, 7013))   # assumption: 12 paired seeds
N_AGENTS = 500                    # source: VALIDATION_FRAMEWORK.md §6.3.2
N_TICKS = 300                     # source: VALIDATION_FRAMEWORK.md §6.3.2
# theta is uniform on [0, 1]      # source: VALIDATION_FRAMEWORK.md §10.1
THETA_SPLIT = 0.5                 # assumption: low theta below, high above
PERCEPTION_SIGMA = 0.20           # assumption: error in perceived P_det
BENEFIT_SIGMA = 0.50              # assumption: spread of B (mean 1 money unit)

TYPES = ["premium_evasion", "insurance_fraud", "harberger_under", "contract_breach"]
# Base detection without any of the five mechanisms, per type.
BASE_P = [0.15,                   # source: ADVERSARIAL_STRATEGIES.md §1.1
          0.20,                   # source: ADVERSARIAL_STRATEGIES.md §2.1
          0.02,                   # assumption
          0.30]                   # source: src/adversarial/controller.py ContractBreach
# Base penalty as a multiple of the mean benefit, per type. The sourced numbers
# are fine multipliers in controller.py; using them on the mean benefit is an
# assumption.
BASE_PEN = [1.8,                  # source: controller.py PremiumEvasion.penalty
            1.5,                  # source: controller.py InsuranceFraud.penalty
            1.5,                  # assumption
            1.3]                  # source: controller.py ContractBreach.penalty
BASE_FP = 0.001                   # assumption: honest agent penalised by base channel

AUDIT_RATE = 0.10                 # assumption: share of agents audited per tick
AUDIT_HIT = 0.70                  # assumption: audit finds a real fraud
AUDIT_FP = 0.01                   # assumption: audit wrongly finds fraud
WITNESS_P = 0.25                  # assumption: a fraud has a witness
REPORT_P = 0.40                   # assumption: witness reports for the bounty
TRUE_UPHELD = 0.80                # assumption: true report is upheld
FALSE_REPORT_P = 0.01             # assumption: honest agent is accused
FALSE_UPHELD = 0.10               # assumption: false report is upheld
STAKE = 0.50                      # assumption: stake lost on any penalty
SALE_P = 0.25                     # assumption: buyer takes an under-declared parcel
SALE_FP = 0.005                   # assumption: honest owner loses by a forced sale
REP_LOSS = 0.50                   # assumption: lost future business on a penalty
FLAG_TICKS = 20                   # assumption: ticks a penalised agent stays flagged
FLAG_AUDIT_MULT = 3.0             # assumption: flagged agents audited this much more

RATIO_GRID = [0.25, 0.5, 0.75, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0, 3.0]  # assumption
THRESHOLD_LEVEL = 0.10            # source: VALIDATION_FRAMEWORK.md §6.3.3
THRESHOLD_BAND = (0.8, 1.25)      # assumption: meaning of "about 1.0" (spec gives none)
P_REDUNDANCY = 0.05               # source: VALIDATION_FRAMEWORK.md §6.3.3
P_WHISTLE = 0.05                  # source: VALIDATION_FRAMEWORK.md §6.3.3
P_THETA = 0.01                    # source: VALIDATION_FRAMEWORK.md §6.3.3
MAX_FP_SHARE = 0.05               # source: VALIDATION_FRAMEWORK.md §6.3.3

MECHANISMS = ["audit", "whistleblower", "staking", "forced_sale", "reputation"]
# Comparisons (assumption, fixed in advance):
#   whistleblower: all five vs the other four
#   redundancy:    mean of the 5 single-mechanism runs vs mean of the 10 triples
#   theta, false positives: all five

# ═══════════════════════════════════════════════════════════════════════
#  Core simulation
# ═══════════════════════════════════════════════════════════════════════

FULL = frozenset(MECHANISMS)


def channel_probs(active: frozenset[str], kind: np.ndarray,
                  flagged: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (P_det if fraud, Q = P(penalty) if honest) for each agent."""
    miss = 1.0 - np.asarray(BASE_P)[kind]
    clean = np.full(kind.shape, 1.0 - BASE_FP)
    if "audit" in active:
        boost = FLAG_AUDIT_MULT if "reputation" in active else 1.0
        rate = np.where(flagged, min(1.0, AUDIT_RATE * boost), AUDIT_RATE)
        miss = miss * (1.0 - rate * AUDIT_HIT)
        clean = clean * (1.0 - rate * AUDIT_FP)
    if "whistleblower" in active:
        miss = miss * (1.0 - WITNESS_P * REPORT_P * TRUE_UPHELD)
        clean = clean * (1.0 - FALSE_REPORT_P * FALSE_UPHELD)
    if "forced_sale" in active:
        land = kind == TYPES.index("harberger_under")
        miss = np.where(land, miss * (1.0 - SALE_P), miss)
        clean = np.where(land, clean * (1.0 - SALE_FP), clean)
    return 1.0 - miss, 1.0 - clean


def penalty_size(active: frozenset[str], kind: np.ndarray) -> np.ndarray:
    """Return the money lost on a penalty for each agent."""
    pen = np.asarray(BASE_PEN)[kind]
    if "staking" in active:
        pen = pen + STAKE
    if "reputation" in active:
        pen = pen + REP_LOSS
    return pen


def draw_world(seed: int) -> dict[str, np.ndarray]:
    """Draw all random numbers for one seed, shared by every configuration."""
    rng = np.random.default_rng(seed)
    shape = (N_TICKS, N_AGENTS)
    return {
        "theta": rng.random(N_AGENTS),
        "noise": rng.lognormal(-PERCEPTION_SIGMA ** 2 / 2, PERCEPTION_SIGMA, N_AGENTS),
        "kind": rng.integers(0, len(TYPES), shape),
        "benefit": rng.lognormal(-BENEFIT_SIGMA ** 2 / 2, BENEFIT_SIGMA, shape),
        "u": rng.random(shape),
    }


def simulate(world: dict[str, np.ndarray], active: frozenset[str],
             fixed_kind: int | None = None,
             ratio: float | None = None) -> dict[str, float]:
    """Run one configuration.

    If fixed_kind and ratio are given, every opportunity is of that type and
    B = ratio * P_det * Pen (unflagged agent), the x axis of the spec test.
    """
    theta, noise = world["theta"], world["noise"]
    low = theta < THETA_SPLIT
    flag_left = np.zeros(N_AGENTS, dtype=int)
    frauds = np.zeros(N_AGENTS)
    true_pen = false_pen = 0
    for t in range(N_TICKS):
        if fixed_kind is None:
            kind = world["kind"][t]
            benefit = world["benefit"][t]
        else:
            kind = np.full(N_AGENTS, fixed_kind)
            p0, _ = channel_probs(active, kind, np.zeros(N_AGENTS, dtype=bool))
            benefit = ratio * p0 * penalty_size(active, kind)
        p_det, q = channel_probs(active, kind, flag_left > 0)
        perceived = np.clip(p_det * noise, 0.0, 1.0)
        commit = (1.0 - theta) * benefit > (perceived - q) * penalty_size(active, kind)
        hit = world["u"][t] < np.where(commit, p_det, q)
        frauds += commit
        true_pen += int(np.sum(hit & commit))
        false_pen += int(np.sum(hit & ~commit))
        flag_left = np.where(hit, FLAG_TICKS, np.maximum(flag_left - 1, 0))
    total = true_pen + false_pen
    return {
        "rate": float(frauds.sum() / (N_AGENTS * N_TICKS)),
        "low": float(frauds[low].mean() / N_TICKS),
        "high": float(frauds[~low].mean() / N_TICKS),
        # No penalties at all gives no share; nan makes the criterion fail.
        "fp_share": false_pen / total if total else float("nan"),
    }


# ═══════════════════════════════════════════════════════════════════════
#  Statistics
# ═══════════════════════════════════════════════════════════════════════

def paired_p(a: list[float], b: list[float]) -> float:
    """Exact one-sided paired sign-flip test of mean(a - b) > 0."""
    d = np.asarray(a) - np.asarray(b)
    n = len(d)
    if n > 20:
        raise ValueError("exact test is limited to 20 pairs")
    signs = 1.0 - 2.0 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
    sums = signs @ d
    return float(np.mean(sums >= d.sum() - 1e-12))


def crossing(xs: list[float], ys: list[float], level: float) -> float | None:
    """First x where ys rises above level (linear interpolation).

    Returns None if it never does, or already does at the first point.
    """
    for i in range(1, len(xs)):
        if ys[i - 1] <= level < ys[i]:
            return xs[i - 1] + (level - ys[i - 1]) / (ys[i] - ys[i - 1]) * (xs[i] - xs[i - 1])
    return None


# ═══════════════════════════════════════════════════════════════════════
#  Validation
# ═══════════════════════════════════════════════════════════════════════

def run(seeds: list[int] = SEEDS) -> dict:
    """Run V7 and return {"stage", "criteria": [...], "details": {...}}."""
    if len(seeds) < 10:
        raise ValueError("need at least 10 paired seeds")
    worlds = [draw_world(s) for s in seeds]

    configs = [FULL, FULL - {"whistleblower"}, frozenset()]
    singles = [frozenset([m]) for m in MECHANISMS]
    triples = [frozenset(c) for c in itertools.combinations(MECHANISMS, 3)]
    res = {c: [simulate(w, c) for w in worlds] for c in configs + singles + triples}
    mean_of = {c: float(np.mean([r["rate"] for r in v])) for c, v in res.items()}

    curves: dict[str, list[float]] = {}
    for k, name in enumerate(TYPES):
        curves[name] = [
            float(np.mean([simulate(w, FULL, k, x)["rate"] for w in worlds]))
            for x in RATIO_GRID
        ]
    mono = {n: all(b >= a for a, b in zip(c, c[1:])) and c[-1] > c[0]
            for n, c in curves.items()}
    cross = {n: crossing(RATIO_GRID, c, THRESHOLD_LEVEL) for n, c in curves.items()}
    cross_ok = all(x is not None and THRESHOLD_BAND[0] <= x <= THRESHOLD_BAND[1]
                   for x in cross.values())

    with_w = [r["rate"] for r in res[FULL]]
    without_w = [r["rate"] for r in res[FULL - {"whistleblower"}]]
    k1 = [float(np.mean([res[c][i]["rate"] for c in singles])) for i in range(len(seeds))]
    k3 = [float(np.mean([res[c][i]["rate"] for c in triples])) for i in range(len(seeds))]
    low = [r["low"] for r in res[FULL]]
    high = [r["high"] for r in res[FULL]]
    fp = float(np.mean([r["fp_share"] for r in res[FULL]]))

    p_w, p_k, p_t = paired_p(without_w, with_w), paired_p(k1, k3), paired_p(low, high)
    criteria = [
        {"name": "Rational deterrence", "tier": "T1",
         "value": f"{sum(mono.values())}/{len(TYPES)} types monotonic",
         "threshold": "fraud rate rises with B/(P_det*Pen), all types",
         "passed": all(mono.values())},
        {"name": "Deterrence threshold", "tier": "T2",
         "value": ", ".join(f"{n}={'none' if x is None else f'{x:.3f}'}"
                            for n, x in cross.items()),
         "threshold": f"10% crossing in [{THRESHOLD_BAND[0]}, {THRESHOLD_BAND[1]}]",
         "passed": cross_ok},
        {"name": "Whistleblower effectiveness", "tier": "T1",
         "value": f"without={np.mean(without_w):.4f} with={np.mean(with_w):.4f} p={p_w:.5f}",
         "threshold": f"without > with, p<{P_WHISTLE}",
         "passed": bool(np.mean(without_w) > np.mean(with_w) and p_w < P_WHISTLE)},
        {"name": "Redundancy", "tier": "T1",
         "value": f"k1={np.mean(k1):.4f} k3={np.mean(k3):.4f} p={p_k:.5f}",
         "threshold": f"k3 < k1, p<{P_REDUNDANCY}",
         "passed": bool(np.mean(k3) < np.mean(k1) and p_k < P_REDUNDANCY)},
        {"name": "Honesty parameter effect", "tier": "T1",
         "value": f"low={np.mean(low):.4f} high={np.mean(high):.4f} p={p_t:.5f}",
         "threshold": f"low theta > high theta, p<{P_THETA}",
         "passed": bool(np.mean(low) > np.mean(high) and p_t < P_THETA)},
        {"name": "False positive rate", "tier": "T2",
         "value": f"{fp:.4f}",
         "threshold": f"<= {MAX_FP_SHARE}",
         "passed": bool(fp <= MAX_FP_SHARE)},
    ]
    details = {
        "curves": curves,
        "rates": {"+".join(m for m in MECHANISMS if m in c) or "none": r
                  for c, r in mean_of.items() if len(c) != 3},
        "fp_share": {"+".join(m for m in MECHANISMS if m in c) or "none":
                     float(np.mean([r["fp_share"] for r in v]))
                     for c, v in res.items() if len(c) != 3},
    }
    return {"stage": "V7", "criteria": criteria, "details": details}


def main() -> int:
    """Run the stage, print the report and return the exit code."""
    try:
        out = run(SEEDS)
    except Exception:
        traceback.print_exc()
        return 1
    print(f"V7 — Fraud prevention stack ({len(SEEDS)} seeds, "
          f"N={N_AGENTS}, T={N_TICKS})")
    for c in out["criteria"]:
        print(f"{'PASS' if c['passed'] else 'FAIL'} [{c['tier']}] {c['name']}: "
              f"{c['value']} (threshold: {c['threshold']})")
    d = out["details"]
    print("\nFraud rate and false-penalty share by configuration (not criteria):")
    for name, rate in d["rates"].items():
        print(f"  {name:<52s} rate={rate:.4f} fp={d['fp_share'][name]:.4f}")
    print(f"\nFraud rate at B/(P_det*Pen) = {RATIO_GRID}:")
    for name, curve in d["curves"].items():
        print(f"  {name:<18s} " + " ".join(f"{v:.3f}" for v in curve))
    return 0 if all(c["passed"] for c in out["criteria"]) else 2


if __name__ == "__main__":
    sys.exit(main())

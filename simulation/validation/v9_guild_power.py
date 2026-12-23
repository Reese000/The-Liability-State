"""
v9_guild_power.py -- V9 Validation: opt-in guild market power and rent-seeking.

Spec: specs/VALIDATION_FRAMEWORK.md section 6.5.

Model (one static market equilibrium per seed and case):
  - 500 workers. Each supplies one unit of work in the guild sector or the open
    sector. Skill sets the defect rate. A worker's good output is 1 - defect.
  - Firms see only the sector and the membership badge, so they pay the group
    average output times the sector price per good unit.
  - Each sector has its own constant-elasticity demand. Prices clear both
    markets. No wage premium is typed in.
  - GuildAgent (src/agents/guild.py) admits members (quality floor, size limit,
    exam fee).

Two cases, each paired with a no-guild world using the same draws:
  closed  -- only members may work in the guild sector (the spec scenario);
  opt-in  -- non-members may also work there (the book's opt-in guilds).

The main case uses a quality floor and no binding quota. Quota, demand
elasticity and training-boost cases are printed for information only.

Readings of the spec that need a choice (fixed before the first run):
  - "Wage premium": mean ratio inside [1.05, 1.25] and two-sided one-sample
    t-test against 1.0 with p < 0.05.
  - "Rent-seeking dissipation": the table gives no number. It passes when guild
    revenue / operating cost <= RENT_RATIO_MAX. Both sides are assumptions, so
    this check says little about the world.
  - "Consumer surplus": change summed over both sectors, paired t-test.

Parameter block and seeds were written before the first run and are unchanged.
Fixed after the first run:
  - bug: the no-guild world paid guild-sector workers the open-sector average
    output; it now pays their own sector average, like the guild cases;
  - price bisection steps cut from 30 to 20 to keep the run under 60 seconds.
Fixed in a later review (no parameter, seed or threshold changed):
  - bug: in the no-guild world, workers still chose a sector using the
    open-sector average output as guild-sector pay; they now use the
    guild-sector average;
  - the quality floor, boost, size limit and fee that drive the market are now
    read from GuildAgent, not applied separately from Params.
  - bug: demand is not monotone when membership jumps, and the bisection could
    stop where a market does not clear (one opt-in seed, about 2% of demand
    unsold). Such results now trigger a price grid search, which keeps the
    point with the smallest gap. CLEAR_TOL is a solver setting added then.
With no members the revenue/cost ratio is undefined (nan) and counts as a miss.
Dues are computed here as a share of pay; GuildAgent.collect_dues (a share of
cash) is not used.

Exit code: 0 all criteria pass, 2 a criterion is missed, 1 code error.
"""

from __future__ import annotations

import math
import sys
import traceback
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import NormalDist

import numpy as np

_SIM = Path(__file__).resolve().parent.parent
if str(_SIM) not in sys.path:
    sys.path.insert(0, str(_SIM))

from src.agents.guild import GuildAgent
from src.core.ledger import EntityType, LedgerEngine


# ===================================================================
# Parameters (pre-registered)
# ===================================================================

SEEDS: tuple[int, ...] = tuple(range(9001, 9021))  # assumption: 20 paired seeds


@dataclass(frozen=True)
class Params:
    """All model parameters."""

    n_workers: int = 500          # spec 6.5.2
    ticks: int = 500              # spec 6.5.2; spreads one-off fees
    # Lichter, Peichl, Siegloch (2015), IZA DP 7958 version: preferred long-run
    # own-wage labour demand elasticity -0.246 (interval -0.072 to -0.446).
    elasticity: float = 0.246
    guild_share: float = 0.25     # assumption: share preferring guild work at equal pay
    taste_sd: float = 0.30        # assumption: spread of sector taste (log pay units)
    defect_max: float = 0.10      # assumption: defect rate = defect_max * (1 - skill)
    min_skill: float = 0.3        # assumption: GuildAgent default quality floor
    max_members: int = 500        # assumption: no binding quota in the main case
    testing_fee: float = 10.0     # assumption: GuildAgent default, in ticks of base pay
    boost: float = 1.0            # assumption: membership alone adds no output
    effort_max: float = 0.02      # assumption: exam effort per tick, uniform(0, max)
    dues_rate: float = 0.015      # assumption: dues as a share of member pay
    admin_cost: float = 0.01      # assumption: guild running cost per member per tick
    exam_cost: float = 10.0       # assumption: guild cost per admission (equals the fee)


RENT_RATIO_MAX = 2.0              # assumption: above this, revenue is ">> cost"
PREMIUM_BAND = (1.05, 1.25)       # spec 6.5.3
SUPPLY_CUT_MIN = 0.10             # spec 6.5.3
ALPHA = 0.05                      # spec 6.5.3
CLEAR_TOL = 0.01                  # solver: gap (share of demand) that starts a search


# ===================================================================
# Statistics
# ===================================================================

def t_test(diffs: np.ndarray) -> tuple[float, float]:
    """Two-sided one-sample t-test of mean zero (paired test on differences).

    Returns (t, p). The p-value integrates the Student t density numerically,
    using x = sqrt(df) * tan(theta) so the range is finite.
    """
    n = len(diffs)
    mean = float(np.mean(diffs))
    sd = float(np.std(diffs, ddof=1))
    if sd < 1e-12:
        return (0.0, 1.0) if abs(mean) < 1e-12 else (math.copysign(math.inf, mean), 0.0)
    t = mean / (sd / math.sqrt(n))
    df = n - 1
    lo = math.atan(abs(t) / math.sqrt(df))
    theta = np.linspace(lo, math.pi / 2, 20001)
    y = np.cos(theta) ** (df - 1)
    area = float(np.sum((y[1:] + y[:-1]) * np.diff(theta)) / 2)
    const = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(math.pi)
    return t, min(1.0, 2 * const * area)


# ===================================================================
# Market
# ===================================================================

@dataclass
class Draws:
    """Worker traits, shared by all cases of one seed."""

    skill: np.ndarray
    taste: np.ndarray   # log-pay taste for guild-sector work
    effort: np.ndarray  # exam effort cost per tick


@dataclass
class Outcome:
    """Equilibrium of one market."""

    price_g: float
    price_o: float
    guild_sector: np.ndarray  # bool: works in the guild sector
    member: np.ndarray        # bool: is a guild member
    wage_g: float             # mean pay in the guild sector
    wage_o: float             # mean pay in the open sector
    wage_member: float        # pay of a member (nan if none)
    gap: float                # worst |demand - supply| / demand of the two markets


def draw(seed: int, p: Params) -> Draws:
    """Draw worker traits for one seed."""
    rng = np.random.default_rng(seed)
    mu = p.taste_sd * NormalDist().inv_cdf(p.guild_share)
    return Draws(
        skill=rng.random(p.n_workers),
        taste=rng.normal(mu, p.taste_sd, p.n_workers),
        effort=rng.random(p.n_workers) * p.effort_max,
    )


@dataclass
class Rules:
    """Membership rules as GuildAgent applies them to one set of workers."""

    eligible: np.ndarray  # bool: GuildAgent would accept this worker
    boost: float
    max_members: int
    testing_fee: float


def make_guild(p: Params) -> tuple[LedgerEngine, GuildAgent]:
    """A new, empty guild and its ledger."""
    ledger = LedgerEngine(step_log=False)
    guild = GuildAgent(
        "guild", ledger, min_skill=p.min_skill, max_members=p.max_members,
        testing_fee=p.testing_fee, productivity_boost=p.boost, initial_cash=0.0,
    )
    return ledger, guild


def guild_rules(d: Draws, p: Params) -> Rules:
    """Ask GuildAgent who may join and on what terms."""
    ledger, guild = make_guild(p)
    eligible = np.zeros(p.n_workers, bool)
    for i, skill in enumerate(d.skill):
        ledger.register_entity(f"w{i}", EntityType.CITIZEN)
        eligible[i] = guild.can_join(f"w{i}", float(skill))[0]
    return Rules(eligible, guild.certification.productivity_boost,
                 guild.max_members, guild.certification.testing_fee)


def _mean(x: np.ndarray, mask: np.ndarray, default: float) -> float:
    return float(x[mask].mean()) if mask.any() else default


def choose(p_g: float, p_o: float, d: Draws, p: Params, case: str, rules: Rules) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Workers pick a sector and membership at given prices.

    Group average output depends on who picks what, so iterate to a fixed point.
    Returns (in guild sector, is member, output per worker).
    """
    base = 1.0 - p.defect_max * (1.0 - d.skill)
    eligible = rules.eligible if case != "none" else np.zeros(p.n_workers, bool)
    out = np.where(eligible, base * rules.boost, base)
    m_member = _mean(out, eligible, 1.0)
    m_non = _mean(base, ~eligible, float(base.mean()))
    m_open = float(base.mean())
    guild = member = np.zeros(p.n_workers, bool)
    for _ in range(30):
        pay_o = p_o * m_open
        pay_member = p_g * m_member * (1 - p.dues_rate) - rules.testing_fee / p.ticks - d.effort
        pay_member = np.where(eligible, np.maximum(pay_member, 1e-9), 1e-9)
        if case == "closed":
            best_guild, joins = pay_member, eligible
        else:
            # Opt-in, and the no-guild world (nobody eligible, so nobody joins).
            pay_non = p_g * m_non
            joins = eligible & (pay_member > pay_non)
            best_guild = np.where(joins, pay_member, pay_non)
        new_guild = np.log(best_guild / pay_o) + d.taste > 0
        if case == "closed":
            new_guild &= eligible
        new_member = new_guild & joins
        # Quota: the most skilled applicants get the places.
        if new_member.sum() > rules.max_members:
            keep = np.argsort(-np.where(new_member, d.skill, -1.0))[: rules.max_members]
            limited = np.zeros(p.n_workers, bool)
            limited[keep] = True
            if case == "closed":
                new_guild = limited
            new_member = limited
        done = np.array_equal(new_guild, guild) and np.array_equal(new_member, member)
        guild, member = new_guild, new_member
        if done:
            break
        m_member = _mean(out, member, m_member)
        # Guild-sector non-members (all of the guild sector with no guild).
        non = guild & ~member
        m_non = _mean(base, non, m_non)
        m_open = _mean(base, ~guild, m_open)
    output = np.where(member, out, base)
    return guild, member, output


def _bisect(excess, lo: float = -6.0, hi: float = 6.0, steps: int = 20) -> float:
    """Find the log price where a falling excess-demand function crosses zero."""
    for _ in range(steps):
        mid = (lo + hi) / 2
        if excess(math.exp(mid)) > 0:
            lo = mid
        else:
            hi = mid
    return math.exp((lo + hi) / 2)


def demand_scale(p: Params) -> tuple[float, float]:
    """Good units demanded at price 1 in the (guild, open) sectors."""
    mean_out = 1.0 - p.defect_max / 2
    total = p.n_workers * mean_out
    return total * p.guild_share, total * (1 - p.guild_share)


def clear(d: Draws, p: Params, case: str) -> Outcome:
    """Clear both labour markets for one case ('none', 'closed' or 'opt-in')."""
    a_g, a_o = demand_scale(p)
    rules = guild_rules(d, p)

    def open_price(p_g: float) -> float:
        def excess(p_o: float) -> float:
            guild, _, output = choose(p_g, p_o, d, p, case, rules)
            return a_o * p_o ** -p.elasticity - float(output[~guild].sum())
        return _bisect(excess)

    def excess_guild(p_g: float) -> float:
        guild, _, output = choose(p_g, open_price(p_g), d, p, case, rules)
        return a_g * p_g ** -p.elasticity - float(output[guild].sum())

    def solve(p_g: float) -> Outcome:
        p_o = open_price(p_g)
        guild, member, output = choose(p_g, p_o, d, p, case, rules)
        dem_g, dem_o = a_g * p_g ** -p.elasticity, a_o * p_o ** -p.elasticity
        gap = max(abs(dem_g - float(output[guild].sum())) / dem_g,
                  abs(dem_o - float(output[~guild].sum())) / dem_o)
        return Outcome(
            price_g=p_g, price_o=p_o, guild_sector=guild, member=member,
            wage_g=p_g * _mean(output, guild, math.nan),
            wage_o=p_o * _mean(output, ~guild, math.nan),
            wage_member=p_g * _mean(output, member, math.nan),
            gap=gap,
        )

    best = solve(_bisect(excess_guild))
    if best.gap <= CLEAR_TOL:
        return best
    # Search every falling sign change on a log-price grid.
    grid = np.linspace(-1.0, 1.0, 41)
    signs = [excess_guild(math.exp(x)) > 0 for x in grid]
    for i in range(len(grid) - 1):
        if signs[i] and not signs[i + 1]:
            got = solve(_bisect(excess_guild, float(grid[i]), float(grid[i + 1])))
            if got.gap < best.gap:
                best = got
    return best


def surplus_change(old: Outcome, new: Outcome, p: Params) -> float:
    """Change in consumer surplus: minus the area under demand, both sectors."""
    k = 1.0 - p.elasticity
    total = 0.0
    for a, p0, p1 in zip(demand_scale(p), (old.price_g, old.price_o), (new.price_g, new.price_o)):
        area = math.log(p1 / p0) if abs(k) < 1e-9 else (p1 ** k - p0 ** k) / k
        total -= a * area
    return total


def admit(d: Draws, member: np.ndarray, p: Params) -> tuple[float, float]:
    """Admit members through GuildAgent. Returns (revenue, cost) over all ticks."""
    ledger, guild = make_guild(p)
    for i in np.flatnonzero(member):
        wid = f"w{i}"
        ledger.register_entity(wid, EntityType.CITIZEN, initial_cash=p.testing_fee)
        guild.admit_member(wid, float(d.skill[i]))
    n = guild.member_count
    fees = guild.cash
    return fees, n * (p.exam_cost + p.admin_cost * p.ticks)


# ===================================================================
# Runs and criteria
# ===================================================================

def measure(seeds: list[int], p: Params, case: str) -> dict[str, np.ndarray]:
    """Per-seed metrics for one case, paired with the no-guild world."""
    keys = ("premium", "member_premium", "emp_with", "emp_without", "defect_g",
            "defect_o", "revenue", "cost", "d_cs", "members", "gap")
    rows: dict[str, list[float]] = {k: [] for k in keys}
    for seed in seeds:
        d = draw(seed, p)
        base, got = clear(d, p, "none"), clear(d, p, case)
        defect = p.defect_max * (1.0 - d.skill)
        fees, cost = admit(d, got.member, p)
        dues = p.dues_rate * np.nan_to_num(got.wage_member) * got.member.sum() * p.ticks
        non = got.guild_sector & ~got.member
        rows["premium"].append(got.wage_g / got.wage_o)
        rows["member_premium"].append(got.wage_member / (got.price_g * _mean(
            1.0 - defect, non, math.nan)))
        rows["emp_with"].append(float(got.guild_sector.sum()))
        rows["emp_without"].append(float(base.guild_sector.sum()))
        rows["defect_g"].append(_mean(defect, got.guild_sector, math.nan))
        rows["defect_o"].append(_mean(defect, ~got.guild_sector, math.nan))
        rows["revenue"].append(fees + float(dues))
        rows["cost"].append(cost)
        rows["d_cs"].append(surplus_change(base, got, p))
        rows["members"].append(float(got.member.sum()))
        rows["gap"].append(max(base.gap, got.gap))
    return {k: np.array(v) for k, v in rows.items()}


def grade(m: dict[str, np.ndarray], case: str) -> list[dict]:
    """Turn per-seed metrics into the five spec criteria."""
    premium = float(m["premium"].mean())
    _, p_prem = t_test(m["premium"] - 1.0)
    cut = float(1.0 - m["emp_with"].mean() / m["emp_without"].mean())
    gap = float(m["defect_g"].mean() - m["defect_o"].mean())
    ratio = float(m["revenue"].sum() / m["cost"].sum()) if m["cost"].sum() else math.nan
    d_cs = float(m["d_cs"].mean())
    _, p_cs = t_test(m["d_cs"])
    rows = [
        ("Wage premium", "T2", premium,
         f"in [{PREMIUM_BAND[0]}, {PREMIUM_BAND[1]}] and p<{ALPHA} (p={p_prem:.2g})",
         PREMIUM_BAND[0] <= premium <= PREMIUM_BAND[1] and p_prem < ALPHA),
        ("Supply restriction", "T1", cut, f">= {SUPPLY_CUT_MIN}", cut >= SUPPLY_CUT_MIN),
        ("Quality effect (guild minus open defect rate)", "T1", gap, "<= 0", gap <= 0),
        ("Rent-seeking dissipation (revenue/cost)", "T1", ratio,
         f"<= {RENT_RATIO_MAX}", ratio <= RENT_RATIO_MAX),
        ("Competition erosion (consumer surplus change)", "T1", d_cs,
         f"< 0 and p<{ALPHA} (p={p_cs:.2g})", d_cs < 0 and p_cs < ALPHA),
    ]
    return [{"name": f"{n} [{case}]", "tier": t, "value": v, "threshold": th,
             "passed": bool(ok), "max_gap": float(m["gap"].max()),
             "seeds_with_members": int((m["members"] > 0).sum())}
            for n, t, v, th, ok in rows]


def run(seeds: list[int] | tuple[int, ...] = SEEDS, p: Params = Params()) -> dict:
    """Run both guild cases and return {"stage", "criteria"}."""
    if len(seeds) < 10:
        raise ValueError("need at least 10 paired seeds")
    criteria: list[dict] = []
    for case in ("closed", "opt-in"):
        criteria += grade(measure(list(seeds), p, case), case)
    return {"stage": "V9", "criteria": criteria}


def sensitivity(seeds: list[int]) -> None:
    """Print information-only cases. They do not affect pass or fail."""
    base = Params()
    cases = [
        ("main", base),
        ("quota 110 members", replace(base, max_members=110)),
        ("quota 100 members", replace(base, max_members=100)),
        ("elasticity 0.072", replace(base, elasticity=0.072)),
        ("elasticity 0.446", replace(base, elasticity=0.446)),
        ("elasticity 1.0", replace(base, elasticity=1.0)),
        ("training boost 1.10", replace(base, boost=1.10)),
        ("no quality floor", replace(base, min_skill=0.0)),
    ]
    print("\nInformation only (not graded)")
    print(f"  {'case':<22}{'type':<8}{'premium':>8}{'emp cut':>9}{'CS chg':>9}"
          f"{'members':>9}{'mem/non':>9}")
    for label, p in cases:
        for case in ("closed", "opt-in"):
            m = measure(seeds, p, case)
            cut = 1.0 - m["emp_with"].mean() / m["emp_without"].mean()
            mem = m["member_premium"]
            mem_txt = f"{np.nanmean(mem):9.3f}" if np.isfinite(mem).any() else f"{'-':>9}"
            print(f"  {label:<22}{case:<8}{m['premium'].mean():8.3f}{cut:9.3f}"
                  f"{m['d_cs'].mean():9.2f}{m['members'].mean():9.1f}{mem_txt}")


def main() -> int:
    """Print every criterion and return the exit code."""
    try:
        result = run(SEEDS)
        print(f"V9 -- Opt-in guild market power ({len(SEEDS)} paired seeds, "
              f"{SEEDS[0]}..{SEEDS[-1]})")
        for c in result["criteria"]:
            print(f"  {'PASS' if c['passed'] else 'FAIL'} [{c['tier']}] {c['name']}: "
                  f"value={c['value']:.4f}  threshold: {c['threshold']}")
        for case in ("closed", "opt-in"):
            c = next(c for c in result["criteria"] if c["name"].endswith(f"[{case}]"))
            print(f"  {case}: seeds with any member {c['seeds_with_members']} of "
                  f"{len(SEEDS)}; worst market gap {c['max_gap']:.2%} of demand")
        sensitivity(list(SEEDS[:10]))
        missed = sum(not c["passed"] for c in result["criteria"])
        print(f"\n{missed} of {len(result['criteria'])} criteria missed")
        return 2 if missed else 0
    except Exception:
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

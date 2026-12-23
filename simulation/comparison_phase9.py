"""Phase 9: compare systems of rules in a closed economy whose books balance.

Phase 8 pays wages out of an outside account, never lets households spend and
gives most systems their own unsourced settings. Phase 9 starts again:

  * One population, one technology, one set of random draws for every system.
    Only rules differ, and each rule is a row in data/phase9_rules.csv with a
    source or the label 'assumption'.
  * Everything produced is somebody's income, and all income is spent, saved or
    taxed. The run stops if a yearly sum is off by more than one part in 10^9.
  * Taxes are the measured shares of GDP. Services in kind are counted at cost.

Units: US dollars of 2025 per adult, with growth taken out. One step = one year.
Design and limits: PHASE9.md. Decision: DECISIONS.md D56.

This file is the model. compare_phase9.py runs the comparison, validate_phase9.py
the checks against measured figures.
"""
import csv
import os

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.join(HERE, 'data', 'phase9_rules.csv')
N_ADULTS, YEARS = 2000, 40

# What each system is made of. 'budget' names the country whose taxes and
# spending it uses, or one of the three hypothetical budgets.
SYSTEMS = {
    'LS_A':          dict(budget='land', rule='A', harm='LS'),
    'LS_B':          dict(budget='land', rule='B', harm='LS'),
    'Mutualist':     dict(budget='land', rule='A', harm='Mutualist'),
    'Georgist_A':    dict(budget='land', rule='A', harm='US'),
    'Georgist_B':    dict(budget='land', rule='B', harm='US'),
    'Laissez_Faire': dict(budget='minimal', harm='None'),
    'UBI_VAT':       dict(budget='ubi', harm='US'),
    'Worker_Coop':   dict(budget='US', harm='US', coop=True),
    'US':            dict(budget='US', harm='US'),
    'Nordic':        dict(budget='Nordic', harm='Nordic'),
    'Germany':       dict(budget='Germany', harm='Germany'),
    'France':        dict(budget='France', harm='France'),
    'UK':            dict(budget='UK', harm='UK'),
    'Japan':         dict(budget='Japan', harm='Japan'),
    'South_Korea':   dict(budget='South Korea', harm='South Korea'),
    'Singapore':     dict(budget='Singapore', harm='Singapore'),
    'China':         dict(budget='China', harm='China'),
    'India':         dict(budget='India', harm='India'),
    'Brazil':        dict(budget='Brazil', harm='Brazil'),
}
NORDIC = ('Sweden', 'Denmark')          # 'Nordic' is their plain mean

# Switches a sensitivity run may set. The defaults are the main run.
OPTIONS = dict(service_value=1.0,       # worth of a dollar of public services in kind
               other_value=0.0,         # worth of a dollar of other state spending
               land_capitalised=True,   # does the land price fall with the tax?
               open_capital=False,      # does capital move until net returns are equal?
               full_harm=False,         # do awards also pay for lost quality of life?
               price_pollution=True,    # does the Liability State charge polluters?
               ls_harm=None,            # give LS_A and LS_B another system's liability rules
               saving_elasticity=0.0,   # response of saving to the net return
               cartel=False,            # do insurers collude in the first years?
               unemployment_cover=True, # the book's compulsory cover against losing a job
               pensions_honoured=False, # do land-tax systems pay the pensions earned before the start?
               rich_return=False,       # do large fortunes earn more than small ones?
               security='person',       # who pays for police, prisons and fire services where the state lives on
                                        # land tax: each 'person' the same, by 'income', the 'state', 'nobody'
               event=None,              # one accident larger than insurers can pay for (see _event)
               inheritance_tax=0.0)     # share of each estate the book's systems hand out equally


# ------------------------------------------------------------------ rules table
class Rules:
    """Reads the table. rules('param') for 'all', rules('param', scope) otherwise."""

    def __init__(self, path=RULES, changes=None):
        with open(path, newline='') as f:
            self.v = {(r['param'], r['scope']): float(r['value']) for r in csv.DictReader(f)}
        for key, value in (changes or {}).items():
            if key not in self.v:
                raise KeyError(key)
            self.v[key] = float(value)

    def __call__(self, param, scope='all'):
        if scope == 'Nordic':
            return sum(self.v[param, c] for c in NORDIC) / len(NORDIC)
        return self.v[param, scope]

    def get(self, param, scope, default):
        return self(param, scope) if (param, 'Sweden' if scope == 'Nordic' else scope) in self.v else default

    def series(self, param):
        return np.array([v for (p, _), v in sorted(self.v.items()) if p == param])


# ------------------------------------------------------------------- statistics
def gini(x):
    x = np.sort(np.maximum(x, 0.0)); n, s = len(x), x.sum()
    return float(2.0 * (np.arange(1, n + 1) @ x) / (n * s) - (n + 1.0) / n) if s > 0 else 0.0


def top_share(x, f):
    x = np.sort(x)[::-1]; k = max(1, int(round(f * len(x))))
    return float(x[:k].sum() / x.sum())


def ranks(x):
    r = np.empty(len(x)); r[np.argsort(x, kind='stable')] = (np.arange(len(x)) + 0.5) / len(x)
    return r


# ------------------------------------------------- people and luck, fixed per seed
def wealth_quantiles(rules, n):
    """Net worth of n people in rank order, mean 1, matching the measured shares."""
    t1, t10, b40 = rules('wealth_top1'), rules('wealth_top10'), rules('wealth_bottom40')
    p = (np.arange(n) + 0.5) / n
    w = np.zeros(n)
    low = p < 0.4
    w[low] = (p[low] / 0.4) ** 3
    w[low] *= b40 * n / w[low].sum()
    start = w[low][-1]
    for lo, hi, share in ((0.4, 0.9, 1 - b40 - t10), (0.9, 0.99, t10 - t1)):
        m = (p >= lo) & (p < hi); q = (p[m] - lo) / (hi - lo); a, b = 0.0, 30.0
        for _ in range(60):                       # slope that gives the group its share
            k = (a + b) / 2
            a, b = (k, b) if start * np.exp(k * q).sum() < share * n else (a, k)
        w[m] = start * np.exp(k * q); start = w[m][-1]
    m = p >= 0.99; u = 1 - (p[m] - 0.99) / 0.01; a, b = 1.001, 50.0
    for _ in range(60):
        k = (a + b) / 2
        a, b = (k, b) if start * (u ** (-1 / k)).sum() > t1 * n else (a, k)
    w[m] = start * u ** (-1 / k)
    return w * n / w.sum()


class Panel:
    """Ages, skills, jobs, deaths, heirs, returns and accidents of every year.

    Drawn once per seed from one stream per purpose, so no rule can shift them.
    """

    def __init__(self, seed, rules, sigma, old_share=None, n=N_ADULTS, years=YEARS):
        rs = [np.random.RandomState([seed, k]) for k in range(10)]
        old = rules('old_share', 'US') if old_share is None else old_share
        self.n, self.years, self.seed = n, years, seed
        self.death = (1 - old) / (45 * old)       # keeps the old share steady
        vp, vt = rules('permanent_shock_variance'), rules('transitory_shock_variance')
        v0 = max(sigma ** 2 - vt - vp * 22.5, 0.02)
        is_old = np.arange(n) < round(old * n)
        age = np.where(is_old, 64 + rs[0].geometric(self.death, n), rs[0].randint(20, 65, n)).astype(float)
        z = rs[1].standard_normal(n) * np.sqrt(v0 + vp * np.minimum(age - 20, 45))
        jobless = np.zeros(n, bool)
        share, stay = rules('jobless_share'), rules('jobless_persistence')
        self.age, self.eff, self.jobless, self.dies, self.heirs = [], [], [], [], []
        self.shock, self.hurt, self.at_work, self.loss = [], [], [], []
        self.job, self.spell = [], []             # who moves in or out of work first; years without a job
        job, spell = rs[9].random_sample(n), np.zeros(n)
        self.skill0 = None
        rho = rules('heir_rank_corr')
        for t in range(years):
            working = age < 65
            var = v0 + vp * np.minimum(age - 20, 45)
            zs = z / np.sqrt(var)
            p = np.clip(2 * share * (1 - ranks(np.where(working, zs, 9.0)) * n / max(working.sum(), 1)), 0, 0.9)
            u = rs[2].random_sample(n)
            jobless = u < p if t == 0 else np.where(jobless, u < stay + (1 - stay) * p, u < (1 - stay) * p)
            tr = rs[3].standard_normal(n) * np.sqrt(vt)
            self.age.append(age.copy())
            self.eff.append(np.exp(z - var / 2 + np.where(working, tr - vt / 2, 0.0)))
            self.jobless.append(jobless & working)
            spell = np.where(jobless & working, rs[9].geometric(1 - stay, n) if t == 0 else spell + 1, 0)
            self.job.append(job.copy()); self.spell.append(spell.copy())
            if t == 0:
                self.skill0 = zs.copy()
            self.shock.append(rs[4].standard_normal(n) * rules('return_shock_sd'))
            self.hurt.append(rs[5].random_sample(n)); self.at_work.append(rs[6].random_sample(n))
            self.loss.append(np.minimum(rules('loss_median') * np.exp(rules('loss_sigma') * rs[7].standard_normal(n)),
                                        rules('loss_cap')))
            dies = ~working & (rs[0].random_sample(n) < self.death)
            pool = np.flatnonzero((age >= 45) & (age <= 60))
            order = pool[np.argsort(zs[pool], kind='stable')]
            noise = rs[8].standard_normal((n, 2)); heirs = []
            for i in np.flatnonzero(dies):        # an heir near the parent's rank, with noise
                goal = rho * zs[i] + np.sqrt(1 - rho ** 2) * noise[i]
                k = np.searchsorted(zs[order], goal)
                heirs.append((i, order[min(k[0], len(order) - 1)], order[min(k[1], len(order) - 1)]))
            self.dies.append(dies); self.heirs.append(np.array(heirs, dtype=int).reshape(-1, 3))
            z = np.where(dies, rs[1].standard_normal(n) * np.sqrt(v0),
                         z + np.where(working, rs[1].standard_normal(n) * np.sqrt(vp), 0.0))
            jobless = jobless & ~dies
            job = np.where(dies, rs[9].random_sample(n), job); spell = np.where(dies, 0, spell)
            age = np.where(dies, 20.0, age + 1)
        self.wealth_rank, self.land_rank = start_ranks(seed, self.skill0, self.age[0], rules)

    def event(self, mean, share, sigma):
        """Losses of one large accident: this mean per adult, borne by this share of all adults."""
        r = np.random.RandomState([self.seed, 10])
        x = (r.random_sample(self.n) < share) * np.exp(sigma * r.standard_normal(self.n))
        return x * mean / x.mean()


def start_ranks(seed, skill, age, rules):
    """Year 0: ranks of net worth, and scores that order people by land."""
    rs = np.random.RandomState([seed, 99]); n = len(skill)
    a, b = rules('wealth_earnings_corr'), rules('wealth_age_corr')
    ag = (age - age.mean()) / age.std()
    w = ranks(a * skill + b * ag + np.sqrt(max(1 - a * a - b * b, 0)) * rs.standard_normal(n))
    c = rules('land_rank_corr')
    land = c * _normal(w) + np.sqrt(1 - c * c) * rs.standard_normal(n)
    return w, land


def _normal(p):
    """Normal score of a rank, read from a table of the bell curve."""
    grid = np.linspace(-4, 4, 4001); cdf = np.cumsum(np.exp(-grid ** 2 / 2)); cdf /= cdf[-1]
    return np.interp(p, cdf, grid)


# --------------------------------------------------------------- budgets and taxes
class Wedge:
    """Taxes on work as a share of labour cost, linear in the log of relative pay."""

    def __init__(self, rules, country):
        self.x = np.log([0.67, 1.0, 1.67])
        self.y = np.array([rules('tax_wedge_%d' % k, country) for k in (67, 100, 167)])
        self.lo, self.hi = np.diff(self.y) / np.diff(self.x)
        self.top = self.y[2] + max(self.hi, 0.0)

    def __call__(self, rel):
        """Average and marginal rate at pay `rel` (1 = average full-time pay)."""
        lx = np.log(np.maximum(rel, 1e-6)); low = lx < self.x[1]
        avg = self.y[1] + (lx - self.x[1]) * np.where(low, self.lo, self.hi)
        inside = (avg > 0) & (avg < self.top)
        avg = np.clip(avg, 0.0, self.top)
        return avg, np.clip(avg + np.where(inside, np.where(low, self.lo, self.hi), 0.0), 0.0, 0.95)


class Budget:
    """Shares of GDP a system collects and spends.

    own_people=False moves a country's rules to the common population: pensions and
    care per older person stay the same, and direct taxes move with their cost.
    """

    def __init__(self, rules, kind, own_people=False):
        self.kind, self.land = kind, kind == 'land'
        self.country = kind if kind not in ('land', 'minimal', 'ubi') else None
        c = self.country
        if c is None:
            self.wedge = None; self.direct = self.indirect = self.pension = self.family = 0.0
            self.jobless = self.assist = self.services = self.state = self.pension_tax = self.informal = self.forced = 0.0
            self.environment = 0.0
            return
        k = 1.0 if own_people else rules('old_share', 'US') / rules('old_share', c)
        self.wedge = Wedge(rules, c)
        pension, care, old_care = (rules(x, c) for x in ('spend_pension_cash', 'spend_care', 'spend_care_old'))
        self.pension, self.family = pension * k, rules('spend_family_cash', c)
        self.jobless, self.assist = rules('spend_jobless_cash', c), rules('spend_assistance_cash', c)
        self.services = rules('spend_health', c) + rules('spend_education', c) + care - old_care * (1 - k)
        self.state = rules('spend_defence', c) + rules('spend_order', c)
        self.direct = rules('tax_direct', c) - (pension + old_care) * (1 - k)
        self.indirect, self.pension_tax = rules('tax_consumption', c), rules('pension_tax', c)
        self.informal, self.forced = rules('informal_share', c), rules.get('forced_saving', c, 0.0)
        self.environment = rules('environment_tax', c)
        self.rates = [rules('pension_rate_%d' % x, c) for x in (50, 100, 200)]
        self.pension_floor, self.employer_tax = rules('pension_floor', c), rules.get('employer_tax', c, 0.0)


class Harm:
    """Liability rules: who pays when a business hurts someone, and how much care follows."""

    def __init__(self, rules, name):
        self.first = rules('first_party_work', name), rules('first_party_other', name)
        self.fault = [rules('fault_paid_work', name), rules('fault_paid_other', name)]
        self.new_market = name in ('LS', 'Mutualist')
        if self.new_market:                       # every firm must insure; some do not
            m, ws = rules('mandate_compliance'), rules('injury_work_share')
            wo = (1 - ws) * rules('injury_other_caused') * rules('injury_by_business')
            k = m * (ws * self.fault[0] + wo * self.fault[1]) / (ws + wo)     # harm an insurer has to price
            self.fault = [f * (m + (1 - m) * rules('award_paid_in_full')) for f in self.fault]
        else:
            k = rules('deter_insured', name)
        self.s = k * rules('deter_priced', name) + (1 - k) * rules('deter_court', name)
        self.claimant, self.defence = rules('legal_claimant', name), rules('legal_defence', name)


# --------------------------------------------------------------------- the economy
class Economy:
    """One system on one panel. run() returns a dict of yearly outcome arrays."""

    def __init__(self, rules, panel, system, calib, opts=None, own_people=False, poverty_line=None):
        self.R, self.P, self.cal = rules, panel, calib
        self.o = dict(OPTIONS, **(opts or {}))
        spec = SYSTEMS[system] if isinstance(system, str) else system
        self.name, self.spec, self.line = system, spec, poverty_line
        self.book = spec['harm'] in ('LS', 'Mutualist')           # the book's own rules apply
        self.B = Budget(rules, spec['budget'], own_people)
        self.US = Budget(rules, 'US', own_people)
        harm = spec['harm']
        if self.o['ls_harm'] and harm == 'LS':
            harm = self.o['ls_harm']
        self.H, self.HUS = Harm(rules, harm), Harm(rules, 'US')
        self.polluter_pays = spec['harm'] in ('LS', 'Mutualist') and self.o['price_pollution']
        self.coop = rules('coop_profit_share', 'Worker_Coop') if spec.get('coop') else 0.0
        n = panel.n
        self.gdp0 = rules('gdp_per_adult')
        self.c = rules('labour_share'); self.y = rules('land_rent_yield')
        self.b = self.y * rules('land_value_per_adult') / self.gdp0
        self.a = 1 - self.c - self.b; self.d = rules('depreciation_rate'); self.g = rules('growth_rate')
        self.per_adult = 1 / rules('adults_per_citizen')
        self.state_cost = rules('state_cost_per_citizen', 'LS') * self.per_adult
        # the book makes police private, so where the state lives on land tax citizens get a bill;
        # elsewhere the state pays
        security = rules('security_per_citizen', 'LS') * self.per_adult; how = self.o['security']
        if how not in ('person', 'income', 'state', 'nobody'):
            raise ValueError(how)
        private = self.B.land and how in ('person', 'income')
        self.bill, self.bill_by_income = security if private else 0.0, how == 'income'
        if not private and how != 'nobody':
            self.state_cost += security
        self.insurers = None                      # what the last large accident did to insurers
        self.floor = rules('floor_per_citizen', 'LS') * self.per_adult
        q = [rules('saving_rate_q%d' % i) for i in (1, 2, 3, 4)]
        t5, t1 = rules('saving_rate_top5'), rules('saving_rate_top1')
        upper = (0.2 * rules('saving_rate_q5') - 0.04 * t5 - 0.01 * t1) / 0.15
        self.save_cut, self.save_rate = np.array([.2, .4, .6, .8, .95, .99]), np.array(q + [upper, t5, t1])
        self._start(n)

    # ---- start of year 0: every system inherits the same (US) wealth and land
    def _start(self, n):
        R, P = self.R, self.P
        V, bs = R('land_value_per_adult'), R('land_business_share'); self.V0 = V
        K = R('capital_output_ratio') * self.gdp0
        old = P.age[0] >= 65
        land = np.zeros(n)
        for m, q in ((~old, R.series('land_quantile_working')), (old, R.series('land_quantile_old'))):
            r = ranks(P.land_rank[m])
            land[m] = q[np.minimum((r * len(q)).astype(int), len(q) - 1)]
        self.land = land * (1 - bs) / land.mean()
        w = np.empty(n); w[np.argsort(P.wealth_rank, kind='stable')] = wealth_quantiles(R, n) * (K + V)
        k = np.maximum((w - V * self.land) / (1 + bs * V / K), -0.5 * V * self.land)
        pos = np.maximum(k, 0)
        self.k = np.where(k > 0, k * (K - np.minimum(k, 0).mean()) / pos.mean(), k)
        pot = self._potential(0)
        self.A = self.gdp0 / (K ** self.a * pot.mean() ** self.c)
        self.life = P.eff[0].copy(); self.life_n = np.ones(n)
        self.r_world = None
        self.rates = {}
        for b in (self.B, self.US):               # tax rates are set once, at the common start
            self.rates[id(b)] = self._fix_rates(b, pot, K)

    def _skill_pay(self, t):
        """Work a person can do in a year at US hours, with or without a job now."""
        return self.P.eff[t] * np.where(self.P.age[t] < 65, 1.0, self.R('old_hours'))

    def _potential(self, t):
        return np.where(self.P.jobless[t], 0.0, self._skill_pay(t))

    def _covered(self, t):
        """People without a job whom the book's compulsory cover still pays."""
        P = self.P
        return P.jobless[t] & (P.spell[t] <= self.R('cover_years', 'LS')) & (P.age[t] > 20)

    def _factor_income(self, Y, K, h_pot):
        """Labour cost, net capital income and land rent of each adult out of output Y."""
        bs = self.R('land_business_share'); pos = np.maximum(self.k, 0); pos = pos / pos.mean()
        rho = (self.a * Y) / K - self.d
        return self.c * Y * h_pot / h_pot.mean(), rho * self.k, self.b * Y * (self.land + bs * pos), rho

    def _formal(self, b, e):
        f = e > 0
        if b.informal > 0:
            r = np.zeros(len(e)); r[f] = ranks(e[f]); f = f & (r > b.informal)
        return f

    def _pay(self, e, t):
        """Average pay of working-age people with a job, and the median of all of them."""
        w = self.P.age[t] < 65
        return e[w & (e > 0)].mean(), max(np.median(e[w]), 1.0)

    def _pension(self, b, e, Y, t, floor=True):
        """Public pension of each adult: at least the legal minimum, the rest of the money by lifetime pay."""
        rel, old = self.life / self.life[self.P.age[t] < 65].mean(), self.P.age[t] >= 65
        r50, r100, r200 = b.rates
        a = np.interp(rel, (0.0, 0.5, 1.0, 2.0), (0.0, 0.5 * r50, r100, 2 * r200))
        a = (a + max(2 * r200 - r100, 0.0) * np.clip(rel - 2, 0.0, 2.0)) * old
        low = (b.pension_floor * self._pay(e, t)[0] / (1 + b.employer_tax) if floor else 0.0) * old
        money, up = b.pension * Y, old
        if money <= low.mean():
            return low * money / max(low.mean(), 1e-12)
        while True:         # who falls below the minimum gets the minimum; the others share what is left
            p = np.where(up, a * (money - low[~up].sum() / len(a)) / max(a[up].sum() / len(a), 1e-12), low)
            if not (p < low - 1e-9).any():
                return p
            up = up & (p >= low)

    def _cash(self, b, e, Y, t):
        """Pensions; other cash; assistance at zero pay; cash per adult without a job.

        More adults are out of work than the model's jobless: the others live with someone who
        earns, so their cash is spread evenly over the people who do.
        """
        if b.country is None:
            return np.zeros(len(e)), np.zeros(len(e)), 0.0, 0.0
        w = self.P.age[t] < 65; med = self._pay(e, t)[1]
        need = np.where(w, np.maximum(0.0, 1 - e / med), 0.0); full = b.assist * Y / need.mean()
        out, j = 1 - self.R('employment_rate'), self.R('jobless_share')
        each = b.jobless * Y / (out * w.mean())
        idle = np.where(w, np.where(e > 0, (out - j) / (1 - j), 1.0), 0.0)
        pension = self._pension(b, e, Y, t)
        return pension, w * (b.family * Y / w.mean()) + full * need + b.jobless * Y * idle / idle.mean(), full, each

    def _save_rates(self, disp, old):
        s = self.save_rate[np.searchsorted(self.save_cut, ranks(disp), side='right')]
        return np.where(old, self.R('saving_rate_old'), s) * self.cal['saving_scale']

    def _saving(self, disp, old):
        return np.where(disp > 0, self._save_rates(disp, old) * disp, disp)

    def _fix_rates(self, b, pot, K):
        Y = self.gdp0
        out = dict(work=0.0, capital=0.0, buy=0.0, levy=0.0)
        e, cap, rent, _ = self._factor_income(Y, K, pot)
        cash = np.zeros(len(e))
        if b.kind == 'ubi':
            v = self.R('vat_rate', 'UBI_VAT'); out['buy'] = v / (1 + v)
        if b.kind == 'minimal':
            out['levy'] = self.state_cost / np.maximum(e + cap + rent, 0).mean()
        if b.country:
            avg = b.wedge(e / self._pay(e, 0)[0])[0] * self._formal(b, e)
            pension, other = self._cash(b, e, Y, 0)[:2]; cash = pension + other
            target = b.direct * Y - b.pension_tax * pension.mean(); got = (avg * e).mean()
            out['work'] = min(1.0, max(target, 0) / got)
            base = np.maximum(cap + rent, 0)
            out['capital'] = float(np.clip((target - out['work'] * got) / base.mean(), 0, 0.6))
            tax = out['work'] * avg * e + out['capital'] * base + b.pension_tax * pension
            disp = e + cap + rent + cash - tax
            out['buy'] = b.indirect * Y / (disp - self._saving(disp, self.P.age[0] >= 65)).mean()
            gap = b.pension + b.family + b.jobless + b.assist + b.services + b.state - b.direct - b.indirect
            out['levy'] = max(0.0, gap * Y / np.maximum(e + cap + rent, 0).mean())
        if b.land and self.o['pensions_honoured']:
            out['levy'] = self.US.pension * Y / np.maximum(e + cap + rent, 0).mean()
        return out

    # ---- land tax and what it leaves of the land price
    def _land_tax(self, rent, fee):
        """Tax per adult, land price, for total rent and pollution fees per adult."""
        if not self.B.land:
            return 0.0, rent / self.y
        if self.spec['rule'] == 'A':
            rate = self.R('land_tax_rate', 'LS')
            if self.o['land_capitalised']:
                return rent * rate / (self.y + rate), rent / (self.y + rate)
            return min(rent, rate * rent / self.y), rent / self.y
        tax = min(rent, max(0.0, self.state_cost + self.floor - fee))
        return tax, (rent - tax) / self.y if self.o['land_capitalised'] else rent / self.y

    def _dividend(self, mean, t):
        """The dividend of each adult and, apart, of the children who live with working-age adults."""
        own = self.R('adults_per_citizen'); w = self.P.age[t] < 65
        return np.full(len(w), own * mean), (1 - own) * mean * w / w.mean()

    def _security_bill(self, up, t):
        """What each adult pays for private police, prisons and fire services."""
        return self.bill * up / up.mean() if self.bill_by_income else sum(self._dividend(self.bill, t))

    # ---- what a rule set leaves people at common pay, holdings and hours
    def _at_reference(self, b, Y, e, ep, cap, rent, fee, t, coop):
        """Keep-rates at the margin and for taking a job, and resources after all rules.

        e is pay as it is, ep what each person earns or would earn with a job.
        """
        n = len(e); r = self.rates[id(b)]; buy = 1 - r['buy']; w = self.P.age[t] < 65
        base = np.maximum(cap + rent, 0)
        res = e + cap + rent - r['levy'] * np.maximum(e + cap + rent, 0)
        m = a = np.full(n, 1 - r['levy']); services = 0.0
        if coop:
            pool = coop * np.maximum(cap, 0); part = e > 0
            res = res - pool + pool.mean() * part / part.mean()
        if b.country:
            nw, med = self._pay(e, t); pension, other, full, each = self._cash(b, e, Y, t)
            res = res + pension * (1 - b.pension_tax) + other - r['capital'] * base
            res = res - self._formal(b, e) * r['work'] * b.wedge(e / nw)[0] * e
            avg, mar = b.wedge(ep / nw); f = self._formal(b, ep) * r['work']
            m = m - f * mar - np.where(w & (ep < med), full / med, 0.0)
            a = a - f * avg - np.where(w, (full * np.minimum(1.0, ep / med) + each) / np.maximum(ep, 1.0), 0.0)
            services = b.services * Y
        elif b.land:
            tax, _ = self._land_tax(rent.mean(), fee)
            res = res - tax * rent / rent.mean() + sum(self._dividend(max(0.0, tax + fee - self.state_cost), t))
            if self.book and self.o['unemployment_cover']:       # what the cover pays an average person out of work
                paid = self._covered(t).mean() / ((1 - self.R('employment_rate')) * w.mean())
                a = a - np.where(w, self.R('cover_replacement', 'LS') * paid, 0.0)
            if self.bill:
                up = np.maximum(e + cap + rent, 0); res = res - self._security_bill(up, t)
                if self.bill_by_income:
                    m, a = m - self.bill / up.mean(), a - self.bill / up.mean()
        elif b.kind == 'ubi':
            g = r['buy'] * (1 - self._saving(res, ~w).mean() / res.mean())
            res = res + max(0.0, g * res.mean() - self.state_cost) / (1 - g)
        return np.maximum(m, 0.05) * buy, np.maximum(a, 0.05) * buy, res * buy + self.o['service_value'] * services

    def _hours(self, t, pot, K, fee_share):
        """Hours next to US hours (1), and who has a job.

        The extensive response is one of people, not of the hours of those at work. The jobless of
        the model are a part s of all adults out of work and take that part of the change; the rest
        falls on people who work a part of the year. The old change their hours.
        """
        R, P = self.R, self.P; w = P.age[t] < 65; out = pot <= 0; full = self._skill_pay(t)
        Y = self.A * K ** self.a * pot.mean() ** self.c

        def under(b, y, fee, coop):
            e, cap, rent, _ = self._factor_income(y, K, pot); ep = self.c * y * full / pot.mean()
            return self._at_reference(b, y, e, ep, cap, rent, fee, t, coop), ep
        (m, a, q), _ = under(self.B, Y * (1 - fee_share), fee_share * Y, self.coop)
        (m0, a0, q0), ep = under(self.US, Y, 0.0, 0.0)
        g = (a / a0) ** R('hours_elasticity_extensive')
        s = R('jobless_share') / (1 - R('employment_rate')); idle = out[w].mean()
        start = out & w & (P.job[t] < s * (g - 1) * (1 - idle) / max(idle, 1e-9))
        stop = ~out & w & (P.job[t] < s * (1 - g))
        more = np.where(~w, g, np.where(g > 1, 1 + (1 - s) * (g - 1), g / (1 - s * np.minimum(1 - g, 1))))
        h = more * (m / m0) ** R('hours_elasticity_intensive') - R('income_effect') * (q - q0) / np.maximum(ep, 1.0)
        h = np.clip(h, 0.0, R('hours_cap') / np.where(w, 1.0, R('old_hours')))
        pot = np.where(start, full, np.where(stop, 0.0, pot))
        return np.where(pot > 0, h, 1.0), pot, m, m0

    # ---- accidents caused by business
    def _settle(self, loss, fp, f, promise):
        """What each victim gets; what own cover, liable firms and, out of that, lawyers get per adult."""
        award = promise * loss; net = (1 - self.H.claimant) * award
        total = np.minimum(np.maximum(award, fp * loss), fp * loss + net)
        back = fp * loss + net - total            # the victim's own insurer is repaid first
        return ((1 - f) * fp * loss + f * total, (fp * loss - f * back).mean(), f * award.mean(),
                f * (self.H.claimant * award).mean())

    def _event(self, t, premiums, promise):
        """One accident that insurers may be unable to pay for. Its claims come on top of the usual ones.

        o['event'] = dict(year, size, hurt, layers, stop, fail='even', pool='industry', own='apart'):
            size    harm done, as a share of a year's US output, the same dollars in every system
            hurt    share of all adults who are hurt
            layers  what pays, in this order: 'capital' (of insurers), 'levy' (on firms, a share of
                    premiums), 'dividend' (up to all of it). The rest of every claim stays unpaid.
            stop    months a business may not work after its insurer has failed.
            fail    'even': the share of insurers that fail is the share of their capital that is gone;
                    'late': none fails before all of it is gone, then all do
            pool    whose capital: 'industry' (all property and casualty insurers, the same dollars in
                    every system) or 'lines' (only what stands behind this model's own premiums)
            own     who pays what victims get from their own cover (health care, sick pay, disability):
                    'apart': others, in full, out of a levy on pay as in any year. Where liability
                    insurers fall short, own cover is repaid less. 'pool': the same insurers, so that
                    it is cut as well
        """
        ev, R, H = self.o['event'], self.R, self.H
        loss = self.P.event(ev['size'] * self.gdp0, ev['hurt'], R('loss_sigma'))
        got, first, fault, lawyers = self._settle(loss, H.first[1], H.fault[1], promise)
        apart = ev.get('own', 'apart') == 'apart'
        premiums = R('insurer_premiums_per_adult') if ev.get('pool', 'industry') == 'industry' else premiums[not apart]
        due = fault if apart else first + fault; capital = R('insurer_capital_ratio') * premiums
        x = dict(loss=loss, due=due, capital=capital)
        # what victims, their own cover and lawyers get when this share of the claims is paid
        x['paid'] = lambda part: (self._settle(loss, H.first[1], H.fault[1], promise * part) if apart
                                  else (part * got, 0.0, 0.0, part * lawyers))
        x['from_capital'] = min(due, capital)
        x['levy'] = min(due - x['from_capital'], R('insurer_levy_cap') * premiums) if 'levy' in ev['layers'] else 0.0
        failed = min(1.0, due / capital) if ev.get('fail', 'even') == 'even' else float(due > capital)
        x['stopped'] = failed * ev['stop'] / 12
        return x

    def _harm(self, t, working):
        R, P, H = self.R, self.P, self.H
        eps = R('injury_elasticity')
        factor = np.clip(H.s / self.HUS.s, 0.25, 4.0) ** -eps
        rate = R('injury_rate') * np.where(P.age[t] >= 65, R('injury_old_factor'), 1.0)
        hurt = P.hurt[t] < rate * factor
        third = R('injury_other_caused') * R('injury_by_business')
        ws = np.where(working, R('injury_work_share'), 0.0)
        at_work = hurt & (P.at_work[t] < ws)
        other = hurt & ~at_work & (P.at_work[t] < ws + (1 - ws) * third)
        q = R('quality_of_life_factor'); promise = q if self.o['full_harm'] else 1.0
        got = np.zeros(P.n); first = fault = lawyers = 0.0
        for m, fp, f in ((at_work, H.first[0], H.fault[0]), (other, H.first[1], H.fault[1])):
            x = self._settle(np.where(m, P.loss[t], 0.0), fp, f, promise)
            got += x[0]; first += x[1]; fault += x[2]; lawyers += x[3]
        load = 1 / R('insurance_loss_ratio')
        if H.new_market and self.o['cartel'] and t * 12 < R('cartel_months'):
            load *= 1 + R('cartel_markup')
        business = at_work | other
        base = R('injury_rate') * R('loss_median') * np.exp(R('loss_sigma') ** 2 / 2) * promise * (
            R('injury_work_share') + (1 - R('injury_work_share')) * third)
        s, s0 = np.clip(H.s, self.HUS.s / 4, self.HUS.s * 4), self.HUS.s
        care = base * eps / (1 - eps) * s0 ** eps * (s ** (1 - eps) - s0 ** (1 - eps))
        paid = fault * load + H.defence * fault       # premiums and defence, paid by firms
        out = dict(got=got, loss=np.where(business, P.loss[t], 0.0), first=first, paid=paid, care=care,
                   used=paid - fault + lawyers, q=q, promise=promise, event=None)
        if self.o['event'] and t == self.o['event']['year']:
            x = out['event'] = self._event(t, (fault * load, (first + fault) * load), promise)
            out['loss'] = out['loss'] + x['loss']; out['paid'] = paid + x['levy']
        return out

    def step(self, t):
        R, P, B, o = self.R, self.P, self.B, self.o
        n = P.n; old = P.age[t] >= 65; r = self.rates[id(B)]
        pot = self._potential(t); K = self.k.mean()
        # pollution: what is charged, what it costs to abate, what damage is left
        d0, eta = R('pollution_damage'), R('pollution_response')
        priced0 = min(1.0, self.US.environment / d0)
        priced = R('fee_full_damage', 'LS') if self.polluter_pays else (
            min(1.0, B.environment / d0) if B.country else 0.0)
        damage = d0 * (1 - eta * (priced - priced0)); abate = 0.5 * eta * d0 * (priced ** 2 - priced0 ** 2)
        fee_share = priced * damage if self.polluter_pays else 0.0
        h, pot, m, m0 = self._hours(t, pot, K, fee_share)
        H = self._harm(t, (pot > 0) & ~old)
        hp = pot * h; Kd = K
        hit = H['event']; open_share = 1 - hit['stopped'] if hit else 1.0
        make = lambda k: self.A * k ** self.a * hp.mean() ** self.c
        if o['open_capital']:                     # capital moves until owners keep the same return
            keep = (1 - r['capital']) * (1 - self.coop) * (1 - r['levy'])
            if self.r_world is None:
                ru = self.rates[id(self.US)]
                self.r_world = (self.a * self.gdp0 / K - self.d) * (1 - ru['capital']) * (1 - ru['levy'])
            fixed = H['paid'] + H['care']
            for _ in range(60):
                left = 1 - fee_share - abate - fixed / make(Kd)
                need = self.d + self.r_world / keep + R('liability_cost_of_capital') * self.polluter_pays
                Kd = 0.5 * Kd + 0.5 * self.a * left * make(Kd) / need
        Y = make(Kd) * open_share; fee = fee_share * Y      # a stop is too short to move capital
        net = Y - H['paid'] - H['care'] - fee - abate * Y    # what is left for wages, capital and land
        e, cap, rent, rho = self._factor_income(net, Kd, hp)
        abroad = rho * (Kd - K)                   # income of foreign owners (negative: ours abroad)
        if self.coop:
            pool = self.coop * np.maximum(cap, 0); part = np.where(old, R('old_hours'), 1.0) * h * (pot > 0)
            cap = cap - pool + pool.mean() * part / part.mean()
        market = e + cap + rent; up = np.maximum(market, 0)
        # people's own cover, a levy on pay: injuries everywhere, lost jobs under the book's rules
        load = 1 / R('insurance_loss_ratio'); full_pay = self.c * net * self._skill_pay(t) / hp.mean()
        cover = np.zeros(n)
        if self.book and o['unemployment_cover']:
            cover = self._covered(t) * (pot <= 0) * R('cover_replacement', 'LS') * full_pay
        own_cover = H['first'] + cover.mean(); first = own_cover * load / e.mean()
        pension, other_cash = self._cash(B, e, Y, t)[:2]; cash = pension + other_cash
        direct = np.zeros(n); services = state = 0.0
        if B.country:
            avg = B.wedge(e / self._pay(e, t)[0])[0] * self._formal(B, e) * r['work']
            direct = avg * e + r['capital'] * np.maximum(cap + rent, 0) + B.pension_tax * pension
            services, state = B.services * Y, B.state * Y
        elif not B.land:
            state = self.state_cost
        land_tax, V = self._land_tax(rent.mean(), fee)
        land_paid = land_tax * rent / rent.mean(); dividend = unpaid = 0.0
        div = kids = legacy = np.zeros(n); levy = 0.0
        if B.land:
            state = min(self.state_cost, land_tax + fee); unpaid = self.state_cost - state
            dividend = land_tax + fee - state; div, kids = self._dividend(dividend, t)
            if o['pensions_honoured']:            # the share of a US pension earned before year 0
                earned = np.clip((P.age[t] - t - 20) / 45, 0, 1)
                legacy = np.maximum(self._pension(self.US, e, Y, t, floor=False) * earned - div, 0)
                levy = r['levy'] = legacy.mean() / up.mean()
        lost = np.zeros(n); cut = 0.0             # what a large accident takes from owners and from the dividend
        if hit:
            left = hit['due'] - hit['from_capital'] - hit['levy']
            if B.land and 'dividend' in o['event']['layers']:
                cut = min(left, dividend); dividend -= cut; div, kids = self._dividend(dividend, t)
            part = 1 - (left - cut) / hit['due'] if hit['due'] else 0.0
            got, own, _, lawyers = hit['paid'](part); first += own / e.mean()
            H['got'] = H['got'] + got; H['used'] += lawyers
            pos = np.maximum(self.k, 0); lost = hit['from_capital'] * pos / pos.mean()
            self.insurers = dict(harm=hit['loss'].mean(), due=hit['due'], capital=hit['capital'], from_capital=hit['from_capital'],
                                 levy=hit['levy'], dividend_cut=cut, dividend_before=dividend + cut, claims_paid=part,
                                 loss_paid=got.mean() / max(hit['loss'].mean(), 1e-9), own_cover=own, stopped=hit['stopped'])
        bill = self._security_bill(up, t) if self.bill else np.zeros(n)
        foreign_tax = r['capital'] * max(abroad, 0.0) if B.country else 0.0
        # spending, saving and the taxes that depend on them (solved together)
        life = self.life / self.life[~old].mean()
        base = market - direct - land_paid - first * e + cash + div + kids + H['got'] + cover + legacy - bill
        ubi = 0.0; nw = self._pay(e, t)[0]
        for i in range(80):
            disp = base - levy * up + ubi
            if i < 10:                            # then hold them: a change of rank makes them jump,
                rate = self._save_rates(disp, old)          # and so does starting to draw savings down
            S = np.where(disp > 0, rate * np.maximum(disp - H['loss'], 0), disp)
            if o['saving_elasticity']:
                ru = self.rates[id(self.US)]
                ratio = max(rho, 1e-3) * (1 - r['capital']) * (1 - self.coop) / (
                    (self.a * self.gdp0 / (R('capital_output_ratio') * self.gdp0) - self.d) * (1 - ru['capital']))
                S = np.where((S > 0) & ~old, S * ratio ** o['saving_elasticity'], S)
            S = S + np.where(old, 0.0, R('saving_offset') * (self.US.pension - B.pension) / self.c * e)
            if B.forced:
                S = np.where(old, S, np.maximum(S, B.forced * e))
            S = np.minimum(S, np.maximum(disp, 0) + np.minimum(disp, 0))
            goal = R('drawdown_target') * life * nw * (1 - (direct * ~old).mean() / max((e * ~old).mean(), 1))
            draw = np.where(old, np.minimum(np.maximum(goal - disp, 0), np.maximum(self.k, 0) * P.death), 0.0)
            if i < 10:
                draws = draw > 0
            S = np.where(draws, np.minimum(disp, 0) - draw, S)
            if self.book:                         # a child's dividend stays in trust until it is grown
                S = S + np.minimum(kids, np.maximum(disp - np.maximum(S, 0), 0))
            C = disp - S; vat = r['buy'] * C
            taxes = direct.mean() + vat.mean() + foreign_tax
            if B.land:
                break
            new_levy = max(0.0, (cash.mean() + services + state - taxes) / up.mean())
            new_ubi = max(0.0, vat.mean() - state) if B.kind == 'ubi' else 0.0
            if B.kind == 'ubi':
                new_levy = 0.0
            done = abs(new_levy - levy) * up.mean() + abs(new_ubi - ubi) < 1e-7
            levy, ubi = new_levy, new_ubi
            if done:
                break
        revenue = taxes + levy * up.mean() + land_tax + fee
        rest = revenue - cash.mean() - services - state - dividend - cut - ubi - legacy.mean()   # other state spending
        used = H['used'] + H['care'] + abate * Y + (load - 1) * own_cover
        self.gap = (Y - self.d * Kd - used - (abroad - foreign_tax)) - (
            (C - vat).mean() + (S - lost).mean() + bill.mean() + services + state + rest)
        if abs(self.gap) > 1e-9 * Y or rest < -1e-3 or (B.land and rest > 1e-6 * Y):
            raise AssertionError(f'{self.name} year {t}: books off by {self.gap:.6f}, spare {rest:.6f}')
        # incomes, as in household_metrics.py
        post = disp - vat
        final = post + o['service_value'] * services + o['other_value'] * rest
        netinc = final - H['loss']; use = netinc - S    # income, and what is left of it to live on
        wealth = self.k + V * (self.land + R('land_business_share') * np.maximum(self.k, 0) / np.maximum(self.k, 0).mean())
        out = self._outcomes(t, locals())
        self._carry(t, S - lost, V)
        return out

    def _outcomes(self, t, v):
        P, R = self.P, self.R; old = v['old']; net = v['netinc']
        med = float(np.median(net)); low = np.sort(net)[:P.n // 10].mean()
        use = v['use']; umed = float(np.median(use))
        line, uline = (0.5 * x[t] for x in self.line) if self.line is not None else (0.5 * med, 0.5 * umed)
        H = v['H']; share = R('survey_capital_share')
        part = share * (v['cap'] + v['rent'])
        smarket = np.maximum(v['e'] + part, 0)
        stax = v['direct'] - self.rates[id(self.B)]['capital'] * np.maximum(v['cap'] + v['rent'], 0) * (1 - share)
        sdisp = np.maximum(v['e'] + part - stax + v['cash'] + v['div'] + v['kids'] + v['ubi'] + v['cover'] + v['legacy'], 0)
        smed = np.median(sdisp)
        keep = 0.5 * (v['m'] + v['m0'])           # value of an hour, half way between the two rule sets
        before = np.where(P.jobless[t], 0.0, 1.0); now = v['h'] * (v['pot'] > 0)       # hours next to the US
        effort = (now - before) * v['full_pay'] * keep
        hidden = (H['q'] - 1) * H['loss']
        work = (P.age[t] < 65)
        return dict(
            median_net_income=med, mean_net_income=float(net.mean()),
            median_less_effort=float(np.median(net - effort)),
            median_less_harm=float(np.median(net - v['damage'] * v['Y'])) ,
            mean_less_harm=float((net - hidden).mean() - v['damage'] * v['Y']),
            median_consumption=umed, consumption_tenth=float(np.sort(use)[:P.n // 10].mean()),
            poverty_consumption=float((use < uline).mean()), poverty_consumption_old=float((use[old] < uline).mean()),
            bottom_tenth=float(low), gini_net=gini(net),
            poverty_relative=float((net < 0.5 * med).mean()), poverty_absolute=float((net < line).mean()),
            poverty_old=float((net[old] < line).mean()),
            harm_uncompensated=float(1 - H['got'].sum() / max(H['loss'].sum(), 1e-9)) if H['promise'] == 1 else
            float(1 - H['got'].sum() / max(H['loss'].sum() * H['q'], 1e-9)),
            harm_borne=float((H['loss'] - np.minimum(H['got'], H['loss'])).mean()), harm_caused=float(H['loss'].mean()),
            output=float(v['Y']), hours=float(now[work].sum() / before[work].sum()),
            capital_output=float(v['K'] / v['Y']), top10_wealth=top_share(np.maximum(v['wealth'], 0), 0.1),
            top1_wealth=top_share(np.maximum(v['wealth'], 0), 0.01), median_wealth=float(np.median(v['wealth'])),
            revenue_share=float(v['revenue'] / v['Y']), services=float(v['services']),
            other_state_spending=float(v['rest']), dividend=float((v['dividend'] + v['ubi'])),
            land_tax=float(v['land_tax']), pollution_fee=float(v['fee']), rent=float(v['rent'].mean()),
            floor_shortfall=float(max(0.0, self.floor - v['dividend'])) if self.B.land else 0.0,
            state_costs_unpaid=float(v['unpaid']), land_price=float(v['V']),
            gini_market_working=gini(smarket[work]), gini_market=gini(smarket), gini_disposable=gini(sdisp),
            gini_disposable_working=gini(sdisp[work]), gini_disposable_old=gini(sdisp[~work]),
            poverty_survey=float((sdisp < 0.5 * smed).mean()), poverty_survey_old=float((sdisp[old] < 0.5 * smed).mean()),
            tax_direct=float(v['direct'].mean() / v['Y']), tax_buy=float(v['vat'].mean() / v['Y']), levy=float(v['levy']))

    # ---- wealth at the end of the year: saving, luck, deaths, forced sales
    def _carry(self, t, S, V):
        P, R = self.P, self.R; n = P.n
        k = self.k + S
        pos = np.maximum(k, 0); luck = P.shock[t] * pos
        if self.o['rich_return']:                 # set so that US wealth shares stay where they are
            r = ranks(k + V * self.land); luck = luck + pos * np.where(r > .99, .054, np.where(r > .9, .027, 0.0))
        k = k + luck - luck.mean() * pos / pos.mean()
        k = k / (1 + self.g)
        share = self.o['inheritance_tax'] if self.book else 0.0; pot_k = pot_land = 0.0
        for i, x, y in P.heirs[t]:
            owed = max(0.0, -(k[i] + V * self.land[i]))
            if owed:                              # an estate in debt: its lenders lose
                k[i] += owed; self._lenders_lose(k, owed)
            if share:                             # paid in kind, so nothing has to be sold
                pot_k += share * max(k[i], 0.0); pot_land += share * self.land[i]
                k[i] -= share * max(k[i], 0.0); self.land[i] -= share * self.land[i]
            for j in (x, y):
                k[j] += k[i] / 2; self.land[j] += self.land[i] / 2
            k[i] = self.land[i] = 0.0
        k = k + pot_k / n; self.land = self.land + pot_land / n
        # nobody may owe more than half the value of their land; a new tax does not make old loans due,
        # so the value is at least the one of year 0, and land is sold only where a sale still helps
        Vm = max(V, self.V0); under = k < -0.5 * Vm * self.land - 1e-9; room = V - 0.5 * Vm
        if under.any():
            sell = np.zeros(n)
            if room > 0.05 * Vm:
                sell = np.where(under, np.clip((-k - 0.5 * Vm * self.land) / room, 0, self.land), 0.0)
            k = k + V * sell; self.land = self.land - sell
            share = np.maximum(k, 0) * ~under; share = share / share.sum()
            k = k - V * sell.sum() * share; self.land = self.land + sell.sum() * share
            lost = np.where(under & (k < -0.5 * Vm * self.land - 1e-6), -k, 0.0)
            if lost.any():
                k = k + lost; self._lenders_lose(k, lost.sum())
        self.k = k
        if t + 1 < P.years:
            new = P.dies[t]; w = P.age[t] < 65
            self.life = np.where(new, P.eff[t + 1], np.where(w, (self.life * self.life_n + P.eff[t + 1]) / (self.life_n + 1), self.life))
            self.life_n = np.where(new, 1, self.life_n + w)

    @staticmethod
    def _lenders_lose(k, amount):
        pos = np.maximum(k, 0); k -= amount * pos / pos.sum()

    def run(self):
        rows = [self.step(t) for t in range(self.P.years)]
        return {key: np.array([r[key] for r in rows]) for key in rows[0]}


# ------------------------------------------------------------------- calibration
def _solve(f, lo, hi, steps):
    """Root of a rising function by bisection."""
    for _ in range(steps):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return (lo + hi) / 2


def fit_sigma(rules, seeds, country='US', own_people=False, old_share=None):
    """Spread of log earnings that gives a country its measured market-income Gini."""
    target = rules('gini_market_working', country)

    def miss(sigma):
        got = [Economy(rules, Panel(s, rules, sigma, old_share, years=1), dict(budget=country, harm=country),
                       dict(saving_scale=1.0), own_people=own_people).step(0)['gini_market_working'] for s in seeds]
        return np.mean(got) - target
    return _solve(miss, 0.3, 1.6, 12)


def fit(rules, opts=None, seeds=range(900, 904)):
    """The two numbers no source gives. Both use US figures only and are then fixed for all systems.

    sigma         spread of log earnings: the US market-income Gini in year 0.
    saving_scale  multiplies all saving rates: the US capital-output ratio stays where it is.
    """
    sigma = fit_sigma(rules, seeds)
    panels = [Panel(s, rules, sigma) for s in seeds]; goal = rules('capital_output_ratio')

    def miss(scale):
        got = [Economy(rules, p, 'US', dict(saving_scale=scale), opts).run()['capital_output'][-10:].mean() for p in panels]
        return np.mean(got) - goal
    return dict(sigma=float(sigma), saving_scale=float(_solve(miss, 0.1, 1.6, 9)))


def poverty_lines(us):
    """Half the US median, for income and for consumption, in each year."""
    return us['median_net_income'], us['median_consumption']

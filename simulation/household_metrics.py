"""Household measurement layer for the comparison runners.

The runners used to report the Gini and the "wealth" of cash balances only.
Cash balances are a stock; the target bands in specs/VALIDATION_FRAMEWORK.md
7.4.2 are defined on annual income before and after taxes and transfers. This
module records every tagged cash flow per person and builds the income concepts
from it. It only observes: it never changes a balance and draws no random number.

Income concepts (all per adult person, per 12-step year):
  market      wages, co-op pay, interest, capital and land gains paid in cash
  disposable  market - direct taxes and levies + cash transfers
  post_fiscal disposable - indirect taxes (VAT)
              This is the "after LVT + dividend" concept of 7.4.2.
  final       post_fiscal + in-kind public services at cost: tax collected, less
              administration, less cash transfers paid out, shared equally.
              National accounts value government output at cost as well.
  net         final + compensation received - injury losses suffered

Headline: `median_net_income`, the median of `net` over all adults in the last
complete year. It moves with wages, taxes, transfers, services and with harm
left uncompensated, which is the thing the Liability State claims to change.
"""
import numpy as np

YEAR = 12

MARKET = {'wage', 'coop', 'int', 'financial_income', 'patrimonial_rent',
          'capital_income', 'housing_gain'}
MARKET_COST = {'housing_cost'}
DIRECT_TAX = {'itax', 'lvt', 'pen', 'reuni_penalty'}
INDIRECT_TAX = {'vat'}
TRANSFER = {'div', 'welf', 'child_benefit', 'solidarity', 'agri_rebate', 'ubi'}
COMPENSATION = {'claim', 'judge', 'restitution'}
INSURANCE = {'prem', 'health_prem'}
# Swaps of land for cash, and bonds held in escrow, are not income.
CAPITAL_TRANSFER = {'bequest', 'inherit', 'loan', 'harberger_bond', 'harberger_bond_refund',
                    'harberger_sale', 'harberger_refusal_penalty',
                    'cpf_saving'}  # forced saving: still the worker's own money
# Taxes paid by businesses: public revenue, but no person's direct tax.
BUSINESS_TAX = {'ctax', 'carbon_tax'}
REVENUE = DIRECT_TAX | INDIRECT_TAX | BUSINESS_TAX

# apply_missing_mechanisms writes balances directly. These change income; the
# rest (inheritance, structural gap, power law, inflation) move wealth only.
MECH_INCOME = {'super_wealthy', 'immigrant_wedge', 'wage_competition', 'occupational_mobility',
               'capital_ownership', 'housing_market', 'gov_service_productivity', 'real_trade',
               'international_trade', 'public_goods', 'endogenous_tfp'}


def gini(values):
    """Gini on values floored at 0. Returns 0.0 for an empty or all-zero list."""
    x = np.sort(np.maximum(np.asarray(list(values), dtype=float), 0.0))
    n, s = len(x), x.sum()
    if n == 0 or s <= 0:
        return 0.0
    return float((2.0 * np.sum(np.arange(1, n + 1) * x) / (n * s)) - (n + 1.0) / n)


def top_share(values, fraction):
    """Share of the total held by the top `fraction`, interpolating a part agent."""
    x = np.sort(np.maximum(np.asarray(list(values), dtype=float), 0.0))[::-1]
    s = x.sum()
    if len(x) == 0 or s <= 0:
        return 0.0
    k = fraction * len(x)
    whole = int(k)
    part = x[whole] * (k - whole) if whole < len(x) else 0.0
    return float((x[:whole].sum() + part) / s)


class HouseholdLedger:
    _KEYS = ('market', 'direct_tax', 'indirect_tax', 'transfer', 'compensation', 'insurance', 'harm')

    def __init__(self, adults):
        self.adults = list(adults)
        self._set = set(self.adults)     # membership tests only, never iterated
        self.years = []
        self.unknown_tags = {}
        self.harm_total = self.harm_paid = 0.0
        self.harm_events = self.harm_events_paid = 0
        self.output_total = 0.0
        self.steps = 0
        self._reset()

    def _reset(self):
        self.cur = {k: dict.fromkeys(self.adults, 0.0) for k in self._KEYS}
        self.revenue = self.admin = self.cash_out = 0.0
        self.output = 0.0

    def flow(self, fr, to, tag, amt):
        c = self.cur
        if tag == 'lvt_evasion':        # land tax handed back: less revenue, less tax paid
            self.revenue -= amt
            if to in self._set:
                c['direct_tax'][to] -= amt
            return
        if tag in REVENUE:
            self.revenue += amt
        elif tag in TRANSFER:
            self.cash_out += amt
        elif tag == 'bloat':
            self.admin += amt
        if to in self._set:
            if tag in MARKET:
                c['market'][to] += amt
            elif tag in TRANSFER:
                c['transfer'][to] += amt
            elif tag in COMPENSATION:
                c['compensation'][to] += amt
                self.harm_paid += amt
                self.harm_events_paid += 1
            elif tag not in CAPITAL_TRANSFER:
                self.unknown_tags[tag] = self.unknown_tags.get(tag, 0.0) + amt
        if fr in self._set:
            if tag in DIRECT_TAX:
                c['direct_tax'][fr] += amt
            elif tag in INDIRECT_TAX:
                c['indirect_tax'][fr] += amt
            elif tag in INSURANCE:
                c['insurance'][fr] += amt
            elif tag in MARKET_COST:
                c['market'][fr] -= amt
            elif tag not in CAPITAL_TRANSFER:
                self.unknown_tags[tag] = self.unknown_tags.get(tag, 0.0) - amt

    def mechanism(self, name, before, after):
        if name not in MECH_INCOME:
            return
        for a in self.adults:
            d = after.get(a, 0.0) - before.get(a, 0.0)
            if d:
                self.cur['market'][a] += d

    def injury(self, person, loss):
        self.harm_total += loss
        self.harm_events += 1
        if person in self._set:
            self.cur['harm'][person] += loss

    def produce(self, amt):
        self.output += amt
        self.output_total += amt

    def end_step(self):
        self.steps += 1
        if self.steps % YEAR == 0:
            self.years.append((self.cur, self.revenue, self.admin, self.cash_out, self.output))
            self._reset()

    def concepts(self, year=-1):
        cur, revenue, admin, cash_out, output = self.years[year]
        n = len(self.adults) or 1
        in_kind = max(0.0, revenue - admin - cash_out) / n
        out = {k: [] for k in ('market', 'disposable', 'post_fiscal', 'final', 'net')}
        for a in self.adults:
            m = cur['market'][a]
            disp = m - cur['direct_tax'][a] + cur['transfer'][a]
            post = disp - cur['indirect_tax'][a]
            fin = post + in_kind
            out['market'].append(m)
            out['disposable'].append(disp)
            out['post_fiscal'].append(post)
            out['final'].append(fin)
            out['net'].append(fin + cur['compensation'][a] - cur['harm'][a])
        return out, {'in_kind_per_adult': in_kind, 'revenue_per_adult': revenue / n,
                     'output_per_adult': output / n}

    def results(self, net_worth_by_adult):
        """Metrics for the last complete year and for harm over the whole run."""
        nw = [net_worth_by_adult[a] for a in self.adults if a in net_worth_by_adult]
        res = {'median_net_worth': float(np.median(nw)) if nw else 0.0,
               'net_worth_top10_share': top_share(nw, 0.10),
               'net_worth_top1_share': top_share(nw, 0.01),
               'harm_events': self.harm_events, 'harm_total': self.harm_total,
               'harm_uncompensated': max(0.0, self.harm_total - self.harm_paid),
               'harm_uncompensated_share': (max(0.0, 1.0 - self.harm_paid / self.harm_total)
                                            if self.harm_total > 0 else None),
               'harm_unpaid_event_share': (max(0.0, 1.0 - self.harm_events_paid / self.harm_events)
                                           if self.harm_events else None),
               'unclassified_flows': {k: round(v, 2) for k, v in sorted(self.unknown_tags.items())}}
        if not self.years:
            return res
        c, pub = self.concepts()
        med = float(np.median(c['final']))
        ranked = np.sort(c['post_fiscal'])
        mpost = float(np.median(c['post_fiscal']))
        k = max(1, len(ranked) // 10)
        res.update(pub)
        res.update({
            'median_net_income': float(np.median(c['net'])),
            'mean_net_income': float(np.mean(c['net'])),
            'median_final_income': med,
            'median_post_fiscal_income': mpost,
            'median_market_income': float(np.median(c['market'])),
            'gini_market_income': gini(c['market']),
            'gini_disposable_income': gini(c['disposable']),
            'gini_post_fiscal_income': gini(c['post_fiscal']),
            'gini_final_income': gini(c['final']),
            'poverty_share': float(np.mean(np.asarray(c['post_fiscal']) < 0.5 * mpost)) if mpost > 0 else 1.0,
            'bottom_decile_to_median': float(np.mean(ranked[:k]) / mpost) if mpost > 0 else 0.0,
        })
        return res

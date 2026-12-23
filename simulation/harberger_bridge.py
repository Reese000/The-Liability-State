#!/usr/bin/env python3
"""
harberger_bridge.py — Adapter wiring existing Harberger module (src/mechanics/harberger.py)
into Phase 8's dict-based comparison runner.

INVESTIGATION OF EXISTING MODULE (src/mechanics/harberger.py, 844 lines):
- Uses LedgerEngine (src/core/ledger.py) for ALL state: 13 calls to ledger.transfer(),
  22 calls to ledger.get_balance(), plus ledger.entity_exists() and get_balance().cash
- LedgerEngine BalanceSheet has: cash, land_value, property_count, outstanding_liability,
  outstanding_claims — full double-entry accounting
- Phase 8 uses simple dict[str, float] balances with xf() transfer function (30 calls in comparison_phase8.py)
- Full LedgerEngine conversion of Phase 8 would require rewriting 1100+ lines of comparison_phase8.py

ADAPTER STRATEGY:
1. Create a SharedCashLedger (a LedgerEngine whose cash lives in one mapping)
2. Register all entities with initial cash
3. On the first operation, bind that mapping to Phase 8's bal dict
4. Run HarbergerMarket operations (advance_day, post_bid, accept_bid, refuse_bid, self_assess, assess_lvt);
   they read and write bal directly, so there is one cash record and nothing to sync
5. Land values and property counts are handled by the Harberger module internally

This is a thin adapter — NOT a reimplementation of the 844-line module.
"""
import logging
import numpy as np

_log = logging.getLogger('harberger_bridge')

# Import the existing Harberger module
try:
    from src.core.ledger import LedgerEngine, BalanceSheet, EntityType
    from src.mechanics.harberger import HarbergerMarket, BidStatus
    _HARBERGER_AVAILABLE = True
except ImportError:
    _log.warning("src.mechanics.harberger not available — falling back to dict-only mode")
    _HARBERGER_AVAILABLE = False
    # Stubs so imports don't break
    class HarbergerMarket:
        pass
    class BidStatus:
        PENDING = 'PENDING'
    LedgerEngine = BalanceSheet = object

HARBERGER_ESCROW = 'harberger_escrow'

# ─── One cash record ─────────────────────────────────────────────────


class _SharedCashSheet(BalanceSheet):
    """BalanceSheet whose cash is an entry in its ledger's cash mapping."""

    def __init__(self, ledger: 'SharedCashLedger', **fields):
        self._ledger = ledger
        super().__init__(**fields)

    @property
    def cash(self) -> float:
        return self._ledger.cash[self.entity_id]

    @cash.setter
    def cash(self, amount: float) -> None:
        self._ledger.cash[self.entity_id] = amount


class SharedCashLedger(LedgerEngine):
    """LedgerEngine that keeps no cash of its own once bound to a caller's dict."""

    def __init__(self, step_log: bool = True):
        super().__init__(step_log=step_log)
        self.cash: dict[str, float] = {}
        self._bound = False

    def register_entity(self, entity_id: str, entity_type: 'EntityType',
                        compact_id: str = '', initial_cash: float = 0.0) -> 'BalanceSheet':
        """Register as LedgerEngine does, with the cash held in self.cash.

        After bind(), an id that already has cash in the bound dict keeps that
        cash. A different non-zero initial_cash for it is refused."""
        if self._bound and entity_id in self.cash:
            if initial_cash and initial_cash != self.cash[entity_id]:
                raise ValueError(f"Entity {entity_id} already holds other cash")
            initial_cash = self.cash[entity_id]
        super().register_entity(entity_id, entity_type, compact_id, initial_cash)
        sheet = _SharedCashSheet(self, entity_id=entity_id, entity_type=entity_type,
                                 cash=initial_cash, compact_id=compact_id)
        self.balances[entity_id] = sheet
        return sheet

    def bind(self, bal: dict[str, float]) -> None:
        """Make bal the cash record. A registered entity missing from bal is added
        with its registered cash. A second, different dict is refused."""
        if bal is self.cash:
            return
        if self._bound:
            raise ValueError("Ledger is already bound to another cash dict")
        for eid in self.balances:
            bal.setdefault(eid, self.cash[eid])
        self.cash = bal
        self._bound = True

    def begin_step(self) -> None:
        """Start a step. Cash the caller moved since the last step is booked as an
        external adjustment, so close_step checks only what happens inside the step."""
        super().begin_step()
        total = sum(bs.cash for bs in self.balances.values())
        self.external_cash_adjustments += total - self._cash_basis
        self._cash_basis = total


# ─── Adapter ─────────────────────────────────────────────────────────


def create_harberger_market(config: dict, workers: list[dict],
                            retirees: list[dict], businesses: list[dict],
                            wland: dict, rland: dict, bland: dict) -> 'HarbergerMarketAdapter':
    """Create a Harberger market adapter wrapping the existing module.

    Returns HarbergerMarketAdapter (not the raw HarbergerMarket).
    """
    if not _HARBERGER_AVAILABLE:
        _log.error("Cannot create Harberger market: src.mechanics.harberger not available")
        return None

    lvt_r = float(config.get('lvt_rate', 0.03))
    sa_rate = float(config.get('harberger_self_assess_rate', 0.1))
    bid_prob = float(config.get('harberger_bid_probability', 0.02))
    buyer_frac = float(config.get('harberger_buyer_fraction', 0.3))

    return HarbergerMarketAdapter(
        lvt_rate=lvt_r,
        self_assess_rate=sa_rate,
        bid_probability=bid_prob,
        buyer_fraction=buyer_frac,
        workers=workers,
        retirees=retirees,
        businesses=businesses,
        wland=wland,
        rland=rland,
        bland=bland,
    )


class HarbergerMarketAdapter:
    """Adapter between Phase 8's dict balances and the existing Harberger module.

    Uses the canonical HarbergerMarket from src/mechanics/harberger.py internally.
    The module's ledger reads and writes Phase 8's dict directly.
    """

    def __init__(
        self,
        lvt_rate: float = 0.03,
        self_assess_rate: float = 0.1,
        bid_probability: float = 0.02,
        buyer_fraction: float = 0.3,
        workers: list[dict] | None = None,
        retirees: list[dict] | None = None,
        businesses: list[dict] | None = None,
        wland: dict | None = None,
        rland: dict | None = None,
        bland: dict | None = None,
    ):
        self.lvt_rate = lvt_rate
        self.self_assess_rate = self_assess_rate
        self.bid_probability = bid_probability
        self.buyer_fraction = buyer_fraction
        self.step = 0
        # Sale-attempt rejections by kind. Reported by bridge_stats().
        self.sale_failures = {'accept': 0, 'refuse': 0, 'bid': 0}
        # Caller-side (Phase 8) cash changes that enter or leave the market.
        self.external_flow_in = 0.0
        self.external_flow_out = 0.0
        # Market-internal conservation, checked once per advance_step / collect_lvt.
        self.market_checks = 0
        self.market_unbalanced_steps = 0
        self.market_max_imbalance = 0.0

        # Ledger with no separate cash copy (see SharedCashLedger)
        self.ledger = SharedCashLedger(step_log=False)

        # Register all entities
        for w in (workers or []):
            self.ledger.register_entity(w['id'], EntityType.CITIZEN,
                                        compact_id='alpha', initial_cash=w.get('cash', 0))
        for r in (retirees or []):
            self.ledger.register_entity(r['id'], EntityType.CITIZEN,
                                        compact_id='alpha', initial_cash=r.get('cash', 0))
        for b in (businesses or []):
            self.ledger.register_entity(b['id'], EntityType.BUSINESS,
                                        compact_id='alpha', initial_cash=b.get('cash', 0))
        self.ledger.register_entity('trust', EntityType.TRUST, initial_cash=0)
        self.ledger.register_entity('sys', EntityType.SYSTEM, initial_cash=500_000_000)
        self.ledger.register_entity('bank', EntityType.SYSTEM, initial_cash=0)
        self.ledger.register_entity(HARBERGER_ESCROW, EntityType.SYSTEM, initial_cash=0)

        # Create the canonical HarbergerMarket
        # NOTE: The existing HarbergerMarket.assess_lvt() applies the FULL lvt_rate
        # per assessment call. Phase 8 uses lvt_rate/12 per monthly step.
        # We pass lvt_rate/12 so the monthly LVT matches Phase 8's convention.
        self.market = HarbergerMarket(
            ledger=self.ledger,
            lvt_rate=lvt_rate / 12,  # Convert annual to monthly for per-step LVT
            escrow_account=HARBERGER_ESCROW,
            bond_fraction=0.1,
        )

        # Register all land parcels
        wland = wland or {}
        rland = rland or {}
        bland = bland or {}

        for w in (workers or []):
            val = wland.get(w['id'], 50000)
            self.market.register_parcel(f"land_{w['id']}", w['id'], val)
        for r in (retirees or []):
            val = rland.get(r['id'], 100000)
            self.market.register_parcel(f"land_{r['id']}", r['id'], val)
        for b in (businesses or []):
            val = bland.get(b['id'], 100000)
            self.market.register_parcel(f"land_{b['id']}", b['id'], val)

        # Cash as the market last left it. Only used to report boundary flows.
        self._last_cash = {eid: bs.cash for eid, bs in self.ledger.balances.items()}

        _log.info("Harberger adapter: %d parcels on LedgerEngine",
                  len(self.market.parcels))

    @property
    def parcels(self):
        """Expose the underlying market's parcels for inspection."""
        return self.market.parcels

    # ── Boundary flows (reporting only) ───────────────────────────

    def _open_market(self, bal: dict[str, float]) -> None:
        """Bind bal as the cash record and count what Phase 8 moved in or out.

        Phase 8 moves money outside the Harberger market (wages, loans, bank
        money creation). Those changes are boundary flows, not market transfers.
        """
        self.ledger.bind(bal)
        for eid, cash in bal.items():
            if eid in self.ledger.balances:
                delta = cash - self._last_cash.get(eid, cash)  # new since init: no flow
                if delta > 0:
                    self.external_flow_in += delta
                elif delta < 0:
                    self.external_flow_out += -delta

    def _close_market(self) -> None:
        """Remember the cash the market left, for the next boundary count."""
        for eid, bs in self.ledger.balances.items():
            self._last_cash[eid] = bs.cash

    # ── Harberger operations (delegated to existing module) ────────

    def advance_step(self, rng: np.random.RandomState,
                     all_agent_ids: list[str],
                     bal: dict[str, float],
                     land_values: dict[str, float] | None = None):
        """Run one Harberger step: self-assessment → bidding → LVT.

        Delegates all operations to the canonical HarbergerMarket.
        """
        self.step += 1

        self._open_market(bal)
        self.ledger.begin_step()
        market_before = self._total_cash()

        # Who may bid is fixed by cash at the start of the step, before
        # advance_day returns the bonds of expired bids.
        buyer_pool = [aid for aid in all_agent_ids
                      if bal.get(aid, 0) > 5000
                      and aid in self.ledger.balances]

        # Advance market day (processes bid lifecycles)
        self.market.advance_day()

        # Self-assessment: owners adjust declared values toward true values
        if land_values and self.self_assess_rate > 0:
            for pid, parcel in self.market.parcels.items():
                true_val = land_values.get(parcel.owner, parcel.declared_value)
                gap = true_val - parcel.declared_value
                if abs(gap) >= 0.01:
                    noise = gap * rng.uniform(-0.05, 0.05)
                    delta = gap * self.self_assess_rate + noise
                    new_val = max(1000.0, parcel.declared_value + delta)
                    try:
                        self.market.self_assess(pid, new_val)
                    except ValueError:
                        pass

        # Bidding: random agents bid on random parcels
        if self.bid_probability > 0 and self.market.parcels:
            parcel_ids = list(self.market.parcels.keys())
            if buyer_pool and parcel_ids:
                n_bidders = max(1, int(len(buyer_pool) * self.buyer_fraction))
                for _ in range(n_bidders):
                    if rng.random() >= self.bid_probability:
                        continue
                    pid = rng.choice(parcel_ids)
                    parcel = self.market.parcels[pid]
                    bidder = rng.choice(buyer_pool)
                    if bidder == parcel.owner:
                        continue
                    bid_price = max(parcel.declared_value,
                                    parcel.declared_value * rng.uniform(1.0, 1.15))
                    try:
                        bid = self.market.post_bid(pid, bidder, bid_price=bid_price)
                        _log.info("Bid %s: %.0f on %s from %s",
                                  bid.bid_id, bid_price, pid, bidder)
                        # Owner decision (30% accept / 10% refuse / rest pending)
                        owner_cash = self.ledger.get_balance(parcel.owner).cash
                        if rng.random() < 0.3:
                            try:
                                sale = self.market.accept_bid(pid, bid.bid_id)
                                _log.info("Forced sale: %s→%s parcel=%s price=%.0f",
                                          sale['seller'], sale['buyer'],
                                          pid, sale['sale_price'])
                            except ValueError as e:
                                self.sale_failures['accept'] += 1
                                _log.info("Accept failed: %s", e)
                        elif rng.random() < 0.1 and owner_cash > 0:
                            try:
                                self.market.refuse_bid(pid, bid.bid_id)
                            except ValueError as e:
                                self.sale_failures['refuse'] += 1
                                _log.info("Refuse failed: %s", e)
                    except ValueError as e:
                        self.sale_failures['bid'] += 1
                        _log.info("Bid failed: %s", e)

        self._check_market(market_before)
        self.ledger.close_step()

        self._close_market()

    def collect_lvt(self, bal: dict[str, float], collector: str = 'trust',
                    leakage: float = 0.0) -> float:
        """Collect LVT using the existing module's assess_lvt.

        LVT is assessed on declared_value, using the annual rate (the existing
        module applies the full rate per call — we pass lvt_rate/12 for monthly).
        `leakage` is the fraction of the bill that corruption leaves uncollected.
        """
        self._open_market(bal)
        self.ledger.begin_step()
        market_before = self._total_cash()

        # Use existing module's assess_lvt
        full_rate = self.market.lvt_rate
        self.market.lvt_rate = full_rate * (1.0 - leakage)
        try:
            result = self.market.assess_lvt(collector=collector)
        finally:
            self.market.lvt_rate = full_rate
        self._check_market(market_before)
        self.ledger.close_step()

        self._close_market()

        return result.get('total_lvt', 0.0)

    # ── Market conservation and reporting ──────────────────────────

    def _total_cash(self) -> float:
        return sum(bs.cash for bs in self.ledger.balances.values())

    def _check_market(self, before: float) -> bool:
        """Market operations move money with transfer() only, so total cash must
        be unchanged across them. Tolerance: 0.01 absolute or 1e-9 relative,
        whichever is larger."""
        imbalance = abs(self._total_cash() - before)
        tol = max(0.01, 1e-9 * abs(before))
        self.market_checks += 1
        if imbalance > tol:
            self.market_unbalanced_steps += 1
            self.market_max_imbalance = max(self.market_max_imbalance, imbalance)
            _log.warning("Market moved cash outside transfer(): %.4f", imbalance)
            return False
        return True

    def bridge_stats(self) -> dict:
        """Bridge-level counts. Included in summary() and in run results."""
        return {
            'sale_failures': dict(self.sale_failures),
            'external_flow_in': round(self.external_flow_in, 2),
            'external_flow_out': round(self.external_flow_out, 2),
            'market_checks': self.market_checks,
            'market_unbalanced_steps': self.market_unbalanced_steps,
            'market_max_imbalance': round(self.market_max_imbalance, 4),
        }

    def summary(self) -> dict:
        """Return market summary plus bridge_stats() under key 'bridge'."""
        base = self.market.summary() if hasattr(self.market, 'summary') else {}
        return {**base, 'bridge': self.bridge_stats()}

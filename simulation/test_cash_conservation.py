#!/usr/bin/env python3
"""Cash-conservation checks: LedgerEngine invariants, honesty discount, AllianceSkim reset, Harberger adapter bridge stats."""

import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
sys.path.insert(0, os.path.dirname(__file__))

import numpy as np

from src.core.ledger import LedgerEngine, EntityType
from src.mechanics.lvt import AllianceSkim
from adversarial.controller import _honesty_adjust as honesty_adjust
from harberger_bridge import HarbergerMarketAdapter

PASS, FAIL = 0, 0


def check(desc, ok):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ✅ {desc}")
    else:
        FAIL += 1
        print(f"  ❌ {desc}")


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


def guarded(fn):
    """Run one check body; an exception counts as a failure, and its message is printed."""
    try:
        return bool(fn())
    except Exception as e:
        print(f"     error: {type(e).__name__}: {e}")
        return False


def two_entity_ledger(step_log=False):
    L = LedgerEngine(step_log=step_log)
    L.register_entity("a", EntityType.CITIZEN, initial_cash=100.0)
    L.register_entity("b", EntityType.CITIZEN, initial_cash=50.0)
    return L


# ─── 1. transfer keeps conservation ─────────────────────────────────

print("=== 1. transfer() conserves cash ===")


def t1():
    L = two_entity_ledger()
    L.transfer("a", "b", "test", 30.0)
    ok, imb = L.check_cash_conservation()
    return ok is True and close(imb, 0.0)


check("transfer(): check_cash_conservation() True, imbalance 0", guarded(t1))

# ─── 2. direct write is visible as imbalance ────────────────────────

print("\n=== 2. Direct cash write is visible ===")


def t2a():
    L = two_entity_ledger()
    L.get_balance("a").cash += 25.0
    ok, imb = L.check_cash_conservation()
    return ok is False and close(imb, 25.0)


check("direct write (entity.cash += 25): check False, imbalance == 25", guarded(t2a))


def t2b():
    L = two_entity_ledger()
    L.get_balance("b").cash -= 40.0
    ok, imb = L.check_cash_conservation()
    return ok is False and close(imb, 40.0)


check("direct write (entity.cash -= 40): check False, imbalance == 40", guarded(t2b))

# ─── 3. set_cash is an authorised adjustment ────────────────────────

print("\n=== 3. set_cash() ===")


def t3a():
    L = two_entity_ledger()
    L.set_cash("a", 150.0)
    ok, _ = L.check_cash_conservation()
    return ok is True


check("set_cash(): check_cash_conservation() still True", guarded(t3a))


def t3b():
    L = two_entity_ledger()
    before = L.external_cash_adjustments
    L.set_cash("a", 150.0)
    return close(L.external_cash_adjustments - before, 50.0)


check("set_cash(): external_cash_adjustments moves by delta (+50)", guarded(t3b))

# ─── 4. close_step reports drift and clean steps ────────────────────

print("\n=== 4. close_step() ===")


def t4a():
    L = two_entity_ledger()
    L.get_balance("a").cash += 30.0
    m = L.close_step()
    return m["balanced"] is False and close(m["imbalance"], 30.0, tol=1e-4)


check(
    "close_step() after direct-write drift (+30): balanced False, imbalance 30",
    guarded(t4a),
)


def t4b():
    L = two_entity_ledger()
    L.transfer("a", "b", "test", 30.0)
    m = L.close_step()
    return m["balanced"] is True and close(m["imbalance"], 0.0, tol=1e-4)


check("close_step() after transfer only: balanced True, imbalance 0", guarded(t4b))

# ─── 5. honesty discount ────────────────────────────────────────────

print("\n=== 5. honesty discount (_honesty_adjust) ===")
check(
    "honesty_adjust(10, 0.9) == 1.0",
    guarded(lambda: close(honesty_adjust(10, 0.9), 1.0)),
)
check(
    "honesty_adjust(-10, 0.9) == -19.0",
    guarded(lambda: close(honesty_adjust(-10, 0.9), -19.0)),
)
check(
    "honesty_adjust(-10, 0.0) == -10.0",
    guarded(lambda: close(honesty_adjust(-10, 0.0), -10.0)),
)
check(
    "honesty_adjust(0, 0.5) == 0.0", guarded(lambda: close(honesty_adjust(0, 0.5), 0.0))
)


def t5_loss():
    return all(honesty_adjust(-10, h) <= -10 for h in [0, 0.25, 0.5, 0.75, 1.0])


check(
    "honesty_adjust(-10, h) <= -10 for h in [0, 0.25, 0.5, 0.75, 1.0]", guarded(t5_loss)
)

# ─── 6. AllianceSkim.reset guard ────────────────────────────────────

print("\n=== 6. AllianceSkim.reset() ===")


def t6a():
    L = LedgerEngine(step_log=False)
    L.register_entity("alliance", EntityType.ALLIANCE)
    L.register_entity("compact_alpha", EntityType.COMPACT)
    a = AllianceSkim(L)
    a.record_skim(100.0, {"compact_alpha": 100.0})
    if not a.budget > 0:
        return False
    try:
        a.reset()
    except ValueError:
        return True
    return False


check("reset() raises ValueError when budget > 0", guarded(t6a))


def t6b():
    L = LedgerEngine(step_log=False)
    L.register_entity("alliance", EntityType.ALLIANCE)
    a = AllianceSkim(L)
    if a.budget != 0:
        return False
    a.reset()
    return True


check("reset() succeeds when budget == 0", guarded(t6b))

# ─── 7. Harberger adapter bridge stats (fresh adapter) ──────────────

print('\n=== 7. HarbergerMarketAdapter().summary()["bridge"] (fresh) ===')


def t7a():
    b = HarbergerMarketAdapter().summary()["bridge"]
    return b["sale_failures"] == {"accept": 0, "refuse": 0, "bid": 0}


check(
    "summary()['bridge']['sale_failures'] == {accept:0, refuse:0, bid:0}", guarded(t7a)
)


def t7b():
    b = HarbergerMarketAdapter().summary()["bridge"]
    return b["market_checks"] == 0 and b["market_unbalanced_steps"] == 0


check(
    "summary()['bridge'] market_checks == 0 and market_unbalanced_steps == 0",
    guarded(t7b),
)

# ─── 8. Harberger adapter after advance_step (3 workers) ────────────

print("\n=== 8. HarbergerMarketAdapter.advance_step() with 3 workers ===")
WORKERS = [{"id": f"w{i}", "cash": 100_000.0} for i in range(3)]
WLAND = {w["id"]: 50_000.0 for w in WORKERS}
BAL = {w["id"]: w["cash"] for w in WORKERS}
ALL_IDS = [w["id"] for w in WORKERS]

_adapter_cache = {}


def run_advance():
    if "adapter" not in _adapter_cache:
        ad = HarbergerMarketAdapter(workers=WORKERS, wland=WLAND)
        bal = dict(BAL)
        ad.advance_step(np.random.RandomState(1), ALL_IDS, bal)
        _adapter_cache["adapter"] = ad
    return _adapter_cache["adapter"]


def t8a():
    b = run_advance().summary()["bridge"]
    return b["market_checks"] >= 1


check("after advance_step: summary()['bridge']['market_checks'] >= 1", guarded(t8a))


def t8b():
    b = run_advance().summary()["bridge"]
    return b["market_unbalanced_steps"] == 0


check(
    "after advance_step: summary()['bridge']['market_unbalanced_steps'] == 0",
    guarded(t8b),
)


def t8c():
    ad = run_advance()
    return len(ad.ledger.step_metrics) > 0 and ad.ledger.step >= 1


check(
    "after advance_step: ledger.step advanced and ledger.step_metrics has entries",
    guarded(t8c),
)

# ─── Adversarial choice path (regression: NameError on _honesty_adjust) ──

from adversarial_bridge import setup_controller, choose_agent_strategy


def t9a():
    ctl = setup_controller(honesty_mean=0.7, seed=42)
    if ctl is None:
        return False
    agent = {
        "id": "w1",
        "type": "worker",
        "cash": 50000.0,
        "land_value": 200000.0,
        "property_count": 2,
        "honesty": 0.2,
        "income": 30000.0,
        "risk_profile": 0.05,
    }
    r = choose_agent_strategy(ctl, agent, None, 1, np.random.RandomState(1))
    return isinstance(r, tuple) and len(r) == 3


check("choose_agent_strategy runs with a live controller (no NameError)", guarded(t9a))

# ─── Summary ────────────────────────────────────────────────────────

total = PASS + FAIL
print(f"\nRESULTS: {PASS} passed, {FAIL} failed out of {total}")
sys.exit(0 if FAIL == 0 else 1)

#!/usr/bin/env python3
"""Conservation checks for injury claims: the victim is paid, not the injurer.

Run:  python3 test_injury_claims.py   (exit code 1 if any check fails)
"""
from __future__ import annotations

import random
import sys

from src.agents.business import BusinessAgent
from src.core.ledger import EntityType, LedgerEngine

TOL = 1e-6
FAILURES: list[str] = []


def check(name: str, ok: bool) -> None:
    """Record and print one check."""
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        FAILURES.append(name)


def make(cash: float, policy: dict | None) -> tuple[LedgerEngine, BusinessAgent]:
    """A business that is certain to have an accident, with a victim and insurer."""
    ledger = LedgerEngine(step_log=False)
    ledger.register_entity("system", EntityType.SYSTEM, initial_cash=1e6)
    ledger.register_entity("ins", EntityType.INSURER, initial_cash=1e6)
    ledger.register_entity("victim", EntityType.CITIZEN, initial_cash=0.0)
    biz = BusinessAgent("biz", ledger, initial_cash=cash,
                        initial_capital=100_000.0, liability_exposure=1.0)
    biz.current_revenue = 10_000.0
    biz.insurance_policy = policy
    return ledger, biz


def cash_of(ledger: LedgerEngine) -> dict[str, float]:
    """Cash of every ledger entity."""
    return {k: v.cash for k, v in ledger.balances.items()}


def accident(name: str, cash: float, policy: dict | None) -> None:
    """Run one accident and check where the money and the debt went."""
    print(name)
    random.seed(1)
    ledger, biz = make(cash, policy)
    before = cash_of(ledger)
    result = biz.handle_accident_risk("victim")
    after = cash_of(ledger)
    delta = {k: after[k] - before[k] for k in after}
    cost = result["liability_cost"]  # rounded to cents
    limit = policy["coverage_limit"] if policy else 0.0
    deductible = policy.get("deductible", 0.0) if policy else 0.0
    insurer_due = min(max(cost - deductible, 0.0), limit)
    injurer_due = min(cost - insurer_due, cash)
    owed = cost - insurer_due - injurer_due
    check("accident happened", result["accident"])
    check("victim gains exactly what insurer and injurer pay",
          abs(delta["victim"] + delta["ins"] + delta["biz"]) < TOL)
    check("insurer pays cost above deductible, up to the limit",
          abs(-delta["ins"] - insurer_due) < 0.01)
    check("injurer pays the rest it can afford",
          abs(-delta["biz"] - injurer_due) < 0.01)
    check("system gets nothing", abs(delta["system"]) < TOL)
    check("unpaid rest is owed by injurer",
          abs(ledger.get_balance("biz").outstanding_liability - owed) < 0.01)
    check("unpaid rest is owed to victim",
          abs(ledger.get_balance("victim").outstanding_claims - owed) < 0.01)
    check("money conserved", ledger.check_cash_conservation()[0])


def later_payment() -> None:
    """An unpaid rest is paid from later cash, in part and then in full."""
    print("later cash pays the debt")
    random.seed(1)
    ledger, biz = make(1_000.0, None)
    cost = biz.handle_accident_risk("victim")["liability_cost"]
    ledger.transfer("system", "biz", "revenue", 500.0)
    biz.pay_injury_debts()
    check("part paid", abs(ledger.get_balance("victim").cash - 1_500.0) < TOL)
    ledger.transfer("system", "biz", "revenue", 100_000.0)
    biz.pay_injury_debts()
    check("victim gets the full cost, no more",
          abs(ledger.get_balance("victim").cash - cost) < 0.01)
    check("no debt left", not biz.injury_debts
          and abs(ledger.get_balance("biz").outstanding_liability) < TOL
          and abs(ledger.get_balance("victim").outstanding_claims) < TOL)
    check("money conserved", ledger.check_cash_conservation()[0])


def liquidation() -> None:
    """A liquidated business pays the victim before the rest goes to the system."""
    print("liquidation")
    random.seed(1)
    ledger, biz = make(0.0, None)
    cost = biz.handle_accident_risk("victim")["liability_cost"]
    biz.liquidate()
    check("victim paid from liquidation",
          abs(ledger.get_balance("victim").cash - cost) < 0.01)
    check("money conserved", ledger.check_cash_conservation()[0])


def full_step() -> None:
    """step() injures the named victim and pays old debts without a new accident."""
    print("full step")
    random.seed(1)
    ledger, biz = make(50_000.0, None)
    result = biz.step(victim_id="victim")
    check("step injures the named victim",
          result["accident"].get("victim_id") == "victim"
          and ledger.get_balance("victim").cash > 0)

    ledger, biz = make(0.0, None)
    cost = biz.handle_accident_risk("victim")["liability_cost"]
    biz.liability_exposure = 0.0
    ledger.transfer("system", "biz", "revenue", 100_000.0)
    biz.step()
    check("old debt paid in a step with no accident",
          abs(ledger.get_balance("victim").cash - cost) < 0.01
          and not biz.injury_debts)
    check("money conserved", ledger.check_cash_conservation()[0])


def main() -> int:
    """Run all checks; return the exit code."""
    insured = {"insurer_id": "ins", "premium": 0.0, "coverage_limit": 8_000.0}
    accident("insured", 1_000.0, insured)
    accident("insured with deductible", 1_000.0, {**insured, "deductible": 500.0})
    accident("deductible, injurer short of cash", 100.0, {**insured, "deductible": 500.0})
    accident("cost over the limit", 50_000.0, {**insured, "coverage_limit": 1_000.0})
    accident("uninsured, too little cash", 1_000.0, None)
    accident("uninsured, enough cash", 50_000.0, None)
    later_payment()
    liquidation()
    full_step()
    print(f"\n{len(FAILURES)} check(s) failed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())

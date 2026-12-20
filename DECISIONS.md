# Decision log

## Simulation realism audit, 2026-12-20 (branch audit/sim-realism-20261220)

Base: main at 4340966515d3839b61695e94f49fd3493fe7af8c. Checkpoint: tag checkpoint-pre-audit-20261220 and bundle S:/AI/backups/The-Liability-State-4340966.bundle (verified).

### D1 Work on a branch, not main

Branch audit/sim-realism-20261220. Reverse: do not merge it; delete the branch.

### D2 Scope of the implementation wave

31 findings in the 10 core files under simulation/src/ were in scope (verdict keep or fix, and one of bug, invariant, double_entry or dead_code, or source_checked true). Scratch, comparison and validation scripts (170 findings) are deferred, not dropped. Two core findings with unsourced parameters are excluded. Reverse: widen scope in impl-scope.json (S:/AI/claude-shared/waves/sim-audit-r1-research/).

### D3 Exact-replacement apply, not tools.edit on .py files

tools.edit on .py files rewrote whole files (quote style, wrapping, blank lines). Root cause not pinned down; it is not in slow-tool-guard or the OpenCode formatter config. That output was discarded (backups in S:/Temp/opencode/formatted-impl and formatted-impl-run2). Edits are exact old/new pairs applied with Bun.write.

### D4 Line endings

This PC has core.autocrlf=true: working tree CRLF, index LF. The apply step wrote CRLF over LF text, and config.py ended up with doubled CRs in 3 places. Repaired; all six files now have no doubled or lone CRs.

### D5 Baseline tests run as python files, not pytest

test_invariants.py calls sys.exit() at import (line 79), which breaks pytest collection. Run as python <file>.

### D6 Applied edits (12), each checked against code and callers

- controller.py: docstring eV_adjusted now (1 - honesty). Code at lines 897, 907 and 996 already uses (1.0 - honesty). Docstring-only change.
- config.py: copy.deepcopy of DEFAULT_CONFIG (fixes shared mutable default). A given path that does not exist now raises FileNotFoundError instead of being silently ignored. No callers outside config.py.
- ledger.py: docstring only. check_zero_sum compares the matrix with itself, so it does not test balance.
- courts.py: docstring only. courts.py has no ledger calls, so courts post no LedgerEngine entries.
- harberger.py accept_bid: buyer now pays bid_price minus bond to the seller. Before, the seller received only the bond, so with bond_fraction 0.1 (harberger_bridge.py) 90% of the price was never paid. runner.py uses the default bond_fraction 1.0, so it is unchanged there. Raises ValueError before any transfer if the buyer lacks cash.
- harberger.py refuse_bid: owner's penalty cash is checked before the bond is refunded, so a failed penalty leaves the bid pending. The later check inside the penalty branch is now unreachable; left in place.
- lvt.py TrustEngine: raises if skim plus essential costs exceed gross LVT. runner.py passes essential_costs=0.0, so no runner path is affected.
- lvt.py AllianceSkim.refund_unspent: keeps the budget when there is nothing to refund against, so the tracker still matches ledger cash. Removed the unused local unspent.
- lvt.py run_full_cycle: raises if a citizen has no compact; uses compact_map[cid] instead of .get(cid, ''). Only caller is the lvt.py demo.

### D7 Deferred or rejected

- C114 (insurance band size 3 to 6): the replacement cited a Grubbs URL from memory, not fetched, so it fails the source rule. Reopen with a fetched source.
- C094 (business.py insurer cash and unpaid-remainder records): changes behaviour, and its old strings did not match in the apply step. Reopen with a CRLF-aware spec.
- C091 (guild.py): no-op; old and new text are identical.
- 18 spec items were rejected by the critic or the builder (see verdicts-joined.json).

### D8 Known model gap, not changed here

test_money_creation.py reports a wealth effect of +0.51% against a 1% target ("still too weak") and still exits 0. The money-creation mechanism was not changed in this audit.

### D9 Test results on the final content

test_invariants.py: 420/420 invariants passed, exit 0. test_invariants_phase6.py: 1063/1063 passed, exit 0. test_money_creation.py: exit 0, wealth +0.51%, the same as the baseline.

### D10 Round 2: fixes from the critic (6/10 verdict)

- ledger.py: check_zero_sum compared the flow matrix with itself, so it could never fail, and close_step always reported balanced. close_step now calls check_cash_conservation(): total cash must equal registered initial cash plus set_cash adjustments. A cash change made outside transfer() or set_cash() now shows as an imbalance. check_zero_sum is kept for reporting only, with a docstring that says so.
- ledger.py: new set_cash(entity_id, amount) for authorised direct writes. It moves the cash basis and external_cash_adjustments, which close_step reports.
- Direct cash writes moved to set_cash: harberger_bridge.py (_sync_to_ledger), comparison_phase5.py, comparison_phase6.py (_sync_to_ledger), validation/v4_harberger.py (buyer top-up).
- controller.py and adversarial_bridge.py: the honesty discount is sign-aware. eV * (1 - theta) when eV >= 0, eV * (1 + theta) when eV < 0, so a more honest agent never prefers a losing strategy. Added _honesty_adjust in controller.py; adversarial_bridge.py has the same rule inline.
- lvt.py AllianceSkim: class docstring now states the refund default and the keep-budget case. reset() raises ValueError if budget remains, so cash is not stranded.
- harberger.py accept_bid: docstring lists the new ValueError.
- harberger_bridge.py: rejected sales are counted in sale_failures {accept, refuse, bid} and logged at info, not debug. Counts are kept on the adapter; they are not yet included in run results.

### D11 Open gap: bridge dual accounting (measured, not fixed)

The harberger bridge keeps its own cash dict and copies it into the LedgerEngine every step. The ledger's transfers do not reconcile with that dict. Probe run of test_harberger_bridge.py (instrumented adapters, S:/Temp/opencode/probe_adj.py):

- adapter with 401 transfers: external_cash_adjustments = -15,142,988.85 against basis 507,568,627.52, so 3.0% of total money.
- balanced reads True on that path only because the sync goes through set_cash. The external_cash_adjustments metric is the honest measure.

Status: OPEN. Fixing it needs one cash truth for the bridge (the ledger), which changes simulation behaviour. Not done in this audit. Reopen as its own task.

### D12 Test results after round 2

- test_harberger_bridge.py: 17 passed, 0 failed out of 17 (exit 0).
- test_invariants.py: 420/420 passed, exit 0.
- test_invariants_phase6.py: 1063/1063 passed, exit 0.
- test_money_creation.py: exit 0, wealth +0.51% (unchanged; still below the 1% line, see D8).
- Parse check of the four edited scripts: PARSE_OK. py_compile of the five core files: exit 0.

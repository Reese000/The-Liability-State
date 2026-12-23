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

- controller.py: docstring eV_adjusted now (1 - honesty). Code at `simulation/src/adversarial/controller.py:584` already uses `(1.0 - honesty)` (docstring at `:600`); the earlier lines 897, 907 and 996 were wrong. Docstring-only change. Superseded by D10 (sign-aware rule) and by the round 3 docstring update.
- config.py: copy.deepcopy of DEFAULT_CONFIG (fixes shared mutable default). A given path that does not exist now raises FileNotFoundError instead of being silently ignored. No callers outside config.py.
- ledger.py: docstring only. check_zero_sum compares the matrix with itself, so it does not test balance.
- courts.py: docstring only. courts.py has no ledger calls, so courts post no LedgerEngine entries.
- harberger.py accept_bid: buyer now pays bid_price minus bond to the seller. Before, the seller received only the bond, so with bond_fraction 0.1 (harberger_bridge.py) 90% of the price was never paid. runner.py uses the default bond_fraction 1.0, so it is unchanged there. Raises ValueError before any transfer if the buyer lacks cash.
- harberger.py refuse_bid: owner's penalty cash is checked before the bond is refunded, so a failed penalty leaves the bid pending. The later check inside the penalty branch is now redundant with the pre-check; left in place, behaviour unchanged (D13 note on the critic's item 7).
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
- controller.py and adversarial_bridge.py: the honesty discount is sign-aware. eV * (1 - theta) when eV >= 0, eV * (1 + theta) when eV < 0, so a more honest agent never prefers a losing strategy. Added _honesty_adjust in controller.py. adversarial_bridge.py calls _honesty_adjust (round 3; the inline copy and its getattr default were removed).
- lvt.py AllianceSkim: class docstring now states the refund default and the keep-budget case. reset() raises ValueError if budget remains, so cash is not stranded.
- harberger.py accept_bid: docstring lists the new ValueError.
- harberger_bridge.py: rejected sales are counted in sale_failures {accept, refuse, bid} and logged at info, not debug. Round 3: the counts are reported in HarbergerMarketAdapter.summary()['bridge'] and in run results under 'harberger'.

### D11 Open gap: bridge dual accounting (measured, not fixed)

The harberger bridge keeps its own cash dict and copies it into the LedgerEngine every step. The ledger's transfers do not reconcile with that dict. Probe run of test_harberger_bridge.py (instrumented adapters, S:/Temp/opencode/probe_adj.py):

- adapter with 401 transfers: external_cash_adjustments = -15,142,988.85 against that adapter's basis 492,249,861.75, so 3.1% of its basis. (The 507,568,627.52 basis belongs to the zero-external adapters, not this one.)
- balanced reads True on that path only because the sync goes through set_cash. The external_cash_adjustments metric is the honest measure.

Round 3 (partial fix, D11 status PARTIAL):

- The bridge now checks market conservation itself: total cash is read before and after advance_step and collect_lvt, and the check uses transfer() only, not set_cash. Counters: market_checks, market_unbalanced_steps, market_max_imbalance. These are reported in summary()['bridge'] and in the run result under 'harberger'.
- Boundary flows that enter or leave the dict through set_cash (Phase 8 wages, loans, bank money creation) are counted as external_flow_in and external_flow_out and reported by name.
- Each step is opened and closed with ledger.begin_step() and close_step().
- Still open: the bridge keeps its own cash dict and mirrors it with set_cash each step. The mirror still moves the cash basis, so check_cash_conservation() cannot see drift that goes through it. The structural fix (the ledger as the only cash truth for the bridge) changes simulation behaviour and is its own task.
- Probe on the Phase 8 Pure Georgist run with Harberger on (seed 42, 480 steps): external_flow_in 126,878,201.24 and external_flow_out 126,878,201.24, net 0; market_checks 960; market_unbalanced_steps 0; sale_failures accept 9, refuse 0, bid 0. This is one saved run (probe_r3.out). The "net 0" value is the bridge counter, not an independent check; the rerun is in D15. The -15.1M reading is the 401-transfer adapter run above. Its candidate cause is in D14 (forced_reinvestment, a cash-to-capital conversion). That cause is not established, and the flow is not shown to be a boundary flow (the 401-transfer adapter was not classified by flow type).

### D12 Test results after round 2

- test_harberger_bridge.py: 17 passed, 0 failed out of 17 (exit 0).
- test_invariants.py: 420/420 passed, exit 0.
- test_invariants_phase6.py: 1063/1063 passed, exit 0.
- test_money_creation.py: exit 0, wealth +0.51% (unchanged; still below the 1% line, see D8).
- Parse check of the four edited scripts: PARSE_OK. py_compile of the five core files: exit 0.

Round 3 (final tree, run after the round 3 edits):

- Historical round-3 counts (at that time, not re-run at HEAD; current counts are at :180): test_harberger_bridge.py 17 of 17 (exit 0); test_cash_conservation.py 19 of 19 (exit 0, file not yet in ddff59e). Current run: test_harberger_bridge.py 17 of 17 at `S:/Temp/opencode/r14-bridge.out`; test_cash_conservation.py 20 of 20 (see :180).
- test_invariants.py: 420/420 passed (exit 0).
- test_invariants_phase6.py: 1063/1063 passed (exit 0).
- test_money_creation.py: exit 0, wealth +0.51% (still below the 1% line, see D8).

### D13 Round 3: critic blockers (6/10 verdict at ddff59e)

- Blocker 1 (drift laundered through set_cash): partly fixed. The market's own conservation is checked without set_cash, and boundary flows are named. See D11.
- Blocker 2 (bridge never closes a step): fixed. advance_step and collect_lvt call begin_step, the market check, and close_step.
- Blocker 3 (false comment about sale_failures being visible): fixed. The counts are in summary()['bridge'] and in the Phase 8 result under 'harberger'.
- Blocker 4 (no tests for the new paths): fixed. test_cash_conservation.py (20 checks) covers transfer conservation, direct-write drift, set_cash, close_step, _honesty_adjust, AllianceSkim.reset(), and the bridge summary and advance_step counters.
- Item 5 (duplicate honesty rule in adversarial_bridge.py): fixed. It calls _honesty_adjust.
- Item 6 (stale controller docstring): fixed.
- Item 7 (INFO-level sale-failure logs): the log level is info, so the lines show under the default setup of the bridge. Visibility is now also in the counts, so the log is not the only record.
- Item 7 (redundant penalty check in refuse_bid): left in place; behaviour unchanged. The D6 wording was updated.

### D14 Attribution of the -15.1M external adjustment (candidate cause, not established)

The earlier draft said boundary flows explained the -15.1M. That was wrong. The candidate cause is `forced_reinvestment`; this is not established (see the run-2 caveat below).

Probe: each entry of `missing_mechanisms.MECHANISM_ORDER` wrapped to record its change to the cash dict total (S:/Temp/opencode/probe_mech2.py, probe_mech2.out). 401-transfer adapter, 480 steps:

- forced_reinvestment: -16,345,679.30 (480 calls).
- super_wealthy: +1,155,784.01 (480 calls).
- Sum over apply_missing_mechanisms: -15,189,895.29 (arithmetic from the two lines above; no saved output prints this sum).
- Observed external_cash_adjustments: -15,142,988.85. The residual +46,906.44 comes from outside apply_missing_mechanisms and is NOT attributed yet. Run 2 (the 36,322-transfer adapter, external 0.0) also shows forced_reinvestment -15,865,596.04, so forced_reinvestment alone does not establish the external total on the 401-transfer adapter; that effect is not isolated. The probe labels adapters by number: "run 3" is taken to be the 401-transfer adapter, because it is the only one with external_cash_adjustments of -15.14M (run 2 belongs to the 36,322-transfer adapter, external 0.0). This mapping is inferred, not labelled in the probe. The numbers are from probe_mech2.out; the rerun is in D15.

Mechanism: `missing_mechanisms.py` 1426-1428. Capital gains `reinvestment * (1 + reinvestment_boost)`, and the cash dict loses `reinvestment`. So cash moves into business capital, which neither the dict nor the ledger holds as cash. `reinvestment_boost` is 0.05 (the default at missing_mechanisms.py:120; no Phase 8 config sets it), so about 5% of the reinvested amount (about 0.8M over the run) becomes capital from nothing.

Status:

- forced_reinvestment defaults to False (MISSING_MECH_DEFAULTS). The probe config turned it on.
- Behaviour unchanged. The bridge still reports the conversion as external_cash_adjustments. That label is wrong for a cash-to-capital conversion. OPEN: relabel or route through the ledger (its own task, changes the bridge).
- OPEN at that time (superseded by D22), changes reported numbers: `comparison_phase8.py` 899 and 974 at 81ad838 report wealth as sum(bal.values()) (at HEAD wealth is `:1009`, and these lines differ), which leaves out business capital. With forced_reinvestment on, reported wealth falls by about 16.3M while productive capital rises. Decide whether wealth should include capital before changing it.

### D15 Round 4: NameError fix, relative src path, probe reruns

- NameError (critic blocker, 5/10 verdict at 67e8622): reproduced on HEAD. A copy of HEAD's adversarial_bridge.py loaded with check_nameerr.py and run through choose_agent_strategy raised "NameError name '_honesty_adjust' is not defined" (S:/Temp/opencode/nameerr/check_head.txt).
- Fix: module-level `_honesty_adjust = None` and `global _controller, _initialized, _honesty_adjust` in `_lazy_init`. The file was restored from HEAD and the fix reapplied, so the diff is 5 lines (+3, -2). Result on the fixed file: "FIXED OK ('harberger_gaming', 5426.24, 0.103)" (`S:/Temp/opencode/nameerr/check_fixed.txt`). test_cash_conservation.py: 20 passed, 0 failed out of 20, including t9a (choose_agent_strategy with a live controller).
- Path: the hardcoded `/mnt/c/Users/.../simulation/src` in adversarial_bridge.py was replaced by a path relative to `__file__`. Reversible: revert that one line.
- Earlier whole-file diff: not reproduced after restoring from HEAD. The committed diff is the 5-line change above.
- Probe exit status: probe_mech2.out ends with the literal "MECH2_EXIT=%ERRORLEVEL%" (PowerShell did not expand it); probe_mech2_rerun.out ends at "MECH2_END" with no exit line. The exit status is only what the shell job reported (exit 0 for both reruns).
- Probe reruns: probe_mech2.py and probe_r3.py were rerun into probe_mech2_rerun.out and probe_r3_rerun.out. Both are identical to the saved outputs (same numbers, same run labels). The runs are deterministic, so the D14 numbers reproduce from the probe. This does not confirm the "run 3 = 401-transfer adapter" mapping, which is still inferred. The "net 0" in/out counter is also deterministic; its meaning is not independently checked.

### D16 Round 4 critic verdict: 6/10, AC-11 OPEN

- Critic (read-only, on 81ad838) verdict: AC-8 PASS (NameError fix and path fix verified by reading; execution of the critic's own check not run). AC-11 blockers 1 to 4 were factual errors in DECISIONS.md. Corrected in this commit: D11 basis and percentage (3.1% of 492,249,861.75), D14 relabelled as a candidate cause, the "earlier wrapper" reference removed, the run-2 caveat added, and the exit-status note added.
- Blockers 5 to 7 are not fixed here. They are model work or open questions, recorded with reasons: D11 structural drift through set_cash (its own task, D11); the wealth metric that leaves out business capital (open question, D14); and the +0.51% vs 1% money-creation gap (D8, mechanism not changed). AC-11 stays OPEN until these are resolved or the bar is re-set by Reese.
- Out of scope for this audit and not changed: hardcoded /mnt/c paths in scripts/validate_new_docs.py:15, scripts/verify_systemic_integrity.py:99, simulation/scripts/audit_consistency.py:10 and simulation/validate_new_models.py:14.

### D16 addendum: state after the 6/10 and 7/10 critic rounds

- Critic blockers 1 to 4 (DECISIONS text errors): corrected in c72ada7. Critic re-check: PASS on all four.
- Critic blocker 5, D11 structural drift: OPEN. (Superseded: PARTIAL after D21, 23f998f.) The bridge still mirrors its cash dict through set_cash, so check_cash_conservation() cannot see that drift. Fixing it changes behaviour, so it is its own task.
- Critic blocker 6, wealth excludes business capital (comparison_phase8.py:899, :974 at 81ad838, the time of the 6/10 verdict; these lines differ at HEAD): OPEN at that time (superseded: decided in D22, headline unchanged). Decision for now: the headline `wealth` key is not changed in this audit, because changing it changes every reported Phase 8 number. A capital-inclusive figure would be a new key, added beside the old one. Not implemented.
- Critic blocker 7, money creation +0.51% against the 1% target (D8): OPEN at that time (superseded: a declared known shortfall, D23). The mechanism was not changed.
- Unverified claims found and fixed in this round: D11 said the -15.1M cause was established; it is now labelled a candidate cause (D14). The reinvestment_boost value is qualified as the code default.
- Verified, not changed: seed 42 in the D11 probe (probe_r3.py:9-10 calls gen_population(42) and run_phase8(..., 42, cfg)).
- AC-11 (critic verdict at 9/10 or higher): OPEN at that time (historical, at eacf188). The last critic verdict then was 7/10, and blockers 5 to 7 kept it below 9/10. Current state: D22 AC-11 line.

### D17 Final critic verdict on eacf188: 7/10, AC-11 OPEN

- Critic final check (eacf188): AC-8 PASS by reading (not executed). Blockers 1 to 4 PASS. Blockers 5 to 7 were stated as OPEN at that time (historical; current statuses are in D22).
- Critic wording fixes applied after that check: D13 "19 checks" corrected to 20; D11 "not a boundary flow" qualified as not shown.
- Remaining blockers (keep the verdict at 7/10): D11 structural drift (blocker 5); wealth excludes business capital (blocker 6, headline left unchanged; a reversible decision made by the agent, to confirm with Reese); money creation +0.51% vs 1% (blocker 7, mechanism unchanged).

### D18 Blocker 6: wealth headline and net worth (decided in D22: headline unchanged, reversible)

- Options: (a) change the headline `wealth` to household net worth; (b) add a second capital-inclusive key; (c) keep `wealth` and point to the key that already exists.
- Found: `net_worth` already exists in the Phase 8 result (`comparison_phase8.py:1021`, `sum(nw_vals)`, built from `nw_map` at :975-984: cash + land + business capital, children included). A first draft added `private_net_worth`, which duplicated it. Reverted.
- Chosen: (c). `wealth` (`:1009`) is unchanged, because it changes every reported Phase 8 number. A comment now says it is total cash in all accounts and points to `net_worth`.
- Probe: seed 42, Pure_Georgist, use_harberger True (`probe_nw_capital.out`, a HEAD run, `as_is_base`): `wealth` 507,568,627.52; the sum of `nw_map` (`net_worth`) 138,560,559.21; cash outside `nw_map` 389,360,421.14 (this last figure is from the draft-era `probe_nw2.out`, which read keys HEAD no longer returns, and is not reproduced at HEAD). So the two cover different scopes: `wealth` is not a superset of `net_worth`.
- Reversal: delete the comment lines at `:1007-1008`.
- Status: decided in D22 (headline `wealth` kept, reversible). Reese may still reverse it.

### D19 Blocker 7: money creation +0.52% vs 1% (cause found; target and metric not changed)

- Probe `probe_nw_capital.out` (a HEAD run, seed 42, Pure_Georgist; `as_is_base` to `as_is_creation`): `wealth` 507,568,627.52 to 510,220,965.26, +0.5226%. The earlier `probe_mc.out` read draft-era keys and is not cited. The test reports +0.51% in its own run; the two figures are unreconciled (D22).
- Cause (inferred from code, arithmetic matches): injection of about $2.6M, set against a $507M denominator, most of which is the fixed $500M `sys` float (`comparison_phase8.py:344`). The injected money goes to `bank` (`:843`, inside the money-creation block at `:837-843`; `:808-814` is the CPF and interest loop, a wrong cite fixed in D22).
- The 1% threshold (`test_money_creation.py:50`) has no cited source in the repo (`DECISIONS.md` D8 restates it without a source).
- Private view, same probe: `net_worth` +4.6% (138.56M to 144.98M). This is not a clean measure of the injection. The digest reports that loans add to `capital` with no debit (`comparison_phase8.py:829` and `:854`). Not verified at the time. Verified by D23: the `:854` increment accounts for the gap (4.632% against 1.889%).
- Not changed: the 1% target and the metric. Changing either to pass the test would be metric gaming. The mechanism is unchanged.
- Status: OPEN. Needs a decision: (i) a sourced target for the metric the test uses, or (ii) a clean private measure (fix the capital double count at `comparison_phase8.py:829` and `:854` first, a model change). Superseded by D23: the `:854` effect is measured (2.7 points on `net_worth`); `:829` is not reached in this config. The test still exits 0 and reports "still too weak".
- Doc drift found: `simulation/MECHANISMS.md:500-501` says 70% to bank reserves, 30% to 'sys'. The code sends all of it to `bank`. Not fixed here (docs).

### D20 Blocker 5 (D11 structural drift): leading option retracted

- The option in D11 ("a non-basis-moving sync so drift shows as imbalance") is retracted. Reading `harberger_bridge.py:166-187` and `simulation/src/core/ledger.py:235-258`: the reconcile is `total = sum(bs.cash)` and `imbalance = abs(total - self._cash_basis)` (`ledger.py:255-256`). `set_cash` (`ledger.py:243-246`) moves `_cash_basis` by the same delta it writes to the balance, and the bridge sync writes only through `set_cash` (`harberger_bridge.py:182`). So the imbalance is zero by construction, whatever the dict does. (An earlier version of this entry quoted a formula with `external_in - external_out`; that term is not in these lines. The external flows are tracked separately, at `harberger_bridge.py:178,180`.) The check would pass and prove nothing.
- Real fix: Phase 8 must declare its own flows through a ledger API (`xf`, `comparison_phase8.py:387-394`, and the direct `bal` writes; the bridge header said 70+ `xf()` calls (`simulation/harberger_bridge.py:11`); that count was wrong and is corrected to 30 (the `xf(` calls in `comparison_phase8.py`, excluding `def xf`). Unresolved: a grep of `comparison_phase8.py` finds 30 `xf(` calls and 3 `bal[...] +=/-=` lines (`comparison_phase8.py:384`, `:393`, `:394`) and one plain assignment (`:346`), not classified in this audit). Then the residual compares declared flows with the cash change.
- Would change: `close_step` `balanced` flips to False on any step with wages or loans (`simulation/src/core/ledger.py:339` calls the check; `balanced` is set at `:343`; `:337` is a docstring line); `check_cash_conservation()` returns False on Phase 8 runs. The D14 reinvestment (`missing_mechanisms.py:1426-1428`: `bal[bid] = cash - reinvestment` with capital raised by `reinvestment * (1 + boost)` (`:1426-1427`), so capital rises by more than cash falls) is a candidate cause, not money creation. It would still look like an external outflow unless it is declared.
- Tests: `test_cash_conservation.py` (20) and `test_harberger_bridge.py` (17, its own output `S:/Temp/opencode/r14-bridge.out`; 18 `check(` lines in the file; the 16th, at `:108`, is in the `except` handler (`:102-108`), which runs only if Phase 8 integration raises, so a clean run executes 17 of the 18) unaffected by reading. The probes that call `check_cash_conservation()` (`probe_adj.py:20`, `probe_mech.py:53`, `probe_mech2.py:51`, `probe_trace.py:52`, `probe_split.py:56`, `probe_tot.py:39`, `probe_nl.py:41`, `probe_attr.py:44`) would change from True to False wherever Phase 8 moves money. Not executed.
- Status: option (a) (the refactor) is OPEN and not started. Blocker 5 overall is PARTIAL (D21), which is the state option (b) reaches. This is a behaviour-changing refactor across the Phase 8 call sites (count unresolved, see above), and needs its own task and a probe where a dict balance changes outside the bridge path and the residual goes non-zero.

### D21 Blocker 5 (D11 drift): declared-flow check inside Phase 8

- Options: (a) route Phase 8 through the ledger (D20; changes `balanced`; call-site count unresolved, see D20); (b) a declared-flow check inside `comparison_phase8.py` that does not change any balance.
- Chosen: (b). `xf` (`:387-394`) already moves money zero-sum. The only external credits were three direct `bal['bank'] +=` lines (creative loan 2%, `new_money`, loan 2%). They now go through `credit_ext()`, which adds the same amount to `bal` and records it. Before each step, `_flow_check()` compares the change in total `bal` with the declared external credit since the last check. The residual is `(tot - _prev_tot) - (ext_credit - _prev_ext)` (`comparison_phase8.py:398-399`): the change in the total of `bal`, minus the declared credit. Any change in the total that no declaration covers shows up as a residual, so the check can fail.
- Evidence (`S:/Temp/opencode`):
  - `probe_flow_harb.out`: bridge on, no creation: residual max -0.0, 0 violations, wealth 507568627.52 (unchanged).
  - `probe_flow_noharb.out`: bridge off: residual -0.0, 0 violations.
  - `probe_flow_on.out`: money creation 1000/capita: residual -0.0, 0 violations, declared credit 2652337.74, which equals the wealth change 510220965.26 minus 507568627.52.
  - `probe_flow_drift.out`: one injected unlogged `bal['sys'] += 1000` per step: residual 1000.0, 480 violations (480 steps). The check sees drift.
- Behaviour: no balance changes. `credit_ext` writes the same amount that `bal[...] +=` wrote.
- New committed test: `simulation/test_flow_conservation.py` (baseline, creation, injected drift).
- Scope: this covers the Phase 8 path. The ledger (`ledger.py`) and the bridge's own sync are not changed. Phase 8 is not routed through the ledger; that remains the D20 option (a), a separate task.
- Reverse: revert the `comparison_phase8.py` commit and delete `test_flow_conservation.py`.
- Status: D11 PARTIAL. Test PASS on fda7264: `test_flow_conservation.py` printed "PASS flow conservation: baseline 0, creation run 0 with declared credit, injected drift detected" (`S:/Temp/opencode/r12-flow.out`). It detects a change in total `bal` that was not declared, above $1 in a step. It does not detect a zero-sum write that bypasses `xf`, or drift in the bridge sync.

### D21 update (critic 7/10 re-score, 23f998f)

- Critic findings addressed:
  - The flow baseline now starts before the Harberger init (`comparison_phase8.py`, `_prev_tot` next to `bal[HARBERGER_ESCROW]`), so changes during setup are checked at step 1. Baseline run: 0 violations, so the init changes no balance.
  - The test now asserts that the declared external credit equals the change in `wealth` between the creation and no-creation runs (`test_flow_conservation.py`). Result: 2652337.74 declared, 2652337.74 change.
  - Stale citations in D18 and D19 corrected to the current lines.
- Limits (stated, not fixed): the check compares totals of `bal`. A zero-sum write that bypasses `xf` (for example `bal['sys'] -= x; bal['trust'] += x`) is not detected. The bridge sync (`harberger_bridge.py:166-187`) and the ledger are unchanged. Neither is covered by this check.
- Status: D11 PARTIAL. Total-cash drift in Phase 8 is detected. Zero-sum drift and bridge-sync drift are not.

### D22: decisions on blockers 6 and 7 (Auto decide, 2026-12-20)

- Blocker 6 (headline): kept `wealth` (`comparison_phase8.py:1009`) as the headline key, unchanged. `net_worth` (`:1021`) is the capital- and land-inclusive figure. Options: (a) keep `wealth` (chosen; changes no reported number); (b) make `net_worth` the headline (changes every reported Phase 8 wealth figure; switching to pass the blocker 7 test would be metric gaming, D23). Option (b) also carries the capital increment at `comparison_phase8.py:854`, because `net_worth` includes business capital; D23 measured that effect (`net_worth` +4.6% under injection, against +0.5% for `wealth`). Reverse: to make `net_worth` the headline, change the key names at `comparison_phase8.py:1009` (`wealth`) and `:1021` (`net_worth`). Renaming breaks every reader of `'wealth'` (`test_money_creation.py:30`, `:39`, `:44`, and other files found by grep), so the reversal must also update those readers, or keep `'wealth'` as an alias of the new key. This reversal applies if (b) is adopted later; it is not done.
- Blocker 7 (money creation 1%): kept the 1% threshold (`test_money_creation.py:50`) and the `wealth` metric unchanged. The 1% has no source in the repo, so no fact supports it, and this audit does not invent one. The test still exits 0 and prints the gap. Options: (a) keep the metric and report the +0.51% as a known shortfall (chosen); (b) change the metric or threshold (rejected: that is metric gaming); (c) fix the capital double count first. Candidate defect, not verified by a probe: `comparison_phase8.py:829` (`b_entity['capital'] += loan * 0.5`) and `:854` (`b['capital'] += loan * 0.6`) raise capital with no debit. This is out of scope for this audit; it is recorded here for the next model change.
- Citation fixes from the round-2 critic (6/10): D19 `:808-814` to `:843`; D20 and D21 `xf` `:369-376` to `:387-394`; D21 status now quotes its test output.
- Added limit (D21): the declared-flow check has a $1.00 per-step tolerance. Drift under $1 per step passes unseen.
- Blocker 7 reverse: a sourced target replaces the 1% at `test_money_creation.py:50`. Changing the metric (option b) is a separate, stated decision.
- Unreconciled: the probe gives +0.5226% (D19), and the test prints +0.51% (D8). This audit did not reconcile the two. It is not rounding: the test's ON wealth is 510,176,021 (`S:/Temp/opencode/suite-test_money_creation.py.out`) against 510,220,965 in the HEAD probe, a $44,944 gap (510,220,965.26 minus 510,176,021, rounded down). The setups differ: `test_money_creation.py:26` uses `dict(US_BASELINE, ...)`, and `probe_nw_capital.py` uses `PHASE8_CONFIGS['Pure_Georgist']`. The gap is unreconciled.
- AC-11 effect: blocker 6 is decided (D22, reversible), blocker 7 is OPEN against the 1% target and declared as a known shortfall (D23; no sourced target), and blocker 5 stays PARTIAL. AC-11 is not met: the last critic verdict is below 9/10, and blocker 7 is OPEN against the 1% target. Reverse: none needed; these are records of what the code does now.

## D23: Blocker 7 decision (auto decide, 2026-12-20)

Probe: `S:/Temp/opencode/probe_nw_capital.py`, output `S:/Temp/opencode/probe_nw_capital.out`. It runs Phase 8 (Pure_Georgist, seed 42) on the repo and on a temp copy. Two probes:
- `S:/Temp/opencode/probe_nw_854only.py` (output `probe_nw_854only.out`): the capital increment at `comparison_phase8.py:854` removed.
- `S:/Temp/opencode/probe_nw_capital.py` (output `probe_nw_capital.out`): the increments at `:829` and `:854` both removed. Its result equals the `:854`-only probe, so `:829` has no effect in this config. The line at `:829` sits under `if bnk > 0 or reserve_req > 0:` (`:812`). Pure_Georgist sets neither `reserve_requirement` nor `banking_multiplier` (`:1078`, `:1083` default to 0.0; the Pure_Georgist block at `:1137-1139` does not set them), so `:829` is not reached here. It was not measured in a config where it runs.
The repo is not changed.

- `net_worth` under money creation: as-is +4.632% (138,560,559 to 144,979,227); without the `:854` increment +1.889% (138,560,559 to 141,177,455), the same with `:829` also removed.
- `wealth` (headline) under money creation: as-is +0.5226%; without the increments the two creation runs differ by $0.18 on about $510M. The increments do not move `wealth`.
- Conclusion: the increment at `:854` credits business capital with no debit. In this config it inflates `net_worth` by about 2.7 points under injection (4.632% minus 1.889%). This is a real defect. It cannot explain the 1% gap on `wealth`. The `:829` increment is the same kind of unbacked credit, but in this config it is never reached, so its size is not measured.

Options for blocker 7:
(a) a sourced target for `wealth`: none in the repo, and none found in this audit.
(b) switch the headline to `net_worth` to reach 1%: this is gaming the metric, and it is rejected.
(c) fix the capital increments: a model change. It needs a choice of what backs business capital, and it changes every reported `net_worth` number. It is not one of the 31 in-scope findings.
(d) keep the 1% target and `wealth`, report the shortfall, and record (c) as a separate defect.

Chosen: (d). The 1% target has no source, so no target can be closed honestly here, and (b) would be gaming. (c) is recorded as a separate task, not done in this audit, because it needs a modelling decision outside the audit scope.

Status: blocker 7 is a known shortfall (+0.51% or +0.52% against an unsourced 1%). It is OPEN against the target and is not gamed. AC-11 is not met: the last critic verdict is below 9/10, and blocker 7 is OPEN against the 1% target.

Reversal: (c) delete the increment at `comparison_phase8.py:854` (and `:829` where it runs), then rerun `test_money_creation.py`, `test_invariants.py` and `test_invariants_phase6.py`. For a sourced target, replace the 1% at `test_money_creation.py:50`.

## D24: Stop the AC-11 critic loop; AC-11 stays OPEN (decided 2026-12-20, after a Goodhart review)

Context: rounds 8 to 10 raised and lowered the critic score by fixing cite and count nits. The score had become the target. It stands in for "the log is accurate", and it does not measure whether the simulation is realistic. Round 11 was cancelled before it ran.

Options:
- (a) keep running critic rounds until 9/10: rejected. It optimises the proxy.
- (b) record AC-11 OPEN with the real reasons, and stop the loop: chosen.
- (c) change the 1% threshold or the `wealth` metric to pass: rejected (gaming, see D22, D23).
- (d) fix the capital double count at `comparison_phase8.py:829` and `:854`: a model change that alters reported numbers. Not started here; needs Reese's decision (see D23 (c)).

Status: AC-11 is OPEN. Its real blockers are (1) blocker 5, PARTIAL: Phase 8 is not routed through the ledger (D21); (2) blocker 7, the 1% target has no source (D23); (3) the capital double count (D23 (c)), a model defect that changes results. None of these is fixed by cite edits.

Reverse: rerun the critic on the then-current HEAD and read its verdict; or do (d) on a separate branch with a before/after run.

## D25: Loan-to-capital double count fixed (decided 2026-12-20, branch fix/capital-double-count-20261220)

Context: D23 found that business capital is raised at `comparison_phase8.py` (the loan block, now `:850` and `:875`) with no debit. The loan cash stays in the business and the capital is credited again, so the loan counts twice in `net_worth`.

Options:
- (a) keep the legacy code: rejected. The double count inflates `net_worth` under money injection (D23).
- (b) keep the capital credit, and pay the same amount out of the business's cash to `sys` as capex through `xf` (zero-sum). Capital is credited by the amount that actually moved. Chosen.
- (c) remove the capital credit entirely: rejected for now. A probe that removed it (D23, `probe_nw_854only.out`) changes the business's cash path and gives a different counterfactual from (b).

Choice: (b), in `_loan_to_capital()` (`comparison_phase8.py`, added near `:407`), behind the module flag `LOAN_CAPITAL_LEGACY = False` (`:151`). Set the flag to `True` to restore the old behaviour exactly.

Measured (`S:/Temp/opencode/d25_probe.py`; JSON in `S:/Temp/opencode/d25_after.json`, `d25_legacy.json`, `d25_head2.json`):
- Flag `True` reproduces HEAD exactly in all four runs (pure and US configs, money 0 and 1000).
- Money 1000, Pure_Georgist: `wealth` 510,220,965.26 unchanged; `net_worth` 144,979,227.32 to 143,409,095.04 (-1,570,132.28). Money-injection effect on `net_worth` falls from +4.63% to +3.50%.
- Money 1000, US: `wealth` 510,176,020.52 unchanged; `net_worth` 208,722,550.82 to 208,500,760.81 (-221,790.01).
- Money 0 (both configs): no change.
- Declared-flow check: 0 violations in every run.
- Tests on the fixed tree: `test_invariants.py` 420/420; `test_invariants_phase6.py` 1063/1063; `test_flow_conservation.py` PASS; `test_money_creation.py` still prints +0.51% (fails the unsourced 1% target, as D23 records).

Correction to the plan made before the run: the plan said `wealth` would fall by the converted amount. It does not. The cash moves to `sys`, which is inside `wealth` (it sums all accounts), so the headline is unchanged. Only `net_worth` falls.

Economic caveat: the converted cash is paid to `sys` as capex. In the real economy it would pay a supplier, and the supplier's account would stay in the private sector. This model does not do that, so the converted cash leaves `net_worth`. The choice of counterparty is a modelling decision and is not settled here.

Open check: the money-injection effect on `net_worth` is still +3.50% against +0.51% on `wealth`. The removal probe gave +1.89%, so the fix and the removal do not agree on the same counterfactual (see the Measured note above). The residual is not traced in this audit.

Reverse: set `LOAN_CAPITAL_LEGACY = True`, or revert the commit on `fix/capital-double-count-20261220`.

## D26: net_worth nets out business loan principal (decided 2026-12-20, branch fix/net-worth-loan-liability-20261220)

Context: after D25, the traced copy (`S:/Temp/opencode/d25trace`) showed the remaining `net_worth` overstatement is loan principal. The loans at `comparison_phase8.py` (`loan` at :849, `creative_loan` at :874) credit business cash, and no liability is recorded. The D25 conversion moves only part of the principal to capital (50% and 60%), and the rest stays in business cash. Either way `net_worth` gains the full principal. No repayment is modelled (grep for repay finds nothing), so the principal stays outstanding.

Measured with the trace: for pure money 1000, the 2,196,198.08 gap between the `net_worth` and `wealth` changes has an exact identity, Δcapital − Δsys − Δbank. Creative principal (2,616,887.14) is the largest single term.

Options:
- (a) Keep it and declare it as a known gross-asset effect. Rejected: `net_worth` is meant to be household and business assets minus debts, and this leaves the debt out.
- (b) Net the cumulative loan principal from each business in `net_worth`. Chosen. Per-business ledger `biz_debt`, behind `NET_WORTH_NETS_LOANS = True`.
- (c) Net the principal in `wealth`. Rejected: `wealth` is the headline (D22), and changing it would move the money-creation test (D23) in a way that is not a real correction.

Also checked and not changed: the retained-profit credit to capital at :622 (`b['capital'] += inv`). The profit is output-backed capital formation. No cash is credited for it, so it is not a double count like D25. Its cash side is the `ret` payment, which is separate. It is noted as capital that has no cash counterpart by design.

Measured (`S:/Temp/opencode/d26/after.json`, seed 42; `loan_principal_outstanding` is the new output key):
- Pure, money 0: 138,560,559.21, unchanged.
- Pure, money 1000: 143,409,095.04 (D25) → 140,792,207.89. Change −2,616,887.15; principal 2,616,887.14 (the 1-cent difference is rounding).
- US, money 0: 205,574,030.09, unchanged.
- US, money 1000: 208,500,760.81 (D25) → 208,131,110.80. Change −369,650.01; principal 369,650.01.
- `wealth` is unchanged in all four runs. Flow violations: 0 in every run.

What is left between `net_worth` and `wealth`: they are different measures (`net_worth` = household and business cash, land and capital, net of debt; `wealth` = all accounts including sys and bank). The identity, Δnet_worth − Δwealth = Δcapital − Δdebt − Δsys − Δbank, is exact. Pure money 1000 now gives −420,689: the capital that retained profit creates (no cash, see above) and the bank and sys movements. This is not an unexplained double count.

Known effects: `net_worth_gini` and `net_worth_mean` move with this change (debt now reduces business net worth). Not separately measured.

Economic caveat: no repayment means principal never runs off, so debt stays forever. That is a modelling gap, not a sourced rate. Repayment is a separate task.

Reverse: set `NET_WORTH_NETS_LOANS = False` (`comparison_phase8.py`), or revert the commit on `fix/net-worth-loan-liability-20261220`.

## D27: route Phase 8 through the ledger stays OPEN (decided 2026-12-20, no code change)

Context: blocker 5 (D20, D21). `comparison_phase8.py` has no LedgerEngine calls (grep confirms). Routing Phase 8 through the ledger is option (a) in D20.

Options:
- (a) Route all Phase 8 flows through `LedgerEngine`. Not done here. The ledger has no liability account or loan-principal type, and Phase 8 has 31 `xf(...)` call sites. Routing them all is a rewrite that changes numbers in every run, not a fix to one defect.
- (b) Keep Phase 8 on its own dict, with the declared-flow check from D21 (`flow_violations`, `declared_external_credit`) as the drift guard. Chosen for this branch.

Why: D26 adds a liability ledger in `run_phase8` (`biz_debt`), which is the first liability Phase 8 tracks. Routing the rest should wait until the account model is decided.

Status: blocker 5 stays PARTIAL. Reverse: none needed (no change). Next: a separate task, scoped as its own branch.

## D28: ruling on blocker 7 (1% target) and AC-11 status (decided 2026-12-20, auto decide)

Context: D23 chose to keep the unsourced 1% target and the `wealth` headline, and to report the shortfall. Its reversal list also said the capital increment at `comparison_phase8.py:854` was a separate defect to fix. D25 has since fixed that increment (loan-to-capital conversion), and D26 has netted the loan principal out of `net_worth`. So D23's status line is stale on that point.

Ruling:
- Blocker 7 stays OPEN. The 1% target at `simulation/test_money_creation.py:50` is kept as it is. The headline stays `wealth`. No threshold is changed to pass, and the headline is not switched to `net_worth` (D22, D23 (b)).
- Current measured effect after D25 and D26: `wealth` +0.51% (test) and +0.5226% (probe). Both are below the unsourced 1%. This is a known shortfall.
- Reporting defect, recorded and not changed here: `test_money_creation.py` prints `❌ WEALTH EFFECT ... still too weak` but exits 0, so a shell exit code reads it as a pass. Changing its exit status would turn the suite red, so it is left for a decision on blocker 7 itself.
- To close blocker 7, Reese must supply a sourced target for money creation's effect on wealth, or rule that the target is dropped. Neither can be sourced from the repo.

AC-11 (critic 9/10): stays OPEN. No further critic rounds (D24, Goodhart). The last verdicts were 6/10 to 7/10. The open reasons are: blocker 5 PARTIAL (D27), and blocker 7 OPEN (above).

Blocker 5: stays PARTIAL under D27. No change.

Reverse: this is a record only. To lift blocker 7, edit `test_money_creation.py:50` with a sourced figure, or change this ruling. To reopen AC-11, run a critic round after blocker 5 and 7 are closed.

## D29: blocker 5 scoped; not started on this branch (decided 2026-12-20)

Facts checked in the repo:
- `simulation/src/core/ledger.py` has no liability account type. `EntityType` is citizen, trust, alliance, insurer, court, guild, compact, business and system. `BalanceSheet` carries assets and a computed `net_worth` only. D26's `biz_debt` is therefore the first liability, and it lives outside the ledger.
- `simulation/comparison_phase8.py` makes zero `LedgerEngine`/`ledger.` calls and has 31 `xf(` call sites.

Options:
- (a) Route all 31 Phase 8 flows through `LedgerEngine` and add a liability account type. Changes every reported number in every run, and the account model (where debt sits, whether `sys` is a real counterparty) is not decided. A modelling choice of this size needs Reese's sign-off. Not started.
- (b) Keep Phase 8 on its own dict with the declared-flow drift guard (D21). Current state.

Decision: (b) stays in force. Blocker 5 stays PARTIAL. Next step, when Reese chooses: write the account model (liability type, counterparty for converted loan cash per D25), then route in a separate branch with a before/after probe.

Reverse: record only, no code change.
## D30: shadow ledger for Phase 8 (decided 2026-12-20, branch feat/phase8-shadow-ledger-20261220)

Context: Phase 8 keeps its cash in the `bal` dict and has no ledger. D21 checks declared flows, which cannot see a balance written without a declaration.

Options:
- (a) Route Phase 8 through `LedgerEngine` as the authoritative record. Changes every reported number and needs an account model (D29). Not chosen.
- (b) Keep `bal` authoritative. Mirror every `xf`, `credit_ext` and Harberger market transfer into a shadow `LedgerEngine`, and check drift against `bal` each step. Chosen.
- (c) Rely on D21 alone. Current state before D30; blind to direct writes.

Why (b): no reported number moves (probe: `wealth` and `net_worth` identical to the D26 baseline in all four configs). It catches any unmirrored write to `bal`: a mutant that writes `bal['sys']` directly drifts by 5,925,600 and the guard fires.

Reverse: set `SHADOW_LEDGER = False` in `simulation/comparison_phase8.py`.

## D31: missing mechanisms mirrored as a net change (decided 2026-12-20, same branch)

Finding: `apply_missing_mechanisms` (`simulation/missing_mechanisms.py`) writes `bal` directly, so D30's shadow never saw those writes. The first one that matters is `apply_inheritance_conc` (`bal[wid] += net`, `bal[wid] -= take`, lines 1249 and 1253). The pure presets set `inheritance_flow_fraction` (0.01 to 0.07), so it runs. It is the first candidate for the pure-config drift (133.95 at step 2, 181,126 by step 479), chosen from code reading and step timing. No instrumented run confirmed it alone. The mirror covers every writer in the call, and drift is 0 in all four configs after it.

Options:
- (a) Route the mechanism writes through `xf`. Cleaner, but it changes the mechanism's signature and touches about 20 write sites. Not chosen now.
- (b) Snapshot `bal` around the call, set each changed balance on the shadow, and report the net money change as `mechanism_net_money`. Chosen.

Why (b): it changes no number, and the net change becomes a visible output, so money the mechanisms create or destroy is reported, not hidden.

Limit: inside that one call, the drift guard only sees the net per entity, not each mechanism. A direct write from a different path would still be caught.

Watch item: `apply_inheritance_conc` takes `min(|net|, bal)`. With negative balances this can leak money. Not seen in the probe (`mechanism_net_money` = 0 in all four configs).

Reverse: delete the `_mm_before` block at `comparison_phase8.py` (the one before the "Track per-worker median consumption" line), or set `SHADOW_LEDGER = False`.

## D32: inheritance writer creates money when inputs leave its range; clamp and remove the denominator floor (decided 2026-12-20)

Facts checked (unit tests in `S:/Temp/opencode/d32/unit32.py`, run on pre-fix code):
- Leak 1: `contrib = pool * wealth / max(total_wealth, 1)` (`missing_mechanisms.py` apply_inheritance_conc). When total worker wealth is below 1, contributions sum to `pool * total`, not `pool`, and the gap is created money. T2: created 0.125 from total 0.5.
- Leak 2: the take cap binds only when `flow > 1`. Above 1, receipts are paid in full but takes are capped at balances, so money is created. T4 (flow 1.5): created 0.4998.
- Negative-balance workers are never debited (a net outflow needs a positive contribution). T1: no leak.
- Shipped `inheritance_flow_fraction` values are 0.005 to 0.07 (`comparison_phase8.py:1235-1294`), so neither leak is reachable in a shipped preset. No reported number is affected.
- US configs run no inheritance writer: `inheritance_flow_fraction` is None and `use_harberger` defaults False. In the instrumented run (`instr34.json`, `active_calls` 0 of 480 for us_0 and us_1000) the mechanism is never active. Pure configs are active in 40 calls each, netting about -2e-9 per run (float noise).

Options:
- (a) Fix the writer in place. Chosen.
- (b) Leave the writer and reject flow outside [0,1] in config validation. Rejected: it does not stop the denominator leak at total wealth below 1.

Change (branch `fix/inheritance-leaks-20261220`):
- `flow = min(max(flow, 0.0), 1.0)` after the config read.
- `contrib = inheritance_pool * (wealth_map[wid] / total_wealth)`. The `total_wealth > 0` check already exists.

Result: unit T2 and T4 now create 0. The four-config probe is compared with the ffd4692 baseline below.

Residual, not fixed: `if abs(net) > 0.01` skips small nets, so up to 0.01 per worker per year can stay unbalanced. Not quantified in a run.

Reverse: revert the fix commit on `fix/inheritance-leaks-20261220`. Nothing merges to main.
## D34: blocker 5 closed at scope (b); re-check of what needs Reese (decided 2026-12-20, branch fix/inheritance-leaks-20261220)

Blocker 5 (Phase 8 through the ledger) is closed at the scope D29 set, option (b): `bal` stays authoritative, and the shadow ledger (D30, D31) mirrors every write. Full routing through `LedgerEngine` (option a) is not part of this blocker. It changes every reported number and is a separate task on its own branch, which needs a liability account type. The counterparty question it depends on is now settled (D33).

Acceptance check AC-5 (option b): for each of pure_0, pure_1000, us_0 and us_1000 in `S:/Temp/opencode/d32/instr34.json`: `drift_max` 0, `flow_violations` 0, `mechanism_net_money` 0. A mutant that writes `bal['sys'] += 12345` directly must make `drift_max` non-zero (D30: 5,925,600).

Evidence (instr34.json, post-D32 tree):
- pure_0: drift_max 0, flow_violations 0, mechanism_net_money 0, wealth 507,568,627.52, net_worth 138,560,559.21
- pure_1000: drift_max 0, flow_violations 0, mechanism_net_money 0, wealth 510,220,965.26, net_worth 140,792,207.89
- us_0: drift_max 0, flow_violations 0, mechanism_net_money 0, wealth 507,568,627.52, net_worth 205,574,030.09
- us_1000: drift_max 0, flow_violations 0, mechanism_net_money 0, wealth 510,176,020.52, net_worth 208,131,110.80
- Mutant (D30 entry): drift_max 5,925,600, so the guard fires.

Status: AC-5 PASS for scope (b). Full routing stays OPEN as a follow-on, not a blocker for the audit.

Re-check of what genuinely needs Reese:
- Blocker 7 (1% money-creation target). Needs Reese. A web search this session found papers on the distributional effects of QE (for example De Luigi 2023, Franconi, Gomez-Fernandez/LSE), but none gives an aggregate wealth effect in this model's units. Picking a number from them to pass the test would be gaming, so none is set. Reese must supply a sourced target, or rule that the target is dropped.
- AC-11 (critic 9/10). Needs Reese only for a ruling: retire the critic target, or authorise a fresh critic round. No round has been run since D24. The reason it was open (blocker 5) is now closed at scope (b), so the blocker 7 ruling is the only remaining input.
- D25 counterparty. Decided in D33 (`sys`). No longer needs Reese.

Reverse: record only, no code change.
## D35: D25 open check traced; net_worth vs wealth gap is an identity, not a leak (decided 2026-12-20, branch fix/inheritance-leaks-20261220)

Question: at money 1000, why does `net_worth` move by more than `wealth` (open item from D25)?

Method: instrumented scratch copy of `simulation/` (not the repo), recording balances by group where `nw_map` is built (`comparison_phase8.py:~1089`). Pure_Georgist, seed 42, money 0 and 1000. Probe: `S:/Temp/opencode/d25trace2/probe.py`; output `trace.json`.

Results (post-D32 tree, flags: LOAN_CAPITAL_LEGACY False, NET_WORTH_NETS_LOANS True, SHADOW_LEDGER True):
- Identity 1: wealth = private balances + non-private balances (sys, bank, trust, harberger_escrow). Holds at both money levels.
- Identity 2: net_worth = private balances + land + capital - loan principal. Holds to the cent: money 0 gives 138,560,559.22; money 1000 gives 140,792,207.90.
- Declared external credit at money 1000 = 2,652,337.74 = Δwealth exactly.

Decomposition of the gap, money 1000 minus money 0:
- Δwealth = 2,652,337.74
- Δnet_worth = 2,231,648.68
- Gap = 420,689.06 = Δnon-private balances (51,042.17: sys 15,591.57, bank 35,450.60) + Δloan principal (2,616,887.14) - Δcapital (2,247,240.25)
- Residual: 0.00

Correction to the earlier figures: "+3.50%" (D25 branch, net_worth 138.56M to 143.41M) is without the D26 principal subtraction, so it is not the current number. On the current chain net_worth rises 1.61% (138.56M to 140.79M), against wealth 0.52%. The percentages use different bases, so compare the absolute deltas: 2.23M net_worth, 2.65M wealth.

Reading: the gap is accounting, not a double count. Bank reserves and sys cash sit in wealth and outside net_worth by definition (D22). The principal term is larger than the capital credit because only half of each loan is converted to capital (`_loan_to_capital(b, loan*0.5)`, `:919`), and capital also grows from retained profit and investment. No loan repayment is modelled, so principal never runs off (already recorded).

Status: open check CLOSED, no code change. Reverse: none needed (record only).
## D36: blocker 7 ruled, 1% money-creation target kept as an open shortfall (decided 2026-12-21)

Question: the 1% money-creation target (`simulation/test_money_creation.py:50`) has no source. Keep it, drop it, or source it?

Facts: measured wealth effect of money creation is +0.51% (test) and +0.52% (probe). The test prints FAIL and exits 0.

Options:
- (a) Keep the 1% target. The FAIL is reported as a shortfall. No gate change.
- (b) Drop or lower the target so the test passes. Rejected: it moves the goalpost after seeing the result (Goodhart).
- (c) Source a target from the literature. Not done: no fetched source is available in this session, and a figure from memory is not accepted.

Decision: (a). Blocker 7 closes as a recorded shortfall. The test still reports FAIL, and that is the honest status.
AC-11 (critic 9/10) stays OPEN under D24: the critic score is not a target.

Reverse: replace the threshold only with a fetched, cited source, in a new decision that names the source and the date.


## D37: agricultural LVT rebate loop iterated a set in hash order (fixed, branch fix/stress-p4-20261221, 2026-12-21)

Finding: `comparison_phase6.py` ran `for wid_ in list(agri_wids)` once per step. `agri_wids` is a Python set of string worker ids, so its iteration order depends on `PYTHONHASHSEED`. Each rebate draws down the shared `trust` balance with `min(refund, bal['trust'])`, so the order decided which rebates were paid. Repeat runs gave different LS_Full filter failure counts (46, 47, 48, 49) depending on the hash seed.

Options: (a) sort the iteration; (b) keep the set and seed the hash; (c) use an ordered container when building `agri_wids`. Chosen: (a), `sorted(agri_wids)`, one line. It is reversible, leaves the draw RNG untouched (`rng.choice` still runs on the same list), and makes results reproducible for every hash seed. It can change reported numbers from earlier runs, since those depended on an arbitrary order. How to reverse: restore `for wid_ in list(agri_wids):`.

Evidence: `git diff --stat -- simulation/comparison_phase6.py` gives 1 insertion, 1 deletion. Seed runs before the fix (`ac2_count.py`, PYTHONHASHSEED 0/1/2): LS_Full failures 49 / 48 / 47. Seed runs after the fix (`ac2_count.py`, PYTHONHASHSEED 0/1/2): LS_Full failures 49 / 49 / 49, US_Style 50 / 50 / 50, 0/50 draws kept. The seed dependence is gone.

## D38: AC-2 prior-predictive filter excludes every draw under the sourced Gini band (open finding, not fixed, 2026-12-21)

AC-2 is implemented as a joint per-draw filter: a draw is kept only if both systems pass the Gini band `[0.30, 0.48]` (`validate_montecarlo.py`). Result: 0 of 50 draws kept. US_Style fails all 50 draws; LS_Full fails 46 to 49. Options: (a) loosen the band to pass; (b) keep the sourced band and record the exclusion. Chosen: (b). Loosening the band to produce draws would be gaming the check (rejected). The comparison is not run on zero draws. This is a finding about the model's output under its own calibration, not a passing result. Open follow-up: decide with a source whether the band or the parameter ranges should move, on a separate branch.

## D39: decoupled income-tax sweep flips the Nordic Gini sign (AC-3, recorded, 2026-12-21)

`run_sensitivity.py` now holds welfare fixed while the income-tax rate varies (77 insertions, 10 deletions, no formatter noise). Gini slopes against the income-tax rate: US_Style -0.1314 / -0.0319 / -0.0297 for seeds 42 / 43 / 44. Nordic +0.0062 / +0.0019 / +0.0020. The coupled seed-42 Nordic slope was -0.0638, so the Nordic sign flips once the welfare confound is removed. Reading: the earlier Nordic income-tax result was partly the welfare change, not the tax. Log: `S:/Temp/opencode/run_sensitivity_ac3.log` (UTF-16). The coupled block is checked against a HEAD run in D40.

## D40: AC-3 coupled block matches HEAD; the coupled and decoupled slopes are both recorded (2026-12-21)

The coupled sweep table printed by the branch is identical to the HEAD run (`S:/Temp/opencode/head_sens.txt`, EXIT 0). US_Style 0.10 to 0.50: 0.5820, 0.5806, 0.5779, 0.5439, 0.5376, 0.5197, 0.4953. Nordic 0.10 to 0.50: 0.3390, 0.3351, 0.3314, 0.3281, 0.3248, 0.3189, 0.3133. Least-squares slopes recomputed from the HEAD table: US_Style -0.2332, Nordic -0.0638, matching the branch's coupled slopes (-0.2332 and -0.0638). So the coupled numbers did not change. The decoupled sweep (D39) is the new output.

## D41: top-1% wealth-share target is the Fed DFA series via FRED WFRBST01134 (2026-12-21)

**Options.** (a) WID top-1% wealth share. The OWID page gives 34.8% for the US in 2024, citing WID. WID itself was not reached as data, only as a page shell, so that number is a secondary citation. (b) Fed DFA share of household net worth, FRED WFRBST01134, fetched as the primary data table (149 quarters, 1989Q3 to 2026Q3). (c) Saez and Zucman (2016, QJE). The PDF fetch returned binary, not text, so it is unverified.

**Chosen.** (b), saved as `simulation/data/wealth_share_top1_fred_WFRBST01134.csv`. It is the only series fetched from a primary table, and its basis (net worth) matches the `net_worth` figure in D22. It is not the same basis as WID wealth, so any comparison must name the basis gap. Reversible: WID can be added as a second column once it is fetched as data.

**Correction.** A web-search summary gave the Fed top-1% share for Q3 2025 as 31.7. The primary FRED table gives 28.3 (Q3 2025, 2025-07-01 row). The summary figure is wrong and must not be cited. Recent values: Q4 2025 28.5, Q1 2026 28.4, Q2 2026 29.1, Q3 2026 29.0.

**Status of the backtest.** `top1-wealth-share-tail-backtest` stays OPEN. The metric is not implemented: `simulation/validate_backtest_historical.py` has no top-1% metric, forces `inheritance_rate` to 0.0 (lines 107-110), and reads `ihr` at line 169 without applying it. Wiring that is the next step, on its own branch. Reverse: delete the CSV; no code depends on it yet.

## D42: AC-2 and AC-11 stay OPEN at this checkpoint (2026-12-21)

**AC-2** (prior-predictive Gini filter) stays OPEN as a finding. Under the sourced band `[0.30, 0.48]`, 0 of 50 draws are kept (D38). Closing it by loosening the band would be gaming (D36, D38), so the band stays. Closing needs a model change to pull the Gini into band. That is a modelling task, not a check fix, and it is outside this branch.

**AC-11** (critic 9/10) stays OPEN under D24 (Goodhart). It is not a target.

**Citations.** The Fed DFA figure is now verified against the primary table (D41). Saez and Zucman remain unverified, since the PDF did not return text. The Saez citation in the stress digests is not used as a calibration target. Other digest citations were not re-verified; the 95 digest verdicts are still unchecked, and each must be checked before it drives a change.

## D33: D25 counterparty for converted loan cash is `sys` (decided 2026-12-20, branch fix/capital-double-count-20261220)

Context: D25 pays the business cash that became capital to a counterparty as capex (`_loan_to_capital`, `comparison_phase8.py:414`). D25 left the choice of counterparty open.

Options:
- (a) `sys` as capex. Chosen. It is the only zero-sum counterparty that needs no new account type. `sys` already pays out every step: wages, welfare, child benefit, CPF and housing gains all run `xf('sys', ...)` (for example `:602`, `:889`, `:898`). So the cash re-enters private accounts with a lag.
- (b) A private supplier account (capital-goods sector). Would keep the cash in the private sector, so the conversion would not reduce `net_worth`. Rejected for now: the model has no such entity, and adding one changes every reported number. It belongs with the account model that D29 needs for blocker 5.
- (c) Remove the capital credit. Rejected in D25.

Why (a): D25 measured the cost of choosing `sys`. At money 1000 `net_worth` falls by 1,570,132.28 (Pure_Georgist) and 221,790.01 (US), and `wealth` does not move. That is a timing effect while the cash sits in `sys`, not a permanent loss, since `sys` spends it back out.

Known bias, not fixed: while converted cash sits in `sys`, `net_worth` (which excludes `sys`) is understated. Option (b) would remove that bias and is the first item in the D29 account model.

Reverse: set `LOAN_CAPITAL_LEGACY = True` (`comparison_phase8.py:154`) to restore the old path, or change the counterparty argument at `:414` to a new account. Option (b) needs the entity added first.

## D43: the headline metric is `median_net_income`; `wealth` stays as a side column (2026-12-23, branch cloud/liability-sim-20261223)

**Problem.** `wealth` is the sum of every cash balance, including the fixed $500M `sys` account. Money is conserved, so the sum cannot change: 507,568,627.5184 with standard deviation 0.0 over 50 draws for both LS_Full and US_Style. Where it did differ between systems, the difference was money created or destroyed by four mechanisms (D48).

**Chosen.** `median_net_income`: the median adult's yearly income in the last ten simulated years, from wages, capital, transfers and dividends, after every tax and after harm that nobody compensated. Adults are workers and retirees. `simulation/household_metrics.py` records every household cash flow by class and changes no result. An unknown flow tag is listed in `unclassified_flows`, and the invariant test fails if that list is not empty.

**Also reported.** Median net worth, output per adult, uncompensated harm, four income Ginis (market, disposable, post-fiscal, final), wealth shares, share of adults in poverty. `median_final_income` adds an equal share of the tax revenue that the model collects and then never spends on anybody.

**First version was wrong.** The Harberger land market pays through its own ledger, so land tax was missing and the land-tax systems looked untaxed (LS_Full income 43,983, fourth of 13). With the tax recorded it is 37,028, eighth of 13 (one seed). Both figures come from the model before the later fixes on this branch.

**Reverse.** Remove the `hh` calls in `comparison_phase6.py` and `comparison_phase8.py`.

## D44: injuries happen whether or not anyone is insured or the court works (2026-12-23)

Earlier an injury existed only if a court award was paid, so a system with weak courts seemed to have few injuries. Injuries are now drawn first and at the same rate in every system. What differs is how much of the harm is paid for. This adds random draws, so every seeded result changed slightly.

## D45: a run that stops early says so (2026-12-23)

The step loop caught any exception, logged it and returned a normal-looking result with `steps` set to the full length. Results now carry `completed` and `run_error`, and `steps` is the number of steps that ran.

## D46: the AC-2 band is applied to an income Gini; the band is unchanged (2026-12-23)

The band [0.30, 0.48] in `simulation/specs/VALIDATION_FRAMEWORK.md` 7.4.2 is defined on income after taxes and transfers. `validate_montecarlo.py` applied it to a Gini of worker cash balances. It now uses `gini_post_fiscal_income`, and prints the count on the old basis beside it. A draw is kept only if both systems are inside.

Result with the model as it was on this commit, 50 paired draws: Phase 6 keeps 42 (the 8 excluded are LS_Full); Phase 8 keeps 0 (US_Style is above the band in all 50, at 0.534 to 0.594; LS_Full is inside in all 50, at 0.470 to 0.478). On the old basis: Phase 6 keeps 0, Phase 8 keeps 45. AC-2 stays open for Phase 8.

## D47: the four externality keys are read by Phase 7 only (2026-12-23)

`run_phase6` ignores `liquidity_trap_elasticity` and the three keys next to it, so `test_phase6_externalities.py` compared a run with itself, and one of its checks ended in `or True`. The test now calls `run_phase7`, and that check now requires a different result.

## D48: every mechanism has a payer; money is conserved in all 13 systems (2026-12-23)

`flow_violations` was reported but never tested. Four mechanisms wrote one balance with no counterparty: `power_law_wealth` created $17.8M for US_Style over a run, `super_wealthy` created $1.2M for Laissez_Faire, `forced_reinvestment` destroyed $13.0M (Laissez_Faire), $18.5M (Harberger_Georgist) and $6.0M (China), and `structural_gap` destroyed up to $0.4M (seed 42). Each now pays from or to `sys`, the account that already pays wages and returns (same choice as D33). `test_invariants.py` fails on any unexplained balance change in any system.

**Not changed.** Household results are the same. The mechanisms still favour whoever they favour; only the accounting is closed.

## D49: mechanisms that compounded, had the wrong payer or were never read are fixed (2026-12-23)

Each fix below is a coding error, not a choice of values. None was chosen by its effect on a ranking.

- **Level effects compounded every year.** Demand suppression, the housing feedback, the retirement-fund liquidity trap, the 1.3 factor for the very rich and the immigrant wage penalty were multiplied in again on every call. Each now applies once. The structural wage gap is a loss per generation; it is now spread over 25 years (assumption: one generation is 25 years).
- **Labour supply reacted to all transfers ever received.** One month of wages was compared with the running total of transfers, so after a few years every system with transfers lost its full income-effect penalty, however small the transfer. It now compares last month's transfers with a month of wages. The older runners (Phase 4, Phase 5, `expand_metrics.py`, the `validate_*` scripts with their own loop) still have the old rule.
- **Singapore's retirement saving was paid by `sys`.** It is now withheld from the worker's own wage and counted in that worker's net worth. Assumptions: the whole 37% falls on the worker, the account earns no interest, and nothing is paid out at retirement.
- **The UBI system collected VAT and paid no UBI.** It now pays the revenue out equally.
- **The Nordic top surcharge** hit nobody. It now applies to the top 20% as the config says.
- **Corruption leaked from every tax except the Harberger land tax.** It now leaks from that one too.
- **`Dual_Compact_LS` was missing from the per-system inequality table** and silently ran with no inequality settings. It now copies `LS_Full`. Phase 8 reads no other difference between them, so the two give the same results; count them as one system.
- The agricultural rebate in Phase 6 was paid yearly amounts monthly.

`test_missing_mechanisms.py`: the check "Base hourly initialized" looked for a private field that no longer exists. It is replaced by a check that a second year does not compound.

**Effect**, mean of 5 seeds (1000 to 1004), before and after. Before is the model after D48.

| System | Median net income | Post-fiscal income Gini |
|---|---|---|
| LS_Full | 33,030 to 33,560 | 0.470 to 0.469 |
| US_Style | 25,560 to 30,710 | 0.626 to 0.603 |
| Nordic | 35,030 to 40,810 | 0.402 to 0.400 |
| Singapore | 39,590 to 19,650 | 0.441 to 0.631 |
| Pure_Georgist | 35,430 to 36,030 | 0.435 to 0.433 |
| Mutualist_LS | 34,450 to 34,960 | 0.444 to 0.445 |
| Laissez_Faire | 20,410 to 20,410 | 0.662 to 0.668 |
| Worker_Coop | 37,020 to 37,450 | 0.420 to 0.421 |
| UBI_VAT | 30,990 to 30,090 | 0.522 to 0.429 |
| Dual_Compact_LS | 35,490 to 33,560 | 0.387 to 0.469 |
| Harberger_Georgist | 32,030 to 31,800 | 0.483 to 0.485 |
| China | 24,660 to 31,250 | 0.565 to 0.553 |
| India | 16,070 to 19,220 | 0.554 to 0.543 |

**Left as found.** The health premium is so small that it has no effect. The Nordic `union_premium` of 1.15 raises every wage, not only union wages. A court case is won with probability `enforcement_quality` squared.

## D50: every parameter has a row that says where its value comes from (2026-12-23)

`simulation/data/parameter_sources.csv` lists each value the systems use, each constant and each country figure, with one of three labels:
- `sourced`: a page that was fetched gives this value;
- `source_disagrees`: a page that was fetched gives a different value, shown next to the code's value;
- `assumption`: no source was found, or the source does not support it.

`simulation/check_parameter_sources.py` fails if a system uses a value with no matching row. It replaces `simulation/parameter_audit.md` as the record. Of the values set per system, 26 are sourced, 130 disagree with their source and 1,442 are assumptions. The code's values were not changed to match the sources; `compare_systems.py` runs a variant that uses the measured ones (D51).

328 citations were checked a second time by a reader who had not collected them: 326 held, 2 did not and are now labelled `assumption`.

## D51: systems are compared five ways, on the same people (2026-12-23)

`simulation/compare_systems.py` runs every system on the same seeds, so each pair of systems differs only in its rules and settings. Five variants:
- `configured`: the settings as they are;
- `equal_us` and `equal_ls`: every setting that is not one of the system's own rules takes the US value, or the LS_Full value, in all systems;
- `equal_random`: those settings are drawn at random per seed, the same draw for all systems;
- `measured`: as `equal_us`, with the taxes, transfers and union coverage of the five real systems set to the figures in the source table.

What counts as a system's own rule is the `POLICY` list in that file: tax type and rates, welfare rate, minimum wage, wage cap, ownership form and similar. Wage spread, education gaps, court quality, corruption, inheritance and similar outcomes are not rules, so they are made equal.

Rule set before the first full run: a comparison "holds" only if one system is ahead in at least 95% of the seeds in every variant. If the leader changes between variants, it "flips". Otherwise it is "open".

## D52: loans can be repaid, the Harberger bridge has one cash record, injured parties are paid (2026-12-23)

- Loans (open since D26). New switches in `PHASE8_DEFAULTS`: `loan_repayment` (default off), `loan_term_months` 60, `loan_default_months` 3. The three numbers are assumptions. With the switch off, results are the same as before. With it on, each loan is repaid in equal principal parts; a borrower who cannot pay in full for three months in a row defaults. One check in `test_loan_repayment.py` fails and stays: "less principal outstanding than with it off". Repaid money is lent again, so outstanding principal goes up, not down (seed-averaged 2.6M to 5.3M in the test). The model has no lending limit other than the bank's cash.
- Harberger bridge (open since D11): the bridge no longer keeps its own cash dict. The model's `bal` is the only record. All 18 compared result sets are identical.
- Business injuries in `src/agents/business.py`: the insurer or the business now pays the injured person. Before, the cost left the business and reached nobody. This affects `runner.py` and the older comparison runners, not Phase 8.

Undo: set `loan_repayment` False (already the default); the other two are plain reverts.

## D53: holdout backtest: no skill shown (2026-12-23)

The older country backtests set `wage_dispersion_mult` by hand per country and period next to the Gini they are compared with, so they are fits. `validate_holdout.py` fits that one number on some data and predicts other data. The rule was written before the first run: the model shows skill only if its mean absolute error is below a simple baseline in all three tests.

| Test | Model error | Baseline error | Countries where the model is better |
|---|---|---|---|
| A: fit the first year, predict later years | 0.0414 | 0.0401 (no change) | 3 of 9 |
| B: fit the last year, predict earlier years | 0.0557 | 0.0319 (no change) | 2 of 9 |
| C: fit eight countries, predict the ninth | 0.0712 | 0.0693 (mean of the others) | 5 of 9 |

Countries: United States, United Kingdom, Germany, France, Sweden, Japan, South Korea, Brazil, China. India and Singapore have data files but no Gini of disposable income on the same concept, so they are not in the test. Data: `data/holdout/*.json`, one source per series, each figure checked against the source by a second reader.

So the model cannot be said to predict inequality better than "nothing changes".

## D54: stages V5 to V9 and the top-1% share are built; most have missed targets (2026-12-23)

Thresholds are those of `specs/VALIDATION_FRAMEWORK.md` 6.1 to 6.5. None was changed.

| Check | Criteria met | Missed |
|---|---|---|
| V5 dividend | 3 of 6 | dividend cuts hours by 13.2% (limit 2%); output is not steadier (0.97, limit 0.85); the poorest fifth would not pay to be a member |
| V6 insurance | 3 of 5 | premium cycle and market concentration cannot be measured: every insurer fails at the first catastrophe |
| V7 fraud | 4 of 6 | deterrence threshold for two of four fraud types; 8.4% false positives (limit 5%) |
| V8 courts | 4 of 6 | no steady state in the backlog; 99.5% of judgments are appealed (limit 10%) |
| V9 guilds | 3 of 10 | see the script; with voluntary membership the guild has no members |
| Top-1% wealth share, US 1990 to 2026 | 0 | model 5.7% to 7.7%, FRED series 22.8% to 29.0% |

V5 to V9 are separate small models (V6, V8 and V9 use the project's insurance, court and guild code). They test the theory, not the Phase 8 comparison.

Top-1% share: the model has 65 households, so one household is 1.5% of them; the share is estimated from a fitted tail. The direction is right (+2.0 points, actual +6.2) and the level is wrong by a factor of four. When business wealth is given to the owners, the direction is wrong too (17.0% to 10.9%).

## D55: scripts that check something now fail when the check fails (2026-12-23)

25 validation and test scripts can be imported, return 0 or 1 by result (2 for a missed validation target in the new ones), and write to `output/` only with `--write`. No threshold changed. This made visible failures that used to exit 0: `validate_backtest.py`, `validate_backtest_historical.py` (US Gini falls, should rise), `validate_kuznets.py` (0 of 21), `validate_laffer.py` (peak at 0.55 to 0.70, band 0.25 to 0.45), `test_money_creation.py`, `test_pareto_validation.py` (10 of 11), `check_backtests_with_mechs.py` (7 of 9), `test_final_summary.py` (8 of 9).

`check_backtests_with_mechs.py` guessed each country's expected trend by searching the script text for "RISING". It now has the trend each country's own script asserts.

## D56: systems are now compared in a closed economy, Phase 9; Phase 8 no longer skips wages in silence (2026-12-23)

Phase 8 pays wages and business returns from an outside account, its output does not react to work, land rent is nobody's income, courts pay at once, and retirees have no income. Most of the settings that make the Liability State different are never read. It can therefore not answer the question it was built for.

`simulation/comparison_phase9.py` is a new model, described in `simulation/PHASE9.md`. Every payment has a payer. Output comes from hours, capital and land. Households spend, save, age, retire, die and leave estates. Taxes, benefits, injuries, insurance and courts follow each system's own rules. All systems start from the same people, the same wealth and the same technology, so a system can only win by its rules.

Both land-tax rules of the book are run and shown next to each other: `LS_A` is the fixed 3% of the land price, `LS_B` the budget-first rate. This lane does not choose between them.

Phase 8 stays, with its results. If its outside account cannot pay a wage, the run now counts it (`unpaid_from_sys`), warns, and `compare_systems.py` stops. Before, the wage was skipped without a message: with 200 workers, or after 960 months, median income fell to a few thousand dollars and nothing said why. The published runs (50 workers, 480 months) are not affected.

Undo: the new model is separate files; the Phase 8 change is `sys_can_pay` in `comparison_phase8.py`.

## D57: choices inside Phase 9 that decide a result (2026-12-23)

`simulation/data/phase9_rules.csv` has 571 rows: 243 from a fetched source, 170 derived from one, 156 assumptions, 2 from the book. These choices matter most:

- **Injured people do not all claim.** The book promises full compensation. The main run uses the claim rates of New Zealand's no-fault scheme (0.70 at work, 0.67 elsewhere), because nobody has measured claims against an injurer's insurer. Full payment is a variant. The deterrence effect follows the same rate: harm that is not claimed does not deter.
- **Taxes and benefits change hours and whether people work,** by published estimates, up to a cap. This decides the median income gain, so the main run is also shown with hours held fixed, with a weaker and a stronger response, and as "income less the value of the extra effort".
- **Unemployment cover** is compulsory in the book without an amount. 0.45 of the wage for one year is a guess.
- **Old people** get the dividend only, unless the variant `pensions_honoured` is on. The book does not say what happens to people who are already retired.
- **Growth is the same in every system.** The model cannot say which system grows faster.
- Two parameters, the pull of savings and the spread of pay, were fitted to the US. Nothing was fitted to another country or to the Liability State.

Faults found by workers who had not built the model, and fixed: the choice to work ignored benefits; money kept for daily use counted as wealth in means tests; deterrence did not depend on claims; people exactly at the savings target flipped between saving and spending, so the basic-income budget did not settle in 7 of 680 runs.

## D58: results of superseded runners are deleted (2026-12-23)

34 files in `simulation/output/` dated from before the accounting fixes and were written by runners nobody should quote, or by no script at all. They are deleted; git history has them. `simulation/regenerate_output.py` lists what writes each remaining file, and fails if a file in `output/` has no writer. With `--check` it runs each writer under `PYTHONHASHSEED` 0, 1 and 2 and compares the bytes.

## D59: final AC-2 counts, Phase 8 conclusions after an attempt to break them, and a correction (2026-12-23)

**AC-2**, post-fiscal income Gini band 0.30 to 0.48, unchanged. Phase 6 keeps 50 of 50 draws. Phase 8 keeps 0 of 50: LS_Full is inside the band in all 50 (median 0.474), US_Style is above it in all 50 (median 0.573). On the old basis (worker cash) the counts were 0 and 43.

**Phase 8 conclusions.** Workers who had not built the comparison tried to break 12 conclusions. Three broke:
- "Nordic has the highest median income" holds only if public services are counted at full cost. Without them its rank is between 2 and 12.
- "Court quality explains the difference in uncompensated harm": it is half of it. Unequal information is the other half.
- "LS_Full beats US_Style on income" depends on the length of the run and the number of workers (D56).

The other nine stand, most with a limit. The important ones: the Liability State's income lead in Phase 8 comes from one setting, a smaller spread of wages, which is an assumption and not a rule of the system. With such settings made equal, LS_Full, Pure_Georgist and Mutualist_LS give the same results, and the Liability State is behind US_Style.

**Correction to D55:** the count is 24 scripts, not 25.

## D60: final Phase 9 results, where they turn over, and the results page (2026-12-23)

**Results.** `RESULTS.md` is the page to read. It is written from three files: `output/compare_phase9.json` (19 systems, 24 settings, 20 paired seeds, 200 random draws), `output/breakeven_phase9.json` (5 seeds) and `output/compare_systems.json` (Phase 8). Both land-tax rules are run and shown side by side. Neither is chosen.

**What holds against the United States** under both land taxes: higher output, higher wealth of the middle adult, a lower wealth share of the top 1%. What holds against the Liability State with the 3% rate: income is more unequal. Middle income, spending of the poorest tenth and poverty flip or stay open.

**Two inputs decide the open answers**, so each was scanned from nothing to its full value. The response of hours decides middle income (level with the United States at none of it, ahead from 10% for the 3% rate). The worth of public services decides the poorest tenth (ahead only below 46% of cost for the 3% rate, 69% for the budget-first rate). Several doubtful inputs were also set together, eight against the Liability State and six for it, because one change at a time cannot show what several do at once.

**One test command.** Six test scripts existed that `run_checks.py` did not run. They are in it now, and the command fails if a `test_*` or `validate_*` script is neither listed nor left out with a reason. A check that fails is marked known, not removed: the command exits 1 while any fails.

**Corrections after a review of the page.** Four reviewers who had not written it compared 313 statements with the files. The numbers were right. The wording was not everywhere: "most old people have less" was not shown (the files hold poverty rates only); "all doubts" were eight chosen ones; the page did not say that pensions of people already retired stop, that insurers never fail in Phase 9, or that private police costs nothing in the main run. The first makes the Liability State look worse, the other two make it look better. The page now says so.

**Old output.** The eight country backtest files and `sensitivity_results.json` still dated from June. They are written again. The country Ginis moved by less than 0.001; the sensitivity runs changed a lot, because the accounting did. `backtest_results.json` held its own run time and could therefore differ between two runs; that field is gone.

**Same results on every run.** `regenerate_output.py --check` writes the 21 quicker outputs under `PYTHONHASHSEED` 0, 1 and 2: all identical. The four long ones were checked in two ways. `compare_phase9`, `compare_systems` and `breakeven_phase9` ran under all three hash seeds with fewer runs: identical. `compare_phase9` and `compare_systems` ran again in full under hash seed 0, and `validate_holdout` under hash seed 2: byte for byte the committed files. The full break-even scan was not run a second time.

**State of the checks.** 46 checks: 27 pass, 2 code checks fail, 17 miss their target. All 19 were known before and are listed in `simulation/LANE-NOTES.md`. The command exits 1.

## D61: police cost something in the main run, and insurers can fail in one large accident (2026-12-23)

**Police.** The book makes police, prisons and fire services private and gives no price. Until now the main run charged nothing for them, which favoured every system that lives from a land tax. Now each citizen pays what they cost in the United States, $1,540 a year, with parents paying for their children. A minimal state and a state with a basic income pay the same amount from taxes; before, theirs was free too. Free police stay as the variant `police_free`, and two other ways of paying were added (`police_by_income`, `police_by_land`).

| Years 31 to 40 | Free | Paid | US |
|---|---:|---:|---:|
| Middle income, 3% rate | 86,860 | 84,660 | 67,930 |
| Middle income, budget-first | 90,080 | 87,890 | 67,930 |
| Poorest tenth, spending, 3% rate | 20,260 | 18,530 | 29,850 |
| Poorest tenth, spending, budget-first | 24,310 | 22,680 | 29,850 |
| Poor by spending, 3% rate | 12.5% | 14.0% | 7.0% |
| Poor by spending, budget-first | 9.9% | 11.2% | 7.0% |

An equal bill weighs most on those with least. Two answers against the United States changed: middle income under the budget-first rate, with and without the value of extra hours, goes from open to flips. If hours do not respond, the United States is now ahead of both land-tax rates, not of one.

**One large accident.** `catastrophe_phase9.py` lets one accident of 1% to 20% of a year's US output happen in year 31. The book describes what follows an insurer's failure in ways that do not agree: a fund of last resort keeps every policy paying (`4_Critiques_and_Risks/16_insurer_cascade.md`), claims are cut in proportion (`2_Laws_and_Functions/07_defense_military.md`), and firms without cover may not work. All are run. The size of the funds matters less than whether firms may go on working after their insurer has failed. No rule in the book settles that, so it is in the list for Reese in `simulation/LANE-NOTES.md`. How often such accidents come is not known, so the yearly comparison has none.

**Corrected after a review by readers who had not written it.** The Georgist systems paid no police. The label of `police_free` was wrong. The cost of victims' own cover was charged to liability insurers. With open capital the stop of work was counted twice. The largest accident paid in full was given too high for small sizes when firms stop.

## D62: public pensions follow the public rates and never fall below the legal minimum (2026-12-23)

**What was wrong.** The model shared out a country's public pension money by rates that include private company pensions (Sweden, Denmark, Norway, the UK, India), and it knew no minimum pension.

**What it does now.** The rates are the public ones (OECD, *Pensions at a Glance 2025*, table 4.2). Every old person gets at least the legal minimum (table 3.2), and the rest of the measured pension money follows lifetime pay. If the money does not cover the minimums, they are cut evenly. Three countries have no figure in the table (China, India, Singapore) and get no minimum: an assumption.

**Three shapes were looked at, one after the other. None was announced in an entry beforehand.**

1. The old rates, with the minimum added. If the money falls short or is left over, the minimum shrinks or grows with everything else.
2. The public rates. The minimum is where the pension line starts, and surplus money raises the whole line, the minimum included.
3. The public rates. The minimum is paid at its legal amount, and only the rest follows lifetime pay. **This one is used.**

Shape 3 was written after the results of shapes 1 and 2 had been seen. The results of all of them on the checks against real data (errors; ten countries, 2023):

| | Old rule | Shape 1 | Shape 2 | Shape 3, used | Simple guess |
|---|---:|---:|---:|---:|---:|
| Gini of disposable income | .032 | .030 | .023 | .025 | .033 |
| Same, old people | .096 | .075 | .037 | .049 | .051 |
| Poverty in household surveys | .063 | .055 | .041 | .052 | .040 |
| Same, correlation across countries | -.68 | -.54 | -.36 | -.50 | |
| Poor among people 65 and older, mean error in points | 9.5 | 7.8 | 7.4 | 5.1 | |
| Same, United States (measured 23.7%) | 21.3% | 20.4% | 7.8% | 20.6% | |

Working-age inequality and hours are the same in all four. Survey poverty is missed in all four, and **the order of countries is wrong in all four**: countries with much poverty in the surveys tend to have little in the model. Shape 2 comes closest in most rows. It is not used because it pays minimums far above the legal amount wherever money is left over, so that the US has 8% poor among the old against 24% measured.

With shape 3 the misses go from 4 of 7 to 3 of 7. Brazil does most to spoil the order of countries: the model has nobody poor there and the survey 19%. Without Brazil the correlation is .72 and the error .031, against .026 for the guess. That was looked at after the fact and does not count as a pass.

**This was the only attempt at survey poverty, and no further one is made.** Because three shapes were looked at, the better figures are weaker evidence than a prediction would be. The change stays for another reason: the old rates counted private company pensions as public ones, which is a mistake in the input whatever the fit. The results page keeps its warning about every line on the poor and the old.

**What the pension rule changes in the comparison** (years 31 to 40; police paid in both columns). The Liability State pays no public pension, so its own rows hardly move.

| | Old rule | New rule |
|---|---:|---:|
| US, spending of the poorest tenth | $29,850 | $30,370 |
| Nordic countries, same | $29,230 | $30,130 |
| US, poor among people 65 and older (by spending) | 5.2% | 2.9% |
| Nordic countries, same | 11.9% | 3.6% |
| US, middle income | $67,930 | $68,050 |
| Nordic countries, middle income | $54,510 | $55,160 |
| `LS_A` and `LS_B`, middle income | $84,660 and $87,890 | $84,650 and $87,880 |
| `LS_A` and `LS_B`, spending of the poorest tenth | $18,530 and $22,680 | $18,620 and $22,780 |

15 of 455 verdicts changed. Against the United States one did: `LS_B` is now more unequal in every setting (open before, because of the setting where services count as nothing). The others: six against India; three against laissez-faire, from holds to open; two against the Nordic countries; one each against South Korea, the UK and `Georgist_A`. The new run also has two more settings and a wider range for police in the random draws, so a part of these changes can come from there. Break-even points were computed again: middle income turns at 21% of the modelled rise in hours for `LS_A` and at 9% for `LS_B`.

**Police at half and double the cost.** The settings `police_half` ($750 per citizen) and `police_double` ($3,080) were added, and the random draws now cover that range. That the US price holds for a private service is labelled an assumption.

**Corrected after a review of this entry.**

- The two rows on poverty among people 65 and older were measured against another OECD table (*Pensions at a Glance*, 2022) and averaged over all ten countries. The file in this repository is `data/phase9_actuals.csv` (OECD Income Distribution Database). Against that file, over the nine countries other than the United States as in the other rows, the mean errors are 10.1 (old rule), 8.2, 6.5 and 5.2 points (shape 3). The measured US figure is 23.1%, not 23.7%. Shape 3 still comes closest.
- "Ten countries, 2023" was wrong. The errors in the table are averages over nine countries; the United States is left out. The measured figures are for 2022, for Japan 2021.
- The figures without Brazil (.72, .031, .026) mixed two ways of counting. Counted as in the table, the correlation is .50 and the error .034, against .032 for the guess. So without Brazil the model is still no better than the guess.

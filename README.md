# The Liability State

> **A Comprehensive Documentation Library for an Audited Society**  
> **Status:** Active research and simulation project

A governance model that replaces ex-ante regulation with ex-post strict liability enforced through private courts and mandatory insurance. Revenue from Land Value Tax (LVT); no income tax. Citizens receive a Universal Dividend. Corporate liability shields are eliminated.

---

## Contents

| Directory | Description |
|-----------|-------------|
| `1_Ideology/` | Philosophical foundation — goals, principles, constitutional framework, 2008 case study |
| `2_Laws_and_Functions/` | Complete operational mechanics — economics, finance, legal system, defense, infrastructure, taxation, monetary system (`12_monetary_system.md`) (12 chapters) |
| `3_Implementation/` | Transition pathway from current US system — Regency Period, institutional reform, pilot programs |
| `4_Critiques_and_Risks/` | Self-assessed vulnerabilities — fiscal gap, capital formation, insurance cartel risk, justice access, military risks (16 chapters with mitigations) |
| `5_Future_Ideas/` | Forward-looking concepts — AI auditors, post-scarcity, space frontier, Harberger patents |
| `simulation/` | Economic simulation (Python) that compares the model with other systems and with real data. It does not validate the model; see `simulation/RESULTS.md` |
| `Audiobook/` | Text-to-speech narrations of the complete document set |
| `scripts/` | Validation and integrity-checking utilities |

---

## Simulation

**Read [`simulation/RESULTS.md`](simulation/RESULTS.md) first:** one page on which results hold, which flip and which cannot be concluded.

- **Phase 9** ([`simulation/PHASE9.md`](simulation/PHASE9.md)) — the model used for the comparison. A closed economy with 19 systems, run under the fixed 3% land tax and under the budget-first rate.
- **Phase 8** — the older month-by-month model with 13 systems, workers, businesses, courts and insurers. Kept with its results and its known faults.
- **Checks against real data** — holdout predictions for 9 countries, the US top-1% wealth share, and the theory stages V1 to V9. Many targets are missed; `simulation/LANE-NOTES.md` lists them.
- **Sources** — every value has a fetched source or is labelled an assumption (`simulation/data/parameter_sources.csv`, `simulation/data/phase9_rules.csv`).

```
cd simulation
pip install -r requirements.txt
python3 run_checks.py             # all checks; exits non-zero if one fails
python3 regenerate_output.py      # writes every file in output/ again
```

Python 3.13 with NumPy, Matplotlib and PyYAML.

## Honest Status

**The written document is mature** — 5 sections covering ideology, law, implementation, critiques, and future ideas, plus an audiobook narration. The **simulation is under development**. It does not predict other countries better than a simple guess, it misses the concentration of wealth at the top, and several of its inputs are assumptions. It has found weak points in the model (adverse selection, court gridlock, retired people without income). Not ready for peer review.

---

## Related Repositories

- **[Business Plan](https://github.com/Reese000/Business-Plan)** — Practical CNC shop launch planning (operates at the personal business level, not the system governance level)
- **[Costs](https://github.com/Reese000/Costs)** — Business financial records (independent project; no direct overlap)

> **Note:** The word "costs" appears throughout this document in the economic/theoretical sense (transaction costs, cost of regulation, cost of insurance). This is **not** a reference to the separate `Costs` repository.

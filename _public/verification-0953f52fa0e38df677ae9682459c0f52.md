---
title: "Verification and reproducibility"
description: "What classical checks, circuit simulation, resource estimation, and formal artifacts establish."
---

Each chapter publishes working small examples, independent classical checks, executed notebooks, and explicit resource-model assumptions. Verification has distinct scopes; each article identifies what was actually executed and what remains outside its guarantee.

## Evidence levels

| Evidence | What it checks | Limit |
|:---|:---|:---|
| **Classical / analytic reference** | Closed-form probabilities, exact matrix exponentials, dense linear solves, exact diagonalization, or exhaustive enumeration | Covers the tested finite instances and stated tolerances |
| **Circuit simulation** | Exact statevector or sampled outcomes from an explicit elementary-gate circuit | Small-instance simulation does not demonstrate large-scale feasibility |
| **Resource calculation** | Decomposed logical counts and QDK `qdk.qre` / serialized Clifford+T surface-code models | Conditional on declared hardware noise, timing, synthesis, and scheduling assumptions |
| **Formal artifact** | A machine-checked theorem under explicit definitions and toolchain pin | Does not automatically verify an external Python generator, compiler, or hardware model |

## Reproducible code package and CI gates

The compact [public code package](assets/generated/openquantum-code.zip) bundles all Python implementations (`src/`), generator and verification scripts (`scripts/`), active executed notebooks (`notebooks/`), unit tests (`tests/`), and lightweight verified fixtures (including the frozen Grover surface-code baseline and Lean 4 C4 reference), with a complete SHA-256 manifest in `PROVENANCE.json` and no Git history.

Before publication, CI enforces:

1. **Algorithm & build unit tests (`pytest`):** independent numerical, algebraic, circuit-decomposition, and build-pipeline checks across all algorithm families.
2. **Frozen baseline preservation (`scripts/verify_frozen_baseline.py`):** recomputes all nine Pareto points of Grover's rotation-free 3-qubit baseline and fails if any physical quantity, failure budget, or circuit digest drifts.
3. **Executed notebooks & clean rendering (`scripts/check_site.py`):** requires every TOC notebook to have executed code cells with zero tracebacks, rejects KaTeX errors or raw unparsed `\(...\)` LaTeX leaks, checks all internal links and redirects, enforces zero local/worktree path leaks, and verifies static-site size budgets.

## Classical simulation

State-vector simulation (Qiskit `Statevector`) and exact dense linear algebra (NumPy/SciPy) serve as bounded verification tools for small instances, strictly separated from scalable circuit generators that materialize larger gate counts without exponential statevector memory.

## Lean and external formal developments

| Development | Proof environment | Integration status |
|:---|:---|:---|
| [SQIR / VOQC](https://github.com/inQWIRE/SQIR) | Coq / Rocq | External algorithm and circuit proofs (Grover, QPE, Shor); not reproduced in this repository |
| [QEDIA quantum formal verification](https://github.com/qedia/quantum-formal-verification) | Lean 4 | Research candidate; license and theorem-scope audit pending |

**Current local formal coverage: finite classical reference proofs only.** An original [Lean 4 source](assets/generated/optimization/formal/C4Reference.lean) (pinned to Lean `v4.34.0-rc2`, zero axioms) verifies the four-vertex cycle MaxCut objective across all 16 assignments, and a separate finite 2-bit classical ripple-adder reference accompanies Shor's arithmetic. Neither proof covers Python circuit generators, quantum state semantics, compilation, or physical fault tolerance.

## Portable saved-replay guides

Specialized cross-platform replay notes for selected recorded datasets are grouped below without cluttering the algorithm chapters:

- [Finite energy confidence](docs/reproduction/finite-energy-confidence.md)
- [Randomized Hamiltonian access replay](docs/reproduction/randomized-hamiltonian-access-portable.md)
- [Structured Dyson replay](docs/reproduction/structured-dyson.md)
- [Mirror subspace portable runner](docs/reproduction/mirror-subspace-portable.md)
- [Hamiltonian DQI fresh-packet verification](docs/reproduction/hamiltonian-dqi-fresh.md)
- [Continuous-search replay](docs/reproduction/continuous-search-portable.md)
- [Inverse-GQSP replay](docs/reproduction/gqsp-inverse-portable.md)
- [Hamiltonian-GQSP replay](docs/reproduction/gqsp-hamiltonian-portable.md)
- [Stochastic-QSP replay](docs/reproduction/stochastic-qsp-portable.md)

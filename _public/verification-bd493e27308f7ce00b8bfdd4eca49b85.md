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

## Lean 4 core primitives library and external formal developments

### Local Lean 4 formalization (`formal/` — `OpenQuantumFormal`)

This repository includes an original, self-contained **Lean 4** library (`formal/`, pinned to `leanprover/lean4:v4.34.0-rc2`, Core + `Std` only, zero Mathlib dependency, MIT license) that mechanically proves core algorithmic primitives symbolically for **arbitrary register width $n \in \mathbb{N}$** over the exact dyadic cyclotomic ring $D_8 = \mathbb{Z}[\zeta_8, \tfrac{1}{2}]$ and abstract commutative star-rings:

| Lean 4 Module (`formal/OpenQuantumFormal/`) | Mechanized Symbolic Theorems (Zero `sorry`, Zero Custom Axioms) |
|:---|:---|
| `Algebra/DyadicCyclotomic.lean` & `Algebra/Gates.lean` | Exact ring $D_8 = \mathbb{Z}[\zeta_8, \tfrac{1}{2}]$, $n$-qubit Clifford+$T$ gate involutions, Clifford conjugations ($HXH = Z$, $T^2 = S$, $XZ = -ZX$), and `evalCircuit_adjoint` |
| `Primitives/ReversibleArithmetic.lean` | Generic Bennett compute–copy–uncompute (`bennett_uncompute`, `bennett_circuit_uncompute`), arbitrary-$n$-bit Cuccaro `MAJ`/`UMA` adder (`cuccaro_maj_uma_correct`, `cuccaro_toffoli_count = 2*n`), arbitrary-$n$-bit comparator (`comparator_lt_correct`), arbitrary-width unary-iteration QROM (`qrom_unary_lookup_correct`), and exact **quantum-amplitude** Gidney $4$-$T$ temporary-AND + $0$-$T$ measurement-assisted $CZ$ phase theorem (`gidney_compute_and_quantum_exact`, `gidney_uncompute_and_measurement_exact`, exact branch probability $1/2$) |
| `Primitives/QueryFoundations.lean` | Arbitrary-$n$ Walsh–Hadamard transform (`applyHAll_eq_walshSum`), Deutsch–Jozsa constant/balanced theorems, Bernstein–Vazirani single-query exact recovery, Simon orthogonality & uniform $2^{-(n-1)}$ distribution, arbitrary-$2k$ Rötteler bent self-duality & exact hidden-shift recovery (`roettelerState k s = ket s`), and arbitrary-$n$ Kuwakado–Morii 3-round Feistel periodicity (`kuwakado_morii_feistel_period`) |
| `Primitives/BlockEncodingQubitization.lean` | Abstract-ring LCU `PREPARE`/`SELECT` zero-ancilla block & unitarity (`lcu_prepare_select_block`), Low–Chuang 2D invariant-subspace & $\forall k$ Chebyshev walk (`qubitization_two_dim_invariance`, `qubitization_chebyshev_pow`), QSP `SU(2)` normalization, degree bound, and definite parity (`qsp_unitarity_bound`, `qsp_definite_parity`), and GQSP unitarity with an explicit mixed-parity witness |
| `Primitives/FermionEncodings.lean` | Arbitrary-$M$ binary-symplectic Pauli commutation law (`pauli_commutation_law`) and unified $B \in GL_M(\mathbb{F}_2)$ Majorana & creation/annihilation CAR (`binary_basis_majorana_car`, `binary_basis_fermion_car`), instantiated for both Jordan–Wigner and Bravyi–Kitaev for all $M \in \mathbb{N}$ |
| `FaultTolerance/ErrorBudgets.lean` | Exact rational ordered field `Q`, decision-problem union bound (`decision_union_bound_sound`), 4-budget observable separation (`observable_four_budget_sound`), serial-vs-$P$-parallel iso-spacetime-volume conservation (`parallel_spacetime_conservation`), rotated surface-code monotonicity, and QDK PSSPC `computePatches` bounds (`computePatches 3 = 12`) |
| `Certificates/CircuitAudit.lean` | Concrete Python-cross-checked certificates (10-gate Gidney AND, 3-bit Cuccaro, Simon $n=3$, Keccak $\chi_3$ Feistel, 4-orbital BK, frozen Grover budget) and complete `#print axioms` audit across 54 declarations |

Reproduce the full kernel build, forbidden-token scan, Python gate-list correspondence check, and `#print axioms` audit locally (also enforced in CI via `.github/workflows/formal-verify.yml`):

```bash
python scripts/verify_lean_proofs.py
pytest tests/test_lean_formalization.py
```

Saved kernel receipts are published in [verification.json](assets/generated/formal-primitives/verification.json) and [axiom-audit.txt](assets/generated/formal-primitives/axiom-audit.txt). In addition, the legacy finite classical checks remain preserved untouched: [C4Reference.lean](assets/generated/optimization/formal/C4Reference.lean) (four-cycle MaxCut over `Fin 16`, zero axioms) and the finite 2-bit classical ripple-adder reference.

**Explicit scope boundary:** `OpenQuantumFormal` proves mathematical correctness of the abstract algebraic primitives and verified concrete gate lists, and cross-checks selected Python gate sequences against Lean definitions, but does **not** formally verify the full Python/Qiskit transpiler, OpenQASM 3 parser, continuous floating-point SciPy/QDK regression fits, or physical hardware noise models.

### External formal verification ecosystem

| Development | Proof environment | License & scope |
|:---|:---|:---|
| [formal-quantum-computation](https://github.com/google-deepmind/formal-quantum-computation) | Lean 4 (Mathlib) | Apache-2.0 — Quantum Hoare Logic with clean ancillas, Grover search (amplitude, early stopping, cost), and QFT |
| [QEDIA quantum formal verification](https://github.com/qedia/quantum-formal-verification) | Lean 4 (Mathlib) | Apache-2.0 — QHL+ triples for QFT/Inverse QFT, QPE, bounded RUS, and Hubbard-specific BK/LCU/QSP |
| [QECLean](https://github.com/QECLean/QECLean) | Lean 4 (Mathlib) | Apache-2.0 — Stabilizer/CSS codes, rotated surface codes, color codes, and bivariate-bicycle qLDPC distances |
| [Lean-QuantumInfo](https://github.com/Timeroot/Lean-QuantumInfo) | Lean 4 (Mathlib) | MIT — Finite-dimensional quantum channels, trace distance, fidelity, and entropy inequalities |
| [LeanQuantum](https://github.com/inQWIRE/LeanQuantum) & [SQIR / VOQC](https://github.com/inQWIRE/SQIR) | Lean 4 / Coq–Rocq | MIT — Coq/Rocq circuit proofs (Grover, QPE, Shor) and early Lean 4 matrix/gate foundations |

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

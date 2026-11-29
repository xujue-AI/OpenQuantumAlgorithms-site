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

### Phase 2: Mathlib4 continuous analytic formalization (`formal-analytic/` — `OpenQuantumAnalytic`)

Complementing the zero-Mathlib `formal/` library without slowing it down, a separate opt-in **Mathlib4** Lean 4 package (`formal-analytic/`, pinned to `leanprover/lean4:v4.36.0` + Mathlib4 `v4.36.0`, MIT license) mechanically proves continuous real/complex-analytic, operator-norm, and Diophantine theorems across six core algorithm families:

| Lean 4 Module (`formal-analytic/OpenQuantumAnalytic/`) | Mechanized Continuous Analytic Theorems (Zero `sorry`, Zero Custom Axioms) |
|:---|:---|
| `AmplitudeAmplification.lean` | Exact 2D Grover rotation (`grover_iterate_exact`, `grover_success_prob`), BBHT optimal lower bound $\sin^2((2k^*+1)\theta) \ge \cos^2\theta = 1 - a$ (`grover_bbht_optimal_lower_bound`), BHMT Theorem 12 error bounds $|\hat{a}-a| \le \frac{2\pi\sqrt{a(1-a)}}{M} + \frac{\pi^2}{M^2}$ and $\le \frac{\pi}{M} + \frac{\pi^2}{M^2}$ (`bhmt_theorem12_error_bound`, `bhmt_answer_independent_bound`), and exact frozen 3-qubit Grover probabilities (`1/8, 25/32, 121/128`) |
| `PhaseEstimation.lean` | Exact QPE grid hit & orthogonality (`qpe_exact_grid_hit`, `qpe_exact_grid_orthog`), closed-form Dirichlet kernel (`qpe_dirichlet_closed_form`), universal nearest-grid $4/\pi^2$ bound (`qpe_nearest_grid_ge_four_over_pi_sq`), universal two-adjacent-grid $8/\pi^2$ bound (`qpe_two_adjacent_ge_eight_over_pi_sq`), and Hadamard-test quadrature identity |
| `ShorAnalytic.lean` | Legendre's continued-fractions theorem (`legendre_continued_fraction`), denominator separation $1/N^2$ (`shor_precision_denominator_separation`), uniqueness of close rational, Shor $2^t \ge 2N^2$ precision recovery (`shor_precision_legendre_recovery`), $\gcd(a^{r/2}\pm 1, N)$ nontrivial-factor reduction (`shor_factoring_reduction`), and $N=15, 21$ certificates |
| `TrotterSuzuki.lean` | General complex Hilbert-space unitary evolution (`unitaryExp_isUnitary`, `norm_unitaryExp_le_one`), Childs et al. (2021) first-order Lie–Trotter commutator bound $\frac{t^2}{2r}\|[A,B]\|_{\mathrm{op}}$ (`trotter1_commutator_error_bound`, `trotter1_r_steps_bound`), second-order Strang/Suzuki-2 nested commutator bound $\frac{t^3}{r^2}(\frac{1}{12}\|[B,[B,A]]\|_{\mathrm{op}} + \frac{1}{24}\|[A,[A,B]]\|_{\mathrm{op}})$ (`strang2_nested_commutator_error_bound`, `strang2_r_steps_bound`), and observable $2\varepsilon$ bias bound (`observable_bias_le_two_state_error`) |
| `ContinuousQSVT.lean` | Continuous $\mathbb{C}$ QSP unitarity, degree/parity polynomial pair, and Chebyshev identity (`qspSeq_unitary`, `qsp_poly_pair_exists`, `chebyshev_cos_identity`), Gilyén–Su–Low–Wiebe QSVT singular-value polynomial transformation on Jordan 2D CS blocks (`qsvt_singular_value_transform`), and HHL spectral-inverse operator-norm error bound (`qsvt_spectral_inverse_opNorm_bound`) |
| `CarlemanODE.lean` | Bernoulli ODE global decay vs. exact finite-time blowup $t_* = \ln(R/(R-1))$ (`bernoulliSol_hasDerivAt`, `bernoulliSol_blowup_time`), exact order-$K$ Carleman ODE solution & Liu et al. (2021) exponential convergence $|u(t)-y_1^{(K)}(t)| \le \frac{u_0}{1-R} R^K$ (`carlemanY_hasDerivAt_step`, `carleman_exponential_convergence`, `carleman_order_sufficient`), exact 1D Dirichlet Poisson spectrum & $\cot^2(\frac{\pi}{2(N+1)})$ condition number (`dirichletLaplacian_mulVec_mode`, `dirichletLaplacian_cond_number`), and Hermitian wave-Hamiltonian squaring (`waveHamiltonian_sq`) |
| `AnalyticAudit.lean` | Complete `#print axioms` kernel audit across 56 continuous analytic theorems confirming strict dependence on standard Lean axioms only |

Reproduce the Phase 2 build, Python analytic bridge check, and `#print axioms` audit locally (enforced in CI via `.github/workflows/formal-analytic-verify.yml`):

```bash
cd formal-analytic && lake exe cache get && cd ..
python scripts/verify_lean_analytic.py
pytest tests/test_lean_analytic.py
```

Saved Phase 2 kernel receipts are published in [verification.json](assets/generated/formal-analytic/verification.json) and [axiom-audit.txt](assets/generated/formal-analytic/axiom-audit.txt).

**Explicit scope boundary:** Together, `OpenQuantumFormal` (Phase 1) and `OpenQuantumAnalytic` (Phase 2) mechanically prove the abstract discrete-circuit and continuous-analytic theorems underlying the handbook, and cross-check concrete Python gate lists and constants against Lean certificates, but do **not** formally verify the full Python/Qiskit transpiler, OpenQASM 3 parser, IEEE-754 floating-point implementations, QDK PSSPC regression fits, or physical hardware noise models.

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

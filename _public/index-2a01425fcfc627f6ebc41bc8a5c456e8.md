---
title: "Quantum algorithms, end to end"
description: "Quantum circuit examples, independent classical checks, and fault-tolerant resource estimates across primitives, applications, and co-design."
---

:::{div}
:class: hero

Quantum algorithm implementations

## Circuits, checks, and fault-tolerant resources

Inspect working elementary-gate circuits, compare against independent classical solvers, and reproduce surface-code resource estimates with explicit input, synthesis, and hardware assumptions.

**[Start with Query Foundations](algorithms/query-foundations.md)** · **[Explore Grover's Search](algorithms/grover.md)** · [Read the roadmap](roadmap.md)
:::

This handbook uses *Quantum Algorithms: A Survey of Applications and End-to-end Complexities* (Dalzell et al., Cambridge University Press, 2025) as its organizing map {cite:p}`survey2025`. Every explanation, circuit implementation, figure, and interactive explorer here is original; primary papers and upstream open-source packages are cited directly in each chapter.

:::{note} Handbook scope and scientific contract

Every implemented chapter supplies an explicit input/output contract, elementary-gate circuits without opaque oracle shortcuts, bounded deterministic verification against an independent classical or analytic answer, an executed companion notebook, and resource accounting that explicitly separates algorithmic error, rotation synthesis, sampling confidence, and physical fault budgets. Where a small benchmark fails a target or hits a hardware budget limit, those outcomes remain visible in the chapter.
:::

## How the handbook is organized

The table of contents follows a **three-part textbook structure**:

1. **Part I — Algorithmic Primitives:** [Query foundations](algorithms/query-foundations.md) (Deutsch–Jozsa, Bernstein–Vazirani, Simon, element distinctness), [Grover & amplitude amplification](algorithms/grover.md), [QFT & phase estimation](algorithms/qft-qpe.md), [amplitude estimation & counting](algorithms/amplitude-estimation.md), [block encoding, LCU, QSP & QSVT](algorithms/primitives/block-encoding-qsvt.md), [state preparation & quantum memory](algorithms/optimization/quantum-memory.md), [reversible arithmetic](algorithms/primitives/reversible-arithmetic.md), and [quantum walks](algorithms/quantum-walks.md).
2. **Part II — Quantum Applications:** [Quantum simulation](algorithms/quantum-simulation.md) (Hamiltonian dynamics, open-system Lindblad/GKSL dynamics, Gibbs/thermal/ground-state preparation), [chemistry & materials](algorithms/energy-estimation.md) (H₂ Pauli/qubitization, Jordan–Wigner/Bravyi–Kitaev, Fermi–Hubbard), [linear systems & differential equations](algorithms/linear-systems.md) (HHL, QSVT, Poisson/Heat PDEs, Carleman nonlinear ODEs), [optimization](algorithms/optimization.md) (QAOA, VQE, adiabatic, DQI/HDQI/OPI, ADMM, convex/MWU-SDP & Jordan gradients), [cryptography](algorithms/shor.md) (Shor, Regev/Fibonacci, shared-lookup EH, DLP, toy ECDLP, symmetric Feistel–Grover), [quantitative finance](algorithms/finance.md) (option pricing & VaR), and [quantum machine learning & TDA](algorithms/qml-tda.md) (quantum kernels, Tang dequantization audit, Betti numbers).
3. **Part III — Fault-Tolerant Architecture & Co-Design:** [Surface-code architecture & magic-state factories](algorithms/fault-tolerance/surface-code-architecture.md), [gate synthesis & error budgets](algorithms/fault-tolerance/synthesis-and-budgets.md), and [matched co-design comparisons](algorithms/fault-tolerance/codesign-comparisons.md) anchored to the frozen Grover surface-code baseline.

Supporting primers live in the appendices: [quantum physics](appendices/quantum-physics.md), [mathematics](appendices/mathematics.md), [learning resources](references/learning-resources.md), and [verification & reproducibility](verification.md).

## What each chapter provides

::::{div}
:class: feature-grid

:::{div}
:class: feature-card

### Understand the problem
An explicit input/output contract, access model, accuracy and confidence requirements, and a comparable classical baseline.
:::

:::{div}
:class: feature-card

### Inspect the circuit
Small reproducible elementary-gate circuits, an executed downloadable notebook, interactive browser explorers, and a separate scalable generator.
:::

:::{div}
:class: feature-card

### Account for the resources
Decomposed logical gate counts, rotation synthesis assumptions, repetition budgets, and physical qubits/runtime under a named fault-tolerant model.
:::

:::{div}
:class: feature-card

### Verify the evidence
Independent classical/analytic checks, open-source unit tests, and scoped formal artifacts where a verified proof build exists.
:::
::::

## Complete coverage map

| Part | Domain | Implemented scope | Key limits & disclosures |
|:---|:---|:---|:---|
| **I** | [Query foundations](algorithms/query-foundations.md) | Deutsch–Jozsa, Bernstein–Vazirani, Simon (GF(2) + QDK), Rötteler bent hidden shift, Ambainis $J(4,2)$ Element Distinctness walk | Oracle separation model; classical GF(2) elimination excluded from quantum clock |
| **I** | [Search & amplification](algorithms/grover.md) | Grover search, fixed-point YLC, exact BHMT, reversible CNF SAT search | Known-target equality baseline is illustrative; SAT search retains failed trials |
| **I** | [QFT & phase estimation](algorithms/qft-qpe.md) | Textbook/approximate QFT, feedback, Hadamard, Bayesian, robust, windowed, DPSS/MPS, QCELS, QMEGS, Spectral CDF, randomized access | Clearly separates parallel PSSPC vs. serialized Ross–Selinger physical models and sign conventions |
| **I** | [Amplitude estimation](algorithms/amplitude-estimation.md) | Coherent QAE, branch-adaptive IQAE, pooled IQAE, CNF quantum counting | Input loading and predicate synthesis charged explicitly |
| **I** | [Primitives & walks](algorithms/primitives/block-encoding-qsvt.md) | End-to-end [Block Encoding/Qubitization/QSVT/GQSP](algorithms/primitives/block-encoding-qsvt.md) (+ QDK), [Data Loading/QRAM](algorithms/optimization/quantum-memory.md), [Draper/Cuccaro/Gidney Arithmetic & QROM](algorithms/primitives/reversible-arithmetic.md) (+ 8-bit QDK shootout), and [Quantum Walks](algorithms/quantum-walks.md) | Standard-circuit QRAM is $O(K\log K)$, not unit-cost hardware memory; Gidney dynamic feedforward vs. static PSSPC noted |
| **II** | [Quantum simulation](algorithms/quantum-simulation.md) | Suzuki/CPF4/qDRIFT/MPF, LCU/word-Taylor, QSP/GQSP/stochastic QSP, Dyson/hybrids, GKSL/Lindblad, coherent/KMS/bath Gibbs, DB-QITE/QDP/MCITE | Finite bounded circuits and conditional surface-code models; no universal mixing or hardware guarantee |
| **II** | [Chemistry & materials](algorithms/energy-estimation.md) | H₂ Pauli QPE & qubitization, mirror subspace, [JW vs. BK, Fermi–Hubbard $S_2$ & 8q QPE, runnable $\mathrm{H}_4$ Double Factorization](algorithms/energy-estimation/chemistry-materials.md) | Small exact benchmarks separated from cited FeMoco/material literature counts |
| **II** | [Linear systems & PDEs](algorithms/linear-systems.md) | HHL, QSVT/reciprocal/non-Hermitian/matrix-input, Neumann LCU, [1D Poisson/Heat/Unitary Wave PDEs, BPX preconditioning & Carleman ODEs](algorithms/linear-systems/differential-equations.md) | Explicit Aaronson caveats, $\kappa=O(N^2)$ vs. BPX $O(1)$, unitary $g(T)=1$ vs. Heat decay, Carleman $R<1$ vs. $R>1$ blowup |
| **II** | [Optimization](algorithms/optimization.md) | QAOA, VQE, finite-shot studies, adiabatic, extremum finding, DQI/HDQI/OPI, quantum ADMM, stochastic oracles, [Jordan/GAW $m=2$ gradients, MWU-SDP & QIPM central-path audit](algorithms/optimization/convex-sdp-gradients.md) | Heuristic misses, infeasible regimes, and $\kappa(\mu)=\Theta(1/\mu)$ QIPM blowup preserved openly |
| **II** | [Cryptography](algorithms/shor.md) | Shor, ripple/measured-AND/windowed/shared-lookup EH, Regev/Fibonacci, [DLP, toy ECDLP, Feistel–Grover, Kuwakado–Morii 3-round Feistel Simon & LLL/LWE/BKZ](algorithms/cryptography/beyond-factoring.md) | Small checked moduli and toy ciphers separated from full 2048-bit RSA / 256-bit ECC / AES-128 / ML-KEM literature costs |
| **II** | [Quantitative finance](algorithms/finance.md) | Gray-code log-normal loader, $O(n)$ piecewise-linear payoff, VaR/CVaR, Coherent QAE vs. IQAE (+ matched QDK shootout) | Separates bin discretization, tail truncation, and compiled QAE/IQAE overhead vs. classical Monte Carlo |
| **II** | [QML & TDA](algorithms/qml-tda.md) | ZZ kernels + shot noise, Tang/FKV audit, LMR qPCA fractional-SWAP, Barren Plateau $2^{-n}$ decay, 3- & 4-vertex/$S^2$ Laplacian TDA | Honest comparison with classical RBF/FKV; highlights state-preparation, barren-plateau, and spectral-gap bottlenecks |
| **III** | [Fault-tolerant co-design](algorithms/fault-tolerance/codesign-comparisons.md) | [Surface-code architecture & QDK factory scaling](algorithms/fault-tolerance/surface-code-architecture.md), [verified `gridsynth_rz` synthesis & 4-budget calculator](algorithms/fault-tolerance/synthesis-and-budgets.md), [matched Grover & 10-workload cross-domain QDK Pareto landscape](algorithms/fault-tolerance/codesign-comparisons.md) | Anchored to the frozen Grover baseline; parametric qLDPC/cultivation sensitivity strictly separated from native QDK sweeps |

## Run locally or in the browser

Six interactive browser explorers run directly on GitHub Pages without a server: [Grover search](algorithms/grover.md#interactive-exploration), [phase estimation](algorithms/qft-qpe.md), [QSP/QSVT polynomials](algorithms/simulation/qsp.md#explorer-qsp), [Trotter–Suzuki vs. qDRIFT](algorithms/hamiltonian-simulation.md#explorer-trotter), [option pricing & AE](algorithms/finance.md#explorer-finance), and [surface-code Pareto scaling](algorithms/fault-tolerance/surface-code-architecture.md#explorer-surface-code).

Download the compact [public Python package, active notebooks, and tests](assets/generated/openquantum-code.zip) alongside the [pinned Python 3.12 environment](requirements-lock.txt) to reproduce examples locally:

```bash
python -m pip install -r requirements-lock.txt
```

Original code and documentation are published under the [MIT license](LICENSE); upstream package credits and versions are recorded in each chapter and in `SOURCES.md`.

## References

```{bibliography}
```

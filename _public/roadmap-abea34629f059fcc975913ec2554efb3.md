---
title: "Roadmap"
description: "Three-part textbook architecture, chapter completion criteria, and future extensions."
---

This handbook grows by connecting textbook quantum algorithms to concrete elementary-gate circuits, independent classical verification, and explicit fault-tolerant resource estimates. Dalzell et al. {cite:p}`survey2025` organizes the domain map across primitives, applications, and fault-tolerant architecture.

## Current textbook coverage

All three parts of the handbook now have bounded, executed implementations, independent classical/analytic verification, executed Jupyter notebooks, and explicit logical/physical resource accounting:

| Part | Chapters implemented | Next scientific frontiers |
|:---|:---|:---|
| **Part I: Primitives** | Query foundations (DJ, BV, Simon, Rötteler hidden shift, Ambainis $J(4,2)$ walk), Grover/fixed-point/exact/SAT search, QFT & 20+ QPE methods + **unified 5-method matched QPE shootout on 4-qubit $\mathrm{H}_2$**, coherent/adaptive AE & CNF counting, end-to-end Block Encoding/Qubitization/QSVT/GQSP, QRAM/data loading, Draper/Cuccaro/Gidney reversible arithmetic, unary-iteration QROM & **circuit-level clean/dirty SelectSwap QROM**, coined/continuous/Szegedy quantum walks | Higher-precision multi-qubit QSVT polynomial synthesis benchmarks; circuit-level QRAM bucket-brigade noise resilience |
| **Part II: Applications** | Hamiltonian dynamics (Suzuki, CPF4, qDRIFT, MPF, word-Taylor, QSP, GQSP, Dyson, hybrids), open-system GKSL/Lindblad, Gibbs/thermal/ITE/QDP, Chemistry & Materials (H₂, JW/BK, Fermi–Hubbard $S_2$ & QPE, $\mathrm{H}_4$ Double Factorization & **$\mathrm{H}_4$–$\mathrm{H}_{10}$ THC factorization and circuit component study**), Linear Systems & PDEs (HHL, QSVT, Neumann, Poisson/Heat/Unitary Wave PDEs, BPX preconditioning, Carleman ODEs & **2D viscous Burgers Carleman fluid benchmark + 5q SVD circuit**), Optimization (QAOA, VQE, adiabatic, DQI/HDQI/OPI + **scalable Hamming & BCH $\ell=2$ algebraic coherent DQI decoders to $m=63$**, ADMM, Jordan/GAW $m=2$ gradients, MWU-SDP, QIPM central-path audit), Cryptography (Shor, Regev/Fibonacci, shared-lookup EH, DLP, toy ECDLP, **Renes–Costello–Batina projective EC point-addition generator**, Feistel–Grover, Kuwakado–Morii 3-round Feistel Simon, LLL/LWE/BKZ), Quantitative Finance (option pricing, $O(n)$ piecewise-linear payoff, VaR/CVaR, QAE vs. IQAE), QML & TDA (ZZ kernels, Tang dequantization, LMR qPCA, Barren Plateau decay, 3- & 4-vertex/$S^2$ Betti TDA) | Higher-weight ($\ell \ge 3$) Berlekamp–Massey coherent DQI decoders; 3D Navier–Stokes / turbulent Carleman stability bounds; windowed Montgomery EC scalar multiplication |
| **Part III: Fault-Tolerant Co-Design** | Surface-code architecture, QDK PSSPC/factory scaling & **finite rotated surface-code Z-memory decoder experiment ($d=3,5$)**, verified `gridsynth_rz` rotation synthesis & 4-budget spacetime calculator, matched co-design comparisons anchored to the frozen Grover baseline, 10-workload cross-domain QDK Pareto landscape, & **compositional SymbolicBloq call-graph counts validated bit-for-bit against 19 compiled circuits** | Bivariate-bicycle qLDPC circuit-level BP-OSD decoder simulations; full spacetime lattice-surgery routing compilers |

## Chapter completion criteria

The [frontier benchmarks notebook](notebooks/frontier_benchmarks.ipynb) runs the eight new examples and gives the parameters for replay and scaling. Where a study validates only a circuit component or a logical cost model, its result is labeled accordingly.

Every implemented chapter adheres to an eight-point contract:

1. **Task & access contract:** precise input representation, output observable or distribution, accuracy, and success criterion.
2. **Explicit elementary circuits:** small circuit generated from the same code path used for larger sizes, with zero opaque matrix or oracle shortcuts.
3. **Executable companion:** executed Jupyter notebook and parameterized Python entry point in the locked Python 3.12 environment.
4. **Independent classical check:** exact analytic formula, dense matrix exponential, classical linear solve, exact diagonalization, or brute-force reference.
5. **End-to-end logical accounting:** preparation, oracle/reversible arithmetic, uncomputation, repetitions, and readout included explicitly.
6. **Fault-tolerant resource model:** named code, hardware timings, synthesis model, failure budget, and Pareto frontier (or prominent disclosure of excluded layers).
7. **Attribution & licenses:** primary papers, upstream software packages, pinned versions, and licenses recorded cleanly.
8. **Honest scope limits:** classical shortcuts, heuristic misses, infeasible hardware regimes, and unproved asymptotic premises disclosed visibly.

## Frozen baseline before co-design

The [frozen three-qubit Grover surface-code report](algorithms/grover.md#end-to-end-resource-analysis) remains the immutable comparison anchor. Co-design studies in [Part III](algorithms/fault-tolerance/codesign-comparisons.md) preserve the exact task, precision, success budget, and circuit digest while varying physical error rates, gate timings, magic-state factories, or parametric code assumptions—reporting both resource changes and every extra assumption required.

See [verification and reproducibility](verification.md) for evidence levels and formal-artifact scope.

## References

```{bibliography}
```

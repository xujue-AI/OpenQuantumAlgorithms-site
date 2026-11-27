---
title: "Roadmap"
description: "Three-part textbook architecture, chapter completion criteria, and future extensions."
---

This handbook grows by connecting textbook quantum algorithms to concrete elementary-gate circuits, independent classical verification, and explicit fault-tolerant resource estimates. Dalzell et al. {cite:p}`survey2025` organizes the domain map across primitives, applications, and fault-tolerant architecture.

## Current textbook coverage

All three parts of the handbook now have bounded, executed implementations, independent classical/analytic verification, executed Jupyter notebooks, and explicit logical/physical resource accounting:

| Part | Chapters implemented | Next scientific frontiers |
|:---|:---|:---|
| **Part I: Primitives** | Query foundations (DJ, BV, Simon), Grover/fixed-point/exact/SAT search, QFT & 20+ QPE methods, coherent/adaptive AE & CNF counting, Block Encoding/LCU/QSP/QSVT, QRAM/data loading, reversible arithmetic, coined/continuous/Szegedy quantum walks | Unified matched QPE comparison on a single interacting 4-qubit chemistry Hamiltonian; full circuit-level QROM SelectSwap generator |
| **Part II: Applications** | Hamiltonian dynamics (Suzuki, CPF4, qDRIFT, MPF, word-Taylor, QSP, GQSP, Dyson, hybrids), open-system GKSL/Lindblad, Gibbs/thermal/ITE/QDP, Chemistry & Materials (H₂, JW/BK, Fermi–Hubbard), Linear Systems & PDEs (HHL, QSVT, Neumann, Poisson/Heat PDEs, Carleman ODEs), Optimization (QAOA, VQE, adiabatic, DQI/HDQI/OPI, ADMM, Jordan gradients & MWU-SDP), Cryptography (Shor, Regev/Fibonacci, shared-lookup EH, DLP, toy ECDLP, Feistel–Grover), Quantitative Finance (option pricing & VaR), QML & TDA (ZZ kernels, Tang dequantization, Betti numbers) | Double-factorized / THC molecular circuit generator beyond 4 qubits; multi-dimensional nonlinear PDE / fluid benchmarks; larger-scale coherent DQI decoders; projective elliptic-curve point-addition generator |
| **Part III: Fault-Tolerant Co-Design** | Surface-code architecture & magic-state factories, gate synthesis & error budgets, matched co-design comparisons anchored to the frozen Grover baseline (error-rate, hardware-timing, distillation/cultivation, and parametric qLDPC sensitivity) | Circuit-level Stim/Sinter/PyMatching decoder memory experiments; Qualtran compositional symbolic counts validated against compiled small circuits |

## Chapter completion criteria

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

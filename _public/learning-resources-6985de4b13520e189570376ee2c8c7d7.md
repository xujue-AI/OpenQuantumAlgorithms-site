---
title: "Learning resources by algorithm"
description: "Topic-specific lectures, primary papers and implementation references for the book's algorithm chapters."
---

Start with a lecture for intuition, then compare the implementation reference
with the small circuit in the corresponding chapter. Follow this book's locked
environment for its notebooks and each external tutorial's own environment for
its examples.

(learning-query)=
## Query foundations

- **Textbook chapter:** Nielsen & Chuang, *Quantum Computation and Quantum Information*, Chapter 1 & 6, and Dalzell et al. (2025), Chapter 2 (*Query Complexity*). Pair with [Query foundations](../algorithms/query-foundations.md) for Deutsch–Jozsa, Bernstein–Vazirani, and Simon's algorithm.

(learning-grover)=
## Grover and amplitude amplification

- **Video:** [Grover's algorithm](https://www.youtube.com/watch?v=hnpjC8WQVrQ),
  Qiskit's *Understanding Quantum Information & Computation*, Lesson 08.
  A companion to the geometric intuition and phase-oracle discussion in
  [Grover search](../algorithms/grover.md).
- **Code:** [Qiskit's Grover operator](https://raw.githubusercontent.com/Qiskit/qiskit/2.6.2/qiskit/circuit/library/grover_operator.py).
  Compare its oracle, state preparation and reflection conventions with the
  book's explicitly constructed circuit.

(learning-amplitude-estimation)=
## Amplitude estimation

- **Interfaces:** Qiskit Algorithms 0.4.0 documents
  [canonical amplitude estimation](https://qiskit-community.github.io/qiskit-algorithms/stubs/qiskit_algorithms.AmplitudeEstimation.html)
  and [iterative amplitude estimation](https://qiskit-community.github.io/qiskit-algorithms/stubs/qiskit_algorithms.IterativeAmplitudeEstimation.html).
  Use these to compare the input and confidence contracts of the variants in
  [amplitude estimation](../algorithms/amplitude-estimation.md).
- **Primary reference:** Brassard, Høyer, Mosca and Tapp,
  [Quantum Amplitude Amplification and Estimation](https://doi.org/10.1090/conm/305/05215).
  Read the original oracle and output assumptions alongside the chapter's
  repetition and readout analysis.

(learning-qft-qpe)=
## QFT and phase estimation

- **Video:** [Phase estimation and factoring](https://www.youtube.com/watch?v=4nT0BTUxhJY),
  Qiskit's *Understanding Quantum Information & Computation*, Lesson 07.
  This is the lecture already linked from [QFT and QPE](../algorithms/qft-qpe.md).
- **Code:** [Qiskit's phase-estimation implementation](https://raw.githubusercontent.com/Qiskit/qiskit/2.6.2/qiskit/circuit/library/phase_estimation.py).
  Inspect the controlled-unitary and inverse-QFT interfaces, including the
  version's API deprecation notes.

(learning-shor)=
## Shor and factoring variants

- The [phase-estimation lecture above](#learning-qft-qpe) also introduces
  factoring. Use it before the arithmetic and classical recovery sections of
  [Shor's algorithm](../algorithms/shor.md).
- **Variant video:** [An efficient quantum factoring algorithm](https://simons.berkeley.edu/events/efficient-quantum-factoring-algorithm-quantum-colloquium),
  hosted by the Simons Institute. A follow-up for the Regev-family discussion.
- **Formal code:** [SQIR's Shor formalization](https://github.com/inQWIRE/SQIR/tree/main/examples/shor)
  contains Coq/Rocq definitions, resource lemmas and an extracted implementation.
  Its README explains the theorem statements, simulator setup and extraction
  caveats. Each book chapter separately states its locally reproduced coverage.

(learning-product-formulas)=
## Product-formula Hamiltonian simulation

- **Video:** [A theory of Trotter error](https://simons.berkeley.edu/events/theory-trotter-error),
  hosted by the Simons Institute. Use it when moving from a fixed small circuit
  to the error and commutator discussion in
  [Hamiltonian dynamics](../algorithms/hamiltonian-simulation.md).
- **Code:** [Qiskit's Suzuki–Trotter implementation](https://raw.githubusercontent.com/Qiskit/qiskit/2.6.2/qiskit/synthesis/evolution/suzuki_trotter.py)
  gives a concrete product-formula synthesis reference. The book records its
  own term access, complete circuits and matched resource assumptions.

(learning-lcu-qsp)=
## LCU, QSP and polynomial transformations

- **Video:** [LCU and QSP primitives](https://simons.berkeley.edu/talks/recent-algorithmic-primitives-linear-combination-unitaries-quantum-signal-processing),
  hosted by the Simons Institute. A useful bridge between PREPARE/SELECT access
  and the polynomial-transform viewpoint in [QSP](../algorithms/simulation/qsp.md).
- **Phase-construction video:** [Optimization for QSP phases](https://simons.berkeley.edu/talks/optimization-based-approach-quantum-signal-processing-its-energy-landscape).
  Use it alongside the book's classical phase-generation discussion.
- **Tutorial paper:** Martyn, Rossi, Tan and Chuang,
  [Grand Unification of Quantum Algorithms](https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.2.040203),
  connects polynomial transformations with several application algorithms.
- **Implementation reference:** [pyqsp's inspected source revision](https://github.com/ichuang/pyqsp/tree/9ef75f0799e162aa8c96cf452e0c21164b73a413)
  provides classical phase-solving examples under the MIT license. Its
  environment and conventions should be checked before reusing a phase list.

(learning-linear-systems)=
## Linear systems and QSVT

- **Video:** [Quantum linear algebra](https://simons.berkeley.edu/events/quantum-linear-algebra-near-optimal-complexities),
  hosted by the Simons Institute. Pair it with the input/output and readout
  discussion in [linear systems](../algorithms/linear-systems.md).
- **Tutorial:** [Intro to QSVT](https://pennylane.ai/demos/tutorial_intro_qsvt)
  develops the block-encoding and polynomial-circuit viewpoint using PennyLane.
  The tutorial paper in the preceding section is a complementary reference.

(learning-open-systems)=
## Open-system simulation

- **Video:** [Lindblad simulation](https://simons.berkeley.edu/talks/xiantao-li-penn-state-2024-10-22),
  Xiantao Li, Simons Institute. The talk connects Kraus-map and
  Stinespring-dilation constructions; read it alongside
  [open-system simulation](../algorithms/simulation/open-systems.md).

(learning-thermal)=
## Gibbs and thermal preparation

- **Introductory video:** [Gibbs-sampler ingredients](https://simons.berkeley.edu/talks/sandy-irani-uc-irvine-2024-10-21),
  Sandy Irani, Simons Institute. It introduces the Markov-chain, Lindbladian
  and phase-estimation ingredients of
  [Gibbs preparation](../algorithms/simulation/gibbs-preparation.md).
- **Method video:** [Exactly detailed-balanced Gibbs dynamics](https://simons.berkeley.edu/talks/andras-gilyen-alfred-renyi-institute-mathematics-2024-10-21),
  András Gilyén, Simons Institute. An algorithm-focused companion to the
  detailed-balance method.
- **Recent primary methods:**
  [Efficient quantum thermal simulation](https://www.nature.com/articles/s41586-025-09583-x)
  and [reusable-bath thermal and ground-state preparation](https://www.nature.com/articles/s41567-026-03389-y).
  Their access, temperature and mixing assumptions belong with each method's
  resource analysis.

(learning-optimization)=
## Optimization and DQI

- **QAOA tutorial:** [QAOA for MaxCut](https://pennylane.ai/demos/tutorial_qaoa_maxcut)
  gives a PennyLane cost/mixer example. Compare its conventions with the
  [book's QAOA circuit](../algorithms/optimization/qaoa.md).
- **DQI video:** [Jordan's DQI colloquium](https://simons.berkeley.edu/events/optimization-decoded-quantum-interferometry-quantum-colloquium)
  introduces the Fourier-to-decoding idea and structured optimization setting.
- **Primary paper and author archive:**
  [Optimization by decoded quantum interferometry](https://www.nature.com/articles/s41586-025-09527-5)
  and its [versioned supporting material](https://zenodo.org/records/16741169).
  The Zenodo record declares an MIT-licensed code/data archive. The book's
  [DQI examples](../algorithms/optimization/dqi.md) state their own execution
  and resource scope.
- **Convex optimization & gradients:** Jordan's [Fast Quantum Algorithm for Numerical Gradient Estimation](https://doi.org/10.1103/PhysRevLett.95.050501) and Brandão & Svore's [Quantum Speed-ups for Solving Semidefinite Programs](https://doi.org/10.1109/FOCS.2017.45) frame [Convex, SDP & gradient optimization](../algorithms/optimization/convex-sdp-gradients.md).

(learning-new-domains)=
## Differential equations, cryptography, chemistry, finance, QML & co-design

- **Differential equations:** Liu et al., [Efficient quantum algorithm for dissipative nonlinear differential equations](https://doi.org/10.1073/pnas.2026805118) (Carleman linearization) and Dalzell et al. (2025) accompany [Differential equations & fluid dynamics](../algorithms/linear-systems/differential-equations.md).
- **Cryptography beyond factoring:** Roetteler et al., [Quantum Resource Estimates for Computing Elliptic Curve Discrete Logarithms](https://doi.org/10.1007/978-3-319-70697-9_9), Jaques et al. (Grover on AES), and NIST Post-Quantum Cryptography standards (FIPS 203/204/205) accompany [Cryptography beyond factoring](../algorithms/cryptography/beyond-factoring.md).
- **Chemistry & materials:** McArdle et al., [Quantum computational chemistry](https://doi.org/10.1103/RevModPhys.92.015003), and Lee et al. (tensor hypercontraction) accompany [Chemistry & materials](../algorithms/energy-estimation/chemistry-materials.md).
- **Quantitative finance:** Stamatopoulos et al., [Option Pricing using Quantum Computers](https://doi.org/10.22331/q-2020-07-06-291), and Chakrabarti et al., [A Threshold for Quantum Advantage in Derivative Pricing](https://doi.org/10.22331/q-2021-06-01-463), accompany [Quantitative finance](../algorithms/finance.md).
- **QML & TDA:** Havlíček et al., [Supervised learning with quantum-enhanced feature spaces](https://doi.org/10.1038/s41586-019-0980-2), Tang, [A quantum-inspired classical algorithm for recommendation systems](https://doi.org/10.1145/3313276.3316310), and Lloyd, Garnerone & Zanardi (TDA) accompany [Quantum machine learning & TDA](../algorithms/qml-tda.md).
- **Fault-tolerant architecture & co-design:** Litinski, [A Game of Surface Codes](https://doi.org/10.22331/q-2019-03-05-128), Beverland et al. (QDK resource estimation methodology), Gidney, Shutty & Jones (magic-state cultivation), and Bravyi et al. (bivariate-bicycle qLDPC codes) accompany [Part III: Fault-tolerant co-design](../algorithms/fault-tolerance/codesign-comparisons.md).

(learning-software)=
## Software versions and reuse

The book's circuit environment pins [Qiskit 2.6.2](https://github.com/Qiskit/qiskit)
(Apache-2.0) and the local [QDK resource estimator 1.34.0](https://github.com/microsoft/qdk)
(MIT). The API links above identify their own versions. External tutorials,
phase solvers and proof repositories are learning or reuse references; each
algorithm chapter credits the components actually used in its implementation.

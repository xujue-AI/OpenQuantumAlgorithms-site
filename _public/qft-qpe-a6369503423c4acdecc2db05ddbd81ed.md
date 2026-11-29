---
title: "Fourier transform and phase estimation"
description: "Explicit exact and approximate Fourier circuits, textbook, feedback and windowed phase estimation, and conditional resource scaling."
downloads:
  - file: ../notebooks/qft_qpe.ipynb
    title: "Executable QFT and QPE notebook"
  - file: ../assets/generated/openquantum-code.zip
    title: "Python implementations and tests"
---

## Motivation and intuition

Many quantum tasks encode the answer in an eigenphase: an energy in Hamiltonian evolution, an order in modular arithmetic, or a probability in amplitude amplification. A phase is not directly visible in a computational-basis measurement. Phase estimation uses controlled evolution and interference to turn it into a classical binary record {cite:p}`prim_qpe_1998`.

The quantum Fourier transform (QFT) combines the phases carried by a register. Phase estimation first prepares a superposition of different evolution lengths, then applies an inverse QFT so that matching phases add and mismatching phases cancel. QFT produces a quantum state; it does not return every entry of a classical Fourier transform in one measurement. This chapter supplies reusable components for the survey's applications {cite:p}`survey2025`.

:::{note} Implemented scope

Exact and truncated QFT, textbook QPE, one-ancilla feedback QPE, [fresh-preparation Hadamard phase estimation](qft-qpe/hadamard.md), [circular-grid Bayesian inference](qft-qpe/bayesian.md) and [bounded-bias robust inference](qft-qpe/robust.md) have explicit circuits and independent small-instance checks. The Bayesian companion retains eight prescribed ideal-model transcripts; its credible grid-cell arcs do not supply a uniform confidence certificate or physical estimate. Robust inference supplies a conservative conditional guarantee under its independent-Bernoulli/additive-bias promise; experimental calibration and physical costing remain planned. Five static-QPE surface-code projections are computed under the audited conditional mean-fit model. A separate [matched three/four-bit feedback comparison](qft-qpe/iterative.md#matched-complete-task-and-common-feedback-schedule) costs actual synthesized corrections, every branch's common reserved schedule and the final classical median under a declared surface-code scenario. Eigenstate preparation for an arbitrary application and certified rotation synthesis remain application responsibilities. No integrated Lean proof is supplied.
:::

The [Hamiltonian-access companion](qft-qpe/hamiltonian-access.md) includes the
15 tiny two-spin access checks and a separate complete six-bit, 41-round,
two-group energy-output study for the same Hamiltonian and four-wire H₂.
Actual full sources, retained-target output laws, decoder checks and finite
error/failure accounting are supplied. The fixed studies use cached matrices
of actual gate definitions; complete primitive replay, native synthesis and
physical costing retain their stated limits.

The [windowed-QPE companion](qft-qpe/windowed.md) constructs uniform, sine and
Kaiser clocks with explicit preparation gates, literal controlled access and
independent finite-Fourier checks. Its confidence and size accounting retain
the window realization and fresh-trial assumptions. The saved surface-code
projections price the measured body only; initial resets and classical
controller work remain excluded from those physical results.

## Fundamental algorithm and task contract

For $N=2^m$, our positive-sign QFT convention is

$$
F_N\lvert x\rangle=\frac{1}{\sqrt N}\sum_{y=0}^{N-1}e^{2\pi ixy/N}\lvert y\rangle.
$$

The circuit uses $m$ Hadamards, $m(m-1)/2$ controlled-phase gates and $\lfloor m/2\rfloor$ swaps. Wire `q[0]` is the least-significant bit. Swaps are included, so the matrix is the expression above rather than a bit-reversed variant. The inverse reverses the gate order and the phase signs.

QPE accepts an explicit $n$-qubit circuit $U$ and an explicit preparation circuit for an eigenstate

$$
U\lvert\psi\rangle=e^{2\pi i\phi}\lvert\psi\rangle,\qquad 0\leq\phi<1.
$$

It prepares $m$ phase qubits with Hadamards, applies controlled $U^{2^j}$ from phase wire $j$, applies $F_N^\dagger$ and measures those $m$ wires. The decoded integer $y$ estimates $\phi$ by $y/N$. Our generator constructs each power from **$2^j$ complete controlled calls to the supplied $U$**; no power or dense matrix is treated as a free oracle. A supplied global phase becomes a conditional phase and is retained.

For an eigenstate, the independent reference distribution is

$$
P(y)=\frac{1}{N^2}\left|\sum_{k=0}^{N-1}e^{2\pi ik(\phi-y/N)}\right|^2.
$$

A phase exactly on the grid is recovered with ideal probability one. For other phases, the two adjacent grid points are within circular error $1/N$ and together have probability at least $8/\pi^2$. The median of 15 independent scalar estimates has majority-failure bound below $0.005$ at that single-run bound. **Scalar medians require $\phi\in[1/N,1-1/N]$**, so the good interval does not cross the phase branch cut. A circular median is not implemented. If the input is a superposition of eigenstates, the output is the corresponding phase mixture; a good phase-resolution bound does not establish overlap with the desired eigenstate.

## Important variants

The [spectral-CDF chapter](qft-qpe/spectral-cdf.md) adds the Lin–Tong ground-energy method with retained finite workloads, literal X/Y circuits and classical recovery. Its original profile is empirical; the full-tree profile retains numerical and independence premises. General Hamiltonian access, native resource pricing and formal correspondence remain planned.

The [randomized-Fourier chapter](qft-qpe/randomized-fourier.md) adds actual fresh paired circuits and corrected Fourier recovery for a constructed, classically easy phase-product family. Its A3 packet retains bounded circuit/reference checks, complete source workloads and the failed one-pair diagnostic. The original packet has no true-kernel, native or physical estimate; its unconditioned formal Gaussian profile is not a valid binary noise channel.

The [randomized-Hamiltonian-access chapter](qft-qpe/randomized-hamiltonian-access.md) adds signed Pauli circuits and the Wan–Berta–Campbell importance-weighted spectral-threshold estimator. Its three complete fixed-query studies retain every fresh preparation, sampled trajectory and readout. Numerical-realization assumptions, generation-only size rows, true-kernel execution and native/physical pricing remain distinct.

The separate [portable saved-verification note](../docs/reproduction/randomized-hamiltonian-access-portable.md) authenticates that unchanged packet with exact signed-atan certificates. It records the sole canonical faithful neighboring word as not correctly rounded and preserves the saved angles, chronological/Born checks and original evidence limits.

Phase estimation is a family of measurement and inference procedures. The right choice depends on the requested output, the prepared state, available controlled evolution, coherent lifetime and classical processing. Our bounded circuit checks cover exact/truncated QFT, textbook QPE, [retained-target feedback QPE](qft-qpe/iterative.md), [fresh-preparation Hadamard inference](qft-qpe/hadamard.md), [bounded circular-grid Bayesian inference](qft-qpe/bayesian.md), [bounded-bias robust inference](qft-qpe/robust.md), [uniform, sine and Kaiser windowed QPE](qft-qpe/windowed.md) and [onsite-Hamiltonian QCELS](qft-qpe/qcels.md). The table below distinguishes bounded implementations from remaining method and resource requirements. Papers and external software do not validate our circuits or physical resources. Each implemented variant retains its own stated input and evidence scope.

| Family | Main change and suitable task | Costs and assumptions to retain | Book status |
|---|---|---|---|
| Coherent textbook QPE | A phase register and inverse QFT return a binary estimate of a sampled eigenphase {cite:p}`prim_qpe_1998`. | Actual controlled powers, clock preparation, eigenstate weight, coherent synthesis and final readout. | Implemented with bounded ideal checks and conditional static surface-code projections. |
| Approximate QFT and semiclassical/iterative QPE | [Truncated QFT](qft-qpe/approximate-qft.md) omits small rotations. Semiclassical readout replaces measured Fourier interactions with feedback; one-ancilla iterative QPE reuses its clock {cite:p}`prim_semiclassical_1996,frontier_qpe_iterative_2007`. | Truncation error is part of the coherent budget. Clock reuse adds resets, feedback and retained-target exposure; it does not remove the controlled-power work. | [Implemented ideal instrument and matched three/four-bit physical study](qft-qpe/iterative.md); wider application, certified hardware confidence and physical size scaling remain planned. |
| Hadamard-test/Kitaev-style inference | Measure sine/cosine information from selected controlled powers, then unwrap or infer the phase classically. It avoids a coherent inverse QFT {cite:p}`prim_qpe_1998`. | Power schedule, branch ambiguity, shots at every power and target preparations. A single fringe cannot identify a high-precision phase. | [Implemented bounded repeated-access circuit and numerical recovery](qft-qpe/hadamard.md); physical costing and general application access remain planned. |
| Bayesian/adaptive inference | Update a circular phase distribution after each observation and choose later powers or measurement phases. Mixed-prior methods also address multiple spectral components {cite:p}`frontier_qpe_bayesian_2016,frontier_qpe_mixed_2021`. | Likelihood/noise calibration, prior, classical update cost, maximum power and stopping rule. A posterior credible interval alone is not a uniform frequentist success guarantee. | [Implemented fixed-length single-phase grid example](qft-qpe/bayesian.md), with complete fresh-trial accounting and bounded ideal checks. Noise calibration, mixed spectral inputs, stopping certificates and physical costing remain planned. |
| Robust phase estimation | Repeated sine/cosine experiments and phase unwrapping tolerate bounded probability distortions under an explicit model {cite:p}`frontier_qpe_robust_2015`. | The calibration/noise assumptions and corrected error analysis. The author's 2021 version states that the original error-event analysis was incorrect and provides replacement references {cite:p}`frontier_qpe_robust_errata_2021`. Robust inference is a different contract from full algorithm fault tolerance. | [Implemented bounded readout-confusion example](qft-qpe/robust.md) with exact circular recovery and an independently derived conservative conditional bound. Experimental calibration, rotation synthesis, physical estimates and reproduced formal proofs remain planned. |
| Statistical energy and multiple-eigenvalue estimation | Infer spectral information from many short Hadamard experiments rather than one large phase-register circuit. Lin–Tong estimates a spectral cumulative distribution and ground energy; QCELS fits complex exponentials; QMEGS targets several dominant eigenvalues {cite:p}`frontier_qpe_lin_tong_2022,frontier_qpe_qcels_2023,frontier_qpe_qmegs_2024`. | Ground/dominant weight, spectral interval and any gap/relative-overlap promise, all shots and classical fitting. QCELS's smaller longest-time prefactor depends on overlap; QMEGS's strongest depth reduction needs additional gap and state assumptions. | [Bounded QCELS](qft-qpe/qcels.md), [current QMEGS](qft-qpe/qmegs-current.md), [filtered QCELS](qft-qpe/filtered-qcels.md) and [integer-time QMEGS](qft-qpe/qmegs-integer.md) have separate finite procedures for explicit, classically easy families. The [spectral-CDF method](qft-qpe/spectral-cdf.md) retains its own finite profiles. General interacting access, general theorem instantiation and physical costing retain the limits stated in each child. |
| [Compressed-sensing spectral recovery](qft-qpe/compressed-spectra.md) | Recover a sparse spectral signal from a small set of discrete Hadamard-experiment times, using classical sparse recovery {cite:p}`frontier_qpe_compressed_2024`. | Sparsity, approximately-on-grid and separation assumptions for the theorem; off-grid numerical tests have a different evidence scope. Charge all shots, controlled evolutions and classical optimization. | Bounded literal Hadamard circuits, real-coefficient recovery and independent held-out checks for an explicit parity family. Retained basis-mismatch, low-shot and empty-set failures remain visible; actual notebook kernels, full recovery guarantees and physical mapping are separate gates. |
| Randomized Fourier estimation with residual noise | Randomly sample powers and measurement quadratures, then identify the phase through a classical Fourier estimator {cite:p}`frontier_qpe_rfe_2024`. | Bounded probability distortions or the paper's Gaussian noise model, maximum power, dephasing scale and sample count. These assumptions differ from randomized Hamiltonian access. | [Bounded corrected paired-circuit implementation](qft-qpe/randomized-fourier.md); physical/native analysis, general noise contracts and actual notebook/publication gates remain separate. |
| Circuit division and noise-aware likelihood estimation | Split the coherent demand across repeated QFT-based experiments; MSQPE and explicitly unbiased maximum-likelihood estimation trade residual noise against more samples {cite:p}`frontier_qpe_mitigation_2025`. | Noise characterization, mitigation weights, likelihood regularization, overlap, repetitions and factory throughput. The external physical examples exclude good initial-state preparation. | [Actual heralded MSQPE circuits](qft-qpe/msqpe.md) and [known-Pauli likelihood/regularized EUMLE](qft-qpe/noise-mle.md) have bounded CPU/reference checks and complete source ledgers. Their finite estimates are empirical; notebook kernels, native/physical mapping and matched co-design remain pending under the unchanged baseline. |
| Randomized statistical Hamiltonian access | Wan–Berta–Campbell replaces exact evolution with an unbiased randomized estimator for spectral thresholding {cite:p}`frontier_qpe_randomized_2022`. | Sampling the Hamiltonian terms, their coefficient norm, Pauli support and the sampling/precision tradeoff. Independence from the number of terms in an oracle-level bound does not eliminate input loading or compiled Pauli-string cost. | [Bounded paired-Taylor circuits and fixed-query spectral thresholds](qft-qpe/randomized-hamiltonian-access.md); conditional numerical confidence, full input/preprocessing counts and separate generation limits are explicit. Native/physical and true-kernel publication gates remain open. |
| Partially randomized product-formula access | Keep a selected subset of Hamiltonian terms deterministic and sample the remaining terms within single-ancilla phase estimation {cite:p}`frontier_qpe_partial_random_2026`. | The partition and sampler, actual controlled term evolution at every power, stochastic and splitting errors, eigenstate preparation, all shots and classical inference. | [Onsite partial randomization](qft-qpe/partially-randomized.md) and [bounded interacting Pauli/high-overlap inference](qft-qpe/partially-randomized-generic.md) have literal circuits and retained CPU checks. Published chemistry resource estimates remain external; general chemistry costing, synthesis and physical confidence remain planned. |
| Windowed QPE and energy filtering | Shape the clock amplitudes to control spectral leakage. DPSS/MPS preparation is a recent candidate for confidence windows; sine/Kaiser windows also support QPE-based filtering {cite:p}`frontier_qpe_dpss_2026,frontier_qpe_filter_2026`. | Actual window preparation, its approximation error, the confidence objective, transition width and every rejected preparation. Classical postselected spectral data and a prepared quantum state are different outputs. | [Uniform, sine and Kaiser clocks checked](qft-qpe/windowed.md) with full-table loaders, complete source accounting and conditional body-only physical projections. The [retained-target window-filtering companion](qft-qpe/window-filter-output.md) implements six bounded complete accept/reject instruments and keeps the accepted system register. A separate [bounded DPSS/MPS recycled-clock implementation](qft-qpe/dpss-mps.md) has explicit Givens-gate preparation and independent complex-branch checks. General efficient-window guarantees and complete physical comparisons retain their stated limits. |

The 2026 DPSS paper reports that bond dimension four approximates the clock states for tested dimensions through $2^{24}$, and describes recycling three control qubits for power-of-two dimensions {cite:p}`frontier_qpe_dpss_2026`. This is a useful preparation and feedback co-design candidate. Its numerical approximation coverage is not a uniform certificate for every future generated window or physical implementation.

Günther and colleagues' partially randomized method changes the
Hamiltonian-simulation subroutine inside single-ancilla phase estimation
{cite:p}`frontier_qpe_partial_random_2026`. The published chemistry resource
estimates motivate a new access implementation. They do not establish a
matched physical improvement for our repeated-phase-gate examples; that
comparison needs the same Hamiltonian, output accuracy, prepared-state
promise, confidence and hardware assumptions.

### Sign and unit convention map across QPE chapters

Because phase-estimation papers use different sign, unit, and quadrature conventions, the table below maps the exact conventions used across this chapter's companions:

| Convention group | Phase / evolution convention | Imaginary quadrature | Chapters |
|---|---|---|---|
| **Turns (canonical QPE)** | $U\lvert\psi\rangle = e^{+2\pi i\phi}\lvert\psi\rangle$, $\phi \in [0,1)$ | N/A (inverse QFT) or $S^\dagger$ ($+\sin$) | Textbook QPE, Approximate QFT, Feedback QPE, Hadamard, Bayesian, Robust, Windowed, DPSS/MPS *(interactive explorer uses $\theta, b$ for $\phi, m$)* |
| **Radians (eigenphase)** | $U\lvert\psi\rangle = e^{+i\theta}\lvert\psi\rangle$ | Standard $S$ ($-\sin$, RFE) or $S^\dagger$ ($+\sin$, MSQPE) | Randomized Fourier Estimation, MSQPE / Noise MLE |
| **Hamiltonian energy** | $U(t) = e^{-iHt}$ with normalized $E/\Lambda$ | $S^\dagger$ ($+\sin$) | QCELS, Filtered QCELS, QMEGS, Spectral CDF, Compressed Spectra, Partially Randomized QPE |
| **Randomized Pauli Taylor** | $t_j = -j\tau\lambda$ with $e^{+iaH/\lambda}$ segments | $S^\dagger$ ($+\sin$) | Randomized Hamiltonian Access |

:::{note} Reconciling physical runtimes between textbook QPE and feedback QPE
On the identical $n=1, m=3$, 15-run textbook-QPE task at $p=10^{-4}$, this overview reports **25.425 ms** (16,415 physical qubits, $d=5$) under the parallel multi-factory QDK PSSPC mean-fit projection, whereas [feedback phase estimation](qft-qpe/iterative.md) reports **165.908 s** (8,435 physical qubits, $d=11$) under the single-factory serialized Ross–Selinger instrument model (4,074 concrete T gates/run, 4-pipeline retry cap, 10 $\mu$s controller slots). That 6,525× runtime difference reflects two distinct architectural models (parallel multi-factory mean-fit vs. single-factory serialized concrete synthesis), not a unit error.
:::

### Shared circuit and resource contract

For an eigenphase $U|\psi\rangle=e^{2\pi i\phi}|\psi\rangle$, a Hadamard experiment with controlled $U^k$ and a phase offset $\beta$ has

$$
\Pr(0\mid k,\beta)=\tfrac12\left[1+\operatorname{Re}\!\left(e^{-i\beta}\langle\psi|U^k|\psi\rangle\right)\right].
$$

Offsets $0$ and $\pi/2$ reveal cosine and sine information. For a mixed spectral input the signal is a weighted sum of eigenphases, rather than one unknown scalar phase. Retaining the target through a measurement sequence and freshly preparing it for every experiment have different joint distributions. The [retained-target energy confidence protocol](energy-estimation.md#small-circuit-and-retained-target-confidence) cannot be transferred to a fresh-preparation sampler without a new argument.

For experiments at Hamiltonian times $t_j$, with $N_j$ shots, record both

$$
T_{\max}=\max_j|t_j|,\qquad
T_{\mathrm{evol}}=\sum_jN_j|t_j|,
$$

and charge every preparation, actual controlled evolution, synthesis allocation, measurement, reset/feedback and classical fit. $T_{\max}$ measures the longest evolution demand; $T_{\mathrm{evol}}$ measures accumulated evolution work. Neither equals physical wall time without compiling the gates and accounting for code cycles, factories, repeated initialization and scheduling. A lower coherent depth can require more shots. Compare variants at the same requested output, accuracy, success, initial-state promise and frozen physical assumptions.

### External implementations to evaluate

[Qualtran's pinned textbook QPE](https://github.com/quantumlib/Qualtran/blob/bcb17bb25360ed68ce3bc084645db3e929799389/qualtran/bloqs/phase_estimation/text_book_qpe.py) supplies decomposition and compositional counts under Apache-2.0. Its [Kaiser-window class](https://github.com/quantumlib/Qualtran/blob/bcb17bb25360ed68ce3bc084645db3e929799389/qualtran/bloqs/phase_estimation/kaiser_window_state.py) supplies coefficients, tensor semantics and a resource call graph; that class does not itself provide a preparation-circuit decomposition. A window vector is insufficient evidence of its compiled cost.

[Phayes](https://github.com/Quantinuum/phayes/tree/18a652f475ee4f71ef38d08a77c4d4cc89e01ec0) (Apache-2.0) and [Sandia pyRPE](https://github.com/sandialabs/pyRPE/tree/e09be5a83762c94de7880daf45230996b9f6cab3) (BSD-3-Clause/Apache-2.0 options) are classical inference candidates. The quantum experiment and reproducible environment remain our responsibilities. The [QCELS/QMEGS comparison repository](https://github.com/zhiyanding/phase_estimation_methods/tree/90277313b9fddfdaf4dfc0d22328964f721d8880) is a reference: the inspected code draws ideal samples from supplied eigenvalues/populations, and no license was found. We have not adopted its code or dependencies.

The [compressed-sensing experiments](https://github.com/CYI1995/QEEP/tree/d677b33b7363178765a4939ca2df5b6e4b02534c/Paper_QPE) use ideal spectral samples and classical optimization. No license or environment lock was found in the inspected tracked source, so they remain a reference. The paper's mathematical assumptions and its off-grid numerical results must be assessed separately {cite:p}`frontier_qpe_compressed_2024`.

[EarlyFT_QPE](https://github.com/StefanoPolla/EarlyFT_QPE/tree/01e339b0171067a915f0cfc0b17a063da1e06a0d) is an Apache-2.0 candidate for the circuit-division comparison. Its inspected `eftqpe` 0.1.0 source includes likelihood/resource models, controlled Qualtran Hubbard and chemistry walk access, and surface-code factory searches. It pins several direct dependencies, including Qualtran 0.4.1, but has no complete transitive environment lock and does not export a complete MSQPE circuit. We have not installed or reproduced it. A future adoption must supply the actual clock/preparation circuit, complete repetitions and readout, an independent small answer, and a new matched resource record {cite:p}`frontier_qpe_mitigation_2025`.

## Small circuit demo

### Interactive phase explorer

Change the eigenphase and clock size to inspect the ideal textbook-QPE
distribution, its circular error and the number of repeated controlled-$U$
calls. The explorer runs in the browser; its access counts cover this
eigenstate demonstration. Application preparation and fault-tolerant costs
are analyzed below and in the individual variants.

::::{div}
:class: qpe-explorer

```{iframe} /OpenQuantumAlgorithms-site/interactive/qpe.html
:width: 100%
:title: Interactive textbook quantum phase estimation
```

::::

### Executed circuit examples

The four-wire QFT below comes from the executed notebook. Its matrix is compared directly with the mathematical definition.

```{embed} #qft-circuit
```

The QPE demo uses $U=P(2\pi\times0.3)$ and prepares $\lvert1\rangle$ with X. The phase is already known to the constructor, making this a transparent correctness example. It is not an energy or factoring benchmark. With $m=5$, the six-wire circuit applies 31 controlled $U$ calls.

```{embed} #qpe-circuit
```

```{embed} #qpe-probabilities
```

The measured grid values $9/32$ and $10/32$ together have numerical probability about $0.82794773$. Textbook Statevector simulation and actual feedback/reset branch enumeration agree with the analytic distribution within $2.4\times10^{-15}$ in the generated default. Fifteen seeded ideal draws give median $10/32=0.3125$, within $1/32$ of $0.3$. The draws use validated ideal circuit probabilities; they are not hardware executions.

```{embed} #qpe-sampling
```

## End-to-end resource analysis

Let $C_U^{(c)}(n)$ denote the compiled cost of one controlled supplied $U$, and $C_{\rm prep}(n)$ its state preparation cost. Before synthesis, conventional QPE requires

$$
G(n,m)=C_{\rm prep}(n)+(2^m-1)C_U^{(c)}(n)+O(m^2),\qquad Q(n,m)=n+m.
$$

With $R$ independent repeated runs, preparation and the entire measured circuit are charged $R$ times; there are $Rm$ phase-readout bits. For phase resolution $\epsilon_\phi=2^{-m}$, the repeated-access term is $O(C_U^{(c)}(n)/\epsilon_\phi)$. Classical median decoding and compilation are excluded from physical runtime and are unmeasured. An application must provide its actual controlled evolution and eigenstate overlap rather than reuse this toy cost.

The [logical scaling CSV](../assets/generated/qft-qpe/scaling.csv) uses an active $n$-wire product of phase gates and prepares $\lvert1\rangle^{\otimes n}$. Each wire contributes angle $2\pi\phi/n$, so the total eigenphase stays $0.3$. Every target wire is used. This supplies explicit $n$ scaling for a specified access model, with $C_U^{(c)}(n)=O(n)$; it is not a model for arbitrary Hamiltonians. Counts include measured preparation and the full decomposed QPE circuit.

| Target wires $n$ | Phase bits $m$ | Logical wires | Controlled $U$ calls/run | Primitive operations/run | Dependency depth |
|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 4 | 7 | 63 | 48 |
| 1 | 4 | 5 | 15 | 124 | 88 |
| 1 | 5 | 6 | 31 | 227 | 160 |
| 2 | 4 | 6 | 15 | 200 | 136 |
| 4 | 4 | 8 | 15 | 352 | 232 |
| 8 | 4 | 12 | 15 | 656 | 424 |

These are transpiled circuit counts and dependency depths, not physical cycles. CP, MCX and CCX count as single recognized operations in the **source guard**; the exported primitive counts are separately decomposed. The source guard does not bound work spent inside transpilation before the primitive export cap is checked.

The [computed surface-code scaling report](../assets/generated/qft-qpe/surface-code-scaling.json) uses the shared QDK 1.34.0 adapter with physical error $10^{-4}$, 100 ns gates, 500 ns measurements, 15 serial complete executions, synthesis-model allowance $10^{-5}$ per execution and a separate modeled physical-failure allowance $0.005$ across all executions. The table selects the fastest computed Pareto point for each circuit; the report retains all points and factory details.

| $n$ | $m$ | Phase target $2^{-m}$ | Peak physical qubits | Data code distance | Modeled serial time, 15 runs |
|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 0.125 | 16,415 | 5 | 25.425 ms |
| 1 | 4 | 0.0625 | 14,486 | 7 | 74.865 ms |
| 1 | 5 | 0.03125 | 36,860 | 7 | 153.300 ms |
| 2 | 4 | 0.0625 | 40,740 | 7 | 128.940 ms |
| 4 | 4 | 0.0625 | 43,165 | 7 | 229.110 ms |

:::{warning} Conditional projection

The arbitrary-angle T cost is an empirical mean fit for random angles, not a concrete synthesis sequence, per-angle worst-case bound or runtime-tail certificate. QDK abstracts Clifford scheduling and factory work. Consequently these physical numbers do not certify the ideal phase-confidence contract on hardware. Algorithmic resolution, coherent synthesis approximation, ideal statistical failure and modeled physical faults remain separate. Classical processing, external loading and application-specific state preparation outside the supplied circuits are excluded. These circuit families do not modify or claim to improve the [frozen Grover baseline](grover.md).
:::

Generation is capped at 64 total wires, 16 phase bits, 200,000 source operations and 1,000,000 decomposed export operations. QFT matrix checks are capped at eight wires, static statevector checks at 14 total wires, and feedback instrument checks at eight quantum/classical bits and 4,096 top-level operations. A circuit generated with `--no-sim` is explicitly unvalidated at that size.

## Verification and formalization

The dedicated QFT/QPE suite has 104 cases covering exact transform matrices for one through six wires, inverses, all tested truncation cutoffs, grid and off-grid phases, bit order, coherent global phases, phase mixtures, actual feedback/reset behavior, primitive lowering and rejected opaque/dynamic access. The reference Fourier matrix and Dirichlet distribution are independent mathematical constructions. Additional independent review checked conjugated multi-qubit eigenstates and entangled phase mixtures. These numerical checks cover the tested instances; they are not a theorem for every generator input.

**Integrated Lean 4 analytic proofs (`OpenQuantumAnalytic.PhaseEstimation`):** Our Mathlib4 analytic package (`formal-analytic/OpenQuantumAnalytic/PhaseEstimation.lean`, pinned `v4.36.0`, zero `sorry`, zero custom axioms) mechanically proves exact grid-point recovery (`qpe_exact_grid_hit`, `qpe_exact_grid_orthog`), the closed-form Dirichlet/Fejér probability kernel (`qpe_dirichlet_closed_form`), the universal nearest-grid lower bound $P_M(\phi, y) \ge 4/\pi^2$ (`qpe_nearest_grid_ge_four_over_pi_sq`), the universal two-adjacent-grid lower bound $P_M(\phi, \lfloor M\phi\rfloor) + P_M(\phi, \lfloor M\phi\rfloor + 1) \ge 8/\pi^2$ (`qpe_two_adjacent_ge_eight_over_pi_sq`), and the Hadamard-test quadrature expectation formula (`hadamard_test_eigenstate_prob`; see [Phase 2 verification receipt](../assets/generated/formal-analytic/verification.json)). *Scope boundary:* These theorems prove the exact continuous analytic probability laws rather than verifying this Qiskit generator, its feedback instrument, or its physical compilation. External [SQIR/VOQC](https://github.com/inQWIRE/SQIR) (Coq/Rocq) and [QEDIA](https://github.com/qedia/quantum-formal-verification) (Lean 4) provide complementary circuit-level references.

The inspected [Lean-QuantumAlg QPE endpoint](https://github.com/QudeLeap/Lean-QuantumAlg/blob/971dc8be8a153a116b6d7cd748f984d545861b00/QuantumAlg/Algorithms/QPE/Endpoint.lean) supplies an additional external reference. Its `QuantumPhaseEstimation.main` contract covers controlled-unitary access, actual phase-register preparation/readout, circular precision and restoration of a borrowed eigenstate. Controlled $U$ and the eigenstate are supplied: the budget charges $2^t-1$ oracle calls, rather than compiling their implementation or eigenstate preparation. Its [QFT endpoint](https://github.com/QudeLeap/Lean-QuantumAlg/blob/971dc8be8a153a116b6d7cd748f984d545861b00/QuantumAlg/Primitives/QFT/Endpoint.lean) uses an independent Fourier operator and native gate budgets. This Apache-2.0 snapshot requires Lean 4.33.1 and pins mathlib 4.33.1 in its Lake manifest {cite:p}`frontier_lean_framework_2026`. These are inspected source contracts; no kernel build, Python-to-Lean correspondence, synthesized-rotation certificate or physical compilation proof has run here. The framework paper is a preprint, and its source snapshot is distinct from the earlier Shor manuscript discussed in the [factoring chapter](shor.md#available-external-formalization).

## Run, downloads and references

The notebook offers bounded live controls for phase and register precision when run with a local or Binder kernel. Every control evaluation checks the circuit distribution against the analytic law. Static GitHub Pages publication reuses saved outputs and requires no maintained kernel server.

```bash
python scripts/generate_qft_qpe.py --estimate
pytest tests/test_qft_qpe.py
# Circuit-only generation, separate from exponential statevector simulation:
python scripts/generate_qft_qpe.py --phase-bits 12 --no-sim --no-scaling \
  --output-dir artifacts/qpe-12
```

```python
from openquantum.qft_qpe import build_qpe, phase_gate_example, simulate_qpe
unitary, preparation = phase_gate_example(0.3)
circuit = build_qpe(5, unitary, preparation)
probabilities = simulate_qpe(circuit, 5)
```

- [Executed notebook](../notebooks/qft_qpe.ipynb), [implementation source](../assets/generated/qft-qpe/qft_qpe.py) and [MIT license](../assets/generated/qft-qpe/LICENSE.txt).
- [Measured QFT QASM](../assets/generated/qft-qpe/qft.qasm), [measured QPE QASM](../assets/generated/qft-qpe/qpe.qasm), [results and provenance](../assets/generated/qft-qpe/results.json).
- [Logical $n,m$ scaling](../assets/generated/qft-qpe/scaling.csv), [QFT omission scaling](../assets/generated/qft-qpe/qft-scaling.csv), [physical Pareto projections](../assets/generated/qft-qpe/surface-code-scaling.json).
- Optional video: [Phase estimation and factoring — Qiskit Lesson 07](https://www.youtube.com/watch?v=4nT0BTUxhJY).

All algorithm prose, generators and circuit figures here are original. We use **Qiskit 2.6.2**, the exact version in the lock, under Apache 2.0 {cite:p}`prim_qiskit_2_6_2`; [upstream source](https://github.com/Qiskit/qiskit) is credited separately from our MIT implementation.

## References

```{bibliography}
```

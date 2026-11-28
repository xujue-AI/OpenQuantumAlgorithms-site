---
title: "Qubitization and quantum signal processing"
description: "Explicit Pauli access, reproducible polynomial phases, complex postselected evolution and bounded size scaling."
---

Quantum signal processing (QSP) turns repeated access to a normalized Hamiltonian into a polynomial of that Hamiltonian. The [Hamiltonian dynamics task](../hamiltonian-simulation.md) fixes the three-spin open chain, $t=1$, input $|000\rangle$ and observable $Z_0$. This method page keeps its algorithm, numerical verification and complete logical costs together.

The [retargetable QSP variant](retargetable-qsp.md) generates phases for changed sizes and times, with fixed local couplings and a requested accuracy. It includes an interval coefficient validator and a separate logical loading-error bound. The frozen $\alpha t=4.1$ sequence on this page remains a checked reference case.

:::{note} Implementation status
Actual PREPARE/SELECT/unprepare access, zero-label reflections, real QSP filtering and a cosine/sine selector circuit are implemented. Frozen phases and small gate circuits are checked against independent scalar and dense classical answers. [Integer-round oblivious amplification](amplification.md) is a separately checked variant. The [computed bounded study](#computed-bounded-surface-code-study) supplies conditional surface-code projections for fixed-coupling complex QSP and its three-spin amplification cases. The retargetable variant supplies bounded phase generation and logical-source interval contracts. Deterministic evolution, unsupported higher-degree regimes and certified hardware synthesis remain planned.
:::

## Motivation and the fundamental version

A product formula approximates time evolution by short local rotations. QSP instead treats a Hamiltonian eigenvalue as a signal: for $H|v\rangle=E|v\rangle$, let $x=E/\alpha$ and $\alpha=\sum_j|h_j|$. Since $|x|\le1$, the access circuit and a zero-label reflection preserve a two-dimensional subspace with signal matrix

$$B_x=\begin{pmatrix}x&\sqrt{1-x^2}\\\sqrt{1-x^2}&-x\end{pmatrix}.$$

The qubitization walk $(2\Pi-I)B$ rotates this subspace through eigenphases $\pm\arccos x$. Phase rotations interleaved with access calls interfere so that the accepted component becomes a chosen bounded polynomial in $x$, applied to every eigencomponent without computing eigenvectors {cite:p}`sim_qubitization_2019,sim_qsvt_2019`.

Here $\Pi=|0\rangle\langle0|_{\rm label}\otimes I_{\rm system}$ and

$$D(\phi)=e^{i\phi(2\Pi-I)},\qquad
V=D(\phi_0)B D(\phi_1)\cdots B D(\phi_d).$$

The scalar implementation multiplies matrices in this written order. Circuit gates are applied chronologically in reverse phase order, beginning with $\phi_d$. This convention matters when importing phases. A flag in $|+\rangle$ selects opposite phase signs, then H and flag-zero acceptance extract the real part. The implemented signed phase is $e^{i\phi(2\Pi-I)Z_f}$: an $R_Z(2\phi)$ on the flag and a zero-label-controlled $R_Z(-4\phi)$ supply both contributions. Ignoring a branch phase changes the polynomial.

A degree-$d$ real polynomial needs $d$ complete block calls and $d+1$ projector phases. Parity restricts a single real transform: even cosine and odd sine require separate sequences. For the ideal block-access model, Hamiltonian-simulation degree can scale as $O(\alpha|t|+\log(1/\epsilon)/\log\log(1/\epsilon))$ in the small-error regime {cite:p}`sim_qsp_2017,sim_qubitization_2019`. This is a query bound with specified access; our direct gate construction must also pay coefficient loading, SELECT, controls, uncomputation, synthesis and measured repetitions. Frozen numerical phases below cover one $\alpha t$ and do not implement a general optimal-degree phase compiler.

The [LCU/QSP lecture](https://simons.berkeley.edu/talks/recent-algorithmic-primitives-linear-combination-unitaries-quantum-signal-processing) explains the algorithmic bridge; the [QSP optimization lecture](https://simons.berkeley.edu/talks/optimization-based-approach-quantum-signal-processing-its-energy-landscape) covers classical phase generation.

(planned-generalized-qsp-variant)=
## Generalized QSP with supplied angles

Generalized QSP uses general ancilla SU(2) rotations to construct a complex
polynomial $P(W)$ of a unitary signal $W$, with $|P(z)|\leq1$ on the complex
unit circle {cite:p}`ham_gqsp_2024`. Its signal convention removes the fixed
polynomial-parity constraint and can change the cosine/sine combination
used for Hamiltonian simulation. Completing a complementary polynomial and
constructing the rotations are part of the algorithm.

The existing Hermitian $B_x$ sequence, fitted phases and accepted block near
$U/4$ retain their present evidence and retry contract. The
[supplied-angle GQSP companion](gqsp.md) checks explicit unitary-signal access,
its complex polynomial convention, complete reset/preparation/readout and
small independent classical answers. Larger exports are generation-only.
The [inverse GQSP compiler](gqsp-phase-generation.md) now constructs
complementary polynomials and circuit angles within its declared degree
and coefficient-norm limits. The [Hamiltonian application](gqsp-hamiltonian.md)
uses that compiler with explicit Pauli access and checks small primitive
circuits against independent evolution. Those pages report their own
accepted-output budgets, generated-only larger cases and conditional
surface-code estimates. These bounded endpoints do not complete general
optimal-degree compilation, interval-certified acceptance or hardware
correctness; the supplied-angle construction retains its separate scope.
Qualtran's inspected `HamiltonianSimulationByGQSP` is a prospective
implementation source {cite:p}`ham_qualtran_snapshot`; its compositional
model has not been adopted or reproduced here.

(explorer-qsp)=
## Interactive exploration: QSP & QSVT polynomial transforms

Adjust the polynomial degree $d$ and scale parameter ($t$, $\kappa$, or $\beta$) below to see how truncated Chebyshev expansions approximate Hamiltonian evolution ($\cos(tx)$), matrix inversion ($1/(\kappa x)$), and threshold filters ($\tanh(\beta x)$) under QSP's $\lvert P(x)\rvert\le 1$ and parity constraints.

::::{div}
:class: explorer-frame

```{iframe} /OpenQuantumAlgorithms-site/interactive/qsp.html
:width: 100%
:title: QSP and QSVT polynomial approximation explorer
```

::::

## A three-wire polynomial demo

Before the dynamics example, the notebook constructs $H=0.6Z+0.4X$, $\alpha=1$, with one data wire, one term label and one real-part flag. The three phases $(-\pi/4,\pi/2,-\pi/4)$ produce $T_2(x)=2x^2-1$. Two actual PREPARE/SELECT/unprepare calls and all flag phases form the circuit. The test compares its zero-ancilla block with $2H^2-I=0.04I$ and its scalar response with $T_2$; acceptance on $|0\rangle$ is $0.0016$. This small filter illustrates interference and postselection rather than time evolution.

```{embed} #simulation-qsp-fundamental-circuit
```

## Explicit block access and cosine filtering

The five Hamiltonian terms have $\alpha=\sum_j|c_j|=4.1$. Explicit PREPARE and signed Pauli SELECT give the Hermitian involution

$$\mathrm{PREPARE}|0\rangle=\sum_j\sqrt{|h_j|/\alpha}\,|j\rangle,\qquad
\mathrm{SELECT}=\sum_j|j\rangle\langle j|\otimes\operatorname{sgn}(h_j)P_j.$$

The loader is a tree of controlled RY gates. SELECT applies indexed Pauli gates and coefficient signs, and unused binary labels apply identity. For real coefficients each selected operation squares to identity. The complete access is

$$B=\mathrm{PREPARE}^\dagger\mathrm{SELECT}\,\mathrm{PREPARE},\qquad\langle0|B|0\rangle=H/\alpha.$$

Tests check the actual block. A reflection about the zero-label subspace creates the qubitization walk and its invariant-subspace identity is checked {cite:p}`sim_qubitization_2019`.

The QSP module documents its scalar matrix convention and phase ordering. Fourteen calls to $B$ and fifteen frozen phases produce a degree-14 real polynomial approximating $\cos(4.1x)/2$ on $[-1,1]$. A flag coherently combines the $+\phi$ and $-\phi$ branches to extract the real part, sharing block calls. The phase JSON records a deterministic SciPy fit, independent dense-grid residual, Chebyshev-coefficient discrepancy and analytic polynomial-tail bound. Tests compare the **actual circuit block** to $\cos(H)/2$, separately from the scalar phase check {cite:p}`sim_qsp_2017,sim_qsvt_2019`.

```{embed} #simulation-qsp-results
```

```{embed} #simulation-qsp-polynomial
```

The circuit-block error is approximately $3.40\times10^{-9}$ and ideal acceptance on $|000\rangle$ is $0.1782034$. These are cosine-filter results: this primitive has conditional normalization and does not itself implement $e^{-iH}$. A single parity-constrained real polynomial does not supply both even cosine and odd sine. The separate complex construction below combines the two parities. Neither phase fit certifies arbitrary rotation synthesis.

## Complex QSP dynamics with explicit postselection

The next circuit completes the cosine/sine combination for the fixed dynamics task. Freeze an even degree-14 phase sequence for $C(x)\approx\cos(4.1x)/2$ and an odd degree-15 sequence for $S(x)\approx\sin(4.1x)/2$. A uniform selector and a relative $-i$ phase on its sine branch give the zero-selector block

$$K(x)=\frac{C(x)-iS(x)}{2}\approx\frac{e^{-i4.1x}}{4}.$$

This is the QSP/LCU normalization, not a deterministic unitary on the system {cite:p}`sim_qsp_2017,sim_qsvt_2019,sim_qsp_lcu_unification_2021`. The generator shares fourteen ordinary $B$ calls between the branches, adds one actual selector-controlled PREPARE/SELECT/inverse-PREPARE call, and implements every selector-conditioned projector phase. It does not append a matrix exponential gate. All three label bits, the real-part flag and the selector must be zero to accept; all relative branch phases are included in the circuit and in decomposition checks.

```{embed} #simulation-complex-qsp-polynomial
```

The measured trial uses eight logical wires: three system spins, three access labels, one real-part flag and one selector. All wires are freshly initialized for each complete attempt. Final measurements retain the system bits and select only the zero ancillary outcomes. The conditional-state check describes the system **before** final system readout; the exported complete trial produces measured outcomes.

```{embed} #simulation-complex-qsp-results
```

The actual gate-circuit block has spectral error about $1.70\times10^{-9}$ against $U/4$. Rescaling that block gives $\|4K-U\|_2\approx6.79\times10^{-9}$; this is a linear-map check, not a claim that $4K$ is exactly unitary. Conditional-state error is about $6.07\times10^{-9}$, and the $Z_0$ bias is about $1.15\times10^{-9}$. Tests also exercise complex input amplitudes, negative coefficients and Y-containing Hermitian Hamiltonians. Global-phase-aligned tests on separate branches would miss an incorrect relative phase, so the combined branch and primitive matrices are compared directly.

```{embed} #simulation-complex-qsp-state
```

The ideal exactly scaled unitary would accept with probability $1/16$. The simulated $|000\rangle$ probability is $0.0624999999393$; the smallest singular value of the finite Hamiltonian's accepted block gives a numerical minimum acceptance of about $0.0624999994691$. These are small-instance numerical checks. The Bessel-tail formula is an analytic truncation bound, while floating phase fits, coefficient reconstruction and the chosen reconstruction guard are numerical evidence. Any interval-wide accuracy/acceptance projection and its retry budget are explicitly **conditional**, with no coefficient or synthesis certificate.

```{embed} #simulation-complex-qsp-ledger
```

At the declared conditional acceptance, 72 complete attempts cap the chance of obtaining no accepted measured trial at 1%. Observable estimation needs many accepted trials and a separate capped-retry and sampling allocation. The generator includes an illustrative seeded classical draw from the ideal joint circuit probabilities; it is not a hardware run. This standalone logical ledger charges the complete coherent access and readout on each attempt, separately from initialization. The [physical study below](#computed-bounded-surface-code-study) uses its own complete-observable workload and failure allocations.

Frozen phases target $\alpha t=4.1$. The parameterized generator rejects phases that fail the requested scalar target on its 10,001-point grid; changing time requires verified phases rather than silently reusing these ones. Source materialization caps terms, phase degree, system wires and operation count separately from the eight-total-wire dense-Operator and twelve-total-wire statevector checks.

The separate [oblivious-amplification increment](amplification.md) implements actual forward/inverse accesses and ancilla reflections, with success and approximation checks. Integer round 3 still has nonzero failure probability; **deterministic evolution remains planned**. The computed study retains postselection-sensitive synthesis and physical-fault allocations for all four integer-round choices; its conditional results do not establish general physical advantage.

## Size, access cost and classical comparison

For the open Pauli chain, $L=2n-1$ nonzero terms and $m=\lceil\log_2L\rceil$ label wires. Cosine uses $n+m+1$ wires; complex evolution uses $n+m+2$. The coefficient loader has at most $2^m-1$ controlled rotations per PREPARE and is inverted on every access. Direct SELECT scans all $L$ labels and every nonidentity letter, rather than assuming a constant-cost oracle. For this local chain it visits $3n-2$ Pauli letters; an arbitrary dense Pauli list can visit $nL$. Multi-controlled gates then expand under the pinned compiler. These are logical source structures, not physical resource estimates.

The executed sweep uses

$$J_n=\frac{4.1}{(n-1)+0.7n},\qquad h_n=0.7J_n,\qquad t=1.$$

Thus $\alpha_nt=4.1$ for every $n$ and the same degree-14/15 phases apply. At $n=3$ this is the chapter's $J=1,h=0.7$ model. Increasing $n$ weakens each coupling. This family measures access/compilation growth at fixed total normalization and phase degree; it does not establish fixed-local-coupling equal-accuracy scaling. At fixed $J,h,t$, $\alpha_n=|J|(n-1)+|h|n$ grows with $n$, requiring phases matched to each normalization and eventually a larger degree. The separate bounded study below retargets degrees 14/15 for $n=2,3,4$ at fixed couplings. The [retargetable method](retargetable-qsp.md) generates new degree/phase choices for bounded requests. Its in-page resource study includes actual Clifford+T sequences and reset-aware measured circuits for one and two spins; logical-source interval contracts, numerical synthesis checks and conditional physical projections retain distinct evidence labels.

The sweep checks gate-based conditional states and $Z_0$ against independent matrix exponentials for $n=1,\ldots,5$. Full accepted-block checks are limited to circuits of at most eight total wires ($n\le3$ here). The $n=4,5$ results check the chosen input state, not all inputs or the complete operator. The CSV records actual primitive counts, depth, continuous rotations, preparation/unprepare and ordinary/controlled access calls, readout and conditional retries.

| Spins $n$ | Total wires | Primitive unitary gates | Unitary dependency depth | Continuous rotations |
|---:|---:|---:|---:|---:|
| 1 | 3 | 283 | 251 | 125 |
| 2 | 6 | 2,885 | 2,015 | 476 |
| 3 | 8 | 8,740 | 6,658 | 2,879 |
| 4 | 9 | 11,867 | 9,180 | 4,017 |
| 5 | 11 | 31,641 | 25,303 | 6,583 |

![Executed QSP size sweep](../../assets/generated/simulation/qsp-scaling/scaling.svg)

All zero inputs require fresh initialization but no extra data-preparation gates. The QSP exports and sweep counts omit initial reset instructions as well as their physical time; each attempt requires initialization of all $n+m+2$ wires in the complex circuit. The coefficient PREPARE, its inverse, flag gates and final measurements are included. A different input needs an implemented loader and its inverse when the surrounding algorithm requires one. Each accepted observable sample requires fresh complete attempts, so an accepted-sample workload multiplies the full access/reflection/readout cost by its retry cap. Probability and synthesis changes after postselection must be budgeted separately. The sweep uses the numerically checked ideal acceptance, without a hardware or interval-wide certificate.

For its proposed 13,315 accepted $Z_0$ samples, sampling error 0.03 and statistical failure 0.005 are separate from acceptance failure 0.005 across all slots. The numerical $p\approx1/16$ gives 230 complete attempts per slot, hence a cap of 3,062,450 measured attempts. These workloads are unexecuted projections. At $n=3$ the measured per-attempt count is 8,748, before the excluded initial resets, synthesis and physical cost. The earlier 72-attempt cap concerns one accepted trial with 1% acceptance failure; it is a different output contract. This **13,315-sample logical proposal already allocates .01 to sampling plus acceptance failure**; it cannot acquire the later .005 physical allowance without changing the contract. The physical study instead uses 13,811 samples and .004/.001/.005 allocations.

Dense state and operator answers grow exponentially: a state has $2^n$ amplitudes, a Hamiltonian has $4^n$ entries, and a full unitary simulation includes the access ancillas. They are excellent small-instance checks but supply neither a scalable classical benchmark nor evidence of quantum advantage. Phase-fitting and coefficient-processing CPU work, physical initialization/readout time, routing, factories and error correction are excluded from quantum gate counts.

## Computed bounded surface-code study

The [dynamics manifest](../../assets/generated/dynamics-resources/manifest.json) records **24 actual circuit cases, 48 QDK profile queries and 489 returned Pareto points**. QSP contributes six cases: the original three-spin circuit at integer amplification rounds 0–3 and two retargeted round-zero circuits at $n=2,4$. The other 18 cases are product formulas. The [physical summary CSV](../../assets/generated/dynamics-resources/physical-summary.csv) gives the fewest-qubits, fastest modeled runtime and smallest peak-times-runtime choices for each case/profile. These resource queries were computed; the budgeted millions of circuit attempts were not executed.

:::{warning} Conditional estimates and excluded costs
The pinned Microsoft QDK 1.34.0 mean synthesis fit supplies a cost/error model, not a concrete Clifford+T sequence, certified channel approximation or synthesis runtime-tail bound; the reports identify the [audited PSSPC source](https://github.com/microsoft/qdk/blob/81de0d2e5347e1e9f10e05066320fffdb3b7058c/source/qre/src/trace/transforms/psspc.rs). Surface-code and factory reliability also depend on their declared physical models. **Physical initialization/reset time and faults, classical phase/coefficient processing, compilation, acceptance/readout communication and verification latency are excluded.** Clifford scheduling is abstracted rather than a routed gate schedule. No interval certificate or formally verified lowering is supplied.
:::

The fixed-coupling size slice holds $J=1,h=.7,t=1$, initial state $|0^n\rangle$ and requested $Z_0$ accuracy .05. Its normalization changes with size:

$$\alpha_n t=(n-1)+.7n=2.4,\ 4.1,\ 5.8\quad(n=2,3,4).$$

New deterministic numerical continuation phases target 2.4 and 5.8; the original phases supply the middle point. All three retain cosine degree 14 and sine degree 15, with fourteen complete block calls and one selector-controlled block call before amplification. This is a bounded retargeted slice, separate from the earlier normalized-coupling $n=1$–5 sweep. It does not implement a phase compiler for arbitrary size or certify the general query-complexity bound.

For $n=2,4$, the generator reconstructs every accepted-block column from four/sixteen data basis inputs for both source and lowered circuits. The circuits use six/nine total wires; the four-spin check avoids constructing a full nine-wire unitary matrix. The numerical errors against $U/4$ are approximately $9.64\times10^{-11}$ and $3.70\times10^{-7}$. A separate seeded complete-register input checks lowering phases. Dense-grid phase residuals, numerical coefficient reconstruction and analytic polynomial tails are recorded separately. The numerical lowering and acceptance guards are explicitly uncertified.

![Computed fixed-coupling QSP resource slice](../../assets/generated/dynamics-resources/qsp-size-resources.svg)

Every .05-accuracy case allocates .01 algorithm bias, .01 synthesis-bias allowance and .03 sampling error. Sampling failure .004, no-acceptance failure .001 and physical failure .005 sum to .01 for each proposed task/profile. Hoeffding requires **13,811 accepted independent samples**, rather than the earlier logical proposal's 13,315. If $p$ is the numerical acceptance lower bound and the synthesis-model scalar $\epsilon$ bounds total variation of the **complete final joint data/ancilla law**, then acceptance is at least $p-\epsilon$ and conditional Pauli bias is at most $2\epsilon/p$. The allocation uses $\epsilon=.01p/2$. The native mean fit does not establish this distributional assumption.

Each accepted slot receives the smallest integer retry cap whose no-acceptance union bound is at most .001 across all 13,811 slots. The unamplified two-, three- and four-spin cases require **257 complete attempts per slot**, or **3,549,427 capped complete attempts**. Every source/inverse access, reflection, rejected schedule and final data/ancilla readout is charged. The .005 physical-fault allowance is divided across the maximum complete attempts. Reports give no certified output-confidence bound and no simultaneous success guarantee across the sweep.

![Computed three-spin QSP amplification costs](../../assets/generated/dynamics-resources/qsp-amplification-resources.svg)

All methods in the dynamics study keep the same physical profiles: error $10^{-3}$ or $10^{-4}$, 100 ns gate time and 500 ns measurement time. **The frozen search domain contains every odd data and factory distance from 3 through 41.** It was extended for all dynamics methods because the native 3–25 domain could not accommodate the complete unamplified-QSP $10^{-3}$ workload. Accuracy, fault and retry budgets were not relaxed. Grover's separate frozen search and artifacts remain unchanged.

The plots select the **fewest-qubits point and that point's capped serial runtime**. Peak qubits times capped runtime is a rectangular spacetime proxy, not integrated occupancy, and the finite search is not a global optimality certificate. At $10^{-3}$ the three-spin round-zero point uses 1,040,665 peak qubits and 5,667,238.762 capped seconds; round two uses the same peak qubits and 880,139.784 seconds, while round three costs 924,002.719 seconds. An additional amplification round therefore need not reduce the complete workload. The [product-formula resource slices](../../assets/generated/dynamics-resources/product-formula-scaling.svg) use the same observable contract and hardware assumptions; the [in-page dynamics analysis](../hamiltonian-simulation.md#computed-static-surface-code-study) explains the comparison and its limitations. These costs supply no general QSP advantage claim.

[Study generator](../../assets/generated/dynamics-resources/generate_dynamics_resources.py) · [Phase/accuracy helpers](../../assets/generated/dynamics-resources/dynamics_resources.py) · [Two-spin measured trial](../../assets/generated/dynamics-resources/qsp-retargeted-n2-t1-eps0.05/measured-trial.qasm) · [Four-spin measured trial](../../assets/generated/dynamics-resources/qsp-retargeted-n4-t1-eps0.05/measured-trial.qasm) · [Four-spin $10^{-3}$ physical report](../../assets/generated/dynamics-resources/qsp-retargeted-n4-t1-eps0.05/frozen-p-1e-3.json)

## Verification and formal evidence

Verification proceeds through independent scalar signal matrices, frozen-phase residuals, exact small Hamiltonians, the accepted gate-circuit block, complex conditional states and measured observables. Tests check Y terms, negative coefficients, branch-relative phases and primitive decomposition. The analytic Bessel tail bounds polynomial truncation; floating coefficient reconstruction and a sampled grid remain numerical evidence. Synthesis must supply an actual coherent norm guarantee before it can be combined with postselection-sensitive state and acceptance bounds.

The static resource study additionally checks all measured QASM hashes against the costed circuits, complete readout/retry counts, synthesis allocations and modeled physical union bounds. Its retargeted basis trajectories and analytic phase-Jacobian checks extend the earlier normalized-sweep evidence; they do not convert numerical phase fitting or compiler equivalence into a theorem.

The current [Python package](../../assets/generated/openquantum-code.zip) includes optional phase recomputation with `fit_retargeted_phases`. A real degree-14 even or degree-15 odd polynomial has eight parity coefficients, so each continuation step uses a fixed eight-dimensional subspace of the Jacobian at its starting phases. The fitter retains a maximum step of 0.2, 500 joint response/Jacobian evaluations per step and a 60-second deadline per component; acceptance requires a maximum node residual $\le10^{-8}$. Checks compare the fitted response with the stored sequences and independent signal matrices, including rotations of the fitting coordinates. The resource circuits use the recorded phase sequences above.

No QSP-specific Lean source, locked proof toolchain or correctness artifact is integrated. QSP Lean coverage is **planned**. A future proof of a signal identity or individual gate would have to state its scope separately from full phase synthesis, approximation, retries and physical correctness. The current evidence is executable numerical verification.

## Run and downloads

```bash
python scripts/generate_simulation_qsp.py
python scripts/generate_simulation_qsp_evolution.py
python scripts/generate_simulation_qsp_scaling.py
python scripts/generate_dynamics_resources.py
pytest tests/test_simulation_qsp.py tests/test_simulation_qsp_evolution.py
pytest tests/test_dynamics_resources.py
```

The scaling generator also has a circuit-only mode:

```bash
python scripts/generate_simulation_qsp_scaling.py --qubits 6 --no-sim \
  --output-dir artifacts/qsp-n6
```

That run materializes 12 wires and 38,758 measured primitive operations, with state/operator/acceptance validation explicitly unperformed. Executed size sweeps stop at five system spins. The complex source separately bounds 16 system wires, 32 Pauli terms, degree 32 and 50,000 estimated source operations; full Operator checks stop at eight total wires, statevectors at twelve. Sweep exports have an additional 200,000-primitive-operation cap. The cosine primitive has degree 64, 32-system-wire and 256-term access caps. These bounds do not promise affordable arbitrary nested control compilation.

The pinned Qiskit exporter omits an overall circuit phase. Measured-trial probabilities are unchanged; QASM downloads are not phase-preserving specifications for coherently controlled reuse. Use in-memory source/inverse circuits or explicitly restore the recorded phase. Arbitrary rotations remain unsynthesized.

- {download}`Complex dynamics notebook <../../notebooks/simulation_qsp_evolution.ipynb>` and [first dynamics notebook](../../notebooks/hamiltonian_simulation.ipynb) with the cosine outputs
- [Cosine source](../../assets/generated/simulation/qsp/qsp.py), [frozen phases](../../assets/generated/simulation/qsp/phases.json), [results/ledger](../../assets/generated/simulation/qsp/logical-resources.json), [measured filter QASM](../../assets/generated/simulation/qsp/cosine-filter.qasm)
- [Complex source](../../assets/generated/simulation/qsp-evolution/qsp_evolution.py), [results](../../assets/generated/simulation/qsp-evolution/results.json), [ledger](../../assets/generated/simulation/qsp-evolution/logical-resources.json), [measured evolution QASM](../../assets/generated/simulation/qsp-evolution/evolution.qasm)
- [Size-sweep generator](../../assets/generated/simulation/qsp-scaling/generate_simulation_qsp_scaling.py), [CSV](../../assets/generated/simulation/qsp-scaling/scaling.csv), [results and logical counts](../../assets/generated/simulation/qsp-scaling/results.json)
- [MIT implementation license](../../assets/generated/simulation/qsp-evolution/LICENSE.txt) and [locked environment](../../requirements-lock.txt)

Save all copied implementation modules beside a standalone notebook or generator. All text, phases, figures and circuit construction are original. Exact Qiskit 2.6.2/Apache-2.0 and SciPy 1.18.1/BSD-3-Clause sources are credited {cite:p}`sim_qiskit_262,sim_scipy_1181`; generated artifacts record package versions, source hashes, parameters, seeds and CPU backend.

[Return to Hamiltonian dynamics](../hamiltonian-simulation.md).

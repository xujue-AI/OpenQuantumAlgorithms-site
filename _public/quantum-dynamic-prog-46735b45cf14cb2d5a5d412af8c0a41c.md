---
title: "Quantum dynamic programming"
description: "Recursive state transformations using consumed quantum instructions, with explicit preparation, copy and circuit costs."
---

:::{note} Bounded consumed-instruction implementation
Nine small source/primitive circuits are compared with independent matrix references, and one wider workload is generated without density simulation. The recorded numerical study and 52 core tests establish bounded circuit and logical-workload checks. Independently pinned saved verification checks retained artifacts; notebook and site execution have their own evidence. Actual arbitrary-angle synthesis, general mixedness-reduction/convergence guarantees and QDP-specific formal proof remain unexecuted for this original source. The preserved [conditional surface-code projection](#baseline-original-qdp-conditional-resource) below prices only its specified rotation-recursion bit probability under numerical, synthesis-cost and physical-model hypotheses. The [retained-state companions](qdp-state-output.md) have separate controllers, outputs and evidence; that price does not transfer to them.
:::

## Motivation and intuition

Suppose the next operation in a quantum computation depends on the state produced by the previous step. One approach rebuilds that operation from the circuit that prepared the earlier state. Repeating this expansion can produce a long nested circuit. Quantum dynamic programming (QDP) instead prepares independent copies of earlier states and uses them as quantum instructions {cite:p}`qdp_son2025`.

An instruction is a consumed input. It must be prepared again whenever another copy is needed. QDP therefore changes the distribution of work between serial depth, preparation concurrency and quantum memory. The basic mechanism can be inspected with small circuits even when the wider recursion has no proved convergence rate.

## Computational task

Let $n$ be the number of qubits in one state register and $L$ the number of recursive levels. A supplied preparation makes the root state $\rho_0=|\psi_0\rangle\langle\psi_0|$. The ideal task is a sequence

$$
\rho_{k+1}=U[\rho_k]\,\rho_k\,U[\rho_k]^\dagger,
$$

where $U[\rho]$ contains state-dependent exponentials interleaved with known gates. This page specializes those memory calls to $e^{-it\rho}$ and uses $M$ instruction copies per call. If a level contains $a$ such calls, each one consumes its own fresh instructions. Thus the paper's total number of usage queries per stage is $h=aM$ in our notation. The target output is either the retained state at level $L$ or explicitly named observables estimated from fresh complete runs.

The input access consists of the actual root preparation and known intervening gates. A dense classical matrix is used only by the independent reference calculation. It does not supply an instruction register or become an oracle gate.

## Fundamental algorithm

### One consumed instruction

Let $\sigma$ be the independently prepared instruction state and $r$ the working state. The circuit applies a partial swap between their entire $n$-qubit registers,

$$
V_\delta=e^{-i\delta S},\qquad \delta=t/M,
$$

where $S$ exchanges the two registers. Discarding the instruction gives

$$
\mathcal C_{\sigma,\delta}(r)
=\cos^2\delta\,r+\sin^2\delta\,\sigma
-i\sin\delta\cos\delta[\sigma,r].
$$

The term linear in $\delta$ is the generator of conjugation by $e^{-i\delta\sigma}$. Repeating the collision with $M$ fresh copies approximates $e^{-it\sigma}r e^{it\sigma}$. The finite-copy channel generally makes a pure working state mixed.

:::{note} Phase convention
We use the explicitly stated negative partial-swap convention above and compare its channel with an independent matrix calculation. The published QDP Eq. (5) writes a positive state-dependent exponential, whereas Eq. (6), specialized to the stated $S=\mathrm{SWAP}$, has a negative interaction exponential. Our convention follows the derived collision channel and the negative-phase recursions used here. Reversing the sign changes the requested memory call; it must also change the reference calculation.
:::

For $n>1$, $S$ swaps the whole registers. A product of partial swaps applied separately to their qubit pairs implements a different interaction. The constructed circuit uses a clean ancillary control, a controlled whole-register swap, a phase and the inverse control construction. Lowering explicitly disables the assumption that all input qubits are initially zero. The bounded gate/output checks and retained source/primitive words identify the verification scope; no QASM-importer or original-IEEE-parameter certificate is claimed.

### A recursive level

For the single-call case, let $W_0$ and $W_1$ be known gates. Starting from the actual finite-copy state $\sigma_k$, the implemented update is

$$
\sigma_{k+1}
=W_1\,\mathcal C_{\sigma_k,t/M}^{M}
\left(W_0\sigma_kW_0^\dagger\right)W_1^\dagger.
$$

Every occurrence of $\sigma_k$ in the collision channel is made by the preceding level's preparation/channel circuit on a fresh register. Its discard and reset are explicit operations. This implements the consumed-instruction recursion of the primary paper's Eq. (7), with the sign convention and time specified here {cite:p}`qdp_son2025`.

There are two distinct comparisons. A finite-copy matrix recursion checks the complete circuit against the channel it is intended to implement. An ideal unitary recursion checks the approximation to the requested state-dependent transformation. Agreement with the first calculation alone supplies no bound on the second error. Instruction-preparation error is inherited by later levels and must be included in the latter comparison.

## Important variants

### A nested $\pi/3$ search instance

A useful specialization of the primary paper's alternating-phase family fixes a computational-basis target $|\tau\rangle$ and $\phi=\pi/3$:

$$
|\psi_{k+1}\rangle
=e^{-i\phi|\psi_k\rangle\langle\psi_k|}
e^{-i\phi|\tau\rangle\langle\tau|}|\psi_k\rangle.
$$

The target phase is built from the marked bit string. QDP approximates the other exponential with consumed copies of the current state. For the exact ideal $\pi/3$ specification, the failure probability satisfies $q_{k+1}=q_k^3$. That analytic law provides an independent check of the ideal reference. The finite-copy circuit has its own distribution and error.

This is the simple $\pi/3$ fixed-point member {cite:p}`qdp_grover2005`, instantiated through the QDP family. It does not reproduce the optimal Yoder–Low–Chuang phase schedule cited in the primary paper's search example. Root preparation, the explicit target predicate and all copies count toward the search workload. We make no sample-based search advantage claim.

### A generic known-gate recursion

The second bounded test uses $\rho_0=|0\rangle\langle0|$, $t=0.2$, $W_0=R_Y(0.4)$ and $W_1=I$. Its ideal update is

$$
\rho_{k+1}=e^{-it\rho_k}R_Y(0.4)\rho_kR_Y(0.4)^\dagger e^{it\rho_k}.
$$

This example exercises the basic recursive instruction mechanism without an energy-minimization objective. The checked output will be a state and specified observables. Increasing $M$ reduces local collision error while increasing the number of recursively prepared inputs.

### Parallel preparation, hybrid unfolding and mixedness reduction

The paper's depth reduction relies on independent instruction preparations running in parallel. The generator supplies both sequential and parallel finite-copy circuits so their bounded logical schedules can be compared. Its Theorem 1 additionally assumes fast spectral convergence and includes a mixedness-reduction protocol. These original circuits do not implement that protocol or verify those general convergence assumptions. The theorem's full accuracy/depth statement is therefore an external result with its stated scope {cite:p}`qdp_son2025`.

The published hybrid approach begins with an unfolded circuit and then switches to QDP. A comparison would require a constructed unfolding circuit, the same output and accuracy, and a schedule including both preparation stages. Purification or mixed-state extensions need their own circuits, success/reset costs and error analysis. The [retained-state companions](qdp-state-output.md) document separate bounded legacy, fixed-pool and hybrid outputs. Their evidence does not change this original recursion or establish its general convergence and mixedness-reduction promises.

## Small circuit and reproducible demonstration

The small illustration is the rotation recursion with one level and one consumed instruction. Its circuit contains the root and instruction preparations, ancillary control, uncomputation, discard/reset and output measurement. The larger main comparison uses two levels and eight copies per memory call.

![One-level consumed-instruction rotation circuit](../../assets/generated/simulation/quantum-dynamic-programming/circuit.svg)

The bounded study compares the lowered circuit with an independent finite-copy matrix recursion. Its distance from the ideal recursion includes approximation and inherited instruction error. A residual checks the lowered circuit against the independent finite-copy channel. Distance from the ideal recursion additionally includes approximation and inherited instruction error.

| Bounded case | Source qubits | Root preparations / collisions | Circuit/reference residual | Distance from ideal | Conservative $1/20$ state budget |
|---|---:|---:|---:|---:|---|
| Rotation illustration, $L=1$, $M=1$ | 3 | 2 / 1 | $1.39\times10^{-15}$ | $0.004182$ | Not met: upper bound $3/25$ |
| Rotation, $L=1$, $M=2$ | 3 | 3 / 2 | $2.71\times10^{-15}$ | $0.002093$ | Not met: upper bound $3/50$ |
| Rotation, $L=2$, $M=8$ | 4 | 81 / 80 | $1.02\times10^{-13}$ | $0.001044$ | Met under the ideal-gate premises: $1443/40000$ |
| $\pi/3$ search, $L=1$, $M=2$ | 3 | 3 / 2 | $2.78\times10^{-15}$ | $0.153888$ | Not certified by this conservative bound |
| $\pi/3$ search, $L=2$, $M=8$ | 4 | 81 / 80 | $1.13\times10^{-13}$ | $0.039845$ | Not certified by this conservative bound |

The two-level search's numerical event probability is $0.985201$, while its ideal $\pi/3$ reference gives $511/512$. The numerical state distance is below $1/20$, but the conservative analytic budget does not certify that target for these search parameters. The source study also includes an asymmetric two-qubit target, a level-zero root preparation and matched sequential/parallel circuits. The record is accompanied by 52 passing core tests. Saved verification uses independently supplied expected manifest and archive pins; notebook and site execution are separate checks.

![Finite-copy and ideal output-event probabilities](../../assets/generated/simulation/quantum-dynamic-programming/probabilities.svg)

The study contains nine small checks, including the one-level illustration, and one four-system-qubit workload generated without simulation. A case that exceeds a simulation or accuracy cap retains its actual status. The wider workload has 13 source qubits, 12,221 primitive instructions and primitive DAG depth 6,110; its density-matrix output is unexecuted.

Use the [companion notebook](../../notebooks/quantum_dynamic_programming.ipynb), [configuration](../../assets/generated/simulation/quantum-dynamic-programming/config.json), [study](../../assets/generated/simulation/quantum-dynamic-programming/study.json), [main primitive circuit](../../assets/generated/simulation/quantum-dynamic-programming/case-rotation-m8-L2-lowered.qasm), [constructed-source export](../../assets/generated/simulation/quantum-dynamic-programming/case-rotation-m8-L2-source.qasm) and [complete source/data download](../../assets/generated/simulation/quantum-dynamic-programming/download.zip). The [manifest](../../assets/generated/simulation/quantum-dynamic-programming/manifest.json) identifies the retained files.

The producer accepts a fresh output directory and optionally one bounded configuration:

~~~bash
python scripts/generate_quantum_dynamic_programming.py --output-dir NEW_DIRECTORY
python scripts/generate_quantum_dynamic_programming.py --config-json CONFIG.json --output-dir NEW_DIRECTORY --no-sim
~~~

The standalone ZIP stores data beside its source directory. Select its code directory as the notebook's source root and the packet directory as its bundle. The seven notebook cells provide runnable companions. Their execution records, a real Jupyter kernel, site rendering and publication have their own scopes; inspecting a manifest alone establishes none of those outcomes. The retained words preserve both the constructed source and the universal primitive circuit. A source export can use universal lowering when a high-level phase operation cannot be represented by the safe export interface; the study records that role rather than calling every source export unlowered.

## End-to-end resource analysis

### Copy and circuit work

With $a$ calls and $M$ copies per call at every level, define $b=1+aM$. Preparing one level-$L$ output recursively requires

$$
P_L=b^L
$$

root-state preparations. The total number of consumed-instruction collisions is

$$
C_L=b^L-1.
$$

These counts include the root preparations used inside every instruction. The binary formulas $2^L$ and $2^L-1$ apply only when $aM=1$. With one call and eight copies, two levels already require $81$ root preparations and $80$ collisions.

The logical report must also count known gates, the target phase predicate, the clean control and its uncomputation, each partial-swap decomposition, all resets, readout basis changes and measurements. Gate counts depend on $n$ as well as $L$, $a$ and $M$. A state-dependent query count is not a complete circuit cost.

Let $K_L=(b^L-1)/(aM)$ be the number of non-leaf recursive preparations. A useful complete-work decomposition is

$$
G_{\mathrm{trial}}=
P_LG_{\mathrm{prep}}(n)+C_LG_{\mathrm{collision}}(n)
+K_LG_{\mathrm{known}}(n,a)+G_{\mathrm{reset}}+G_{\mathrm{readout}}.
$$

Here $G_{\mathrm{prep}}$ counts the root preparation's unitary gates, $G_{\mathrm{collision}}$ includes the control phase and its uncomputation, and $G_{\mathrm{known}}$ includes the actual marked-state predicate where used. Reset and readout are counted separately to avoid hiding them inside a query. A controlled whole-register swap has gate work proportional to $n$ for this construction; product-state root preparation also has linear gate work. The marked predicate's primitive count comes from its generated decomposition. The ledger supplies actual counts instead of assigning every known operation unit cost.

### Serial depth and simultaneous width

The sequential mode prepares instructions in turn and reuses reset workspace. This gives a small peak register allocation; its depth includes the full recursively repeated preparation work. For $L>0$, its source-qubit allocation is $n(L+1)+1$, including the common clean control. Level zero uses one $n$-qubit root register. The generated circuit must confirm the allocation and its actual depth.

The parallel mode allocates separate child preparations and a clean control for each non-leaf recursive node. Its source allocation is $nP_L+K_L$. The children have disjoint registers, so their gate-DAG depth can overlap, while the memory collisions inside a node remain sequential. This is a different schedule with larger simultaneous preparation width. Its bounded source/primitive DAG comparison does not include physical routing, idle storage or a factory schedule, and the primary paper's linear memory-query depth cannot be assigned to the sequential circuit.

For the same one-qubit rotation task at $L=2$, $M=1$, the recorded study retains the following comparison:

| Schedule | Source qubits | Primitive instructions | Source DAG depth | Primitive DAG depth |
|---|---:|---:|---:|---:|
| Sequential workspace reuse | 4 | 147 | 25 | 93 |
| Parallel child preparations | 7 | 150 | 15 | 65 |

Both have four root preparations, three collisions and numerical distance $0.008326$ from the ideal recursion. The larger width accounts for the additional parallel controls and initial resets. Gate-DAG depth is not physical runtime, and this comparison supplies no surface-code or spacetime gain.

### Accuracy, shots and physical resources

State preparation error, finite-copy error, inherited instruction error, angle synthesis, measurement statistics and physical faults are separate budget terms. For this unpurified finite-depth construction, let $E_k$ be an upper bound on the trace distance from the ideal recursive state. When $|t|/M\leq1$, a conservative ideal-gate budget is

$$
E_0=0,\qquad
E_{k+1}\leq\min\!\left\{1,
\left[1+a\left(2|t|+\frac{t^2}{M}\right)\right]E_k
+\frac{3at^2}{M}\right\}.
$$

The local collision-versus-unitary trace-distance remainder is bounded by $3\delta^2$. Replacing the instruction by a perturbed state contributes at most $(\delta^2+2|\delta|)E_k$ per collision; the target preparation contributes its inherited $E_k$. Adding the $aM$ collision contributions gives the displayed recurrence. It uses no fixed-point convergence theorem. The report retains the bound's eligibility and its requested-error test separately from the measured numerical circuit residual.

This budget assumes the specified ideal preparation and rotations. It supplies no certificate for floating-point angle rounding, synthesized rotations, the classical sampler or hardware faults. A bound for exact ideal rotations does not certify their later fault-tolerant synthesis.

For an observable estimated with $S$ shots, each shot needs a fresh complete level-$L$ output, followed by its basis change and readout. Its preparation/collision workload is multiplied by $S$. Classical decoding and any measured controller or timing cost must be supplied separately; none is free. A retained-state trace-distance target must be checked directly rather than inferred from one observable.

The configuration's `target_error` is the ideal-state approximation target. It is not a total observable-error target. The illustrative readout uses 512 full-bitstring inverse-CDF draws from the modeled ideal circuit law and reports a separate Hoeffding radius at failure allowance $1/1000$. For a binary event, an ideal-gate state-distance allowance $E_L$ and a valid sampling radius $r$ give the conditional observable allowance $E_L+r$. Setting the state target to $1/20$ therefore does not promise an observable estimate within $1/20$ at that illustrative shot count. A measured-output task must choose the copy and shot budgets together.

The main rotation circuit has 3,416 primitive instructions per complete run, including 245 resets and 90 unsynthesized $R_Z$ occurrences. Projecting 512 fresh quantum runs requires 41,472 root preparations, 125,440 resets and 46,080 such rotations. These are complete quantum-workload counts; the source's readouts are classical draws from its ideal output law, not device measurements.

Actual arbitrary-angle Clifford+T synthesis and its approximation-error certificate remain **unexecuted** for this original source. The subsection below adds a separate allocation for the bit-zero probability task and projects constructed, routed trials in a frozen serialized instrument model. Its empirical T-cost fit supplies neither a synthesized word nor a hardware-accuracy certificate. It does not price retained-state delivery or the fixed-pool controller. A future co-design comparison must preserve the task, output, accuracy, success and physical assumptions, including preparation concurrency and idle memory. The current circuit supplies no qubit/time advantage ratio.

(baseline-original-qdp-conditional-resource)=
:::{note} Preserved original-source baseline

This subsection prices the original known-rotation QDP recursion, a=1, M=8, L=2 and per-wire angle 2/5. Its captured
source is `34664db3bb3a206fbe2a74931679c9e746d927592b4a5b7c8b53c2fa593fa14f` in the v5 source/model packet.
The numerical tables and refusals belong to that source and complete
classical-observable task. Later broader variants have separate input,
output and resource contracts.
:::

### Conditional surface-code cost for the rotation recursion

This resource study constructs and routes complete measured QDP trials for
$n=1,2,4$. It keeps the original per-wire known rotation $2/5$, duration
$t=1/5$, one memory call per level, $M=8$ instructions per call and $L=2$
levels fixed. The schedule prepares instructions sequentially and reuses
reset workspace. Each trial includes $81$ root preparations, $80$
consumed-instruction collisions and final measurement of all $n$ data wires.
All those readouts are charged; bit zero defines the requested probability.
The QDP protocol and Qiskit construction have their existing, separate
credits {cite:p}`qdp_son2025,qdp_qiskit_2_6_2`.

The requested classical output is the probability that this measured bit is
one, within absolute error $1/20$. The ideal-gate collision recurrence gives
the dimension-independent algorithm allowance $1443/40000=0.036075$.
The new allocation additionally reserves $0.0005$ for numerical realization,
$0.002$ for synthesis and $0.01$ for sampling. Their sum is $0.048575$.
Numerical realization and actual synthesis have assumed allowances; this
sum is therefore a conditional output budget. It is not a hardware accuracy
certificate or the paper's asymptotic convergence theorem.

Sampling uses **38,009 fresh complete trials** at failure allowance $0.001$.
The allocation checks the conservative rational inequality
$2/(5001/5000)^{38009}\leq0.001$, which follows from the Hoeffding bound
using $e^x\geq1+x$. Independent identically distributed outcomes remain a
premise. The old 512-shot illustration is a separate diagnostic and does
not supply this accuracy allocation. The physical-failure and unavailable-
factory reserves are $0.0025$ each; the overall declared failure ceiling is
$0.01$.

| System qubits $n$ | Source wires | Routed primitives per trial | Fresh complete trials |
|---:|---:|---:|---:|
| 1 | 4 | 6,104 | 38,009 |
| 2 | 7 | 28,623 | 38,009 |
| 4 | 13 | 124,349 | 38,009 |

These are materialized source counts. Whole-register collision operations
are lowered, nonadjacent CNOTs are routed along a line with explicit
move/apply/restore gates, and input resets, consumed-register resets and
readout remain in the tape. The table shows the finite size dependence of
this construction; three points do not establish a general hardware scaling
law. Its wider routed circuits were not fully quantum-simulated in this
resource study.

The physical projection uses the separately frozen **serialized instrument
scenario**, rather than inheriting the static Grover/PSSPC scenario. For
$W$ source wires and distance $d$, it reserves $4W-1$ logical patches, each
occupying $2d^2-1$ physical qubits, plus one retained factory. The model charges
workspace startup, literal routing, reset/readout, controller reactions,
magic-state transport and injection, and idle exposure during every supply
wait. It uses a $1\,\mu\mathrm{s}$ code cycle, $100\,\mathrm{ns}$ physical
gate/initialization, $500\,\mathrm{ns}$ physical measurement and
$10\,\mu\mathrm{s}$ controller reaction. The retained QDK factory reports
are inputs; this study makes no new QDK call
{cite:p}`resource_qdk_134,resource_litinski_2019,resource_horsman_2012`.

Arbitrary rotations use the empirical PSSPC mixed-fallback mean T-cost fit
identified in [arXiv:2203.10064, Table 1](https://arxiv.org/abs/2203.10064).
The fit's error scalar is not a proved operator-error bound. The model also
assumes explicit Clifford overhead and prices all projected T demand as
T-dagger, including its inverse-frame overhead. The saved $1\times$,
$2\times$ and $4\times$ T-demand scenarios expose this cost sensitivity.
No arbitrary-angle Clifford+T words or worst-case synthesis bound are
produced. Exact binary64 nominal quarter-turn matches are represented by
literal T/S/Z words with a retained scalar-phase ledger and a rational
$\pi$ discrepancy bound; remaining rotations still use the conditional fit.

The following minimum-area retained points use the $1\times$ T scenario.
Runtime is the complete capped trial/factory runtime **given that fixed
T-demand assumption**, rounded to seconds. It excludes offline compilation,
reference and model-computation wall time. The saved record reports those
host timings separately and charges its bounded readout/controller scan.

| $n$ | Physical error $p$ | Distance $d$ | Physical qubits | Conditional runtime (s) |
|---:|---:|---:|---:|---:|
| 1 | $10^{-4}$ | 15 | 159,395 | $5.20338\times10^5$ |
| 2 | $10^{-4}$ | 15 | 164,783 | $1.18592\times10^6$ |
| 4 | $10^{-4}$ | 15 | 175,559 | $3.42424\times10^6$ |
| 1 | $10^{-3}$ | 29 | 630,375 | $8.61300\times10^5$ |
| 2 | $10^{-3}$ | 31 | 743,427 | $2.00983\times10^6$ |
| 4 | $10^{-3}$ | — | No retained feasible candidate | — |

The catalog contains fourteen retained calibrations: distances $11,15$ at
$p=10^{-4}$ and $25,29,31$ at $p=10^{-3}$. Missing distances remain
unavailable. A configured maximum distance of $49$ supplies no additional
calibration. One common factory/machine serves the whole workload, with a
global exact-rational retry cap; selecting a different factory for each
trial would change the scenario. No retained candidate means that this
catalog fails the declared model reserves, rather than that QDP is
physically impossible.

Use the [complete study](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/downloads/baseline-instrument-v5/study.json),
[declared cases](../../downloads/baseline-instrument-v5/case-plan.json),
[all Pareto points and sensitivities](../../downloads/baseline-instrument-v5/pareto.csv)
and [source/model archive](../../downloads/baseline-instrument-v5/packet.zip).
The [scaling figure](../../downloads/baseline-instrument-v5/scaling.svg)
retains unavailable points alongside constructed cases. Saved verification
authenticates source transformations and recomputes the declared model; it
does not simulate these wider circuits, synthesize their rotations or renew
hardware/formal acceptance.

This allocation prices a classical bit-probability output. General state
handoff, tomography, application input loading, mixedness reduction, hybrid
unfolding and other schedules need their own intakes. A later co-design
comparison must keep this input, output, accuracy, success, coefficients,
copy schedule and physical assumptions fixed, and preserve this baseline.
No QDP-specific Lean proof or Python-to-proof correspondence is added.

## Classical simulation and formalization

The bounded density-matrix simulator executes the actual source and primitive channels. An independent matrix recursion constructs the ideal and finite-copy answers without using that circuit implementation. The root and instruction states remain separately represented, allowing inherited errors and correlations to be checked.

Circuit generation and dense simulation have different limits. The materialization contract allows up to four system qubits, three recursive levels, two memory calls per level and 16 copies per call, subject to a 16-source-qubit cap and separate 100,000-operation source and primitive caps. These are limits, not promises that every combination is accepted. Dense simulation has an eight-qubit cap and an additional pre-allocation work cap of $8{,}000{,}000$ operation-weighted density-matrix entries, applied to both source and primitive representations. Wider circuits may be generated without being simulated; such rows must be labeled generation-only. A simulator or notebook finishing successfully does not establish scalable performance or prospective hardware confidence.

No QDP-specific Lean proof has been reproduced. The primary paper's theoretical statements and an algebraic identity checked numerically are distinct from a machine-checked proof of this implementation. The [size/schedule catalogue](../../assets/generated/simulation/quantum-dynamic-programming/scaling.json) records generated and refused workloads separately from numerical simulations.

![Generated complete-trial instruction scaling](../../assets/generated/simulation/quantum-dynamic-programming/scaling.svg)

## Software and sources

The QDP circuit, reference and documentation are original handbook implementations. Circuit construction and bounded quantum-state calculations use **Qiskit 2.6.2**, under **Apache-2.0** {cite:p}`qdp_qiskit_2_6_2`; the Python 3.12 environment and exact dependencies are locked. No `qibo-qdp` implementation has been adopted for this implementation. Any later reuse must identify its actual license, immutable revision and modifications.

The primary method is Son, Gluza, Takagi and Ng, *Quantum Dynamic Programming*, published **May 7, 2025** {cite:p}`qdp_son2025`. The article's figures and text are not part of our public packet.

## References

```{bibliography}
```

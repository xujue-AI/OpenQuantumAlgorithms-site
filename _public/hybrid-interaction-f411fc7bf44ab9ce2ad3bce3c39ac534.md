---
title: "Hybrid Trotter and qDRIFT in the interaction picture"
description: "Literal frame evolution, independently sampled finite-time channels, a complete two-qubit check and source scaling."
downloads:
  - file: ../../notebooks/simulation_hybrid_interaction.ipynb
    title: "Hybrid interaction-picture notebook"
  - file: ../../assets/generated/simulation/hybrid-interaction/packet.zip
    title: "Circuit source and bounded evidence"
---

## Motivation and intuition

A large Hamiltonian term need not be the hard part of a simulation. When its
evolution is simple, moving into its rotating frame can leave smaller terms to
simulate. Rajput, Roggero and Wiebe combine this change of frame with ordered
Trotter factors and continuous qDRIFT: each factor evolves at a classically
sampled time within its segment {cite:p}`hybrid_ip_rrw2022`.

The quantum output is an **averaged channel**. Individual trajectories are
unitary, while forgetting the random times generally gives a mixed state.
A circuit for one favorable trajectory does not validate that channel.

:::{note} Implementation and resource scope
This page implements the paper's Section 3 Trotter/continuous-qDRIFT route,
with a finite dyadic time sampler and its own discretization bound. Literal
small circuits and their complete averaged channel are checked against an
independent matrix reference. Larger rows generate complete gate sources.

Continuous rotations are represented as floating angles. Certified numeric
angle errors, Clifford+T synthesis, physical factories/layouts and hardware
readout remain separate work. The supplied arbitrary-input evolution circuit
has no postselection; the initialized measured trial is a separate consumer.
The raw companion notebook remains unexecuted until the coordinator's real
kernel gate. No QPE, physical-speedup or formal-correctness claim follows.
:::

## Fundamental algorithm and complexity

The implemented family is

$$H=A+B+C,\qquad A=a\sum_{q=0}^{n-1}Z_q,\qquad
B=bX_0X_1\cdots X_{n-1},\qquad C=cY_0.$$

The input specifies $n,a,b,c$, total time $t$, segment count $r$ and dyadic
time precision $s$. Both residual coefficients are nonzero. Binary basis
indices are little endian; Pauli lists in the records start at qubit zero.
The generator accepts bounded rational coefficients and separates its source
cap from its three-qubit density/channel simulator.

Set $\Delta=t/r$ and $M=2^s$. In chronological segment order, apply the
ordered $B$ factor followed by the $C$ factor. For each factor independently,
draw $q\in\{0,\ldots,M-1\}$ with probability $1/M$ and set

$$\tau_{j,q}=\Delta\left(j+\frac{q+1/2}{M}\right).$$

For $K=B$ or $C$, the actual factor is

$$W_K(\tau)=e^{+iA\tau}e^{-iK\Delta}e^{-iA\tau}.$$

Its circuit first applies $e^{-iA\tau}$, then the residual evolution, then
$e^{+iA\tau}$. The final $e^{-iAt}$ returns the complete result to the
laboratory frame. There are two independent time draws per segment, not a
term draw from the combined Hamiltonian.

The finite component channel is

$$\mathcal C_{K,j}(\rho)=\frac1M\sum_qW_K(\tau_{j,q})\rho
W_K(\tau_{j,q})^\dagger.$$

The complete channel composes these independently normalized components in
their chronological order and then the final frame. Composition includes all
$M^{2r}$ complete time paths without materializing an exponentially long
trajectory table. A tiny exhaustive path check is also supplied. Reusing one
time label for both factors changes this law and is retained as a failure
control.

### Important variants

The [qubitization variants](hybrid-qubitization.md) provide separately scoped
continuous-qDRIFT/qubitization and Trotter/qDRIFT/qubitization circuits with
actual PREPARE/SELECT, GQSP, complete amplification and ancillary accounting.
Their two-qubit numerical checks use a distinct four-term Hamiltonian and
time $T=1/8$. Their phase and representation error allocations remain
conditional, and certified synthesis and complete physical costs remain open.
This Section 3 Pauli-exponential circuit keeps its own input, $t=1/4$,
averaged-channel contract and resource ledger.

The [structured Dyson page](interaction-dyson-structured.md) supplies a
different coherent LCU method. Its controlled-unitary and phase conditions are
separate from the averaged channel on this page. Replacing a unitary by its
negative leaves its uncontrolled channel unchanged, so channel accuracy alone
cannot certify a relative phase for controlled evolution or QPE.

## Accuracy and output contract

The paper's general Trotter/qDRIFT result separates a cross-term splitting
error from the continuous-qDRIFT errors. Here a conservative bound valid for
independent times is $c_\times=2|bc|$. We use that triangle bound rather than
identifying two different sampled times inside a commutator.

For the **ideal real-angle** continuous-time channel, telescoping the unitary
Trotter and continuous-qDRIFT errors gives the diamond-norm upper bound

$$\epsilon_{\rm continuous}\le\frac{t^2}{r}
\left(2|bc|+4(b^2+c^2)\right).$$

The frame-conjugated residuals have derivative bounds
$\mu_B\le2|ab|n$ and $\mu_C\le2|ac|$. A midpoint cell has mean displacement
$\Delta/(4M)$ under its uniform continuous time law. The unitary Duhamel
bound and the factor of two converting unitary error to channel diamond
error therefore give

$$\epsilon_{\rm grid}\le
\frac{(\mu_B+\mu_C)t^2}{2rM}.$$

Every component is a channel, so their errors telescope without multiplying
state norms. The total declared ideal channel error is the sum of these two
bounds. Trace distance of a delivered state is at most half the diamond
bound, and a norm-one Pauli expectation changes by at most the diamond bound.
These mathematical bounds do not certify the finite floating-angle source
or a future synthesized word.

Unlike the continuous oracle complexity, the finite time precision depends
on $a$ and the support size. Angle formation, frame gates and their synthesis
still cost work. Removing $A$ from one query bound is not an end-to-end
independence claim for the large coefficient.

## Small circuit and independent classical check

The prescribed example has $n=2$, $a=4$, $b=1/5$, $c=3/20$, $t=1/4$,
$r=8$, $M=4$, and explicitly prepares $|+\rangle_0|0\rangle_1$.
It has **64 component time branches** and $4^{16}$ complete time paths.
Every component operator is obtained from the actual H/S/S-dagger/CX/RZ
circuit and compared in absolute complex phase with an independent closed
Pauli exponential. The complete channel is compared with an independent
component-mixture reference and with exact matrix-exponential evolution of
the full Hamiltonian. No dense evolution matrix constructs a gate.

The exact ideal error allocations are

| Contribution | Bound |
|---|---:|
| Trotter splitting | $3/6400$ |
| Continuous qDRIFT | $1/512$ |
| Finite midpoint sampler | $11/2560$ |
| Total ideal diamond bound | $43/6400=0.00671875$ |

![Complete initialized two-qubit trial, including all eight segments and output readout](../../assets/generated/simulation/hybrid-interaction/complete-circuit.svg)

The [complete trial QASM](../../assets/generated/simulation/hybrid-interaction/complete-trial.qasm)
has all initialization, basis changes, parity computation/uncomputation,
frame rotations and two output measurements. Its retained-state counterpart
contains the full evolution without resetting or measuring an unknown input.
The source uses no work ancilla and performs no acceptance filtering.

The [endpoint record](../../assets/generated/simulation/hybrid-interaction/endpoint.json)
retains every component branch, its probability and complex-column residual,
the whole channel/output errors, complete trajectory probabilities and the
source counts. These are bounded floating-point CPU checks, with no hardware
shots or synthesized phase-word execution. The failure controls distinguish
wrong frame signs and shared versus independent time labels.

The producer observed maximum absolute component-column error
$6.70\times10^{-16}$ and full-channel entry error $1.08\times10^{-14}$ against
the independent finite reference. Against exact full-Hamiltonian evolution,
the delivered-state trace distance was $2.011\times10^{-4}$ and the $Z_0$
expectation error was $1.824\times10^{-5}$. A numerical Choi trace-norm upper
bound on channel diamond error was $0.001601$; this is a floating-point bound
calculation, not an interval certificate or exact diamond-norm optimum.

## End-to-end logical resources and size scaling

All frame rotations are retained as source operations. One complete trial has

$$N_{\rm operations}=r(8n+4)+3n+1,$$

including $n$ resets, one Hadamard input preparation, the final frame and $n$
output measurements. Its logical space is $n$; parity computation borrows the
data wires and uncomputes every CX. The counts are

| Primitive | Count per complete trial |
|---|---:|
| RZ | $r(4n+2)+n$ |
| H | $2r(n+1)+1$ |
| CX | $2r(n-1)$ |
| S and S-dagger | $r$ each |
| Reset and measurement | $n$ each |

For the two-qubit example this is **167 operations**, including **82
unsynthesized RZ occurrences**. Time sampling charges $2rs$ random bits,
$2r$ dyadic midpoint calculations and storage of the complete time words.
Every frame/residual angle must be formed and sent to the gate controller.
The seeded Python sampler is an original reproducibility diagnostic, not a
certificate of independent physical random bits.

For an optional classical $Z_0$ output with absolute error $0.05$, statistical
allocation $0.025$, algorithmic sampling failure $0.01$ and a **prospective**
synthesis-bias reserve $0.01$, Hoeffding's inequality provisions **16,955 full
trials**. This charges **2,831,485 operations**, **542,560 random bits** and
**33,910 readout bits**. The plan has not executed those trials and its
synthesis reserve is unrealized. Early observed success would not reduce its
provisioned work. Unsupported accuracy requests retain a refusal and no
repetition price.

The scaling generator produces complete sources for $n=2,4,8,16,32,64$.
It fixes $a,b,c,t,r=8$ and requests ideal averaged-channel error at most
$0.01$, increasing $M$ as needed. With $r$ fixed, primitive time is $O(rn)$,
space is $O(n)$, and this bound requires $M=O(n)$, hence $s=O(\log n)$.
The rows are **generation only**; no larger output law, fixed physical quality
or physical crossover is inferred.

### Frozen surface-code baseline

The separate conditional physical study below uses the [frozen baseline](../../appendices/fault-tolerance.md)
on the same Hamiltonian, output error, success, state preparation and readout
task. The complete repetition workload must consume actual rotation words,
magic-state factories, logical exposure, Clifford gates, resets, measurements,
transport and classical control. The physical fields in the original source packet remain null; the new resource records are separate.
Routing, certified synthesis, factory scheduling, physical failure and
controller/host elapsed time are prominent exclusions, not zero-cost inputs.
No baseline parameter or old physical acceptance is changed by this source.

```{include} ../../fragments/resources/20261125/hamiltonian-hybrid-interaction-surface.md
```

## Reproduce, simulate and formalize
The circuit code is original project code under MIT. Qiskit **2.6.2** supplies
the primitive circuit representation, QASM export and bounded Operator and
DensityMatrix replay {cite:p}`hybrid_ip_qiskit_2_6_2`. NumPy **2.5.4** and
SciPy **1.18.1** provide an independent matrix reference; Matplotlib **3.11.2**
draws the original circuit. Use Python **3.12.14** and the provided lock.
No upstream implementation of the hybrid protocol is claimed as adopted.

```bash
PYTHONPATH=src python scripts/generate_hybrid_interaction.py \
  --output /tmp/hybrid-interaction-fresh --scaling --figures
PYTHONPATH=src pytest tests/test_hybrid_interaction.py
```

Source-only requests keep output validation false. The source cap is 64
qubits, 256 segments, ten time bits and 50,000 complete operations; the
channel simulator is independently capped at three qubits and 1,024
component operators. Neither generator nor simulator truncates a source and
calls it complete.

No method-specific Lean proof or source-to-formal-model correspondence has
been reproduced for this implementation. The independent classical checks
are runnable numerical verification, not a theorem. Actual notebook execution,
source/package build checks and live publication are separate coordinator
gates; all original project obligations remain in scope.

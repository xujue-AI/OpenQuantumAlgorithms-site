---
title: "Hybrid interaction-picture simulation with qubitization"
description: "Two constructed randomized-channel variants with signed Pauli access, GQSP, complete amplitude amplification and explicit error/resource limits."
downloads:
  - file: ../../notebooks/simulation_hybrid_qubitization.ipynb
    title: "Hybrid-qubitization notebook"
  - file: ../../assets/generated/simulation/hybrid-qubitization/packet.zip
    title: "Source, circuits and bounded evidence"
  - file: ../../assets/generated/simulation/hybrid-qubitization/packet-manifest.json
    title: "Source and evidence manifest"
---

## Motivation and intuition

An interaction picture can remove a large, easily implemented part of a
Hamiltonian before approximating its residual dynamics. Randomizing the time
at which a residual evolution is applied gives a mixed quantum channel.
Qubitization supplies the residual evolution from constructed Pauli access.
Rajput, Roggero and Wiebe combine these ingredients in two Section 4 methods
{cite:p}`hyb_qbit_rajput2022`.

This page implements both methods on the same input. Generalized quantum
signal processing (GQSP) is our newer implementation of their walk
spectral-transform step {cite:p}`hyb_qbit_gqsp2024`. Each sampled component
contains a complete circuit, including access preparation and unpreparation.
Every ancillary outcome is retained and then discarded by reset. The output
is an unconditional data channel.

:::{note} Bounded numerical checks and conditional budgets
The retained two-qubit study compares actual primitive operators, complete
Kraus maps and all finite time-component choices with independent matrix
calculations. It also checks separate short complete reset/readout circuits.
The full default channels are evaluated by composing those component maps;
their many complete time paths are not enumerated.

The reported diamond-error allocations are **conditional projections**. They
combine rational truncation/sampling terms with numerical phase reconstruction
and an unverified representation reserve. They are not interval-certified
source, backend, synthesis or hardware bounds. Larger sources are generated
only. The companion notebook awaits real-kernel execution, and physical
resources were uncomputed in the original packet; the separate retained-cache study below evaluates conditional costs.
:::

## Task, fundamental algorithm and important variants

For $n\ge2$, the supplied family is

$$
H=A+H_1+H_2,\qquad A=4\sum_{q=0}^{n-1}Z_q,
$$

$$
H_1=\frac15X^{\otimes n}+\frac3{20}Y_0,\qquad
H_2=\frac18Z_0X_1+\frac1{10}Y_1.
$$

The terms within each residual block do not commute, and the blocks do not
commute with one another. Pauli strings in the code use Qiskit's convention:
the rightmost letter acts on qubit zero. The primary
case has $n=2$, an actual reset/H preparation of $|+\rangle_0|0\rangle_1$,
time $T=1/8$, $r=8$ segments and $M=4$ midpoint choices per sampled time.
Its requested evolution-channel error is $1/100$ in the declared
conditional model. Channel comparisons concern evolution after the fresh
input preparation; complete-trial costs also include initialization and
readout. This structured teaching family is not an advantage
benchmark or a generic Hamiltonian oracle.

Write $\Delta=T/r$ and
$t_{j,m}=\Delta(j+(m+1/2)/M)$. A sampled component applies, chronologically,

$$
e^{-iAt_{j,m}},\quad \widetilde U_B(\Delta),\quad e^{+iAt_{j,m}},
$$

then resets every access/GQSP ancilla. After all segments, the final
laboratory-frame $e^{-iAT}$ is applied. All frame gates are actual $R_Z$
instructions. The two variants differ in their residual component:

| Variant | Residual evolution per segment | Independent time words |
|---|---|---:|
| Continuous-qDRIFT/qubitization | One qubitized $H_1+H_2$ component | $r$ |
| Trotter/qDRIFT/qubitization | Ordered qubitized $H_1$, then $H_2$ | $2r$ |

Under independent ideal fair bits, each midpoint has probability $1/M$.
The source emits a separately seeded schedule for reproducibility. That PRNG
transcript is not a randomness or hardware-confidence certificate. Sharing
one time word between the two Trotter components would change the channel.
The [earlier Trotter/continuous-qDRIFT page](hybrid-interaction.md) has its own
two-term Hamiltonian and time; its figures and prices do not transfer to this
four-term comparison.

### Actual access, GQSP and complete amplification

For a residual block $B=\sum_\ell c_\ell P_\ell$, let
$\alpha=\sum_\ell|c_\ell|$. PREPARE uses actual binary-tree rotations for
$\sqrt{|c_\ell|/\alpha}$. Signed SELECT applies the corresponding Pauli and
coefficient sign, then the literal inverse PREPARE is applied. With
$\Pi_0$ the zero-index projector, the constructed Hermitian block encoding
$\mathcal B$ and walk are

$$
\Pi_0\mathcal B\Pi_0=B/\alpha,\qquad
W=(2\Pi_0-I)\mathcal B.
$$

The controlled walk retains its inactive branch and the reflector's conditional
minus sign. The data and indices remain in the signal throughout the GQSP
sequence. No dense evolution matrix constructs a gate.

The local phase recipe truncates the Jacobi–Anger Laurent expansion at
exponents $-2,\ldots,2$. Multiplying by $w^2$ gives a degree-four polynomial
for GQSP; the source then applies the actual inverse offset $W^{-2}$.
Bessel coefficients are formed from bounded rational series. Numerical
complementary-polynomial construction and SU(2) peeling produce the emitted
Euler rotations. The polynomial scale is chosen just below $1/2$, with its
exact rational value recorded for each residual block.

Let $\mathcal A$ be the complete resulting circuit, including access indices
and the GQSP flag. The source constructs

$$
\mathcal V=-\mathcal A R_0\mathcal A^\dagger R_0\mathcal A,
\qquad R_0=I-2\Pi_0,
$$

where this $\Pi_0$ requires **all** ancillary wires to be zero. The two
reflections, full inverse and four-Clifford realization of the leading scalar
minus are emitted and counted. This is a complete dilation. No success flag
is selected, no failed input is retried, and no output normalization discards
leakage.

## Small circuit and independent answer

```{figure} ../../assets/generated/simulation/hybrid-qubitization/literal-controlled-walk.svg
:alt: Literal zero-controlled qubitization walk with coefficient preparation, signed Pauli SELECT, unpreparation and the conditional zero-index reflector.

One actual controlled walk for the four-term residual. It is a component of
the full amplified trajectory; the complete QASM files expose every repeated
component, reset and readout.
```

The independent reference constructs Pauli matrices, binary-tree preparation
matrices, the full polynomial matrix and both OAA reflections. Actual primitive
operators are compared across every complex column, without fitting a phase.
All ancillary Kraus outcomes are retained. The default channel then composes
every independently sampled component map and the final frame.

| Same primary input and time | Continuous/qubitization | Trotter/qubitization |
|---|---:|---:|
| Complete source qubits | 5 | 4 |
| Complete source operations | 30,925 | 15,035 |
| Ancillary reset stages | 8 | 16 |
| Total reset instructions | 29 | 36 |
| Full final readout bits | 5 | 4 |
| Independent time bits | 16 | 32 |
| Prepared-data trace distance to exact evolution | $0.00129722$ | $0.000994580$ |
| Absolute $Z_0$ discrepancy | $0.000260691$ | $0.0000992496$ |

These numerical state discrepancies concern the prepared $|+0\rangle$ input;
they do not prove a worst-case diamond bound. The full record also retains
loose Choi-based numerical upper estimates. Separate direct density replays
use $T=1/64$, one segment and two midpoint choices so the complete circuit
stays below the ten-thousand-operation replay cap. They validate their own
reset/trace source and do not claim that the default long trajectory was
replayed gate by gate.

The [endpoint record](../../assets/generated/simulation/hybrid-qubitization/endpoint.json)
and [complex operator/channel arrays](../../assets/generated/simulation/hybrid-qubitization/full-channel-and-operator-arrays.json.gz)
retain all numerical residuals and reference definitions. A quantum output
state is produced by the circuit; the reference density matrices are classical
checks, not free quantum input oracles.

## End-to-end error and resource analysis

For the exact input family, put
$\lambda_1=7/20$, $\lambda_2=9/40$ and $\lambda=23/40$. The conservative
commutator/derivative envelope is
$\mu=2|a|(n|b|+|c|+|d|+|e|)$. The source keeps independent-time commutators
under this triangle envelope. Here $a=4$ and $b,c,d,e$ are the four displayed
residual coefficients.

The exact rational sampling contributions at the primary parameters are:

| Contribution | Continuous/qubitization | Trotter/qubitization |
|---|---:|---:|
| Continuous-qDRIFT | $529/204800$ | $277/204800$ |
| Trotter splitting | $0$ | $63/204800$ |
| Finite midpoint sampler | $31/20480$ | $31/20480$ |
| Conditional OAA/phase projection, all segments | $0.00379730$ | $0.00200663$ |
| Total conditional projection | $0.00789398$ | $0.00518046$ |

### Why resetting leakage still has a cost

Writing $A_0$ for the base circuit's zero-ancilla block, amplification gives
$G=3A_0-4A_0A_0^\dagger A_0$. If $\|A_0-sU\|\le\delta$ and
$m=\min(1,s+\delta)$, the source uses

$$
\epsilon\le |1-(3s-4s^3)|+
\bigl[3+4(m^2+sm+s^2)\bigr]\delta.
$$

Our conditional channel argument uses the full zero-ancilla block $G$ of
$\mathcal V$. If $\|G-U\|\le\epsilon<1$ for the intended residual unitary,
unitarity gives
$\sum_{a\ne0}K_a^\dagger K_a=I-G^\dagger G$. Its norm is at most
$2\epsilon-\epsilon^2$. The good-map discrepancy is at most
$2\epsilon$, and the complete reset channel is therefore within
$4\epsilon$ in diamond norm. The corresponding input-isometry norm bound
is $\sqrt{2\epsilon}$. This is an original conditional derivation used in
the ledger, not a mechanized implementation proof.

The code's $\epsilon$ projection combines rational Bessel/truncation and
coefficient-cast bounds, numerical phase-coefficient reconstruction, and a
$10^{-12}$ representation reserve. The latter two components have no uniform
interval/backend certificate. Passing the numerical source checks does not
discharge that condition. Actual rotation synthesis and physical faults need
their own contributions before this becomes an end-to-end hardware bound.

### Complete workloads and size scaling

Every base spectral transform contains six actual signal queries: four
controlled calls and two inverse-offset calls. Complete amplification uses
eighteen signal queries. Each query pays for coefficient preparation,
SELECT, unpreparation and a walk reflector. The primary continuous source
therefore contains 144 calls to each access stage; the Trotter source contains
288. OAA adds 16 and 32 separate zero-ancilla reflections, respectively.

The known T/T-dagger counts are **partial**: 2,128 and 4,032 per complete trial.
The sources also contain 11,386 and 2,226 continuous rotation occurrences.
Physical comparison requires their synthesis words and a common
layout/controller model because these instruction mixes differ.

The conditional $Z_0$ readout plan reserves 16,955 complete trials, statistical
error $0.025$ and ideal IID sampling failure $0.01$, with an unexecuted
representation/synthesis bias reserve $0.005$. Every trial repeats all resets,
PREPARE/SELECT/inverse/OAA gates, time-label generation and full readout.
No allocated work is removed after an early success; this channel has no
acceptance/retry branch. These trials are projected, not sampled QPU results.

The parameterized generator has separate limits: at most 32 data qubits,
64 segments, ten time bits, 50,000 operations per amplified core and 400,000
operations per complete trial. Matrix/channel checks instead admit at most
two data and five total qubits, with at most 10,000 core or short-complete
operations. The source grows linearly with $n$ at fixed segment count,
four-term residual and phase degree. Its dyadic time mesh increases as needed
to retain the conditional error target.

```{list-table} Generated source sizes; output states are not simulated
:header-rows: 1

* - Data qubits
  - Continuous source: wires / operations
  - Trotter source: wires / operations
* - 2
  - 5 / 30,925
  - 4 / 15,035
* - 4
  - 7 / 38,355
  - 6 / 18,081
* - 8
  - 11 / 53,215
  - 10 / 24,173
* - 16
  - 19 / 82,935
  - 18 / 36,357
* - 32
  - 35 / 142,375
  - 34 / 60,725
```

These size rows are generation-only records. The primary two-qubit numerical
checks above are a separate evidence event.

The separate [resource-scaling record](../../assets/generated/simulation/hybrid-qubitization/resources/resource-scaling.json)
supplies dependency depth and width-times-depth from the actual source.
Those units count primitive/reset/readout steps, not physical gate durations.
Classical midpoint arithmetic, coefficient/phase compilation, source
serialization, final scoring and external input I/O must also be accounted
for; their processor latencies are unmeasured here.

```{figure} ../../assets/generated/simulation/hybrid-qubitization/resources/logical-scaling.svg
:alt: Actual complete primitive-operation counts and logical width times dependency depth for both variants at two through thirty-two data qubits.

The ten retained source constructions count complete trials. These axes use
abstract primitive steps; physical durations and larger output checks remain
separate. The plot reads the frozen resource rows without regenerating them.
```

### Fault-tolerant baseline and formalization

The [frozen surface-code assumptions](../../appendices/fault-tolerance.md)
remain unchanged. Physical qubits, runtime, code distance and factories are
null in the original contribution; the separate retained-cache resource increment below supplies its own evaluated records. Mapping requires complete rotation synthesis,
logical exposure, reset/readout/controller faults, idle/storage, routing and
factory allocation at the same input, time, accuracy and success assumptions.
No price is borrowed from another simulation or factoring source. No
Lean/Rocq correspondence proof was adopted or reproduced for these circuits.

```{include} ../../fragments/resources/20261125/hamiltonian-hybrid-qubitization-surface.md
```

## Reproduce and inspect
The [companion notebook](../../notebooks/simulation_hybrid_qubitization.ipynb)
constructs bounded cores, draws the controlled walk, checks both full channels,
and reads larger source/resource rows. It has six original code cells and
remains unexecuted with a real kernel in this contribution.

From the complete downloaded packet, use the supplied Python 3.12 environment
lock and a new output directory:

```bash
PYTHONPATH=code/src python -B code/scripts/generate_hybrid_qubitization.py \
  --output /tmp/hybrid-qubitization-new --scaling --figures
```

Source-only generation is a separate mode:

```bash
PYTHONPATH=code/src python -B code/scripts/generate_hybrid_qubitization.py \
  --n 32 --source-only --output /tmp/hybrid-qubitization-n32-new
```

The implementation and explanation are original project MIT work, with exact
copies of the project's GQSP/access support modules. The retained environment
uses Qiskit 2.6.2, NumPy 2.5.4, SciPy 1.18.1 and Matplotlib 3.11.2. These
packages provide gates, numerical references and figures; no upstream
hybrid-algorithm implementation or physical result is adopted. The method
reference is the retained arXiv version 3 of Rajput–Roggero–Wiebe, alongside
the published GQSP characterization. No newer-version check is claimed here
{cite:p}`hyb_qbit_rajput2022,hyb_qbit_gqsp2024`.

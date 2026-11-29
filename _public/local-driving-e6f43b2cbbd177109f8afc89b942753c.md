---
title: "Local driving with explicit rewind"
description: "Primitive forward/coupling/rewind/reset circuits, bounded interacting Pauli access and independent finite-channel checks."
---

:::{note} Implementation status: bounded digital protocol

The forward evolution, complex local coupling, backward system evolution and
bath reset are actual primitive circuits. Five tiny cases, including an
interacting two-spin Hamiltonian, have independent unitary, all-Kraus and
two-round reset-density checks. A separate twelve-spin source was emitted
without simulation. The finite output, stationary bias, continuum diagnostic
and projected sampling workload remain distinct.

General mixing/accuracy guarantees, unrestricted Hamiltonian or non-Hermitian
proposal access, rotation synthesis and physical resource estimation remain
open. The interacting example's Gibbs trace distance is about 0.763; its
implemented channel is not a validated accurate Gibbs preparation.
:::

## Motivation and relation to the method

Hahn, Parameswaran and Placke prepare thermal states by driving local
system--ancilla couplings, discarding the ancillas and repeating the induced
channel {cite:p}`frontier_thermal_local_driving_2026`. Their Sections IV.A--C
describe the full forward/rewind protocol. The weak-coupling approximation
contains a physical Lamb shift; it does not automatically supply the exact
KMS correction of the [filtered-jump sampler](detailed-balance-gibbs.md).
Mixing time and finite pulse/coupling errors remain assumptions to establish.

This original implementation realizes a finite digital form of that full
protocol. It does not use the optional quasiparticle simplification to omit
rewinding. The earlier [reusable-bath examples](reusable-bath.md) have different
pulses, bath frequencies and component evidence, which are preserved.

## Inputs, pulse and time-frame convention

Use $\hbar=1$, a real local Pauli Hamiltonian $H$, Hermitian Pauli proposals
$A_a$, and one bath qubit per proposal, with $H_B=0$. Every bath starts in
$|0\rangle$. The joint Hamiltonian is the paper's Eq. (16):

$$
H_{SB}(t)=H+J\sum_a\left[f(t)B_a^\dagger A_a+f(t)^*B_aA_a\right].
$$

We specify $B_a^\dagger=|1\rangle\langle0|$ by its matrix action in the SDK
basis. Then the bath factor is $\Re(f)X+\Im(f)Y$, avoiding an implicit choice
of raising/lowering Pauli convention. The shifted Gaussian of Eq. (25) is

$$
f(t)=\sqrt{\frac{2}{\pi\sigma^2}}
\exp\!\left[-\frac{2(t-i\beta/4)^2}{\sigma^2}\right],
\qquad -T/2\le t\le T/2.
$$

The source uses the centered interaction-picture convention

$$
V=e^{iHT/2}U_{SB}(T/2,-T/2)e^{iHT/2}.
$$

Thus it includes a backward half before the pulse and another backward half
afterwards, totaling backward time $T$. A chronological post-only rewind
$e^{iHT}U_{SB}$ is boundary-conjugate to $V$. They have the same diagonal
population contract here for an input commuting with diagonal $H$, but they
must not be identified as the same coherent-input channel. The tests check
that conjugacy and that omitting rewind changes a coherent input.

For interacting $H$, both forward and backward accesses use explicitly
recorded symmetric Pauli products; they approximate rather than exactly
exponentiate $H$. Their separate finite/continuous discrepancy is retained.

## Explicit primitive construction

Write $f(t)=|f(t)|e^{i\phi(t)}$ at each midpoint, with $\Delta t=T/L$.
For a noninteracting spin $H=hZ/2$, $A=X$, each step is

$$
e^{-iH\Delta t/2}
e^{-iJ|f|X_S(\cos\phi X_E+\sin\phi Y_E)\Delta t}
e^{-iH\Delta t/2}.
$$

The free halves are $RZ_S(h\Delta t/2)$. The middle's chronological gates
are $RZ_E(-\phi)$, an XX rotation, then $RZ_E(\phi)$. The XX rotation is
H on both wires, CX, $RZ_E(2J|f|\Delta t)$, CX, and H on both wires.
Every step therefore emits five RZ, four H and two CX gates. Both rewind
halves are explicit system RZ gates. Bath discard/reset ends every round.

The interacting generator accepts the actual Pauli terms and proposals.
It lowers each Pauli exponential using H or S-dagger/H basis changes,
a CX parity ladder, one RZ, the inverse ladder and inverse basis changes.
Forward midpoint layers contain every Hamiltonian and coupling half in
forward/reverse order. Backward half-access contains the same Hamiltonian
product with negative signs. At $J=0$ it cancels the same digital free access.
No dense Hamiltonian, channel or state-preparation matrix is inserted as a
quantum gate. Hamiltonian-label character $j$ acts on system wire $q_j$;
bath wire $n+a$ belongs to proposal $a$.
The API's `excited` input name denotes the computational all-zero state;
it is an energy eigenstate only in the positive-field noninteracting example.

```{figure} ../../assets/generated/simulation/local-driving-20261118-checked/circuit.svg
:name: local-driving-cycle
:alt: Original two-wire complete trial macro with input reset, two half rewinds, complex midpoint coupling steps, bath discard/reset repeated 128 times, and final system Z readout.

Original macro for the emitted one-spin source. The boxes group actual
primitives; the full QASM below exposes every gate and reset. The long
128-round source was emitted, not evolved gate by gate as a density circuit.
```

## Executed finite checks and output quality

The recorded one-spin default has $h=1$, $\beta=1$, $\sigma=0.5$, $T=4$,
$J=0.2$, $L=64$, $K=128$, and reset-prepared excited input $|0\rangle$.
The Gibbs target is $\langle Z\rangle_\beta=-\tanh(1/2)$. An independently
constructed finite round gives down/up probabilities $d,u$ and

$$
z_{k+1}=(1-d-u)z_k+u-d,\qquad
z_*=(u-d)/(u+d).
$$
For diagonal inputs the recurrence is an analytic contract of this defined
finite channel, with transient term $(z_0-z_*)(1-d-u)^K$. Its numeric
parameters are diagnostics, not interval-certified enclosures. The finite
stationary Gibbs bias and finite-round transient are reported separately.

| Saved default quantity | Result |
|---|---:|
| Down / up probabilities | 0.0596142087623 / 0.0218348908805 |
| Finite stationary Z | −0.463839601020 |
| Independent R128 Z | −0.463811886550 |
| Gibbs target Z | −0.462117157260 |
| Finite output absolute Z bias | 0.001694729290 |
| Stationary absolute Z bias | 0.001722443760 |
| Analytic-recurrence versus channel-power residual | $5.20\times10^{-13}$ |
| Round versus continuous-window unitary entry diagnostic | 0.000196410302 |

The interacting case uses $H=0.7Z_0+0.4X_0X_1+0.23Z_1$, proposals
$X_0,X_1$, $\beta=1$, $\sigma=0.5$, $T=4$, $J=0.2$, $L=16$, $K=16$ and
a known plus product input. Its independent powered state has Gibbs trace
distance **0.763023173458**, using the one-half trace-norm convention. That
poor preparation result is preserved. Finite circuit/reference agreement is
not a mixing or output-accuracy guarantee.

Across the five checked tiny cases, maximum round-unitary, full-channel and
actual two-round reset-density entry residuals are respectively
$4.53\times10^{-14}$, $8.56\times10^{-14}$ and $7.75\times10^{-14}$.
The check builds all environment Kraus outcomes and all matrix-unit channel
entries, retains raw negative Choi roundoff and verifies completeness.
Independent matrices reconstruct the complex Gaussian and Pauli Hamiltonian;
they do not call the source pulse or gate-matrix helpers. DOP853 supplies a
separate continuous-window reference. Its discrepancy includes forward and
rewind approximation and is not a certified truncation or Trotter bound.

Only the complete **two-round** reset-containing sources were density
evolved, starting from external all-ones states to check initialization.
Long outputs use independent reduced-channel powers. Thirty-five focused
tests and the fixed six-case generation/check command passed in the locked
environment. No shots were drawn, tolerance increased or finite bias tuned
away.

## Complete resources, repetitions and limits

| Case | Quantum wires | Emitted complete primitives | Role |
|---|---:|---:|---|
| One spin, beta=1, R128 | 2 | 90,499 | Round and R2 checked; long state from channel powers |
| Two noninteracting spins, beta=1, R64 | 4 | 45,446 | Same bounded checks |
| One spin, beta=0, R64 | 2 | 22,723 | Same bounded checks |
| One spin, known plus, R64 | 2 | 22,724 | Coherent-input bounded check |
| Interacting two-spin Pauli H, R16 | 4 | 18,472 | Full forward/rewind/all-outcome check |
| Twelve noninteracting spins, R2 | 24 | 1,164 | Source generation only |

The default includes 41,216 RZ, 32,768 H, 16,384 CX, 130 resets and one
measurement. Input preparation, both rewinds, every coupling, all bath reuse
and terminal readout are included. Plus inputs add H; a maximally mixed
input is actually prepared by Bell entanglement and bath reset. X/Y output
basis changes are also emitted when requested. There is no acceptance
herald or postselection retry in this protocol.

For $n$ simultaneous Z means, a projected Hoeffding union bound at each
absolute sampling error 0.03 and simultaneous failure 0.05 gives 8,198
complete independent preparations at $n=1$, and 9,738 at $n=2$. Each copy
reruns the full reset/coupling/rewind/readout source. These are unexecuted
ideal-Born workloads, separate from preparation bias. They supply no
combined synthesis/physical output-confidence result.

The noninteracting source domain is $n\le12$, $K\le256$, $L\le256$,
intersected with 200,000 complete primitives and 8 MiB per QASM. Tiny
references stop at $n\le2$, $L\le128$. The interacting Pauli domain has
$n\le12$, at most 32 Hamiltonian terms of support at most three, and at most
four proposals of support at most two, $K\le64$ and even $L\le128$,
with the same primitive cap. Its references stop at two systems, two baths
and 32 steps. Individual maxima cannot be selected simultaneously. The
sampling projection is additionally capped at $10^{12}$ source primitives.

Arbitrary rotations remain unsynthesized. Routing, factories, reset/readout
faults, controller/idle timing and faults, and measured classical angle or
statistical processing time remain excluded. A [complete instrument
model](../../appendices/fault-tolerance.md) must account for them; the static
resource adapter rejects reset and dynamic-control work. General mixing,
uniform continuum accuracy and a physical advantage are not established.
The frozen surface-code baseline is unchanged.

```{include} ../../fragments/resources/20261125/local-driving-surface.md
```

## Reproduction and provenance
Run the [executable companion](../../notebooks/history/simulation_local_driving.ipynb)
for small circuit/reference checks. The fixed exported
[results](../../assets/generated/simulation/local-driving-20261118-checked/results.json)
and [manifest](../../assets/generated/simulation/local-driving-20261118-checked/manifest.json)
retain source hashes, parameters, raw Kraus matrices, environment and flags.
The [default full QASM](../../assets/generated/simulation/local-driving-20261118-checked/n1-beta1-preparation.qasm),
[interacting QASM](../../assets/generated/simulation/local-driving-20261118-checked/n2-interacting-preparation.qasm)
and [larger source](../../assets/generated/simulation/local-driving-20261118-checked/n12-source-only-preparation.qasm)
have different check scopes.

The [source generator](../../assets/generated/simulation/local-driving-20261118-checked/generate_local_driving.py)
requires a fresh absent output directory. Its adjacent two modules, MIT
license and lock support standalone reproduction. `--no-sim --n-system 12
--steps 4 --rounds 2` selects source generation without a large-state check.
The original run used Python 3.12.14, Qiskit 2.6.2, NumPy 2.5.4 and SciPy
1.18.1 on CPU with one-thread settings
{cite:p}`sim_qiskit_262,sim_scipy_1181`. The final implementation is committed at
`1c5c1f14942bdb2ef11a21254c30749687d35b0f`. The checked producer records
HEAD `e187c9d90be66442e43e4a19a3cc68fc6bddd8ca`, whose selected module,
generator, lock and license blobs match that implementation commit and the
executed source snapshots. Its scientific source set is clean. These source
joins establish bounded-run provenance, not whole-site/release validation or
a mixing, synthesis or physical certificate. Full package/site registration
and a reproduced formal proof are separate work.

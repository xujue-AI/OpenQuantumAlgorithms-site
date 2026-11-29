---
title: "Unconditional finite filtered-jump correction"
description: "A Hermitian correction block, two-workspace Taylor2 access and all-outcome OAA channel; general Gibbs accuracy remains open."
---

:::{note} Implementation status: bounded finite correction channel

This extension constructs a finite correction dilation for admitted
noncommuting Pauli input and discards every auxiliary outcome. A complete
trial includes correction halves, the actual weak channel, auxiliary reset,
known-input preparation and final Z readout. The output contract is the Z
mean of that **unconditional finite circuit output**.

The construction is an original digital implementation using the correction
in *Efficient quantum thermal simulation* {cite:p}`frontier_thermal_chen_2025`.
Its uniform Gaussian-filter error, full digital/weak-channel error, general
mixing/output guarantee, numerical-angle certification, Clifford+T synthesis
and physical costs remain **open**. The paper's compressed simulator and
complexity are not claimed for this source.
:::

## A correction that preserves arbitrary input data

The input is an explicit real weighted Pauli list
$H=\sum_b h_bP_b$, inverse temperature $\beta$, and one, two or four Hermitian
unitary Pauli proposals. Actual finite Gaussian/Fourier access supplies
weighted decay $D_{\rm fin}$, including its mesh mass. The
[general filtered-jump page](general-filtered-jump.md) defines the positive
time pairs, product-formula conjugations and normalization
$\lambda=2\alpha\sum_jw_j$. Here $C$ denotes that finite,
product-formula correction, with $\|C\|\le\lambda$.

Construct the access circuit

$$
W_C=K^\dagger R K,\qquad
K=K_D QP_{\rm time},\qquad
R=Z_{\rm orientation}Z_{\rm selector}
  CZ({\rm selector},{\rm weight}).
$$

$P_{\rm time}$ prepares the positive weights and both orientations; $Q$
selects each signed Pauli product and its exact reversed inverse; $K_D$
performs the decay selector, actual Gaussian access and weighted rotation.
The literal Z/CZ reflection is Hermitian and squares to identity. Thus
$W_C$ is a Hermitian involution, and its block with **all** C auxiliaries
zero is $C/\lambda$. Hamiltonian identity terms are omitted only inside
conjugations, where their scalar phases cancel.

A controlled C query is implemented as unconditional $K$, the controlled
**whole** reflection $R$, then $K^{-1}$. On inactive degree labels,
$K^{-1}K=I$; on the active label it applies $W_C$. The degree controls are
separate from every wire on which $K$ acts. Gray-code RZ networks implement
the Pauli multiplexors; no decay, correction or Hamiltonian matrix becomes
a quantum gate.

## Two workspaces for a Taylor square

For correction time $\tau$, put $w=\tau\lambda$ and require
$0<w\le1/4$. The second-degree target is

$$
F_2=I-i\tau C-\frac{\tau^2C^2}{2}.
$$

The $C^2$ branch uses two **distinct** C-auxiliary registers with one shared
data register. Projecting both workspaces onto zero gives the product
$(C/\lambda)^2$; reusing one dirty workspace would not provide this product.
This creates no copy of the data state.

The positive coefficient mass is $\eta_T=1+w+w^2/2$. Two cancelling
identity terms, with coefficients
$p=(2-\eta_T)/2$ for each sign, pad the normalization to exactly two.
Three degree wires accommodate the labels
$I,-iC,-C^2,+I_{\rm pad},-I_{\rm pad}$ and three unused labels.
Each padding preparation probability is $p/2$, because the total
normalization is two. The whole-zero selected block is

$$
A=F_2/2.
$$

The minus signs use literal Clifford reflections and the $-i$ label uses
an inverse S phase. PREPARE, controlled queries and PREPARE inverse are
all included in the lowered source.

## One OAA round, then every outcome discarded

The existing explicit
[oblivious amplitude-amplification circuit](amplification.md)
uses two zero-auxiliary reflections, $A,A^\dagger,A$, and its recorded
global minus. The projector contains both C workspaces **and** every degree
wire. The resulting good block is

$$
G=3A-4AA^\dagger A.
$$

No good-block herald is measured. All auxiliary outcomes are traced out
and reset; the resulting channel includes the good block and every other
Kraus block. A complete round is

$$
\Phi_{\rm corr,\delta/2}\circ\Phi_{\rm weak,\delta}
\circ\Phi_{\rm corr,\delta/2}.
$$

Every weak environment label is likewise discarded. The source permits
zero, one or plus initial data, repeats the round on the continuing data,
and reads each system in Z. Each fresh trial produces data. Correction
heralds, conditional continuation and algorithm retries are absent.

```{figure} ../../assets/generated/simulation/unconditional-filtered-jump-20261118/circuit-macro.svg
:alt: Original macro showing fresh preparation, two all-outcome correction halves around the weak dilation, environment resets and final Z readout.

Original grouping of the saved primitive circuit and reset operations.
```

For the ideal finite Hermitian target $U=e^{-i\tau C}$, the Taylor integral
remainder gives $\epsilon\le w^3/6$. On the admitted range a conservative
one-round bound is $\|G-U\|\le b=5\epsilon$. If the other Kraus blocks
are $L_j$, their completeness relation is
$\sum_jL_j^\dagger L_j=I-G^\dagger G$.
Combining the good-block difference and this discarded channel gives

$$
\|\Phi_{\rm corr}-\mathcal U\|_\diamond
\le\min(2,4b+2b^2).
$$
Contractivity adds the two half-correction allowances in a complete round.
These are **correction-only exact-arithmetic bounds** around the already
finite $C$. They do not bound Gaussian approximation, weak evolution,
finite-step evolution to the desired sampler, mixing, source-angle rounding,
synthesis or physical faults. A Choi trace norm reported below is a
numerical diagnostic; it is not a computed diamond norm. Recorded floating
bound evaluations are not certified outward-rounded endpoints.

## Bounded implementation checks

The fixed nonzero case is $H=0.6Z+0.8X$, proposal Z, $\beta=1$, a four-point
filter, one product step, one positive correction-time node, radius $1/2$,
and one conjugation step. The full round has $\delta=1/8$ and each
correction half uses $\tau=1/16$. The fresh
[result packet](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/simulation/unconditional-filtered-jump-20261118/results.json)
records source commit `afa7353c`, with all selected bytes matched to that
commit before and after its one producer run.

| Saved quantity | Value |
|---|---:|
| Finite correction operator norm | 0.02935988884 |
| Largest component/completeness/trace guard residual | $3.69\times10^{-13}$ |
| Good-block difference from the finite correction unitary | $1.03\times10^{-9}$ |
| Ideal good-block allowance | $1.56\times10^{-5}$ |
| Correction Choi trace-norm diagnostic | $4.12\times10^{-9}$ |
| Ideal correction-only diamond allowance per half | $6.24\times10^{-5}$ |
| Complete-round state trace-norm difference from ideal finite unitary correction | $3.53\times10^{-9}$ |

All fixed $10^{-9}$ component guards passed. The saved final diagonal gives
Z mean $0.0017014021$ for this finite output; it is not a Gibbs-accuracy
claim. No shots were drawn.

The independent reference constructs finite Fourier access, decay and
correction matrices without importing the quantum gate builder. Actual
Statevector columns recover every Kraus block from the primitive circuit
C, Taylor2, OAA and weak stages. Only small-system superoperators are
composed for the full round. No full fourteen-wire density matrix or
Operator is allocated; full Operator regression checks stop at seven wires,
including an occupied-input and coherent controlled C-use check.
These full-operator comparisons cover the fixed one-system C fixtures;
larger generated controls are not silently promoted to numerically validated
unknown-input unitaries.
Both current lowerers explicitly set `qubits_initially_zero=False`. The
previous heralded general-correction packet retains its historical source
snapshot and pins; it does not establish these new full occupied-input
comparisons and is not rewritten by this extension.
The literal reset/readout program is emitted and counted, while its stages
are checked by Kraus composition. Direct SDK execution of that complete
reset/readout program and shot sampling are not part of this evidence.

The [companion notebook](../../notebooks/simulation_unconditional_filtered_jump.ipynb)
authenticates and displays the saved packet; its reader cells add no new
simulation or physical-resource result.

## Generator limits and complete observable work

The source inherits explicit Pauli, clock and time-grid limits from the
general kernel. This extension intersects them with 24 total wires,
50,000 raw coherent operations and 150,000 lowered/complete-trial
operations. At most eight rounds are admitted. The two C workspaces and
three degree wires are charged, rather than treating a correction query as
one gate. These are materialization limits, not certified lowering peak
memory or lifetime bounds. The numerical reader refuses more than two
systems, fourteen total wires or 150,000 primitive instructions before
allocating its Statevector columns.

The wider default generator uses four systems and remains source-only.
The full-trial ledger counts fresh initialization, known input preparation,
both corrections and their OAA reflections, actual weak access and inverse,
every environment reset and final measurement. Arbitrary rotations remain
unsynthesized.

The saved C, Taylor2 and OAA components contain respectively 261, 1,231 and
4,565 primitive instructions. The complete one-round Z trial has 14 wires
and 10,193 instructions, including **72 resets and one measurement**. The
inherited `environment_reset_count=26` describes a correction-half
constructor; complete accounting uses the full-trial `primitive_counts`,
`source_operations` and `full_trial_operations`. The four-system source-only
trial has 17 wires and 23,386 instructions, with no state/channel check.

For a Z mean of this finite output, the projected independent-preparation
count is

$$
N=\left\lceil\frac{2\log(2/\delta_s)}{\epsilon_s^2}\right\rceil.
$$
The full-trial instruction count is multiplied by $N$; the algorithm retry
factor is one. At $\epsilon_s=0.1,\delta_s=0.05$, the saved workload projects
738 fresh trials and 7,522,434 instruction instances. No projected shots are
executed. Initialization/reset/readout
faults, angle synthesis, factories, routing, controller and idle time,
classical coefficient/compilation cost and the complete Gibbs accuracy
budget were unpriced in the original packet. The separate study below evaluates conditional finite-output costs, without an advantage claim;
the frozen surface-code baseline is unchanged.

```{include} ../../fragments/resources/20261125/unconditional-filtered-jump-surface.md
```

## Source and phase-sensitive replay
The manifest binds the original source, independent reference,
access/weak/amplification helpers, generator, locked environment and MIT
license. Qiskit 2.6.2 and SciPy 1.18.1 retain their exact upstream revisions
and licenses {cite:p}`sim_qiskit_262,sim_scipy_1181`.

Ordinary `.qasm` files preserve the raw `qasm3.dumps` output. That exporter
omits circuit and nested-definition global phases. The new
`.phase-aware.qasm` companions explicitly emit `gphase` in each exported
scope without resynthesis. Controlled reuse concerns only the **unitary**
C, Taylor2 and OAA components in the actual admitted rotation domain.
Reset/readout round and trial exports are channel programs, not coherent
controlled oracles. No full external-QASM/floating-point equivalence
certificate is claimed.
The pinned experimental native Qiskit importer rejects `gphase`; the
optional reference importer is absent in the recorded environment. The
helper's bounded scoped-unitary regression reader is not a general importer.
Historical exports and recorded pins are unchanged.

The immutable scientific snapshot contains the original helper; its broader
U-family API is unsupported because builtin OpenQASM U and Qiskit UGate
conventions differ. A separate
[phase-scope qualification](../../assets/generated/simulation/unconditional-filtered-jump-phase-scope-20261118/audit.json)
binds the corrected refusal helper at `ca5de6b2` and independently records
**zero** U/u/u1/u2/u3/cu/cu1/cu2/cu3 calls or definitions in all twelve
unchanged exports. The corrected helper refuses that family by name/type,
control base, nested definition, final AST and bounded reader, without
translation or inference. This sidecar is text/source-policy evidence, not
a scientific replay or a full QASM unitary certificate; it does not replace
the historical helper or alter the scientific packet.

With the locked Python 3.12 environment, run the supplied adjacent generator
with a **new** output directory. That command starts a separate bounded
scientific experiment. Authenticating this saved bundle or executing the
notebook reader does not execute that replay. General noncommuting Gibbs
sampling remains planned until its complete error, mixing, numerical,
synthesis and physical contracts are supplied.

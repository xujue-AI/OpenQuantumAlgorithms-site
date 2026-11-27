---
title: "Detectability and QSVT for a commuting Gibbs model"
description: "Explicit local projectors, a complete two-spin cubic DL/QSVT preparation, and independent finite Gibbs checks."
---

:::{note} Implementation status: bounded complete preparation endpoint

An original two-spin diagonal-sector DL/QSVT circuit prepares a selected
Gibbs state, with actual local loading, projector access, controlled
reflections, real-part extraction, reset/discard and readout. Its selected
block was compared with an independent finite reference on **18 November
2026**; all sixteen auxiliary Kraus blocks were checked for completeness.
A separate unaccelerated
local-projector generator reaches twelve spins; its larger sources are not
simulated or assigned a general accuracy guarantee.

This is a spectrum-matched instance of the paper's projection route, not a
general doubled-space quantum Gibbs generator, an annealing implementation or
a demonstrated quadratic gap speedup. Arbitrary-angle synthesis, physical
resources, hardware confidence and mechanized proof remain unimplemented.
:::

## Task and input representation

Use the open diagonal Ising family, with q0 the least significant bit,

$$
H=\sum_j h_jZ_j+J\sum_{j=0}^{n-2}Z_jZ_{j+1},\qquad
\pi(x)=e^{-\beta E(x)}/Z_\beta.
$$

The scalable circuit takes the **local coefficients** directly. It does not
load an exhaustive amplitude table or append a dense Hamiltonian, channel or
state matrix. The independent tiny reference enumerates all energies; that
classical reference is not part of quantum access.

The cubic endpoint fixes n=2, zero fields, and
$q=|\tanh(\beta J)|\le1/\sqrt2$. Its executed example is
$H=Z_0Z_1/2$, beta=1 and a fresh reset-prepared $|00\rangle$ input.
The output is a conditional mixed Gibbs state or a measured thermal Z
bitstring. The explicit observable is the parity ZZ, whose target is
$-\tanh(1/2)$. Every failed attempt needs a newly prepared known input.

## Local projectors and the detectability operator

Fang and coauthors connect local Gibbs channels to frustration-free parent
Hamiltonians, use the detectability operator, and apply QSVT ground-space
filtering {cite:p}`frontier_thermal_detectability_2026,sim_qsvt_2019`.
The construction here is the **diagonal coherent sector** of that connection.
It does not claim to implement the paper's complete quantum generator on
off-diagonal density operators.

For a fixed neighboring bit pattern u, let

$$
|\psi_j(u)\rangle=
\sqrt{\pi(0\mid u)}|0\rangle+
\sqrt{\pi(1\mid u)}|1\rangle,
\qquad
P_j=\sum_u |u\rangle\langle u|\otimes
|\psi_j(u)\rangle\langle\psi_j(u)|.
$$

Conditional probabilities depend only on the site's field and adjacent
Ising couplings. They are prepared with at most four pattern-controlled RY
rotations, with angle
$2\arctan e^{\beta(h_j+J\sum_{k\sim j}z_k)}$.
All open controls are explicit X gates, and every controlled rotation is
lowered to primitive gates. No arbitrary local unitary is hidden in access.

Each Pj is an orthogonal projector and fixes
$|g_\beta\rangle=\sum_x\sqrt{\pi(x)}|x\rangle$.
Equivalently, it is the Hermitian similarity transform of the classical
heat-bath update. Positivity of pi and connectivity of single-bit flips imply
that the common fixed space is one-dimensional: the amplitude divided by
$\sqrt{\pi(x)}$ must be equal on every adjacent bitstring. Therefore
$H_{\rm par}=\sum_j(I-P_j)$ is frustration free with unique ground state
$|g_\beta\rangle$.

A projector test uses the local preparation Uj, a zero flag f, and chronological
gates $U_j^\dagger;\mathrm{CX}_{j,f};U_j$. Flag zero gives Kraus operator Pj;
flag one gives I−Pj. **Discarding unobserved flags would give dephasing, not
Gibbs preparation.** We retain every herald and select only all-zero histories.

```{figure} ../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/tiny/projector-dilation.svg
:name: commuting-detectability-projector
:alt: Original Qiskit primitive drawing of the two-spin site-zero projector test, showing actual conditional rotations, open-control X gates and the projector flag.

Actual bounded primitive circuit for one local projector test. This drawing
is original and is not a figure from the paper. Complete attempts and all
inverse/phase/control gates are available in the QASM exports below.
```

One all-zero coherent sweep selects
$A=P_{n-1}\cdots P_0$. Separate repeated-projector attempts measure and
reset one reusable flag after every test. They pay every test even after an
earlier failure, then accept iff all stored herald bits are zero.

For the zero-field two-spin model, the parent spectrum is exactly
$\{0,1-q,1+q,2\}$, and
$\|A^r-|g_\beta\rangle\langle g_\beta|\|=q^{2r-1}$.
These identities follow from the two conditional projector matrices and are
checked independently. Larger models do not inherit this gap or contraction.

## Complete cubic DL/QSVT endpoint

The one-sweep unitary U uses two distinct zero flags to encode A. With
$R=2\Pi_{\rm flags=0}-I$, construct the Hermitian access through

$$
H_s;U;\operatorname{ctrl}_s(R);U^\dagger;H_s.
$$
Projecting the flags and selector s onto zero gives $A^\dagger A$.
The controlled reflection includes its selector-Z term: dropping that
controlled minus sign would give the complementary block
$I-A^\dagger A$. Both U calls are unconditional and fully charged.

For this two-spin spectrum, $A^\dagger A$ has eigenvalues
$\{1,q^2,0,0\}$. Use the cubic

$$
p(x)=\frac{x(x^2-q^4)}{2(1-q^4)}.
$$
It has $p(1)=1/2$, $p(q^2)=p(0)=0$, and magnitude at most one half
on [−1,1] under the stated q restriction. Four numerical phases are generated
with the existing original bounded real-QSP fitter. The target is the real
part of the QSP response, so an **additional real-part selector** combines
the positive/negative phase branches. All its phases, controls and both H
gates are present. Selection requires both DL flags, selector s and the
real-part selector to be zero.

The exact ideal selected block is
$G_\beta/2$, where $G_\beta=|g_\beta\rangle\langle g_\beta|$.
On $|00\rangle$, ideal success is
$\pi(00)/4=e^{-\beta J}/(16\cosh(\beta J))$.
After heralding, CX from each signal to a fresh reference copies the basis
labels. Unconditioned reference reset then gives the mixed Gibbs system.
This is a complete selected preparation route, not only a block oracle.

## Executed finite checks

The [retained results](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/tiny/results.json)
and [phases](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/tiny/phases.json)
keep fitted phases, gate/reference diagnostics and every source count.
The 28 focused tests passed in the locked CPU environment.

| Executed two-spin cubic quantity | Retained result |
|---|---:|
| Squared-access block entry error | $3.90\times10^{-16}$ |
| Complete selected block entry error against G/2 | $5.81\times10^{-16}$ |
| All 16 outcome Kraus-completeness entry error | $5.33\times10^{-15}$ |
| Selected success probability | 0.03361767767124921 |
| Reduced-system half-trace distance to Gibbs | $8.74\times10^{-16}$ |
| Actual ZZ mean | −0.462117157260008 |
| Independent Gibbs ZZ mean | −0.4621171572600098 |

The independent reference builds conditional projector matrices from
globally enumerated Boltzmann weights, rather than reusing the gate-angle
helper. It constructs the parent and DL product independently. The checks
compare the actual six-wire selected block with independent G/2, check
completeness over all sixteen auxiliary outcomes, and evolve actual
copy/reference-reset gates on the accepted
state. Complete reset/herald/readout schedules are emitted and counted
separately; no stochastic shot population was executed.

Unaccelerated sweeps were also checked at one, two and three spins. The
two-spin half-trace distance after one sweep was 0.3807971; after five it
was 0.000961100. The three-spin, three-sweep field example had distance
0.000444980. Those are instance-specific finite results, not uniform mixing
or error bounds.

## Repetitions, synthesis and resources

The [complete cubic attempt](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/tiny/cubic-complete-attempt.qasm)
has eight quantum wires, six classical bits and 508 primitive instances:
184 CX, 96 RY, 44 RZ, 84 X, 24 H, 32 T, 24 Tdag, 14 resets and six
measurements. The T/Tdag gates arise from primitive control lowering;
the 140 arbitrary rotations are **not Clifford+T synthesized**.
Every failed attempt pays the entire filter, auxiliary measurement/reset,
reference copy/discard and terminal system readout. The cubic body uses
three complete squared accesses, hence six one-sweep U/U† appearances.

For a complete selected-block error premise $\epsilon<c$, with
$c=\sqrt{\pi(00)}/2$, normalization gives

$$
p_{\rm actual}\ge(c-\epsilon)^2,\qquad
|\text{unit-Pauli bias}|\le\frac{2\epsilon}{c-\epsilon}.
$$
The [projected workload](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/tiny/observable-workload.json)
uses the explicitly **unverified complete-block premise** epsilon=0.0001.
It gives conditional success at least 0.0335810174 and conditional ZZ bias
at most 0.001091398. For future independent accepted ZZ values, sampling
error 0.03 and failure 0.04 require 8,694 accepted samples. A separate
cap-failure allocation 0.01 gives at most 401 complete attempts per slot,
3,486,294 attempts total and 1,771,037,352 primitive instances. These are
calculated, unexecuted populations; exhaustion is failure.

Numerical block/grid checks do not prove the epsilon premise for exact
arithmetic or future synthesis. Certified source-angle and Clifford+T error,
physical/factory faults, routing, controller/idle/reset/readout timing and
noise, and measured classical fitting/selection/averaging costs remain
excluded from the physical projection. The original packet supplies no physical projection; the separate study below evaluates conditional candidates and distinguishes diagnostic costs from unachieved targets;
the frozen surface-code baseline is unchanged. The primitive count supplies
no hardware confidence, efficiency or advantage claim.

```{include} ../../fragments/resources/20261125/commuting-detectability-surface.md
```

## Generation and reproducibility limits
The generator admits n=1..12, sweeps=1..128 only when its conservative
complete-operation preflight and actual 100,000-operation/8 MiB QASM caps
also hold. It constructs local coefficient-controlled gates without a dense
state. Tiny references stop at three system spins; the cubic endpoint
requires exactly two zero-field spins and the stated q bound.
The [twelve-spin source](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/n12-source/projection-attempt.qasm)
is a separately emitted one-sweep program with no large state simulation.

Run the original producer from the supplied full source package and locked
Python 3.12 environment, using new output directories:

```sh
python scripts/generate_commuting_detectability.py --output-dir new-detectability-tiny
python scripts/generate_commuting_detectability.py --source-only --systems 12 --sweeps 1 --output-dir new-detectability-n12
```

The two [execution](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/tiny/execution-receipt.json)
[receipts](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/n12-source/execution-receipt.json)
record parameters, source-file hashes, repository HEAD, environment, seed,
CPU and wall time. The final producer used committed source
`f83d7188139ad5a879a89fdd1cbdd417497785cc`. The
[committed-source join](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/COMMITTED-SOURCE.json)
verifies the selected implementation, phase helper, producer, tests, package
initialization, lock and license against exact Git blobs before and after
execution. The [combined manifest](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/manifest.json)
binds all selected packets. Adjacent source snapshots are for inspection,
not a claimed standalone replay.

The [original notebook](../../notebooks/history/simulation_commuting_detectability.ipynb)
has a separately [executed copy](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/notebook/executed.ipynb)
and [execution receipt](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/notebook/execution-receipt.json).
Its six bounded code cells draw actual projector gates, replay the tiny
selected-block/copy-reset check, materialize complete source accounting,
evaluate the conditional workload and generate a twelve-spin source without
simulating it. No shots, physical query or synthesis run occurs in that replay.
The [companion join](../../assets/generated/simulation/commuting-detectability-20261118/source-pinned/NOTEBOOK-JOIN.json)
binds its source and execution to the canonical phase fixture. The companion
was executed once more after that fixture path changed; core source code and
numerical fixture values were unchanged, and pytest was not repeated.

Original circuits and code use the project's MIT license. Exact Qiskit 2.6.2
and SciPy 1.18.1 source/license records remain in the existing references
{cite:p}`sim_qiskit_262,sim_scipy_1181`; execution also records Python 3.12.14
and NumPy 2.5.4 (BSD-3-Clause). The paper's full quantum channel, accelerated gap/annealing
analysis and single-ancilla dissipative ground-state algorithm remain distinct
from this diagonal-sector implementation. No formal theorem replay or
general low-temperature guarantee is claimed.

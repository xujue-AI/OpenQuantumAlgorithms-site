---
title: "Ground preparation with a filtered jump and one ancilla"
description: "Exact Clifford+T cooling for a specified independent-reflection spectrum, with an analytic finite-round observable contract."
---

:::{note} Implementation status: specified spectral subset checked

This original implementation constructs the filtered lowering operator and
single-ancilla dilation for independent two-level reflections. Five tiny
gate/reset/density cases and 24 focused tests passed in a fresh bounded
Python 3.12 run. Its finite-round energy-axis observable contract follows
from exact ideal Clifford+T words; sampling workloads are projected.

The original Ding--Chen--Lin **general algorithm remains open** here.
Generic smooth-filter Fourier quadrature, arbitrary-Hamiltonian access and
mixing, interacting-system extensions, the separate coherent-Hamiltonian
substep, mechanized proof is not supplied; the separate energy-axis study below evaluates conditional physical resources.
This is a purely dissipative specialization, not a full transient simulation
of the paper's Hamiltonian-plus-dissipator generator.
:::

## Task and input access

Ding, Chen and Lin filter an operator by Hamiltonian energy differences to
remove uphill transitions, then implement its Lindblad channel using one
ancilla {cite:p}`frontier_ground_lindblad_2024`. We use their filtered-jump
definition and single-ancilla dilation, with the purely dissipative variant.
The filter is resolved analytically only for the following promised spectrum.

For each independent spin,

$$
H_j=r_j R_Y(\theta_j)Z_jR_Y(-\theta_j),\qquad
A_j=X_j,\qquad r_j\in[1/8,4],\quad
\theta_j\in\{-\pi/4,0,\pi/4\}.
$$

The frame and energy scale are supplied inputs, not the result of a quantum
eigensolver. The ground and excited states are
$|g_j\rangle=R_Y(\theta_j)|1\rangle$ and
$|e_j\rangle=R_Y(\theta_j)|0\rangle$, with gap $2r_j$.
The displayed preparation resets the system and explicitly prepares the
excited product state, which has zero initial ground overlap. Other checked
inputs are ground, plus and plus-i states in the specified energy frame.

For several spins, the implemented generator is a sum of **local
dissipators** $\sum_j\mathcal D[K_j]$. One bath qubit is reused and reset
after every local update. This is not the dissipator of a coherent global
operator $K=\sum_jK_j$, which would introduce cross terms. The general
interacting-Hamiltonian case does not inherit this product construction.

## Actual filter and dilation

For one spin, let $x=(\omega+2r)/r$ and choose the smooth bump

$$
\widehat f(\omega)=
\begin{cases}
\exp[1-(1-x^2)^{-1}],&|x|<1,\\
0,&|x|\ge1.
\end{cases}
$$

It is supported on $(-3r,-r)$ and has values one at $-2r$ and zero at
zero and $+2r$. The paper's energy-projector definition therefore gives

$$
K=\sum_{a,b}\widehat f(E_a-E_b)P_aXP_b
=\kappa|g\rangle\langle e|,\qquad\kappa=\cos\theta\in\{1,1/\sqrt2\}.
$$

The physical coupling is X; its downward transition strength is not inferred
from the gap alone. A frame of $\pm\pi/2$ would have a nonzero gap but
zero downward X access, and the source refuses that case. No dense filtered
matrix is appended as a gate. The two-dimensional eigendecomposition in the
reference checker is a classical answer, not the quantum implementation.

With a zero-input ancilla, the energy-frame Hermitian dilation is

$$
\widetilde K=\frac\kappa2(XX-YY),\qquad
\tau=\left(\frac\pi{4\kappa}\right)^2,\qquad
W=e^{-i\sqrt\tau\widetilde K}
=R_{XX}(\pi/4)R_{YY}(-\pi/4).
$$

This finite collision channel is not exactly $e^{\tau\mathcal D[K]}$:
its excited survival is $1/2$, while the continuous dissipative semigroup
has survival $e^{-\kappa^2\tau}$. We use the directly proved finite-channel
ground contract, without claiming a continuous-trajectory approximation
bound at this chosen step size.

The minus YY sign makes $|0_S0_E\rangle$ couple to
$|1_S1_E\rangle$: it cools toward the ground $|1\rangle$ of positive Z.
The source surrounds this word by the specified inverse/forward frame
rotations, then resets the ancilla without measuring or conditioning it.
There is no herald, accepted-only trajectory or retry.

All rotations are expanded into **H, S/S†, T/T† and CX**. The XX word's
overall phase and the opposite YY word's phase cancel; opposite frame
phases cancel within each local update. Thus the ideal source has no
arbitrary-rotation approximation. Displayed $\kappa$ and $\tau$ values are
metadata; numeric angles are not source parameters. Exported readout/state
programs are unconditional instruments, not phase-certified controlled
oracles for another algorithm.

```{figure} ../../assets/generated/simulation/ground-single-ancilla-20261118-checked/one-round-circuit.svg
:name: ground-single-ancilla-one-round
:alt: Actual one-spin flat-frame Clifford+T source with initial resets, the XX and opposite YY gate words, round-end ancilla reset and final system measurement.

One complete flat-frame round drawn from actual source instructions. The
full checked eight-round sources retain every bath reset and readout.
```

## Finite preparation and observable contract

Tracing/resetting the ancilla gives

$$
M_0=|g\rangle\langle g|+\frac1{\sqrt2}|e\rangle\langle e|,
\qquad M_1=-\frac i{\sqrt2}|g\rangle\langle e|.
$$
The excited population contracts by $1/2$ per round, and a coherence by
$1/\sqrt2$. The ground state is fixed. After R rounds, **for every input**,
each energy-axis Z mean differs from its ground target $-1$ by at most
$2^{1-R}$. This exact finite-channel statement follows from the ideal gate
algebra; it is not a floating-point mixing-rate estimate or a general
many-body theorem. For the excited product input, the full ground
infidelity is $1-(1-2^{-R})^n$. An arbitrary-input joint bound is
$1-F_g\le n2^{-R}$, separately from the per-mean task.
The corresponding sufficient **analytic** unhalved-state condition is
$4n2^{-R}\le\epsilon_{\rm state}^2$. Larger-round source instances need
their own bounded reference checks; the default is not a uniform $0.05$
full-state contract. For example, the saved one-spin plus-i case retains
an unhalved trace-norm target error about $0.0626$ despite its small Z bias.

The checked R=8 case has per-mean preparation bias at most $1/128$,
within allowance $1/50$. An additional statistical allowance $3/100$ gives
absolute error allowance $1/20$. To cover all n measured means together,
choose integer k with $2^k\ge2n/\delta$ and

$$
N=\left\lceil\frac{2k}{\epsilon_{\rm stat}^2}\right\rceil.
$$
Since $\ln2<1$, the union Hoeffding bound is at most
$2n\exp[-N\epsilon_{\rm stat}^2/2]<2n/2^k\le\delta$.
The budget uses exact rational arithmetic and conservative integer k.
For sampling failure $\delta=1/20$, it projects 13,334 full preparations
at n=1 and 15,556 at n=2. **No shots were sampled.** Every projected trial
includes fresh system/bath initialization, input preparation, all cooling
updates, final frame changes and all system readouts. A physical fault
allowance is not included in this ideal sampling confidence.

## Checked circuits, references and source scaling
The five saved cases use one or two system spins and eight rounds. The
independent reference reconstructs the physical X-filtered K from H's
energy projectors, exponentiates the full Hermitian dilation and retains all
Kraus outcomes. The complete SDK density evolution starts externally in
all-ones to exercise the source's initial resets; final bath zero is checked
as a joint-state property. Raw states and small roundoff remain in
[the results](../../assets/generated/simulation/ground-single-ancilla-20261118-checked/results.json).

| Checked case | Total wires | Complete measured primitives | T/T† per trial |
|---|---:|---:|---:|
| Flat one-spin excited input | 2 | 155 | 16 |
| Tilted one-spin excited input | 2 | 245 | 34 |
| Negative-frame one-spin plus-i input | 2 | 247 | 34 |
| Two-spin excited input | 3 | 399 | 50 |
| Two-spin plus input | 3 | 491 | 68 |

Maximum full dilation-entry discrepancy was $1.45\times10^{-15}$ and
maximum complete reset-source/reference discrepancy was
$2.88\times10^{-14}$, below the fixed $10^{-10}$ numerical guard.
These diagnostics are separate from the ideal word proof and do not
certify floating SDK arithmetic or hardware reliability.

The generator supports 1--12 systems and 0--128 rounds, intersected with
100,000 primitive instances and 8 MiB per export. Reference execution stops
at two systems and 64 rounds. A separately executed n=12 source-only case
emitted a 13-wire measured circuit with 2,569 primitives and 336 T/T† gates;
no large state or channel was simulated. Its receipt is separate from the
small checked packet.
The observable-export CLI additionally refuses round counts that do not
meet its fixed preparation-bias allowance.

## Resources and remaining exclusions

The [saved ledgers](../../assets/generated/simulation/ground-single-ancilla-20261118-checked/results.json)
count actual gate words, all initial/round-end resets, final measurements,
dependency depth and conservative complete-trial repetitions. For a flat
spin, each W uses 18 primitives; a tilted frame adds ten. Each local update
has one further ancilla reset. Source generation grows as O(nR), while the
tiny density checker has a separate dimension limit.

Actual Clifford+T sequences are supplied without arbitrary-rotation
synthesis error. T-state production and physical implementation were unmodeled in the original packet; the separate energy-axis study below evaluates conditional physical costs. A complete surface-code estimate needs a reset-aware instrument
adapter, routing/idle exposure, factory distillation/transport/injection and
availability, controller timing/noise and physical initialization/reset/readout
faults. Classical preprocessing and statistical-report wall time are also
separate. The [frozen surface-code baseline](../../appendices/fault-tolerance.md)
is unchanged; these source counts imply no physical advantage.

```{include} ../../fragments/resources/20261125/ground-single-ancilla-surface.md
```

```{include} ../../fragments/resources/20261125/ground-single-ancilla-replay-closure.md
```

The bounded run used Python 3.12.14, Qiskit 2.6.2, NumPy 2.5.4 and
SciPy 1.18.1 under the frozen lock
{cite:p}`sim_qiskit_262,sim_scipy_1181`. Qiskit is used for gate simulation
and the original circuit drawing; SciPy exponentiation is solely a tiny
classical reference. Sources are original under the project's MIT license.
[The manifest](../../assets/generated/simulation/ground-single-ancilla-20261118-checked/manifest.json)
binds exact payload/source bytes. The fresh producer records its actual
execution revision and selected-source hashes with empty selected-source
status. Module, CLI and tests match their committed Git blobs; this does
not assert that the entire shared worktree was clean.

Implementation source locations are
`src/openquantum/simulation/ground_single_ancilla.py` and
`scripts/generate_ground_single_ancilla.py`; exact copies and the lock are
retained in the checked packet's `sources/` directory. The CLI needs a
complete checkout/source package with `openquantum` available; the adjacent
snapshot is not a standalone replay driver. With the locked environment,
new checks require an absent output directory:

```sh
python scripts/generate_ground_single_ancilla.py --output-dir fresh-ground-grid
python scripts/generate_ground_single_ancilla.py --source-only --n-system 12 --rounds 8 --output-dir fresh-ground-source
```

The [notebook](../../notebooks/history/simulation_ground_single_ancilla.ipynb) shows the
actual word, tiny check and complete observable budget. The source is not a
generic implementation of the paper's smooth Fourier filter, its
Hamiltonian-controlled query schedule or arbitrary-H mixing result. Those
contracts remain open and must not be inferred from this tractable spectrum.

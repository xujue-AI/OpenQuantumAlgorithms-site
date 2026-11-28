---
title: "Detailed-balance quantum Gibbs sampling"
description: "A complete finite Gaussian Gibbs sampler with nonzero coherent correction, all-outcome circuits, independent state checks and conditional resource accounting."
---

:::{note} Completed bounded sampler, 23 November 2026

The source now implements Gaussian filtered jumps, nonzero time-LCU coherent
correction, padded Taylor degree two, one complete oblivious amplitude
amplification and environmental discard/reset. All outcomes are retained;
there is no output postselection or retry. **49 fresh tests passed.**

For $H=Z+X/4$, $\beta=1$, the 125-round output has Gibbs half trace distance
**0.015953**, with directed ideal-reference bound **0.024790**. An interacting
two-spin endpoint reaches distance **0.009421** at 512 rounds. Actual small
primitive leaves and independent full reduced-channel composition support
these results. No full 23/24-wire state or operator was allocated.

Finite-source diagnostics, ideal mathematical bounds and physical errors
retain separate scopes. Earlier partial, zero-correction and heralded cases
remain archived in repository history.
:::

## From detailed balance to a circuit

A Gibbs sampler drives $\rho$ toward
$\rho_\beta=e^{-\beta H}/\operatorname{Tr}(e^{-\beta H})$.
Gaussian operator-Fourier filters weight energy-changing proposals.
A coherent correction makes the mathematical Lindbladian satisfy KMS
detailed balance. Chen, Kastoryano, Brandão and Gilyén give this construction
and its Hamiltonian-simulation complexity, conditional on normalized jump
access and the problem's mixing time {cite:p}`frontier_thermal_chen_2025`.
Stationarity and efficient mixing are separate requirements.

Here the digital source explicitly implements every access, inverse, rotation,
amplification, discard and reset. Dense matrices and eigenvectors are used
only in independent small references. The source accepts Pauli Hamiltonians
and proposals; it never inserts the Gibbs density or a dense correction as
an opaque quantum gate. Proposals are normalized once by their uniform
label preparation.

For filtered operators $L_{a,\omega}$, define the decay
$D=\sum_a\int L_{a,\omega}^\dagger L_{a,\omega}\,d\omega$.
With $D_\nu=\sum_{E'-E=\nu}\Pi_{E'}D\Pi_E$, the Hermitian Eq. 19 convention is

$$C_\nu=\frac{i}{2}\tanh(\beta\nu/4)D_\nu.$$

The independent reference checks this spectral convention, Hermiticity,
continuum Gibbs stationarity and KMS symmetry. The implemented finite
correction instead uses a paired-conjugate time sum with real weights:

$$
C_N=\sum_jw_j\left(e^{i\beta t_jH}D_Me^{-i\beta t_jH}
-e^{-i\beta t_jH}D_Me^{i\beta t_jH}\right),\qquad
w_j=\frac{r/N}{\sinh(2\pi t_j)},\quad t_j=(j+1/2)r/N.
$$

This Hermitian sum has a nonzero correction for the endpoints below.
It approximates the spectral correction; truncation/time quadrature and
finite Gaussian filtering must be charged. An earlier audit of integral
notation is historical, not a claim of a newly published official erratum.

## Gaussian access, weak completion and correction

Gaussian PREPARE loads the finite clock weights. Signed controlled forward
and inverse Hamiltonian evolution surrounds Pauli SELECT, followed by a
negative DFT. The finite normalization $\eta$ is retained. One-spin access
uses an explicit rotation of the Hamiltonian axis; wider inputs use signed
Pauli product formulas, preserving chronological order and phases.

```{figure} ../../assets/generated/simulation/completion-figures-20261123/gaussian-access-two-wire.svg
:name: simulation-current-gaussian-access
:alt: Actual two-wire M2 Gaussian access circuit showing explicit prepare, Hamiltonian access, Pauli select and Fourier gates.

Original drawing of an actual two-wire, M2 access source. It illustrates the
primitive construction, not the M64/R125 preparation or a full-state simulation.
```

The weak flag rotates by $2\arcsin\sqrt{\delta\eta\gamma_l}$ under the
frequency label. The source applies the full conditional inverse access when
the flag is zero. Both jump and non-jump branches retain **all** environment
labels; discarding only the zero label would change the channel.

The time-LCU correction is built from an actual Hermitian involution
$W_C=K^\dagger RK$. A padded Taylor-two access uses **two independent correction
workspaces**, then one full oblivious amplification. Its auxiliary outcomes
are discarded rather than heralded. A round applies half correction,
weak dilation and half correction, with explicit resets between components.
The independent-workspace structure permits an exact all-outcome channel
compression; tiny complete OAA regressions test that composition.

Phase-aware QASM3 exports retain global phases, including when a component is
reused under control. A standalone phase-stripped correction export is not an
equivalent controlled subroutine. Every access/inverse and added control is
included in the primitive ledger.

## One-spin full-state endpoint

Use $H=Z+X/4$, proposal X, $\beta=1$ and initial $|+\rangle$.
Parameters are $M=64$, $\delta=1/16$, radius $r=1$, two correction nodes
$t=1/4,3/4$ and $R=125$. The retained source reserves **24 wires**.

Actual primitive execution evolves two system-input columns of the
11-wire correction leaf and 8-wire weak leaf. All **1,024 correction** and
**128 weak** auxiliary outcomes contribute. Independent analytic/classical
checks rebuild the Gaussian completion and correction; the full reduced
channel is composed and powered without allocating a 24-wire state.

| Fresh check | Value |
|---|---:|
| Correction block residual | $5.96\times10^{-16}$ |
| Weak all-outcome channel residual | $1.33\times10^{-13}$ |
| Complete round trace-preservation residual | $1.34\times10^{-13}$ |
| Final Gibbs half trace difference | 0.01595297996 |
| Directed ideal-reference upper bound | 0.02479003371 |

The full output and independently normalized Gibbs target are

$$
\rho_{125}\simeq
\begin{pmatrix}0.123932509&-0.077943273-5.58\!\times\!10^{-9}i\\
-0.077943273+5.58\!\times\!10^{-9}i&0.876067491\end{pmatrix},\quad
\rho_\beta\simeq
\begin{pmatrix}0.124448358&-0.093887910\\-0.093887910&0.875551642\end{pmatrix}.
$$

The [results](../../assets/generated/simulation/gaussian-gibbs-sampler-20261123/results.json)
keep the full complex states, Kraus arrays, all 126 convergence points and raw
trace drift. Outputs are not renormalized. The
[176-bit directed reference](../../assets/generated/simulation/gaussian-gibbs-sampler-20261123/interval-reference.json)
selects 125 rounds with mixing tail 0.021883234 and stationarity/error floor
0.002906801, totaling less than the allocated ideal allowance $1/40$.

The numerical endpoint meets the requested state distance 0.05; the directed
bound certifies the stated ideal mathematical model. Binary64 casts, SDK
rounding, rotation synthesis and hardware need separate allowances before
claiming a physical state guarantee. This is not a uniform mixing certificate
over arbitrary Hamiltonians, meshes or temperatures.

## Interacting two-spin refinement

Use the same Hamiltonian/proposals/temperature as the retained coarse case:

$$H=ZI+\tfrac14XI+IZ+\tfrac14IX+\tfrac15ZZ,\qquad
A\in\{XI,IX\},\quad\beta=1.$$

The refined finite source uses $M=16$, four Hamiltonian product steps,
four conjugation steps, two time nodes, radius 1 and $\delta=1/16$.
The predeclared round grid is 128, 256, 512. Actual correction/weak leaves
have 11/8 wires and four system columns; all outcomes contribute to the
23-wire source's reduced-channel composition.

| Rounds | Gibbs half trace difference | Source/reference state distance |
|---|---:|---:|
| 128 | 0.1411714330 | $9.41\times10^{-10}$ |
| 256 | 0.0270701711 | $1.25\times10^{-9}$ |
| 512 | 0.0094206484 | $1.32\times10^{-9}$ |

```{figure} ../../assets/generated/simulation/completion-figures-20261123/gibbs-two-spin-convergence.svg
:name: simulation-gibbs-two-spin-convergence
:alt: Fresh interacting two-spin Gibbs distances at 128, 256 and 512 rounds with independent finite reference.

Original plot of the declared finite refinement grid. Source and independent
reference agree numerically; the plot supplies no uniform or hardware bound.
```

The [two-spin record](../../assets/generated/simulation/gaussian-gibbs-general-20261123/results.json)
includes full $\rho$ and Gibbs $\rho$. Raw trace at R512 is
0.9999999994585256 and remains unnormalized. The earlier coarse distance
0.1431032503 is preserved. The finite time-LCU/product-formula correction
differs from the exact spectral correction by operator diagnostic
0.0015978675. Good finite-reference agreement does not remove that bias.
This is a successful bounded numerical diagnostic, with no directed
rounding/uniform/hardware certificate for the two-spin endpoint.

Pauli label character j acts on qj in this API; the Gibbs arrays use q0 as
the least-significant basis bit. The same-H bath arrays have their separately
documented q0-first/MSB convention. Each target comparison uses its own
recorded basis consistently.

## Scalable generator and every source occurrence

The [generator API](../../src/openquantum/simulation/gaussian_gibbs_sampler.py)
accepts explicit Pauli H/proposals and constructs Gaussian access, finite
time correction, Taylor/OAA, resets and a charged round loop. It is bounded
by 24 total wires, 32 Hamiltonian terms, up to four proposals, six clock bits,
128 Hamiltonian product steps, eight conjugation steps and at most 131,072
rounds. The correction plan additionally limits system width to 12 and
Hamiltonian coefficient norm to 16. Component materialization and the
original controlled-inverse 100,000-primitive cap also apply. Bounds intersect;
not every independently allowed parameter combination fits.

The finite correction supports one, two or four time nodes, radius at most 2
and $0<\beta\le8$. Weak completion also requires $\delta\eta\le1/4$.

Space for correction is $n+2a_C+3$ wires, where
$a_C=m+\lceil\log_2J\rceil+2+\log_2(2N)$ for the allowed time-node counts.
The prototype's Gaussian/Gray-Walsh preprocessing uses $O(M^2)$ classical
work; coefficients, time labels and the round loop require storage.
This explicit circuit is not the paper's optimized asymptotic simulator.
The classical loop index/controller storage is separate from quantum width;
readout bits are reserved only in the measured source.
Generation at wider n requires new accuracy/mixing selection; dense
references remain separately bounded to one/two system spins.

| Source | Round instructions | Rounds | Complete retained instructions | Resets | Width |
|---|---:|---:|---:|---:|---:|
| One spin | 24,038 | 125 | 3,004,775 | 12,399 | 24 |
| Interacting two spins | 101,465 | 512 | 51,950,105 | 46,103 | 23 |

Counts include initialization, all forward/inverse accesses, both correction
halves, every reset and every loop iteration. Retained data has no readout;
the measured one-spin source adds one measurement. Algorithm retry factor is
one. All-outcome discards do not add an accepted-sample overhead.

For a conditional Gibbs Z-mean error 0.1, allocate algorithm bias twice the
ideal state upper bound, synthesis mean bias 0.01, sampling failure 0.04 and
whole-population hardware-event failure 0.01. The remaining sampling radius
gives **4,789 complete preparations**, **14,389,872,264 primitives**, **59,378,811
resets** and **4,789 readouts**. Named T/T-dagger occurrences total
**1,613,294,375**; **5,219,411,375 rotations remain unsynthesized**.
These are separate counts, not a complete synthesized T estimate.

The [resource contract](../../assets/generated/simulation/gaussian-gibbs-sampler-20261123/resources.json)
requires phase-sensitive per-rotation operator error at most
$1/217{,}975{,}000$ per preparation, and hardware-event probability at most
$1/478{,}900$ per preparation. The conditional failure bound is 0.05 across
the whole population. No projected shots ran. Input-angle/SDK differences
must also fit the stated implementation premises. Classical timing, routing,
idle/reset/readout costs, code distance, factories, physical qubits and runtime
remain unpriced; no physical superiority is claimed.

```{include} ../../fragments/resources/gaussian-gibbs.md
```

## Execute and inspect

The [current five-cell notebook](../../notebooks/current/simulation_gaussian_gibbs_complete.ipynb)
executes tiny weak and correction leaves, checks independent all-outcome
channels, and constructs the primary 24-wire source without a large-state
allocation. It authenticates the primary record separately and retains every
original code cell and ID. All five current cells passed in a fresh Python
3.12 kernel, with unchanged inputs and kernel cleanup.

{download}`Download the current Gaussian Gibbs notebook <../../notebooks/current/simulation_gaussian_gibbs_complete.ipynb>`

Use absent output directories from the repository:

```bash
PYTHONDONTWRITEBYTECODE=1 python -B scripts/generate_gaussian_gibbs_sampler.py \
  --output-dir .cache/my-gaussian-gibbs
PYTHONDONTWRITEBYTECODE=1 python -B scripts/generate_gaussian_gibbs_general_endpoint.py \
  --output-dir .cache/my-interacting-gibbs
```

The [primary producer](../../scripts/generate_gaussian_gibbs_sampler.py) and
[interacting producer](../../scripts/generate_gaussian_gibbs_general_endpoint.py)
preserve source/data pins. The
[primary manifest](../../assets/generated/simulation/gaussian-gibbs-sampler-20261123/manifest.json),
[interacting manifest](../../assets/generated/simulation/gaussian-gibbs-general-20261123/manifest.json)
and separate [static imported-source closure](../../assets/generated/simulation/simulation-source-closure-20261123/README.md)
distinguish new evidence from recovered source. The 49 fresh tests cover
core circuits, interval bounds and 12 independent analytic/reference cases.
Python 3.12.14, Qiskit 2.6.2, NumPy 2.5.4 and SciPy 1.18.1 are the recorded
environment {cite:p}`sim_qiskit_262,sim_scipy_1181`. The construction,
explanation and figures are original. General mathematical/physical or
mechanized proofs have not been reproduced by these bounded experiments.

## Earlier components and other implementation routes

(gibbs-channel-circuit)=
(gibbs-channel-checked-records)=
(gibbs-channel-output-contracts)=
(gibbs-channel-resource-projection)=
(gibbs-channel-saved-verification)=

The earlier zero-correction grid (archived in Git history)
retains its finite-channel results, sampling projection and saved checker.
Those records describe a separate diagonal-H endpoint.

(gibbs-fixed-z-output)=

The earlier fixed conditional Z contract
has its own ideal observable-specific budget; its sampling population was not
executed and its count is not the current 4,789-preparation contract.

(gibbs-decay-block)=

The weighted-decay block
preserves the original primitive component checks.

(gibbs-correction-step)=
(gibbs-two-round-finite)=

The earlier heralded correction/two-round history
retains its accepted branches, failure behavior and poor finite target distance.
The complete current sampler above discards all auxiliary outcomes.

(planned-local-circuit-comparison)=

The [finite-jump KMS](finite-jump-kms.md) and
[local-patch circuits](local-patch-gibbs.md) have separate assumptions and
evidence. A general local-circuit comparison to the full Gaussian sampler
still requires matched output, truncation, mixing, compilation and physical
costs; this page does not claim that comparison was executed.

## References

```{bibliography}
```

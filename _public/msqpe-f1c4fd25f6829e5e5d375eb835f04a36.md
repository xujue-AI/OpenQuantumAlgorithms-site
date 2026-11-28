---
title: "Circuit division and maximum-likelihood sin-state QPE"
description: "Actual heralded sin clocks, divided QFT experiments, noisy observations and complete bounded source accounting."
---

## Motivation and intuition

A long QPE circuit can resolve a small phase in one run. Residual logical noise
can erase that information before measurement. Circuit division spends the
same task's resources on shorter circuits and combines their complete outcomes
classically. This differs from cutting a circuit into arbitrary disconnected
pieces: every experiment remains a complete QPE procedure.

Maximum-likelihood sin-state QPE (MSQPE) uses a shaped clock and repeated QFT
readouts {cite:p}`msqpe_dutkiewicz_2025`. It produces a classical phase estimate.
It supplies neither an unmodified coherent QPE output register nor an assumed
ground-state preparation routine.

:::{note} Implementation scope
Original reset, heralded probe, controlled-access and Fourier gates are
materialized. Bounded CPU experiments retain successful and failed heralds,
all clock readouts and the classical fit. Separate large sources allocate no
statevector. Native synthesis, physical resource estimates, current notebook
kernels and publication are independent gates. The input family is deliberately
classically easy; this is a correctness demonstration, not application advantage.
:::

## Fundamental algorithm, clock and noise contract

The task supplies a unitary and an eigenstate, $U|\psi\rangle=e^{i\phi}|\psi\rangle$.
Choose clock dimension $K$, use $T=K-1$ literal controlled-unitary calls and
measure the inverse Fourier transform of

$$|s_K\rangle=\sqrt{\frac2{K+1}}\sum_{j=0}^{K-1}
\sin\!\left(\frac{(j+1)\pi}{K+1}\right)|j\rangle.$$

Our preparation starts from an explicitly prepared uniform interval, uses an
interference flag and phase kickback, and measures the flag. Success probability
is $(K+1)/(2K)$. A failed flag restarts preparation; it does not consume controlled
access or a final clock readout. Every reset and failed attempt remains counted.
The finite restart cap aborts the complete batch when exhausted, with its final
failed tape preserved.

For $K$ not a power of two, the source performs the manuscript's controlled
constant-addition routing before the controlled powers and undoes it afterward.
The total actual calls remain $K-1$. Our general-$K$ Fourier compiler emits
explicit two-level Givens rotations and restores clean scratch. It is bounded
at $K\le16$ and has $O(K^2\log^2 K)$ source cost. It does **not** implement the
more efficient arbitrary-dimension Fourier construction cited by the paper.
Power-of-two clocks use an ordinary $O(\log^2K)$ QFT and permit $K\le1024$.

The logical global-depolarizing model has visibility $v=e^{-\gamma T}$.
For a power-of-two clock, the measurement model is

$$p_\gamma(y|\phi)=v\left|\frac1{\sqrt K}\sum_{j=0}^{K-1}
s_j e^{ij(\phi-2\pi y/K)}\right|^2+\frac{1-v}{K}.$$

For a padded binary clock with $N=2^{\lceil\log_2K\rceil}>K$, physical binary
global replacement instead gives noise mass $(1-v)/N$ at every binary output,
including $y\ge K$. Our non-power-of-two noisy demo retains those padding
outcomes and fits this larger domain. It is distinct from a hypothetical
noise channel confined to the logical $K$-dimensional subspace. Preparation and
QFT faults are excluded from this declared oracle-noise model.

## Finite schedule and important variants

The manuscript's Algorithm C.3 chooses a coherent depth and a number of repeated
shots using single-circuit and asymptotic regimes, with an interpolated middle
regime. Its own text distinguishes the requested target error from a certified
finite error bound. The inspected upstream source and printed Equation C.11
also use different finite failure models: the code uses $(1-e^{-\gamma T})^{M/2}$,
while the printed equation uses $e^{-\gamma TM/2}$. Both models are retained as
diagnostics; our bounded integer schedule is explicitly heuristic.

For fixed $K$ and $M$, production inference maximizes the known-noise likelihood
from actual outcomes. It uses a complete periodic grid followed by at most eight
bounded local refinements. This numerical search has no claimed global-optimum
or finite confidence certificate. The manuscript's asymptotic limits are
$T_{\mathrm{tot}}\sim\pi/\epsilon$ for negligible noise and
$T_{\mathrm{tot}}=O(\gamma/\epsilon^2)$ in the sampling regime, under its input
and regularity assumptions. They are theory references, not measured physical
runtime or a local formal proof.

An arbitrary calibrated noise channel requires a different likelihood or the
separate [regularized EUMLE endpoint](noise-mle.md). Global depolarization is not
a universal description of fault-tolerant residual noise.

## Small circuit and independent checks

The transparent input is $|1\rangle^{\otimes n}$ and
$U_n=\bigotimes_qP(\phi/n)$ at $\phi=2.25$ radians. Every target is prepared by X,
and every power uses literal CP gates decomposed into RZ, CX and retained scalar
phase. No initialization callback or opaque power operation substitutes for them.

```{figure} ../../assets/generated/msqpe-noise-mle/small-circuit.svg
:alt: Original primitive sin-state QPE source with heralding boundary and literal access.

Original small source. The herald readout controls whether the access/Fourier
tail executes. The downloadable OpenQASM3 states the complete branch and readouts.
```

Tests compare the heralded positive clock amplitudes without global-phase fitting,
full controlled-adder basis mappings, all Fourier columns and invalid padding,
and measured probabilities with an independent scalar Fourier sum. The study
includes repeated $K=8$ experiments, a general $K=5$ noisy binary clock, a single
shot and a whole-batch herald refusal. All outcomes remain available in the
[source-bound packet](../../assets/generated/msqpe-noise-mle/packet.zip).

## End-to-end source and physical accounting

With $A$ actual preparation attempts and $M$ accepted QPE experiments,

$$G=A\,G_{\rm probe}(K)+M\,[G_{\rm input}(n)+G_{\rm route}(K)+6n(K-1)+G_{\rm QFT}(K)],$$

where, for the implemented nonzero toy phase, the factor six includes each
explicit CP's three RZ, two CX and scalar record. $G_{\rm route}=0$ for
power-of-two clocks. Other clocks include the accepted-tail controlled constant
addition and its inverse; these are separate from the routing already charged
inside $G_{\rm probe}$. Scalars are recorded source operations; they are not six native gates.
All $A$ attempts reset the full provisioned register and read the herald. Every
success reads all $\lceil\log_2K\rceil$ clock bits. Planned envelopes charge the
full restart cap, all corrections when applicable, input construction, loading,
likelihood histograms, grid evaluations and local refinement.

At fixed $K,M,\gamma$ and total eigenphase, source space and controlled-access
work scale linearly with $n$. This reduces local angle to $\phi/n$; it is not
fixed-local-Hamiltonian scaling. [Generated size records](../../assets/generated/msqpe-noise-mle/source-scaling.json)
cover actual materialized programs through 64 data wires, separately from
bounded simulation.

Here $\gamma$ is a supplied logical noise rate per whole controlled-unitary call.
It is not derived from the physical gate error. Maintaining that rate as $n$
grows requires a code-distance and fault-budget analysis that is not supplied
by these source envelopes.

The frozen surface-code assumptions are retained in those records, with unknown
T-synthesis demand, code distance, factory layout and physical runtime explicitly
left unset. Source rotations are not compiled T counts. Actual synthesis, routing,
factory supply/retries, reset/readout/control scheduling and external input or
classical hardware latency remain required before a physical estimate or a
co-design advantage can be claimed. The book's baseline is unchanged.

```{include} ../../fragments/resources/20261125/qpe-multi-msqpe.md
```

## Reproduction and available verification
Use the [notebook](../../notebooks/msqpe.ipynb), original source and the locked
Python 3.12 environment. Qiskit 2.6.2 supplies actual standard gates and CPU
Statevector under Apache-2.0; NumPy 2.5.4 is BSD-3-Clause; SciPy 1.18.1 supplies
bounded refinement under BSD-3-Clause {cite:p}`msqpe_qiskit_262,msqpe_numpy_254,msqpe_scipy_1181`.
The implementation and figures are original MIT project work. EarlyFT QPE
`01e339b…` was inspected, not installed or reproduced as a package
{cite:p}`msqpe_earlyft_source`.

```bash
PYTHONPATH=src python scripts/generate_msqpe_noise_mle.py --output /tmp/msqpe-fresh
pytest tests/test_msqpe_circuits.py tests/test_msqpe_estimators.py
python scripts/verify_msqpe_noise_mle_saved.py --bundle /tmp/msqpe-fresh
```

The stdlib reader checks saved integrity, scalar laws, signed records, complete
ledgers and archive closure. External digest arguments additionally authenticate
origin. It launches no circuit, kernel, native backend or physical model.
No MSQPE-specific Lean/Rocq proof has been adopted or reproduced.

The packet preserves immutable source snapshots. Execute a copied working source
tree with a fresh Python kernel, retaining the original packet separately.
`OPENQUANTUM_PACKET_ROOT` can point the notebooks at that unchanged packet.

```{bibliography}
```

---
title: "Calibrated likelihood and explicitly unbiased QPE objectives"
description: "Actual Pauli-noisy QPE observations, signed correction circuits, consistent regularization and complete source costs."
---

## Motivation and intuition

A noiseless likelihood can fit noisy data to the wrong phase, even with many
shots. A known channel permits a calibrated noisy likelihood. Explicitly unbiased
maximum likelihood estimation (EUMLE) instead estimates the ideal log-likelihood
using signed data from physically realizable correction circuits
{cite:p}`msqpe_dutkiewicz_2025`. The signed objective can be unbiased while the
phase selected from a finite dataset remains biased. These are different claims.

:::{note} Implemented scope
Original sin-state QPE circuits are followed by known independent Pauli channels
and explicit sampled Pauli corrections. Every herald, noise diagnostic and
measured outcome is retained. The noise is a declared simulated channel; no
hardware calibration, generic-noise compiler, native synthesis, physical estimate,
formal proof, notebook-kernel or publication acceptance is implied.
:::

## Fundamental calibrated and signed estimators

For noiseless masses $p_y(\phi)$ and noisy basis distributions $q_j(y)$,
the known inverse channel supplies

$$p_y(\phi_*)=\sum_j\alpha_j q_j(y),\qquad A=\sum_j|\alpha_j|.$$

Sample correction index $j$ with probability $|\alpha_j|/A$, execute its complete
noisy circuit, and record $y$. The unregularized estimated objective is
$A/M\sum_i\operatorname{sgn}(\alpha_{j_i})\log p_{y_i}(\phi)$.
Zeros make this unstable, especially with negative weights.

We use a consistent density convention $r_y=Kp_y$ and $r_{c,y}=r_y+c$, with
$c>0$. The regularized objective is

$$\widetilde L_c(\phi)=\frac AM\sum_i\operatorname{sgn}(\alpha_{j_i})
\log(Kp_{y_i}(\phi)+c)+\frac cK\sum_y\log(Kp_y(\phi)+c).$$

Under the exact decomposition, its expectation has weights $p_y(\phi_*)+c/K$.
Its population maximum is at the true phase under identifiability. The equivalent
mass convention adds floor $c/K$ to each mass and the matching deterministic
correction. Finite observed maxima are numerical estimates, not an unbiased
parameter certificate.

### Version-specific normalization and variance

The inspected arXiv v2 manuscript mixes mass and uniform-measure density notation
between Equations B.3 and E.17–E.23. Using its $c/K$ deterministic correction
with unscaled masses and floor $c$ shifts the population objective. An exact
two-outcome example with $p_*=3/4$ and mass floor $1/4$ moves its maximum to $4/5$.
That mismatched version is retained as a diagnostic, not used for inference.

For nonzero regularization, the deterministic correction contributes curvature
and the stochastic score must be centered. Our asymptotic diagnostic uses

$$\operatorname{Var}(\widehat\phi)\sim\frac{V}{MH^2},\quad
V=\operatorname{Var}[A\operatorname{sgn}(\alpha_j)\,\partial_\phi\log r_{c,y}],
\quad H=-\mathbb E[\partial_\phi^2\widetilde L_c].$$

The unregularized Fisher identity cannot simply replace $H$ here. A $K=2$
phase-family check on an identifiable local branch gives coefficient $1/M$, whereas that substitution gives
$147/(76M)$. These exact diagnostics concern the inspected preprint formulas;
the current journal body was not compared. No finite asymptotic error bar or
variance guarantee is attached to the small dataset.

## Known Pauli channels, actual circuit and variants

At each supplied clock-wire location after controlled access, the declared
channel is $\mathcal N(\rho)=\sum_{P\in\{I,X,Y,Z\}}p_P P\rho P$.
Its three nontrivial Pauli eigenvalues are inverted exactly as rational numbers.
A Walsh transform gives the inverse quasiprobabilities. A singular channel or
excessive inverse one-norm is refused before sampling.

The baseline supplies two asymmetric channel tables. Production samples actual
Pauli faults in the CPU channel model, executes the literal correction gates and
inverse QFT, then reads the clock. The estimator sees only correction indices
and measured outcomes; the simulated faults are retained diagnostics. No
reference spectrum or selected outcome enters the sampler.

The study separates a known-channel noisy MLE, correct-inverse regularized EUMLE,
deliberately incorrect calibration and a two-shot diagnostic. Incorrect calibration
does not inherit ideal-objective bias cancellation. Preparation and QFT faults
are excluded from this declared noise placement; a full gate-level mitigation
construction is a separate extension.

An additional precommitted benchmark retains both methods at the same $K=8$,
256 shots, exact noise tables, eight phases and two seeds. All 32 trials and
their source costs remain in the [benchmark record](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/msqpe-noise-mle/empirical-benchmark.json).
Its fixed-seed success frequency is empirical coverage, not a probability
guarantee or a physical-performance comparison.

```{figure} ../../assets/generated/msqpe-noise-mle/population-objective.svg
:alt: Original expected objective curves at correct and incorrect calibration, with the independent phase shown.

Expected objectives from independent matrix/Pauli calculations. The complete
finite observations are stored separately; this curve is not a measured estimate.
```

Three actual one-qubit process-calibration experiments prepare and measure X,
Y and Z eigenstates, with complete seeded tapes. Their rational point estimates
and conditional Hoeffding radii are retained. Negative or singular raw estimates
are refused, not clipped. A finite calibration estimate remains approximate and
does not constitute an exact inverse for the underlying channel or hardware.

## Complexity, quality and complete resource accounting

With $L$ supplied noise locations, each accepted QPE sample adds at most $L$
designed Pauli correction pulses, all of which are counted. Its ideal signal
uses $K-1$ literal controlled-unitary calls and reads all $\log_2K$ clock bits.
Every failed herald and full-register reset is included. Calibration adds three
fresh preparations and readouts per calibration shot count, plus actual H/S/S-dagger
basis gates. Noise faults are diagnostic events, distinct from designed pulses.

The inverse one-norm $A$ is a product across independent locations. Sample
requirements generally grow with $A^2$, the regularizer, full curvature and
noise-score variance. A smaller circuit can reduce this overhead; it cannot
remove state preparation, clock construction, calibration or classical inference.
The bounded grid/refinement costs, stored correction indices, complete outcomes
and source construction remain in the ledger.

At fixed $K,M,L$, data-register source space and access work grow linearly with
$n$ for the transparent total-phase-fixed product family. The separate source
envelopes preserve these parameters and the restart cap. They are not a compiled
surface-code qubit/time curve. Exact RZ/RY synthesis, scalar accounting, routing,
factory supply, code-distance exposure, resets/readouts and classical control
still require mapping under the unchanged baseline assumptions. External input
delivery, hardware latency and calibrated residual noise remain unmeasured.

```{include} ../../fragments/resources/20261125/qpe-noise-benchmark-supplement.md
```

```{include} ../../fragments/resources/20261125/qpe-multi-noise-mle.md
```

## Classical checks, reproduction and formal availability
Independent Pauli matrices and density evolution check every small correction
basis distribution and restore the complete noiseless probability vector before
log processing. Scalar Fourier sums independently check the QPE probabilities.
Exact Fraction examples verify the normalization and curvature distinctions.
These are implementation tests and bounded mathematical checks, not a local
mechanized proof of EUMLE or a PRNG/noise/hardware correspondence.

Use the [notebook](../../notebooks/noise_mle.ipynb), the
[immutable packet](../../assets/generated/msqpe-noise-mle/packet.zip) and the
same locked environment as [MSQPE](msqpe.md). Original code and figures are MIT;
Qiskit 2.6.2, NumPy 2.5.4 and SciPy 1.18.1 are credited there. No upstream EUMLE
implementation was adopted from the inspected resource-estimation repository.

When using a copied portable source tree, keep the original packet unchanged
and set `OPENQUANTUM_PACKET_ROOT` to it. Notebook execution outputs belong to
the working copy; they do not overwrite the immutable evidence snapshots.

```{bibliography}
```

---
title: "Compressed-sensing spectral recovery"
description: "Literal sampled-time Hadamard circuits, real-coefficient sparse recovery, independent held-out validation and complete fresh-experiment counts."
---

## Motivation and intuition

The expectation of time evolution contains a sum of complex oscillations. If an
initial state has most of its weight on a few eigenvalues, a sparse classical
inverse problem can recover those oscillations from fewer sampled times than
a full Fourier transform. Quantum experiments supply the time signal; the
classical optimizer supplies its sparse interpretation. Neither part alone
completes the method.

Yi, Zhou and Takahashi give a grid-shift procedure for compressed-sensing phase
estimation {cite:p}`compressed_spectra_yi_2024`. We use the actual version 5
manuscript, dated December 23, 2024. Its printed acceptance date is September
19, 2024; the journal article was published December 27, 2024. Our explanations,
code and figures are original. The QEEP reference was rechecked at immutable
revision `d677b33b7363178765a4939ca2df5b6e4b02534c`; no explicit license or
environment-lock file was found in the inspected tracked paths. Its dense
numerical helper was read as reference, and no upstream source was executed
or adopted {cite:p}`compressed_spectra_upstream_reference`.

:::{note} Bounded implementation; physical mapping and full release gates remain separate
The contribution constructs actual reset/preparation/controlled-evolution
circuits, samples their CPU Born laws, solves the real-coefficient inverse
problem and tests every candidate against fresh held-out observations.
Separate generators materialize larger sources. The example Hamiltonian is
explicitly classically easy. Conditional sample-mean confidence is distinct
from a complete recovery theorem, numerical-rounding certificate or hardware
experiment. Actual rotation synthesis, the full reset-aware surface-code
estimate, real notebook kernels and verified publication remain separate gates.
:::

## Fundamental algorithm and important variants

For a supplied initial state, the signal is

$$y_0(t)=\langle\Phi|e^{-iHt}|\Phi\rangle
=\sum_\ell p_\ell e^{-iE_\ell t}.$$

The paper assumes dominant spectral components with suitable weight and grid
concentration. At each sampled integer $m\in\{1,\ldots,N\}$, two independently
prepared Hadamard experiments estimate the real and imaginary components at
time $m\tau$. The imaginary circuit uses $S^\dagger$ before its final H. Raw
ancilla outcome $1-2b$ then has the positive imaginary mean. We include the
initial resets, actual state preparation, every repeated unitary step and final
readout in both quadratures.

The grid matrix for shift $\nu$ is

$$F_{\nu,T}[m,k]=e^{-2\pi i(k+\nu)m/N},\qquad k=1,\ldots,N.$$

Algorithm 2 solves

$$\min_{s\in\mathbb R^N}\|s\|_1,
\qquad \|F_{\nu,T_1}s-y_{T_1}\|_2\le\sqrt{|T_1|}\,\sigma.$$

The variable is **real**, although the residual is complex. Substituting a
complex coefficient vector changes this procedure. Our numerical implementation
stacks real and imaginary residual rows and uses an $\ell_1$ epigraph with
analytic derivatives in SLSQP. It checks primal feasibility and a numerical
dual lower bound before retaining an optimizer result; these floating checks
are not interval or formal optimality certificates.

The trial shifts are $\nu_j=-1/2+j/J$. A second independent Bernoulli time set
$T_2$ receives fresh X/Y measurements, even where its times overlap $T_1$.
Algorithm 3 rejects when the held-out squared residual is greater than or
equal to $|T_2|\sigma_{\rm test}^2$. Among the retained candidates, the method
chooses the smallest $\ell_1$ norm, then the earliest shift on a tie. Numerical
solver refusals and empty sample sets remain failures; they are not redrawn.

Entries above a declared amplitude threshold identify candidate frequencies.
Equation 15 converts frequency to energy using $E=2\pi f/\tau$. We divide by
$\tau$ explicitly and retain raw grid indices. Energy is periodic under this
access; our supplied constructor declares the interval $[0,2\pi/\tau)$ and
sorts within it. The paper's raw minimum-index result is recorded separately.
The principal examples are away from the periodic boundary, where the two
conventions agree.

### Statistical and theorem boundaries

Let $L=|T_1|+|T_2|$. With $M_H$ independent $\pm1$ outcomes per quadrature,
a component-wise Hoeffding union bound gives

$$\Pr[\text{some complex mean error}>\sigma_H]
\le4L\exp(-M_H\sigma_H^2/4).$$

The allocated branch chooses the least integer for the maximum $2N$ time
classes, so training precision does not depend on the held-out set size.
Independent time masks are preassigned for whole-work admission, and every
candidate is fitted before any held-out value is used for validation.
The low-shot branch reports its non-useful bound explicitly. This controls
the measured time-signal means under the ideal independent experiment model;
it supplies no complete finite recovery success certificate.

Theorem 2 imposes additional sparsity, amplitudes, separation, grid-concentration
and parameter conditions. Its asymptotic constants are not supplied as a
universal finite admission rule by this contribution. On-grid and common-shift
examples test the implemented finite procedure; independently shifted lines
exercise its basis-mismatch boundary. A successful two-line numerical example
does not prove a general off-grid or noisy recovery guarantee.

## Small circuit and independent reference

The supplied scalable family is

$$H_n=\bar E I+cZ^{\otimes n},\qquad
\bar E=(E_0+E_1)/2,\quad c=(E_0-E_1)/2.$$

An actual RY on every data wire prepares a product state with even-parity
weight close to $p_0=0.85$; its binary-angle discrepancy is checked separately.
The identity term becomes a relative P phase on the interference flag.
Each literal unit-time step also computes parity, applies a decomposed
controlled RZ, and uncomputes parity. There is no dense unitary instruction,
statevector initializer or free power oracle in the circuit source.

![Original complete small Y circuit](../../assets/generated/compressed-spectra/small-circuit.svg)

The [OpenQASM](../../assets/generated/compressed-spectra/small-circuit.qasm)
uses primitive $u_1$ for P, preserving the flag-relative identity phase. Full
active and inactive basis columns and QASM round trips are checked without
aligning away a wrong phase. Removing that phase is a retained negative test.
Independent parity matrices and direct product-state vectors determine the
signal and spectrum without importing the producer.

![Recovered signed coefficients](../../assets/generated/compressed-spectra/recovered-spectrum.svg)

The [study](../../assets/generated/compressed-spectra/study.json) retains an
on-grid case, a common shifted-grid case, a high-overlap target with an off-grid
residual level, incompatible shifts, a low-shot diagnostic and an empty-time
refusal. The high-overlap case tests the dominant ground output; its small
residual level is below the declared amplitude threshold and is not silently
counted as recovered. Every measured bit is retained in packed
form, and every candidate, solver result and validation decision is recorded.
These are draws from actual circuit Born probabilities on a CPU, not hardware
readouts. Caching identical CPU probabilities does not reduce quantum trials.

## End-to-end resources and scaling

For one quadrature at integer power $k$, the complete source contains
$n+1$ resets, $n$ RY preparations, two H gates, $k$ P gates, $2k$ RZ gates,
$2nk$ CX gates and one flag readout. The Y experiment adds $S^\dagger$.
Both training and validation receive $M_H$ fresh copies per quadrature.

Writing $K_T=\sum_{m\in T_1}m+\sum_{m\in T_2}m$, the whole source counts are

$$N_{\rm reset}=2M_HL(n+1),\quad N_{\rm readout}=2M_HL,
\quad N_{RY}=2M_HLn,\quad N_H=4M_HL,$$

$$N_P=2M_HK_T,\quad N_{RZ}=4M_HK_T,
\quad N_{CX}=4nM_HK_T,\quad N_{S^\dagger}=M_HL.$$

Peak quantum space is $n+1$ wires. Maximum coherent time is
$\tau\max(T_1\cup T_2)$, while summed protected evolution time is
$2M_H\tau K_T$. Initial state preparation, both independent validation
quadratures and repetitions are included. This is fixed two-level/parity
family scaling, not a generic local-chemistry Hamiltonian benchmark.

![Materialized source scaling](../../assets/generated/compressed-spectra/source-scaling.svg)

At fixed inclusion rate $r$, $\mathbb E[L]=2rN$ and
$\mathbb E[K_T]=rN(N+1)$. Thus simply keeping $r$ fixed while increasing $N$
does **not** demonstrate Heisenberg scaling: expected evolution work is
$O(M_H\tau rN^2)$. The paper's favorable quantum scaling additionally requires
a suitable sparse sampling regime and its recovery assumptions.

The classical workload includes loading five model parameters and all angles,
$2N$ Bernoulli inclusion choices, every measurement draw and packing operation,
source construction, dense partial Fourier matrices, every optimizer evaluation
and the held-out residuals. Matrix storage is $O(NL)$; the epigraph has $2N$
real variables. Dense SLSQP subproblems can cost polynomial time in $N$.
The paper's favorable quantum-time dependence does not remove that classical
solver cost. External input I/O, numerical bit-cost and calibrated controller
latencies are not measured here.

### Frozen surface-code baseline

P, RY and RZ counts are continuous-rotation source counts, not T counts. The
future mapping must synthesize their actual angles with phase correspondence,
charge reset/readout/controller exposure, provision a consistent machine across
all classes, and include code distance, factory supply, routing and scheduling.
The existing surface-code assumptions stay frozen. The
[physical scope record](../../assets/generated/compressed-spectra/physical-scope.json)
lists those unresolved inputs. No numerical qubit/time frontier or co-design
improvement is claimed before that complete mapping executes.

```{include} ../../fragments/resources/20261125/qpe-randomized-compressed.md
```

## Simulation, formalization and reproducibility
Source materialization and simulation have different ceilings. The generator
admits up to 64 system wires, power 1024 and 200,000 source events; the bounded
simulator admits four system wires, power 128 and a separate aggregate work
limit. The retained 65-wire source is generation-only. The optimizer admits
grid 128 and 64 shifts, with capped iterations and cooperative deadlines;
an external supervisor must bound a stalled-library process.

No compressed-sensing-QPE-specific Lean or Rocq proof is adopted or reproduced
here. Source fingerprints, full-column checks, primal/dual diagnostics and
statistical assumptions have different scopes from a mechanized theorem.

Original implementation and figures are MIT. Qiskit 2.6.2 supplies the standard
gates and CPU circuit classes (Apache-2.0); NumPy 2.5.4 supplies arrays and
seeded draws (BSD-3-Clause); SciPy 1.18.1 supplies numerical SLSQP with its
project and component licenses; Matplotlib 3.11.2 draws original figures
{cite:p}`compressed_spectra_qiskit,compressed_spectra_numpy,compressed_spectra_scipy,compressed_spectra_matplotlib`.

```bash
PYTHONPATH=src python -B scripts/generate_compressed_spectra.py --output /tmp/cs-fresh
PYTHONPATH=src python -B scripts/generate_compressed_spectra.py --source-only --system-wires 64 --power 128 --output /tmp/cs-large-source
pytest tests/test_compressed_spectra.py tests/test_compressed_spectra_saved.py
python -I -S -B scripts/verify_compressed_spectra_saved.py --bundle /tmp/cs-fresh
```

The [notebook](../../notebooks/compressed_spectra.ipynb) provides the small
circuit and an independently checked fresh demonstration. The immutable packet
contains source, figures, every outcome, tests, the lock and a saved reader.
Its actual kernel execution and the complete book/site/publication checks are
separate release gates.

## References

```{bibliography}
```

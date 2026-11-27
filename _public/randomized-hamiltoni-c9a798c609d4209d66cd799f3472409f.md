---
title: "Randomized Hamiltonian access and spectral thresholding"
description: "Actual signed Pauli circuits, an importance-weighted spectral estimator, complete fresh-shot accounting and independent small-system checks."
downloads:
  - file: ../../notebooks/randomized_hamiltonian_access.ipynb
    title: "Runnable randomized-access notebook"
  - file: ../../assets/generated/qft-qpe/randomized-hamiltonian-access/packet.zip
    title: "Source, locked environment and complete small evidence"
---

:::{note} Implemented scope
The original source implements the Wan–Berta–Campbell paired-Taylor sampler,
actual controlled Pauli circuits, two fresh X/Y experiments per sample, and
fixed-query spectral thresholding. A small noncommuting Hamiltonian is checked
against independent Pauli matrices and its exact spectrum. The complete
examples retain every trajectory, measurement and counted source instruction.
Separate size examples generate circuits without allocating a statevector.

Continuous rotations have not yet been replaced by a complete, priced
Clifford+T workload. Physical runtime, code distance, factory supply and full
formal correspondence are separate requirements. The confidence calculation
is conditional on the stated numerical and independent-sampling assumptions;
it is not a hardware or PRNG certificate.
:::

## Motivation and intuition

Conventional phase-estimation experiments ask for controlled time evolution.
An explicit many-term Hamiltonian can make that circuit expensive. This method
samples a Pauli sequence for each experiment and measures its interference.
Each sequence is a unitary term in a linear combination. Its weighted average
recovers the desired evolution signal, which a classical Fourier filter turns
into information about the spectrum {cite:p}`rha_wan_berta_campbell_2022`.

A sampled sequence can differ substantially from the exact evolution. The
algorithm uses its known normalization in the estimator. More samples reduce
statistical uncertainty, while a longer sequence can reduce the estimator's
variance. The paper makes this tradeoff explicit. Classical Hamiltonian input
and the support of each controlled Pauli string still have costs.

This is a fresh-preparation experiment. It has a different joint law from the
[retained-target Hamiltonian QPE](hamiltonian-access.md) construction. Our
examples prepare a simple product state; they make no application-advantage
claim.

## Fundamental algorithm and output contract

Supply the actual Pauli table

$$
H=\sum_{\ell=1}^{L}c_\ell P_\ell,\qquad
\lambda=\sum_\ell|c_\ell|>0.
$$

Here n is the number of system qubits. The input coefficients are real
binary64 values, and a Pauli label is written q0 first. Negative coefficients
are retained by defining
$Q_\ell=\operatorname{sign}(c_\ell)P_\ell$ and
$p_\ell=|c_\ell|/\lambda$.

The task is **spectral thresholding**, the paper's Problem 1. For a prepared
state $\rho$, a threshold $X$, an energy band $\Delta$, and $\eta\in(0,1]$, return

$$
0\quad\text{if}\quad
\operatorname{tr}(\rho\Pi_{\le X-\Delta})<\eta,
\qquad
1\quad\text{if}\quad
\operatorname{tr}(\rho\Pi_{\le X+\Delta})>0.
$$

If both statements hold, either answer is correct. Eta is a threshold-weight
parameter. It is a ground-overlap promise only in a separately specified
ground-energy application.

Let
$\tau=\pi/(2\lambda+\Delta)$,
$x=\tau X$, and $\delta=\tau\Delta$.
The implemented nontrivial filter domain has $\delta<\pi/2$. The spectral
CDF is $C(x)=\operatorname{tr}(\rho\Pi_{\le x/\tau})$.
The [physics](../../appendices/quantum-physics.md) and
[mathematics](../../appendices/mathematics.md) appendices describe the
expectation values, spectral projectors and probability bounds used here.

### The finite Fourier filter

Appendix A constructs an error-function/Chebyshev approximation to the step.
Our implementation uses its exact coefficient convention:

$$
F(x)=\frac12+\sum_{m=0}^{d}F_{2m+1}
\big(e^{i(2m+1)x}-e^{-i(2m+1)x}\big),
$$

$$
F_{2m+1}=-i\sqrt{\frac{\beta}{2\pi}}\,
\frac{e^{-\beta}[I_m(\beta)+I_{m+1}(\beta)]}{2m+1}
\quad(m<d),
\qquad
F_{2d+1}=-i\sqrt{\frac{\beta}{2\pi}}\,
\frac{e^{-\beta}I_d(\beta)}{2d+1}.
$$

The endpoint contains $I_d$ only. SciPy's scaled modified Bessel function avoids
computing an overflowing exponential. The component inequalities in Theorem 3
choose beta and d; they are evaluated in the recorded numerical environment.
The filter obeys the paper's transition-window and global-excursion bounds
under those conditions. Its convolution has

$$
C(x-\delta)-\epsilon_F\le\widetilde C(x)
\le C(x+\delta)+\epsilon_F.
$$

Our independent reference evaluates the original Chebyshev expression from
Appendix A, rather than calling the producer's Fourier-coefficient function.
The finite Fourier approximation remains an explicit error budget.

### Random circuits from paired Taylor terms

For Fourier frequency j, set $t_j=-j\tau\lambda$, choose a positive integer
r_j, and write the evolution as r_j segments. For a segment with
$a=t_j/r_j$, sample an even nonnegative integer k with weight

$$
w_k=\frac{|a|^k}{k!}\sqrt{1+\left(\frac{a}{k+1}\right)^2},
\qquad \mu(a)=\sum_{k\text{ even}}w_k.
$$

Then draw k+1 signed Pauli terms independently. The segment applies
$e^{i\theta Q_{\ell_0}}$, followed chronologically by the k sampled Paulis,
and retains the scalar $(-1)^{k/2}$, where

$$
\theta=\arctan\frac{a}{k+1}.
$$

The angle is signed. This keeps the negative Fourier times used by the CDF.
The segment mean is $e^{iaH/\lambda}/\mu(a)$; independent segment products
give the full signal divided by $\mu(a)^{r_j}$. A classical even-Poisson
rejection sampler generates this infinite distribution. A sampled order above
the computational cap aborts the whole run. It is never clipped or silently
drawn again.

Controlled Pauli rotations use basis changes, parity accumulation, two ordinary
RZ gates, two controlled-X gates, and complete inverse parity/basis work.
Signed prefix phases act on the interference flag. The source appends no
Hamiltonian matrix exponential, statevector initializer, or free power oracle.

### The importance weights and measurement sign

Equation 8 and Appendix E require frequency weights proportional to
$|F_j|\mu(t_j/r_j)^{r_j}$. We use that distribution explicitly; the
$|F_j|$-only shorthand in Algorithm 1, Step 5.1 is not used.

Conjugacy lets us handle the constant 1/2 exactly and sample positive j only.
Define

$$
B=2\sum_{j>0}|F_j|\mu(t_j/r_j)^{r_j}.
$$

For each sampled trajectory, two separately reset and prepared circuits give
$s_X,s_Y\in\{-1,1\}$. S-dagger before the final flag Hadamard gives the
positive imaginary quadrature. The estimate is

$$
\widehat C(x)=\frac12+\frac1N\sum_{i=1}^{N}
B\operatorname{Re}\!\left[
e^{i(\arg F_{j_i}+j_ix)}(s_{X,i}+is_{Y,i})\right].
$$

Each score lies in an interval of radius $\sqrt{2}B$. The implementation retains
the paper's factor 4 in the directional Hoeffding sample bound. For q fixed
queries it uses a q-fold union bound. The displayed two-sided confidence radius
is a separate diagnostic; it need not fit inside the directional decision
margin. Reusing the same data at adaptively chosen thresholds needs another
argument or fresh samples {cite:p}`rha_wan_berta_campbell_2022,rha_lin_tong_2022`.

Exact rational enclosures bound the paired-series normalization. Directed
160-bit interval powers keep the integer sizes bounded as r grows. Input-CDF,
time and aggregate mass rounding are explicitly accounted for. Special-function,
angle, sampler and Born-kernel realization retain a separate numerical
assumption. A seeded NumPy stream does not prove ideal independent randomness.

## Small circuit and independent answer

The baseline is

$$
H=0.8Z-0.6X,\qquad\lambda=1.4,
\qquad |\psi\rangle=(|0\rangle+i|1\rangle)/\sqrt2.
$$

X and Z do not commute. The independently evaluated eigenvalues are -1 and 1,
each with weight 1/2. Thus the true CDF is known without querying the producer.
The prepared state is not a known ground eigenstate.

The complete three-query experiment uses Delta=0.3, eta=0.8, filter error 0.2,
and a 0.02 conditional sampling-failure budget. The baseline runtime rule is
$r_j=\max(1,\lceil2t_j^2\rceil)$. It constructs beta=8, d=7 and the
runtime vector (5,37,101,198,327,488,681,906). The required 1,104 pairs mean
2,208 fresh quantum preparations and flag readouts.

```{embed} #rha-small-circuit
```

The [literal small-source QASM](../../assets/generated/qft-qpe/randomized-hamiltonian-access/small-circuit.qasm)
and [SVG](../../assets/generated/qft-qpe/randomized-hamiltonian-access/small-circuit.svg)
show a short trajectory selected from the actual complete baseline. Selecting
a presentation circuit does not change the estimator's dataset or cost.

```{embed} #rha-small-results
```

At X=-1.4 only answer 0 is valid; at X=1.4 only answer 1 is valid. At X=0 both
answers satisfy Problem 1. Importance-weighted estimates can fall outside 0..1;
they are retained without clipping. A random word's Born law is checked against
its own independently constructed operator, not against exact-H evolution.
The weighted ensemble and the exact Hamiltonian have separate reference roles.

## Important variant: coherent length versus samples

The implemented comparison uses
$r_j=\max(1,\lceil\gamma t_j^2\rceil)$ with gamma equal to 1, 2 or 4.
The task, Pauli table, initial state, energy band, sampling confidence and
fixed three thresholds are unchanged. More segments lower the normalization
weight and reduce the required sample count.

| Gamma | Complete pairs | Fresh flag readouts | Primitive source operations |
|---:|---:|---:|---:|
| 1 | 2,077 | 4,154 | 542,291 |
| 2, baseline | 1,104 | 2,208 | 521,392 |
| 4 | 749 | 1,498 | 672,065 |

These are actual bounded source counts. Fewer samples do not automatically
reduce total quantum work. They do not establish a physical improvement before
synthesis, scheduling and factory mapping.

Appendix E.2 studies a finite Taylor-order truncation with an explicit bias.
Our reference tests its finite weighted operator, while the shipped main
sampler uses infinite-support rejection plus whole-run computational refusals.
Fixed truncation bias cannot be removed merely by taking more shots.
Ground-energy bisection is a separate extension: it needs a genuine lower
bound on ground weight and valid confidence across its query policy.

## End-to-end resources and size scaling

Each X/Y shot resets all n+1 wires, prepares the actual input, executes the
complete controlled word and reads the flag. A pair has two fresh preparations;
it does not reuse a measured target. A term with k nonidentity letters has
O(k) quantum support work. Full-table loading and coefficient-CDF construction
are classical tasks. This implementation also scans each chosen Pauli string
when materializing its gate source.

For a preparation cost C_prep(n), a controlled-Pauli support cost C_P(k), and
rotation-synthesis cost C_rot(epsilon), the quantum-work dependence has the form

$$
G=2N\left[C_{\rm prep}(n)+O(n)+
\mathbb E_j r_j\left(C_{\rm rot}+C_P+
\mathbb E k_{\rm Taylor}\,C_P\right)\right],
\qquad Q=n+1.
$$

The classical terms include O(Ln) input words, filter/normalization construction,
all Poisson/rejection and term-CDF draws, circuit construction, stored records,
and O(Nq) fixed-threshold scores. The constructor request counts are separate
from the sample-loop counters. The latter's diagnostic seconds omit
Hamiltonian/CDF and filter/normalization preprocessing. External input I/O,
classical hardware latency and arbitrary ansatz preparation remain unmeasured.

For fixed local couplings, the generated chain has L=3n-1 and
$\lambda=1.4n+0.25(n-1)$. At fixed absolute energy band, tau decreases with n,
the required Fourier degree grows, and the largest segment count scales as
$\widetilde O(\lambda^2/\Delta^2)$. The score-weight and confidence factors
also remain in N. This is a task-parameter scaling statement, not a fit to one
small circuit.

```{embed} #rha-size-scaling
```

The size records distinguish fixed absolute Delta from fixed Delta/lambda.
The second family allows a larger absolute energy band as the chain grows.
Every admitted row materializes an actual sampled circuit and is marked
generation-only. Refused rows claim no complete source/cost ledger. The bounded
statevector simulator stops at four data wires by default; the separate source
generator admits up to 256 data wires, 250,000 sampled segments and one million
source instructions. Normalized planning, source materialization, saved-record
retention and simulation have different limits.

### Fault-tolerant baseline and verification boundary

The [surface-code appendix](../../appendices/fault-tolerance.md) describes the
separate physical assumptions. This chapter's continuous RZ counts are not
T counts. A physical model must replace the actual rotations, preserve the
interference phases, include line/routing work, resets, readouts, code exposure,
magic-state generation/retries and classical control, and charge every shot.

Equal angles and exact inverse pairs offer a synthesis-cache opportunity.
Any scalar phase in a cached word must cancel correctly in its controlled
macro; a global-phase-aligned single gate alone is insufficient evidence.
Noncommuting Pauli rotations must retain their order. A later architecture or
runtime-vector comparison keeps the same Hamiltonian, output band, success
and frozen physical scenario. The current source study leaves the existing
surface-code baseline unchanged and does not yet provide a validated physical
qubit/time curve.

```{include} ../../fragments/resources/20261125/rha-active-setup-original-20261126.md
```

```{include} ../../fragments/resources/20261125/qpe-energy-randomized-access.md
```

## Classical simulation, verification and formalization

The producer's bounded simulator executes its literal reset/preparation,
Clifford, RZ, controlled-X and measurement program. Qiskit matrices and
statevectors independently check representative complete circuits. A separate
module constructs signed Pauli matrices, chronological word operators,
eigenspectra and CDFs without importing the producer. Its Chebyshev filter
checks the separately constructed Fourier series. No reference spectrum,
factor, selected outcome or stopping rule enters the production sampler.

The fixed numerical examples and exact normalization arithmetic do not supply
a full Lean or Rocq implementation proof. No such proof artifact is integrated
for this source. General noisy-hardware calibration and a formal connection
between the PRNG/SDK and ideal sampling model remain unestablished.

## Reproduce and reuse
```python
from openquantum.randomized_hamiltonian_access import (
    AccessPlan, local_chain, run_thresholds, generate_sampled_circuit,
)

model = local_chain(1)
plan = AccessPlan(model, energy_resolution=0.3, eta=0.8,
                  filter_error=0.2, failure=0.02)
result = run_thresholds(plan, (-model.norm, 0.0, model.norm), seed=7)

# Separate large source generation; no statevector is allocated.
large = local_chain(64)
large_plan = AccessPlan(large, 0.3, 0.8, 0.2, 0.02)
trajectory, program, sampler_work = generate_sampled_circuit(large_plan, seed=7)
```

```bash
PYTHONPATH=src python -B scripts/generate_randomized_hamiltonian_access.py \
  --output /tmp/new-randomized-access-packet
pytest tests/test_randomized_hamiltonian_access.py
```

Use the [notebook](../../notebooks/randomized_hamiltonian_access.ipynb) for bounded
live experiments and saved full-run inspection. Its live controls require a
local or hosted Python kernel; the static book and downloads are serverless.
The [manifest](../../assets/generated/qft-qpe/randomized-hamiltonian-access/manifest.json)
and archive include original code, tests, references and the complete lock.

This implementation, explanation and figures are original project work under
MIT. Actual circuit construction uses Qiskit 2.6.2 (Apache-2.0); numerical
arrays/seeded draws use NumPy 2.5.4, and the scaled Bessel/Lambert-W routines use
SciPy 1.18.1. Their project and bundled-component licenses remain distinct
{cite:p}`rha_qiskit_262,rha_numpy_254,rha_scipy_1181`. No upstream experimental
code is claimed as adopted or reproduced. The primary manuscript's text,
figures and chemistry benchmark data are not copied here.

## References

```{bibliography}
```

---
title: "DPSS clocks, MPS preparation and recycled phase estimation"
description: "Explicit small isometries and three-clock QPE, with independent branch and concentration checks and separate classical coefficient costs."
---

## Motivation and intuition

A rectangular QPE clock produces sidelobes. A discrete prolate spheroidal
sequence (DPSS) concentrates the phase-error distribution inside a chosen
interval. A matrix product state (MPS) can approximate that clock using a
small bond. Its sequential structure also lets us measure and recycle clock
qubits while keeping the system and bond memory coherent
{cite:p}`dpss_primary_2026`.

:::{note} Implementation and evidence boundaries
This endpoint implements the power-of-two DPSS/MPS clock and its recycled
phase-estimation source. Small cases compare every complex measurement branch
with an independent Fourier/Kraus calculation. The generic real Givens
compiler exports RY, RZ and CX instructions, rather than an opaque preparation
gate. Larger sources are generated separately from quantum simulation.

The approximation witness is a numerical DPSS/SVD record plus a conditional
truncation bound. It is not an interval or formal certificate for SciPy,
binary angles, a PRNG or physical hardware. Native Clifford+T words, a complete
surface-code estimate and real notebook/site execution are separate gates.
:::

## Fundamental algorithm and confidence objective

Let the clock have dimension $N=2^m$ and let $W\in(0,1/2)$ be the circular
confidence half width, measured in cycles. For a prepared eigenstate,
$U|\psi\rangle=e^{2\pi i\phi}|\psi\rangle$, a real normalized clock
$\sum_j a_j|j\rangle$ gives

$$p(y\mid\phi,\alpha)=\frac1N\left|\sum_{j=0}^{N-1}
a_j e^{2\pi i j(\phi+\alpha-y/N)}\right|^2.$$

Each trial draws a fresh uniform offset $\alpha$ from one Fourier cell,
$[-1/(2N),1/(2N))$, and reports $(y/N-\alpha)\bmod1$. This dither makes the
ideal continuous error law independent of the unknown phase. Its confidence
inside $[-W,W]$ is

$$P_W=\langle a|C(W)|a\rangle,\qquad
C_{jk}(W)=\begin{cases}2W&j=k,\\
\sin(2\pi W(j-k))/(\pi(j-k))&j\ne k.\end{cases}$$

The principal DPSS maximizes this expectation over normalized clocks. We use
SciPy's symmetric, norm-2 DPSS with the argument `NW = N * W` in the classical signal-processing
parameterization, then independently compare tiny cases with the dense
concentration eigenproblem and a continuous Fourier-band integral
{cite:p}`dpss_primary_2026,dpss_scipy_1181`.

Here the phase applied to clock bit $b$ is $2\pi 2^b\alpha$, with $b=0$ for
the least significant bit. This is the coefficient required by the clock's
integer phase $2\pi j\alpha$. It avoids a factor-of-two ambiguity in the
manuscript's prose indexing of those phase gates.

## Actual MPS preparation

We reshape from the least significant end and perform backward SVDs. Keeping
at most $\chi$ singular values per cut produces right-canonical tensors
$A^{[r]}_{\ell,s,t}$, whose incoming rows obey

$$\sum_{s,t} A^{[r]}_{\ell,s,t}
A^{[r]}_{\ell',s,t}=\delta_{\ell\ell'}.$$

At each round the incoming bond is in memory, the physical clock is zero,
and the tensor maps it to the next bond and one emitted physical bit. For
$\chi\le4$, the operation acts on at most two bond qubits plus one physical
clock. The final outgoing bond is scalar, so the memory returns to zero in
the admitted state.

The compiler completes each small real isometry to an orthogonal matrix.
QR elimination visits adjacent computational-basis rows in Gray order;
they differ in one bit. Each resulting addressed RY is expanded using a
closed Walsh/Gray cycle of ordinary RY and CX gates. Remaining diagonal signs
use explicit parity RZ phases and a retained scalar. Every small full operator
is checked without fitting away a global phase.

This is a generic, implemented compiler for the paper's right-canonical
preparation method. It does not reproduce the optimized CSD/neighbor-merging
circuit or borrow its 17-rotation-per-interior-operator count. That optimized
compilation is a separate co-design candidate.

### Three-clock measurement and feedback

Round $r$ emits input clock bit $b=m-1-r$. It applies the supplied controlled
base circuit literally $2^b$ times, adds the dither phase, applies feedback
$-2\pi y_{\rm low}/2^{r+1}$, then H and measurement. The measured bit is bit
$r$ of the phase answer, and $y_{\rm low}$ is updated before the next round.
The physical clock is reset for reuse. The bond memory and system are retained;
repreparing the system between rounds would change the joint law.

For an arbitrary system state, the reference branch is

$$K_y|\psi\rangle=\frac1{\sqrt N}\sum_j
a_j e^{2\pi i j\alpha}e^{-2\pi i jy/N}U^j|\psi\rangle.$$

Our coherent-input check compares these full retained-system vectors. An
eigenstate-only probability check would miss an erroneous intermediate reset.

![Original compressed view of the complete small recycled source](../../assets/generated/dpss-mps-qpe/small-circuit.svg)

The diagram compresses the implemented MPS blocks and labels their actual
source counts. The downloadable QASM expands them to primitive gates and
keeps the literal base-call loops, dither, feedback, resets and readouts.
Inspect the [complete small QASM](../../assets/generated/dpss-mps-qpe/m2-bond4-eigen-0p3/source.qasm)
and its [full primitive/loop record](../../assets/generated/dpss-mps-qpe/m2-bond4-eigen-0p3/program.json).

## Small independent checks and important variants

The actual access example is deliberately simple:
$U_n=\bigotimes_q P(2\pi\phi/n)$ with X preparation of every data wire.
Its total eigenphase is $\phi$. The generator knows those constants; this is
a transparent implementation check, not a chemistry benchmark. A separate
one-wire coherent input uses H and retains both spectral branches.

The study compares $\chi=2$ and $\chi=4$, grid/off-grid/wrap phases, every
small output word, concentration integrals and explicit confidence refusals.
No failed estimate or rejected request is selected away. The saved seeded
samples are draws from complete numerical Born tables; their small
normalization residuals are recorded separately from the ideal confidence
argument.

```{include} ../../assets/generated/dpss-mps-qpe/summary.md
```

![Original DPSS coefficients and actual checked phase words](../../assets/generated/dpss-mps-qpe/clock-and-phase.svg)

The primary paper tests bond-four approximations through dimension $2^{24}$.
That is empirical coverage for its stated windows, not a uniform guarantee.
It also shows a sharp confidence cutoff when approximation error becomes
comparable to the requested failure probability. This implementation records
its own finite witnesses and refuses an incompatible requested budget.

Non-power-of-two clocks require padding, an inequality/postselection test
and unary iteration. They cannot use this same three-clock recycling protocol
because the complete clock is needed. That variant remains planned here;
neither padding success nor arbitrary-dimension coverage is inferred from our
power-of-two source {cite:p}`dpss_primary_2026`.

## Approximation, repetitions and output contract

Let $E$ be the sum of discarded squared singular values, and let $s$ be the
retained norm before the first tensor is normalized. In exact arithmetic the
TT-SVD/normalization argument gives

$$\|a-a_{\rm MPS}\|_2\le\sqrt E+|1-s|.$$

For normalized pure clocks this bounds the difference of any event
probability. The constructor retains $E$, $s$, fidelity and the independently
contracted norm error. Its confidence planner binds the actual clock size,
width, bond and coefficient/tensor identities, then recomputes the bounded
DPSS/SVD witness; a caller-supplied confidence scalar is insufficient.

The planner adds declared numerical-realization and synthesis-TV allowances.
These are promises, not executed synthesis certificates. Physical faults have
a separate output budget. A single dithered trial uses circular error. An
optional odd scalar median requires a prepared eigenphase in $[W,1-W]$ and
independent fresh trials; its binomial tail is evaluated with exact rational
arithmetic after conservative conversion of the per-trial bound. A spectral
mixture needs its own desired-overlap/output contract.
Exact confidence fractions use hexadecimal numerator/denominator strings,
so large repetition counts remain JSON-serializable without changing the
interpreter's global integer limits.

## End-to-end resource scaling and fault-tolerant boundary

Let $B=\lceil\log_2\chi\rceil\le2$, and let $G_{\rm MPS}$ be the actual
compiled clock gate count. One complete trial uses $n+B+1$ quantum wires,
$n+B+m$ reset events, $m$ readouts and $N-1$ controlled base calls. For this
product-phase access, each base call has $n$ CP gates, each expanded to three
RZ and two CX gates plus its scalar marker. Dither and feedback add $2m-1$
ordinary phase rotations, and the semiclassical QFT adds $m$ H gates. Every
output repeats the complete workload $R$ times.

With fixed $\chi=4$, clock preparation grows linearly in $m$; our generic
Givens implementation scales as $O(m\chi^3)$. The complete quantum work is
$O(R[nN+m\chi^3])$ and peak space is $n+B+1$. At fixed window parameter
$NW$, $N=O(1/W)$. Preparation of an application state and its actual base
unitary must replace the elementary example's $n$ X and $5n$ access costs.

Classical DPSS coefficients and truncated-SVD input still contain $N=2^m$
numbers. Their construction and contraction use $O(N)$ storage; concentration
evaluation uses Toeplitz FFT convolution, $O(N\log N)$ time. The confidence
consumer recomputes that construction, which is charged separately. The
efficient quantum MPS circuit does not make this classical coefficient work
polynomial in $m$.

Continuous RY/RZ counts are not T counts. A full frozen surface-code estimate
must instantiate phase-preserving synthesis words, allocate the complete
operator allowance over all occurrences, include encoder/reset and measured
feedback latencies, retain memory/system idle exposure, and provision factories
for all repeated trials on the same machine. No body-only reset removal or
external optimized-MPS estimate is substituted here. Physical qubit/time and
Pareto values remain pending; the original baseline is unchanged.

## Reproduction, simulation and formalization
Download the [immutable source/data packet](../../assets/generated/dpss-mps-qpe/packet.zip),
[manifest](../../assets/generated/dpss-mps-qpe/manifest.json),
[constructor](../../assets/generated/dpss-mps-qpe/code/src/openquantum/dpss_mps.py),
[generator](../../assets/generated/dpss-mps-qpe/code/scripts/generate_dpss_mps.py)
and [standard-library saved reader](../../assets/generated/dpss-mps-qpe/code/scripts/verify_dpss_mps_saved.py).
Unpack in a directory that retains the original `packet.zip` beside
`manifest.json`; the archive cannot contain itself. The saved reader requires
the manifest/archive SHA-256 values supplied by the release record. Its
checks authenticate saved records and do not repeat a quantum experiment.

```python
from openquantum.dpss_mps import ClockSpec, make_clock, build_program, simulate_branches
spec = ClockSpec(6, 1.5 / 64, bond_limit=4)
target, tensors, witness = make_clock(spec)
program = build_program(tensors, phase_cycles=0.3)
result = simulate_branches(program)
```

```bash
PYTHONPATH=src python -B scripts/generate_dpss_mps.py --output /tmp/new-dpss-study
pytest tests/test_dpss_mps.py
PYTHONPATH=src python -B scripts/generate_dpss_mps.py --no-sim --phase-bits 16 \
  --data-qubits 4 --output /tmp/dpss-large-source
```

Coefficient generation admits at most 20 clock bits; the independent dense
reference admits 128 coefficients. Quantum simulation has separate limits:
at most eight phase bits, four data qubits, seven simultaneous wires and one
million admitted branch primitive applications per trial; a sampling run has
a separate two-million aggregate work cap. The large generator uses
compact literal loops with complete expanded counts, up to 64 data wires;
it does not allocate a $2^{m+n}$ quantum state. Refusals remain visible.

The [notebook](../../notebooks/dpss_mps_qpe.ipynb) supplies small checks and
generation-only examples. Live controls require a Python kernel; the static
book and source downloads remain serverless. All explanations, code and
figures here are original MIT project work. SciPy 1.18.1 supplies DPSS and
Toeplitz operations, NumPy 2.5.4 supplies arrays/SVD, and the project's Qiskit
2.6.2 dependency supplies optional independent gate checks.
Matplotlib 3.11.2 supplies the original concentration plot under its project
license {cite:p}`dpss_matplotlib_3112`. No upstream
DPSS-QPE executable code has been adopted, and no local Lean/Rocq proof or
formal correspondence is claimed.

```{include} ../../fragments/resources/20261125/qpe-energy-dpss-mps.md
```

## References

```{bibliography}
```

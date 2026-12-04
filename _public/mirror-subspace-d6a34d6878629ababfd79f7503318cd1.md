---
title: "Mirror subspace diagonalization"
description: "Original two-spin signed-time overlap circuits, finite-difference Krylov matrices, conditioned recovery and complete bounded source accounting."
---

## Motivation and intuition

A few time-evolved copies of a trial state can span a useful low-energy
subspace. Quantum overlap experiments identify matrices in that space; a
classical generalized eigensolver estimates energies. Mirror subspace
diagonalization (MSD) replaces term-by-term projected-Hamiltonian measurements
with overlaps at symmetric time shifts. Smaller shifts reduce finite-difference
bias but magnify measurement noise.

The method of Kanasugi and colleagues was published on October 13, 2026
{cite:p}`mirror_primary_2026`. Our implementation follows the inspected
arXiv `2511.20998v3` equations and uses original explanations, circuits and
figures. The output is a **classical energy estimate** and optional subspace
coefficients. Preparing the recovered quantum state requires another algorithm.

:::{note} Bounded implementation and separate release gates
The source constructs actual two-spin preparation and controlled evolution,
samples both signed-time quadratures, assembles the overlap/Hamiltonian matrices
and retains failures from a declared threshold. Larger Pauli sources are
generated separately. Source rotations are not compiled T counts. Numerical
conditioning/error diagnostics, real notebook execution, native synthesis,
surface-code mapping and publication have separate scopes.
:::

## Fundamental algorithm and complexity

For a supplied Hermitian Hamiltonian and preparation circuit,

$$|\phi_k\rangle=e^{-iHk\tau}|\phi_0\rangle,\qquad
S_{ab}=\langle\phi_a|\phi_b\rangle,\quad
K_{ab}=\langle\phi_a|H|\phi_b\rangle.$$

With $C(t)=\langle\phi_0|e^{-iHt}|\phi_0\rangle$, the exact matrices are Toeplitz:
$S_{ab}=C((b-a)\tau)$. For a central difference of half-width $J$,

$$K_{ab}\simeq\frac{i}{h}\sum_{j=-J}^{J}a_j C((b-a)\tau+jh),$$

$$a_0=0,\qquad a_j=\frac{(-1)^{j-1}}{j}
\frac{(J!)^2}{(J-j)!(J+j)!}\quad(j>0),\qquad a_{-j}=-a_j.$$

The coefficients are computed as exact rationals. $J=1$ uses $a_1=1/2$;
$J=2$ uses $a_1=2/3$ and $a_2=-1/12$. Increasing order changes the coefficient
norm, coherent time, classical work and sampling budget. It does not improve
all errors at a fixed shot count.

For each distinct signed time, a fresh interference flag and freshly prepared
data register produce independent X and Y observations. The Y circuit applies
**S-dagger then H** before Z readout, giving mean $\operatorname{Im}C(t)$;
S then H would reverse that sign. Negative evolution uses the inverse of the
same primitive step. There is no initial-state reflection or preparation inverse.

Hermiticity requires $C(-t)=C(t)^*$, not equality without conjugation. The
inspected preprint's Equation 21 omits that conjugation in its printed overlap
relation. We average the two independently measured signed-time estimates as
$(\widehat C(t)+\widehat C(-t)^*)/2$ before matrix assembly. All measurements,
including duplicate information and the zero-time Y readout, stay charged.

The observed S matrix is diagonalized. Only eigenvectors with eigenvalues
**strictly greater** than the supplied threshold remain. Whitening that
retained metric yields an ordinary Hermitian eigensolve. We report retained
dimension, S conditioning, full and retained projected residuals, and insufficient
rank refusals. Selecting a threshold from the unknown exact matrix error is
unavailable in production; the threshold here is a declared input.

For Krylov size $r$, at most $(2r-1)(2J+1)$ distinct time classes are required.
Let their actual count be $T$ and their per-quadrature shot count $M$. Matrix
storage and eigensolving cost $O(r^2)$ and $O(r^3)$ arithmetic, respectively,
besides input processing and retained outcome tapes. Quantum work includes
$2MT$ complete preparations and readouts, with each propagator compiled from
the supplied Pauli list.

## Actual signed-time access and its error

The generator accepts explicit Pauli coefficients and finite primitive
preparation gates. It constructs a common symmetric product-formula step
$V(\Delta)$, including a flag-relative phase for scalar identity terms.
Every requested time is an integer multiple of $\Delta$. Positive powers
repeat that literal step; negative powers reverse its gates and their angles.
This makes the source overlap law Toeplitz for the actual $V$, rather than
assuming consistency between unrelated approximate propagators.

The target is still the supplied $H$. A conservative unitary Lie-product bound
applied to the expanded symmetric factor list, together with exact binary-angle
rounding discrepancies, bounds the step's denotation error. For $k$ repetitions,
the access discrepancy is at most $|k|$ times that step bound. The contribution
does not claim a sharp third-order Strang constant. The bounded CPU simulator
can accelerate repeated primitive-derived matrices; this introduces no dense
quantum gate and reduces no logical experiments.

If $\|H\|\le\Lambda$, a finite-difference entry bound is

$$b_{\rm FD}\le
\frac{\Lambda^{2J+1}h^{2J}}{(2J+1)!}
\sum_j|a_j j^{2J+1}|.$$

With ideal independent $\pm1$ outcomes, the allocated quadrature mean radius
is $\eta=\sqrt{2\log(4T/\delta)/M}$. A union bound supplies complex-overlap
radius $\sqrt2\eta$ across all measured times. Reused data make matrix entries
correlated; the entrywise-to-matrix bound does not require independent entries.
Access, finite-difference and observation bounds are combined in the packet.

For a fixed retained subspace with lower true S eigenvalue $\sigma>0$, a
perturbation diagnostic has the form

$$|\widehat E-E_{\rm retained}|\le
\frac{\delta_K+\Lambda\delta_S}{\sigma-\delta_S}.$$

These are conditional exact-denotation statements. Floating simulation,
matrix assembly and eigensolver roundoff are not interval-certified; the
recorded numerical bound is a nominal diagnostic. General ground-state
projection error and ground weight lost during regularization are separate
requirements. A small observed error is not a finite hardware-confidence theorem.

## Two-spin circuit and independent answer

The main fixture is

$$H=0.125I+Z_0+Z_1+0.4X_0X_1,\qquad
|\phi_0\rangle=(|00\rangle+|11\rangle)/\sqrt2.$$

One H and one CX prepare the Bell input. The full Hilbert space has energies
$0.125\pm\sqrt{4.16}$ and $0.125\pm0.4$. The ground energy is
$0.125-\sqrt{4.16}$, its input weight is
$(1-0.4/\sqrt{4.16})/2\simeq0.40194$, and the full ground gap is
$\sqrt{4.16}-0.4$. The populated even-sector gap is $2\sqrt{4.16}$;
these two gaps are not interchangeable.

![Original complete one-step Y circuit](../../assets/generated/mirror-subspace/small-circuit.svg)

The [OpenQASM](../../assets/generated/mirror-subspace/small-circuit.qasm)
contains every reset, preparation, controlled Pauli primitive and readout.
Its displayed one-step interval differs from the finer common grid used in
the complete study. Full active/inactive gate columns, retained relative
identity phase and signed X/Y probabilities are checked against independent
Pauli matrices. The independent reference directly exponentiates the supplied
four-dimensional H and constructs both S and K; it does not estimate K from
the same finite differences as production.

The [complete study](../../assets/generated/mirror-subspace/study.json)
preassigns all seeds and retains order/shift, Krylov-size and shot-count
comparisons, a nearly dependent input-basis refusal, a low-shot diagnostic
and a known scalar-centering variant. Every raw measurement bit is packed
without changing its logical multiplicity. All selected and rejected outcomes
remain in the [immutable packet](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/mirror-subspace/packet.zip).
The input is explicitly classically easy and supplies no application-advantage claim.

![Fixed seeded shot comparisons](../../assets/generated/mirror-subspace/shot-study.svg)

### Important variants

The code supports exact central coefficients through $J=4$, and the bounded
study compares all four orders and multiple time shifts. A pre-observation
grid search minimizes the declared nominal K-matrix error bound using only
the supplied coefficient norm and schedule. It charges all candidate scores
and uses no exact ground energy, observed overlaps or unknown S error to
choose a shift. Its optimum is among the declared grid points; it is not a
general finite or global optimization certificate. The known-centering case
simulates $H-0.125I$ and restores $0.125$ in classical processing; it does not
use an unknown ground energy to choose its center. The usual scalar-containing
circuits retain their actual controlled scalar phases.

Analytic time-shift guarantees, optimized nonuniform shot allocation,
moment-Lanczos postprocessing and general energy-centering strategies need their own
implementations and error contracts. The paper's near-optimal sampling
analysis is a reference, not a claim inherited by the fixed schedule here.

## End-to-end source resources and size scaling

Every logical experiment resets $n+1$ provisioned wires, prepares its actual
input, applies two flag H gates, executes all controlled Pauli repetitions,
rotates the Y basis when needed and reads the flag. All repetitions and
unsuccessful classical estimates are included. Classical cost includes
coefficient/input processing, generation, outcome counting, conjugacy
projection, S/K construction, thresholding and eigensolving. Independent
reference work is recorded separately; external I/O and calibrated controller
latencies are not measured.

For the generated even-$n$ paired family,
$H_n=0.125I+\sum_qZ_q+0.4\sum_{q\ \rm even}X_qX_{q+1}$,
Bell pairs prepare the input. The common step contains $B_n=18n-9$ primitives.
One complete X/Y experiment at $k$ ticks contains $B_n|k|+2n+4$ and
$B_n|k|+2n+5$ primitives, respectively. Peak logical space is $n+1$ wires.
The full study charges the actual sum over every signed time and shot, along
with maximum and total absolute evolution time.

![Source scaling and input-weight limitation](../../assets/generated/mirror-subspace/source-scaling.svg)

The [materialized size rows](../../assets/generated/mirror-subspace/source-scaling.json)
reach 64 data spins with literal QASM, but allocate no large statevector.
At fixed schedule, source work grows linearly with $n$. That is not fixed-quality
ground-energy scaling: the Bell-product ground weight is
$[(1-0.4/\sqrt{4.16})/2]^{n/2}$, which decreases exponentially, while the
Hamiltonian norm grows. Required Krylov size, precision and sampling can therefore
change substantially. The general input contract and actual generator remain
available without promising an efficient general ground-state solution.

### Frozen surface-code baseline

P and RZ counts are continuous-rotation source counts. The
[physical scope record](../../assets/generated/mirror-subspace/physical-scope.json)
keeps the original packet’s compiled T demand, physical qubits and runtime unset; the separate complete-source study below evaluates conditional requests and their refusals. Actual angle
synthesis, code distance, factories, routing, reset/readout/idle exposure and
classical control must be mapped at matched accuracy and success. The
project's surface-code assumptions stay frozen. No physical Pareto frontier
or co-design improvement is claimed by these source counts.

```{include} ../../fragments/resources/20261125/mirror-full-study-procedures-original-20261126.md
```

```{include} ../../fragments/resources/20261125/qpe-energy-mirror-subspace.md
```

## Reproduction, simulation and formal availability
Source generation admits 64 data spins, 256 Pauli terms and two million
expanded primitives per source, with a separate QASM byte cap. CPU simulation
admits four data spins and 200,000 primitives per source. Whole study outcomes
are capped before sampling, and tapes are generated in bounded batches.
The standard-library saved reader checks complete inventories, packed bits,
signed scalar laws, S/K assembly, costs, refusals and materialized QASM counts.
External manifest/archive digests additionally authenticate origin. A saved
check does not rerun the original draws or renew native/kernel acceptance.

```bash
PYTHONPATH=src python -B scripts/generate_mirror_subspace.py --output /tmp/mirror-fresh
PYTHONPATH=src python -B scripts/generate_mirror_subspace.py --source-only --n-data 64 --ticks 768 --output /tmp/mirror-large
pytest tests/test_mirror_subspace.py tests/test_mirror_subspace_reference.py tests/test_mirror_subspace_saved.py
python -I -S -B scripts/verify_mirror_subspace_saved.py --bundle /tmp/mirror-fresh
```

The [notebook](../../notebooks/mirror_subspace.ipynb) exposes the declared
parameters, small circuit, independent answer and source counts. Its original
source is supplied without claiming a real Jupyter-kernel execution.
Keep the original evidence bundle unchanged when reproducing it: copy the
source tree into a working directory and set `OPENQUANTUM_MIRROR_PACKET` to
the original bundle for saved tests and notebook reads. A detached `code/`
tree can also discover an unchanged parent bundle automatically.

Implementation and figures are original MIT work. Qiskit 2.6.2 supplies standard
circuit construction and QASM checks (Apache-2.0); NumPy 2.5.4 supplies arrays
and seeded draws (BSD-3-Clause); SciPy 1.18.1 supplies independent matrix
exponentiation (BSD-3-Clause); Matplotlib 3.11.2 draws original scientific
plots {cite:p}`mirror_qiskit,mirror_numpy,mirror_scipy,mirror_matplotlib`.
The [Fujitsu Research repository](https://github.com/FujitsuResearch/mirror-subspace-diagonalization)
is a reference candidate only: complete immutable revision and license bytes
were not verified, and no upstream code was adopted or executed
{cite:p}`mirror_upstream_reference`.
No MSD-specific Lean or Rocq proof/toolchain has been reproduced here.

## References

```{bibliography}
```

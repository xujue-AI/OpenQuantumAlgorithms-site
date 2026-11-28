---
title: "Finite filtered-jump KMS samplers"
description: "Explicit local diagonal jumps and a fixed nonzero-correction circuit, with independent checks and conditional ideal output budgets."
---

:::{note} Implemented supported tasks
Two finite-filter endpoints now have actual primitive circuits and bounded
independent checks: diagonal nearest-neighbor Ising chains at a specified
temperature, and a fixed tilted one-qubit Hamiltonian with **nonzero coherent
correction**. The generators also emit twelve-system source examples without
large-state simulation. The exact logical error arguments below concern
mathematically defined rotations; emitted binary64 angles, synthesis and
physical faults have separate, uncertified realization budgets.

General-H filtered-jump access, the paper's Fourier-LCU implementation and
uniform efficient mixing remain planned. These circuits do not establish
fault-tolerant advantage or arbitrary many-body low-temperature preparation.
:::

## Task and finite filter

Ding, Li and Lin construct a finite collection of filtered jumps satisfying
KMS detailed balance, together with a coherent correction
{cite:p}`frontier_thermal_kms_2025`. We use their convention

$$
\nu=E_{\rm out}-E_{\rm in},\qquad
\widehat f(\nu)=q(\nu)e^{-\beta\nu/4},\qquad
G_{yx}=\frac{i}{2}\tanh\!\left(\frac{\beta(E_y-E_x)}4\right)
\left(\sum_jL_j^\dagger L_j\right)_{yx}.
$$

Choose an even smooth cutoff that equals one on every reachable local
frequency in $[-\Omega,\Omega]$ and vanishes outside
$[-\Omega-1,\Omega+1]$. On the accessible frequencies set
$q=e^{-\beta\Omega/4}$ times that cutoff. Its inverse Fourier filter is
integrable, but the circuits exploit explicitly known finite spectra rather
than executing a Fourier quadrature. The normalization bounds the actual
jumps on the supported Hamiltonians; it does not assert a global unit bound
at unused frequencies in the cutoff taper.

The temperature is defined **symbolically** by $\beta=4\ln2$ with $\hbar=1$.
Outputs are a retained system state before final readout, a single Z mean, or
the average of the measured system Z values. Every readout uses a fresh
complete preparation. There is no accepted-only population: all environment
outcomes contribute to the channel.

## Local diagonal endpoint

The supported open chain has

$$
H=\frac14\left(\sum_ju_jZ_j+\sum_jv_jZ_jZ_{j+1}\right),\quad
u_j\in\{1,2,3,4\},\quad v_j\in\{-1,0,1\},\quad A_j=X_j/\sqrt n.
$$

For a computational-basis string x, the local flip changes energy by
$\nu_j(x)=-z_j(u_j+v_{j-1}z_{j-1}+v_jz_{j+1})/2$, with missing bonds omitted.
Take $2\Omega=\max_j(u_j+|v_{j-1}|+|v_j|)$. Then

$$
L_j|x\rangle=a_j(x)|x\oplus e_j\rangle,\qquad
a_j(x)^2=\frac{2^{-2(\Omega+\nu_j(x))}}n.
$$

These rates and the Gibbs weights are exact Fractions in the implementation.
Each $L_j^\dagger L_j$ is diagonal, so **G=0 exactly** for this interacting
diagonal family. The once-normalized proposals satisfy $\sum_jA_j^2=I$.

For $0<\delta\le1/2$, a step initializes the environment in zero, applies a
local RY truth table controlled by the original site and its neighbors, and
then applies CX from environment to site. The RY angles are
$2\arcsin\sqrt{\delta a_j(x)^2}$. A cyclic Gray/Walsh decomposition emits
every RY and CX; no lookup or state-preparation matrix is an opaque gate.
Discard/reset gives the complete Kraus operators

$$K_0=\sqrt{I-\delta L_j^\dagger L_j},\qquad K_1=\sqrt\delta L_j.$$

Each step is Gibbs preserving and KMS symmetric. The ordered product of site
updates is Gibbs preserving, but is **not generally KMS symmetric**. The
finite step is also not exactly the continuous Lindblad semigroup. One sweep
contains every normalized site update; its first-order generator is
$\sum_j\mathcal D[L_j]$, with the $1/n$ rate normalization retained.

Reset-prepared basis inputs stay diagonal. For the exact population sweep S,
the code computes the Dobrushin coefficient of an eight-sweep block,

$$\theta=1-\min_{x,y}\sum_z\min\{(S^8)_{zx},(S^8)_{zy}\}.$$

After b blocks, unhalved trace error and any unit-norm diagonal-observable
bias are at most $2\theta^b$. The smallest admitted b with
$2\theta^b\le0.020$ is chosen by exact rational comparisons. This proof is
for diagonal/basis inputs, not arbitrary coherent-input mixing. Its
potentially weak contraction does not establish efficient uniform scaling.

## Fixed nonzero-correction endpoint

For one qubit choose $H=(3Z+4X)/5$, $A=Z/2$, $\Omega=2$. Its finite spectrum
uses $\widehat f(0)=1/4$, $\widehat f(2)=1/16$, and $\widehat f(-2)=1$.
The implemented laboratory-frame operators are

$$
L=\frac1{200}\begin{pmatrix}43&24\\-51&-43\end{pmatrix},\quad
G=-\frac{27}{2176}Y,\quad
\rho_\beta=\frac1{257}\begin{pmatrix}52&-102\\-102&205\end{pmatrix}.
$$

Direct substitution gives
$-i[G,\rho_\beta]+\mathcal D[L](\rho_\beta)=0$. In particular, dropping G
would change this generator.

Factor $L=U_L\operatorname{diag}(s_0,s_1)V^\dagger$. The actual circuit applies
$V^\dagger$, system-controlled environment RY rotations, the flag-controlled
polar unitary $V^\dagger U_L$, and V. Every real orthogonal factor is an
explicit RY rotation with a preceding Z when its determinant is negative;
the controlled sign is retained with primitive H/CX/RY gates. This realizes
the two Kraus operators above without appending L or a dense channel as a
gate. Correction halves before and after use $RY(-\delta g)$, with
$g=27/2176$.

```{figure} ../../assets/generated/simulation/finite-jump-kms-20261118-source-pinned/one-sweep-circuit.svg
:name: finite-jump-kms-one-sweep
:alt: Original two-wire diagram of every reset, H, RY, CX and final system Z readout in one complete nonzero-correction sweep.

One actual complete sweep of the fixed tilted circuit. The compressed QASM
retains all parameters and every repeated primitive in the longer preparation.
```

An independently derived logical bound supplies a complete fixed output
contract. The symmetric part $(B+B^T)/2$ of the non-symmetric Bloch generator $B$ has eigenvalues
$-9/128,-13/128,-11/64$, so any one-qubit input obeys
$\|\rho(t)-\rho_\beta\|_1\le2e^{-9t/128}$. With
$\lambda=\|L\|^2\le\operatorname{tr}(L^\dagger L)=11/64$, the weak-channel
and correction-splitting error per complete digital step is at most

$$
\left(\frac{11}{4}\lambda^2+8g\lambda\right)\delta^2
\le\left(\frac{1331}{16384}+\frac{297}{17408}\right)\delta^2
<\delta^2/10.
$$

Contractivity and telescoping therefore give
$\|\rho_R-\rho_\beta\|_1\le2e^{-9R\delta/128}+R\delta^2/10$.
For $\delta=1/1024$, $R=81{,}920$ and $t=80$, the code upper-bounds the
exponential by the exact rational inequality
$e^{-x}\le(1+x/1024)^{-1024}$. The resulting exact rational ideal preparation
bound is below **0.016** (decimal display approximately 0.0151375182), below
the 0.020 allowance. This argument includes
nonzero correction and digital error; it excludes numeric angle realization,
synthesis and physical errors.

The wider source generator repeats this fixed on-site model on independent
spins, with $A_j=Z_j/(2\sqrt n)$ and $G_j=G/n$. Its twelve-spin example is
generation only. The one-qubit proof is not promoted to arbitrary interacting
Hamiltonians or full many-spin accuracy.

## Executed independent checks

The fresh CPU run passed **27 tests**. The
[bounded notebook](../../notebooks/history/simulation_finite_jump_kms.ipynb) also
completed all four code cells. These checks compared each actual Kraus column,
including controlled phases, against independently constructed references.
The diagonal reference enumerates full Ising energies independently of the
local rotation table. The tilted reference uses Hamiltonian spectral
projectors and the principal square root of $I-\delta L^\dagger L$, not the
production factorization. A separate Liouvillian exponential verifies the
continuous-generator convention.

| Supported checked case | Sweeps | Complete emitted primitives | Ideal preparation upper bound | Numerical unhalved trace error to Gibbs |
|---|---:|---:|---:|---:|
| One diagonal spin | 16 | 115 | 0.00498188 | 0.00398550 |
| Two diagonal spins | 120 | 2,645 | 0.0162933 | 0.000512607 |
| Three diagonal spins | 2,128 | 87,255 | 0.0199550 | $1.60\times10^{-9}$ |
| Fixed tilted spin | 81,920 | 1,392,644 | 0.0151375 | 0.00127170 |

Maximum Kraus entry error was $3.34\times10^{-16}$; two-sweep actual
reset/density comparisons were within $3.34\times10^{-16}$. The longest
actual-versus-independent reduced-channel power difference was
$1.87\times10^{-11}$. These pass a fixed numerical guard of $10^{-10}$,
separately from the exact logical inequalities.

The long sources were **emitted, not evolved as gate streams**. Actual
complete density checks use two sweeps, at most three systems plus one
environment. Longer endpoints use small reduced-channel powers. The raw
[results](../../assets/generated/simulation/finite-jump-kms-20261118-source-pinned/results.json)
keep these scopes separate, including full small actual/reference Kraus,
endpoint and two-sweep joint matrices with complex entries retained. No shots,
estimator queries or synthesis ran.

## Complete output and resource accounting

For a single Z mean or the average measured Z, allow 0.020 ideal preparation
bias and 0.030 sampling error. The evaluated Hoeffding projection is **8,198
independent complete preparations**, with sampling failure at most 0.050.
This is a future ideal Born-readout contract; there is no observed sample
mean or hardware confidence result.

For a local diagonal step with m original controls, the unfused stream has
$2^m$ RY, $2^m+1$ CX and two environment resets. Complete preparation adds
$n+1$ initial resets, actual input X/H gates and n final Z readouts. The fixed
tilted step has eight RY, five CX, two H and two resets. Its recorded plus
input adds an initial H. All counts multiply by the complete repetition
count; there are no discarded trials or hidden acceptance denominators.

:::{warning} Limits of the cost and accuracy claim
All rotations remain unsynthesized binary64 source parameters. Numerical
Kraus agreement does not certify their deviation from the mathematical
angles. T counts/depth, routing, controller/idle time, factories, reset and
readout faults, code distance, physical qubits/runtime/failure and classical
compilation/averaging time are excluded. The frozen surface-code baseline
is unchanged. Neither the source counts nor the conditional ideal budget
establish a physical-resource improvement or a certified hardware result.
:::

Tuple source materialization is bounded by 12 systems, 4,096 sweeps and
200,000 primitives. A separate streaming generator admits the intersection
of 100,000 sweeps, 1,500,000 primitives and 64 MiB of uncompressed QASM. It
holds one bounded local pattern and streams every repeated step of one
complete preparation into gzip. Independent-preparation repetitions remain
count projections, not emitted or simulated ensembles.
Dense and exact references stop at three systems. Both twelve-spin examples
were emitted with two sweeps and have no state simulation or accuracy claim.

```{include} ../../fragments/resources/20261125/finite-jump-kms-surface.md
```

## Reproduction and provenance
The [source generator](../../assets/generated/simulation/finite-jump-kms-20261118-source-pinned/source/generate_finite_jump_kms.py),
[implementation](../../assets/generated/simulation/finite-jump-kms-20261118-source-pinned/source/finite_jump_kms.py),
[lock](../../assets/generated/simulation/finite-jump-kms-20261118-source-pinned/source/requirements-lock.txt),
[MIT license](../../assets/generated/simulation/finite-jump-kms-20261118-source-pinned/source/LICENSE.txt)
and [manifest](../../assets/generated/simulation/finite-jump-kms-20261118-source-pinned/manifest.json)
bind the executed source snapshots and generated files. Replay writes a new
output directory; it never replaces the retained results.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
python -B generate_finite_jump_kms.py --output-dir new-kms-grid --max-seconds 150
```

The run used Python 3.12.14, Qiskit 2.6.2 (Apache-2.0), NumPy 2.5.4
(BSD-3-Clause) and SciPy 1.18.1 (BSD-3-Clause), on CPU with one-thread numeric
settings {cite:p}`sim_qiskit_262,sim_scipy_1181`. The source records exact
file hashes, runtime-binary identity, package versions and base-commit scope;
uncommitted source snapshots are not relabeled as clean-HEAD execution.
Explanations, constructions and the circuit figure are original. General-H
access, efficient uniform mixing, certified synthesis and mechanized proofs
remain outside these supported tasks.

---
title: "Local heat-bath KMS sampling for a commuting chain"
description: "Explicit neighbor-controlled thermal channels, an ideal rational contraction bound, independent tiny quantum checks and bounded source scaling."
---

:::{note} Implementation status: bounded commuting family

An original gate/reset implementation covers the specified diagonal Ising
chain. Eighteen focused tests and a four-case source run check one-, two- and
three-spin channels independently; the twelve-spin circuit is generation
only. The averaged ideal channel has a full quantum KMS detailed-balance
contract and a proved known-basis-input contraction bound. Numeric rotation
realization, synthesis and physical error have separate, uncertified scope.
This does not implement the general noncommuting Fourier-filter or truncated
KMS-generator algorithms.
:::

## Task, input and local conditional distribution

Use an open chain with $q_0$ the least-significant system bit,

$$
H_n=\frac14\left(\sum_{i=0}^{n-1}Z_i+
\sum_{i=0}^{n-2}Z_iZ_{i+1}\right),\qquad \beta=2\log2.
$$

The system starts in the all-zero basis state through explicit resets. Each
round independently chooses a uniform site $i$, replaces its old state by a
conditional thermal mixture, and discards the reusable environment. The
output is a retained system state or final system Z bits. The reported scalar
is $Z_0$ at one spin and $Z_0Z_1$ otherwise, with outcomes $\pm1$.

For neighbor bits $\eta$, put $z_j=1-2\eta_j$ and
$F_i=(1+\sum_{j\sim i}z_j)/4$. The probability of bit one is

$$
p_i(1\mid\eta)=\frac{e^{2\beta F_i}}{1+e^{2\beta F_i}}
=\frac{2^{1+\sum_{j\sim i}z_j}}{1+2^{1+\sum_{j\sim i}z_j}},
\qquad p_i(0\mid\eta)=1-p_i(1\mid\eta).
$$

These probabilities are exact rationals. The source computes them without a
floating exponential; the rotation $2\arcsin\sqrt{p_i(1\mid\eta)}$ is still a
binary64 numeric realization and is not certified by that rational identity.
The same diagonal population process admits direct classical heat-bath
sampling. This page supplies an explicit quantum channel and implementation
check, not a quantum-advantage claim.

## Actual access, reset and channel

One update resets the selected spin and environment, applies a
neighbor-controlled RY to the environment, copies the environment bit to the
spin with CX, and resets/discards the environment. At most two neighbor
controls are needed. The RY multiplexor is an original cyclic Gray/Walsh
construction using actual RY/CX primitives, rather than an opaque uniformly
controlled gate, dense thermal map or supplied oracle.

```{figure} ../../assets/generated/simulation/local-kms-sampler-20261118/final/local-update.svg
:name: local-kms-update-circuit
:alt: Three-wire source for updating spin q0: reset spin/environment, explicit q1-controlled RY/CX multiplexor on q2, copy q2 to q0, and discard/reset q2.

The actual two-spin site-zero update; q2 is the reusable environment. The
figure is generated from these source gates, not a new execution.
```

The four Kraus operators have the independent mathematical description

$$
K^{(i)}_{b,a}=\sum_\eta\sqrt{p_i(b\mid\eta)}\,
P_\eta\otimes|b\rangle\langle a|_i,\qquad a,b\in\{0,1\}.
$$

Both discarded old-spin outcomes $a$ and environment outcomes $b$ remain.
No neighbor measurement or explicit complete-dephasing operation is inserted.
The channel retains cross-sector factors
$\sqrt{p_i(b\mid\eta)p_i(b\mid\eta')}$; summing over the discarded outcomes
can attenuate neighbor coherences by
$\sum_b\sqrt{p_i(b\mid\eta)p_i(b\mid\eta')}$. The tests compare the full
linear channel on every matrix unit, including these off-diagonal sectors.
No outcome is a success herald, and no preparation retry is needed.

## Detailed balance and ideal convergence

The Gibbs state $\rho_\beta$ is faithful at this finite temperature. Its
conditional population ratio gives the exact modular-adjoint pairing

$$
\rho_\beta^{1/2}(K^{(i)}_{b,a})^\dagger\rho_\beta^{-1/2}
=K^{(i)}_{a,b}.
$$

Consequently each local channel $\mathcal E_i$ and the random-scan average
$\Phi=n^{-1}\sum_i\mathcal E_i$ preserve $\rho_\beta$ and are self-adjoint in
the KMS inner product. This is an original commuting specialization of the
KMS framework {cite:p}`frontier_thermal_kms_2025`. It does not reproduce that
paper's efficient Fourier-filter simulator or the general local truncation
and compilation method {cite:p}`frontier_thermal_local_circuits_2026`.
A deterministic sweep preserves Gibbs but need not be KMS self-adjoint.
The discrete channel $\Phi^K$ is not the semigroup $e^{t(\Phi-I)}$.

For this known-basis input, all populations follow the classical conditional
update. Maximal coupling at the same randomly chosen site bounds the effect
of one differing neighbor by $\tanh(\beta|J|)=1/3$. With maximum neighbor
degree $d_n=\min(2,n-1)$, averaging the update of the Hamming distance gives

$$
q_n=1-\frac{1-d_n/3}{n},\qquad
\operatorname{TV}(p_K,p_\beta)\le\min(1,nq_n^K),\qquad
|\mu_K-\mu_\beta|\le\min(2,2nq_n^K).
$$

The last inequality uses the specified $\pm1$ observable. The code selects
the smallest positive K with $2nq_n^K\le0.025$, using exact fractions. This
ideal map/input/observable proof is distinct from the finite floating SDK
comparisons; it neither certifies numeric angle errors nor establishes a
general low-temperature or noncommuting mixing result.

## Executed small checks and separate source scaling

The independent reference enumerates the fixed Hamiltonian energies and
normalizes exact weights relative to $E(0)$. It builds conditional transition
columns from those full Gibbs weights, rather than reusing circuit angles,
and constructs all four Kraus blocks independently. Actual Qiskit density
updates are compared on all matrix units. Additional checks test full KMS
metric symmetry, trace preservation, Gibbs stationarity and a complete
reset/preparation source starting from an external all-ones state.

| n | K | Source instructions for one recorded schedule | Averaged scalar mean | Gibbs scalar mean | Ideal mean-bias upper bound |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 8 | −0.3333333333333333 | −0.3333333333333333 | 0 |
| 2 | 13 | 109 | −0.23077047848141835 | −0.23076923076923078 | 0.020552924344690505 |
| 3 | 47 | 447 | −0.26315579764626895 | −0.2631578947368421 | 0.02365825428314861 |
| 12 | 244 | 2,817 | uncomputed | uncomputed | 0.02483155266685706, ideal bound only |

The averaged means above come from independent exact rational channel
recurrences. A fixed seeded gate stream has its own **conditional** output,
checked separately by actual density evolution. It is not one physical
realization of the averaged state. Full matrix-unit/Kraus entry disagreement
is at most $3.34\times10^{-16}$ across the tiny cases. The twelve-spin source
has no density or full-channel simulation. No shots were drawn.

The [executed notebook](../../notebooks/history/simulation_local_kms_sampler.ipynb)
shows the two-spin circuit, checks and accounting. The
[final source/result manifest](../../assets/generated/simulation/local-kms-sampler-20261118/final/manifest.json)
binds full records, actual QASM, source snapshots and lock. Earlier task-local
source outputs are retained separately rather than overwritten.

## Complete observable workload and exclusions

Every preparation initializes n+1 wires, performs three resets per selected
site update, and measures all n system bits. One neighbor-controlled update
uses two RY and three CX; an interior update uses four RY and five CX. The
zero-neighbor update uses one RY and one CX. No coherent state loader,
postselection, accepted-slot retry or hidden inverse access is omitted.

The source generator supports $n\le12$, $K\le4096$ and 100,000 complete
instructions; those limits intersect. Numerical density/reference work
separately stops at $n\le3$, $K\le256$. The actual generator uses local
conditional tables with at most four entries per site and materializes bounded
circuits, without allocating the large system state.

For sampling error 0.025 and ideal failure at most 0.05, Hoeffding gives
**11,805 independent complete preparations**. Fresh trials need fresh site
choices, every reset and final readout. The resource ledger records the
actual one-schedule counts plus a conservative complete-trial upper count;
it does not multiply one recorded site schedule into an iid population.
The 0.025 algorithm and 0.025 sampling allowances give the stated 0.05 ideal
observable contract only if the exact conditional channels and independent
ideal Born readouts apply. This workload is projected, not sampled.

:::{warning} Conditional implementation and physical scope

No certified numeric-angle bridge, Clifford+T synthesis, T count/depth,
routing, controller/idle timing, factory/code-distance search or physical
initialization/reset/readout error model is supplied. The static estimator
rejects reset circuits; dropping those resets would change this algorithm.
The ideal mixing proof and numerical gate checks do not establish a hardware
confidence statement or physical-resource advantage. The frozen surface-code
baseline is unchanged.
:::

```{include} ../../fragments/resources/20261125/local-kms-sampler-surface.md
```

## Sources and reproducibility
The [generator](../../assets/generated/simulation/local-kms-sampler-20261118/final/generate_local_kms_sampler.py)
and [module](../../assets/generated/simulation/local-kms-sampler-20261118/final/local_kms_sampler.py)
run in a fresh output directory with the adjacent
[lock](../../assets/generated/simulation/local-kms-sampler-20261118/final/requirements-lock.txt)
and [MIT license](../../assets/generated/simulation/local-kms-sampler-20261118/final/LICENSE.txt).
The recorded numerical environment is Python 3.12.14, Qiskit 2.6.2, NumPy
2.5.4 and SciPy 1.18.1. Exact upstream source/package credits already recorded
by the project are retained {cite:p}`sim_qiskit_262,sim_scipy_1181`.
The equations, channel construction and circuit figure on this page are
original; no paper text, figure or benchmark was copied. Formal proof replay
and the general noncommuting algorithms remain outside this contract.

---
title: "Stochastic quantum signal processing"
description: "Actual polynomial ensembles, complete measured trials, independent success-channel checks and size-dependent source costs."
---

## Motivation and intuition

A long polynomial approximation can have a short low-degree core and a small
tail. Stochastic QSP keeps the core in every circuit and samples one amplified
tail term. The mean polynomial recovers the original truncation. The quantum
output, however, is a mixture of **unnormalized success maps**: its error also
contains a second-order variance term. Sampling a circuit with fewer signal
calls does not give that circuit the accuracy of the ensemble.

Martyn and Rall introduced this construction and its mixing bound
{cite:p}`ham_stochastic_qsp_2025`. Their advertised asymptotic halving result is
separate from the finite calculation here. We derive the exact distribution
and mean degree directly for specified geometric coefficients; an exponential
upper envelope alone is not used to infer a normalized tail distribution.
This page implements the construction with original
code, an exactly specified real filter and actual Pauli access. It does not
reuse the authors' Fig. 2 code, which is offered by request.

:::{note} Checked scope

Four stochastic circuits and a deterministic comparison have executed small
checks at one and two data spins. Every circuit includes initialization,
coefficient loading, controlled SELECT, uncomputation and all output bits.
Separate 4-, 8-, 16- and 32-spin circuits were generated without statevector
simulation. The continuous source circuits also have separate actual
Clifford+T compilations and conditional fixed-machine estimates through 32
spins. No optimization advantage, generic complex-time-evolution
implementation or reproduced proof-assistant theorem is claimed.

:::

(stochastic-qsp-fundamental)=
## Fundamental construction and complexity

Write a truncated Chebyshev series as

$$P_d(x)=\sum_{k=0}^{d}c_kT_k(x),\qquad
P_\ell(x)=\sum_{k=0}^{\ell}c_kT_k(x),\qquad
S=\sum_{k=\ell+1}^{d}|c_k|.$$

For each nonzero tail coefficient, form

$$p_k=|c_k|/S,\qquad P_k(x)=P_\ell(x)+\frac{c_k}{p_k}T_k(x).$$

The exact identity $\sum_k p_kP_k=P_d$ follows coefficient by coefficient.
For a normalized input $\rho$, the implemented accepted map is

$$\Lambda_A(\rho)=\sum_k p_kP_k(A)\rho P_k(A)^\dagger.$$

It is generally **different** from $P_d(A)\rho P_d(A)^\dagger$. Averaging each
branch's normalized state would implement another map, because postselection
changes the branch weights. The circuit code and tests preserve this
distinction. A degree-$k$ member makes $k$ full block-access calls; its mean
query degree is $\sum_k p_k k$. Preparation, phases, readout, classical choice
and every rejected trial still have costs.

The construction is restricted here to real definite-parity polynomials with
each member's coefficient-l1 norm at most $1/2$. The existing original real-QSP
phase fitter generates its phases; an independent directed-Decimal coefficient
calculation checks those stored phases. The circuit uses the Hermitian
involution signal convention of the existing QSP chapter
{cite:p}`sim_qsp_2017,sim_qsvt_2019`.

## Exact geometric example and important variants

Use $c_{2j}=2^{-j}/4$, $c_{2j+1}=0$, $d=12$ and $\ell=4$. The infinite target has
a separate rational closed form:

$$F(x)=\frac14\frac{3/2-x^2}{9/4-2x^2},\qquad -1\le x\le1.$$

Each member is contractive because its coefficient-l1 norm is $127/256<1/2$.
The four probabilities are $8/15,4/15,2/15,1/15$, at degrees $6,8,10,12$.
Their expected degree is $112/15\approx7.47$. Degree 12 supplies the
full-series reference for the ensemble identity. At the actual source-error
allowance 0.02, the smallest even geometric truncation meeting this
conservative bound has degree **8**, with bound
$65/4096\approx0.01587$; degree 6 has bound $33/1024$ and fails that allowance.
The accuracy-matched query comparison is therefore $7.47$ versus $8$.
This finite example has no claim of a twofold physical saving.

The omitted tail is exactly $\epsilon=1/256$. Every member differs from $F$ by
at most $31/256$ on the interval. Expanding the weighted maps and bounding the
two mean-error cross terms gives

$$\|\Lambda_A-\mathcal F_A\|_\diamond
\le(31/256)^2+2(1/2)(1/256)=1217/65536\approx0.01857.$$

This is a bound for the unnormalized success map, before the separately
accounted loading, phase, compilation and physical errors. The full-series
reference has the bound $257/65536$. Both costed methods below use the same
infinite target and requested accuracy, with degree 8 as the deterministic
baseline. An accuracy request can choose another even
degree/cutoff within the finite degree-32 search; that search optimizes mean
query degree, not hardware cost.

Complex Hamiltonian evolution needs its own cosine/sine or GQSP construction
and normalization. The paper also treats imaginary time, inversion and phase
estimation; those target-specific circuits are additional variants, not
automatic claims about this real geometric example.

(stochastic-qsp-small-circuits)=
## Actual small circuits and independent checks

The size family is $H_n=I+X^{\otimes n}+Z^{\otimes n}$, with normalization
$\alpha=3$ held fixed. The one-spin signal $A=(I+X+Z)/3$ has eigenvalues with
different absolute magnitudes, so the example tests nontrivial coherences as
well as acceptance. This family is simple to analyze classically and supplies
a correctness demonstration.

![Original stochastic-QSP ensemble and complete measured-trial schematic.](../../assets/generated/simulation/stochastic-qsp/ensemble.svg)

Every diagram box expands into the actual primitive QASM. The
[first complete four-wire trial](../../assets/generated/simulation/stochastic-qsp/n1-degree6-trial.qasm)
has 425 operations, including four initial resets and four final readouts.
The [full circuit text](../../assets/generated/simulation/stochastic-qsp/small-circuit.txt)
and [executable notebook](../../notebooks/simulation_stochastic_qsp.ipynb)
show its individual gates. No dense evolution gate, free SELECT oracle or
opaque state loader is appended.

Independent matrices use explicit Pauli products and a direct matrix
Chebyshev recurrence. The infinite reference is obtained by solving the
rational matrix function, independently of both the gate emitter and the
series constructor. Operator-basis checks cover the whole specified success
map. Complete raw readouts retain every failed label/flag outcome; their
internal distribution is not replaced by the accepted block.

| Checked case | Circuit score | Rational target score | Success probability |
|---|---:|---:|---:|
| One spin | 0.047845120328 | 0.045842811716 | 0.048855010921 |
| Two spins | 0.084827618273 | 0.085616438356 | 0.138481945007 |

The score is $Z_0$ when all ancillary readouts are zero, and **zero on every
rejection**. It is an unconditional number in $[-1,1]$. The largest recorded
entry discrepancy between the exported primitive circuit and independent
success maps is below $4\times10^{-15}$. Full primitive unitary bodies are
also checked against their named-gate sources without phase alignment.
The packet also preserves conditional means for inspection;
they are not the output to which the sampling workload applies.

(stochastic-qsp-resources)=
## End-to-end source costs and fault tolerance

For this three-string family and locked lowering, a degree-$k$ complete trial
has $n+3$ quantum wires, $n+3$ resets, $n+3$ measurements, $11k+5$ arbitrary
rotations and $14nk$ already explicit T/T-dagger gates. Its total primitive
count is

$$C(n,k)=(32k+2)n+35k+21.$$

The accuracy-matched deterministic degree-8 count is $258n+301$. The
degree-12 reference costs $386n+441$ and is retained as an algebra check.
Degree 8 is the smallest even geometric truncation meeting this conservative
error bound. This is not an optimality claim over other deterministic methods.
The stochastic mean is $(3614n+4235)/15$. These formulas include full coefficient preparation,
signed controls and uncomputation; they are checked against materialized
sources at $n=1,2,4,8,16,32$. Hardware routing and rotation synthesis add work.

| Data spins | Reserved wires | Deterministic operations/trial | Stochastic mean operations/trial |
|---:|---:|---:|---:|
| 1 | 4 | 559 | 7849/15 |
| 2 | 5 | 817 | 3821/5 |
| 4 | 7 | 1333 | 18691/15 |
| 8 | 11 | 2365 | 11049/5 |
| 16 | 19 | 4429 | 62059/15 |
| 32 | 35 | 8557 | 39961/5 |

At absolute error 0.05, the comparison allocates source bias at most 0.02,
synthesis-induced score error 0.005 and statistical error 0.025. The source
phase/loader interval checks keep their extra logical contribution separate
from the exact polynomial bound. Hoeffding's inequality for the score range
$[-1,1]$ gives **14,737 complete trials** for sampling failure at most 0.02.
This workload is projected: no quantum shot population was sampled. Rejected
trials are included, with no accepted-only count or retry shortcut.

The classical selector uses exact integer weights $(8,4,2,1)$ and uniform
integers below 15. Its bounded rejection sampler records all candidate draws.
One seeded 32-choice demonstration is saved; it chooses circuits and samples
no Born outcomes. Measured phase-fit preprocessing is a one-time cost. Branch
selection, result interpretation and their controller latency must be added
to a physical runtime scenario.

### Actual compilation and one fixed surface-code machine

The [preferred phase-safe compiled-circuit packet](../../assets/generated/simulation/stochastic-qsp/phase-safe-20261118/stochastic-qsp-phase-safe-download.zip)
contains **30 actual Clifford+T compilations**: four stochastic branches and
the degree-8 baseline at each retained size. Resets and every readout remain
in the instructions. A guarded numerical synthesis allocation of 0.0025 per
complete circuit limits bounded-score bias to 0.005. The complete compiled
unitaries are also checked at one and two spins, without phase alignment; the
largest spectral discrepancy is $8.29\times10^{-5}$. The larger sources are
compiled and counted without dense quantum simulation.

The physical model forms a componentwise maximum of every reachable branch's
actual event counts. That vector is a **provisioning envelope, not an
executed circuit**. It reserves one distance, factory and global supply-retry
cap for all 14,737 trials. The deterministic baseline is independently
authenticated and shown to fit that same envelope; its body is then priced
at the same machine. No factory configuration changes after a branch choice.

The following rows use the smallest physical-qubit count among the retained
feasible candidates for each size. Times include complete prepared/measured
trials and the separately bounded controller slots. Stochastic time is the
exact weighted **nominal reserved schedule time**, not an expectation of
fault-dependent physical runtime or a measured runtime.

| Data spins | Shared physical qubits | Shared data distance | Deterministic time (s) | Stochastic nominal time (s) |
|---:|---:|---:|---:|---:|
| 1 | 159,395 | 15 | 505,760 | 472,716 |
| 2 | 161,191 | 15 | 581,196 | 543,207 |
| 4 | 164,783 | 15 | 741,507 | 692,996 |
| 8 | 171,967 | 15 | 1,099,883 | 1,027,814 |
| 16 | 186,335 | 15 | 1,967,658 | 1,838,403 |
| 32 | 215,071 | 15 | 4,307,290 | 4,023,390 |

The modeled nominal-time ratio is about 0.934 at this matched target and
accuracy. These large times reflect the specified serialized patch and
capped factory-supply scenario. All other candidate points, complete event
ledgers, code exposure, factory calibration pins and failure components are
retained in the [report](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/simulation/stochastic-qsp/physical/physical-resources.json).
The full statistical, physical/selector and factory-availability union bound
is below 0.05 in every reported candidate.

Hardware assumptions remain those of the frozen separate serialized
instrument surface-code scenario, with physical error $10^{-4}$ and the
authenticated retained QDK factory catalog. This is not a new native factory
search or a transfer of the Grover/PSSPC baseline. Random-bit quality and
latency, host arithmetic/storage, formal synthesis intervals and hardware
layout/decoder throughput remain assumptions or exclusions. Lower mean
degree alone still does not establish a physical advantage.

### Saved-word verification and scalar-phase preservation

The preferred packet reconstructs every compilation from the exact saved
phase plans, local Clifford+T words and word phases. It performs no phase
refitting, native Ross–Selinger resynthesis or new QDK search. Every source
and compiled signature, event count, local matrix-error guard and complete
fixed-machine model is checked, including all six sizes and the actual
deterministic baseline. The [technical receipt](../../assets/generated/simulation/stochastic-qsp/phase-safe-20261118/technical-verification.json)
records the complete 30-row verification.

The corrected OpenQASM 3 files retain the complete scalar with `gphase`.
Their primitive instruction bodies and resource counts remain identical to
the historical exports. The regression check uses a retained one-spin circuit
whose scalar is close to $\pi$: erasing that scalar leaves gate counts and
measurement probabilities unchanged, but gives a coherent-operator error
above 1.9. The corrected complete operator meets the 0.0025 synthesis
allocation without phase alignment. A closed flat-instruction parser verifies
every corrected circuit's full signature; one- and two-spin unitary matrices
are additionally checked.

The [original physical packet](../../assets/generated/simulation/stochastic-qsp/physical/stochastic-qsp-physical-download.zip)
and logical packet remain historical evidence with their original hashes.
The new companion binds those outer manifests, its independent review receipt
and the new verifier/helper source hashes separately. The saved models and
reported nominal times are preserved; no historical snapshot is rebound to
the new helper code.

## Reproduction, limits and formalization

Download the [complete packet](../../assets/generated/simulation/stochastic-qsp/stochastic-qsp-download.zip),
[source](../../assets/generated/simulation/stochastic-qsp/stochastic_qsp.py),
[phase plans](../../assets/generated/simulation/stochastic-qsp/phase-plans.json),
[checks](../../assets/generated/simulation/stochastic-qsp/checks.json),
[logical scaling](../../assets/generated/simulation/stochastic-qsp/logical-scaling.json)
and [provenance](../../assets/generated/simulation/stochastic-qsp/provenance.json).
The packet includes the exact sources, lock, license and reproduction command.
Outputs always go to a fresh directory. Its source record distinguishes
committed source from exact working bytes when authoring was uncommitted.
The preferred phase-safe physical download includes a repository-shaped source tree,
locked environment, authenticated logical inputs and every retained factory
calibration needed for its reproduction command. Historical logical records
keep their original physical/synthesis flags; the fresh physical evidence is
recorded separately.

The generator supports 32 data wires, eight explicit Pauli terms and degree
32, subject to a primitive-operation preflight. Dense validation is separate:
at most six total wires and 5,000 source operations; the retained study uses
one and two data spins. No GPU or remote result is used.

Original MIT code reuses this project's real-QSP fitter, interval arithmetic
and Pauli loader. [Qiskit](https://github.com/Qiskit/qiskit) 2.6.2 is
Apache-2.0; [NumPy](https://github.com/numpy/numpy) 2.5.4 and
[SciPy](https://github.com/scipy/scipy) 1.18.1 are BSD-3-Clause.
The physical factory calibrations credit the exact
[QDK source revision](https://github.com/microsoft/qdk/tree/81de0d2e5347e1e9f10e05066320fffdb3b7058c)
and retain their authenticated original reports.
No upstream author code or figure is copied. The interval calculation concerns
the mathematical named-gate model; floating nested-control realization is
numerically checked, and physical compilation/faults retain their own scope.
No proof-assistant theorem for this implementation has been reproduced.

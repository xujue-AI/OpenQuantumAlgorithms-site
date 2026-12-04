---
title: "Accepted outputs of stochastic QSP"
description: "Actual normalized filter outputs, matched deterministic accuracy, complete postselection caps and conditional physical accounting."
downloads:
  - file: ../../notebooks/simulation_stochastic_qsp_normalized.ipynb
    title: "Reproducible normalized-output notebook"
  - file: ../../assets/generated/simulation/stochastic-qsp-normalized-phase-safe/phase-safe-download.zip
    title: "Phase-safe compiled circuits and saved verifier"
  - file: ../../assets/generated/simulation/stochastic-qsp-normalized/stochastic-qsp-normalized-download.zip
    title: "Original source and result archive"
  - file: ../../assets/generated/simulation/stochastic-qsp-normalized/logical-scaling.json
    title: "Normalized workloads and size scaling"
  - url: https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/simulation/stochastic-qsp-normalized/physical-resources.json
    title: "Actual compilations and restricted physical model"
---

## Motivation and intuition

A postselected filter changes both the probability of success and the state
conditioned on success. Its accepted output is often the quantity needed by
the next algorithm. Stochastic QSP samples a polynomial circuit, so acceptance
also changes the distribution of sampled branches. Average the raw success
maps first and normalize the mixture once.

This article implements a separate accepted-output example for the
[stochastic-QSP construction](stochastic-qsp.md), based on Martyn and Rall
{cite:p}`ham_stochastic_qsp_2025`. It uses original circuit and phase-generation
code. The older article's unconditional score has a different error and
sampling contract. Here the requested output is the data-Z0 mean of a
normalized filter state, with total mean error at most .05 and total failure
probability at most .05.

The target is an explicitly specified real filter, rather than a claim of
complete complex Hamiltonian evolution. One- and two-data-wire circuits have
executed independent checks. Six size rows through 32 data wires were
materialized. The companion notebook is authored; its separate execution is
required before publication.

## Fundamental algorithm and normalized complexity

Let $A$ be a Hermitian contraction. Fix

$$F(x)=\frac{3/2-x^2}{9-8x^2}
=\sum_{j=0}^{\infty}\frac{2^{-j}}4T_{2j}(x),\qquad -1\le x\le1.$$

Writing $y=x^2$, the derivative of $(3/2-y)/(9-8y)$ is
$3/(9-8y)^2$. Consequently $1/6\le F(x)\le1/2$.
For any normalized input density matrix $\rho$, the ideal success probability
of $F(A)$ is at least $p_0=1/36$.

The finite construction retains coefficients through degree $d=28$ and
always executes the core through degree $\ell=10$. A branch of degree k
contains the core plus one amplified tail coefficient:

$$p_k=|c_k|/S,\quad P_k=P_{10}+(c_k/p_k)T_k,
\quad S=\sum_{k>10}^{28}|c_k|.$$

The nine degrees are 12,14,…,28, with integer weights
256,128,…,1 and denominator 511. The mean signal degree is
$7136/511\approx13.9648$. These are actual polynomial circuits with Pauli
coefficient PREPARE, signed SELECT, inverse PREPARE and projector phases,
using the existing Hermitian-involution real-QSP convention
{cite:p}`sim_qsp_2017,sim_qsvt_2019`.

The implemented ideal success map is

$$\Lambda(\rho)=\sum_k p_kP_k(A)\rho P_k(A)^\dagger,$$

and the requested normalized output is $\Lambda(\rho)/\operatorname{tr}\Lambda(\rho)$.
Individual normalized branch states would produce a different answer.

For this geometric family, the omitted tail is $\epsilon=1/65536$, every
member's target error is at most $\delta=1023/65536$, and
$\|F\|\le1/2$. Expanding the mean map gives the unnormalized error bound

$$\tau_{\rm analytic}=\delta^2+2(1/2)\epsilon
=\frac{1112065}{2^{32}}.$$

If a success-map error is at most $\tau<p_0$, its success probability is
at least $p_0-\tau$. Normalization and the triangle inequality give

$$\left\|\frac{\Lambda(\rho)}{\operatorname{tr}\Lambda(\rho)}
-\frac{F(A)\rho F(A)}{\operatorname{tr}F(A)\rho F(A)}\right\|_1
\le\frac{2\tau}{p_0-\tau}.$$

This also bounds an operator-norm-one observable's mean error. The ideal
ensemble bound is about .01881785. At the same .020 normalized source
allowance, the minimum even deterministic truncation under this tail bound
has **degree 20**, with ideal bound about .01773836. Degree 18 fails .020.
This is a bounded approximation comparison, not a minimum physical-cost
claim.

![The exact filter, deterministic truncation and nine stochastic member functions.](../../assets/generated/simulation/stochastic-qsp-normalized/filter-family.png)

## Actual small circuit and independent classical answer

The materialized family uses $H_n=I+X^{\otimes n}+Z^{\otimes n}$,
$A=H_n/3$ and the input $|+i\rangle$ on data wire 0, with all other data
wires zero. Every trial resets all n+3 wires, constructs that input with H/S,
executes a complete branch and reads every ancilla and every data wire.
Acceptance requires all three ancillas to be zero. The finite phases are
generated and checked against the exact rational coefficients.

```python
from openquantum.simulation import stochastic_qsp as sq
from openquantum.simulation import stochastic_qsp_normalized as sn

plan = sq.polynomial_ensemble(sq.geometric_coefficients(28), 10)
phases = sq.fit_ensemble(plan, seed=17, max_seconds=15)
cores = [sq.build_filter(sq.signal_family(1), p) for p in phases]
trials = [sn.build_trial(c, input_mode="plus_i") for c in cores]
```

![Actual degree-12 filter with nested controls visible; full primitive reset/preparation/readout programs are downloadable.](../../assets/generated/simulation/stochastic-qsp-normalized/actual-degree12-filter-circuit.png)

The degree-12 branch has 829 complete source primitives; the degree-28
branch has 1901. The deterministic degree-20 trial has 1365.
The [one-wire record](../../assets/generated/simulation/stochastic-qsp-normalized/n1-independent-comparison.json)
retains every raw branch density and readout probability. Its stochastic
acceptance is approximately .03892844086 and its normalized Z0 mean is
.19800979752. The independent rational target gives .03891545498 and
.19801576038. The normalized trace error is approximately .00041637.

Independent answers use direct matrix Chebyshev recurrences and the rational
matrix function, without the phase fitter or circuit response helper. Checks
include every matrix-unit input of the success map, complex matrix entries,
the complete reset programs from maximally mixed joint states, all failed
outcomes and a deterministic comparison. Two data wires have a separate
[complete record](../../assets/generated/simulation/stochastic-qsp-normalized/n2-independent-comparison.json).
No quantum shots were sampled, no global phase was fitted away, and raw
probabilities were neither clipped nor renormalized. The largest success-map
matrix-entry residual is below $1.3\times10^{-15}$; density arithmetic
retains a minimum raw diagonal around $-6.8\times10^{-17}$ as numerical
roundoff.

## End-to-end resources and size scaling

All size rows hold the target, normalization, input preparation, source and
sampling allowances, and physical assumptions fixed. For this explicit
three-string family and input, the complete primitive count is

$$C(n,d)=(32n+35)d+2n+23.$$

It includes every coefficient loading/unloading, controlled Pauli action,
projector phase, input preparation, reset and readout. At fixed accuracy it
is linear in n, with n+3 live quantum wires. The separate bounded simulator
stops at two data wires; the generator permits 32.

| Data wires | Degree-12 branch | Degree-28 branch | Degree-20 deterministic |
|---:|---:|---:|---:|
| 1 | 829 | 1901 | 1365 |
| 2 | 1215 | 2799 | 2007 |
| 4 | 1987 | 4595 | 3291 |
| 8 | 3531 | 8187 | 5859 |
| 16 | 6619 | 15371 | 10995 |
| 32 | 12795 | 29739 | 21267 |

The [ledger](../../assets/generated/simulation/stochastic-qsp-normalized/logical-scaling.json)
adds the independent phase/loading block allowance $e_k$ as
$\sum_kp_k(e_k+e_k^2)$ to the stochastic CP bound. Each target block has
norm at most 1/2. After this addition, the normalized source bound is about
.01881798; the deterministic bound is about .01773836. They both fit .020.
The interval statement still excludes floating nested-control realization.
The small matrix checks supply numerical evidence for that lowering, rather
than a certificate for every size.

### Synthesis, confidence and complete retries

Allocate the .05 mean tolerance as .020 source bias, .005 synthesis bias and
.025 sampling error. Set $p_{\rm src}=p_0-\tau_{\rm source}$. A whole-unitary
synthesis error $\sigma$ changes a success substate by at most $2\sigma$.
Its additional normalized mean error is bounded by
$4\sigma/(p_{\rm src}-2\sigma)$. Therefore use

$$\sigma=\frac{.005\,p_{\rm src}}{4+2(.005)},\qquad
p_{\rm compiled}=p_{\rm src}-2\sigma.$$

The stochastic allowance is approximately $3.4313\times10^{-5}$.
It is derived for this accepted-output denominator; an unconditional-score
synthesis allowance cannot be transferred here.

Reserve .019 failure for sampling, .010 for exhausting the attempt cap,
.001 for the finite integer branch selector, .015 for physical faults and
.005 for factory availability. The reservations total .05. Hoeffding gives

$$N_{\rm acc}=\left\lceil\frac{2\ln(2/.019)}{(.025)^2}\right\rceil=14901.$$

Chernoff and a success lower bound give the complete-attempt cap

$$M=\max\left\{\left\lceil\frac{2N_{\rm acc}}{p_{\rm compiled}}\right\rceil,
\left\lceil\frac{8\ln(1/.010)}{p_{\rm compiled}}\right\rceil\right\}.$$

The caps are **1,085,675 stochastic** and **1,085,094 deterministic** trials.
Every capped trial is charged, including failures and records after enough
accepts have accumulated. The streaming estimator uses the first required
accepted outputs. Under iid branch choices and Born readouts, those outputs
have the normalized mixed-map distribution. The selector uses exact integer
rejection sampling, with a 32-redraw cap and a separately checked whole-run
overflow bound. Its example file demonstrates classical choices, not quantum
sampling.

Expected source work uses the mean degree 13.9648. Worst-case stochastic
provisioning must cover degree 28 and the whole attempt cap. The ledger
reports both. A lower mean degree establishes no physical improvement by
itself.

### Conditional physical accounting

All nine one-data-wire branches and the deterministic source have been
compiled with the shared Clifford+T instrument compiler. The
[physical record](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/simulation/stochastic-qsp-normalized/physical-resources.json)
preserves actual Ross–Selinger gate words, all source/compiled identities,
complete QASMs, reset/readout boundaries and deterministic line routing.
The ten full-unitary checks include global phases and have operator error
below $9.2\times10^{-7}$, within the allocated allowances. The observed
normalized synthesis trace errors are approximately $5.7\times10^{-7}$
stochastic and $4.5\times10^{-6}$ deterministic. These are bounded numerical
checks of the four-wire sources.

The preferred [compiled-circuit download](../../assets/generated/simulation/stochastic-qsp-normalized-phase-safe/phase-safe-download.zip)
is a separate phase-safe companion. Its ten QASMs restore the recorded
whole-circuit scalar using a zero-wire `gphase` statement. The literal native
gate words, resets, readout and counted resources are preserved. The original
archive remains historical evidence; its compiled QASM exports omitted those
scalar phases.

The physical estimator authenticates every positive-weight branch and
reserves a componentwise maximum of its event counts. This is a counting
envelope, with one machine, distance, factory and retry cap for every
possible branch sequence. The exact integer selector and its reliability
premise are supplied explicitly. Selector predicates and at most five
accepted-estimator predicates are charged for every complete attempt.
Expected branch multiplicities are kept separate from worst-case provisioning.

The unchanged scenario uses physical error rate $10^{-4}$, 100 ns physical
gates, 500 ns measurement, 100 ns initialization, a 1000 ns code cycle and
10,000 ns controller reaction. The complete profile is retained in the
report. Its available authenticated factory calibrations have data distances
11 and 15; this is a restricted catalog, rather than a search over every
possible surface-code machine.

**Both normalized workloads have no feasible common machine in the retained
restricted catalog.** Their records preserve that failure. The catalog
result does not establish physical impossibility and supplies no space-time
improvement claim. No native factory search was performed. Offline
coefficient fitting, circuit generation and synthesis time are recorded but
excluded from the physical runtime model; arithmetic/storage and host
processing outside its explicit predicate-cycle model remain unmeasured.

The guarded synthesis estimates are numerical, and source/synthesis interval
certification and hardware execution remain separate requirements. The
frozen Grover/PSSPC baseline and its assumptions remain unchanged.

## Reproducibility, simulation and formalization

The [source packet](../../assets/generated/simulation/stochastic-qsp-normalized/README.md)
contains the original MIT modules, all 60 complete QASMs, exact stored phases,
10 compiled QASMs, full small records, generator, Python lock and payload
hashes. The generator
also runs from its detached flat download. Python 3.12.14, Qiskit 2.6.2
(Apache-2.0), NumPy 2.5.4 and SciPy 1.18.1 (BSD-3-Clause), and Matplotlib
3.11.2 are recorded. Exact upstream packages are credited in the
[provenance record](../../assets/generated/simulation/stochastic-qsp-normalized/provenance.json)
and the Qiskit citation {cite:p}`sim_qiskit_262`.

The [saved verifier](../../assets/generated/simulation/stochastic-qsp-normalized-phase-safe/verify_simulation_stochastic_qsp_normalized_saved.py)
reconstructs all ten sources from their exact stored phases, replays the
retained words and scalar phases, checks source/compiled signatures and
events, and repeats the normalized budgets and catalog refusals. Its
four-wire full-unitary comparisons use no global-phase alignment. It performs
no new fitting, Ross–Selinger synthesis or QDK search. The
[companion manifest](../../assets/generated/simulation/stochastic-qsp-normalized-phase-safe/manifest.json)
binds the original manifest/report, source/helper/verifier bytes, corrected
QASMs and the [independent review](../../assets/generated/simulation/stochastic-qsp-normalized-phase-safe/independent-review.json).
The 40-file flat download also passes standalone verification with its frozen
sources and factory data.

```console
python scripts/generate_simulation_stochastic_qsp_normalized.py --output-dir fresh-run
python scripts/generate_simulation_stochastic_qsp_normalized.py --output-dir large-run --sizes 32 --generate-only
python scripts/verify_simulation_stochastic_qsp_normalized_saved.py --companion assets/generated/simulation/stochastic-qsp-normalized-phase-safe
```

The [notebook](../../notebooks/simulation_stochastic_qsp_normalized.ipynb)
contains six bounded code cells. No Lean or Rocq proof of this normalized
implementation correspondence has been reproduced. Exact coefficient
algebra, directed-Decimal phase/loading bounds, independent matrix answers,
small circuit checks and formal correctness are distinct forms of evidence.

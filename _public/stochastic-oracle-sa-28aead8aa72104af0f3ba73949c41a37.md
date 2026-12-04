---
title: "Sampling with stochastic quantum oracles"
description: "An executed scalar QSVRG-LMC pilot with literal stochastic-oracle arithmetic, capped quantum variance reduction and independent finite-law checks."
---

:::{warning} Bounded scalar implementation; general and physical guarantees remain planned

The example executes reversible same-index access, scalar quantum mean
estimation and the Sidford–Zhang randomized wrapper inside a four-step
QSVRG-LMC controller. Its geometric, precision, operation and domain limits
produce explicit aborted outcomes. The generic multivariate estimator,
uncapped unbiasedness theorem, continuous sampling guarantee, native gate
synthesis, surface-code mapping and formalization are not completed by this
pilot. High-precision QPE runs use a checked clean-subspace CPU simulator;
only the two- and three-clock-qubit circuits receive full source simulation.
:::

## Motivation and intuition

Many tasks ask for a classical sample from
$\pi(x)=Z^{-1}\exp[-f(x)]$. When $f=N^{-1}\sum_i f_i$, evaluating every
component gradient at every step can be costly. A reference gradient and a
same-index difference reduce the variance of the work between refreshes.
Quantum mean estimation changes the cost of estimating that remaining mean.
It does not remove component access, gradient refreshes or classical feedback.

This implementation follows Algorithm 2 of the September 2, 2026 **v2**
manuscript by Ozgul, Li, Mahdavi and Wang
{cite:p}`stoch_ozgul_v2`. Its variance reducer uses Algorithms 1 and 3 of the
published NeurIPS 2023 Sidford–Zhang paper {cite:p}`stoch_sz23`. These source
versions are stated because later manuscript and archival metadata are not
interchangeable correctness evidence.

## Fundamental procedure and its accuracy contract

QSVRG-LMC periodically records a reference $r$ and its full gradient
$g_r=N^{-1}\sum_i\nabla f_i(r)$. Between refreshes it prepares

$$
C_i(x,r)=\nabla f_i(x)-\nabla f_i(r)+g_r,
\qquad \mathbb E_i C_i=\nabla f(x),
$$

then uses a quantum estimate $g_k$ in

$$
x_{k+1}=x_k-\eta g_k+\sqrt{2\eta}\,z_k,
\qquad z_k\sim\mathcal N(0,1).
$$

Smoothness and strong convexity or a suitable log-Sobolev condition enter
the manuscript's convergence theorems. A Wasserstein target and a KL target
are different tasks. We do not transfer the manuscript's numerical step-size
conditions to this rounded, stopped chain. In particular, Theorem 2.5's
displayed condition uses $\alpha^2$, while its proof uses $\alpha$. We retain
that source discrepancy rather than derive a numerical step-size certificate
from it. This implementation is not a proof of those statements
{cite:p}`stoch_ozgul_v2`.

### Quantum mean estimation and the fresh-sample wrapper

For this bounded scalar example, one QPE amplitude estimate is decoded,
rounded to $k/K$, and repeated an odd number of times. The median supplies a
mean estimate with a separately allocated ideal-arithmetic error and failure
allowance. This is an original scalar construction, using the amplitude
estimation guarantee of Brassard et al. {cite:p}`stoch_bhmt`; it is not an
implementation of the generic multivariate primitive in Sidford–Zhang.

Let $L_{\rm var}$ bound the standard deviation of the component random
variable and let $s\le L_{\rm var}$ be the wrapper's requested standard
deviation. The implemented `QuantumMeanEstimation+` first calls the scalar
mean primitive at absolute error $s/4$ and failure
$\delta=(s/(4L_{\rm var}))^6$. It obtains a **fresh** ordinary component
sample $X_2$. It accepts the estimate $X_1$ when

$$
|X_1-X_2|\le D,
\qquad D=s/4+16L_{\rm var}^3/s^2.
$$

Otherwise it obtains another independent component sample $X_3$ and returns
that value. There is no exact-gradient fallback. The small example's bounded
support makes the rejection branch unreachable for the admitted parameters,
but every actual invocation still pays for $X_2$. Independent boundary and
fresh-fallback tests exercise both branches of the wrapper {cite:p}`stoch_sz23`.

### Randomized variance reduction and finite tails

The published variance reducer obtains a base estimate $\mu_0$, samples a
positive geometric level with $\Pr(J=j)=2^{-j}$, and independently obtains
$\mu_J$ and $\mu_{J-1}$ at standard deviations
$2^{-3J/4}\widehat\sigma/10$ and
$2^{-3(J-1)/4}\widehat\sigma/10$. Its output is

$$
V=\mu_0+2^J(\mu_J-\mu_{J-1}).
$$

The infinite-level construction underlies the unbiasedness result. Here
$J>2$ aborts **after** the base estimate and its fresh sample have been paid.
The geometric tail probability for a nondegenerate invocation is $q=1/4$.
It is an admission failure, distinct from a physical fault.

Writing $m_j=\mathbb E\mu_j$, the finite admitted subprobability mean obeys

$$
\mathbb E[V\mathbf1_{J\le L}]=m_L-2^{-L}m_0.
$$

Consequently its conditional bias against the true mean $\mu$ is
$[(m_L-\mu)-2^{-L}(m_0-\mu)]/(1-2^{-L})$. The independent reference evaluates
this identity. Neither a small observed bias nor a value that rounds to zero
establishes unbiasedness. Finite decoding also prevents this implementation
from taking the infinite-precision limit required by the general theorem.

### Related variants remain planned

The source manuscript also considers Hamiltonian Monte Carlo, which requires
momentum updates and their full estimator/evolution accounting, and a noisy
zeroth-order variant. The latter needs coherent access to a repeatable random
seed at different inputs; an ordinary noisy function service does not supply
that oracle. Their gradient estimation, controller, accuracy and mixing
contracts have not executed here. The published generic variance reducer's
expected query dependence is $\widetilde O(\sqrt d\,L_{\rm var}/\widehat\sigma)$
under its oracle and moment assumptions. That query model is separate from
the fixed-point scalar circuit cost measured below
{cite:p}`stoch_sz23,stoch_ozgul_v2`.

## Executed circuit and the small task

We use

$$
f_0(x)=\tfrac12(x+1)^2,\qquad f_1(x)=\tfrac32(x-1)^2.
$$

Their average gives a continuous target with mean $1/2$ and variance $1/2$.
The gradients are $x+1$ and $3x-3$; their control variates are
$g_r+a_i\Delta$ with $a_i\in\{1,3\}$ and $\Delta=x-r$.
The true control-variate mean is $2x-1$, its variance is $\Delta^2$, and the
implemented smoothness bound is $3$. Unequal slopes ensure a nontrivial
same-index check.

The oracle acts additively on an occupied accumulator:

$$
|X,i,Y\rangle\mapsto
|X,i,Y+G_i(X)\bmod2^b\rangle,
\quad G_0=X+2^f,\quad G_1=3X-3\cdot2^f.
$$

Its generator uses actual controlled increments of powers of two, signed
fixed-point input and modular carries. It contains no dense reference matrix
or gradient lookup table as a gate. Exhaustive occupied-accumulator, coherent
control, inverse and whole-phase checks compare this source with independent
integer arithmetic.

The amplitude sampler queries $G_i(x)$ and subtracts $G_i(r)$ using the
**same coherent index**, tests the computed difference, and uses a uniform
coin to encode probabilities $(a_i+1)/4$. It then uncomputes the test,
arithmetic and input loading. Thus its success probability is $p=3/4$.
Preparation $A$ costs four gradient calls; each Grover iterate costs eight.
The controlled Grover minus sign becomes an explicit clock Z gate.

![Source-backed QPE overview](../../assets/generated/optimization/stochastic-oracle-sampling/figures/circuit-overview.svg)

This overview uses source-backed blocks. Their literal definitions and
expanded standard-gate exports accompany the generator. Default data width
is 13 qubits. The complete two-clock-qubit trial uses 15 live qubits,
28 gradient calls, resets and clock readout. Its pinned logical lowering
contains 75,632 operations. The three-clock-qubit trial uses 16 live qubits,
60 gradient calls and 162,074 operations. These are standard-gate counts,
before native synthesis or a physical resource model.

Full source simulation checks the raw two-bit clock law
$(1,6,3,6)/16$. Its naive amplitude decoder has mean $9/16$ rather than
$3/4$; this low-precision decoder alone is biased. The default mean wrapper
instead admits widths 8, 9 and 11 with 115, 131 and 149 independent QPE
repetitions, respectively. It rounds amplitude to $K=128$ keys before taking
the median. Ideal decoding error $2|\Delta|/K$ is included in its allocation.
The remaining phase allowance uses
$\pi/M+\pi^2/M^2$ with ideal single-run success at least $8/\pi^2$.
Hoeffding's bound sets the odd repetition counts {cite:p}`stoch_bhmt`.

Those high-precision circuits exceed the 200,000-operation materialization
cap. Executable OpenQASM 3 loop programs preserve their actual lowered A/CQ
definitions and repetitions. The CPU simulator extracts the clean active
subspace from the literal arithmetic source, evolves the clock recurrence
and applies an FFT. It does not simulate billions of expanded gates.
Independent two-phase laws agree numerically with this simulator. Such
floating comparisons do not certify its ideal-arithmetic failure allowance.

## End-to-end resource analysis

The generator separates input width $w$, fractional width $f$, accumulator
width $b$, phase width $r$, repetition count $t$, level cap and outer steps.
This pilot fixes **two components and one dimension**. Increasing $w$ studies
fixed-point representation cost; it is not a demonstrated scaling result in
the number of components or problem dimension.

Live quantum space is $w+1+b+3+r$. For a mean call its exact source composition
is $t[A+H_{\rm clock}+(2^r-1)\,CQ+\mathrm{IQFT}]$, with
$t[4+8(2^r-1)]$ gradient calls. The resource record counts every initial and
epoch refresh, input/index preparation, signed arithmetic and inverse,
control/clock phase, repeated mean call, fresh component sample, reset,
readout, Gaussian draw, rounded update and work preceding an abort. The
literal manuscript's initial and $k=0$ full-gradient refreshes both remain.

For one nondegenerate default variance-reduction invocation, the level
subroutine query costs, including $X_2$, are 235,062, 536,054 and 2,440,622.
Its expected capped attempt costs 1,364,789 gradient calls; the worst admitted
level-two attempt costs 3,211,738. An aborted tail still pays the base cost.
These expectations are separate from the full chain, which can skip
degenerate control variates or stop on domain exits.

:::{important} Physical accounting is partial

The source contains arbitrary rotations and no native Clifford+T synthesis
certificate. The [source-derived diagnostic](#optimization-stochastic-surface-20261125)
prices a quantum and decoding envelope; all six factory scenarios were refused.
Gaussian and arithmetic feedback remain unpriced. The [finite output proof](#stochastic-interface-infeasibility-20261125)
also rules out meeting the original continuous target in TV or KL through this
interface. Costing a discretized target or a Wasserstein guarantee would be a
separate workload with its own accuracy, success and hardware assumptions.
:::

```{include} ../../fragments/resources/20261125/optimization-stochastic-surface.md
```

```{include} ../../fragments/resources/20261125/stochastic-interface-infeasibility.md
```

## Classical simulation, stopped cases and reproducibility
The pilot rounds to eight grid points from $-2$ through $1.5$, uses
$\eta=1/8$, four updates, epoch length two and initial point zero. The
independent comparator derives QPE probabilities analytically, computes the
quantized odd-median law and fresh multilevel convolution, and evolves the
entire finite pair-state chain with Gaussian CDF transitions. Domain exits
and estimator admission failures are absorbing outcomes.

That finite reference has survival mass $0.6819530177$, failure mass
$0.3180469823$, conditional-grid TV distance $0.0960095361$ and W2 distance
$0.2830797432$ against the separately normalized rounded Gaussian target.
These are floating, bounded, conditional diagnostics. They do not establish
continuous mixing. An atomic grid law has infinite true KL against a
continuous Gaussian. Even ordinary unrounded exact-gradient LMC has
stationary variance $1/[2(1-\eta)]$, so its finite step-size effect remains
separate from estimator error.

![Finite conditional distributions and all prescribed outcomes](../../assets/generated/optimization/stochastic-oracle-sampling/figures/finite-chain.svg)

All 32 prescribed default seeds are retained: 23 complete and nine stop at
the geometric cap. Separate saved admission examples exercise domain exit,
arithmetic/controlled-template admission, phase/decoding precision and query
budget exhaustion. They are not added to the default ensemble. The saved
reader independently replays the PCG stream, every phase outcome's CDF bin,
median, fresh component draw, level, update and whole-run workload. It checks
file hashes and the separately selected trusted-manifest identity. Its full
reference check uses a separately trusted reference module whose bytes match
the snapshot; it never dynamically imports producer code from the packet.

The source is original MIT-licensed code, using pinned Qiskit 2.6.2
(Apache-2.0), NumPy 2.5.4 and SciPy 1.18.1. The Python 3.12.14 environment,
complete requirement lock, generator, saved reader, executable notebook and
standard/loop circuit exports accompany the results. Source-origin commit
metadata identifies only the base checkout or a declared download origin;
the actual uncommitted implementation is bound by its file hashes.

The [notebook](../../notebooks/stochastic_oracle_sampling.ipynb),
[generator](../../assets/generated/optimization/stochastic-oracle-sampling/code/scripts/generate_stochastic_oracle_sampling.py),
[saved reader](../../assets/generated/optimization/stochastic-oracle-sampling/code/scripts/verify_stochastic_oracle_sampling_saved.py),
[complete two-bit trial](../../assets/generated/optimization/stochastic-oracle-sampling/circuits/complete-qpe-phase2.qasm3)
and [experiment record](../../assets/generated/optimization/stochastic-oracle-sampling/experiment.json)
make those claims inspectable. Full reader reference replay requires a
separately trusted source installation; `--skip-reference` explicitly
limits an isolated inspection to transcript, resource and hash checks.

No local Lean proof is claimed. Oracle truth tables, coherent circuit checks,
finite estimator laws and chain comparisons establish different pieces of
evidence. Formal circuit correspondence and the uncapped sampling theorem
remain future work.

## References

```{bibliography}
```

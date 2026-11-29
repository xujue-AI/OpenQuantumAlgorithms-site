---
title: "Conditioned high-order multiproduct simulation"
description: "Exact coefficient objectives, explicit coherent access, reset-channel checks and bounded size scaling for high-order multiproduct Hamiltonian simulation."
downloads:
  - file: ../../notebooks/current/simulation_conditioned_multiproduct.ipynb
    title: "Executed conditioned multiproduct notebook"
  - file: ../../notebooks/simulation_conditioned_multiproduct.ipynb
    title: "Retained original multiproduct notebook"
  - file: ../../assets/generated/simulation/conditioned-multiproduct/SOURCE-MANIFEST.json
    title: "Authenticated source and scientific-data manifest"
  - file: ../../assets/generated/simulation/conditioned-multiproduct/requirements-lock.txt
    title: "Exact reproduction environment"
---

## Motivation and task

A product formula replaces a difficult Hamiltonian evolution with easy local
rotations. Making its steps smaller improves accuracy, but increases the work
of every experimental trial. A multiproduct formula offers another choice:
combine several step counts with signed coefficients that cancel the leading
errors. The coefficients must be controlled as carefully as the approximation
order. Large positive and negative terms make coherent preparation more
expensive and amplify the variance of classical estimates
{cite:p}`ham_mpf_coherent_2019,ham_mpf_hybrid_2023`.

This page implements a finite high-order family beyond the
[fixed two-term example](multiproduct.md). It uses an open spin chain,

$$
H=J\sum_{i=0}^{n-2}Z_iZ_{i+1}
  +h\sum_{i=0}^{n-1}X_i+g\sum_{i=0}^{n-1}Z_i,
\qquad
\lambda=(n-1)|J|+n(|h|+|g|).
$$

The recorded cases fix $\hbar=1$, $J=1$, $h=2/3$, $g=1/5$ and $t=1/4$.
They start from $|+i\rangle_0|0\cdots0\rangle$, prepared by H followed by S
on **only the first data qubit** after resetting every wire. The output is
an unconditional evolved data state; the measured task is its $Z_0$ mean.
Every final data bit is read. Qiskit uses qubit zero as the least significant
bit. These parameters differ from the older two-term page, whose numerical
curves and costs do not transfer to this implementation.

:::{note} Scope of the evidence
The scientific packet contains nine predeclared finite numerical cases,
exact rational coefficient checks, 17 generation-only size exports and one
preserved accuracy refusal. Full selector/data columns with initially clean
work, every ancillary Kraus outcome and independent channel constructions
are checked. Two cases also have a direct replay of the complete source with
resets. Arbitrary dirty-work inputs, a reusable externally controlled oracle,
uniform numerical-backend error, native synthesis, physical resources and
mechanized formal proofs remain unverified. The allocated confidence-level
trial populations have not been executed.
:::

## Fundamental algorithm and complexity

Let $S_2(z)$ apply the forward list of ZZ-edge, X-site and Z-site
half exponentials, followed by the same list in reverse order. This is the
symmetric second-order formula. The implementation retains both central half
rotations rather than merging them. For $m$ distinct positive integer step
counts $k_j$, define one macrosegment of duration $\Delta=t/r$ by

$$
U_j(\Delta)=S_2(\Delta/k_j)^{k_j},
\qquad M(\Delta)=\sum_{j=1}^{m}a_jU_j(\Delta).
$$

The exact coefficient conditions are

$$
\sum_j a_j=1,\qquad
\sum_j a_j k_j^{-2\ell}=0\quad(\ell=1,\ldots,m-1),
\qquad
a_j=\prod_{q\ne j}\frac{k_j^2}{k_j^2-k_q^2}.
$$

Symmetry gives an odd formal logarithm for $S_2$. At every Taylor degree
through $2m$, the nonideal terms depend on inverse even powers of $k_j$
that the moment conditions cancel. Thus $M$ has formal approximation order
$2m$. This cancellation statement does not require commuting Hamiltonian
terms, and it does not make $M$ a unitary operator
{cite:p}`ham_mpf_coherent_2019`.

Write $\alpha=\sum_j|a_j|$ and $K_{\rm sum}=\sum_jk_j$. One SELECT call
contains **all** the selected branches, with $K_{\rm sum}$ Strang steps.
For this local chain its evolution work is $O(nK_{\rm sum})$ primitive
actions, before coefficient preparation, predicates and reflections.
One amplified macrosegment uses three B calls, so the complete source has
$O(rnK_{\rm sum})$ evolution work plus those explicitly counted operations.
The paper's well-conditioned construction has step-count cost
$O(m^2\log m)$ and coefficient norm $O(\log m)$ as the order increases.
The bounded
implementation here does not establish the paper's optimized all-order
query complexity or a hardware advantage.

### Four coefficient recipes and two distinct objectives

`published` preserves the conditioning-capped Table I nodes of
**arXiv:1907.11679v2, September 20, 2019** and reconstructs their coefficients
exactly. The integer arithmetic checks normalization, every inverse-even
moment and $\alpha\le2$. Reading a published table is distinct from
reproducing the authors' optimization procedure.

`l1` reproduces Eq. (12)'s fixed-grid problem:

$$
\min_{a\in\mathbb R^M}\|a\|_1,
\qquad V_{\ell k}=k^{-2\ell},\quad Va=e_1,
\quad k=1,\ldots,M,\quad\ell=0,\ldots,m-1.
$$

The code enumerates admitted $m$-element basic supports using rational
arithmetic, then supplies a dual vector $y$ with
$|V^Ty|\le1$ and $y_0=\alpha$. Matching primal and dual objectives
certifies the optimum on that complete fixed grid, including unused nodes.
For $m=3$, $M=6$, the selected nodes are $(1,2,6)$,

$$
a=(1/105,-1/6,81/70),\quad \alpha=4/3,
\quad y=(4/3,-37/3,12).
$$

This minimizes the coefficient norm on that grid, with step sum nine.
The conditioning-capped published nodes $(1,2,4)$ instead have step sum
seven and $\alpha=17/9$. A better coefficient norm need not mean less
source work.

`step-sum` solves a different problem described in Appendix A and the
lower part of Table I: minimize the sum of active positive integer steps,
subject to the same $m$ moments and $\alpha\le2$. The finite search domain
is derived from a feasible candidate's step sum, rather than selected as
an arbitrary numerical cutoff. This reproduction is capped at $m\le6$.

`chebyshev` implements a finite instantiation of the rounded first half of
the $2m$-point construction in Eq. (10):

$$
k_j=\left\lceil\frac{K}{\sin(\pi(2j-1)/(8m))}\right\rceil,
\qquad j=1,\ldots,m.
$$

The printed condition is $K<\sqrt8\,m/\pi$; this code chooses
$K=9m/10$. Rational enclosures
certify each integer ceiling, and each admitted case separately checks
positive distinct steps and the coefficient norm. The printed inequality
alone is not treated as an all-order uniqueness proof. The normalization-two
coherent route rejects any recipe whose exact $\alpha$ exceeds two.

### Preserved order-ten result and independent step-sum optimum

The published order-ten nodes remain $(1,2,3,5,12)$, with step sum 23.
An independently derived feasible support is $(1,2,3,4,12)$, with

$$
a=\left(\frac1{51480},-\frac{16}{1575},\frac{243}{1400},
         -\frac{128}{315},\frac{31104}{25025}\right),
\quad \alpha=\frac{2887}{1575}<2,
\quad K_{\rm sum}=22.
$$

Its five moments are exactly $(1,0,0,0,0)$. The published support has
slightly smaller conditioning,
$\alpha_{\rm pub}=21900089/11995200$, but larger step sum. The published
row is therefore a valid formula and a coefficient-norm optimum on
the fixed grid $1,\ldots,12$;
it is not the global step-sum minimum under only those moment and
$\alpha\le2$ constraints. We preserve both results and their different
objectives. The paper does not disclose enough implementation detail to
recover the authors' entire postprocessing sequence.

Here is why the independent step-sum conclusion is finite and global over
finite active supports. Fewer than $m$ distinct active nodes cannot satisfy
the moments: the polynomial $Q(x)=\prod_j(x-k_j^{-2})$, of degree below
$m$, would give $\sum_ja_jQ(k_j^{-2})=Q(0)\ne0$, although its left side
vanishes. For any larger finite support, minimize the L1 norm on that fixed
set. The standard-form linear program has an optimal basic solution with
at most $m$ active nodes; the preceding argument forces exactly $m$.
Its L1 norm cannot increase, and dropping positive integer nodes cannot
increase the active step sum. It therefore suffices to consider $m$ nodes.
For five nodes with maximum at least 13, their sum is at least
$13+1+2+3+4=23$. Every improvement on 22 must lie in $1,\ldots,12$.
The independent audit checks all $\binom{12}{5}=792$ such supports exactly.
The producer uses the published feasible sum to reserve a separate
through-13 domain; its record lists those reservations and the
cost-eligible systems it actually evaluates.

The [exact producer certificates](../../assets/generated/simulation/conditioned-multiproduct/scientific/exact-integer-optimization.json)
and [independent rational audit](../../assets/generated/simulation/conditioned-multiproduct/audit/EXACT-AUDIT.json)
retain those roles. A smaller step sum alone does not certify a smaller
physical cost or a better approximation constant.

![Published and independently optimized step sums](../../assets/generated/simulation/conditioned-multiproduct/scientific/conditioning-and-integer-optimization.svg)

## Explicit coherent access and complete output channel

For $\alpha\le2$, append cancelling identity coefficients
$+(2-\alpha)/2$ and $-(2-\alpha)/2$. These padding branches have step
count zero. PREPARE loads selector probabilities equal to the absolute
signed coefficients divided by two; unused labels have zero weight.
Its actual binary controlled-Ry circuit computes the angles from exact
rational masses. The final angle conversion is floating point, so exact
probabilities are an ideal-source premise rather than a certified loader
error bound.

SELECT constructs each binary equality predicate using clean work,
applies the branch sign and controlled Pauli parity rotations, then
uncomputes the predicate. Its inverse is literal reversed source. No
opaque Hamiltonian-evolution instruction stands in for a branch. With
$q=\lceil\log_2(\text{branch count})\rceil$ selector qubits, the circuit
uses $q-1$ work qubits and $n+2q-1$ total wires. Work is clean at the
declared operation boundaries.

Let B denote PREPARE, signed SELECT and inverse PREPARE as a unitary
composition. Its zero-selector block is $M/2$. Reflecting the zero
selector in the clean-work domain gives $R=I-2P$ and one oblivious
amplification round
{cite:p}`sim_taylor_lcu_2015,sim_oaa_2017`:

$$
G=-BRB^\dagger RB,\qquad
G_0=\frac32M-\frac12MM^\dagger M.
$$

The leading minus is implemented by literal X, Z, X, Z gates on a
selector wire. The source global phase is zero, and the OpenQASM 2
exports retain these gates. Primitive count roundtrips are checked;
this does not establish a verified externally controlled export.

The principal circuit resets every selector and work qubit after each
macrosegment and continues with the data. If $K_b$ are **all** ancillary
outcome blocks of G, its local output is

$$
\mathcal E(\rho)=\sum_bK_b\rho K_b^\dagger,
\qquad \text{complete output}=\mathcal E^r(\rho_0).
$$

No acceptance filtering, retry loop or zero-selector-only state is used
for this output. The reset is an essential part of the algorithm, not
an omitted implementation detail. A separate single-macrosegment
`method="lcu"` export reads all wires and supports a heralded B output.
That conditional task has its own success and repetition requirements;
its source is not substituted for the unconditional channel ledger.

## Finite error certificate

An approximation-order label alone does not choose the number of
macrosegments. Here a conservative finite certificate can be evaluated
using rational arithmetic. Put $x=\lambda|t|/r$, $p=2m+1$ and

$$
T_p(x)=\frac{x^p/p!}{1-x/(p+1)},\qquad 0\le x<p+1.
$$

Each Strang branch has a Taylor coefficient norm bounded by
$\lambda^d/d!$: the sum of the norms of its exponential arguments is
$\lambda$, independent of $k_j$. The ideal exponential has the same
coefficient envelope. The moments cancel every difference coefficient
through degree $2m$. The first remaining degree is $p$, and the ratio
of consecutive scalar tail terms is at most $x/(p+1)$. Thus

$$
\|M-U_\Delta\|\le e=(\alpha+1)T_p(x),
\qquad U_\Delta=e^{-iH\Delta}.
$$

This uses the formal logarithm only to identify the cancelled finite
coefficients; it does not assume convergence of an infinite logarithm
or commutator expansion at the selected step size.

Telescoping the three factors of $MM^\dagger M$ gives

$$
\|G_0-U_\Delta\|\le
d=e\left(3+\frac32e+\frac12e^2\right).
$$

Because $G_0$ is a block of an ideal unitary, $\|G_0\|\le1$.
The good-block channel differs from the ideal one by at most $2d$ in
diamond norm. The sum of the other blocks is a completely positive
map whose diamond norm is
$\|I-G_0^\dagger G_0\|\le2d$. Channel composition then gives

$$
\|\mathcal E^r-\mathcal U_t\|_\diamond
\le \min\{2,\ r\min\{2,4d\}\}.
$$

This is a uniform **conditional exact ideal-gate** bound for the full
reset channel. It is stronger in scope than a check on one prepared
state, while usually much larger numerically. It supplies no interval
certificate for IEEE angle conversion, the numerical backend, native
rotations or physical faults. The planner searches $1\le r\le64$ and
refuses a requested target if the bound cannot prove it inside that cap.

## Small circuits and numerical verification

The smallest demonstration uses $n=1$, $m=2$, $r=1$. Its complete
channel trial has four wires and 624 primitive actions, including seven
resets, H/S input preparation and the data readout. The first figure
groups repeated B blocks for readability; the downloadable QASM contains
their primitive gates. The second figure exposes the literal coefficient
loader.

![Complete one-spin amplified trial, including preparation, resets and readout](../../assets/generated/simulation/conditioned-multiproduct/scientific/complete-small-circuit.svg)

![Literal selector preparation circuit](../../assets/generated/simulation/conditioned-multiproduct/scientific/literal-coefficient-loader.svg)

Independent Kronecker Hamiltonians, matrix exponentials, branch products
and a separate selector-unitary completion supply the reference. Checks
compare complete clean-domain B/G columns, coherent phases, the good-block
formula, Kraus completeness and the composed full output channel
{cite:p}`sim_expm_2009,sim_scipy_1181,sim_qiskit_262`.

| Case | Wires | Complete actions | Prepared-state trace distance | $Z_0$ bias | Conditional ideal channel bound |
| :--- | ---: | ---: | ---: | ---: | ---: |
| $n=1$, order 4, $r=1$ | 4 | 624 | $1.98\times10^{-7}$ | $2.56\times10^{-7}$ | $1.32\times10^{-4}$ |
| $n=2$, order 4, $r=2$ | 5 | 1,819 | $1.61\times10^{-6}$ | $3.70\times10^{-7}$ | $2.63\times10^{-3}$ |
| $n=2$, order 6, published | 7 | 2,512 | $3.01\times10^{-8}$ | $3.59\times10^{-8}$ | $5.23\times10^{-4}$ |
| $n=2$, order 8, published | 7 | 3,847 | $2.87\times10^{-11}$ | $2.69\times10^{-11}$ | $3.36\times10^{-6}$ |
| $n=2$, order 6, L1 grid $M=6$ | 7 | 2,824 | $1.33\times10^{-8}$ | $1.60\times10^{-8}$ | $4.23\times10^{-4}$ |
| $n=2$, order 6, Chebyshev | 7 | 6,724 | $2.67\times10^{-12}$ | $3.21\times10^{-12}$ | $4.63\times10^{-4}$ |
| $n=2$, order 10, published | 7 | 5,623 | $1.04\times10^{-13}$ | $7.15\times10^{-14}$ | $1.37\times10^{-8}$ |
| $n=2$, order 10, exact step sum | 7 | 5,467 | $1.21\times10^{-13}$ | $8.26\times10^{-14}$ | $1.37\times10^{-8}$ |
| $n=2$, order 12, published | 7 | 7,414 | $1.41\times10^{-13}$ | $8.45\times10^{-14}$ | $4.27\times10^{-11}$ |

All these conditional ideal-channel bounds meet their predeclared targets:
$10^{-2}$ for the first six cases, $10^{-6}$ for the paired order-ten
cases and $10^{-8}$ for order twelve. The prepared-state numerical
distances also meet those targets. The largest clean-domain source/reference
residual is $1.44\times10^{-13}$. Values near numerical precision are
reported as observations, not exact-zero or backend-uniform certificates.

The direct complete-reset replay is executed for **only the first two
rows**. The other complete channels compose independently checked
all-outcome maps. State trace distance uses the specified input and the
one-half trace-norm convention; the diamond-bound column has uniform
input scope and no one-half normalization. An operator approximation
error, state trace distance and observable bias are different metrics.

![Observed prepared-state error and conditional uniform channel bound](../../assets/generated/simulation/conditioned-multiproduct/scientific/operator-and-channel-errors.svg)

The [full study](../../assets/generated/simulation/conditioned-multiproduct/scientific/study.json)
retains the configurations, coefficients, operation ledgers, targets,
source identities and unverified fields. Download the
[small complete trial](../../assets/generated/simulation/conditioned-multiproduct/scientific/n1-order4/complete-trial.qasm)
or the [order-ten complete trial](../../assets/generated/simulation/conditioned-multiproduct/scientific/n2-order10-exact-step-sum/complete-trial.qasm)
to inspect the primitive source.

## End-to-end resource analysis and fault tolerance

Every complete channel trial charges initialization of all wires, the
H/S input, six PREPARE/inverse-PREPARE calls per amplified macrosegment,
three full SELECT calls, two zero-selector reflections, the literal
minus, all auxiliary resets and every final data readout. Source counts
also retain the seven-T Toffoli decomposition used in computed predicates.
They list arbitrary Ry/Rz occurrences separately from the already explicit
T/Tdagger gates. The reported dependency depth is SDK source depth,
without a hardware schedule or measurement/controller timing model.

For the matched order-ten pair, both circuits use seven wires, twelve
resets, two readouts and 812 explicit T/Tdagger gates. The independent
step-sum support reduces the complete source from 5,623 to 5,467 actions
and from 1,446 to 1,386 unsynthesized rotation occurrences. This is a
measured source-work comparison at the same Hamiltonian, input, time,
ideal error target and statistical allocation. It is not a comparison
of synthesized T counts, physical qubits or runtime.

### Scaling with system size

At fixed coefficient recipe, order, segment count and couplings, the
source width is $n+2q-1$ and the complete work is linear in $n$.
The generation-only fourth-order, $r=1$ records show that dependence:

| Data spins $n$ | Total wires | Complete source actions | Source dependency depth |
| ---: | ---: | ---: | ---: |
| 4 | 7 | 1,494 | 1,023 |
| 8 | 11 | 2,654 | 1,887 |
| 16 | 19 | 4,974 | 3,615 |
| 32 | 35 | 9,614 | 7,071 |

Those rows do not all satisfy a fixed error target. For the same order
and a conditional ideal-channel target $1/100$, the planner selects
$r=5,11,28$ at $n=4,8,16$, giving 7,418, 28,984 and 138,273 complete
actions. At $n=32$ it preserves a refusal: that target remains unproved
within 64 segments. Raising the order to eight at $n=8$ gives a separate
generated target-meeting source with $r=3$, thirteen wires and 33,995
actions. None of these size rows is numerically simulated. Their full
[scaling records](../../assets/generated/simulation/conditioned-multiproduct/scientific/scaling.json)
and [CSV](../../assets/generated/simulation/conditioned-multiproduct/scientific/scaling.csv)
retain depth, generation status and refusals. Multiplying width by source
dependency depth gives a circuit-layer volume only; it does not assign
physical time to gates, resets or readout.

For fixed $m$ and bounded $\alpha$, the conservative small-step certificate
gives the sufficient scaling

$$
r=O\!\left((\lambda|t|)^{1+1/(2m)}
                   \epsilon^{-1/(2m)}\right),
\qquad
C_{\rm trial}=O(rnK_{\rm sum})+C_{\rm access/reset/readout}.
$$

Here $\lambda$ grows linearly with $n$ at fixed local couplings. Holding
time, order, target error and recipe fixed, this sufficient norm-sum
estimate therefore gives $O(n^{2+1/(2m)})$ evolution work, before the
complete readout population. This
norm-sum envelope does not recover the sharper locality/commutator
scaling available in specialized analyses
{cite:p}`sim_trotter_error_2021`. The finite implementation caps are
separate from this sufficient asymptotic statement.

### Readout confidence and complete trial populations

For independent ideal $Z_0$ outcomes in $[-1,1]$, Hoeffding gives
$N\ge2\log(2/\delta)/\epsilon_{\rm stat}^2$ complete fresh trials.
This planner fixes $\delta=1/200$. A finite positive rational series
proves $e^6>400$, allowing the conservative exact allocation

$$
N_{\rm channel}=\left\lceil12/\epsilon_{\rm stat}^2\right\rceil.
$$

At $\epsilon_{\rm stat}=3/100$, this is 13,334 fresh complete channel
trials. The total source work is that population times the full per-trial
ledger. Approximation bias, loader/synthesis error and physical failure
are separate from this statistical allowance. No confidence-level
population of literal quantum trials has been run.

### Original packet and surface-code baseline

The [surface-code baseline](../../appendices/fault-tolerance.md) must
remain fixed for later architecture or co-design comparisons. This
packet provides logical widths, primitive counts, rotation occurrences,
resets, readouts and allocated trial populations. Native angle synthesis,
its error allocation, factory scheduling, code distance, physical
qubits, routing, reset/controller/readout durations and physical faults
have no completed estimate in the original packet. Physical spacetime volume therefore
has no numerical value in this packet. Classical coefficient generation
and output processing are bounded code paths, but their full runtime
and experiment-controller costs are not priced.

The separate matched conditional example below supplies a native-count
envelope and surface-code price for its stated complete task and model.

Any future surface-code, rotation-grouping or alternate-code comparison
must match the Hamiltonian, input/output, accuracy, success and physical
assumptions. Changing an access model or quoting the paper's lower query
count does not close those physical requirements.

```{include} ../../fragments/resources/conditioned-mpf.md
```

## Classical signed variant, simulation and formalization

The classical alternative draws a fresh branch label in every
macrosegment with probability $|a_j|/\alpha$, executes the resulting
ordinary Strang trajectory and measures all data bits. Its single-shot
observable estimator is

$$
Y=\alpha^r\!\left(\prod_{s=1}^r\operatorname{sign}(a_{j_s})\right)Z_0.
$$

Its expectation is the observable of the composed signed channel.
It prepares no signed-mixture quantum state, and the raw estimate is
never clipped to $[-1,1]$. The absolute range is $\alpha^r$, so the
same conservative confidence rule requests
$N_{\rm classical}=\lceil12\alpha^{2r}/\epsilon_{\rm stat}^2\rceil$.
This growth is an essential part of a classical/coherent comparison
{cite:p}`ham_mpf_hybrid_2023`.

Replacing $x$ by $2x$ bounds the Liouvillian Taylor envelope. With
$e_{\rm cl}=(\alpha+1)T_{2m+1}(2x)$, the independent signed-channel
certificate is $r e_{\rm cl}(1+e_{\rm cl})^{r-1}$. It has the same
exact-ideal-gate qualification as the coherent certificate.

The branch selector uses an exact rational rejection law conditional
on ideal fresh fair bits, with a per-pick abort bound $2^{-64}$.
The actual bounded illustration uses seeded `random.Random`; its
uniformity and independence are not formally certified. The captured
$n=2,m=3,r=2$ study contains 32 software/Born draws and complete
trajectory-source checks. Its independent density residual is
$6.99\times10^{-15}$ and its illustrative mean is approximately
$0.44599$. These draws establish neither hardware confidence nor the
execution of the much larger allocated trial population. The
[classical record](../../assets/generated/simulation/conditioned-multiproduct/scientific/classical-study.json)
retains all schedules, signs, readouts and unclipped outcomes.

Dense reference work is admitted separately from source generation:
at most three data qubits, eight total qubits, 65,536 matrix elements
and 200,000,000 reserved source-work units. The complete generator
admits at most 32 data spins, twelve terms, 64 macrosegments and
500,000 primitive actions. Exact support optimization admits at most
six terms, 24 grid points and 20,000 basic supports. Integer, rational
text/exponent and input-sequence limits are checked before conversion,
iteration or circuit allocation. Scalar source preflight constructs
only the small coefficient loader, not an $n$-qubit state or a complete
large circuit. The producer additionally applies its declared
150,000-action per-size-export and 500,000-action aggregate profile.

No Lean, Rocq/Coq or source-to-proof bridge has been reproduced for
this implementation. Exact rational certificates and the mathematical
derivations above are not mechanized proofs. Dense tests provide
bounded numerical evidence, with no claim of unrestricted classical
simulation or a physical fault-tolerance theorem.

## Reproduction and code attribution

The original implementation and figures are MIT-licensed. We use
[Qiskit 2.6.2](https://github.com/Qiskit/qiskit/tree/2.6.2)
(Apache-2.0) for circuits and QASM,
[NumPy 2.5.4](https://github.com/numpy/numpy/tree/v2.5.4)
and [SciPy 1.18.1](https://github.com/scipy/scipy/tree/v1.18.1)
(BSD-3-Clause) for the independent dense reference, and
[Matplotlib 3.11.2](https://github.com/matplotlib/matplotlib/tree/v3.11.2)
under its project license for original figures. The exact environment is
Python 3.12.14 with the
[locked packages](../../assets/generated/simulation/conditioned-multiproduct/requirements-lock.txt).
The method code is original; the cited papers supply the algorithmic
basis, rather than an adopted upstream multiproduct package.

Download the [core source](../../assets/generated/simulation/conditioned-multiproduct/code/conditioned_mpf/core.py),
[independent reference](../../assets/generated/simulation/conditioned-multiproduct/code/conditioned_mpf/reference.py),
[bounded producer](../../assets/generated/simulation/conditioned-multiproduct/code/conditioned_mpf/cli.py),
[source license](../../assets/generated/simulation/conditioned-multiproduct/LICENSE),
[source/data manifest](../../assets/generated/simulation/conditioned-multiproduct/SOURCE-MANIFEST.json)
and [packet manifest](../../assets/generated/simulation/conditioned-multiproduct/packet-manifest.json).
The [passive saved-packet verifier](../../assets/generated/simulation/conditioned-multiproduct/verifier/verify_conditioned_mpf_saved.py)
is available separately from the scientific producer.
The [executed companion notebook](../../notebooks/current/simulation_conditioned_multiproduct.ipynb)
authenticates the packaged source and scientific data before importing
the method, performs the bounded one-spin check, and reads the retained study
separately from generation-only plans. All seven code cells completed in a
Python 3.12.14 kernel; the
[execution profile](../../reproducibility/release-notebook-profiles.json)
records that scope. The
[original source notebook](../../notebooks/simulation_conditioned_multiproduct.ipynb)
remains an unchanged retained download.

From the extracted packet root, use the exact locked environment and
fresh output directories outside the immutable packet:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=code python -B -m pytest \
  -p no:cacheprovider -c code/pytest.ini tests/test_conditioned_mpf.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=code python -B -m conditioned_mpf --output ../NEW_STUDY
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=code python -B -m conditioned_mpf --source-only --n 32 \
  --order-terms 2 --segments 1 --time 1/4 --output ../NEW_SOURCE
```

The second command runs the bounded nine-case study and size-generation
profile; the third only materializes a circuit. Saved-reader results,
fresh producer checks, a Jupyter-kernel run, the site build and successful
publication are separate evidence roles. The portable `article.md`
preserves links intended for its canonical
`algorithms/simulation/conditioned-multiproduct.md` location in the book;
relocate that narrative there to resolve its relative book links.

## References

```{bibliography}
```

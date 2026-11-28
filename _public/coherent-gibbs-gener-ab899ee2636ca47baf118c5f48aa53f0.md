---
title: "Gaussian Gibbs filtering with general Pauli square-root access"
description: "Actual noncommuting Pauli projector/star circuits, uniform ideal quadrature and product-formula bounds, and complete measured attempts."
---

:::{note} Implementation status: bounded general-Pauli access

This extension constructs actual Chowdhury–Somma square-root access for a
specified finite Pauli Hamiltonian, including noncommuting and complex-Y
examples. Five small prepared-state/filter checks have independent matrix
references; two larger cases are source generation only. The independent
projector [coherent Gibbs examples](coherent-gibbs.md) remain separate.

Uniform bounds below concern ideal coefficient loading, rotations, inverse
access and reflections. Their stored values are binary64 evaluations, not
outward error enclosures. Source-realization certificates, actual synthesis,
physical costs and the original paper's optimized precision complexity
remain open. No general low-temperature advantage is claimed.
:::

## Task and normalization

Use $\hbar=k_B=1$ and a stated energy unit. Coefficients are in that unit and
beta is in its inverse; beta-prime below is dimensionless. The input is an
explicit real Pauli sum $H=\sum_jc_jP_j$. String character k acts on system
qubit qk; coefficients, inverse temperature and input term order are recorded.
Define

$$
a=\sum_j|c_j|,\quad
H'=(H+aI)/(2a)=\sum_jw_j\Pi_j,\quad
w_j=|c_j|/a,\quad \Pi_j=(I+\operatorname{sgn}(c_j)P_j)/2.
$$

For $a>0$, the Pauli norm bound gives $0\le H'\le I$. Zero coefficients are
omitted exactly. If every coefficient is zero, a separate uniform Bell-pair
preparation handles the trivial Gibbs state without a division by a.
Use $\beta'=2a\beta$. Filtering by $e^{-\beta'H'/2}$ introduces the scalar
$e^{-a\beta/2}$ relative to $e^{-\beta H/2}$; the scalar cancels from the
normalized Gibbs state but changes acceptance and must remain accounted.

The source starts with n Bell system/reference pairs and zero access
registers. All-zero access heralds select an approximate Gibbs purification.
Complete attempts measure every herald, discard/reset every reference and
measure all system Z bits, including on failures. A failed sample restarts
the entire known input. The task is the retained pre-readout state and the
stated joint Z-mean workload, not a measurement protocol for arbitrary
noncommuting observable groups.

## Actual square-root oracle

Chowdhury and Somma enlarge the Hamiltonian so a selected squared block is
the positive input Hamiltonian, then apply Gaussian Fourier LCU
{cite:p}`sim_gibbs_chowdhury_somma_2017`. Reserve selector zero as the center
and leaf j+1 for term j. Our original construction is

$$
\mathcal H=\sum_j\sqrt{w_j}\Pi_j\otimes
\bigl(|j+1\rangle\langle0|+|0\rangle\langle j+1|\bigr).
$$

Because $\Pi_j^2=\Pi_j$, the selector-zero block of $\mathcal H^2$ is H'.
The star is bipartite, so $\|\mathcal H\|=\sqrt{\|H'\|}\le1$ even when the
projectors do not commute. No square-root matrix or spectral eigenvector is
inserted into a circuit.

Each star exponential is an explicit gate sequence. X and Y Pauli supports
are rotated into the Z basis; CX gates compute their parity on a data pivot.
The sign selects parity zero or one. Selector CX permutations map the pair
(0,j+1) to two states differing on one selector bit. A multi-controlled RX
acts only on that pair and the selected parity. The permutations, parity
and basis changes are all uncomputed. Positive and negative identity Pauli
terms have their explicit full or zero projectors.

```{figure} ../../assets/generated/simulation/coherent-gibbs-general-final-20261118/pauli-star-source.svg
:name: general-gibbs-pauli-star
:alt: Original two-system X/Y basis rotations, parity computation, selector-pair controlled RX and complete uncomputation for one square-root star term.

Actual original source for the first XY projector of the checked two-spin
example, at signed time 0.25. Separate full small-operator tests check this
gate construction's phases and inactive selector states; drawing this
fixture supplies no additional numerical run. It does not substitute an
opaque gate for the full exported Gaussian circuit.
```

## Gaussian time and normalization

The spectral Gaussian identity gives

$$
e^{-\beta'\mathcal H^2/2}
=\frac1{\sqrt{2\pi}}\int e^{-y^2/2}
e^{-i\sqrt{\beta'}y\mathcal H}\,dy.
$$
Its selector-zero block is $e^{-\beta'H'/2}$. A symmetric finite mesh uses
$y_j=jh$, $-J\le j\le J$, and raw weights
$\gamma_j=h e^{-y_j^2/2}/\sqrt{2\pi}$. The coefficient loader is an explicit
positive RY/CX tree padded with zero-weight labels. Its mass
$\Gamma=\sum_j\gamma_j$ is recorded: PREPARE normalization makes the selected
block the finite Fourier sum divided by Gamma.

Time is not an opaque oracle or an enumerated matrix. Each term rotation
angle is linear in the binary clock value: a constant offset -Jh plus
clock-controlled contributions $2^kh$. Their common star generator makes
the contributions commute within a term, so the construction implements the
actual label-dependent angle. Every padded label has a specified unitary
completion as well.

The source uses r symmetric Strang segments. A palindromic sequence of
half/full term exponentials makes negative time the exact inverse of positive
time in the ideal gate model. Signed Gaussian terms, every control and the
full PREPARE inverse are present and counted.

## Uniform ideal bounds and accepted-state accuracy

These original bounds need only the recorded Hamiltonian norm promise, not
a tiny-instance eigenvalue estimate. Set $q=\sqrt{\beta'}$ and
$D=2\pi/h-q>0$. Poisson summation and a geometric majorant give the infinite
mesh alias bound

$$
A\le\frac{2e^{-D^2/2}}{1-e^{-3D^2/2}},\qquad
T\le\operatorname{erfc}(Jh/\sqrt2)
$$
for the omitted mesh tails. With $\varepsilon=A+T<1$, normalization adds a
second error term, yielding $2\varepsilon/(1-\varepsilon)$ for the normalized
quadrature. Gamma is never silently replaced by one.

Let $S=\sum_j\sqrt{w_j}$ and $C=(S^3+1)/6$. The symmetric product agrees
with exact evolution through second order at zero. Its third derivative has
norm at most $S^3$, while exact evolution's third derivative has norm at most
one. Taylor remainder and unitary telescoping therefore bound r segments by
$C|t|^3/r^2$. A single active term is exact and needs no product-formula error.
Using **normalized** Gaussian weights gives

$$
\delta_F\le
\frac{2(A+T)}{1-A-T}
+\frac{C(\beta')^{3/2}}{r^2}
\sum_j(\gamma_j/\Gamma)|y_j|^3.
$$
The construction chooses mesh and r from the requested preparation allowance,
then checks every domain and source guard. It refuses parameters that need
more than the bounded segment/label/work limits.

For the Bell input, the ideal target amplitude norm is at least
$a_0=e^{-\beta'/2}$. If $\delta_F<a_0$, success is at least
$(a_0-\delta_F)^2$ and the normalized system-state **unhalved** trace-norm
error is at most $4\delta_F/(a_0-\delta_F)$. This also bounds every norm-one
Pauli mean's bias. Projection and reference discard are contractive; no
trace clipping or ad hoc matrix correction is used.

These are exact-arithmetic ideal-access statements. The source records
binary64 bound evaluations and compares actual small circuits with independent
finite-product and exact-Gaussian references. It does not certify coefficient,
angle/loading, SDK, synthesis or hardware error at arbitrary source size.

## Full attempts and unknown-normalization amplification

The unamplified route uses the success floor above. Fixed known-input
amplification circuits also include every inverse and full-register
reflection; they preserve the accepted direction with the **same** A and its
exact inverse, but can overrotate. The checked one-spin r=1 example has lower
success than r=0, so amplification is not described as a cost improvement.
Independently synthesized accesses, inverses or reflections require their
own phase-aware whole-sequence error accumulation; the base-filter bound
does not automatically cover those realizations.

A bounded randomized schedule does not require knowing the partition
function. Let $K=\lceil1/\sqrt{p_{\rm floor}}\rceil$. With probability one
half use r=0; otherwise choose r uniformly from $0,\ldots,K-1$. For
$p\le3/4$, the odd-angle average has success at least 1/4 because
$K\sin(2\theta)\ge1$, $\theta=\arcsin\sqrt p$. For $p>3/4$, the half
unamplified branch alone succeeds with probability above 3/8. Thus the
combined ideal success is at least 1/8. This proof requires independent fair
classical choices and exact repeated A/inverse/reflections. The seeded
32-choice software audit is not an executed physical randomness or shot
population certificate.

All joint Z means use accepted independent samples. The workload reserves
the preparation bias, uses Hoeffding with a simultaneous union bound, caps
whole-attempt retries and charges the largest full chosen-r circuit. Every
failed attempt pays initialization, all access/inverse/reflection gates,
heralding, reference reset and system readout. Retry exhaustion is explicit
failure. No unknown intermediate state is restored or copied.

## Checks, source scale and excluded costs

The [results](../../assets/generated/simulation/coherent-gibbs-general-final-20261118/results.json)
retain five checked one/two-spin cases, including complex Y and noncommuting
Paulis, plus three/four-spin source-only cases. Historical checks reshape
entangled-output coefficients and compare them with an independent selected-
filter reference. These are prepared-column diagnostics, not arbitrary-input
compiled-operator or coherently controlled-use certification. Separate focused
tests check full small star operators, selector leaf
three, sign/parity, symmetric signed-time operators, Gaussian/normalization
bounds, type/overflow/work refusals and complete trial accounting.

Source materialization is the intersection of at most four systems, eight
Pauli terms, 18 total wires, six Gaussian-label bits, 128 Strang segments and
500,000 primitives. Amplified reflections stop at 12 wires; references require
at most two systems and 13 total simulation wires. Complete proposed attempts
are capped at $10^9$. Per-QASM eight-MiB and aggregate 64-MiB checks happen
after construction/writes, rather than certifying continuous output or peak
memory. Fixed-job external/internal deadlines are recorded separately.

Workspace is $2n+\lceil\log_2(L+1)\rceil+\ell$. Gaussian loading uses
$O(2^\ell)$ explicit source rotations. Signed binary-time Strang access uses
$O(rL(\ell+1))$ controlled star calls, each with actual Pauli parity,
selector controls and uncomputation. Counts grow with every parameter held
explicitly; the original paper's optimized polylogarithmic precision cost is
not inherited from this product-formula access implementation.

**Actual Clifford+T words, source-rounding enclosures and hardware confidence remain absent. Physical/reset/readout, routing, idle/controller and factory costs were unpriced in the original packet; the separate study below evaluates conditional candidates and preserves inadmissible and unavailable cases.** Classical loading, compilation, choice/selection and
averaging time are separate costs. The reset/measurement instrument is outside
the [static estimator's contract](../../appendices/fault-tolerance.md), and
the frozen surface-code baseline is unchanged. A complete physical comparison
needs matched task/error/success and physical assumptions, not borrowed
resource numbers or an advantage claim.

```{include} ../../fragments/resources/20261125/coherent-gibbs-general-surface.md
```

```{include} ../../fragments/resources/20261125/coherent-gibbs-general-original-fidelity.md
```

## Sources and companion
[Original module](../../assets/generated/simulation/coherent-gibbs-general-final-20261118/coherent_gibbs_general.py),
[generator](../../assets/generated/simulation/coherent-gibbs-general-final-20261118/generate_coherent_gibbs_general.py),
[immutable helper snapshot](../../assets/generated/simulation/coherent-gibbs-general-final-20261118/coherent_gibbs.py),
[manifest](../../assets/generated/simulation/coherent-gibbs-general-final-20261118/manifest.json),
[lock](../../assets/generated/simulation/coherent-gibbs-general-final-20261118/requirements-lock.txt)
and [MIT license](../../assets/generated/simulation/coherent-gibbs-general-final-20261118/LICENSE.txt)
define the bounded replay source closure. Each new execution requires its own
fresh output and limits; no historical result is overwritten.

The [saved-only companion](../../notebooks/simulation_coherent_gibbs_general_saved.ipynb)
authenticates and displays the retained packet using the stdlib saved
verifier. Its four reader/display cells executed with the committed verifier;
it performs no circuit, matrix-reference or synthesis replay and renews no
scientific or physical acceptance.
The [historical scientific notebook](../../notebooks/history/simulation_coherent_gibbs_general.ipynb)
retains its original code and outputs, including the old fixed noncommuting
demo; replay requires the historical source package. Exact
Qiskit 2.6.2 and SciPy 1.18.1 source/licenses are cited
{cite:p}`sim_qiskit_262,sim_scipy_1181`; Python 3.12.14 and the other locked
package versions are recorded per run. All circuits and the source drawing
are original, without copied paper figures or adopted benchmark code.

### Historical execution source and corrected lowering policy

The retained bundle and executed notebook report producer HEAD
`5e17395892d74930ec85a13842204b7c3ddfa6a6` and its historical source snapshots,
including the general module from `c4c32643`. They remain byte-identical.
The later source correction `6c409c2` makes arbitrary-input lowering explicit;
its tiny phase-sensitive checks do not renew the older larger exports or
their Gibbs, synthesis or controlled-oracle claims. The notebook's existing
source-byte guards require the retained historical source package for its
actual demo; a current corrected-source mismatch is a HOLD, not permission
to regenerate or relabel the old records.

The separate [phase-companion manifest](../../assets/generated/simulation/coherent-gibbs-retained-phase-companion-20261118/manifest.json)
and [recorded scope](../../assets/generated/simulation/coherent-gibbs-retained-phase-companion-20261118/results.json)
bind seven eligible general coherent QASM representations to their explicitly
recorded top-scope phases, after exact stock-export byte joins. They do not
recover original IEEE circuit parameters, prove original source-circuit
equality, or create renewed operator/control, synthesis or physical
certificates. All seven general trial files remain HOLD because no
trial-specific phase was recorded; a coherent-body phase is never borrowed.

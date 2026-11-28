---
title: "Quantum ADMM for semidefinite programming"
description: "A complete adaptive circuit controller with cubic inverse, quartic filters, full signed tomography, classical recovery and explicit resource accounting."
downloads:
  - file: ../../notebooks/optimization_qadmm.ipynb
    title: "Executed complete ADMM notebook"
  - file: ../../assets/generated/optimization/qadmm-full-20261123/qadmm-full-source.zip
    title: "Complete ADMM source and evidence"
  - file: ../../assets/generated/optimization/qadmm-full-20261123/qadmm-full-companion.zip
    title: "Self-contained ADMM notebook companion"
---

Quantum alternating direction method of multipliers (QADMM) combines a
classical optimization loop with quantum linear algebra. Its output here is
classical: every multiplier and matrix entry is measured, reconstructed and
loaded again. This chapter implements the entire finite loop for a
nonorthogonal semidefinite program.

:::{note} Complete finite run, November 23, 2026
The final controller completed all eight iterations and all 104 instruments.
Independent replay verified every retained gate record and adaptive output.
The raw dual criterion passed: excess 0.198425 and residual 0.0769304 against
limits 0.5. Exact feasibility recovery gives gap 0.506898, slightly above 0.5;
that separate certificate does not change the raw criterion. Both earlier
900-second failures remain downloadable. Quantum hardware, rotation synthesis
and a mechanized proof have not been executed.
:::

## Problem and classical certificate

Define $\mathcal A(X)_i=\operatorname{Tr}(A_iX)$ and
$\mathcal A^*(y)=\sum_i y_iA_i$. The primal minimizes
$\operatorname{Tr}(CX)$ subject to $\mathcal A(X)=b$ and $X\succeq0$.
The conventional dual maximizes $b^Ty$ with $\mathcal A^*(y)+S=C$ and
$S\succeq0$. The manuscript minimizes the equivalent dual objective
$f(y)=-b^Ty$ {cite:p}`recent_qadmm_v4_2026`.

The actual input is

$$
A_1=\begin{pmatrix}1&0\\0&0\end{pmatrix},\quad
A_2=\begin{pmatrix}3/5&0\\0&4/5\end{pmatrix},\quad
b=(1,7/5),\quad C=\frac14\begin{pmatrix}-1&1\\1&-1\end{pmatrix}.
$$

Its Gram matrix $G=\mathcal A\mathcal A^*$ has diagonal entries one and
both offdiagonals $3/5$. Its eigenvalues $2/5,8/5$ give condition
$\kappa_G=4$: this is a genuine nonorthogonal constraint system.
The equalities force $X_{00}=X_{11}=1$; PSD requires $|X_{01}|\le1$.
The objective $(X_{01}-1)/2$ therefore has optimum $-1$ at

$$
X^*=\begin{pmatrix}1&-1\\-1&1\end{pmatrix},\quad
y^*=(-1/8,-5/8),\quad S^*=\frac14\begin{pmatrix}1&1\\1&1\end{pmatrix}.
$$

These rational witnesses satisfy primal and dual equality, PSD, complementary
trace zero and equal conventional objectives $-1$, hence $f(y^*)=1$.
Their radii are $\|X^*\|_F=2$, $\|S^*\|_F=1/2$, $\|y^*\|_1=3/4$.
They are checked independently and never supplied to the quantum controller.

The declared experiment uses $K=8$, $\gamma=1$, degree four,
$N=1{,}048{,}576$ independent modeled copies per instrument, seed 17,
$\delta=0.05$, all three clipping radii equal to three, and signed numerical
premise $\eta=10^{-10}$. It starts $X_0=I,S_0=0,y_0=0$. Averages exclude
this initializer. The finite polynomial and nonzero initializer do not
inherit the paper's small-error, zero-initialization corollary.

## Complete adaptive update

Each iteration forms

$$
u=\gamma(\mathcal A(X)-b)+\mathcal A(S-C),\qquad
\widetilde y\approx-G^{-1}u,\qquad
V=C-\mathcal A^*(\widetilde y)-\gamma X.
$$

The inverse output has a measured norm and both signed entries. Stored
$y^+=\Pi_{\|y\|_1\le R_y}(\widetilde y)$ is clipped, but $V$ uses the
**raw preclip** reconstruction. This follows defining Equation 3.4d in
arXiv version 4. Its printed weighted-LCU Equation 3.8 has an opposite
constraint sign; the implementation deliberately follows the defining
update {cite:p}`recent_qadmm_v4_2026`.
The first ideal solve gives $u=(1/4,7/20)$,
$-G^{-1}u=(-1/16,-5/16)$ and
$V=\begin{pmatrix}-1&1/4\\1/4&-1\end{pmatrix}$. The actual matrix
circuits use their measured multiplier values, including noise.

With $g_+(t)=\max(0,t)$, exact ADMM updates are $S^+=g_+(V)$ and
$X^+=(g_+(V)-V)/\gamma$. Both maps here use independent complete coherent
quartic circuits. Measured $S$ is never used with a classical eigensolver to
manufacture $X$. After norm and all-entry readout, the controller symmetrizes,
adds ex ante PSD padding, radially clips and reloads both matrices.

| Group | Complete instruments | Classical continuation |
|---|---|---|
| $y$ | Inverse norm and both signed entries | Preserve raw entries; project stored $y$ to its $\ell_1$ ball |
| $S$ | Positive-filter norm and all four row-major entries | Symmetrize, pad, radially clip, reload |
| $X$ | Independent complementary-filter norm and all four entries | Apply $1/\gamma$, symmetrize, pad, radially clip, reload |
| Output | Every committed iteration | Return last iterate and means over $k=1,\ldots,K$ |

There are thirteen instruments per nonzero-RHS iteration and 104 reserved
slots for $K=8$. An exactly zero RHS skips only its inverse group without
reducing the confidence reservation.

## Explicit inverse and full coherent filters

The Frobenius loader reads the full matrix table. Row and row-norm rotations,
signed branches and preparation inverses are explicit gates. The cubic QSP
inverse implements, with $a=3\sqrt3/4$,

$$
p(t)=a(t-t^3),\quad p(G/\alpha_G)=\beta_GG^{-1},\quad
\alpha_G=\|G\|_F,\quad \beta_G=\frac{a\det(G)^2}{\alpha_G^3}.
$$

Cayley-Hamilton gives $\alpha_G^2G-G^3=\det(G)^2G^{-1}$ for SPD two-by-two
$G$, proving this identity. Reconstruction retains scale $1/\beta_G$ and
the RHS norm; a constant-query cubic does not have unit inverse scale.

The weighted Frobenius LCU loads $C,A_1,A_2,X$ with weights
$(1,-\widetilde y_1,-\widetilde y_2,-\gamma)$. PREPARE, signed SELECT and
inverse PREPARE give a Hermitian block encoding $U$ of $V/\alpha_V$.
For zero block-ancilla projector $P$ and $W=(2P-I)U$, complete walk powers
satisfy $PW^jP=T_j(V/\alpha_V)$. A coefficient clock coherently selects all
required complete powers and signs for

$$
q_4(t)=\frac{3+8t+6t^2-t^4}{16}
=\frac{45}{128}T_0(t)+\frac12T_1(t)+\frac5{32}T_2(t)-\frac1{128}T_4(t).
$$

The LCU normalization is $\nu=65/64$, and reconstruction scale is
$\beta_S=\alpha_V\nu$. The independent complementary circuit changes the
$T_1$ coefficient to $-1/2$ and uses $\beta_X=\alpha_V\nu/\gamma$.
Complete degree-four walks, inverse preparations, negative coefficients and
clean-work computation/uncomputation remain in both circuits. No dense
spectral gate or termwise readout replaces the filter.

The uniform scalar approximation error is $3/16$ on $[-1,1]$, giving a
Frobenius bias bound $\sqrt n\,\alpha_V(3/16)$, divided by $\gamma$ for
$X$. Larger $N$ does not remove this bias. At a zero matrix the finite
polynomial retains $q_4(0)I$, rather than an exact-zero positive part.
The literal alphabet includes H, X, P, RY, RZ, CX, S, Sdg, T and Tdg,
plus resets/readouts.
$P(\theta)=\operatorname{diag}(1,e^{i\theta})$ includes its scalar phase.
Controlled bodies are expanded before lowering; arbitrary rotations remain
ideal unsynthesized leaves.

```{figure} ../../assets/generated/optimization/qadmm-full-20261123/circuits/k00-y-norm.svg
:alt: Actual condition-four cubic inverse norm instrument, showing a literal coherent prefix on four labeled wires.

Twenty-four coherent events after the four initial resets in the actual first
cubic-inverse norm instrument. The full instrument's signed input loader and controlled QSP
leaves belong to the condition-four Gram matrix. This is an excerpt, not the
whole source. The [complete QASM transcript](../../assets/generated/optimization/qadmm-full-20261123/circuits/k00-y-norm.qasm)
and [full literal JSON](../../assets/generated/optimization/qadmm-full-20261123/circuits/k00-y-norm.json.gz)
retain every angle, global phase, reset and readout.
```

```{figure} ../../assets/generated/optimization/qadmm-full-20261123/circuits/k00-s-entry-0-1.svg
:alt: Actual twelve-wire quartic slack-entry circuit prefix with interference flag, Bell reference and clean work.

Twenty-four coherent events after twelve initial resets from the first full
quartic slack entry $(0,1)$. Wires $q[0],\ldots,q[5]$ are block/clock
ancillas, $q[6]$ is data, $q[7]$ its Bell reference, $q[8]$ the interference
flag and $q[9],q[10],q[11]$ clean work. The X pair around the reference CX
implements the flag-zero reference branch; the full filter occupies its
flag-one branch. Remaining filter walks are in the
[complete transcript](../../assets/generated/optimization/qadmm-full-20261123/circuits/k00-s-entry-0-1.qasm).
The independently measured complementary $X$ entry has its own
[excerpt](../../assets/generated/optimization/qadmm-full-20261123/circuits/k00-x-entry-1-0.svg)
and [complete transcript](../../assets/generated/optimization/qadmm-full-20261123/circuits/k00-x-entry-1-0.qasm).
```

## Norms, signed tomography and assumptions

For real matrix signal $F$ with top block $F/\beta$, a maximally entangled
data/reference pair gives

$$
p_0=\frac{\|F\|_F^2}{n\beta^2},\qquad
\mu_{ij}=\frac{F_{ij}}{\beta\sqrt n}.
$$

Norm reconstruction uses $\beta\sqrt{np_0}$. Controlled interference with
basis reference $|i,j\rangle$ measures signed expectation $\mu_{ij}$;
entries restore factor $\beta\sqrt n$. Probability alone loses the sign.
The inverse vector has separate signed loading, herald and entry readout.
Failed herald outcomes still cost complete copies.

For reserved $J=K(m+2n^2+3)$, simultaneous signed sampling allowance is

$$
\sigma=\sqrt{\frac{2\log(2J/\delta)}{N}},\qquad
E_F=n\sqrt n\,\beta(\sigma+\eta).
$$

The source reports probability intervals with allowance $\sigma/2+\eta$;
signed expectation is twice probability minus one, so this is conservative
for the separate signed numerical premise used in $E_F$. If the ideal
polynomial signal is PSD and the
conditional Frobenius readout error is at most $E_F$, adding $E_FI$ makes
the reconstruction PSD. Padding contributes its own $\sqrt nE_F$ error;
radial clipping is not a PSD projection. Sampling, numerical premise,
input arithmetic and polynomial error are separate assumptions.

A sufficient local matrix-update allowance after padding is
$e_{\rm poly}+(1+\sqrt n)E_F+e_{\rm input}+e_{\rm synth}$, where
$e_{\rm poly}=\sqrt n\alpha_V(3/16)$, divided by $\gamma$ for $X$.
This compares radius-projected updates; if the exact update lies inside its
radius, radial projection is nonexpansive. Put
$e_{\rm num}=(1+\sqrt n)n\sqrt n\beta\eta$.
For a declared local budget $\epsilon_{\rm step}$, a sufficient choice is

$$
N\ge2\log(2J/\delta)
\left[\frac{(1+\sqrt n)n\sqrt n\beta}
{\epsilon_{\rm step}-e_{\rm poly}-e_{\rm num}-e_{\rm input}-e_{\rm synth}}\right]^2.
$$

The denominator must be positive. No finite shot count can meet this bound
below its polynomial, numerical, input and synthesis floors. It requires
the stated Born/error premises and does not assign a uniform outer-loop
convergence guarantee to the empirical $0.5$ raw endpoint target.

The CPU adapter evolves each complete literal circuit once for its Born
probability, then draws Binomial$(N,p)$. This models $N$ independent
Bernoulli copies at that retained probability. Quantum accounting charges
**every preparation, gate, reset and readout $N$ times**, including failed
heralds. CPU modeling is not a device measurement or one preparation serving
all shots.

## Execution, independent verification and recovery

Raw diagnostics separate paper-dual excess $f(\bar y)-1$, absolute objective
discrepancy, dual Frobenius residual, primal residual and both matrix minimum
eigenvalues. The declared raw target is excess at most $0.5$, dual residual
at most $0.5$ and PSD of averaged matrices. Full-case success also requires
all eight updates. An infeasible negative excess is not optimality.

| Preserved attempt | Updates | Sampled instruments | Retained complete events | Modeled copies | Controller wall | Full case |
|---|---:|---:|---:|---:|---:|---|
| Original unchanged TensorV4 | 3 / 8 | 51 | 1,904,838 | 53,477,376 | 912.139 s | Failed cap |
| Preparation/template reuse | 4 / 8 | 59 | 2,159,903 | 61,865,984 | 902.978 s | Failed cap |
| Expected-control memo, final cap 1,800 s | 8 / 8 | 104 | 3,938,128 | 109,051,904 | 773.693 s | Complete; raw criterion passed |

Outer wrappers returned successfully because they packaged interrupted
results. Their return codes do not make full-case flags true. Original
wrapper measurements were 924.673 s elapsed, 919.627 CPU seconds and
373,997,568 bytes peak RSS. The template-reuse wrapper measured 913.853 s,
910.939 CPU seconds and 454,459,392 bytes peak RSS. These are observed process
peaks, not hard continuous-memory certificates.

The final wrapper completed in 791.428 s elapsed and 789.482 CPU seconds,
with peak RSS 630,931,456 bytes. Memo validation reduced a complete
48,225-gate entry construction/lowering from 32.805 to 15.083 CPU seconds
(2.175 times faster), retaining exact gate order and global phase. No quantum
gate or trial was removed. The first three completed numeric rows and all
39 corresponding profile semantics equal the original uncached run exactly
in binary64 serialization.

The measured means are

$$
\bar y=(-0.150879967621,-0.748246762050),\quad
\bar S=\begin{pmatrix}0.346494209032&0.195655756245\\
0.195655756245&0.349357496553\end{pmatrix},\quad
\bar X=\begin{pmatrix}1.053796733853&-0.383054344630\\
-0.383054344630&1.050250184357\end{pmatrix}.
$$

The unrounded $f(\bar y)$ is 1.198425434491; dual residual is
0.076930395285, primal objective $-0.717538901868$, primal residual
0.090261709931, and minimum eigenvalues are 0.152264858837 for $S$ and
0.668965009983 for $X$. Both signed excess and absolute objective discrepancy
are 0.198425434491. These empirical diagnostics are separate from exact SDP
feasibility. All eight rows, raw means and last iterates are downloadable.

The independent verifier authenticates manifest/archive, inputs and every
retained literal program. It never executes packet source or imports Qiskit
or the controller. A separate bit-index gate engine checks all inverse and
quartic Born laws at captured adaptive inputs, signs/scales, seeded binomial
order, every reconstructed entry, norm, padding, clip, reloaded input,
average and event count. Current-code replay checked all original 51
instruments and three histories in 18.67 s, with peak RSS 320,602,112 bytes
and largest mathematical/Born discrepancy $2.929\times10^{-13}$.
This is valid prefix evidence. The current full replay verified all 104
programs and eight histories in 36.62 s external elapsed time, with peak RSS
611,303,424 bytes. All retained probability confidence intervals covered
their independent mathematical laws; maximum discrepancy was again
$2.929\times10^{-13}$. The complete record passed source/entry/exit checks.

Recovery preserves raw output and flags. Twelve-place rounding uses nearest,
ties to even and exact decimal strings. Let $z$ be the rounded mean
 offdiagonal of $\bar X$, clipped to $[-1,1]$; return
$X_F=\begin{pmatrix}1&z\\z&1\end{pmatrix}$. Exact rational equality and
 determinant $1-z^2$ checks certify primal feasibility. Its gap to the optimum
is $(1+z)/2$; the measured offdiagonal is retained.
For rounded $y_R$, form $S_R=C-\mathcal A^*(y_R)$ and $d=(1/4,5/4)$.
Since $\mathcal A^*(d)=I$ and $b^Td=2$, a rational PSD upper shift
$\zeta$ gives $y_F=y_R-\zeta d$, $S_F=S_R+\zeta I$. Forty rational
bisections retain a PSD upper endpoint; exact diagonal/determinant tests
certify dual feasibility. Objective cost is exactly $2\zeta$. The feasible
gap $\operatorname{Tr}(CX_F)-b^Ty_F$ and distance from the raw mean remain
separate from raw target acceptance. This is classical postprocessing,
never a substitute for either quantum update.

For the final mean, $z=-0.383054344630$ and the rounded dual is already
feasible, so $\zeta=0$. The recovered primal objective is
$-0.691527172315$, or 0.308472827685 above the exact optimum $-1$.
The recovered conventional dual objective is $-1.198425434491$, or
0.198425434491 below that optimum. Their exactly certified gap is
$15840570693/31250000000=0.506898262176$; it exceeds 0.5. No recovered
gap-at-most-0.5 result is claimed.

| Separate classical calculation, eight steps | Paper-dual excess | Dual residual | Primal objective | Primal residual |
|---|---:|---:|---:|---:|
| Dense exact-ADMM | $-0.25$ | 0.176776695297 | $-0.9453125$ | 0.067205666149 |
| Dense quartic-ADMM without readout/padding | 0.063735600312 | 0.084402742766 | $-0.725206042038$ | 0.073799880485 |
| Measured full quartic controller | 0.198425434491 | 0.076930395285 | $-0.717538901868$ | 0.090261709931 |

The classical SDP reference is the rational primal-dual certificate with
equal value $-1$. The two finite classical trajectories are comparison
calculations, with their residuals retained; the quartic comparator omits
measurement and padding, so it is not an identical noisy algorithm. No
computational advantage is inferred from these small CPU experiments.

## Scaling and conditional end-to-end cost

The generation API separates a finite power-of-two matrix family with two
constraints from the twelve-wire local simulator. A supplied sampler can
consume each full instrument as it is constructed. All norm/entry loops,
adaptive updates and classical reloads remain present under independent
wire/event/time caps. This dense explicit compiler does not assume unit-cost
QRAM or optimal tomography.

| Boundary | Public implementation |
|---|---|
| Local complete sampled controller | $n=m=2$, quartic filters, at most 16 iterations and 12 wires |
| Modeled copies | Positive integer $N\le2^{24}$; the declared run uses $2^{20}$ |
| Local retained records | At most 100,000 complete events per instrument and 4,000,000 total |
| Construction and supplied-sampler family | $n=2,4,8$, $m=2$, up to six LCU terms; independent limits up to 24 wires and 2,000,000 events per instrument |
| Operational cap | At most 1,800 seconds for the local controller; generation-only CLI has its separate finite cap |

A shot requirement above the admission limit is refused even when the
conditional accuracy formula has a positive denominator. No arbitrary
dimension, constraint count or general-degree QSVT oracle is hidden in this
finite interface.

With $\rho=(1-t^2)/(1+t^2)$ and $h=2t/(1+t^2)$, diagonal constraints
$A_1=\operatorname{diag}(1,0)$, $A_2=\operatorname{diag}(\rho,h)$ give
$\kappa_G=1/t^2$. Repeated normalized blocks keep this Gram while widening
data registers; input norms and solution radii require rechecking.
At $n=2$, $t=1/2,1/4,1/6$ gives conditions 4,16,36 inside dual radius
three; condition 64 needs a larger declared dual radius.

Actual repeated-block $n=4$ construction emitted a complete positive norm
with 14 wires, 138,241 events, depth 98,409; and complementary entry $(3,2)$
with 15 wires, 200,582 events, depth 152,504. A separately bounded SDK norm
calculation gave $p=0.005230399129364547$ versus direct quartic
$0.005230399129373876$, discrepancy $9.33\times10^{-15}$. The wrapper
measured 348.420 s and 639,959,040 bytes peak RSS. This is complete-instrument
construction and norm-law evidence, without an $n=4$ sampled trajectory.

As $\rho\to1$, inverse scale $1/\beta_G=\Theta(\kappa_G^2)$. Fixed vector
readout accuracy can therefore require
$N_y=\Theta(\kappa_G^4\log(J/\delta)/\epsilon_y^2)$ copies, including
RHS norm factors. Constant cubic query count does not remove this penalty.
For matrix Frobenius accuracy $\epsilon_F$, direct signed estimation gives

$$
N_{\rm mat}=O\!\left(\frac{n^3\beta^2\log(J/\delta)}{\epsilon_F^2}\right),
\qquad
\text{all-entry copies}=O\!\left(\frac{K\alpha_V^2n^5\log(J/\delta)}{\epsilon_F^2}\right).
$$

This counts copies before multiplying by complete circuit cost. Repeated
families can have $\alpha_V=\Theta(\sqrt n)$ and an $n^6$ copy factor.
A valid bound includes preclip discrepancy:
$\alpha_V\le1+R_y+\|\widetilde y-y^+\|_1+\gamma R_X$.

The finite generator admits $n=2,4,8$, with $m=2$ and at most six LCU
terms. Its explicit Gray-parity loader uses $O(n^2)$ leaves for an
$n$-entry vector and conservatively $O(n^4)$ for row selection across a
matrix. Selecting $r$ components gives a fixed-quartic full-instrument bound
$L_{\max}=O(r^2n^4)$, with $O(\log n+\log r)$ wires inside the admitted
family. Combined with a per-iteration, pre-padding tomography allowance
$\epsilon_T$, matrix gate work is
$O(Kr^2n^9\beta_{\max}^2\log(J/\delta)/\epsilon_T^2)$;
if $\beta_{\max}=\Theta(\sqrt n)$, the power becomes $n^{10}$.
This conditional source extrapolation adds the inverse's separate RHS and
conditioning costs. A total optimization guarantee would also have to assign
$\epsilon_T(K,\epsilon)$ and polynomial/input/numerical/synthesis budgets;
the fixed demonstration does not supply such a uniform convergence theorem.
For repeated $n=8$ blocks, the known primal witness has Frobenius norm four,
so a convergence experiment must enlarge the default radius three.

For instrument $j$ with complete event count $L_j$, occupied-wire depth
$D_j$ and copies $N_j$, serial work is $\sum_jN_jL_j$. At layer duration
$\tau$, ideal time is $\tau\sum_jN_jD_j$. With $P_j$ independent copy
workspaces, time is $\tau\sum_j\lceil N_j/P_j\rceil D_j$, while workspace
scales with $P_jq_j$. Outer iterations remain sequential. The resource report
separates preparation/gates, resets, readouts, rotations and CX occurrences.

The final record gives 4,129,426,505,728 complete N-weighted events and
2,917,736,120,320 serial dependency layers. At the explicitly assumed ideal
layer duration $\tau$, serial time is that layer count times $\tau$, plus
classical feedback. A 32-copy schedule gives 91,179,253,760 layers and at most
384 logical instrument wires plus 192 readout bits. It retains
1,140,750,024,704 continuous rotation occurrences and 822,083,584,000
existing T/Tdg occurrences; none is a synthesized hardware budget.

A conditional fault-tolerant conversion allocates rotation error across
all occurrences, substitutes explicit synthesis cost
$t(\epsilon_{\rm rot})$, routing overhead, logical cycle durations, code
distance, physical qubits per logical qubit and factory throughput, and
checks the error union bound and factory bottleneck. No actual synthesis,
routing, code/factory schedule or hardware runtime was validated here.

Classical storage includes $O(mn^2)$ input words, $O(n^2+m)$ iterates and
output, loaders/angles, gate records and serialization buffers. A streamed
consumer can release records after readout; retaining evidence adds
$\Theta(\sum_jL_j)$ records. Statevector simulation uses $O(2^q)$ complex
amplitudes. Work includes Gram/RHS contractions, loading, projection,
symmetrization, padding, norms, clipping, averaging, rounding and recovery.
Expanded control definitions before clean-work factoring also consume
source memory $S_{\max}$; a streamed compiler needs both $S_{\max}$ and
the largest lowered instrument $L_{\max}$. Source counters cover their
declared portions; process wall/CPU/RSS
measurements complement these conditional bounds.

A physical readout path must aggregate all $N_j$ Bernoulli outcomes. Online
counting adds $O(\sum_jN_j)$ counter updates, or conservatively
$O(\sum_jN_j\log N_j)$ bit work, with $O(\log N_{\max})$ live counter bits
and the declared parallel-copy readout buffers. Storing individual raw shots
adds their own outcome bits. The CPU Binomial batch shortcut does not remove
this N-dependent device readout and classical aggregation cost.

The paper's separate theorem assumes strong duality, known solution bounds,
QRAM, a suitable linear solver, QSVT and advanced tomography. Its work is

$$
\widetilde O\!\left(
\frac{[m\kappa_A^2(1+R_y)^2+n^2(\kappa_A^2(1+R_y)+R_X)](R_X+R_S)^3}{\epsilon^3}\right),
\qquad \kappa_A^2=\operatorname{cond}(G),
$$

with $O((s_A+n^2)(R_X^2+R_S^2)/\epsilon)$ classical work and
$O((R_X^2+R_S^2)/\epsilon)$ iterations {cite:p}`recent_qadmm_v4_2026`.
Its guarantee is a one-sided averaged dual excess and a feasibility bound.
The fixed cubic/quartic direct-entry implementation has its own measured
and conditional costs, without claiming that optimized scaling.

```{include} ../../fragments/resources/qadmm-complete.md
```

## Reproduce and inspect

Downloads retain every angle, gate, global phase, reset and readout. Hashes
join source, run and independent replay. The compiler cache memoizes expected
canonical fingerprints and construction templates. Every actual body is
still validated; hits return independent copies. Tamper tests, exact gate/
phase comparisons and measured timing accompany the run. No quantum event
or modeled copy is removed.

- [Executable companion](../../notebooks/optimization_qadmm.ipynb)
- [Public generator](../../scripts/generate_qadmm_full.py)
- [Full controller API](../../src/openquantum/optimization_qadmm.py)
- [Independent saved-circuit verifier](../../src/openquantum/optimization_qadmm_verify.py)
- [Downloads, receipts and runtime commands](../../assets/generated/optimization/qadmm-full-20261123/README.md)
- [Resource analysis](../../assets/generated/optimization/qadmm-full-20261123/RESOURCE-ANALYSIS.md)
- [Historical compact components](../../assets/generated/optimization/qadmm-public-20261120/GENERATION-SUMMARY.json)

The project implementation is MIT licensed; preserved original full-filter
source has separate provenance records. Execution uses CPython 3.12.14,
NumPy 2.5.4 (BSD-3-Clause) and Qiskit 2.6.2 (Apache-2.0), with notices and
requirements included. The source guide links SQIR/VOQC as an available
formal ecosystem; there is no local mechanized QADMM proof. Numerical replay
and rational recovery certify their stated scopes only.

## References

```{bibliography}
```

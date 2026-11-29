---
title: "Spectral CDF and ground-energy estimation"
description: "Executed bounded Fourier-mode sampling, real batch-majority blurred search, reproducible circuits and explicit resource and verification limits for the Lin–Tong spectral-CDF method."
downloads:
  - file: ../../notebooks/spectral_cdf.ipynb
    title: "Spectral-CDF notebook source"
  - url: https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/spectral-cdf/download.zip
    title: "Verified circuits, data and source"
  - file: ../../assets/generated/spectral-cdf-finite-confidence/finite-cdf-public-v1.zip
    title: "Finite interval confidence packet"
---

:::{note} Executed bounded scope

The source and saved-data suite passes **206 tests**: 103 core checks and 103
saved verification checks. The captured reader replays both full default
datasets, finite filter, literal circuit classes, real search and occurrence
costs. Independent extraction of the exact ZIP passes ordinary-package
imports, the captured CLI and core tests; its complete default regeneration
reproduces every scientific, source, data and SVG byte. Reported host timing
and its corresponding manifest/ZIP envelopes vary between fresh runs.

Outcomes use classical seeded draws from numerically checked ideal circuit
laws. The original shared-data profile is empirical; the complete-tree
profile has unresolved uniform numerical and independence premises. Wider
source counts do not establish wider inference or fixed-accuracy/success
scaling. Seven notebook Python bodies pass an in-process check; true Jupyter
kernels, complete site validation and public deployment remain separate,
unexecuted integration gates for this staged chapter. General interacting
access, arbitrary-rotation synthesis, physical costing and formal
correspondence remain planned.
:::

## Motivation and intuition

Ground-energy estimation asks for a classical number describing a quantum
Hamiltonian. A trial state need not be its exact ground state: it can have
weight on many energies. The spectral cumulative distribution function (CDF)
records how much of that state lies below a chosen energy threshold. Its
first rise identifies the ground energy when a known amount of ground-space
weight is present.

Lin–Tong approximates this step-like function with a finite Fourier filter,
measures selected Fourier components using Hadamard experiments, then locates
the rise through a blurred binary search {cite:p}`spectral_cdf_journal_2022`.
The output is an energy estimate, rather than a prepared ground state. A
single Hadamard ancilla keeps the interference circuit small; preparation,
Hamiltonian simulation, repetitions and classical processing still belong to
the complete computation.

The [phase-estimation overview](../qft-qpe.md#important-variants) relates this
method to QCELS oscillation fitting and QMEGS peak search. Here the target is a
cumulative distribution, so decisions use the **real signed estimator**.
Taking a modulus or fitting peaks would implement a different recovery rule.

[Lin Lin's Berkeley Lab talk on quantum eigenvalue problems](https://www.youtube.com/watch?v=FRXo0Ne7p4Y)
(20 September 2022) provides related early fault-tolerant motivation. The
recording is a background reference, rather than evidence for this code's
performance or correctness.

## Fundamental algorithm and task contract

Let a Hermitian $H$ act on $n$ system qubits, with distinct energy values
$\lambda_k$ and their possibly degenerate projectors $\Pi_k$. For the actually
prepared density operator $\rho$, define

$$p_k=\operatorname{Tr}(\rho\Pi_k),\qquad \sum_k p_k=1.$$

Choose a known positive $\tau$ with $\tau\|H\|<\pi/3$, and assume a justified
ground-space lower bound $p_0\ge\eta>0$. This promise can apply to a mixed
input. It requires neither a spectral gap nor ground weight above one half.
State preparation and the norm/access promises must be supplied by the
application.

Define the right-continuous spectral CDF on the whole real line:

$$C(x)=\sum_{\tau\lambda_k\le x}p_k,\qquad x\in\mathbb R.$$

Its periodic construction uses $H_{\rm per}(x)=1$ on $[0,\pi)$ and zero on
$[-\pi,0)$, extended periodically. The periodic extension is not a globally
monotone CDF. On $[-\pi/2,\pi/2]$, the spectral sum of these periodic steps
agrees with the real-line CDF: the spectrum lies strictly inside
$(-\pi/3,\pi/3)$, so no step argument wraps. The search's queried midpoints
and final $x_\star$ lie in $[-\pi/3,\pi/3]$; since $\delta<\pi/6$, its
blurred certificate points lie inside $(-\pi/2,\pi/2)$. Ground-energy
recovery seeks a point $x_\star$ satisfying

$$C(x_\star+\delta)>\eta/2,\qquad
  C(x_\star-\delta)<\eta,$$

where $\delta=\tau\epsilon_E$ and $0<\delta<\pi/6$. Under the ground-weight
promise, these blurred inequalities imply
$|x_\star/\tau-\lambda_0|\le\epsilon_E$. Returning a midpoint or finding an
arbitrary noisy threshold crossing does not establish them.

The source basis comprises the journal article published **February 2, 2022**
and the exact author v2 submitted **February 3, 2022**, whose document date is
**February 4, 2022** {cite:p}`spectral_cdf_journal_2022,spectral_cdf_author_v2_2022`.
These dates identify different events. The chapter uses the reviewed filter,
sign and search clarifications below, without transferring the source's
finite adaptive-confidence argument.

### Finite signed filter and Fourier convention

For degree $d$ and transition width $\beta$, the source construction is

$$\begin{aligned}
Q_{d,\beta}(x)&=T_d\!\left(1+
                \frac{2(\cos x-\cos\beta)}{1+\cos\beta}\right),\\
\mathcal N_{d,\beta}&=\int_{-\pi}^{\pi}Q_{d,\beta}(x)\,dx,\\
M_{d,\beta}(x)&=Q_{d,\beta}(x)/\mathcal N_{d,\beta},\\
F_{\rm raw}&=M_{d,\beta}*H_{\rm per}.
\end{aligned}$$

The convolution integrates over one period without an extra prefactor. This
is the **unsquared**, degree-$d$ Chebyshev kernel. Its sidelobes can be signed;
$M$ is not a probability density. Squaring it changes the degree and filter.

Use the main convention

$$F_{\rm raw}(x)=\sum_{|j|\le d}c_j^{\rm raw}e^{ijx}.$$

If $Q(x)=\sum q_je^{ijx}$, then $\mathcal N=2\pi q_0$ and

$$c_0^{\rm raw}=\tfrac12,\qquad
 c_j^{\rm raw}=\frac{q_j}{i\pi q_0j}\quad(j\text{ odd}),\qquad
 c_j^{\rm raw}=0\quad(j\ne0\text{ even}).$$

Conjugate symmetry holds. Odd coefficients are imaginary, but their signs and
phases must be computed from the actual finite polynomial. The source's
$1/|j|$ envelope supplies a bound, rather than the actual coefficient law.
Appendix-A Fourier hats require division by $\sqrt{2\pi}$ before use in this
main convention {cite:p}`spectral_cdf_author_v2_2022`.

For a raw error allowance $\epsilon_A$, a conservative sufficient condition
is the actual positive normalization
$\mathcal N\ge4\pi/\epsilon_A$. Under its finite filter assumptions,
$F_{\rm raw}\in[-\epsilon_A/2,1+\epsilon_A]$ and its step-approximation error
outside the transition is at most $\epsilon_A$. The implemented degree-preserving
range clarification is

$$F(x)=\frac{F_{\rm raw}(x)+\epsilon_A/2}{1+3\epsilon_A/2}.$$

It places the ideal filter in $[0,1]$ and permits a final outside-transition
allowance $2\epsilon_A$. Its constant coefficient becomes
$c_0=(1+\epsilon_A)/(2+3\epsilon_A)$; all nonzero coefficients are divided by
$1+3\epsilon_A/2$. Pointwise clipping would change the finite Fourier
construction. Sampling and error accounting must use the final coefficients.

The original code uses the rational kernel parameter $a=(\delta/3)^2$, giving
$Q_d=T_d(a+(1+a)\cos x)$ and
$\beta_{\rm eff}=2\arctan(\delta/3)\le2\delta/3$. This explicitly narrows the
kernel transition within the search blur. A bounded integer Laurent
recurrence selects the first passing degree or refuses it. For $a=A/B_a$,
$h=2B_a$ and $V(\zeta)=2A+(A+B_a)(\zeta+\zeta^{-1})$, the recurrence
is

$$P_0=1,\quad P_1=V,\quad
 P_{k+1}=2VP_k-h^2P_{k-1},\qquad q_j=P_{d,j}/h^d.$$

The finite normalization test is
$P_{d,0}>0$ and $\epsilon_A P_{d,0}\ge2h^d$. The implementation recomputes the
polynomial during validation, preserves signed coefficients and charges
attempted recurrence and validation work. Integer sizes, arithmetic actions,
selected live-integer bits and operand-bit-work proxies have explicit guards;
they do not measure all Python work or peak process memory. An unspecified
asymptotic constant is not a finite normalization certificate.

### Actual coefficient-magnitude sampling and X/Y data

For the declared final main-convention table, form

$$F_1=\sum_j|c_j|,\qquad
  \Pr(J=j)=|c_j|/F_1,\qquad \theta_j=\arg c_j.$$

Zero coefficients have zero probability; the positive constant coefficient
keeps $J=0$ in the law. Sampling uniformly, replacing magnitudes by an
envelope, or omitting zero implements a different estimator.

For **every** independently sampled signed integer $J$, prepare $\rho$ afresh
for an X Hadamard experiment and again for a Y experiment. Both use actual
controlled $e^{-iJ\tau H}$. X uses a final Hadamard; Y uses $S^\dagger$ before
that Hadamard. Map ancilla outcomes zero/one to $+1/-1$, and retain

$$Z=X+iY,\qquad
  \mathbb E[Z\mid J=j]=\operatorname{Tr}(\rho e^{-ij\tau H}).$$

At **$J=0$ the original protocol still runs both fresh trials**. Ideally X is
$+1$, while Y has zero mean and random outcomes. Zero evolution magnitude does
not remove preparation, reset or readout work. QMEGS's zero-shot identity
shortcut is not this source protocol.

The complex estimator is

$$G(x)=F_1Z e^{i(\theta_J+Jx)},\qquad
  \mathbb E G(x)=\widetilde C(x),\qquad
  \operatorname{Var}(G)\le2F_1^2,$$

where $\widetilde C(x)=\sum_k p_kF(x-\tau\lambda_k)$. Decisions use
$\operatorname{Re}G$ and real batch means. Taking $|G|$ changes the estimator
and its bias. For a declared represented coefficient table, the same formula
estimates that table's filtered CDF; its discrepancy from the literal filter
needs a separate allowance.

The implemented numerical realization replaces the pi-bearing odd coefficients
with an explicit rational-pi table, using a certified positive enclosure
$0<\ell\le\pi\le u$ and rational $\widehat\pi\in[\ell,u]$. If
$c_j=-ir_j/\pi$ for odd $j$, use $\widehat c_j=-ir_j/\widehat\pi$, retaining
$c_0$. Its sampler must use its own exact norm
$\widehat F_1=\sum|\widehat c_j|$. With
$S=\sum_{j>0,\,j\text{ odd}}|r_j|$, the coefficient discrepancy
bound is

$$\sum_j|\widehat c_j-c_j|\le
           \frac{2S(u-\ell)}{\ell^2}.$$

When this representation is used, the implemented estimator scale is
$\widehat F_1$ and its phases are those of $\widehat c_j$. Define its actual
mode moment $\widehat W=\sum_j|\widehat c_j||j|$. Sampling,
statistics and resource formulas must use $\widehat F_1$ and $\widehat W$
together, with a separate coefficient-discrepancy allowance. Mixing the
represented sampling law with the literal table's estimator scale or moment
would change the implemented estimator.

The code encloses $\pi$ through the Machin identity
$16\arctan(1/5)-4\arctan(1/239)$ and exact alternating-series remainders,
then uses the rational enclosure midpoint. It admits the table only when its
declared coefficient discrepancy fits the reserved allowance. This is a
different represented law from the literal irrational source law.

The dyadic-cell sampler refines the **same** uniform bit prefix in 64-bit
blocks, to at most 128 bits. Exact integer comparisons locate a half-open
coefficient-mass bin. An ambiguous cell at the cap returns an inconclusive
status without redraw. Three NumPy PCG64 streams spawned from one
`SeedSequence` supply mode bits, X uniforms and Y uniforms separately. The
retained prefix and uniform values permit saved mapping/outcome checks; they
do not prove historical entropy or ideal independence. Conditioning on
sampler completion does not silently turn the returned law into IID data.

Odd phases remain exactly $\pm i$. The real evaluator avoids replacing them
with approximate phase angles:

$$\operatorname{Re}\widehat G(x)=
\begin{cases}
\widehat F_1X,&J=0,\\
\widehat F_1\operatorname{sign}(r_J)
 [Y\cos(Jx)+X\sin(Jx)],&J\ne0.
\end{cases}$$

The Y experiment at zero still belongs to the dataset and quantum costs,
even though it drops out of this real contribution.

### Real batch-majority blurred search

Partition one dataset of $M=N_sN_b$ pairs into $N_b$ disjoint batches. At each
query $x$, evaluate

$$g_r(x)=\frac1{N_s}\sum_{a\in\text{batch }r}\operatorname{Re}G_a(x).$$

Count batch means **strictly greater** than $3\eta/4$. Return decision 0 only
when that count **exceeds** $N_b/2$; otherwise return 1, including a tie.
This is majority voting over CDF estimates, rather than a median of recovered
energies.

Start with $[a,b]=[-\pi/3,\pi/3]$, query $x=(a+b)/2$ and update

$$\begin{cases}
 b\leftarrow x+2\delta/3,&\text{decision }0,\\
 a\leftarrow x-2\delta/3,&\text{decision }1.
\end{cases}$$

Return the midpoint once the interval width is at most $2\delta$. The exact
width recurrence is

$$w_{r+1}=w_r/2+2\delta/3,\qquad
  L=\left\lceil\log_2(\pi/\delta-2)\right\rceil.$$

This stopping count holds even for incorrect votes. Termination is not an
accuracy certificate. The implementation retains query, vote, endpoint,
stopping and failure information. Endpoints have exact affine forms
$u\pi+v\delta$ with rational $u,v$; width checks use rational $\pi$
enclosures, refined if needed. Numerical phasors use binary floating values.
A bound based on $\pi<22/7$ provisions the maximum number of steps; unresolved
width/evaluation checks or an incomplete prescribed batch partition return
an explicit inconclusive status. Horizontal blur remains essential:
certificates concern $C(x+2\delta/3)$ and
$C(x-2\delta/3)$, not an unshifted noisy threshold crossing.

### Source complexity and distinct confidence profiles

The source theorem reports the following oracle-level orders, with failure
target $\vartheta$, exact access and its state/norm assumptions
{cite:p}`spectral_cdf_journal_2022,spectral_cdf_author_v2_2022`:

$$\begin{aligned}
d&=O\!\left(\delta^{-1}\log(\delta^{-1}\eta^{-1})\right),\\
M&=O\!\left(\eta^{-2}\log^2d\,
        [\log\log(\delta^{-1})+\log(\vartheta^{-1})]\right),\\
T_{\max}&\le\tau d,\qquad
T_{\rm total}^{\rm proxy}=\tau M\,\mathbb E|J|,\\
\text{classical search work}&=O(LM).
\end{aligned}$$

Substituting $\delta=\tau\epsilon_E$ gives the reported
$\widetilde O(\epsilon_E^{-1}\eta^{-2})$ expected evolution order and
$\widetilde O(\epsilon_E^{-1})$ longest-time order. These are literature
claims, rather than a finite source-theorem instantiation by our code.
Pointwise concentration at a fixed threshold does not by itself justify a
union bound over only the realized adaptive queries when those queries reuse
the same dataset. The reviewed author v2 supplies no uniform shared-data
repair adopted here. This chapter retains that gap instead of transferring
its finite adaptive-confidence claim.

The code profiles have separate labels and evidence scopes:

| Profile | Implementation and confidence scope |
|---|---|
| `original_batch_majority` | One reusable dataset with the clarified signed coefficients, real votes, tie and blurred updates. User-specified empirical batch counts carry no inherited finite adaptive-confidence theorem. |
| `full_tree_conditional` | One reusable dataset and a separately derived allocation over the predetermined complete midpoint tree, $Q=2^{\widehat L}-1$, where $\widehat L$ uses the conservative $22/7$ step bound. Only visited queries execute; every possible node enters the union bound. Uniform numerical and ideal-independence premises remain unproved. |
| Fresh-step conditional | Planned variant using an independent dataset at every query. Its confidence argument and additional quantum work require separate implementation and validation. |

For the conditional analysis, let $e$ bound all nonstatistical
filter/implementation effects and $m=\eta/4-e>0$. A conservative fixed-query
batch allocation is

$$N_s\ge8F_{1,\rm upper}^2/m^2.$$

Here $F_{1,\rm upper}$ must bound the actual sampled table's norm, including
$\widehat F_1$ when the rational-pi representation is used. A bound for the
literal coefficients alone does not discharge this condition.

When $m\ge\eta/8$, the sufficient choice is
$N_s\ge512F_{1,\rm upper}^2/\eta^2$. Independent batches then yield a
majority failure bound $e^{-N_b/8}$. A full-tree allocation uses
$N_b\ge8\ln(Q/\vartheta_{\rm stat})$. The implemented allocation reserves
$\vartheta_{\rm stat}=15\vartheta/16$ and a sampler-abort allowance
$\vartheta/16$. It chooses
$N_s=\lceil512\widehat F_1^2/\eta^2\rceil$ and the rational conservative
batch count $N_b=8k+1$, with
$2^k\ge Q/\vartheta_{\rm stat}$. This binary-log allocation is deliberately
more conservative than the natural-log sufficient bound.

These conditions are separately derived conservative contracts. The actual
coefficient norm, filter/phasor/access errors, fixed symbolic query tree,
independent shots and sampler aborts require their own bounds. In particular,
the allocation assumes $e\le\eta/8$; writing error reserves and passing finite
matrix tests does not prove that uniform premise. Conditioning
on a capped sampler's completion does not automatically preserve its
unconditional IID law. Required counts are refused if they exceed a cap;
they must not be reduced while retaining a confidence label. No return,
hardware or uniform numerical certificate exists merely because these
formulas are present.

## Small circuit and independent check

The implemented family is

$$H_n=bI+\sum_{j=1}^n(zZ_j+xX_j),\qquad
  \rho=|1\rangle\!\langle1|^{\otimes n}.$$

Every data wire has literal X preparation. The code reuses the project's
frozen QCELS onsite access and phase-preserving exporter; it implements CDF
sampling and recovery separately. For physical center $E_c$, use

$$B=|b-E_c|+n(|z|+|x|),\qquad \tau=1/(2B).$$

Then $\tau\|H_n-E_cI\|\le1/2<\pi/3$. The recovered physical energy is
$E_c+x_\star/\tau$. Model coefficients are the bounded **binary floating
values after input conversion**. The exact requested $B$ and $\tau$ refer to
that declared model, rather than an unretained ideal rational input. Requested
and applied center shifts have their own conversion records.

For every signed integer mode, the requested time is $t=J\tau$. With
$\omega=\sqrt{z^2+x^2}$ and $\theta=\operatorname{atan2}(x,z)$,
chronological $R_y(-\theta)$, controlled $R_z(2\omega t)$ and
$R_y(\theta)$ construct each onsite evolution. A literal
$P(-(b-E_c)t)$ on the control supplies the scalar phase. X or Y ancilla-basis
rotation follows the controlled evolution, then one flag bit is read. Every
experiment resets all $n+1$ wires first. Negative modes reverse the signed
rotation and scalar phase; zero modes still retain the fresh X/Y experiments.
An eigenspectrum or dense matrix gate does not construct this access.

The independent ideal reference groups the degeneracies:

$$\begin{aligned}
E_k&=b+(2k-n)\omega,\\
p_k&=\binom nk g^{n-k}(1-g)^k,\qquad
 g=\tfrac12(1+z/\omega),\\
C_H(t)&=e^{-ibt}
       [\cos(\omega t)+i(z/\omega)\sin(\omega t)]^n.
\end{aligned}$$

The actual centered access has correlation
$e^{iE_ct}C_H(t)$. Matrix exponentials, full complex operators, prepared-state
probabilities and dirty-input reset channels provide independent small
checks. The class validator uses a finite $10^{-10}$ tolerance; it does not
certify a uniform synthesis, numerical or physical error. References may be
computed during preparation/access checks before sampling. The CDF decoder
receives only the dataset, declared coefficient table and search parameters;
reference energies and weights enter the comparison after recovery.

The default source configuration has $n=1$,
$(z,x,b)=(1,1/4,1/8)$, $E_c=0$, $\tau=4/11$, $\delta=1/8$,
$\eta=1/2$, raw $\epsilon_A=1/64$, failure target $1/10$ and seed 17.
Its two profiles prescribe different workloads:

| Profile | Pairs per batch $N_s$ | Batches $N_b$ | Prescribed pairs $M$ |
|---|---:|---:|---:|
| Original empirical | 128 | 9 | 1,152 |
| Full-tree conditional | 8,683 | 73 | 633,859 |

The verified packet completes both unchanged prescribed workloads, including
all 633,859 conditional pairs. These counts do not certify conditional
confidence. The notebook executes the original profile and computes the
conditional allocation; it does not execute the large conditional dataset.
The separate producer executes and retains both complete defaults.

The public API separates construction, allocation and bounded simulation:

```python
from openquantum import spectral_cdf as cdf

model = cdf.CDFModel()
configuration = cdf.CDFConfig()
kernel = cdf.choose_filter_degree(configuration)
coefficients = cdf.represent_coefficients(kernel)
plan = cdf.plan_workload(model, coefficients, configuration)
trial = cdf.build_trial(model, -3, "Y")
result = cdf.simulate_cdf(model, configuration, seed=17)
```

`build_trial` constructs one source class; `simulate_cdf` performs the
small independent class checks, seeded ideal-law sampling, real recovery and
resource counting. A complete original run can return `empirical_result`; a
complete conditional run retains `conditional_premises_pending`. Incomplete
sampler/batch data or unresolved numerical stopping must not be presented as
an energy answer.

The accepted finite kernel has degree **122**, 123 active signed modes and
$\widehat F_1\approx2.0590478501$. Its exact finite normalization gives
$q_0\approx130.0413478811$, exceeding the required 128; the represented
coefficient discrepancy bound is about $2.07\times10^{-24}$. The
[finite kernel](../../assets/generated/spectral-cdf/kernel.json.gz) and
[represented coefficient table](../../assets/generated/spectral-cdf/coefficients.json.gz)
retain the exact rational, signed and normalization evidence.

![Original retained negative-mode Y circuit with literal preparation and scalar evolution](../../assets/generated/spectral-cdf/circuit.svg)

This figure shows a retained **$J=-15$, Y** source class, sampled in the
original dataset. Its requested time is $-60/11$; the applied binary time is
recorded separately. The
[primitive QASM](../../assets/generated/spectral-cdf/demo/circuits/mode--015-Y.qasm),
[literal operations](../../assets/generated/spectral-cdf/demo/circuits/mode--015-Y.json)
and [figure provenance](../../assets/generated/spectral-cdf/circuit-figure.json)
identify the class. Drawing it adds no dataset trials. The notebook's separate
$J=-3$ illustration is another constructed source class. Retained
[zero-mode X](../../assets/generated/spectral-cdf/demo/circuits/mode-+000-X.qasm)
and [zero-mode Y](../../assets/generated/spectral-cdf/demo/circuits/mode-+000-Y.qasm)
programs preserve both fresh preparations and readouts.

Both complete profiles take five queries and return

$$E_{\rm out}=-0.9111528934488671,$$

against the independent ground energy $-0.9057764064044151$. The observed
absolute error is about **0.0053764870**, within the requested energy radius
$\delta/\tau=11/32$. The post-decoding reference checks give
$C(x_\star-\delta)=0$ and
$C(x_\star+\delta)\approx0.9850712501$. These are finite empirical comparisons,
not a uniform localization or hardware certificate. Both profiles start their
streams from seed 17; their identical discrete answer does not constitute an
independent confidence test. The conditional result retains
`conditional_premises_pending`.

The [original result](../../assets/generated/spectral-cdf/original/results.json.gz)
and [conditional result](../../assets/generated/spectral-cdf/conditional/results.json.gz)
retain all real batch means, strict votes, exact affine endpoints and recovery
statuses. Their [original draw index](../../assets/generated/spectral-cdf/original/dataset-index.json)
and [conditional draw index](../../assets/generated/spectral-cdf/conditional/dataset-index.json)
reference every losslessly retained completed draw block. Neither profile
aborted or reduced its prescribed counts.

![Represented coefficient law and retained signed-mode frequencies](../../assets/generated/spectral-cdf/modes.svg)

![Original real batch-average estimate, ideal represented-filter CDF and independent spectral CDF](../../assets/generated/spectral-cdf/cdf.svg)

The CDF plot uses the original dataset's **average of all real batch means**.
The decoder uses batch-majority decisions instead. The ideal filtered curve
sums the actual represented Fourier coefficients against the independent
spectrum, removing both mode and outcome sampling; the dotted curve is the
independent true spectral CDF. The 241-point plot is generated after decoding,
with separate figure work, and does not feed a grid into the controller.

## End-to-end resources and scaling with system size

For one complete dataset of $M$ pairs, **including zero modes**, the resource
counter charges

$$\begin{aligned}
\text{fresh preparations}=\text{flag readouts}&=2M,\\
\text{initial wire resets}&=2(n+1)M,\\
\text{requested accumulated evolution}&=2\tau\sum_{a=1}^M|J_a|,\\
\text{ideal expected accumulated evolution}&=2\tau M\,
              \frac{\widehat W}{\widehat F_1},\\
\text{design longest evolution}&\le\tau d.
\end{aligned}$$

The expectation uses the represented table's own norm and moment and the
ideal unconditional sampling model. It is not an observed total or a
confidence statement about capped completion. Applied binary time totals,
requested rational totals, observed maxima and the design cutoff remain
separate. The maximum active signed mode can be smaller than $d$; the maximum
sampled mode can be smaller again.

Let $m_{j,q}$ count actual occurrences of signed mode $j$ and quadrature
$q\in\{X,Y\}$. If the materialized class contains $g_{j,q}$ primitive
operations and dependency depth $D_{j,q}$, the repeated-work counter reports

$$G_{\rm repeated}=\sum_{j,q}m_{j,q}g_{j,q},\qquad
  D_{\rm serial}=\sum_{j,q}m_{j,q}D_{j,q}.$$

Its source width is $n+1$, and $(n+1)D_{\rm serial}$ is a serial source
space-times-depth **proxy**. These counts include preparation, reset, basis
changes, literal controlled/scalar evolution and readout at every occurrence.
They price a continuous-rotation source basis. They are not a compiled
Clifford+T schedule, a hardware runtime or a surface-code spacetime report.

Caching a class program or ideal Born probability reduces classical
construction/simulation work; it gives no quantum repetition discount.
Source classes are materialized separately from these repeated occurrence
counts. The code does not emit or simulate one fully unrolled repeated QASM
schedule. A repeated primitive count may exceed the source-materialization
cap while its class inventory remains bounded. Failed workloads retain
consumed stages and any complete or explicitly partial trial prefix;
incomplete prescribed batches cannot vote. A future fresh-step profile must
sum all of its datasets.

### Classical work and storage

The coefficient envelope gives $F_1=O(\log(d+1))$ and $W=O(d)$, while finite
reports require their actual table values. Incremental Laurent construction
and its separate validation have $O(d^2)$ arithmetic updates and $O(d)$
coefficient objects. Big integers, rational normalization, the Machin
construction, integer mass tables and sampler comparisons carry additional
bit complexity. Recorded arithmetic actions, operand-bit-work and selected
live-integer-bit values are explicit API proxies; they do not price every
Python operation or give a process-memory bound.

For $R$ actually visited thresholds, the real recovery evaluates $RM$ sample
terms. Each query uses one sine and one cosine for each nonzero sampled mode;
zero uses $\widehat F_1X$ directly. `math.fsum` combines chunks of at most
4,096 samples. Votes compare the actual binary real means with the rational
threshold $3\eta/4$, retaining strict inequalities and ties. This limits
intermediate evaluation chunks without hiding a full $M\times R$ array.
The retained modes, X/Y outcomes and draw evidence still take $O(M)$ storage.
Exact symbolic tree coordinates do not make floating phasors uniformly
certified.

The complete-tree allocation covers $Q=2^{\widehat L}-1$ possible queries,
although only the visited path is evaluated. Its conservative batch count
has a $\log Q$ dependence. This differs from treating only the realized
adaptive query count as fixed in a union bound. Neither allocation nor one
seeded trace proves the required uniform numerical and ideal-independence
premises.

Independent reference checks, repeated filter/source reconstruction within
the producer, figure-grid evaluation, layout, compression and archive work
are separate from the recovery ledger. Optional CDF figures evaluate their
own bounded grid after decoding and consult independent spectra there. They
must not be mistaken for additional estimator queries or quantum trials.
Reported generation-stage wall time, when present in an accepted packet,
excludes some invocation/setup work and is not measured hardware time.

### What the size study establishes

The onsite family is classically easy and fast-forwardable. A source class
has $n+1$ trial wires and $O(n)$ primitive gate work; changing $|J|$ changes
rotation angles. A general interacting Hamiltonian may instead require
simulation work registers and gate costs that grow with $|J|$. This example
checks an implementation without claiming quantum advantage.

The producer's six width rows use $n\in\{1,2,4,8,16,32\}$. They regenerate
literal source classes and, when sampled datasets are present, multiply by
**the same signed modes and occurrence multiplicities**. They do not execute
wider recovery or establish equal accuracy and success. The larger rows are
source/count studies, not dense simulations.

For the default coefficients,

$$B_n=\tfrac18+\tfrac54n,\qquad
  \tau_n=\frac{1}{2B_n},\qquad
  \frac{\delta}{\tau_n}=\frac{10n+1}{32}
  \quad(\delta=\tfrac18).$$

Thus fixed normalized blur makes the physical energy radius grow with $n$.
A matched-energy-accuracy study must instead use
$\delta(n)=\tau(n)\epsilon_E$. That changes degree, coefficient norm,
conditional samples, query tree, synthesis and classical work; state overlap
$\eta(n)$ and input/access costs must also accompany the sweep. The current
width construction does not establish that matched study.

The source APIs support at most 32 data wires, while dense class checks and
`simulate_cdf` support at most four. Other default caps include degree 256,
65,536 samples per batch, 257 batches, 2,097,152 pairs, 12 search steps,
16,777,216 query terms and 200,000 materialized source primitives. The producer
also checks the combined requested pair count across profiles. Counts are
refused rather than reduced to fit a cap. Source limits, simulation limits,
statistical completeness and packet retention are distinct admission gates.

The combined actual payload, manifest and ZIP has a 32 MiB retention cap.
Source/block/file preflight does not guarantee that the final compressed
packet will fit; a late capture refusal must preserve consumed work privately
and use a fresh directory for the next attempt. This artifact cap is not a
peak-RAM guarantee. No retained result is public evidence before its final
packet and independent saved/reproduction checks close.

**Physical resource estimation was absent from the original packet; the separate complete-source study below evaluates conditional requests and preserves their confidence and source limits.** Rotation synthesis and its
precision, preparation/purification, encoding/reset/readout faults and
latency, protected sampling/control/search, factory reliability/throughput,
routing and idle exposure are unpriced. The
[frozen fault-tolerance baseline](../../appendices/fault-tolerance.md) remains
unchanged. Co-design comparisons must retain task, accuracy, success and
physical assumptions. No surface-code or architecture improvement is claimed
from source depth or oracle evolution magnitude.

The verified small source inventory has **246 X/Y class programs** and
**3,321 materialized primitives**. Those class totals differ from the full
sampled occurrence costs:

| Recorded source quantity | Original empirical | Full-tree conditional |
|---|---:|---:|
| Fresh preparations | 2,304 | 1,267,718 |
| Flag readouts | 2,304 | 1,267,718 |
| Wire resets | 4,608 | 2,535,436 |
| Zero-mode pairs | 263 | 152,600 |
| Zero-mode fresh X/Y trials | 526 | 305,200 |
| Primitive operations over all occurrences | 31,104 | 17,114,193 |
| Serial source dependency-depth sum | 21,888 | 12,043,321 |
| Source width times serial-depth proxy | 43,776 | 24,086,642 |
| Requested total evolution, both quadratures | 6,234.909091 | 3,472,437.090909 |
| Requested observed maximum time | 40.363636 | 43.272727 |

The requested totals are exactly $68584/11$ and $38196808/11$. Applied binary
totals have separate exact records even when their decimal previews round to
the same values. The design cutoff is $d\tau=488/11\approx44.363636$;
maximum active mode 121 has cutoff 44. The original observed maximum uses
$|J|=111$, while the conditional maximum uses 119. None of these maximum-time
quantities is a measured hardware runtime.

From the exact represented table,
$\widehat W\approx15.5118828203$ and
$\mathbb E|J|\approx7.5335222635$. The unconditional ideal expected total
requested evolution is therefore about 6,311.721925 for the original workload
and 3,472,866.100659 for the conditional workload. These expectations differ
from the observed totals above and retain their ideal-law assumptions.
The [class inventory](../../assets/generated/spectral-cdf/demo/source-classes.json.gz),
[original resource ledger](../../assets/generated/spectral-cdf/original/resources.json)
and [conditional resource ledger](../../assets/generated/spectral-cdf/conditional/resources.json)
retain exact primitive breakdowns, signed multiplicities, requested/applied
values and all scope flags.

| Recorded classical quantity | Original empirical | Full-tree conditional |
|---|---:|---:|
| Mode-sampler bits | 73,728 | 40,566,976 |
| Exact mass comparisons | 8,951 | 4,917,245 |
| Visited thresholds | 5 | 5 |
| Real recovery sample terms | 5,760 | 3,169,295 |
| Sines and cosines, each | 4,445 | 2,406,295 |

Sampler redraws are zero. Kernel construction plus validation records 30,250
Laurent updates; coefficient construction/validation and conditional-plan
arithmetic remain separate counters. Independent class checks perform 123
matrix-reference calls and 246 dirty-reset channel checks per profile, with
no additional dataset trials. The largest recorded small-check error is
about $9.27\times10^{-15}$ under the finite $10^{-10}$ gate.
The CDF figure separately evaluates 277,632 real sample terms, 214,249 sines
and cosines each, 59,286 reference Fourier terms and 482 spectral terms.
These figures and reference costs are excluded from the five-query recovery
ledger, not erased from the producer's classical work.

The [six width rows](../../assets/generated/spectral-cdf/scaling.json.gz)
retain source classes and the same observed occurrence multiplicities:

| Data qubits $n$ | Trial wires | Class primitives | Original occurrence primitives | Conditional occurrence primitives | Physical radius at fixed $\delta$ |
|---:|---:|---:|---:|---:|---:|
| [1](../../assets/generated/spectral-cdf/scaling/n1/source-classes.json.gz) | 2 | 3,321 | 31,104 | 17,114,193 | 0.34375 |
| [2](../../assets/generated/spectral-cdf/scaling/n2/source-classes.json.gz) | 3 | 5,289 | 49,536 | 27,255,937 | 0.65625 |
| [4](../../assets/generated/spectral-cdf/scaling/n4/source-classes.json.gz) | 5 | 9,225 | 86,400 | 47,539,425 | 1.28125 |
| [8](../../assets/generated/spectral-cdf/scaling/n8/source-classes.json.gz) | 9 | 17,097 | 160,128 | 88,106,401 | 2.53125 |
| [16](../../assets/generated/spectral-cdf/scaling/n16/source-classes.json.gz) | 17 | 32,841 | 307,584 | 169,240,353 | 5.03125 |
| [32](../../assets/generated/spectral-cdf/scaling/n32/source-classes.json.gz) | 33 | 64,329 | 602,496 | 331,508,257 | 10.03125 |

Every wider row retains false flags for wider inference, matched
accuracy/success, materialized complete repeated schedules and physical
estimation. Reusing the small dataset's occurrences here supplies cost
multiplicities; its X/Y outcomes are not asserted to follow the wider
Hamiltonian's Born law. Growing source work or shrinking requested time at
fixed $\delta$ does not establish an application speedup or improved
fault-tolerant spacetime cost.

```{include} ../../fragments/resources/20261125/qpe-cdf-surface.md
```

## Important variants

**Fresh-step conditional search remains planned.** It obtains an independent
dataset at every threshold, addressing shared-data adaptivity with a separate
confidence argument. Its quantum repetitions multiply across queries; capped
return and numerical error still require their own validation.

A **Trotter-access variant** must construct a base simulation step and its
controlled signed powers. With base-unitary operator error $e_U$, the weighted
CDF bias uses $\widehat W e_U$ for the actual represented mode moment. Its
finite simulation-error budget must therefore be divided by that moment.
The source's $p$th-order Trotter analysis has additional inverse-accuracy,
overlap and Hamiltonian-dependent factors; oracle Heisenberg scaling does not
establish Heisenberg primitive-gate scaling {cite:p}`spectral_cdf_journal_2022`.
This access variant has not been implemented in the CDF endpoint.

The **control-free variant** requires a pure input, an orthogonal reference
eigenstate with known energy, and constructed preparation/inverse circuits.
It uses two ancillas, uncontrolled evolution and controlled preparation, and
measures both ancillas and all target bits. Failed target outcomes retain
zero-valued data rather than being discarded by postselection. Its reference
promises, variance, preparation and readout costs differ from the one-ancilla
protocol. This construction remains planned.

## Classical simulation, reproduction and formalization
The bounded simulator checks actual circuit probabilities and full complex
operators with independent matrices and analytic references. It then draws
outcomes from the checked ideal Born-probability table. This is **cached
ideal-law sampling**, rather than a new density-matrix simulation at every
repetition or hardware execution. Every quantum occurrence remains charged.
Finite agreement with references does not prove historical random draws,
ideal IID behavior, uniform numerical bounds or source-theorem transfer.

The 103 core tests cover independent coefficient/normalizer
checks, exact sampler boundaries, strict votes, dirty-reset/scalar access,
complete default empirical work and honest refusal cases. A separate
full-tree source-test fixture exercises its complete prescribed schedule;
it does not replace the default conditional packet. Seven current notebook
Python bodies pass an in-process smoke check. True Jupyter-kernel execution,
complete site validation and public publication remain separate integration
gates. The additional 103 saved checks and captured-reader CLI pass against
the exact packet; independent ZIP extraction and full default regeneration
also pass.

The notebook's optional controls inspect one small X/Y class. Static builds
disable the live controls; static output needs no Python backend. Interactive
controls require a local or hosted notebook kernel. They do not rerun the
large complete-tree dataset.

For the default producer and source checks, use a project-local Python
**3.12.14** environment and the captured lock. Commands from the handbook
source root are:

```bash
python scripts/generate_spectral_cdf.py --output-dir artifacts/cdf-fresh
python -m pytest -q tests/test_spectral_cdf.py
```

A separate larger source-only recipe is:

```bash
python scripts/generate_spectral_cdf.py --n-data 16 --no-simulation \
  --no-scaling --output-dir artifacts/cdf-n16-source
```

That recipe constructs source classes, with no sampled dataset or recovery.
The default producer requests both profiles. `--profile original` requests
only the original empirical profile; `--profile conditional` requests the
full-tree profile with its unchanged computed batch counts. Altering
`--batch-samples` or `--batches` changes the empirical profile only. The
saved reader requires the exact accepted packet and two independently trusted
manifest/archive pins, not values learned from an untrusted intake.

Original code, circuits and figures use the project's MIT license. No
upstream author CDF implementation is adopted. Dependencies retain their
exact upstream versions and licenses:

| Package and tagged source | Role | License |
|---|---|---|
| [Qiskit 2.6.2](https://github.com/Qiskit/qiskit/tree/2.6.2) | Literal circuits, lowering, drawing, Operator/Statevector/DensityMatrix checks | [Apache-2.0](https://github.com/Qiskit/qiskit/blob/2.6.2/LICENSE.txt) |
| [NumPy 2.5.4](https://github.com/numpy/numpy/tree/v2.5.4) | Arrays and SeedSequence/PCG64 draws | [BSD-3-Clause](https://github.com/numpy/numpy/blob/v2.5.4/LICENSE.txt) |
| [SciPy 1.18.1](https://github.com/scipy/scipy/tree/v1.18.1) | Independent matrix exponentials | [BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.18.1/LICENSE.txt) |
| [Matplotlib 3.11.2](https://github.com/matplotlib/matplotlib/tree/v3.11.2) | Original circuit and scientific figures | [Matplotlib license](https://github.com/matplotlib/matplotlib/blob/v3.11.2/LICENSE/LICENSE) |

No Lean proof, other proof-assistant build or implementation-to-proof
correspondence has been reproduced. The reviewed source filter/convention and
shared-data confidence clarifications are mathematical contracts, not a
formal proof of this implementation. Related finite checks do not close the
general interacting, physical or uniform-inference promises.

The [verified download](https://github.com/xujue-AI/OpenQuantumAlgorithms/blob/main/assets/generated/spectral-cdf/download.zip)
contains the full captured source closure, both datasets, circuits, scientific
records, figures, lock, bibliography and MIT license. Its 634 files total
17,168,368 payload/manifest bytes plus a 16,098,684-byte archive: **33,267,052
bytes**, within the combined 33,554,432-byte cap. Twelve scientific JSON
members are explicit `.json.gz` downloads; both their encoded and decoded
sizes are bounded separately. The 39-byte completed draw rows are transposed
by byte column before gzip and exactly inverted during replay. This lossless
storage retains all prescribed rows, signed modes, X/Y outcomes, bit prefixes
and exact binary64 uniforms; it does not reduce samples to fit the cap.

The [source manifest](../../assets/generated/spectral-cdf/manifest.json) binds
all retained file bytes. The packet records file hashes rather than a Git
ancestry certificate; no whole-environment attestation is claimed. Its
captured [lock](../../assets/generated/spectral-cdf/code/requirements-lock.txt)
and [license](../../assets/generated/spectral-cdf/code/LICENSE) accompany the
original implementation. Selected exact source identities are:

| Captured source | SHA256 |
|---|---|
| [CDF core](../../assets/generated/spectral-cdf/code/src/openquantum/spectral_cdf.py) | `987ef55dd2e93914804644c4d34dad46c0e8ba0a4b976f8d71c34f9433c6f1da` |
| [Producer](../../assets/generated/spectral-cdf/code/scripts/generate_spectral_cdf.py) | `f5e350010717c23e3f9c639682a22fe30b7fd376cc0c258c90043dc1be7866c5` |
| [Saved reader](../../assets/generated/spectral-cdf/code/scripts/verify_spectral_cdf_saved.py) | `9905cd5eb7860345a4f4e0a0eab9d366310a23e43b99152698ff187c01c03a76` |
| [Core tests](../../assets/generated/spectral-cdf/code/tests/test_spectral_cdf.py) | `7d744e73ab320f29ff901e8e4e26d78ae75cf03b21757536e6e01a2d78b05d0f` |
| [Saved tests](../../assets/generated/spectral-cdf/code/tests/test_spectral_cdf_saved.py) | `47905a096c39e8bb8ccfd5d8485fa4809eb797ca4dd80649518c92bccc661071` |
| [Captured notebook](../../assets/generated/spectral-cdf/code/notebooks/spectral_cdf.ipynb) | `01e1e49a3d3c2a0998901a66d83533bf7199e89ae37fbb7b476b1803854877c5` |

The captured [QCELS access helper](../../assets/generated/spectral-cdf/code/src/openquantum/qcels.py)
and [phase-preserving exporter](../../assets/generated/spectral-cdf/code/src/openquantum/phase_safe_qasm.py)
retain their separately frozen source identities in that manifest. No author
CDF implementation or unlicensed comparison code is adopted.

From the handbook source root, replay the exact packet with its two pins:

```bash
python scripts/verify_spectral_cdf_saved.py assets/generated/spectral-cdf \
  --manifest-sha256 7a2b7f2cba0879fe9169dadcd8478c9088663410ed400a1ee3124052ffba63a3 \
  --archive-sha256 a8b6f27e946eaea54be33aaccb4a1e2e98d41df31bf92396c56f8cca750fc52c
```

For an extracted packet, retain the original `download.zip` beside
`manifest.json`, run `code/scripts/verify_spectral_cdf_saved.py` and use that
directory as the positional bundle argument. Ordinary imports can use
`PYTHONPATH=code/src`; the captured producer and tests are under `code/` too.
Fresh default regeneration reproduces scientific, source, data and SVG bytes;
host-timing and the manifest/archive envelopes containing it change per run.

The reader authenticates the two external pins and closed source/data
membership before loading the frozen captured core. It reconstructs the
finite filter and represented mass law, checks the retained dyadic-cell
mapping and X/Y Bernoulli outcomes against their recorded uniforms, replays
literal source/QASM correspondence, real decisions, blurred intervals and
all occurrence/classical counts. It does not draw new data or authenticate
historical RNG entropy, the seed history, original source execution, process
supervision or hardware timing. Neither a saved semantic check nor detached
reproduction establishes ideal IID behavior or uniform numerical bounds.

The [notebook companion](../../notebooks/spectral_cdf.ipynb) and its exact
captured source are downloadable. Seven current Python bodies passed an
in-process check; this is distinct from a true Jupyter-kernel run. Current
notebook kernels, complete book/site checks and verified public deployment
remain integration work. Physical costing, arbitrary-rotation synthesis,
general interacting access, full uniform-confidence and formal correspondence
remain unexecuted.

(spectral-cdf-finite-confidence)=
### Finite interval confidence profile

The separate [finite interval implementation](../../scripts/cdf_finite.py)
keeps the original one-spin input, degree-122 filter, 8,683 pairs per batch,
73 batches and all 31 possible query nodes. It bounds the actual primitive
angles, coefficient representation and full directed interval decoder. At
energy radius $11/32$, its ideal logical wrong-or-abort bound is

$$31/512 + 633859\cdot122/2^{128}<0.1.$$

The complete retained-data replay passes the original blurred-CDF criterion;
the decoder uses no reference energy. This interval procedure leaves the
original floating profile unchanged. It assumes independent ideal fair bits
and fresh ideal Born outcomes of the bound primitives, and does not certify
the PCG/library law, native synthesis, physical faults or a current notebook
kernel. The optional 128-bit reset/H/readout block is generated and charged
if used, but unexecuted. The [packet](../../assets/generated/spectral-cdf-finite-confidence/finite-cdf-public-v1.zip)
contains the original code, nine tests and finite results; full replay also
needs the original complete CDF input directory. See the
[reproduction instructions](../../docs/reproduction/finite-energy-confidence.md).

## References

```{bibliography}
```

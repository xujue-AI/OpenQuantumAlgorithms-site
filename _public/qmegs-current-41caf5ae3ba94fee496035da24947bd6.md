---
title: "Quantum multiple eigenvalue Gaussian filtered search"
description: "Executed bounded QMEGS circuits and Gaussian-filtered recovery, reproducible source/data and explicit fault-tolerant and verification limits."
downloads:
  - file: ../../notebooks/qmegs.ipynb
    title: "QMEGS notebook source"
  - file: ../../assets/generated/qmegs/download.zip
    title: "Verified circuits, data and source"
  - file: ../../assets/generated/qmegs-finite-confidence/qmegs-finite-confidence.zip
    title: "Finite two-energy confidence packet"
---

:::{note} Executed bounded scope

The source and saved-data suite passes 103 tests: 55 main tests and 48 saved
verification checks. A captured reader replays the stored circuits, time law,
recovery and resource ledgers. An independent extraction of the exact download
passes ordinary-package imports, the captured CLI and main tests, and its
default generator reproduces every scientific, source and figure payload.
Reported host-clock and corresponding integrity-envelope bytes vary by run.

Samples are classical seeded draws from numerically checked ideal circuit
laws. Energy recovery is demonstrated for the one-data-qubit onsite example;
the size study checks source workloads, without wider inference or a
fixed-accuracy/success scaling claim. Seven notebook Python bodies pass an
in-process smoke check. A true Jupyter kernel, complete site build and public
deployment remain separate integration gates, unexecuted for this staged
chapter. Physical costing, general interacting access, source-theorem
instantiation and formal correspondence
remain unexecuted.
:::

## Motivation and intuition

A prepared state can contain several energy components. Under Hamiltonian
evolution, each component contributes an oscillation to

$$C(t)=\langle\psi|e^{-itH}|\psi\rangle
      =\sum_m p_m e^{-i\lambda_m t},\qquad
  p_m=|\langle\psi_m|\psi\rangle|^2.$$

QMEGS measures this complex correlation at randomly chosen times, then
searches a Gaussian-filtered energy profile for several prominent peaks
{cite:p}`qmegs_journal_2024`. Longer sampled times sharpen the profile;
additional samples reduce statistical fluctuations. A greedy exclusion rule
helps the search move from one peak to the next.

This approach uses a Hadamard ancilla and classical score evaluation. QCELS
uses complex least-squares fitting of oscillations. QMEGS uses one dataset at
a chosen time scale and a finite grid with successive blocked intervals.
These methods share interference primitives but have different recovery
procedures and assumptions. The [phase-estimation overview](../qft-qpe.md#important-variants)
places them alongside other statistical energy methods.

The task is to estimate energies with large weights in the **prepared state**.
Such energies can include excited states. To invoke the source results, a
declared dominant set $D$ must satisfy

$$p_{\min}=\min_{m\in D}p_m
   >p_{\rm tail}=\sum_{m\notin D}p_m.$$

The input preparation, Hamiltonian access, requested energy accuracy and
success probability belong to the task contract. Independent preparation and
circuit checks may compute classical spectra before sampling. The decoder
receives the transcript and declared grid/search parameters, without reference
energies or spectral weights. Recovery-error comparisons consult their
reference after decoding. General applications must supply justified overlap
and spectral promises; the toy preparation below does not provide them for
arbitrary Hamiltonians.

For background, [Lin Lin's Berkeley Lab talk on quantum eigenvalue algorithms](https://www.youtube.com/watch?v=FRXo0Ne7p4Y) (20 September 2022) introduces the motivation and full versus early fault-tolerant setting. [Zhiyan Ding's IPAM talk on optimized signal fitting](https://www.youtube.com/watch?v=j-MaQtgzksY) (3 October 2023) explains the related QCELS approach. These recordings precede QMEGS; they are background references rather than a QMEGS implementation or current performance demonstration.

## Fundamental algorithm and complexity

The inspected real-time procedure assumes a Hermitian Hamiltonian with
$\|H\|\le\pi$, a normalized prepared state and controlled $e^{-itH}$ access
for every signed real $t$ {cite:p}`qmegs_author_v2_2024`. Construction,
approximation and physical faults in that access must be accounted for
separately.

### Algorithm 1: time sampling and fresh interference trials

Choose a depth parameter $T>0$, cutoff $\sigma>0$ and number of data pairs
$N$. For each pair, draw **one** Gaussian variable $g\sim\mathcal N(0,T^2)$,
then set

$$t=\begin{cases}
g,& |g|\le\sigma T,\\
0,& |g|>\sigma T.
\end{cases}$$

Writing

$$\phi_T(t)=\frac{1}{\sqrt{2\pi}\,T}
             e^{-t^2/(2T^2)},\qquad
  r_\sigma=\operatorname{erfc}(\sigma/\sqrt2),$$

the resulting probability measure is

$$a_T(dt)=\phi_T(t)\mathbf1_{[-\sigma T,\sigma T]}(t)\,dt
          +r_\sigma\,\delta_0(dt).$$

Removed tail mass becomes an atom at zero. Repeatedly drawing until a sample
falls inside the window, or clipping samples to its endpoints, changes the
law. The Gaussian normalization is $\sqrt{2\pi}$ times $T$; Eq. (6)'s
normalization is correct.

At $t=0$, assign $Z=1$ and retain the entry in the $N$-term dataset. This entry
uses no quantum preparation or measurement. At every nonzero signed time,
prepare the input afresh for an X experiment and again for an independent Y
experiment. After a Hadamard on the ancilla and controlled evolution, the X
experiment applies a final Hadamard. The Y experiment first applies
$S^\dagger$, then the final Hadamard. Ancilla outcomes zero and one map to
$+1$ and $-1$ respectively. Thus

$$Z=X+iY,\qquad \mathbb E[Z\mid t]=C(t).$$

For nonzero times, $|Z|=\sqrt2$. The zero-time entry has magnitude one. The
implemented source uses direct signed evolution for negative times.
A positive-time variant could instead measure $C(|t|)$ and conjugate its
complex datum when $t<0$, preserving the signed time in postprocessing. It
would still require fresh trials and its own declared statistical contract.

### Algorithm 2: full grid and open exclusion intervals

From the single dataset $(t_a,Z_a)_{a=1}^N$, evaluate

$$S_N(\theta)=\frac1N\sum_{a=1}^N Z_a e^{+i\theta t_a},
  \qquad G_N(\theta)=|S_N(\theta)|.$$

The source candidate set contains every point

$$\theta_j=-\pi+j\frac qT,\qquad
  j=0,\ldots,J,\qquad J=\left\lfloor\frac{2\pi T}{q}\right\rfloor.$$

Starting with an empty block set, select the largest surviving score and add
the **open** interval

$$\left(\widehat\theta_k-\frac\alpha T,
         \widehat\theta_k+\frac\alpha T\right).$$

Continue for at most the requested $K$ peaks. Block endpoints remain eligible.
The bounded decoder breaks equal-score ties by the lowest surviving original
grid index. It applies strict floating-point comparisons for open block
intervals and retains the selected prefix with an inconclusive status if the
candidate set is exhausted. These finite comparisons do not constitute a
formal boundary or localization certificate. A large requested $K$ can produce extra
peaks without a corresponding dominant mode.

The Gaussian kernel is even in its argument. A shifted weighted population
sum $\sum_m p_m F_T(\theta-\lambda_m)$ is generally asymmetric about zero,
as is its finite empirical estimate. Recovery must search the full candidate
domain.

With $L=J+1$ candidates, direct score evaluation requires $O(NL)$ complex
exponential/accumulation work. Repeated maximum selection and masking can add
$O(KL)$ work. The implemented score evaluation uses chunks of at most 256 candidates,
avoiding an entire $N\times L$ phase matrix. Small-source tests compare chunk
choices; peak host memory and processing time remain unmeasured here. The source's
number of grid evaluations does not include the cost of all $N$ terms at each
point, data handling or arithmetic precision.

### Important spectral regimes

The source distinguishes

$$\Delta_{\rm dom}
 =\min_{i,j\in D,\,j\ne i}|\lambda_i-\lambda_j|,\qquad
\Delta=\min_{i\in D,\,j\ne i}|\lambda_i-\lambda_j|.$$

The second definition includes other dominant modes as well as the tail.
The following are **source oracle asymptotics**, with the stated parameter
conditions and hidden constants retained {cite:p}`qmegs_journal_2024,qmegs_author_v2_2024`.

| Regime | Promises and conclusion |
|---|---|
| Gapless coverage, Theorem 3.1 | Require $p_{\min}>p_{\rm tail}$ and $K\ge\lvert D\rvert$, asymptotically adequate $\alpha,\sigma,N$, the source's upper bound on $q$, $q<\alpha/3$ and integer $\alpha/q$. Every dominant energy is covered within $\alpha/T$ by the first $\lvert D\rvert$ selected points. Nearby energies may share a point; multiplicities and clusters remain unresolved. At fixed other parameters, choosing $T$ for energy error $\epsilon$ gives the paper's $\widetilde O(1/\epsilon)$ total-evolution order. |
| Separated dominant modes, Theorem 3.2 | Require $\Delta_{\rm dom}>0$, **$0<p_{\rm tail}<p_{\min}$** and the source's gap, mesh, sample and cutoff conditions. Distinct dominant modes then obtain distinct selected points. In its sufficiently small-error regime, retaining $T=\Omega(\alpha/\Delta_{\rm dom})$ and omitting logarithmic factors, the short-depth orders are $T_{\max}\sim p_{\rm tail}/(p_{\min}\epsilon)$ and $T_{\rm total}\sim1/(p_{\rm tail}p_{\min}\epsilon)$. These expressions require a positive tail and cannot be evaluated at $p_{\rm tail}=0$. |
| Full spectral isolation, Theorem 3.3 | Require $\Delta>0$ and an additional chosen $0<\zeta<p_{\min}/4$, with the source's corresponding cutoff, mesh, time and sample conditions. The error order is $O(\zeta\sigma/(p_{\min}T))$. An extreme accuracy-dependent choice yields $T_{\max}$ of order $\Delta^{-1}\log(1/\epsilon)$ and total evolution of order $\Delta\epsilon^{-2}$, with overlap/logarithmic factors. This depth reduction increases repetition work; it does not retain simultaneous Heisenberg total-cost scaling. |

For example, the gapless sample condition has the form

$$N=\Omega\!\left((p_{\min}-p_{\rm tail})^{-2}
       \log\frac{T/q+|D|}{\eta}\right),$$

where $\eta$ is the ideal failure target. For Theorem 3.2, define
$\zeta_{\rm tail}=\min((p_{\min}-p_{\rm tail})/p_{\rm tail},1)$.
Its sample and access conditions include

$$q=O(\zeta_{\rm tail}p_{\rm tail}/\sigma),\qquad
  T=\Omega(\alpha/\Delta_{\rm dom}),\qquad
  N=\Omega\!\left((\zeta_{\rm tail}p_{\rm tail})^{-2}
       \log\frac{T/q+|D|}{\eta}\right),$$

with $\sigma=\Omega(\sqrt{\log(1/(\zeta_{\rm tail}p_{\rm tail}))})$
and $\alpha=\Omega(\sigma)$. The full-isolation theorem instead chooses
its own $\zeta$, with

$$q=O(\zeta/\sigma),\qquad T=\Omega(\alpha/\Delta),\qquad
  N=\Omega\!\left(\zeta^{-2}\log\frac{T/q+|D|}{\eta}\right),$$

$\sigma=\Omega(\sqrt{\log(1/\zeta)})$ and $\alpha=\Omega(\sigma)$.
The mesh/block restrictions also remain necessary. For a singleton $D$, the
empty dominant-gap minimum needs an explicit convention before applying a
$\Delta_{\rm dom}$ result.

Big-O and Omega statements do not certify the finite parameters of a demo.
Unknown gaps and overlaps must not
be filled in from the post-decoding classical reference when claiming a
prospective guarantee. Maximum oracle evolution time also requires a
compilation model before it can be interpreted as physical circuit depth.

## Small circuit source and empirical check

The bounded source family, in physical energy units, is

$$H_n=bI+\sum_{j=1}^n(zZ_j+xX_j),\qquad
  \omega=\sqrt{z^2+x^2},\quad\vartheta=\operatorname{atan2}(x,z).$$

The current access API requires $10^{-6}\le z\le16$ and
$|x|,|b|\le16$. These are supported software parameter bounds.

Prepare the first data wire using chronological H then S gates, producing
$|+Y\rangle$. Every other data wire uses X then $R_y(\vartheta)$, producing
its classically constructible onsite ground state. The ideal independent
spectral reference has two populated energy values

$$E_\pm=b-(n-1)\omega\pm\omega,
  \qquad p_-=p_+=\tfrac12,$$

and correlation

$$C_n(t_{\rm phys})=e^{-i[b-(n-1)\omega]t_{\rm phys}}
                        \cos(\omega t_{\rm phys}).$$

Small source checks at up to four data wires compare these analytic references
with independent bit-flip Hamiltonian matrices and local eigensolve
preparation checks. Spectral
weights are grouped by energy rather than tied to an arbitrary eigenbasis.
For $n>1$, the onsite spectrum has degeneracies and the visible weights are
aggregated by energy. Two separated visible lines do not establish the
all-spectrum isolation promise of Theorem 3.3. The ideal zero-tail preparation
also does not instantiate Theorem 3.2's positive-tail formulas. Its zero
**spectral** tail does not remove the Gaussian tail-to-zero sampling atom
$r_\sigma$.

For each data wire, chronological target rotations
$R_y(-\vartheta)$, controlled $R_z(2\omega t_{\rm phys})$ and
$R_y(\vartheta)$ construct the controlled onsite evolution at physical time
$t_{\rm phys}$. A literal $P(-bt_{\rm phys})$ on the **control** accounts for
the scalar term. The input preparation and this evolution form the common
X/Y prefix, with every wire reset before a fresh trial and the ancilla measured
at its end. The source reuses the project's frozen QCELS controlled-evolution
primitive and phase-preserving export, with a different preparation and QMEGS
decoder. No supplied eigenphase or dense-matrix gate constructs the quantum
access.

The executed small example uses the following fixed parameters:

| Input | Executed demo value |
|---|---:|
| Data wires $n$ | 1 |
| Coefficients $(z,x,b)$ | $(1,0.25,0.125)$ |
| Data pairs $N$ | 512 |
| Physical time scale $T_{\rm phys}$ | 8 |
| Cutoff $\sigma$ | 3 |
| Block parameter $\alpha$ | 3 |
| Grid parameter $q$ | 0.1 |
| Requested peaks $K$ | 2 |
| PRNG seed | 17 |

The 512 Gaussian draws produce 511 nonzero times and one retained zero
identity. Their actual largest magnitude is **23.2286543**, below the design
cutoff $\sigma T_{\rm phys}=24$. The zero entry contributes to the 512-term
filter but executes no quantum operation. The
[time transcript](../../assets/generated/qmegs/time-samples.json) preserves
raw draws, folded times and the seed label.

![Original raw and retained time histogram using common bin edges](../../assets/generated/qmegs/times.svg)

The histogram moves one out-of-window sample into the zero bin. It describes
this seeded transcript, without certifying the finite PRNG's distribution.

![Original sampled negative-time QMEGS Y circuit](../../assets/generated/qmegs/circuit.svg)

The figure is the existing Y source at sample index 2, physical time
**−4.319772122**. Its
[primitive QASM](../../assets/generated/qmegs/demo/circuits/sample-0002-Y.qasm),
[literal operations](../../assets/generated/qmegs/demo/circuits/sample-0002-Y.json)
and [figure provenance](../../assets/generated/qmegs/circuit-figure.json)
identify that sampled nonzero trial. Rendering the circuit adds no dataset
trial. The notebook's separate $t=-0.4$ circuit is an illustration rather than
this sampled experiment.

The decoder evaluates **231** full-domain grid points and selects indices 42
and 206 using open exclusions. The resulting energies and independent
post-decoding comparison are:

| Ideal analytic energy | Selected physical grid energy | Absolute error |
|---:|---:|---:|
| −0.9057764064 | −0.9148966329 | 0.0091202265 |
| 1.1557764064 | 1.1351033671 | 0.0206730393 |

The two-mode matching error is **0.0206730393**. This is one empirical
reference check, without a finite localization or hardware-confidence
certificate. The [full result](../../assets/generated/qmegs/demo/results.json)
retains every datum, grid score, selected point and block. Independent circuit
checks may compute spectra before outcome sampling; the decoder receives no
reference energies or weights, and recovery errors are compared afterward.

![Empirical filtered score and separate ideal-correlation verification profile](../../assets/generated/qmegs/spectrum.svg)

The verification profile uses the analytic correlation at the **same retained
time coordinates**. It removes outcome noise while retaining finite time
sampling and the zero atom; it is not the infinite-sample Gaussian population
profile. Its extra classical work is recorded separately below.

The captured saved reader checks all 1,022 small literal trial operators and
one genuine Qiskit witness; its largest small-source error is about
$2.94\times10^{-15}$ for this dataset. It also replays the raw-tail mapping,
source/preparation/readout counts and finite recovery. These numerical checks
do not prove a uniform simulation budget, historical outcome randomness or
source-theorem correspondence.

## End-to-end resource analysis and size scaling

For physical energy units, choose a documented positive scale $\Lambda$ with

$$B=|b|+n(|z|+|x|),\qquad \Lambda\ge B/3.$$

Then $\|H_n/\Lambda\|\le3<\pi$. Outward rounding of $\Lambda$ must preserve
this inequality. For a physical transcript, apply Algorithm 1's same
one-draw, tail-to-zero rule to a Gaussian of standard deviation
$T_{\rm phys}$. The paper's normalized energy and sample times are
$\theta=E/\Lambda$ and $\tau_a=\Lambda t_{a,\rm phys}$, so its Gaussian
time scale is $T=\Lambda T_{\rm phys}$. Physical score evaluation uses
$\exp(iE t_{a,\rm phys})=\exp(i\theta\tau_a)$. The full physical candidate
grid is

$$E_j=-\pi\Lambda+j\frac q{T_{\rm phys}},\qquad
 j=0,\ldots,\left\lfloor\frac{2\pi\Lambda T_{\rm phys}}q\right\rfloor,$$

with open physical exclusion radius $\alpha/T_{\rm phys}$. This preserves
the domain and source grid construction as $n$ changes. Energy accuracy and
spectral gaps must be converted using the same scale.

If the physical transcript contains $N_{\ne0}$ nonzero times, its literal
quantum work will comprise

$$\begin{aligned}
\text{preparations}=
\text{ancilla readouts}&=2N_{\ne0},\\
\text{initial wire resets}&=2(n+1)N_{\ne0},\\
\text{accumulated evolution magnitude}&=2\sum_{a=1}^N|t_{a,\rm phys}|,\\
\text{observed longest evolution}&=\max_a|t_{a,\rm phys}|
                                    \le\sigma T_{\rm phys}.
\end{aligned}$$

In the pinned rotation basis, the source checks give $9n+5$ primitive
operations for an X trial and $9n+6$ for a Y trial, including preparation,
resets and readout. Thus a complete retained-time schedule has
$(18n+11)N_{\ne0}$ primitives. Its literal input preparations contain
$4nN_{\ne0}$ gates before lowering. These are continuous-rotation basis
counts, not synthesized non-Clifford costs.

The source dependency-depth ledger sums the lowered complete X/Y trial
depths. Its width-times-serial-depth proxy is $(n+1)$ times that sum when
trials exist, and zero for an all-zero transcript. This proxy has no physical
gate timing, routing, idle or controller schedule.

The source's total-time proxy counts a complex X/Y pair as one unit. The
physical times and both quadratures are included above. Zero entries still
consume classical sampling and score-processing work and remain in the normalizer
$N$. A variant that repeats each quadrature must charge those repetitions and
state its changed estimator distribution.

Each nonzero onsite trial uses $n+1$ logical wires. An all-zero transcript
executes no quantum trials and has executed logical width zero; its provisioned
trial width is still $n+1$. Preparation and controlled access have $O(n)$
source gate work per nonzero trial, giving
$O(nN_{\ne0})$ quantum source work. This commuting family is classically easy
and fast-forwardable: longer $t$ changes rotation angles without increasing
the number of onsite terms. It supplies a bounded implementation test rather
than a measured application advantage.

At fixed $T_{\rm phys}$ and $q$, the coefficient-bound normalization grows
with $n$, and so does the full grid size
$L=\lfloor2\pi\Lambda T_{\rm phys}/q\rfloor+1$. Direct classical score work
therefore scales as $O(NL)$, including $NL$ exponential terms in an
unoptimized evaluation. Holding energy accuracy and success fixed can also
change $N,T_{\rm phys},\sigma,\alpha,q$ and the required overlap/gap
promises. Those dependencies must accompany any size sweep.

### Separate source, simulation and classical-work caps

The current core enforces the following limits. They apply jointly; an
allowed value in one column does not guarantee admission of a full workload.

| Component | Current cap |
|---|---:|
| Data wires for source construction | 32 |
| Time entries for source/filter inputs | 8,192 |
| Dense circuit/dataset simulation | 4 data wires and 4,096 pairs |
| Energy-grid points | 32,768 |
| Direct filter exponentials $NL$ | 100,000,000 |
| Candidate points per filter chunk | 256 |
| Requested peaks | 64 |
| Retained physical time magnitude | 4,096 |
| Absolute energy coordinate for score/search | 2,048 |
| Primitives per exported trial / materialized schedule | 20,000 / 200,000 |

Raw Gaussian draws outside the window are folded to zero before retained-time
admission; they are not clipped to the time cap. Sampling/search parameters
$T_{\rm phys},\sigma,\alpha,q$ must be finite and positive. The core also
requires $10^{-6}\le T_{\rm phys}\le4096$,
$10^{-6}\le\sigma\le16$, $\alpha\le1024$ and $q\ge10^{-6}$, with
$q<\alpha$ and the configured cutoff $\sigma T_{\rm phys}$ within the
retained-time limit. Derived mesh steps and block radii must remain finite
and positive. The stronger source-theorem mesh conditions remain separate
from these software guards.

Before building a schedule, a conservative source preflight checks
$2N_{\ne0}(9n+6)\le200{,}000$. The actual lowered schedule is checked again.
Unit tests exercise short supplied-time schedules through 32 data wires and
retain a source-budget refusal. They also check that the dense simulator
refuses excess width before drawing samples. These checks do not provide a
full fixed-accuracy size study or unlimited simulation.

**Actual arbitrary-rotation words remain unsynthesized. Physical costs were unpriced in the original packet; the separate complete-source study below evaluates conditional costs and unavailable contracts.** A future
surface-code report must include preparation and signed access, scalar and
frame rotations, synthesis accuracy, every reset/readout and repetition,
factory throughput and reliability, routing and idle exposure, the Gaussian
sampler, angle controller and classical grid/search work. Logical width or
oracle time alone supplies no physical spacetime estimate. A schematic data
space dependence $O(d^2(n+1))$ at code distance $d$, plus factories and routing,
is a dependency statement requiring a compiled and scheduled report.

The [frozen fault-tolerance baseline](../../appendices/fault-tolerance.md)
remains unchanged. Comparisons must retain the problem, prepared state,
requested energies, accuracy, success and physical assumptions, and account
for every changed operation or schedule.

```{include} ../../fragments/resources/20261125/qpe-multi-qmegs-current.md
```

### Executed source-count study

The [size ledger](../../assets/generated/qmegs/scaling.json) reuses the same
512 physical-time entries, including 511 nonzero samples. It constructs full
source schedules through 16 data wires and retains a 32-wire source-budget
refusal. The table's $NL$ column provisions classical recovery work; no wider
row executes that recovery or validates fixed energy accuracy and success.

| Data wires $n$ | Trial width | Grid points $L$ | Source primitives | Provisioned $NL$ | Source result |
|---:|---:|---:|---:|---:|---|
| 1 | 2 | 231 | 14,819 | 118,272 | Materialized; small demo above |
| 2 | 3 | 440 | 24,017 | 225,280 | Materialized source only |
| 4 | 5 | 859 | 42,413 | 439,808 | Materialized source only |
| 8 | 9 | 1,697 | 79,205 | 868,864 | Materialized source only |
| 16 | 17 | 3,372 | 152,789 | 1,726,464 | Materialized source only |
| 32 | 33 | 6,724 | Refused | 3,442,688 | Separate X/Y witnesses only |

At $n=32$, the conservative complete-source upper bound is **300,468**
primitives, exceeding the 200,000 cap. A pair of separately generated source
witnesses does not replace that refused full workload. The saved reader
replays source workloads and the refusal, without running wider inference.

For the executed $n=1$ demo, the
[complete resource ledger](../../assets/generated/qmegs/demo/resources.json)
recounts:

| Metric | Executed source/model value |
|---|---:|
| Complete preparations / flag readouts | 1,022 / 1,022 |
| Initial wire resets | 2,044 |
| Literal data-preparation gates | 2,044 |
| Primitive operations | 14,819 |
| Summed trial dependency depth | 10,731 |
| Width-times-serial-depth source proxy | 21,462 |
| Actual longest evolution magnitude | 23.2286543 |
| Both-quadrature evolution magnitude $2\sum\lvert t\rvert$ | 6,334.6943804 |
| Recovery complex exponentials | 118,272 |

The exact evolution sum is retained as a rational record of the actual binary
time coordinates. Recovery evaluates $512\times231$ exponentials, including
**231** zero-time terms. The separate verification figure evaluates another
118,272 filter exponentials, **512** analytic-signal exponentials and **512**
cosines. Those verification calculations are outside the recovery ledger and
are unpriced classical work.

Continuous-rotation counts remain separate from synthesized non-Clifford
costs. This original packet supplies no physical estimate; the separate resource increment below evaluates its conditional costs; encoding, synthesis,
protected control, reset/readout, factories, routing and idle exposure still
require their own error-budget and scheduling evidence.


## Classical simulation, finite score bounds and formalization

The bounded simulator constructs an independent bit-flip Hamiltonian matrix,
checks preparation against local eigensolve states and compares full complex
operators, correlations, X/Y probabilities and dirty-input reset channels.
These reference calculations can precede sampling. The recovery routine is
separately tested without access to reference energies or weights; its error
comparison runs afterward. Dense exponentials appear only in the checks.
Source construction and dense simulation have separate caps. Wider source
construction alone does not establish wider energy recovery. Independent
matrix/eigensolve checks are classical verification work, separate from the
decoder's $NL$ score evaluations; their runtime is not quantum hardware time.

A separately derived analytic check controls **score values** on a
deterministic finite set of $L$ points. For the actual tail-to-zero law,

$$F_{\rm mix}(x)=e^{-T^2x^2/2}
 +\int_{|t|>\sigma T}\phi_T(t)[1-\cos(xt)]\,dt,$$

so $0\le F_{\rm mix}-F_{\rm Gaussian}\le2r_\sigma$. Define the ideal
full-Gaussian population profile

$$S_{\rm Gaussian}(\theta)=\sum_m p_m
          e^{-T^2(\theta-\lambda_m)^2/2}.$$

Each real or imaginary component of $Z e^{i\theta t}$ lies in
$[-\sqrt2,\sqrt2]$, including the zero-time shortcut. For independent ideal
time draws and fresh Hadamard trials, coordinatewise Hoeffding and a union
bound give

$$\Pr\!\left(\max_j|S_N(\theta_j)-S_{\rm Gaussian}(\theta_j)|
                 >2r_\sigma+u\right)
 \le4L\exp(-Nu^2/8).$$

This is an uninstantiated ideal score bound. A coverage or localization
result additionally requires its appropriate peak-dominance, grid and
greedy-block arguments. Distinct-mode recovery needs its regime-specific gap
promises. The bound does not
certify this finite demo, correlated measurements, numerical/simulation bias
or hardware confidence. A uniform bound on the whole fixed grid also covers
points selected from that grid using the same data; it does not cover an
unrestricted off-grid adaptive search.

The inspected v2 source needs several local clarifications: its positive-only
Algorithm 1 branch leaves negative samples undefined, and even kernel symmetry
does not imply an even spectral profile. Its short-depth display contains an
extra inverse-$T$ inconsistency; Appendix A derives a single inverse-$T$
localization dependence. Displayed finite tail comparisons omit the zero-atom
correction and use an overly strong Gaussian-tail exponent. The conservative
$2r_\sigma$ bound above retains the atom. These cautions concern the stated
version and finite interpretations; they do not establish failure of all
source asymptotic results {cite:p}`qmegs_author_v2_2024`.

The [integer-power companion](qmegs-integer.md) implements Appendix C's
discrete periodic-Gaussian law, folding omitted mass into integer zero.
It executes literal controlled powers and inverse access, searches a full
cyclic grid with open exclusion arcs, and checks its normalization, complete
small operators, dirty-reset channels and finite-grid score bound.
Phases are recovered modulo $2\pi$; rounding this page's real-time Gaussian
would implement a different sampling law.

No Lean proof, other proof-assistant build or implementation-to-proof
correspondence has been reproduced. General interacting access and a finite
localization certificate remain separate application requirements.
The [companion notebook source](../../notebooks/qmegs.ipynb) includes optional
bounded kernel controls. Its seven Python bodies passed an in-process smoke
check, with live controls disabled for static mode; this was not a true
Jupyter-kernel execution. Static readers use precomputed outputs and need no
Python server. Live controls require a local or hosted notebook kernel.

## Reproduction and source references
The [verified download](../../assets/generated/qmegs/download.zip) contains
circuits, data, source/test scripts, notebook source, bibliography and the
locked environment. Use a project-local **Python 3.12.14** environment with
Qiskit **2.6.2**, NumPy **2.5.4**, SciPy **1.18.1** and Matplotlib **3.11.2**.
The package's captured default generator has been executed independently from
an ordinary exact-ZIP extraction; scientific, code and figure bytes reproduce.
Reported host timing and the manifest/ZIP enclosing those timing bytes change
with each fresh run.

From the handbook source root, generate into a new directory:

```bash
python scripts/generate_qmegs.py --output-dir artifacts/qmegs-fresh
python -m pytest -q tests/test_qmegs.py
```

A bounded larger source-only command can use, for example:

```bash
python scripts/generate_qmegs.py --n-data 16 --data-pairs 32 \
  --no-simulation --no-scaling --output-dir artifacts/qmegs-n16-source
```

The separate source/output caps still apply; that command is a construction
recipe, not a wider recovery or confidence result. From an extracted download,
the same generator is `code/scripts/generate_qmegs.py`, and ordinary module
imports can use `PYTHONPATH=code/src`.

Saved replay requires the exact packet and its two independent pins:

```bash
python scripts/verify_qmegs_saved.py --bundle assets/generated/qmegs \
  --manifest-sha256 cdff3036a29fa11190a5fc36a641ee8f418e1f329b02862a8c937a3a913c838d \
  --archive-sha256 b7dc0c07b1c03e9f7c8d1cf860c790bce6f0217bd6b036df0cd877dd9644b341
```

For an extracted packet, keep the original `download.zip` beside its
`manifest.json`, use `code/scripts/verify_qmegs_saved.py` and set `--bundle`
to that directory. The reader performs saved source/IR, time-law, score,
exclusion and cost replay without resampling the seed or invoking a QASM
importer, native synthesis, QDK, a notebook kernel or hardware. It does not
authenticate past random outcomes, the seed history, source execution or host
clock, and does not attest the whole environment.

The source/saved suite has **103 passing tests** (55 main and 48 saved), and
the extracted package also passes its captured main tests and CLI. These
checks are distinct from current-source Jupyter-kernel execution, full-site
validation and public deployment, which remain integration gates for this
staged chapter. Physical estimation and formal proof remain unexecuted.

The authors'
[comparison repository at the recorded revision](https://github.com/zhiyanding/phase_estimation_methods/tree/90277313b9fddfdaf4dfc0d22328964f721d8880)
is a methodological reference. The
[phase-estimation overview's earlier inspection](../qft-qpe.md#external-implementations-to-evaluate)
records ideal supplied-eigenvalue/population experiments and no found license
at that revision. This chapter adds no repository audit and adopts no upstream
QMEGS code or dependencies.

(current-qmegs-finite-confidence)=
### Finite two-energy confidence profile

The separate [finite QMEGS implementation](../../scripts/qmegs_finite.py)
uses the one-spin $H=I/8+Z+X/4$ input with data H/S preparation, $N=2048$,
$T=8$, cutoff $\sigma=3$, a 231-point grid and exact open exclusion radius
$3/4$. A finite concentration/localization argument returns distinct points
within $0.3$ of both energies with ideal logical failure below $0.033$.
Computed source-angle/time-rounding and directed recovery bounds fit its
stated allocation. The decoder consults no spectrum or weights.

This zero-tail fixture has its own finite argument; it does not instantiate
the positive-tail theorem or renew the original NumPy profile. The probability
statement assumes independent ideal Gaussian draws, tail classification
before accepted-time rounding and fresh ideal Born outcomes. The seeded
software demonstration remains empirical. Its [packet](../../assets/generated/qmegs-finite-confidence/qmegs-finite-confidence.zip)
includes eight tests, complete source/recovery results and captured references.
Larger interacting access, fixed-accuracy size scaling, synthesis/physical
costs, current kernels and formal correspondence remain separate. See the
[reproduction instructions](../../docs/reproduction/finite-energy-confidence.md).

## References

```{bibliography}
```

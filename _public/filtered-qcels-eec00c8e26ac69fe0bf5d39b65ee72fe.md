---
title: "Fourier-filtered QCELS"
description: "Measured Fourier filtering for a low-overlap trial state, with complete signed-evolution circuits, finite inference and conditional resource scaling."
downloads:
  - file: ../../notebooks/filtered_qcels.ipynb
    title: "Filtered QCELS notebook"
  - file: ../../assets/generated/filtered-qcels/filtered-qcels.zip
    title: "Executed example, circuits and portable source"
  - file: ../../assets/generated/filtered-qcels-n32-source/filtered-qcels.zip
    title: "32-site circuit source, without simulation"
  - file: ../../assets/generated/filtered-qcels/manifest.json
    title: "Source and result identities"
---

## Motivation and intuition

[QCELS](qcels.md) fits an energy to the measured correlation
$C(t)=\langle\psi|e^{-itH}|\psi\rangle$. Its basic analysis assumes a dominant
energy weight. A trial state can have a smaller ground-state overlap, while
still assigning very little probability to other energies near the ground
energy. Fourier filtering suppresses the distant contributions in the
**measured data**, leaving a signal suitable for the same multilevel fit
{cite:p}`qcels_ding_lin_2023,qcels_author_v2_2024`.

The input includes a preparation circuit, controlled Hamiltonian evolution,
an energy normalization, and supplied rough bands $I\subset I'$ containing
the ground energy $E_0$. Their separation is
$D=\operatorname{dist}(I,(I')^c)$. The relevant relative overlap is

$$p_r(I,I')=\frac{p_0}{\sum_{E_m\in I'}p_m},\qquad
p_m=|\langle E_m|\psi\rangle|^2,\quad E_0\in I.$$

A large $p_r$ can coexist with a modest absolute overlap $p_0$. The filter
does not prepare a normalized filtered quantum state; each observation uses
a fresh preparation of the original trial state.

:::{note} Implemented scope
This page supplies an executed one-site example with $p_0<0.71$, actual
controlled rotations and scalar phases, a signed Fourier-index sampler,
multilevel classical inference, and independent circuit checks. It also
supplies larger source circuits and a separate finite sufficient plan.
The rough bands are inputs: their estimation cost is excluded and must be
added as $C_{\rm prior}$ in an application. Native synthesis, physical
resource estimation and mechanized correspondence have not been executed.
:::

## Fundamental algorithm and the Fourier sign

Use the conventions

$$F(E)=\sum_{\ell=-d_F}^{d_F}f_\ell e^{+i\ell E},\qquad
C(t)=\sum_m p_m e^{-itE_m}.$$

The desired filtered correlation is

$$C_F(t)=\langle\psi|F(H)e^{-itH}|\psi\rangle
=\sum_\ell f_\ell C(t-\ell).$$

For each sample, draw $\ell$ with probability $q_\ell>0$ on every nonzero
coefficient. Perform independent fresh X and Y Hadamard experiments at the
**physical query time $t-\ell$**, and form

$$W=\frac{f_\ell}{q_\ell}(X+iY),\qquad
\mathbb E W=C_F(t).$$

The stored probabilities use exact integer categorical weights, obtained by
rounding coefficient magnitudes upward at a 48-bit scale. Importance
correction uses the resulting $q_\ell$, preserving the expectation of the
stored finite-precision Fourier polynomial. X and Y share the sampled
index, but use independent preparations and readout draws.

The inspected **arXiv 2211.11973v2 author manuscript**, dated March 2024,
prints $t+\ell$ in Algorithm 2 despite defining the expectation above; its
negated lower search bound also conflicts with its initialized interval.
This implementation follows the defining equations, uses $t-\ell$, and
searches $[\lambda_{\min},\lambda_{\max}]$. These are explicitly documented
implementation conventions, rather than a claimed publisher erratum
{cite:p}`qcels_author_v2_2024`.

At level $j$, set $t_{j,k}=k\tau_j$, average $N_s$ weighted samples at each
of $N$ nodes, and minimize

$$L_j(r,E)=\frac1N\sum_{k=0}^{N-1}|Z_{j,k}-r e^{-iEt_{j,k}}|^2.$$

Eliminating the complex amplitude $r$ reduces this to maximizing
$|N^{-1}\sum_k Z_{j,k}e^{+iEt_{j,k}}|$. The source scans a complete mesh,
refines its local peaks, and retains the best mesh candidate. Double
$\tau_j$ after each level and center the next search interval at the
estimate with half-width $\pi/(2\tau_j)$.

### Explicit interval filter

We adapt the Chebyshev mollifier in Lin and Tong's Appendix A
{cite:p}`spectral_cdf_journal_2022`:

$$g_{d_F}(x)=T_{d_F}(a+(1+a)\cos x)
=\sum_\ell c_\ell e^{i\ell x},\qquad a=\frac1{25}.$$

Convolve $g_{d_F}/(2\pi c_0)$ with the periodic indicator of
$[-\pi/2,0]$. Its coefficients are

$$h_0=\frac14,\qquad
h_\ell=\frac{i^\ell-1}{2\pi i\ell}\ (\ell\ne0),\qquad
f_\ell=\frac{c_\ell}{c_0}h_\ell.$$

An exact rational Laurent recurrence constructs $c_\ell$. An independent
Legendre-polynomial constant-coefficient identity checks its normalization;
Machin's formula and alternating-series bounds enclose $\pi$ and the
coefficient casts. For $d_F=23$, the uniform supported-band error bound is
**0.008606112842**, including those casts. There are **37 nonzero indices**,
and the observed Fourier $\ell_1$ norm is **1.453525712308**.

The supplied bands are $I=[-1.1,-0.7]$ and $I'=[-2,0.4]$. On the principal
energy domain $[-\pi,\pi]$, $|F(E)-1|\le q_F$ on $I$ and $|F(E)|\le q_F$
outside $I'$. Since the filter is periodic, a sufficient-plan check refuses
a prepared excited energy outside that domain: wrapping it can put it
back into the pass interval.

![Original degree-23 Fourier interval filter](../../assets/generated/filtered-qcels/filter-response.svg)

### Complexity and useful variants

For general normalized Hamiltonian access, the paper's filtered-QCELS
analysis assumes $p_r>0.71$, a suitable filter error, and overlap-dependent
sampling and search parameters. Suppressing logarithmic factors, its
maximum evolution magnitude is

$$T_{\max}=\widetilde O(D^{-1})+\delta/\epsilon,$$

and total evolution work has order

$$T_{\rm total}=\widetilde O\!\left(
p_0^{-2}\delta^{-(2+o(1))}(D^{-1}+\delta/\epsilon)\right).$$

The depth parameter $\delta$ depends on the relative-overlap allowance;
these asymptotic orders do not assign finite confidence to our seeded run.
State preparation, constructing Hamiltonian access, and acquiring $I,I'$
are additional end-to-end costs {cite:p}`qcels_author_v2_2024`.
A narrower separation $D$ increases the
filter degree and coherent evolution. Unfiltered QCELS avoids filtering
when the absolute overlap suffices. [Spectral CDF estimation](spectral-cdf.md)
uses related Fourier filtering for a different inference objective.

## Small circuit and empirical performance

The executed example uses

$$H=\frac18I+\frac14Z+X,\qquad |\psi\rangle=|1\rangle,$$

with independent ground energy and probability

$$E_0=\frac18-\frac{\sqrt{17}}4\approx-0.905776406404,
\qquad p_0=\frac{1+1/\sqrt{17}}2\approx0.621267812518.$$

The other energy is outside $I'$, so the supplied-band relative overlap is
one. The default run uses $N=16$, $N_s=4096$, four doubled-time levels,
$\tau_0=0.4$, and seed 17. The fit receives measured data and search
parameters; the exact energy is consulted afterward for validation.

Let $\omega=\sqrt{z^2+x^2}$ and $\vartheta=\operatorname{atan2}(x,z)$.
The controlled evolution applies $R_y(-\vartheta)$ to each target,
controlled $R_z(2\omega s)$, and $R_y(\vartheta)$, for signed time
$s=t-\ell$. A phase $P(-bs)$ on the **control** retains the scalar $bI$.
The complete trial resets every wire, applies actual X preparation gates,
uses the ancilla Hadamard, and finishes with X or Y readout. Y uses
$S^\dagger$ before its final Hadamard.

![Complete Y experiment at signed time -0.6](../../assets/generated/filtered-qcels/circuit.svg)

```{include} ../../assets/generated/filtered-qcels/summary.md
```

The run checks **536 distinct evolution laws**. The maximum full controlled
operator error is below $1.16\times10^{-14}$ and maximum correlation error
below $4.45\times10^{-16}$. Checks compare the complete complex operators
with independent dense Hamiltonian exponentials, and verify both readout
probabilities and dirty-input reset channels. No global phase is fitted.
Equal-time simulation laws are cached; every fresh quantum preparation
remains charged in the ledger.

![Observed energy error across doubled-time levels](../../assets/generated/filtered-qcels/empirical-errors.svg)

### Separate finite sufficient plan

For the default ideal spectral support, write
$C_F(t)=r_0e^{-iE_0t}+e(t)$ with
$|r_0|\ge p_0(1-q_F)$ and $|e(t)|\le q_F(1-p_0)$.
If every complex mean is estimated coordinatewise within $u$, its complex
error is below $3u/2$. With the recorded rational importance bound
$m=\mathrm{total\_weight}/2^{48}\approx1.453525712308$, a conservative Hoeffding union bound gives

$$\Pr(\text{any coordinate failure})\le
4NJ\exp\!\left[-\frac{N_su^2}{8m^2}\right].$$

Within the admitted phase domain, the geometric-series score away from
$E_0$ is at most $8/\kappa$ of its ground contribution when
$|E-E_0|\ge\kappa/(N\tau_j)$. The code checks that the resulting amplitude
separation exceeds twice the tail, both statistical/numerical allowances,
and the finite mesh loss. It also checks binary-time rounding, initial
phase ambiguity and subsequent interval containment.

The [recorded plan](../../assets/generated/filtered-qcels/conditional-plan.json)
uses $N=64$, $J=6$, $u=0.03$, $\kappa=12$ and raw mesh allowance 0.05.
Its **194,047 samples per time node** charge **149,028,096 preparations**,
with ideal sampling failure at most 0.05 and final energy radius
**0.0146484375**. The largest mesh bound is 8,636 points and maximum
evolution bound is 829.4.

This population **was not executed**. The statement assumes fresh independent
ideal sampling and a uniform $10^{-10}$ source-and-score numerical premise,
which has not been formally verified. Physical faults and synthesis error
are separate. Streaming this plan requires an explicit template-class cap
of at least **28,416**, above the generator's default 20,000; the separate
simulation draw cap refuses its full population. These numbers are a
conditional sufficient plan, not the confidence of the smaller run above.

## End-to-end resources, fault tolerance and size scaling

Let $M=NN_sJ$ and $R=2M$ be the number of complete fresh preparations. The
width fixture constructs

$$H_n=[1/8+(n-1)\omega]I+\sum_{j=1}^n(\tfrac14Z_j+X_j).$$

Actual X and $R_y(\vartheta)$ gates prepare the spectator sites in local
ground states; the first stays $|1\rangle$. Its ideal prepared signal has
the same two energies, but the **full Hamiltonian norm grows with $n$**.
The larger rows therefore establish source generation and counting,
rather than the paper's general normalized-Hamiltonian theorem, wider
inference accuracy, or an interacting-system advantage.

One lowered X trial has $9n+4$ primitives and Y has $9n+5$. Consequently,

$$Q_{\rm logical}=n+1,\qquad
G=(18n+9)M,\qquad
N_{\rm reset}=(n+1)R,\qquad N_{\rm readout}=R.$$

These include preparation, controlled scalar phases, frame reversal,
repetitions and readout. There are **$5nR$ unsynthesized rotation candidates**,
plus **$M$ known $S^\dagger$ readouts** represented by P gates after lowering.
The latter are Clifford operations. Counts retain unoptimized source
occurrences even when a particular angle is zero or a Clifford angle.

For an ancilla at one end of a linear chain, the supplied router moves each
CX control through adjacent SWAPs and returns it afterward. With
bidirectional adjacent CX, this adds $6n(n-1)$ CX per trial:

$$G_{\rm line}=[18n+9+12n(n-1)]M.$$

Full-operator comparisons check the routed small circuits and their restored
layout. At fixed $N,N_s,J$, unrouted work is $O(nR)$, this deliberately
simple routed work is $O(n^2R)$, and logical space is $O(n)$.
The [six width rows](../../assets/generated/filtered-qcels/scaling.csv)
cover $n=1,2,4,8,16,32$. A separate
[32-site packet](../../assets/generated/filtered-qcels-n32-source/filtered-qcels.zip)
materializes complete X/Y and routed sources without dense simulation.

The exact empirical evolution ledger charges both quadratures:

$$T_{\rm abs}=2\sum_{j,k,\ell}N_{j,k,\ell}|t_{j,k}-\ell|.$$

It records **6,240,469.6** evolution units; the maximum actual magnitude is
69. These are different from the source's conservative bounds and from
physical runtime. Fourier construction uses an $O(d_F^2)$ rational recurrence
with growing integer bit costs. Sampling costs $M$ integer draws; weighted
reconstruction uses the retained buckets. The empirical fit charges
**564,288 complex exponential terms**. Classical preprocessing, storage,
fitting and controller latency still need priced measurements on the
chosen deployment hardware.

### Conditional surface-code baseline

Use the shared [fault-tolerance baseline](../../appendices/fault-tolerance.md)
with this exact workload and error target. A complete application has

$$C_{\rm total}=C_{\rm prior}+C_{\rm access}+C_{\rm quantum}
+C_{\rm classical},$$

where our fixture includes its actual preparation and access in
$C_{\rm quantum}$; it does not price general interacting-Hamiltonian access.
Allocate energy error separately to filtering, finite inference, evolution,
preparation and numerical implementation; allocate failure separately to
sampling and physical faults.

If a compiled rotation routine costs $s_T(\eta)$ T states at error $\eta$,
an illustrative conservative allocation across the $5nR$ candidates is
$\eta\le\epsilon_{\rm synth}/(5nR)$. Then
$N_T\le5nR\,s_T(\eta)$ for that specified routine. No value of $s_T$, T
count, or factory cost has been computed here. The actual native word must
retain the controlled scalar and shared preparation/evolution prefix.

For a chosen surface-code distance $d_C$, factory count $F$, and compiled
schedule length $L_C$ in code cycles, record

$$Q_{\rm phys}=a(d_C)(n+1)+FQ_{\rm factory}(d_C)+Q_{\rm routing},$$
$$t_{\rm wall}=\tau_{\rm cycle}L_C,
\qquad V_{\rm space\text{-}time}=Q_{\rm phys}t_{\rm wall},$$

where patch area $a(d_C)=O(d_C^2)$. The schedule must include encoded
initialization, resets, gates, readout, factory throughput, waiting and
controller stalls. It must satisfy both native dependency depth and
factory supply; a serial source depth is not that schedule. A conditional
logical-error model $p_L(d_C)=A(p/p_{\rm th})^{(d_C+1)/2}$ requires
$S_Cp_L(d_C)$ plus factory failures to fit the physical-failure budget,
with $S_C$ counting active **and idle** patch-cycle exposure. Distance and
factory count must be solved together with the schedule. Thus fixed logical
width scaling alone does not establish physical space-time scaling.

Neither this surface-code mapping nor an architecture improvement has
been run. Any later comparison must hold the Hamiltonian, requested energy
accuracy, success, preparation/access contract and physical assumptions
fixed while compiling the alternative.

## Reproduction, classical simulation and formalization

```bash
python scripts/generate_filtered_qcels.py --output-dir artifacts/filtered-qcels-fresh
python scripts/generate_filtered_qcels.py --n-data 32 --no-simulation --no-scaling \
  --output-dir artifacts/filtered-qcels-n32
python -m pytest -q tests/test_filtered_qcels.py
```

The downloadable packet contains original Python, dependencies, tests, a
raw notebook, references, the environment lock, MIT license, complete
phase-preserving OpenQASM, operation ledgers and file hashes. Extract it and
run from its `source` directory. The notebook discovers its adjacent recorded
data and verifies the manifest's file sizes and hashes before displaying
results; those internal checks establish consistency with that manifest,
rather than an independent historical authentication.

Generation accepts up to 32 data sites, 64 nodes, eight levels and 200 million
preparations. Each node accepts up to 1,048,576 samples. The combined
evolution magnitude is capped at 4096, per-trial source at 20,000 primitives,
and fitting at 20,000 mesh points. Dense/operator checks stop at **four
data sites**, and empirical simulation at **two million index draws**.
Output is bounded to 64 payload files and 32 MiB. Separate caps distinguish
scalable circuit source from feasible classical state simulation.

The [notebook](../../notebooks/filtered_qcels.ipynb) displays saved results,
draws a fresh circuit, runs a bounded independent check, and exposes editable
parameters. Static reading and downloads require no execution server;
rerunning cells requires a local or hosted Jupyter kernel. All seven code
cells passed a locked Python 3.12.14 Jupyter kernel; the
[execution record](../../assets/generated/phase-filter-completion/filtered_qcels-notebook-execution.json)
distinguishes reading the saved population from the fresh small circuit
checks. That notebook execution does not repeat the full sampling population.

Code and figures are original MIT work. The implementation uses
[Qiskit 2.6.2](https://github.com/Qiskit/qiskit) (Apache-2.0),
[NumPy 2.5.4](https://github.com/numpy/numpy) and
[SciPy 1.18.1](https://github.com/scipy/scipy) (BSD-3-Clause), and
[Matplotlib 3.11.2](https://github.com/matplotlib/matplotlib)
{cite:p}`filtered_qcels_implementation_2026`.
The authors' [QCELS repository](https://github.com/zhiyanding/QCELS) is a
methodological reference; no upstream source revision is adopted in this
packet. No Lean theorem, proof-assistant execution, or Python-to-proof
correspondence is claimed. Exact coefficient checks, numerical circuit
tests, ideal sampling assumptions and full algorithm correctness have
different coverage.

## References

```{bibliography}
```

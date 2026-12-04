---
title: "Partially randomized QPE: generic inputs and high overlap"
description: "Explicit interacting Pauli circuits, supplied preparation, full high-overlap inference and complete retained CPU evidence."
---

## Motivation and intuition

A few large Hamiltonian coefficients can be worth executing deterministically,
while a long weak tail is cheaper to sample. Partial randomization combines a
symmetric product formula with the paper's unbiased randomized Taylor
expansion (RTE) {cite:p}`partial_generic_guenther_2026`.
The circuit is random; its normalization-restored mean is the deterministic
product-formula signal. Repeating independent ancilla experiments recovers
that mean and then a ground energy.

This revision accepts an explicit real Pauli table, an explicit partition or
a stable magnitude-based selection, and a supplied primitive preparation
program. It extends the earlier onsite prototype while preserving that
prototype's evidence. A supplied overlap promise is part of the input contract;
it is independently checked for the small interacting example below.

## Algorithm, complexity and variants

Pauli labels list wire zero first. Write $H=H_D+H_R$ and
$\lambda_R=\sum_{j\in R}|c_j|$. In chronological order, an outer step
executes forward deterministic half rotations, a tail evolution, then reverse
half rotations. For power $s=2^m$, each of its $s$ tails uses
$r=\max(1,\lceil2\lambda_R^2\delta^2s\rceil)$ independent RTE cells.
With $\tau=\lambda_R\delta/r$, sample an even order with weights

$$w_k={|\tau|^k\over k!}\sqrt{1+{\tau^2\over(k+1)^2}},\qquad
\mu=\sum_{k\text{ even}}w_k.$$

Sample $k+1$ signed Pauli indices, apply the chronological product with its
$(-1)^{k/2}$ scalar, then the signed Pauli rotation
$\arctan(\tau/(k+1))$. Collapsed $\pm i$ phases act on the flag.
An identity term becomes the exact flag phase $\operatorname{diag}(1,e^{-i\phi})$.
Every X/Y experiment resets all wires, runs the supplied preparation,
executes the full controlled word and measures the flag. S-dagger gives the
positive imaginary quadrature. The positive Taylor angle and S-dagger resolve
the manuscript's displayed sign inconsistencies through independent absolute
matrix checks, without fitting away a global phase.

For $B_m=\mu^{rs}$,

$$B_m\mathbb E[X+iY]=\langle\psi|S_2(\delta)^s|\psi\rangle.$$

The fully randomized and fully deterministic boundaries use the same API.
Tests also cover multiple tail terms, negative coefficients, identity terms,
entangling preparation and noncommuting multiwire Paulis. The high-volume CPU
batch path specializes the probability-one tail selection; a generic tail
uses the scalar rejection path and its disclosed smaller per-word caps.

For $a=\delta\sum_j|c_j|<1$, the symmetric and exact evolutions match through
degree two. Bounding both higher-order coefficient norms gives
$\gamma\le a^3/[3(1-a)]$. On the declared unaliased principal spectral arc,
the effective-ground energy bias is at most $2\gamma/\delta$. Fully randomized
RTE has no splitting bias. This is a conservative bound, not an optimized
commutator estimate.

## Full high-overlap inference

Let $\eta$ lower-bound the effective ground-eigenspace weight. For a phase
budget $\alpha<\pi/3$, the available normalization-restored statistical margin is

$$\beta=\eta\sin\alpha-(1-\eta)-\epsilon_{\rm num}.$$

This uses a disk centered at the ground component, rather than the earlier
stronger unit-radius $\pi/6$ condition. At zero numerical allowance its ideal
regime is $\eta>4-2\sqrt3\approx0.535898$. The implementation first tests the
equivalent rational inequality $4(1-\eta+\epsilon_{\rm num})^2<3\eta^2$.
It then increases certified pi/sine/square-root precision as needed and chooses
$\alpha$ adaptively. A near-threshold Pell-rational test requires 640 bits;
it is admitted rather than mislabeled as insufficient overlap. A nonzero
numerical allowance strengthens the effective threshold explicitly.

Set $b=\beta/\sqrt2$ using directed bounds. With a directed upper logarithm,

$$N_m=\left\lceil{2B_{m,+}^2\over b^2}
\log{4L\over p_{\rm stat}}\right\rceil$$

is sufficient for the per-level Hoeffding union bound under the ideal
independent rejection/Bernoulli laws and the complete numerical-mean allowance.
It certifies neither the PRNG, floating-point execution nor hardware. The nearest-branch
induction uses $3\alpha<\pi$, and the final energy bound is
$\alpha/t_{\max}+2\gamma/\delta$. This finite confidence schedule is our
sufficient allocation. It does not import the paper's empirical shot schedule
or turn its RMSE theorem into a finite hardware confidence guarantee.

## Executed interacting circuit

The instance is
$H=Z_0+Z_1+X_0X_1/4$, with the Z terms deterministic. This has a noncommuting
two-body interaction. Preparation is the literal circuit
$R_Y(-1.546608753409695)$ on data wire zero followed by CX(0,1).
Its angle uses one classical atan2, square root and arccos for this transparent
two-dimensional block; those requests are disclosed and no free eigenstate
or initialization oracle is used.

![Original complete primitive circuit](../../assets/generated/partially-randomized-qpe-generic-v4/demo-circuit.svg)

The independent spectrum gives ground energy $-2.0155644370746373$,
true overlap $0.55$, and effective $S_2$ overlap $0.5501647310931741$.
The supplied conservative promise is $\eta=0.54$, outside the earlier prototype's
overlap allocation. With $\delta=1/16$, seven levels, target error $0.3$ and
$p_{\rm stat}=0.049$, the adaptive angle is $1.0466862242673025$ and the
full conditional energy bound is $0.2961886015213711$.

The complete seeded run retained **3,261,241 X/Y pairs**, corresponding to
6,522,482 logically fresh experiments. Each pair reuses one classically sampled
word: 59,891,054 RTE cells were selected across all shared words. Charging the
complete word in both the X and Y circuits gives **119,782,108 quantum cell
occurrences**. These are logical workload counts; hardware execution remains
pending. It estimated
$-2.2465396628658123$; the independently checked error $0.23097522579117502$
meets the declared $0.3$ target. The small numerical splitting bias is
$8.0838953678\times10^{-5}$; the remaining error is consistent with the
high-overlap inference tolerance, not a claim of better precision.

![Complete retained inference](../../assets/generated/partially-randomized-qpe-generic-v4/energy.svg)

All 160 complete word classes were independently replayed in both quadratures,
including their absolute controlled matrices. All ordered class assignments
and both packed binary outcome tapes were recounted. Maximum Born-mean and
controlled-operator residuals across the producer and separate peer audits
were below $3.6\times10^{-14}$ and $5.2\times10^{-14}$. The independent 21-pair diagnostic failed with error
$1.8309887413134436$; it retains no confidence claim.

### What the CPU execution means

The simulator caches each complete primitive circuit class and draws a fresh
independent X and Y bit from its rounded Born laws for every assigned pair.
There were 320 actual complete CPU circuit executions, with every logical
reset, preparation, controlled word and measurement still charged. This
does not represent millions of physical circuit executions. The packet
retains complete class words, ordered assignments, and both outcome tapes.

The valid direct-PID supervised run exited zero in 12.26 seconds and sampled
130,334,720 bytes of producer RSS. A previous identical-seed attempt reached
the same numerical output but its recursive observer failed under a macOS
permission restriction; its producer exit is unobserved and its failed private
receipt is retained separately. Direct sampled RSS proves neither descendant
memory nor an unsampled hard peak. Neither timing is hardware runtime.

## End-to-end accounting and scaling

For each power, the full ledger counts input/partition/CDF preparation,
sampler proposals and rejections, source construction, every fresh quantum
preparation and readout, normalization,
sample means and classical phase recovery. A separately labeled derived
construction ledger counts atan requests and Pauli products/character scans
for each cached source class; these are not measured CPU operations or
multiplicity-weighted physical work. The actual logical totals include
19,567,446 resets, 6,522,482 preparations by RY, 6,522,482 measurements,
1,443,907,778 CX gates and 1,197,821,080 RZ gates. These are primitive counts;
they are not synthesized T counts or physical estimates. The complete X/Y
primitive total is 3,169,790,671. The
[cell-accounting metadata](../../assets/generated/partially-randomized-qpe-generic-v4-cell-accounting/cell-accounting.json)
separates $C_{\rm sample}=\sum_m N_m s_m r_m$ from
$C_{\rm quantum}=2C_{\rm sample}$ and from the 14,008 cell evaluations in
320 cached complete CPU circuits. The RZ and CX totals above already count
both quadratures.

The bound has the form

$$\sum_m N_m\left[2(n+4+C_{\rm prep}+s(2C_D+rC_R))+1\right],$$

where deterministic support, sampled product cleanup, identity/scalar phases
and imaginary readout are explicit. No QRAM or free coherent Pauli oracle is
assumed: the input is a classical table used to construct literal circuits.
External I/O latency, bit-level arithmetic/PRNG costs and physical controller
latency remain unmeasured exclusions. Rejected-proposal tapes are not retained,
although every proposal/rejection count is recorded.

![Matched conditional task plans](../../assets/generated/partially-randomized-qpe-generic-v4/scaling.svg)

Seven nearest-neighbor-chain plans from 2 through 128 data wires hold local
coefficients, requested absolute energy error, statistical failure, numerical
allowance and overlap promise fixed. They vary the splitting step and dyadic
levels. Complete constituent X/Y sources at power 16 were actually generated
for every size. **The large-instance preparation-overlap promise has not been
established**, and the full large schedules have not executed. Their space/work
plans are conditional. A valid 128-wire word at power 2048 is refused before
gate emission by the materialization cap; a symbolic plan does not override it.

The new CPU revision explicitly caps four million pairs, one hundred million
classically sampled shared-word cells, 4096 classes, batches of 8192, and a
240-second between-batch timer. The cell cap applies to $C_{\rm sample}$; the
quantum workload is charged separately in the complete primitive ledger.
Accepted Taylor orders above 12 or 256-proposal exhaustion refuse the whole
run rather than clip the infinite law. Their union bound is below
$9.6\times10^{-8}$ for the small plan. CPU size/class/timer refusals remain
separate computational gates, not terms silently omitted from a hardware
success promise.

### Frozen surface-code baseline and verification

Native synthesis and the physical space-time map remain **pending**. A future
comparison must charge all RY/RZ/identity-phase synthesis, every repetition,
reset/readout, routing, factory and schedule under the frozen surface-code
assumptions at the same task and accuracy. Cached CPU work cannot price that
physical workload. No faster co-design or general chemistry result is claimed.

```{include} ../../fragments/resources/20261125/qpe-randomized-generic.md
```

## Reproduction, packages and formal availability
The [notebook](../../notebooks/partially_randomized_generic_qpe.ipynb) reads the
saved closed packet and renders the actual small circuit. The
[downloadable packet](../../assets/generated/partially-randomized-qpe-generic-v4/packet.zip)
contains original source, tests, notebook, generator, explicit QASM, complete
tapes and independent numerical evidence. A saved-reader hash anchor verifies
identity; an unanchored reader establishes internal consistency only. For
a detached extraction, keep the downloaded packet.zip beside its extracted
manifest.json so the reader can authenticate both copies.

```bash
python scripts/generate_partial_rte_v4.py --output-dir /tmp/partial-generic-new
python scripts/generate_partial_rte_scaling_v4.py --output-dir /tmp/partial-generic-scale
python scripts/verify_partial_rte_v4_saved.py --bundle assets/generated/partially-randomized-qpe-generic-v4
```

Python 3.12 with the locked NumPy 2.5.4, SciPy 1.18.1, Qiskit 2.6.2 and
Matplotlib 3.11.2 environment supplies numerical draws, independent matrix
checks and original circuit/plot rendering {cite:p}`partial_generic_packages`.
The source and figures are original MIT project work. The manuscript's
supporting archive is credited without adopting its code or claiming its
license {cite:p}`partial_generic_archive`. No Lean/Rocq formalization is
integrated. Ordinary Jupyter-kernel, complete project/site and publication
checks remain separate coordinator gates; a portless cell smoke check does
not satisfy them.

```{bibliography}
```

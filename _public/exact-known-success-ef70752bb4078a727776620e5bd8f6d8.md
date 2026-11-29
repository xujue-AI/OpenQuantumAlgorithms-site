---
title: "Exact amplification with known success probability"
description: "An explicit product preparation and disjoint-CNF oracle, a fractional final Grover round, and full complex-state accounting."
downloads:
  - file: ../../notebooks/exact_known_success_amplification.ipynb
    title: "Runnable notebook source"
  - file: ../../assets/generated/exact-known-success-amplification/download.zip
    title: "Bounded generator, sources and evidence"
---

## Motivation and intuition

[Grover search](../grover.md) rotates probability into a good subspace. An
integer number of identical rounds usually stops on either side of perfect
success. When the initial success probability is known, the final rotation
can instead use two chosen projector phases to remove the remaining bad
component. This is the fractional final step of Brassard, Høyer, Mosca and
Tapp (BHMT), Section 2.1, equations (10)–(12)
{cite:p}`exact_amp_bhmt_2002`.

The good subspace can contain many complex amplitudes. Amplification preserves
their normalized relative weights and phases. It also produces a definite
overall phase, which matters when this operation is used coherently in a
larger program. A success-probability check alone cannot check that phase.

:::{note} Bounded execution status
The current bounded source passes 62 reported private CPU tests. The private
default generator records 40 cases: 36 actual circuits, 26 bounded
full-complex simulations and four retained generation refusals. The largest
unaligned literal-QASM state residual is $1.96\times10^{-13}$ in these
cases. These are source and finite-case checks. Current-source Jupyter kernel,
complete site gates and publication remain separate coordinator gates.
The original packet contains no physical price; the separate conditional resource study below evaluates the complete procedure. Formal correspondence remains unavailable.
:::

## Task and explicit input

The input consists of $n$ product-state probabilities $q_j$, phases
$\alpha_j$, and a Boolean CNF predicate. Preparation is

$$
A|0^n\rangle=e^{ig}\bigotimes_{j=0}^{n-1}
\left(\sqrt{1-q_j}|0\rangle+e^{i\alpha_j}\sqrt{q_j}|1\rangle\right).
$$

The generator applies literal RY and P gates. It uses I, X or H for the exact
probability branches $0,1,1/2$, and exact Z/S/T-family gates when a phase is
an appropriate rational multiple of $\pi$. The inverse is the adjoint of
this same chosen preparation. No target state or dense state-loading gate is
supplied as an oracle.

`ProductCNF` represents $q_j$ as exact `Fraction` values and the phases as
rational multiples of $\pi$. Literals are signed, one-based variable
numbers: `1` means $x_0$, and `-2` means $\neg x_1$. Every variable may
occur at most once in the entire formula. Overlapping or repeated variables
are refused, including opposite polarities of one variable.

For a clause $C$, define the literal's false probability

$$
f_\ell=\begin{cases}1-q_j,&\ell=+ (j+1),\\q_j,&\ell=-(j+1).\end{cases}
\qquad
p_C=1-\prod_{\ell\in C}f_\ell,
\qquad p=\prod_Cp_C.
$$

Disjoint variables justify this exact rational calculation. A fixed prefix or
equality test is the unit-clause subfamily. An empty formula has $p=1$; a
formula containing an empty clause has $p=0$. Computing $p$ for arbitrary
weighted, overlapping CNF would require a separate algorithm and cost model.

For $p>0$, the coherent target is

$$
|G\rangle=\frac{\Pi_GA|0^n\rangle}{\sqrt p},
$$

with the circuit's stated overall coefficient retained. A measured trial
instead returns a good bit string, followed by a literal predicate check.
These are separate output contracts. This input family has simple classical
conditional samplers, so this example makes no quantum-advantage claim.

## Fundamental algorithm and complete phase convention

The projector phases are

$$
S_G(\psi)=I+(e^{i\psi}-1)\Pi_G,\qquad
S_0(\phi)=I+(e^{i\phi}-1)|0^n\rangle\langle0^n|.
$$

One round is

$$
Q(\phi,\psi)=-A S_0(\phi)A^\dagger S_G(\psi).
$$

Chronological gates are good phase, $A^\dagger$, zero phase, $A$, and
global phase $\pi$. The initial $A$ occurs before all rounds. The zero
projector covers all $n$ prepared coherent data wires. The $n-1$
implementation scratch wires are clean at each projector boundary; they are
not extra coherent preparation variables to be silently added to this
reflection.

For $0<p<1$, put

$$
\theta=\arcsin\sqrt p,
k=\left\lfloor\frac{\pi}{4\theta}-\frac12\right\rfloor,
\qquad \gamma=(2k+1)\theta.
$$

After $k$ ordinary $Q(\pi,\pi)$ rounds, the state is

$$
a|G\rangle+b|B\rangle,
\qquad a=\sin\gamma,\quad b=\cos\gamma,
$$

where $|B\rangle$ is the normalized original bad component. For $b>0$,
choose principal phases

$$
\cos\psi=\frac{b(2p-1)}{2\sqrt{p(1-p)}a},
\qquad
\phi=2\operatorname{atan2}\!\left(b,2\sqrt{p(1-p)}a\sin\psi\right).
$$

These choices cancel the final bad coefficient. To see the sign directly,
write $z=e^{i\psi}$, $w=e^{i\phi}$, and

$$
D=\sqrt{p(1-p)}az+(1-p)b.
$$

The chosen cosine gives $\operatorname{Re}D=b/2$, while
$w=1-b/D$ has unit modulus. The bad coefficient of the complete final round
is therefore $-b-(w-1)D=0$. Its good coefficient is

$$
C=u-i\sqrt{1-u^2},\qquad
u=\frac{b}{2\sqrt{p(1-p)}}.
$$

The output is $C|G\rangle|0^{n-1}\rangle_{\rm scratch}$. The implementation
keeps this coefficient in its reference rather than aligning phases after
simulation. Exact success here is an ideal arithmetic statement; finite
preparation and projector angles can leave a residual bad component.

At $p=0$, the normalized good direction is undefined because the initial
preparation has no good overlap. Good basis strings can still exist with zero
prepared probability; this status is not an UNSAT decision. At $p=1$,
preparation already succeeds. The $p=1/4$ branch uses
one ordinary round without a fractional step. The $p=1/2$ branch uses one
fractional round with $\phi=\psi=\pi/2$. Endpoint decisions use rational
values, so a positive rare probability is not treated as zero after floating
underflow.

The scalar phase constructor uses Decimal trigonometric series, a precision
budget and a second calculation with 16 additional digits. It requires the
round count and converted binary64 phases to stabilize. This is numerical
preprocessing, with recorded arithmetic work and wall/CPU observations; it
does not supply outward intervals or a certified floor decision.

### Important variants

| Method | Input promise and current scope |
|---|---|
| Ordinary $\pi$-phase Grover rounds | An integer stopping point; implemented in the main search chapter. |
| Fractional final step | Exact ideal initial $p$; the bounded construction on this page. |
| Høyer matched repeated rotations | Høyer's equation (5) relates phases for a repeated-rotation construction. Under this notation, $\tan(\psi_{\mathrm{good}}/2)=(1-2p)\tan(\phi_{\mathrm{zero}}/2)$. It is a distinct condition and is not imposed on this fractional last step {cite:p}`exact_amp_hoyer_2000`. |
| Adjusting preparation to an exact integer peak | Another BHMT construction; an additional controlled preparation and its work would need their own implementation. Planned here. |
| [Fixed-point amplification](fixed-point.md) | A lower-bound promise on $p$ and a nonzero uniform failure tolerance. Its phase sequence and guarantees remain separate. |

The relation is labeled by projector roles: Høyer's `phi` is the zero
phase, and his `varphi` is the good phase. Equal diagonals in the
ordered good/bad matrix give the good tangent as $(1-2p)$ times the zero
tangent. The fractional demo below uses a different cancellation condition.

With $L=k+1$ rounds in the generic fractional case, preparation calls are
$L+1$ forward and $L$ inverse, and each projector is called $L$ times.
The small-$p$ query scale is $O(p^{-1/2})$. Actual input preparation,
predicate construction and final phase operations still contribute to cost.

## Small circuit: four weighted complex good amplitudes

The demo uses

$$
n=3,\quad(q_0,q_1,q_2)=(1/8,1/2,2/3),\quad
(\alpha_0,\alpha_1,\alpha_2)=(0,\pi/4,\pi/7),\quad g=\pi/5,
$$

and the unit clause $x_0$, giving $p=1/8$. In displayed bit strings,
$x_0$ is the rightmost bit. The four good strings are
$001,011,101,111$, with normalized conditional probabilities
$1/6,1/6,1/3,1/3$. Their good direction is

$$
|G\rangle=e^{i\pi/5}\left[
\frac{|001\rangle+e^{i\pi/4}|011\rangle}{\sqrt6}
+\frac{e^{i\pi/7}|101\rangle+e^{i(\pi/4+\pi/7)}|111\rangle}{\sqrt3}
\right].
$$

One ordinary round has ideal success $25/32$. The fractional round uses
$\phi=\pi/2$, $\psi=\arccos(-3/5)$, and gives
$C=(1-i)/\sqrt2$. Thus the final ideal data amplitudes are:

| Good string | Probability | Phase, in units of $\pi$ |
|---|---:|---:|
| 001 | $1/6$ | $-1/20$ |
| 011 | $1/6$ | $1/5$ |
| 101 | $1/3$ | $13/140$ |
| 111 | $1/3$ | $12/35$ |

```{figure} ../../assets/generated/exact-known-success-amplification/demo-circuit.svg
:name: exact-known-success-demo-circuit

The complete five-wire source trial: initialization, product preparation,
literal phased projectors, actual inverse work and all final readouts. CCX
gates have a separate exact primitive expansion.
```

The independent reference builds product-basis amplitudes from the supplied
rational probabilities and phases, evaluates the raw literals, and projects
the good component. It obtains the schedule coefficient through the exact
Fraction recurrence

$$
A_0=B_0=1,
\quad A_{j+1}=(1-2p)A_j+2(1-p)B_j,
\quad B_{j+1}=-2pA_j+(1-2p)B_j.
$$

For a fractional final round,

$$
\operatorname{Re}C=\sqrt{\frac{B_k^2}{4p}},\qquad
\operatorname{Im}C=-\sqrt{1-\frac{B_k^2}{4p}}.
$$

This reference shares the exact input and integer round count, but never uses
the produced $\phi$ or $\psi$. The bounded CPU check compares full complex
vectors, good-component error and scratch leakage without global-phase
alignment. The notebook also compares the literal-lowered circuit to that
same reference. A small residual supports that numerical case, not a formal
all-size or hardware certificate.

```{figure} ../../assets/generated/exact-known-success-amplification/success-and-phase.svg
:name: exact-known-success-state-check

The producer reports success, the unaligned full-complex residual, and actual
versus reference good amplitudes in three separate panes. Probability bars
alone cannot test the retained phase.
```

## End-to-end logical resources and scaling

For $m$ non-unit clauses of widths $r_c\ge2$, $u$ unit literals and
$K=m+u$, one generic good phase uses

$$
N_{\rm CCX,G}=\sum_c(4r_c-6)+2\max(K-1,0),
\qquad N_{\rm X,G}=2m+4a_++2u_-,
$$

where $a_+$ counts positive literals in non-unit clauses and $u_-$ counts
negative unit literals. Clause flags and helper ladders are uncomputed.
The zero phase uses $2(n-1)$ CCX and $2n$ X gates. Disjointness ensures
the flags and reused helpers fit in $n-1$ clean scratch wires, giving actual
live width $2n-1$.

Let $g_A$ be the source preparation gate count and use $R$ serial trials.
Preparation occurs $R(2L+1)$ times across forward/inverse calls. The exact
CCX template expands to 15 gates: four T, three T-dagger, six CX and two H.
Its contribution is

$$
N_{T,{\rm CCX}}=7RL\,[N_{\rm CCX,G}+2(n-1)].
$$

Add every T-family input phase and every continuous preparation/projector
rotation occurrence separately. Each complete trial also charges $2n-1$
initial resets and $2n-1$ terminal measurements. Scalar phases are retained
in the circuit/export even though they are not hardware-duration gate counts.
Coherently controlled calls are a separate workload: those scalar phases
become relative control phases and need their own gate and error accounting.

For the specified demo, the generated source count for one complete trial is
59 instructions, including eight CCX, five resets and five measurements.
Literal lowering gives 171 primitive instructions, containing 61 T/T-dagger
gates and 16 unsynthesized RY/RZ occurrences. These are explicit gate counts,
not the final non-Clifford cost of compiling those rotations. The generated
record joins the actual source and lowered counts to the independent macro
ledger.

At fixed $p=1/8$, adding unused but coherently prepared suffix wires keeps
$L=2$, so logical width and primitive work grow linearly with $n$. The
zero reflection still covers those suffix wires. For uniform equality on all
$n$ bits, $p=2^{-n}$, and the work instead scales as
$O(n2^{n/2})$. Disjoint width-two OR clauses with uniform inputs give
$p=(3/4)^{n/2}$ for even $n$; cheap oracle construction does not prevent
exponential amplification length in that family.

```{figure} ../../assets/generated/exact-known-success-amplification/logical-scaling.svg
:name: exact-known-success-logical-scaling

Keep probability, clause structure and materialization status explicit in
each size row. A counted source and an unmaterialized formula are distinct.
```

The generator accepts at most 64 data wires, 64 materialized rounds and
200,000 source operations. Literal expansion has a separate 500,000-operation
cap. The bounded simulator accepts at most eight data wires, 15 live wires
and 30,000 coherent-body operations. It refuses reset/readout instruments;
their preparation/reset behavior needs separate channel checks. Serial trial
construction is capped at 16 repetitions. A large equality workload can be
reported as a formula while its circuit is explicitly refused by the round
cap.

Classical preprocessing calculates the disjoint-clause rational probability
and final phases for each chosen input. For each materialized default case,
the producer separately constructs the schedules for the workload formula,
coherent body and complete trial, and charges all three calculations. Each
complete trial construction reuses its schedule across the serial repetitions.
Arithmetic bit width and Decimal precision must accompany its observed work.
Caching phases does not remove their quantum gate occurrences. Readout verification checks at most the
number of supplied literals and $n-1$ scratch bits per trial. `verify_readout`
decodes the complete serial-trial classical register, retains failed and
scratch-dirty trials and reports whether any good, clean candidate was
accepted. The generator checks synthetic basis readouts for every simulated
case; it draws no shots and observes no hardware samples. A measured witness
does not certify the coherent direction or decide UNSAT. Classical controller,
RNG, storage and physical readout processing times are not priced.

### Source error, repetitions and fault tolerance

Preparation-angle error, projector-phase error, synthesis and physical faults
remain distinct. For a fixed $L$-round schedule, preparation operator errors
$\epsilon_A,\epsilon_{A^\dagger}$ contribute
$(L+1)\epsilon_A+L\epsilon_{A^\dagger}$. Projector phase errors contribute

$$
E_{\rm phase}\le\sum_j\left[
2|\sin(\Delta\phi_j/2)|+2|\sin(\Delta\psi_j/2)|\right].
$$

Add actual compiled rotation errors and any global-phase error needed by the
coherent contract. If a genuine total pure-state norm bound $E<1$ is
available and the ideal target is good and clean, then bad-event probability
is at most $E^2$, while normalized good-state error is at most $2E$.
Binary64 agreement in a small simulator does not provide that bound.

For fresh trials with a certified missed-output bound $q$, capped repetition
gives $q^R$. A per-trial physical-fault bound $f$ supplies the union bound
$q^R+Rf$, without assuming independent hardware faults. The current logical
proposal reserves 0.005 each for missed output and whole-run physical faults,
with a total target of 0.01. It has no realized synthesis or fault-tolerant
pricing. Factory availability, initialization, reset, readout, decoder and
controller behavior must be included in a later complete physical allocation.

The proposed hardware profiles preserve the existing
[Grover surface-code assumptions](../grover.md#end-to-end-resource-analysis):
physical errors $10^{-3}$ and $10^{-4}$, 100 ns gates and 500 ns
measurements. The original packet supplies no physical-qubit, runtime or spacetime estimate; the separate conditional study below evaluates resource projections for its stated cases.
No native synthesis or QDK factory search has been run for this endpoint.

The four-good-state demo is a different input/output problem from the frozen
single-target Grover baseline. A matched future comparison can use uniform
input and the unit clauses for marked `101`, at the same output, accuracy,
failure and hardware assumptions. Lower query or repetition counts alone do
not establish a physical improvement. The generic CCX construction also leaves
optimized CZ/CCZ, relative-phase compute/uncompute and alternative workspace
tradeoffs for separately checked co-design studies.

```{include} ../../fragments/resources/20261125/grover-equality-original-20261126.md
```



[Complete equality resource records](../../assets/generated/resource-baseline-20261126/grover-equality/records.json.gz)

[Exact equality publication map](../../assets/generated/resource-baseline-20261126/grover-equality/publication-map.json)

[Equality resource generation code](../../assets/generated/resource-baseline-20261126/grover-equality/code/scripts/generate_resource_grover_equality.py)

[Original equality source report](../../assets/generated/exact-known-success-amplification/report.json)

```{include} ../../fragments/resources/20261125/exact-known-success-resources.md
```

## Reproduction, classical simulation and formalization
The module, notebook and explanatory figures are original MIT work. Qiskit
2.6.2 provides the circuit API and ideal CPU statevector backend (Apache-2.0);
NumPy 2.5.4 supplies classical vectors (BSD-3-Clause). Circuit/plot rendering
uses the pinned Matplotlib 3.11.2 environment. These are package dependencies,
not upstream implementations of this complete algorithm
{cite:p}`exact_amp_qiskit_262,exact_amp_numpy_254,exact_amp_matplotlib_3112`.
Optional live controls use ipywidgets 8.1.9 (BSD-3-Clause)
{cite:p}`exact_amp_widgets_819`.

The [notebook source](../../notebooks/exact_known_success_amplification.ipynb)
builds the demo, checks the complex reference and separates large source
generation from bounded simulation. Optional Python controls permit only
one to five data wires and four allowed rational probabilities; static builds
disable them. Live controls need a kernel. The static site displays saved
outputs without a server backend.

For a larger source, use the same module and retain the complete export phase:

```python
from fractions import Fraction as F
from openquantum.exact_amplification import (
    ProductCNF, complete_serial_trials, lower_literal, workload_formula,
)
from openquantum.phase_safe_qasm import dumps_phase_safe

model = ProductCNF((F(1, 8),) + (F(1, 2),) * 31, ((1,),))
trial, schedule = complete_serial_trials(model, repetitions=1)
primitive = lower_literal(trial)
qasm_source = dumps_phase_safe(primitive)  # generated source; not simulated
logical_work = workload_formula(model)
```

The phase-safe exporter retains `gphase`, including the scalar correction in
$P(\alpha)=e^{i\alpha/2}R_Z(\alpha)$. No importer round-trip or general
dirty-scratch/controlled-use certificate is claimed. An exact clean-workspace
algebraic argument and a numerical full-vector comparison are separate from
a Lean proof or compiled hardware implementation; none is currently
formalized here.

- [Generated report](../../assets/generated/exact-known-success-amplification/report.json),
  [summary](../../assets/generated/exact-known-success-amplification/summary.md)
  and [scaling CSV](../../assets/generated/exact-known-success-amplification/scaling.csv).
- [Generator/source/evidence download](../../assets/generated/exact-known-success-amplification/download.zip)
  and [locked environment](../../requirements-lock.txt).
- Background: [quantum physics](../../appendices/quantum-physics.md),
  [mathematics](../../appendices/mathematics.md) and
  [fault-tolerant computing](../../appendices/fault-tolerance.md).

## References

```{bibliography}
```

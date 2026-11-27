---
title: "Symplectic CPF4 with explicit corrector circuits"
description: "A fourth-order corrected product formula, literal overlapping-partition circuits, bounded classical checks and complete source workloads."
downloads:
  - file: ../../notebooks/current/simulation_general_cpf4.ipynb
    title: "Executed CPF4 companion notebook"
  - file: ../../notebooks/simulation_general_cpf4.ipynb
    title: "Retained original CPF4 notebook"
---

:::{note} Status: executed small circuits and a conditional resource baseline

The current source completed 68 tests and 45 bounded CPU circuit cases.
The generator also produced a 24-row size catalogue: 23 source circuits and
one declared refusal. No catalogue row was simulated. The default examples
use internally commuting rational Pauli partitions that may overlap across
partitions. Eight additional cases exercise constructed noncommuting
partition access and literal scalar identity phases.
The original packet contained no rotation synthesis or physical price. The
matched study below adds checked single-gate words and a conditional model
estimate; Lean/Rocq formalization remains unavailable. The current companion completed all nine code cells in a
Python 3.12.14 kernel, including bounded circuit and independent-reference checks.
:::

## Motivation and intuition

Splitting a Hamiltonian into pieces that are easy to evolve introduces errors
when those pieces do not commute. A higher-order product formula cancels
several low-order terms by choosing the lengths and signs of its alternating
evolutions. A corrector changes the frame before the repeated formula and
changes it back afterwards, targeting a further part of the error.

This page implements the symplectic correction to the fourth-order Suzuki
formula in Proposition 3 of Bagherimehrab and colleagues
{cite:p}`cpf4_primary_v4`. The paper supplies the ideal corrector.
Our original compiler realizes its leading term with explicit nested group
commutator circuits. The implementation is distinct from the paper's
separately described corrector compiler. The earlier
[disjoint-pair CPF2 demonstration](corrected-formula.md) remains a separate
second-order example.

A corrected step has a first and last boundary. Equal intermediate
boundaries cancel when repeating the same step, leaving two boundaries for a
complete trial. They still contribute many gates. This implementation records
their entire cost rather than treating the corrector as free.

## Task, fundamental algorithm and complexity

For the open spin chain, use energy units with $\hbar=1$ and define

$$
A=\sum_{j=0}^{n-2}Z_jZ_{j+1},\qquad
B=\alpha\sum_{j=0}^{n-1}X_j,\qquad H=A+B.
$$

The terms inside each partition commute, but $[A,B]\ne0$ for the nonzero
profiles studied here. The fundamental output task starts from H on every
wire and S on each even-numbered wire, evolves for time $t$, and estimates
the $Z_0$ mean. Every complete trial includes initial resets and final
measurement of all data wires. The primary comparison fixes
$n=3$, $\alpha=1/5$ and $t=1/2$.

Let $\delta=t/r$, $\lambda=-i\delta$, and set

$$
p=\frac{1}{4-\sqrt[3]{4}},\qquad q=1-4p,
$$

$$
S_2(\delta)=e^{-iA\delta/2}e^{-iB\delta}e^{-iA\delta/2},\qquad
S_4(\delta)=S_2(p\delta)^2S_2(q\delta)S_2(p\delta)^2.
$$

The negative middle stage is part of the algorithm and is retained in the
circuit. Define

$$
c=\frac7{5760}(4p^5+q^5)
+\frac1{72}p(1-2p)(1-3p)(1-4p)(1-5p),\qquad
C_4=c\lambda^4[A,[A,[A,B]]].
$$

The paper's ideal symplectic formula is
$e^{C_4}S_4(\delta)e^{-C_4}$. Its perturbative local residual has the form
$O(\alpha^2\delta^5+\alpha\delta^7)$ when $B=\alpha B_0$, with constants
depending on the Hamiltonian norms and commutators
{cite:p}`cpf4_primary_v4`. For fixed nonzero $\alpha$ and fixed
$t$, this is generally fourth order globally. The reduction of the one-$B$
coefficient is a perturbative prefactor improvement; it does not establish
sixth-order convergence or a universal gate-cost advantage.

At fixed $r$, the chain's literal source generation uses $O(nr+n)$ actions.
Choosing $r$ for a fixed accuracy as $n$, $t$ or $\alpha$ changes is a
different problem. Below, the finite bound selects steps separately from the
observed numerical errors.

## Implemented corrector and circuit access

Write the group commutator as
$\mathscr C(U,V)=UVU^{-1}V^{-1}$. The implemented boundary is

$$
U=e^{\lambda A},\quad V=e^{(c/2)\lambda B},\quad
g_1=\mathscr C(U,V),\quad
g_2=\mathscr C(U,g_1),\quad
g_3=\mathscr C(U,g_2),\quad
G=g_3(\lambda)g_3(-\lambda).
$$

Exact arithmetic in the cubic field $s^3=4$ checks the noncommuting word
coefficients and gives

$$G=I+C_4+O(\lambda^6).$$

The supplied free-word certificate matches through degree five. The complete
implemented evolution is

$$V_{\rm CPF4}=G S_4(\delta)^rG^{-1}.$$

Matrix products act from right to left: the chronological circuit applies
$G^{-1}$ first and $G$ last. Each $G$ contains 44 partition factors, comprising
28 $A$ factors and 16 $B$ factors. Each $S_4$ step contains 10 $A$ factors and
5 $B$ factors. The symmetric construction of $G$ and the retained negative
Suzuki stage are therefore explicit source operations.

For the chain, each $A$ term is a CX–RZ–CX circuit and each $B$ term is an RX.
The general Pauli generator additionally uses H and S/S-dagger basis changes
and a parity network. Every partition exponential is a product of the
declared Pauli rotations because that partition commutes internally. No dense
exponential or undeclared Hamiltonian oracle is inserted into a quantum gate.
Qiskit's rightmost Pauli-label letter is wire zero.

The default `Model(n, A, B)` generator accepts internally commuting rational
$A/B$ tables, including signed and overlapping support across the partitions.
This default refuses internally noncommuting tables and scalar identity terms;
duplicate labels require explicit coefficient aggregation by the caller.
The broader access implementation below requires an explicit backend choice.

### Opt-in inner S4 access for noncommuting partitions

The optional `s4-partitions` backend constructs a noncommuting partition's
exponential with an inner palindromic multi-term Strang/Suzuki formula, using
$R$ inner steps with $1\le R\le16$. Already commuting partitions retain exact
literal Pauli access. This changes the access implementation rather than
inserting an opaque exponential into the circuit.

For a partition with $K$ terms and per-term primitive costs $c_j$, one
noncommuting access call costs

$$C_{\rm access}=5R\left(2\sum_{j=1}^{K-1}c_j+c_K\right).$$

If its one-norm is $a$ and the requested outer call duration is
$\gamma\delta$, define $x=(7/3)a|\gamma\delta|/R$. When $x\le1$, its
replacement error is at most $R x^5/20$. The complete CPF4 word has
$15r+88$ access occurrences. Every approximate occurrence in both boundaries
and all Suzuki steps contributes to an added $E_{\rm access}$; its eligibility
conditions must hold before the total finite bound is accepted. The total
bound is the exact-access bound below plus $E_{\rm access}$, with casting
expanded over the actual emitted pulses. This construction does not assume
the paper's ideal small-perturbation improvement carries over unchanged.

The opt-in backend also represents an identity term with the literal pair
`U1(-theta); RZ(theta)` on wire zero, which equals
$e^{-i\theta/2}I$. Both primitives count and the exported circuit has zero
implicit global phase. A common exactly negated binary64 parameter supports
the source casting allowance; independent native synthesis errors of the two
gates still need separate accounting.

## Small complete circuit and numerical performance

The compact figure shows a separate illustration with
$n=2$, $\alpha=1/5$, $t=1/2$, $r=1$. Its blocks have literal decomposable
gate definitions for $G^{-1}$, $S_4$ and $G$. Opening the full diagram or QASM
reveals every primitive in those definitions.

```{figure} ../../assets/generated/simulation/general-cpf4/compact-complete-circuit.svg
:alt: Complete two-qubit CPF4 trial with resets, H and S preparation, a defined inverse corrector, one defined Suzuki step, a defined corrector and both measurements.
:width: 100%

The complete two-qubit trial has 279 literal actions. Each boundary expands
to 116 primitives and the S4 block to 40; the remaining seven actions are
resets, H/S preparation and measurement.
```

Download the [complete primitive diagram](../../assets/generated/simulation/general-cpf4/small-complete-circuit.svg),
its [PNG](../../assets/generated/simulation/general-cpf4/small-complete-circuit.png),
the [exact case record](../../assets/generated/simulation/general-cpf4/cases/case-36.json)
or its [complete QASM](../../assets/generated/simulation/general-cpf4/cases/case-36.qasm).
The [compact QASM](../../assets/generated/simulation/general-cpf4/compact-complete-circuit.qasm)
contains the literal gate definitions used by the inline drawing; its
independent roundtrip reset/output density discrepancy is
$1.60997\times10^{-15}$.
The observed operator error is $6.23153\times10^{-5}$, the observed $Z_0$
mean is 0.1671088345682576 and the exact-evolution reference is
0.1671553761744493. The absolute bias is $4.65416\times10^{-5}$. The universal
finite bound below is ineligible for this $r=1$ illustration, so its total
bound is null; these observations do not turn it into a certified workload.

The primary three-qubit workload is selected by the source bound at operator
error $1/200$, before using the measured numerical performance. The two
methods select different step counts.

| Method | Steps $r$ | Complete actions | Dependency depth | Observed operator error | Absolute $Z_0$ bias | Applicable total source bound |
|---|---:|---:|---:|---:|---:|---:|
| S4 | 8 | 611 | 524 | $9.77513\times10^{-8}$ | $1.15005\times10^{-8}$ | 0.00313481 |
| CPF4 | 31 | 2,768 | 2,387 | $1.08201\times10^{-10}$ | $3.04123\times10^{-12}$ | 0.00454101 |

The exact $Z_0$ reference is 0.16715385805966493; CPF4 gives
0.1671538580566237. These are ideal named-gate CPU comparisons. The
[S4 case](../../assets/generated/simulation/general-cpf4/cases/case-32.json)
and [CPF4 case](../../assets/generated/simulation/general-cpf4/cases/case-33.json)
retain all matrix entries, output probabilities, bounds and primitive ledgers.

At equal $r$ on this same $n=3$, $\alpha=1/5$, $t=1/2$ model, the saved rows are:

| Steps $r$ | S4 actions | S4 observed operator error | CPF4 actions | CPF4 observed operator error |
|---:|---:|---:|---:|---:|
| 1 | 86 | $4.57704\times10^{-4}$ | 518 | $6.58950\times10^{-4}$ |
| 2 | 161 | $2.58026\times10^{-5}$ | 593 | $2.39122\times10^{-5}$ |
| 4 | 311 | $1.57354\times10^{-6}$ | 743 | $6.55117\times10^{-7}$ |
| 8 | 611 | $9.77513\times10^{-8}$ | 1,043 | $2.78221\times10^{-8}$ |

CPF4 has a larger error at $r=1$ and improves this error at the other three
displayed values, while adding 432 actions at each fixed $r$. The conservative
selected workload also uses more actions than S4. The study therefore supplies
instance comparisons rather than a performance or cost guarantee.

```{figure} ../../assets/generated/simulation/general-cpf4/error-work.svg
:alt: Observed operator error versus repeated steps and complete actions for S4 and CPF4 at three perturbation scales.
:width: 100%

Frozen three-qubit comparisons at $\alpha=1,1/5,1/20$ and
$r=1,2,4,8$. Both the fixed-step and complete-action axes are shown.
```

### Executed noncommuting and scalar-phase controls

The eight additional cases use three two-wire access models and one
single-wire identity model. Pauli strings below follow the same wire order
as the code. The noncommuting models have $t=1/2$, $r=2$, $R=1$:

- **A only:** $A=IX/2+3IZ/4$, $B=ZX/5$.
- **B only:** $A=3ZX/4$, $B=IX/5+3IZ/10$.
- **Both:** $A=IX/2+3IZ/4$, $B=YI/5+ZZ/10$.

The identity model has $A=I/3$, $B=I/5$, $t=-1/4$, $r=2$. Its full
complex-column comparison retains the scalar phase. Every row below was
executed by the current source producer. The source bound's eligibility is
reported separately from the observed error.

| Model and record | Method | Complete actions | Depth | Observed operator error | Added access bound | Total source bound |
|---|---|---:|---:|---:|---:|---:|
| [A only](../../assets/generated/simulation/general-cpf4/cases/case-37.json) | S4 | 357 | 354 | $1.42054\times10^{-6}$ | $2.21907\times10^{-4}$ | 0.0435155 |
| [A only](../../assets/generated/simulation/general-cpf4/cases/case-38.json) | CPF4 | 1,357 | 1,354 | $6.86373\times10^{-7}$ | 0.577376 | null |
| [B only](../../assets/generated/simulation/general-cpf4/cases/case-39.json) | S4 | 257 | 254 | $2.12875\times10^{-6}$ | $3.63573\times10^{-5}$ | 0.0206490 |
| [B only](../../assets/generated/simulation/general-cpf4/cases/case-40.json) | CPF4 | 1,017 | 1,014 | $1.32448\times10^{-6}$ | $3.63573\times10^{-5}$ | null |
| [Both](../../assets/generated/simulation/general-cpf4/cases/case-41.json) | S4 | 957 | 854 | $6.42114\times10^{-7}$ | $2.24734\times10^{-4}$ | 0.0606533 |
| [Both](../../assets/generated/simulation/general-cpf4/cases/case-42.json) | CPF4 | 3,877 | 3,454 | $3.76163\times10^{-7}$ | 0.577379 | null |
| [Identity](../../assets/generated/simulation/general-cpf4/cases/case-43.json) | S4 | 64 | 64 | $4.44089\times10^{-16}$ | 0 | $9.10810\times10^{-6}$ |
| [Identity](../../assets/generated/simulation/general-cpf4/cases/case-44.json) | CPF4 | 240 | 240 | $4.25521\times10^{-15}$ | 0 | null |

The four null totals are ineligible at these fixed step counts; their small
observed errors do not supply the missing finite guarantee. The eligible S4
totals also do not meet the primary $1/200$ target in the noncommuting cases.
The [access index](../../assets/generated/simulation/general-cpf4/access-case-index.json)
retains the exact models, times and labels, and each case has a matching QASM
beside its record. The executed companion includes an independent step selection
and check for a bounded noncommuting example.

## Finite accuracy budget

Let $a=\sum_{P\in A}|a_P|$ and $b=\sum_{P\in B}|b_P|$, which are Pauli
coefficient upper bounds on the operator norms. Here $b$ includes $\alpha$.
Define

$$
x_s=\tfrac73(a+b)|\delta|,\qquad
x_g=(28a+\tfrac8{1000}b)|\delta|,\qquad
z=\tfrac8{1000}a^3b|\delta|^4.
$$

The implementation's conservative total operator bound, applicable when
$x_s,x_g\le1$, is

$$
E_U\le\frac{r x_s^5}{20}+2z+\frac{x_g^6}{120}+E_{\rm cast}.
$$

$E_{\rm cast}$ charges every binary64-angle conversion occurrence, including
both boundaries. The exact rational isolation interval for $\sqrt[3]4$
encloses the coefficient angles; the sum of their half-angle discrepancies
gives this conversion allowance. Named Clifford gates are ideal in this
bound. Floating simulator/reference arithmetic, synthesis, physical faults,
routing, factories, controller latency and the real-device sampling law are
excluded.

The matched S4 bound contains its splitting and conversion terms only and
requires $x_s\le1$; it has no corrector or $x_g$ eligibility condition.

This bound charges the corrector's distance from identity and the two
boundary tails. It deliberately does not assume that the ideal paper
corrector's cancellation provides a finite cost benefit for the emitted word.
The separately reported ideal-word approximation

$$\|G-e^{C_4}\|\le x_g^6/240+\tfrac32z^2$$

has the same eligibility premises and describes the exact algebraic word.
A comparison with emitted binary64 $G$ needs the single boundary's angle
conversion allowance as well. The complete-evolution bound above already
charges both boundaries' angle conversions.

For $Z_0$, an operator error $E_U$ permits an observable bias allowance
$2E_U$. Both selected workloads provision 11,778 independent complete trials
for statistical radius $3/100$ and ideal IID failure probability $1/100$.
The Hoeffding allowance uses
$M\ge2\log(200)/(3/100)^2$, with an exact source witness for
$\log(200)<53/10$. The requested mean accuracy is $1/20$; an additional
$1/100$ remains an unassigned physical/backend reserve. This is an ideal
IID work plan, with the readout assumptions stated explicitly
{cite:p}`opt_hoeffding1963`.

The readout API accepts a complete plan only if
$2E_U+3/100+1/100\le1/20$. Relaxing an operator-error input alone does not
relax the requested mean accuracy; a plan that exceeds this total budget is
rejected before allocating its complete-trial ledger.

The source also generated one actual seeded CPU population of 11,778 full
three-bit samples from the CPF4 case's ideal probabilities. Seed 731902 gives
sample mean 0.16505348955680083. Its
[retained record](../../assets/generated/simulation/general-cpf4/empirical-readout.json)
is software sampling, with no QPU data or PRNG/backend confidence certificate.

## End-to-end source resources and system-size scaling

With no gate merging and with zero-angle operations retained, the open chain
has the following complete CPF4 trial counts.

| Primitive | Source count |
|---|---:|
| RX | $(5r+32)n$ |
| RZ | $(10r+56)(n-1)$ |
| CX | $(20r+112)(n-1)$ |
| H / S | $n$ / $\lceil n/2\rceil$ |
| Reset / measurement | $n$ / $n$ |
| All complete-trial actions | $r(35n-30)+203n+\lceil n/2\rceil-168$ |

The matched S4 trial has
$r(35n-30)+3n+\lceil n/2\rceil$ complete actions. Both use the same known
input and readout. For the selected $n=3$, $r=31$ CPF4 trial, the counts are
561 RX, 732 RZ, 1,464 CX, three H, two S, three resets and three measurements.
Multiplying every complete trial by its repetitions gives the source workload:

| Workload | S4 | CPF4 |
|---|---:|---:|
| Independent complete trials | 11,778 | 11,778 |
| Total primitive actions | 7,196,358 | 32,601,504 |
| Total reset bits | 35,334 | 35,334 |
| Total readout bits | 35,334 | 35,334 |

For general supplied partitions with actual per-call primitive costs
$C_A,C_B$, the complete CPF4 trial has
$(10r+56)C_A+(5r+32)C_B+3n+\lceil n/2\rceil$ actions. The per-call costs
sum all declared Pauli support operations for exact commuting access, or use
the expanded inner-S4 formula above. Thus increasing Pauli support, term
count or inner refinement contributes explicitly alongside $n$ and $r$.

The [primary readout plans](../../assets/generated/simulation/general-cpf4/primary-readout-plans.json)
retain the exact allowances and counts. Physical space-time estimates are
null. Continuous rotations need synthesis, and a fault-tolerant schedule must
charge routing, code cycles, factories, initialization, measurement and
classical control. The surface-code baseline remains frozen for any later
comparison at the same task, accuracy, success and physical assumptions.
Raw actions and dependency depth do not supply physical qubits or runtime.

The generator is bounded by 32 data wires, 64 terms in each partition,
1,024 steps and 500,000 complete source actions. Rational term magnitudes are
at most four and $|t|\le2$; the chain constructor bounds $|\alpha|\le1$.
The dense/reference path is separate: at most three wires, 12,000 actions
and 4,000,000 reserved gate-array visits. Larger source files do not authorize
larger dense simulations.

The size catalogue below fixes $\alpha=1/5$, $t=1/2$ and first holds $r=4$.
Every displayed row is generation-only, including its two- and three-wire
entries.

| Wires $n$ | CPF4 actions at $r=4$ | CPF4 dependency depth |
|---:|---:|---:|
| 2 | 399 | 344 |
| 3 | 743 | 632 |
| 4 | 1,086 | 635 |
| 8 | 2,460 | 647 |
| 16 | 5,208 | 671 |
| 32 | 10,704 | 719 |

Selecting each method's steps anew for operator error $1/200$ gives a
different catalogue:

| Wires $n$ | S4 selected $r$ | S4 actions | CPF4 selected $r$ | CPF4 actions | CPF4 dependency depth |
|---:|---:|---:|---:|---:|---:|
| 2 | 4 | 167 | 16 | 879 | 764 |
| 3 | 8 | 611 | 31 | 2,768 | 2,387 |
| 4 | 12 | 1,334 | 46 | 5,706 | 3,365 |
| 8 | 32 | 8,028 | 107 | 28,210 | 7,342 |
| 16 | 82 | 43,516 | 230 | 124,988 | 15,361 |
| 32 | 200 | 218,112 | refused | — | — |

The 32-wire CPF4 selection is refused at the source-materialization cap.
There is no omitted accepted row or simulated large-system result. Download
the [size catalogue](../../assets/generated/simulation/general-cpf4/scaling.json),
its [CSV](../../assets/generated/simulation/general-cpf4/scaling.csv) and the
[32-wire fixed-$r$ source](../../assets/generated/simulation/general-cpf4/scaling/n32-cpf4-fixed.qasm).

```{include} ../../fragments/resources/cpf4.md
```

## Classical checks and formalization

The executed checks independently build full bit-basis Pauli matrices and
compare the primitive circuit with products of SciPy partition exponentials.
They compare all complex entries without phase alignment, then compare the
implemented evolution with the full Hamiltonian matrix exponential. A
density-matrix check starts from a maximally mixed input, executes actual
reset and preparation, and checks the resulting output density against the
prepared-state reference. The code separately retains every readout-bit
mapping and ideal probability.

Across the 45 current saved cases, the largest word/circuit entry residual is
$7.76733\times10^{-14}$ and the largest reset/preparation/output residual is
$7.36779\times10^{-15}$. Besides the 24 chain comparisons, the study retains
signed/zero-time and zero-$\alpha$ controls, both selected primary cases,
generic complex-Pauli controls, the separate two-wire illustration, and eight
noncommuting/scalar-phase cases. The earlier 37-case study and its original
24-test receipt are retained separately; the corresponding numerical values
remain unchanged in the current producer.
The [case index](../../assets/generated/simulation/general-cpf4/case-index.json)
and [free-word certificate](../../assets/generated/simulation/general-cpf4/free-word-certificate.json)
record these scopes.

Frozen missing-boundary and wrong-sign controls on the declared three-wire
model yield operator contrasts $3.10060\times10^{-6}$ and
$6.20121\times10^{-6}$ respectively. The repeated-boundary cancellation
entry residual is $3.26526\times10^{-15}$. The
[control record](../../assets/generated/simulation/general-cpf4/negative-boundary-controls.json)
retains the parameters. These are numerical controls for the stated model.

No Lean or Rocq proof is supplied. The exact cubic-field/free-word check is
an executed algebraic certificate for the supplied words; it does not prove
all compiler, floating backend, native synthesis or hardware behavior.

## Code, notebooks and reproducibility

The original MIT-licensed implementation uses Python 3.12.14 and the existing
locked environment: Qiskit 2.6.2 (Apache-2.0), NumPy 2.5.4 (BSD-3-Clause),
SciPy 1.18.1 (BSD-3-Clause) and Matplotlib 3.11.2 (Matplotlib license)
{cite:p}`sim_qiskit_262,opt_numpy254,sim_scipy_1181,opt_matplotlib3112`.
These packages construct, check or draw the circuit; the corrector compiler
and explanation are original project code.

The [source module](../../assets/generated/simulation/general-cpf4/source/cpf4.py),
[producer](../../assets/generated/simulation/general-cpf4/source/generate_cpf4.py),
[original tests](../../assets/generated/simulation/general-cpf4/source/test_cpf4.py),
[partition-access tests](../../assets/generated/simulation/general-cpf4/source/test_access.py),
[CLI tests](../../assets/generated/simulation/general-cpf4/source/test_cli.py) and
[executed companion notebook](../../notebooks/current/simulation_general_cpf4.ipynb)
provide separate reusable artifacts. The retained producer study has a
source-hash closure and its own execution receipt. The companion's nine-cell
kernel run is recorded in the
[notebook execution profile](../../reproducibility/release-notebook-profiles.json).
The [original source notebook](../../notebooks/simulation_general_cpf4.ipynb)
remains available as an unchanged retained download.

From the extracted packet root, write each producer run into a fresh sibling
directory so the closed packet keeps its authenticated file set:

```bash
python -B -m pytest -q -p no:cacheprovider -c source/pytest.ini source/test_cpf4.py source/test_access.py source/test_cli.py
python -B source/generate_cpf4.py --output ../fresh-small-study
python -B source/generate_cpf4.py --source-only --n 32 --alpha 1/5 --time 1/2 --steps 4 --method cpf4 --output ../fresh-source-n32
python -B source/generate_cpf4.py --source-only --model-json source/general-model.json --time 1/4 --steps 2 --output ../fresh-general-source
```

The first producer runs the declared small study and generation catalogue.
The second exports a 32-wire complete source without dense simulation; the
third exports the explicitly supplied general Pauli model. The
[model JSON](../../assets/generated/simulation/general-cpf4/source/general-model.json)
declares its backend and inner steps. All require the pinned runtime and
write no physical estimate. The
[saved summary](../../assets/generated/simulation/general-cpf4/summary.json)
states CPU device, environment, numerical precision and source identities;
publication checks authenticate the packaged source and retained records
separately from a fresh execution.

The [closed packet](../../assets/generated/simulation/general-cpf4/packet.zip)
includes the source, records, figures, notebook and credits. Its
[manifest](../../assets/generated/simulation/general-cpf4/packet-manifest.json)
authenticates the payload; the separate
[release record](../../assets/generated/simulation/general-cpf4-release.json)
pins the manifest and ZIP without creating a hash cycle inside the packet.

## References

```{bibliography}
:filter: docname in docnames
```

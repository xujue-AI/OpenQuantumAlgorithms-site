---
title: "Phase estimation with Hamiltonian access"
description: "Actual Hamiltonian access, complete retained-target energy outputs and source-error accounting."
downloads:
  - file: ../../notebooks/hamiltonian_qpe_full_output.ipynb
    title: "Full retained-target output reader and replay"
  - file: ../../assets/generated/hamiltonian-qpe-full-output-20261118/README.md
    title: "Reproducible full Hamiltonian-QPE packet"
  - file: ../../assets/generated/hamiltonian-qpe-full-output-20261118/reports/two-spin-exact/complete-workload.qasm
    title: "Complete six-bit two-spin source"
  - file: ../../assets/generated/qpe-application-tiny/kernel.qasm
    title: "Three-wire controlled Hamiltonian circuit"
  - file: ../../assets/generated/qpe-application-tiny/checks.json
    title: "All 15 saved tiny checks"
  - file: ../../assets/generated/qpe-application-tiny/src/openquantum/application_qpe_tiny.py
    title: "Original circuit generators"
  - file: ../../assets/generated/qpe-application-tiny/src/openquantum/application_qpe_tiny_reference.py
    title: "Independent mathematical references"
  - file: ../../assets/generated/qpe-application-tiny/scripts/check_qpe_application_tiny.py
    title: "Exact recorded checker source"
  - file: ../../assets/generated/qpe-application-tiny/requirements-lock.txt
    title: "Pinned Python dependencies"
---

## Motivation and intuition

An energy becomes a phase through Hamiltonian evolution. A useful QPE example
must construct that controlled evolution and specify the input state, because
the phase distribution depends on both {cite:p}`prim_qpe_1998,energy_eigenvalues_1999`.
This companion replaces the known phase-gate example with an explicit
noncommuting two-spin Hamiltonian. It also shows why keeping the target between
measurements and preparing it afresh produce different joint records.

:::{note} Preserved tiny-study scope
The preserved study checks a full controlled three-wire kernel, two-bit/two-round
QPE instruments and six fresh interference experiments. Its **15 tiny ideal
circuit/instrument cases** passed numerical reference checks. That tiny study
alone supplies no ground-energy output or confidence experiment, compiled
rotation sequence, physical estimate or formal proof. The full fixed-instance
energy output is checked separately in the [complete companion](#hamiltonian-qpe-full-output). The model is analytically solvable and is a
correctness example, with no application-advantage or chemical-accuracy claim.
:::

The [randomized-access companion](randomized-hamiltonian-access.md) constructs signed Pauli sequences and two freshly prepared X/Y experiments per sample. It estimates spectral thresholds through an importance-weighted classical filter; its input, confidence and repetition contract is separate from the retained-target law below.

## Fundamental model and phase convention

With $\hbar=1$, use

$$H=-Z_0-Z_1+\tfrac14X_0X_1,\qquad |\psi_{\rm in}\rangle=|00\rangle.$$

The input circuits actually reset both data wires. They load no ground
eigenvector. Data index is $q_0+2q_1$. The even and odd blocks in bases
$(00,11)$ and $(01,10)$ are

$$H_{\rm even}=\begin{pmatrix}-2&1/4\\1/4&2\end{pmatrix},\qquad
H_{\rm odd}=\begin{pmatrix}0&1/4\\1/4&0\end{pmatrix}.$$

Writing $R=\sqrt{65}/4$, the spectrum is $(-R,-1/4,1/4,R)$. The reset input's
ground weight is $w_0=(1+8/\sqrt{65})/2$; its remaining weight is
$q=1-w_0<1/256$. This two-spin overlap does not establish the overlap of a
larger Hamiltonian family.

All circuits use $\tau_0=\pi/3$, reference energy 3 and spectral width 6:

$$U=e^{i3\tau_0}e^{-iH\tau_0}=-e^{-iH\tau_0},\qquad
\phi(E)=\frac{3-E}{6},\qquad E=3-6\phi.$$

The eigenphases lie inside $[1/8,7/8]$. The scalar minus sign becomes an
essential **Z on the phase control**. Dropping it changes the decoded ground
energy by three energy units. The full controlled comparison retains that
phase and performs no global-phase fit.

## Actual controlled evolution and small circuit

A CX from data wire 0 to data wire 1 stores parity and transforms H into
$-(1+Z_p)Z_d+X_d/4$. Set $\theta=\arctan(1/8)$. Chronological even-sector gates
$R_Y(\theta),R_Z(-2R\tau_0),R_Y(-\theta)$ implement its evolution; the odd sector
uses $H,R_Z(\tau_0/2),H$. Each selected rotation is controlled by the phase bit
and parity, using four quarter-angle rotations and four CX gates. An X pair
opens the even-parity control; the parity transformation is undone.

The [actual kernel](../../assets/generated/qpe-application-tiny/kernel.qasm)
contains **16 rotations +18 CX +2 H +2 X +1 Z =39 primitive instructions**.
Its wires are phase control `q[0]`, data 0 `q[1]` and data 1 `q[2]`.

![All 39 recorded gates on phase-control q0 and data q1/q2, in four ordered panels](../../assets/figures/qpe-application-tiny-kernel.svg)

The figure shows every literal gate in recorded order. Read each panel left
to right, then continue downward. Signed angle aliases match the
[full QASM export](../../assets/generated/qpe-application-tiny/kernel.qasm);
the final control Z is shown individually. This coherent kernel includes no
reset or readout; those appear in the complete trial circuits below.

The following is the recorded three-wire circuit source; rotations are unsynthesized.

```qasm
OPENQASM 3.0;
include "stdgates.inc";
qubit[3] q;
cx q[1], q[2];
x q[2];
ry(0.03108874863669036) q[1];
cx q[2], q[1];
ry(-0.03108874863669036) q[1];
cx q[0], q[1];
ry(0.03108874863669036) q[1];
cx q[2], q[1];
ry(-0.03108874863669036) q[1];
cx q[0], q[1];
rz(-1.0553470713917545) q[1];
cx q[2], q[1];
rz(1.0553470713917545) q[1];
cx q[0], q[1];
rz(-1.0553470713917545) q[1];
cx q[2], q[1];
rz(1.0553470713917545) q[1];
cx q[0], q[1];
ry(-0.03108874863669036) q[1];
cx q[2], q[1];
ry(0.03108874863669036) q[1];
cx q[0], q[1];
ry(-0.03108874863669036) q[1];
cx q[2], q[1];
ry(0.03108874863669036) q[1];
cx q[0], q[1];
x q[2];
h q[1];
rz(pi/24) q[1];
cx q[2], q[1];
rz(-pi/24) q[1];
cx q[0], q[1];
rz(pi/24) q[1];
cx q[2], q[1];
rz(-pi/24) q[1];
cx q[0], q[1];
h q[1];
cx q[1], q[2];
z q[0];
```

Every power calls this entire base kernel literally. Direct longer-time block
formulas appear only in the independent reference. The construction uses this
special two-spin structure; it is not generic Hamiltonian fast-forwarding.

## Retained targets, feedback and fresh experiments

Let $P_j(y)$ be the two-bit QPE word law for eigencomponent j. Two rounds on
one retained target have

$$J(y_0,y_1)=\sum_j w_jP_j(y_0)P_j(y_1).$$

The latent eigenvalue is common to the rounds. Resetting the target between
rounds instead gives $J_{\rm fresh}(y_0,y_1)=p(y_0)p(y_1)$ with
$p(y)=\sum_jw_jP_j(y)$. The saved target-reset negative exposes this difference;
repeated rounds are not independent fresh draws from the marginal mixture.

The deferred six-wire circuit, four-wire clock-reuse circuit and three-wire
feedback circuit implement the same retained law. Feedback measures $U^2$
first as the low bit, applies $S^\dagger$ if that bit is one, and then measures
the $U^1$ high bit {cite:p}`prim_semiclassical_1996`. History restarts for the
next word; the data stay retained. All four joint outputs store 16 probabilities
in order $y_0+4y_1$, where $y_0=c_0+2c_1$ and $y_1=c_2+2c_3$.

Fresh Hadamard experiments reset all three wires for each trial and measure
cosine/sine fringes at powers 1, 2 and 4. Their signal is
$\langle00|U^k|00\rangle$, a spectral mixture. Its probability difference from
the ground-component fringe is at most q. The six checked fringes fit this
tiny-model contamination diagnostic; arbitrary mixed inputs need another
certificate before using [bounded-bias robust inference](robust.md).

## Recorded results and classical verification

The [complete saved checks](../../assets/generated/qpe-application-tiny/checks.json)
retain all 15 cases. Independent original-basis block matrices check the full
8-by-8 controlled operator, including control-zero identity and the odd sector
that has zero weight in the reset input. Unnormalized density maps evaluate
actual resets, readouts and conditional gates.

The fresh circuits give the following zero-outcome probabilities, rounded for
display. They are ideal circuit/projection results; no shots were sampled.

| Literal power k | Cosine Pr(0) | Sine Pr(0) |
|---:|---:|---:|
| 1 | 0.757024172428 | 0.074431262238 |
| 2 | 0.264245700849 | 0.062474189462 |
| 4 | 0.222320358274 | 0.912594363296 |

| Checked comparison | Largest recorded entry/probability error |
|---|---:|
| Full controlled powers 1, 2 and 4 | $2.4432\times10^{-15}$ |
| Four joint instruments against their respective laws | $3.3307\times10^{-16}$ |
| Six fresh zero-outcome probabilities | $2.2204\times10^{-16}$ |

All are inside the declared numerical-entry tolerance $2\times10^{-12}$.
The [missing-Z negative](../../assets/generated/qpe-application-tiny/kernel-without-reference-z.qasm)
changes a full-operator entry by about 1.989. The
[missing-odd-evolution negative](../../assets/generated/qpe-application-tiny/kernel-without-odd-evolution.qasm)
changes the odd block by about 0.2588 while preserving the even block. The
retained/reprepared joint laws differ by about 0.0015319. These controls exercise
errors that an input-only evolution check could miss.

The checked domain stops at **6 quantum wires, 16 records and power 4**, with
density dimension at most 64. The largest recorded validation count is 1248
applications under the 10000-per-case cap. That validator counter charges
every retained record, explicit ket-column traversal, reset Kraus map,
measurement projection and feedback predicate; it measures verification work,
separately from the algorithm's source instructions below.

## End-to-end accounting and planned fault tolerance

Every joint circuit uses six literal controlled base calls. Its complete source
includes the actual preparation/reset and readout instructions:

| Reduced source | Quantum wires | Unitary instructions, upper bound | Resets | Readouts | Feedback decisions |
|---|---:|---:|---:|---:|---:|
| [Deferred clocks](../../assets/generated/qpe-application-tiny/retained-deferred.qasm) | 6 | 258 | 6 | 4 | 0 |
| [Reused clocks](../../assets/generated/qpe-application-tiny/retained-reused.qasm) | 4 | 258 | 6 | 4 | 0 |
| [Feedback](../../assets/generated/qpe-application-tiny/feedback.qasm) | 3 | 244 | 6 | 4 | 2 |
| [Reprepared negative](../../assets/generated/qpe-application-tiny/retained-reprepared.qasm) | 4 | 258 | 8 | 4 | 0 |

Feedback counts both possible corrections in its source upper envelope. A
fresh cosine trial uses $39k+6$ source instructions, including three resets
and one readout; the sine trial adds one $S^\dagger$. These are source counts,
with continuous rotations. They are not T counts, physical cycles or a matched
fault-tolerant comparison.

For supplied n-wire access of cost $C_U^{(c)}(n)$, R retained QPE rounds require
$R(2^m-1)C_U^{(c)}(n)+O(Rm^2)$ gate work, plus preparation, resets and readout.
Deferred/reused/feedback clock widths are respectively $n+Rm$, $n+m$ and $n+1$.
Fresh experiments additionally charge every preparation and shot. This
two-spin study provides no validated scaling in n or general-Hamiltonian
generator. Larger access, overlap, alias windows and confidence must be supplied
for each family.

The [complete six-bit/41-round/two-group companion](#hamiltonian-qpe-full-output)
now supplies full fixed-instance energy-output laws, exact source arithmetic
and complete source counts. Synthesis, storage/controller latency, physical
faults, routing and factory availability still require joined pricing before
an end-to-end physical claim. The surface-code baseline is unchanged. No Lean
or other formal theorem has been reproduced for this implementation.

```{include} ../../fragments/resources/20261125/qpe-energy-hamiltonian-access.md
```

## Sources, reproducibility and evidence limits
The [public packet](../../assets/generated/qpe-application-tiny/README.md) supplies
the exact circuit/reference/checker sources, all 14 saved payloads, license,
lock and filename/hash joins. Original MIT code uses Qiskit **2.6.2**
(Apache-2.0) and NumPy **2.5.4** (BSD-3-Clause) {cite:p}`prim_qiskit_2_6_2`.
The independent references use block formulas and finite Fourier sums rather
than importing the circuit constructor. The packet README documents a manual
reproduction recipe using the exact checker and a fresh output directory. That
recipe was not executed during this projection; a replay notebook remains planned.

The saved checks SHA-256 is
`584640ed31039646b0764d5f325129f31371d7877b40915b73ff686bfbcca0b3`.
Raw files preserve authoring-era `private`/`unexecuted` wording, including
embedded `source.scope` labels. Those historical labels are not the status of
the completed tiny check and have not been silently rewritten. All saved final
record probabilities are nonzero: complete records are demonstrated here,
while exact-zero final-branch preservation remains a structural source property.
Numerical agreement of the preserved tiny checks supplies fixed-instance
evidence. The complete companion below adds full output and conditional
source-confidence analysis; synthesis, physical resources and formal
verification remain separate requirements.

(hamiltonian-qpe-full-output)=
## From a phase measurement to a complete energy output

A phase word estimates an eigenphase, but the prepared target can contain
several energy components. Repeating measurements on one retained target
reduces phase-readout outliers conditional on its energy component. Preparing
a second independent target gives another chance to reach the ground
component. These two repetitions have different roles
{cite:p}`prim_qpe_1998,energy_eigenvalues_1999`.

The original 15 tiny checks, their two-bit/two-round instruments and all
39-gate kernel downloads above remain a separate preserved study. The new
companion evaluates the complete **six-bit, 41-round, two-group** output for
that same noncommuting two-spin Hamiltonian and for the actual four-wire H₂
Pauli/Hartree–Fock construction described in
[ground-energy output](../energy-estimation/pauli-ground-output.md).

:::{note} Scope of the full companion
Both full quantum sources contain actual controlled evolution, preparation,
clock resets and all 492 phase readouts. The classical companion performs
median/min energy recovery. The saved study replays
all 82 rounds through cached matrices of the actual gate definitions and
retained-target Kraus maps. It does not execute every primitive in the full
source, enumerate the $2^{492}$ raw records, run a notebook kernel, synthesize
Clifford+T words or perform a physical estimate. It returns an energy, not a
prepared or certified ground state. The small examples are classically easy;
no application advantage is claimed.
:::

### The sign of the energy decoder matters

For the two-spin access already constructed above,

$$U=-e^{-iH\pi/3},\qquad E(y)=3-6y/64.$$

For H₂, write $H=\sum_jc_jP_j$ and $c_I$ for its identity coefficient.
The new fixed task uses the admitted outward-rounded binary64 norm bound
$\beta\ge\sum_{P_j\ne I}|c_j|$, interpreted as an exact dyadic rational in
the decoder. The fixed encoding uses
$E_s=c_I-2\beta$, $W=4\beta$ and

$$U=e^{2\pi i(H-E_sI)/W},\qquad E(y)=E_s+Wy/64.$$

Each group retains its target through 41 words. Take the median word within
each group, decode both medians into energy, then take the minimum energy.
The shared decoder therefore takes the **maximum phase median** for the
two-spin model and the **minimum phase median** for H₂. Applying phase MIN to
both models changes the two-spin output law; the saved negative records a
failure mass about $7.7072\times10^{-3}$ instead of $1.4908\times10^{-5}$.

The H₂ decoder uses the exact intended $c_I-2\beta$ from the fixed input.
The source control gate uses a rounded binary64 shift; their small difference
is explicitly charged in the access-normalization bound. Decimal display
roundoff is separate from exact-fraction recovery.

### Retained joint records and the median law

Let $P_j(y)$ be a one-round phase-word law for an eigencomponent of the
access unitary, and let $w_j$ be its weight in the actual prepared input.
One retained group has

$$J(y_1,\ldots,y_R)=\sum_jw_j\prod_{r=1}^{R}P_j(y_r).$$

Repreparing the target before every word instead gives the product of mixed
marginals. The new study preserves this negative alongside the complete
retained law. Its sampler updates the target after each readout; it does not
first draw a latent eigenstate and then generate independent words.

Writing $F_j(y)=\sum_{z\le y}P_j(z)$ and $R=41$, the group-median CDF is

$$G(y)=\sum_jw_j\sum_{\ell=21}^{41}{41\choose\ell}
F_j(y)^\ell[1-F_j(y)]^{41-\ell}.$$

For two independent groups, phase MAX has CDF $G(y)^2$ and phase MIN has CDF
$1-[1-G(y)]^2$. Differences of these CDFs give all 64 possible final words.
This evaluates the complete nominal output law without listing every raw
transcript. The nominal law uses the source unitary; the confidence bound
below uses true-H overlap and a whole-workload access comparison.

### Small circuit, full source and saved results

The three-wire 39-gate figure above remains the literal small access demo.
Every power in the new
[complete two-spin source](../../assets/generated/hamiltonian-qpe-full-output-20261118/reports/two-spin-exact/complete-workload.qasm)
calls that complete kernel repeatedly. The H₂ source instead defines actual
termwise Pauli rotations, including basis changes, parity accumulation,
conditional central rotations and uncomputation. Its fixed 33-step symmetric
product formula has no dense evolution or ground-eigenvector gate.

| Full saved case | Group phase medians | Decoded energy | Independent true-H ground energy | Computed nominal failure mass |
| --- | --- | ---: | ---: | ---: |
| Two-spin model, seed `20261119` | 53, 53; phase MAX | −1.96875 | −2.0155644371 | $1.4908\times10^{-5}$ |
| H₂, seed `20261118` | 23, 23; phase MIN | −1.1562313825 Ha | −1.1373060358 Ha | $1.5479\times10^{-4}$ |

The seeds are reproducible integer labels. The two-spin tolerance is
$6/64=0.09375$ model units. H₂ uses $W/64$ plus a separate decoder-roundoff
ceiling, rounded upward to $0.11840582182610393$ Ha. This is not chemical
accuracy; a 1 mHa grid for the same H₂ width requires at least 13 phase bits.
The [new notebook](../../notebooks/hamiltonian_qpe_full_output.ipynb) is a
saved-packet reader and bounded replay companion; its kernel execution is
still planned.

### End-to-end accounting and fault-tolerance boundary

The full workload contains
$Q=KR(2^m-1)=2\cdot41\cdot63=5166$ controlled base calls and 82 inverse QFTs.
All readouts, failed/outlier words and independent preparations are charged.

| Source quantity | Two-spin model | H₂, order two, 33 steps |
| --- | ---: | ---: |
| Recycled live quantum wires | 8 | 10 |
| Stored classical bits | 492 | 492 |
| Target resets / clock resets | 4 / 492 | 8 / 492 |
| Phase readouts | 492 | 492 |
| Total primitive source operations | 210,334 | 46,730,172 |

These are exact expansions of actual gate definitions, not T counts or
physical cycles. Compact definitions avoid materializing every repeat.
Source generation, primitive flattening and simulation have separate limits.
For a supplied n-wire controlled access of cost $C_U^{(c)}(n)$ and explicit
preparation cost $C_{\rm prep}(n)$, recycled width is $n+m$ and source work is

$$KR[(2^m-1)C_U^{(c)}(n)+O(m^2)]+KC_{\rm prep}(n),$$

plus $Kn+KRm$ resets, $KRm$ measurements, record storage and classical
recovery. For Pauli product formulas,
$C_U^{(c)}=O(r\sum_j\operatorname{support}(P_j))$. At fixed absolute error,
$m$ grows with $W(n)$; $K$ depends on true-H overlap and $R$ on the desired
median tail. The general generator requires explicit Pauli data, primitive
preparation and error/overlap promises. It does not certify arbitrary input
preparation or binary64 phase windows at all sizes.

With exact-H ground weight at least $w$, use the conservative one-round
success $p_0=4/5<8/\pi^2$. The direct two-neighbour phase lemma, Theorem 11 of
{cite:p}`prim_amplitude_2002`, requires
$M=2^m>2$ and a window preventing circular bins from wrapping in the linear
energy decoder. Put

$$b_R=\sum_{j=(R+1)/2}^{R}{R\choose j}(1-p_0)^jp_0^{R-j}.$$

If each actual controlled base is within $\eta$ of its ideal true-H access
and each Fourier round within $\eta_F$, a channel-hybrid bound gives

$$F\le(1-w)^K+Kb_R+Q\eta+KR\eta_F+K\eta_{\rm prep}
+\delta_{\rm synth}+\delta_{\rm phys}+\delta_{\rm ctrl}.$$

The fixed source arithmetic gives conditional nominal bounds of approximately
$3.1979\times10^{-5}$ for the two-spin model and $0.07637365$ for H₂.
No historical numeric two-spin failure target was found; the achieved bound
is reported without inventing one. H₂'s proposed 0.1 total ceiling reserves
0.01 for synthesis and 0.01 for physical errors; those are planned budgets,
not measured or certified hardware failures.

The surface-code baseline remains frozen. Full synthesis, routed scheduling,
factories, reset/readout faults and controller latency must be admitted and
priced at the same energy/success task before a physical comparison.

### Classical verification and formalization

Cached matrices of the actual unique primitive steps and Fourier gates yield
$K_y=M^{-1/2}\sum_{k=0}^{M-1}F_{yk}V^k$. The CPU replay applies
$K_y|\psi\rangle$, records its Born probability and retains the normalized
conditional target. Classical matrix powers accelerate this reference engine
only; the quantum source still contains every literal call. Source/independent
record probabilities and conditional densities are checked for both complete
41-word records.

The original tiny checks and all historical H₂/phase exports keep their
original source identities. Exact rational certificates cover the fixed
input and source arithmetic; they are not a reproduced Lean algorithm proof.
The [portable certificate replay](../../assets/generated/hamiltonian-qpe-full-output-20261118/code/replay_certificates.py)
uses a bounded 16-by-16 NumPy reference for the fixed contract and
standard-library exact rationals for the other certificate computations.
The recorded certificate replay regenerates angle, source-correspondence and
overlap certificate bytes exactly; the fixed-contract dictionary agrees
except for measured `elapsed_seconds`. The corrected v3 study remains
scientific provenance, while the notebook pins the final public reports with
their explicit numerical-reference acceptance fields.
Notebook execution, full book/site checks, native/physical pricing and public
deployment remain separate gates.

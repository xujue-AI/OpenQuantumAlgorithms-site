---
title: "Structured controlled Dyson access with reversible clocks"
description: "Checked finite factor-register construction with explicit preparation, stable clock sorting, phase-correct control and a return-amplitude consumer, with separate source-only scaling and unsampled-trial costs."
downloads:
  - file: ../../notebooks/simulation_interaction_dyson_structured_saved.ipynb
    title: "Saved-evidence notebook"
  - file: ../../scripts/reproduce_structured_dyson_replay_portable.py
    title: "Portable bounded numerical replay"
  - file: ../../scripts/reproduce_structured_dyson_portable.py
    title: "Portable temporary-layout adapter"
  - file: ../../scripts/reproduce_structured_dyson.py
    title: "Bounded public reproduction runner"
  - file: ../../assets/generated/simulation/interaction-dyson-structured-reproduction-v1/source.qasm
    title: "49-wire generated source (not simulated)"
---

:::{warning} Checked finite scopes; selected saved companion is separate

Historical results recorded November 19, 2026. The current source is
`febca4cbe328817c5d2b85b46f1ee8a3611e2a0e`: 27 captured files / 413,049 bytes,
bound by SHA256
`3d5a896eec4dee559771cd022ef7e0140f8e2c44565bacfb72602ccdff982cb2`.
Its bounded source preflight, six-module 149-test invocation, complete primary
and scaling producers, and both independent saved checks completed. Five
primary algorithm-plus-actual-angle budgets meet the stated ideal-native 1/100
request. Four known-zero Re/Im consumer diagnostics use the same retained
workspace at p=1 or p=2. Thirteen scaling rows are source generation and costing
only; they have no numerical evolution acceptance. All trials remain unsampled.
The preflight-only and test/pre-producer drafts are preserved separately.

The output contract starts with **zero logical selectors and zero trace/helper
work**, with arbitrary data and external control, including data entangled
with a reference. Every output row and leakage sector is retained. This is
approximate coherent access, not an exact clean-output unitary or a heralded
unknown-state preparation. Arbitrary-rotation synthesis, floating-backend
error, physical faults/resources, sampled confidence, a full QPE consumer
and generic Low–Wiebe optimality remain unproved or unimplemented. The
historical enumerated Dyson results and spent invocations are separate evidence.
:::

## Why factor registers change the access construction

Interaction-picture simulation separates an easily evolved A from a residual
B whose interaction-picture terms depend on time. The oracle still has to
load the residual coefficients, encode time, order the selected operations,
retain their signs and apply the laboratory-frame boundary. Those operations
are part of the circuit, rather than free query symbols
{cite:p}`dyson_reusable_low_wiebe_v2,dyson_reusable_kieferova2019`.

The separately documented enumerated finite construction loaded an explicit table of sorted words.
Here a degree register and independent time/term slots supply the same finite
midpoint polynomial without materializing that word table. A reversible stable
sort orders only the active prefix; binary clock bits control the actual fast
rotations. A polynomial-size logical reflection uses clean reusable AND work.
The controlled body retains its selected-branch phase and a complete inverse.
A concrete Hadamard instrument consumes that already controlled body.

“Structured” describes the implemented factor-table and reversible-clock
source baseline. It does not claim the compressed-space, strict-distinct-clock
theorem or optimal query complexity of Low–Wiebe. Nor does it reproduce the
stochastic hybrid protocols in Rajput–Roggero–Wiebe. The local construction is
original; no paper text, figure or upstream Dyson implementation is copied.

| Construction | Clock/access choice | Evidence boundary |
|---|---|---|
| Sealed enumerated midpoint predecessor | Explicit sorted repeated-time word table; retained-loop coefficient loading and OAA | Its own accepted finite source/angle/numerical receipts; separate from this source |
| This structured successor | Product degree/time/term preparation; stable prefix sort; bitwise clock rotations; exact discrete compute/uncompute | Five finite ideal-native budgets, four bounded fringe diagnostics and independent saved checks; scaling stays generation-only |
| Compressed/distinct-clock methods | Their specified time oracles, collision treatment and low-space constructions | Primary algorithm theorems; no implementation or constant transfer here |
| Stochastic hybrid methods | Channel-oriented randomization and their stated oracle assumptions | A channel guarantee supplies no controlled-unitary relative-phase certificate |

## Exact input and output task

The implemented family is

$$
H=A+B,\qquad A=\omega\sum_{x=0}^{n-1}Z_x,\qquad
B=g\sum_{x=0}^{n-1}X_x+J\sum_{x=0}^{n-2}X_xX_{x+1}.
$$

The coefficient J is named `edge` in the API. Intended coefficients and total
time T are exact integers or `Fraction` values. Zero residual terms are omitted;
general supplied Pauli lists, arbitrary A or time-dependent external oracles
are not implemented. Binary64 gate parameters remain a separate realization
of this exact Hamiltonian, not a replacement input definition.

Write the remaining signed terms as $B=\sum_{\ell=0}^{L-1}b_\ell P_\ell$, and

$$
\lambda=\sum_\ell|b_\ell|=n|g|+(n-1)|J|,\qquad
\mu=2|\omega|\,[n|g|+2(n-1)|J|].
$$

For r segments, let $\tau=T/r$, require $M=2^q$, set $h=\tau/M$ and use local
midpoints $t_j=(j+1/2)h$. Every segment repeats these local clock values and
appends its own laboratory-frame $e^{-iA\tau}$ boundary. The target is
$e^{-iHT}$, with a complete zero-workspace input-isometry request of 1/100.
The source-angle allocation is 1/1000 **inside** that request.

Data occupy low wires. They are followed by the degree register, K clock
registers, K term registers, persistent sort decisions and reusable helpers.
The external control, when present, is highest. Bits within each register are
low to high. The canonical layout records every role and clean input column;
no unverified contiguous slice supplies the controller branches.

Let E denote all logical degree/time/term selectors and C all sort traces and
helpers. The embedding $\mathcal J$ starts E and C at zero. Logical E need not stay zero
after an approximate access, and no E reset occurs between segments or consumer
calls. The intended component contract preserves C=0; source and numerical
checks must separately establish its phase and work-return premises.

## Product PREPARE, including both real pads

For $a=\lambda\tau$, define $s_K=\sum_{k=0}^{K}a^k/k!$ and refuse $s_K>2$.
The degree register has physical codes $0,\ldots,K$, a positive identity pad,
a negative identity pad and, if needed, zero-probability spare binary codes.
Its exact probabilities are

$$
p_k=\frac{a^k}{2k!},\qquad p_+=p_-=\frac{2-s_K}{4}.
$$

Both pads remain distinct even when their probability is zero. Their +I and −I
actions cancel, while the positive LCU coefficient mass is two. A spare degree
code has SELECT identity on the clean-C invariant space; it is not the real
negative pad or an arbitrary-dirty-helper identity promise.

PREPARE loads **all K** clock registers with H gates and **all K** term
registers with probabilities $|b_\ell|/\lambda$, unconditionally. The inactive
K−k factors and every factor in a pad branch sum to probability one. There is
no term register when L=1. A non-power-of-two M needs a different loader and
is refused by this source; the H-only clock contract is not extended by naming
a general clock size.

The degree and term loaders are complete high-to-low binary-tree unitaries.
For each prefix, the source computes its mask into a clean flag, applies the
actual controlled RY and emits the literal inverse predicate. With exact left
and right masses $m_L,m_R$, its intended RY half-angle components are

$$
\cos(\theta/2)=\sqrt{m_L/(m_L+m_R)},\qquad
\sin(\theta/2)=\sqrt{m_R/(m_L+m_R)}.
$$

A zero-mass subtree has the explicit identity completion. Its emitted zero
angle and controlled-loop gates remain in the count. The inverse loader reverses
the actual stream and negates its emitted angles; it does not regenerate an
independent approximate loader. This specifies both columns and every occupied
logical input, rather than only a prepared first column
{cite:p}`dyson_reusable_uniform_rotations2005`.

For $d=\lceil\log_2(K+3)\rceil$ and $\ell=\lceil\log_2L\rceil$, the authored
prefix-AND baseline has

$$
G_P=O((K+3)d+KL\ell+Kq).
$$

The current prefix-mass implementation scans the padded factor table at each
node. A conservative exact-rational preprocessing bound is
$O((K+3)^2+KL^2)$ operations before bit complexity. It is not an implemented
optimized mass loader. No $L^K$ or $M^K$ table is created by source generation;
the separately bounded independent reference may enumerate its tiny logical
space as a classical answer.

## Stable clock sorting and equal-time weights

SELECT sorts only the first k clock/term pairs. Sorting all K clocks and then
using their first k entries would change the sampled clocks. Pads and spare
degree codes activate no physical slot or comparator.

The actual finite source emits adjacent pairs with `end=K-1,...,1` and
`left=0,...,end-1`. Pair `(left,left+1)` is enabled by explicit membership in
physical degrees $k\ge\mathrm{left}+2$; this is not a raw threshold that also
admits pad codes. K is currently capped at two. A strict unsigned comparison
records whether the left clock exceeds the right and swaps the complete
clock **and associated term label**. Equal clocks are not swapped, so their
original term order is stable.

There are $K(K-1)/2$ decision bits when a nontrivial clock sort is needed. M=1
has no clock wires or sorting. One-bit greater-than uses an exact CCX and a
right-bit X mask. Wider clocks use equality and high-prefix flags rather than
enumerating M labels. A controlled token-bit swap uses two CX and an exact
Toffoli. Every comparison, predicate, swap, retained decision and inverse is
charged.

Call the complete reversible sorting circuit S. Its standalone output can
have occupied decision bits. The sorted data action D changes neither the
labels nor the decisions, so the complete

$$
\mathrm{SELECT}=S^\dagger D S
$$

restores the original labels and clears clean initial traces/helpers. No trace
reset is used. Its dirty-work extension is the actual complete reversible
unitary, rather than a promise of meaningful sorting from arbitrary dirty
decision bits.

For degree k, an unsorted active clock/term tuple contributes clean signal
weight

$$
\frac{a^k}{2k!}\frac{1}{M^k}
\prod_{i=1}^{k}\frac{|b_{\ell_i}|}{\lambda}
=\frac{h^k\prod_i|b_{\ell_i}|}{2k!}.
$$

Fix a sorted clock tuple with multiplicities $m_j$ and its ordered term labels.
There are exactly $k!/\prod_jm_j!$ preimages under stable sorting: choose the
original positions of each clock group, then stability fixes the label order
inside each group. Repeated term labels do not change the count. If all clocks
agree there is one preimage and all ordered term tuples remain present.

Consequently the coefficient of that sorted word is

$$
\frac{h^k\prod_i|b_{\ell_i}|}{2\prod_jm_j!}.
$$

Together with $(-i)^k$, every coefficient sign and chronological
$V_{j,\ell}=e^{iAt_j}P_\ell e^{-iAt_j}$, the clean W signal is exactly
$S_K/2$, the same intended repeated-time midpoint coupling polynomial as the
enumerated predecessor. This combinatorial identity transfers no old angle,
native, numerical, runtime or cost acceptance. It preserves term orders without
relying on their commutation; the implemented residual family is still the
specified X/XX family, not generic Pauli access.

## Real binary-clock fast evolution and selected Pauli gates

The clock is implemented through

$$
2\omega t_j=\omega h+\sum_{b=0}^{q-1}(2\omega h\,2^b)j_b.
$$

For each active token and every data wire, the source emits the offset RZ,
the q bit-controlled RZ increments, the selected X or XX, then the literal
inverse fast stream. It keeps fast conjugations on all data wires, including
wires outside the selected Pauli support. No unexecuted support-local fusion
or cancellation is credited. The A oracle is a real circuit and costs
$O(n(q+1))$ fast operations per token.

Term SELECT visits the L explicit terms, computes actual equality masks,
applies the one or two selected X gates and a matched sign phase when needed,
then uncomputes the predicate. Each active slot receives its −i quarter phase.
The negative pad receives its matched −I phase independently of every token.
Spare term codes have identity Pauli/no coefficient sign but retain the active
slot's −i phase on clean C. They therefore have a different completion from spare
degree codes. Source, reference and saved checks agree on those intended
completions; their arbitrary-dirty-helper extension is the literal native circuit.

The primitive grammar is `h`, `x`, `z`, `s`, `sdg`, `t`, `tdg`, `cx`, `ry`,
`rz` and `p`. T/Tdg are exact abstract eighth-root-of-unity gates in the stated
ideal-native semantics. They do not mean a binary64 pi/4 pulse. The original
phase-correct Toffoli lowering has seven T/Tdg, six CX and two H, with the
canonical Qiskit 2.6.2 definition retained as primary recipe provenance. It is
not an opaque controlled matrix, SDK materializer or optimizing compiler
{cite:p}`dyson_reusable_qiskit262`.

All variable rotations retain their actual Float and hex parameters and exact
dyadic decimal QASM spelling, including signed zero. An inverse is the exact
reversed source with paired angle signs and discrete inverse gates. Abstract
discrete T counts are logical source costs; they are not a complete synthesized
T count or a physical magic-state/fault estimate.

## Outer control is explicit even on dirty helpers

Coefficient PREPARE and S remain unconditional on the outer control c.
Every internal predicate F excludes c; the final data or phase gate keeps c
explicitly, giving the chronological fragment F, $G_c$, $F^{-1}$.
For c=0, $G_c=I$ on every internal-flag state, so the fragment cancels even
when helpers are initially dirty or entangled.

The final controlled X is exact CCX(c,flag,data). Controlled S/Sdg uses a
phase-retaining T-parity circuit; CZ retains the selected sign. Variable
one/two-control RZ uses a closed Gray-Walsh walk with actual dyadic half/quarter
angles. Exact parity tracking must show effective angle zero on every inactive
pattern and the recorded base angle on the active pattern. An observed tiny
floating residual is not that premise.

Computing “c AND predicate” into an assumed-zero helper and controlling the
final gate only on that helper would fail on a dirty one-valued helper when
c=0. That source is not used. With the explicit final c control,
$\mathrm{SELECT}_0=S^{-1}IS=I$ and $W_0=P^{-1}IP=I$ on the complete workspace.
This is the exact **+I** idle phase, not identity up to an unspecified scalar.
Physical inverse noise is not canceled by this ideal-source argument.

## Logical reflection, OAA and reuse of the complete workspace

The accessible invariant space is

$$
\mathcal H_0=\mathcal H_{E,\mathrm{data},c}\otimes|0\rangle_C.
$$

PREPARE, complete SELECT, reflection and A boundary preserve this space in the
intended exact-discrete model. The reflector masks logical E with X, applies
an actual H–MCX–H phase and undoes the masks. Its target is **logical E=0**.
For m logical selector wires, the MCX has m−1 controls and requires at most
max(0,m−3) clean ladder helpers. Data, control and trace/helper work are excluded
from its logical predicate, and the actual helper allocation is charged.

Restricted to $\mathcal H_0$, $R=I-2|0\rangle_E\langle0|$. Its full dirty-helper
extension is the literal AND-ladder circuit; it is not assumed to equal the
global projector reflection $I-2\mathcal J\mathcal J^\dagger$ on dirty C. The OAA theorem is
applied on the C=0 invariant space, while its final clean-input isometry norm
retains every E/C output row.

Let $W=P^\dagger\mathrm{SELECT}P$. The controlled laboratory segment has
chronology

$$
W_c,\quad R,\quad W_c^\dagger,\quad R^\dagger,\quad W_c,
\quad Z_c,\quad\text{controlled }e^{-iA\tau}.
$$

The second reflection is the literal inverse of the realized first. The idle
branch cancels its reflection pair and has +1 from Zc. The active branch has
the required OAA minus and the full A boundary. Standalone OAA keeps literal
X/Z/X/Z on data wire zero for −I. No relative or global phase is fitted away.

Repeat the complete laboratory segment r times on the same E/C wires. Every
segment pays its local boundary. Repeating local interaction blocks and adding
one final boundary would be a different source. Logical leakage can leave and
return to the clean sector; the complete workspace power is not the power of
its projected clean block. No reset, postselection or fresh unknown data input
is used between OAA appearances, segments or consumer calls.

## Exact model error and actual emitted-angle error

The sufficient intended-model allowance uses

$$
R_K(a)=\frac{a^{K+1}}{(K+1)!\,[1-a/(K+2)]},\qquad
a<K+2,\quad R_K(a)\le1,
$$

$$
\epsilon_{\rm ideal}\le\frac{\mu T^2}{4Mr}+2rR_K(a).
$$

The polynomial is compared first with the unitary local midpoint product.
For $\|S_K-V\|\le e\le1$, full OAA signal-plus-leakage error is at most
$e\sqrt{3+e}\le2e$ in the invariant space. The continuum mesh term is then
added **outside** OAA. No stronger midpoint order, collision-removal allowance
or efficient-oracle constant is imported
{cite:p}`dyson_reusable_taylor_lcu2015`.

Complete-source errors for P, S, sorted D, R and local A have occurrence ledger

$$
\epsilon_{\rm source}\le
r(6\delta_P+6\delta_S+3\delta_D+2\delta_R+\delta_A).
$$

Three W appearances pay six P/P-inverse and six S/S-inverse visits. In the
declared exact discrete gate semantics, properly joined sort/reflection
lowering has $\delta_S=\delta_R=0$. That says nothing about floating evaluation,
arbitrary rotation synthesis, physical T injection or fault channels.

For a loader, the independent bridge encloses the intended square-root matrix
components directly and outward-encloses sin/cos of the actual emitted half
angle. It does not assume an unavailable atan2 enclosure theorem. The resulting
real RY difference matrix has orthogonal columns, so the upper covers its
complete unitary. Rational fast RZ targets use the half-angle displacement
allowance. Every actual Gray-Walsh span, signed dyadic scale, target/control map,
closed CX chronology, inverse and inactive-branch cancellation is joined.

The **computed whole-access Fraction** must be attached once to the intended
allowance, inside 1/100; it is not multiplied by r again after whole-access
accounting. The policy 1/1000 is an allocation, not supplied evidence. The actual
producer reports and saved recertification join complete source/circuit/config
pins and exact numerator/denominator uppers; the fractions are recorded below
without Float conversion. Source acceptance remains conditional on the separately
joined preimage, invariant and exact-discrete source semantics. Synthesis, backend,
preparation, reset, readout and physical allowances remain `None`/`not_proved`.

The interval arithmetic source is a byte-exact copy of the sealed arithmetic
kernel, but that provenance does not transfer old source acceptance to the new
rotation recipes or new runtime. The current bridge has separate factor,
rotation-control, wire, primitive and working-rational caps. Its per-factor
maximum of 32 labels and two-control rotation scope does not inherit the wider
generic native helper's capability.

## The actual coherent consumer and its measured output contract

The consumer is an explicit Hadamard return-amplitude instrument. It prepares
a known data recipe and c in $|+\rangle$, uses p literal copies of the already
controlled Evolution body, and applies the quadrature analysis. It does not
call an opaque whole-trial `.control()` operation or reset the workspace between
copies.

For the consumer, V is the active block of the **actual ControlledEvolution**
body on its fixed wires. Here $\mathcal J$ is the active-branch data embedding
with E=C=0. Its joined bound is

$$
\|V\mathcal J-\mathcal JU\|\le\epsilon,\qquad U=e^{-iHT},
$$

$$
V^p\mathcal J-\mathcal JU^p=\sum_{j=0}^{p-1}V^{p-1-j}(V\mathcal J-\mathcal JU)U^j,
\qquad\|V^p\mathcal J-\mathcal JU^p\|\le p\epsilon.
$$

All later actual factors are full unitaries and ideal earlier factors use the
same clean $\mathcal J$. Changing K, clock width, labels, shortcut layout or helper count
requires an explicitly compatible/common embedding and newly joined source
bound. A retargeted longer-time source and literal repetitions of a base source
have different parameter and resource ledgers.

With the exact +I idle phase joined, the control means are

$$
\langle X_c\rangle=\Re a_V,\qquad
\langle Y_c\rangle=\Im a_V,\qquad
a_V=\langle\mathcal J\psi|V^p\mathcal J\psi\rangle.
$$

For $a_U=\langle\psi|U^p|\psi\rangle$, Cauchy–Schwarz gives
$|a_V-a_U|\le p\epsilon$. Thus each fringe bias has the stronger upper
$p\epsilon$, only with the exact-idle proof and actual source/error pins joined.
The separately recorded generic norm-one observable allowance is $2p\epsilon$;
the stronger predicate is not issued from an unverified metadata flag.
All workspace outcomes remain. Leakage can reduce interference, and no leaked
outcome is rejected or renormalized.

Chronological H then Z readout measures X. Chronological Sdg, H then Z readout
measures Y with the positive-imaginary convention. The fixed zero-data one-spin
input has independent analytic target

$$
a_U=\cos(\rho pT)-i\frac{\omega}{\rho}\sin(\rho pT),\qquad
\rho=\sqrt{\omega^2+g^2},
$$

with identity limit at $\rho=0$. It tests a nonzero imaginary part at the fixed
nondegenerate times. The optional product $|+i\rangle$ recipe uses H then S on
each data wire; its one-spin imaginary return amplitude for this real X/Z
Hamiltonian is zero, so it alone cannot establish the Sdg/H sign. The fixed
known-zero Re/Im records below check that sign numerically, and the independent
saved invocation replays them. Neither gives a physical or sampling certificate.

A complete trial resets every allocated wire, applies the known recipe,
control H, p complete controlled access bodies, the quadrature analysis and
Z readout of **every** wire. The signed sample uses the control classical bit;
no postselection or discarded ancillary outcome occurs. The instrument supplies
a measured control observable, not a reusable unknown-input state output.

## Fixed source cases and executed evidence

The source preflight used the exact current binding above and completed with
exit zero, no timeout and no preservation error. It recorded 1.530717832967639
seconds child wall time and 1.368095 seconds child CPU. Its stdout explicitly
reports no SDK materialization, native binary/QDK job, numerical kernel, notebook
kernel, shot, remote job or publication. These are preflight receipts, not
matrix agreement or source-angle acceptance.

| Fixed primary source | n; omega; g; edge | T; r; M; K | Standalone / controlled wires | Evolution / controlled primitives |
|---|---|---|---:|---:|
| one-k1-m2 | 1; 2; 1/5; 0 | 1/8; 2; 2; 1 | 6 / 7 | 1188 / 1404 |
| one-sort-k2-m2 | 1; 2; 1/5; 0 | 1/16; 1; 2; 2 | 9 / 10 | 3848 / 4058 |
| one-collision-k2-m1 | 1; 2; 1/5; 0 | 1/16; 1; 1; 2 | 6 / 7 | 2316 / 2478 |
| small-full-k1-m1 | 1; 2; 1/5; 0 | 1/16; 1; 1; 1 | 5 / 6 | 352 / 436 |
| two-edge-k1-m1 | 2; 2; 1/10; 1/20 | 1/16; 1; 1; 1 | 9 / 10 | 1436 / 1673 |

These actual preflight-created stream counts agree with the complete produced
and independently saved records. Serialization, exact-dyadic QASM, angle and
cost joins executed separately from preflight. The `one-sort` source exercises an actual nontrivial clock sort;
`one-collision` keeps repeated clocks with M=1. `one-k1` repeats complete segments
on one workspace, and `two-edge` constructs the actual term index and XX action.
They are not equal-task physical comparisons with the predecessor's differently
parameterized cases.

| Preflight component primitives | one-k1 | one-sort | one-collision | small-full | two-edge |
|---|---:|---:|---:|---:|---:|
| PREPARE | 18 | 171 | 169 | 17 | 34 |
| Sort | 0 | 164 | 0 | 0 | 0 |
| SELECT | 145 | 881 | 417 | 77 | 372 |
| Reflection | 23 | 87 | 23 | 7 | 55 |
| InteractionBlock | 181 | 1223 | 755 | 111 | 440 |
| Complete standalone lab segment | 594 | 3848 | 2316 | 352 | 1436 |

The three-bit degree-register loader includes its full prefix predicates and
zero-angle branches. An optimized loader is not priced. Standalone/control
access bodies contain no data preparation, reset, measurement or retry schedule;
consumer trial costs add them explicitly.

## Produced evolution and exact native-angle records

The primary producer and independent saved invocation retain every output row.
All five standalone/controlled clean-input comparisons meet their recorded 1/100
diagnostic request. These floating diagnostics are separate from the exact
algorithm-plus-source bounds and do not certify numerical backend error.

| Primary case | Controlled continuous isometry diagnostic | Controlled leakage-probability diagnostic | Exact ideal isometry upper |
|---|---:|---:|---:|
| one-k1-m2 | 3.160273568460837e-05 | 6.108440134246614e-10 | 67/61184 |
| one-sort-k2-m2 | 8.60011270744809e-06 | 2.7722108933109592e-17 | 4793/12249600 |
| one-collision-k2-m1 | 3.3489074914455306e-05 | 2.7939672717148245e-17 | 4789/6124800 |
| small-full-k1-m1 | 0.0001391686084493466 | 1.8309593200772983e-08 | 287/305920 |
| two-edge-k1-m1 | 0.00021737241080404607 | 4.469984560258042e-08 | 693/488960 |

The same full-workspace source comparison records phase-sensitive native/independent
dilation agreement. The finite signal/convolution residuals, in the table order,
are 1.5004301369501842e-15, 1.5932990394357413e-14, 8.772867326825876e-15,
6.10956279797888e-16 and 5.054883286981677e-15. Standalone Sort exports are
generation records; sorting is exercised within complete evolution and the
separately executed arithmetic tests.

Only `small-full-k1-m1` additionally stores full 32x32 standalone and 64x64
controlled operators. Its full dirty-work idle-identity diagnostic is
1.1573478560186373e-14, active/standalone discrepancy 5.114535896329523e-15
and cross-control discrepancy zero, without phase fitting. This tests the
actual complete source extension; it does not assert a dirty-helper projector
reflection or laboratory-H accuracy on dirty work. Other primary bodies keep
all two/four one-spin or four/eight two-spin clean columns. In particular,
`two-edge-k1-m1` has 512x4 and 1024x8 arrays, not a full ten-wire operator.

Actual whole-access source-angle uppers are copied exactly from the saved
records. Each is within the 1/1000 allocation and, added once to its exact ideal
upper, fits 1/100. No Fraction-to-Float conversion supplies that verdict.

```text
one-k1-m2:
  numerator   = 2218910260711527902661594273344132940227820241682710781646423
  denominator = 1809251394333065553493296640760748560207343510400633813116524750123642650624
one-sort-k2-m2:
  numerator   = 44795306625791079769052071491367125482858307300001546801807341
  denominator = 57896044618658097711785492504343953926634992332820282019728792003956564819968
one-collision-k2-m1:
  numerator   = 44795306625791079769052071491367125482858307300001546801807341
  denominator = 57896044618658097711785492504343953926634992332820282019728792003956564819968
small-full-k1-m1:
  numerator   = 2218910260711527902661594273344132940227820241682710781646423
  denominator = 3618502788666131106986593281521497120414687020801267626233049500247285301248
two-edge-k1-m1:
  numerator   = 65444210400326151859002154772574690731180831762672971610971665
  denominator = 57896044618658097711785492504343953926634992332820282019728792003956564819968
```

The [five case records](#selected-public-evidence) locate each
exact bounds/angle record and canonical raw output/target. Source and native
stream pins, the preimage/invariant premises and the exact-discrete gate model
remain necessary joins; the bounds do not turn missing synthesis or physical
allowances into zero.

## Produced return-amplitude consumer and trial costs

The fixed consumer uses `one-sort-k2-m2`, known zero input, both quadratures and
p=1 or 2. Its allocation is ten wires, with every reset/readout counted:

| Fixed consumer source | Consumer unitary primitives | Complete trial primitives | Resets / readouts | Executed trials |
|---|---:|---:|---:|---:|
| real, p=1 | 4060 | 4080 | 10 / 10 | 0 |
| imag, p=1 | 4061 | 4081 | 10 / 10 | 0 |
| real, p=2 | 8118 | 8138 | 10 / 10 | 0 |
| imag, p=2 | 8119 | 8139 | 10 / 10 | 0 |

The deterministic consumer readout means were compared with the independent
zero-input analytic amplitude, retaining all workspace outcomes and raw state
norms without phase fitting or postselection:

| Consumer | Recorded mean | Analytic target | Absolute fringe discrepancy |
|---|---:|---:|---:|
| zero-real-p1 | 0.9921198439918381 | 0.992119746536622 | 9.745521600823537e-08 |
| zero-imag-p1 | -0.1246698628994497 | -0.12467148328572274 | 1.6203862730351792e-06 |
| zero-real-p2 | 0.9686035696852131 | 0.9686031829357823 | 3.8674943081407065e-07 |
| zero-imag-p2 | -0.24737488986057077 | -0.2473780807955519 | 3.190934981134319e-06 |

The p=1 full consumer-state diagnostics are 6.081198013971179e-6 and
6.081198013967145e-6; p=2 gives 1.2067338687801401e-5 and
1.2067338687811224e-5. These mean/state diagnostics are not sampled confidence
or outward backend-error enclosures. The actual source-bound consumer records
join the base controlled-access bound and the external exact-idle proof
`6cfd9999daab13b446992b4374140d87df8778504dbd6e60b49281ea42f489ad`,
so their conditional stronger p-epsilon fringe uppers and whole-consumer
1/100 requests are met. The proof source is [retained separately](#selected-public-evidence).

For one fixed input/time/power pair, the sampling proposal allocates statistical
error 1/50 per quadrature and joint failure 1/100. A conservative rational
Hoeffding/logarithm rule gives **31,250 fresh trials per quadrature, 62,500 total**.
Those are unsampled proposals. The union bound does not require independence
between real/imag cohorts, but each separate cohort assumes independent fresh
complete ±1 trials. X and Y are not simultaneously measured, and other input,
time or power rows do not silently share this joint delta.

The proposed population cost is $N(G_{\rm trial,real}+G_{\rm trial,imag})$ for
one fixed pair. The produced population records give 255,031,250 proposed
primitives for p=1 and 508,656,250 for p=2. Across those two separately scoped
fixed pairs, 125,000 complete trials are proposed and zero are executed; their
1/100 joint failure allocations are per pair, not one guarantee over all rows. Every reset, known preparation, p access copy, loading/sorting/
uncomputation, OAA, A boundary and readout is multiplied by its full N. No
N-fold trial-body copies or samples are generated. The declared unused 1/100
margin is not a synthesis or physical fault certificate; total physical or
energy-error guarantee and controller/communication timing remain absent.

## Generator scaling and costs that remain uncomputed

The preflight and complete scaling producer constructed thirteen **source-only**
profiles. The n=2/4/8/12
families hold omega=2, g=1/5, edge=0, T=1/16, r=1 and M=2, at K=1 and K=2.
The separate clock family holds n=1, omega=2, g=1/5, edge=0, T=1/16, r=1,
K=2 and varies M=1/2/4/8/16. None has a numerical evolution acceptance. Their
source-angle/cost records were independently saved-checked, with zero arrays and
a null numerical reference budget. A duplicate configuration appearing in a
source-only profile remains a separately scoped generation record.

| Source-only clock row | q | Standalone / controlled wires | Evolution / controlled primitives | Sort primitives |
|---|---:|---:|---:|---:|
| M=1 | 0 | 6 / 7 | 2316 / 2478 | 0 |
| M=2 | 1 | 9 / 10 | 3848 / 4058 | 164 |
| M=4 | 2 | 15 / 16 | 5230 / 5488 | 303 |
| M=8 | 3 | 19 / 20 | 6876 / 7182 | 486 |
| M=16 | 4 | 23 / 24 | 8522 / 8876 | 669 |

The source increases with clock **bits** and the actual comparator/ladder
allocation, rather than a constructed M^K word table. This finite source study
does not validate all larger M, K or n, supply a generic query theorem or prove
physical improvement. In particular, M=4/8/16 lies outside the tiny evolution
array scope for these allocations.

The exact source-angle budget is met in all thirteen scaling records. The
sufficient algorithm-plus-source 1/100 budget **refuses n8-k1-m2 and n12-k1-m2**;
a bound refusal does not prove their actual error, which was not simulated.
The other scaling records have conditional mathematical budget predicates true,
but all thirteen still have numerical fields null, zero arrays and no numerical
accuracy acceptance. They are not silently promoted from source generation:

| Source-only profile | Conditional algorithm-plus-source budget | Numerical evolution acceptance |
|---|---|---|
| n2-k1-m2 | meets declared bound | none |
| n4-k1-m2 | meets declared bound | none |
| n8-k1-m2 | sufficient bound refuses | none |
| n12-k1-m2 | sufficient bound refuses | none |
| clock-n1-k2-m1 | meets declared bound | none |
| clock-n1-k2-m2 | meets declared bound | none |
| clock-n1-k2-m4 | meets declared bound | none |
| clock-n1-k2-m8 | meets declared bound | none |
| clock-n1-k2-m16 | meets declared bound | none |
| n2-k2-m2 | meets declared bound | none |
| n4-k2-m2 | meets declared bound | none |
| n8-k2-m2 | meets declared bound | none |
| n12-k2-m2 | meets declared bound | none |

For $p_E=d+K(q+\ell)$, conservative source bounds are

$$
G_S=O(K^2[q^2+Kd+q+\ell]),\qquad
G_D=O(K[n(q+1)+L\ell+Kd]),
$$

$$
G_R=O(p_E),\qquad G_A=O(n),\qquad
G_P=O((K+3)d+KL\ell+Kq).
$$

The explicit degree-membership table explains Kd. The comparator implementation
and one-bit special case have their actual count table; a tighter ripple or
threshold source is not credited. Native gate count is distinct from exact
rational bit complexity, Python allocation, serialization, interval arithmetic,
reference work, routing or elapsed hardware time.

Primary preflight counted 33,105 body descriptor occurrences plus 48,796 concrete
consumer/trial occurrences, totaling **81,901** for the proposed complete primary
export profile. Scaling counted **410,464** body descriptors. Each separate
producer profile fits its 500,000 exported-descriptor limit. Temporary source
construction/inverse duplication is not a physical-gate count, and the whole
joint test descriptor count remains uncomputed. No global session descriptor or
FLOP bound is inferred from these per-profile numbers.

The model generator has finite caps n<=12, M<=16 (power of two), K<=2, r<=64,
L<=23, 24 logical selector bits, 24 helper bits, 64 allocated source wires and
200,000 primitives per Program. Exact input and working-rational bit caps also
apply. Actual numerical ceilings are narrower: two data wires, twelve allocated
wires, 16,384 entries for a canonical complete clean-input isometry, at most
eight clean columns, and 4,096 entries/six wires for a full occupied operator.
These limits refuse construction or checking; they never replace required
accuracy parameters or license wide operators assembled in chunks.

The fixed packet caps are 512 files, 32 MiB per file, 128 MiB aggregate and 4096
journal lines, with deterministic gzip records tracked by both compressed and
expanded byte limits. The reference-work counter is capped at 180,000,000
primitive/reference units per Python invocation, separately from outer 240-wall/
210-CPU-second controls. Counter units are not measured BLAS/LAPACK FLOPs, hard
process-tree RAM limits or physical runtime. RSS observations include supervisor
metadata helpers and are not a hard aggregate memory guarantee.

Arbitrary rotation synthesis, physical T injection, faults on input preparation,
reset, readout, gates and idle time, scheduling/routing, factories, code distance,
physical qubits/runtime and controller communication remain uncomputed. No
surface-code or alternative-architecture comparison is made. The frozen
baseline and prior evidence remain unchanged, and broader planned methods remain incomplete.

## Tests, complete packets and independent saved checks

The [current test receipt](#selected-public-evidence) records 149 collected
and passed tests across six captured modules, with zero failed, skipped,
deselected, xfail/xpass or error outcomes. Pytest reported 2.34 seconds; the
bounded child recorded 3.706905624945648 seconds wall and 1.579448 seconds CPU.
Source, binding and the current Python executable hash match this draft's
cutoff. The test stdout is pinned
`e76f854a30c2e44dd7491750a540127b15bb373fa700da3f57a69b620357c1a9`,
and the receipt is pinned
`9f1380f53e822bb5fde1d937a0a05b5922ee2e98e8fa6fdb25e66047079884e6`.

The invocation charged 129,605,956 declared work units: 56,816,052 literal
updates and 72,789,904 reference-work upper-estimate units, with 61 literal
and 174 reference calls. That ledger fits its separate 180,000,000 ceiling;
it is not measured FLOPs, a backend certificate or a whole-session allocation
count. These tests are actual bounded fixture evidence, separate from the
subsequent complete producer/saved packets and the predecessor's acceptance.

The source-bound entrypoints have different jobs:

| Source | Contract |
|---|---|
| [model.py](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/src/structured_dyson/model.py) | Exact inputs, factor/layout metadata, source versus tiny-array caps and complete fixed profiles |
| [native.py](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/src/structured_dyson/native.py) | Literal primitives, phase-correct lowering, predicates/comparison/swaps, inverses, counts and exact-dyadic exports |
| [circuits.py](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/src/structured_dyson/circuits.py) | Factor PREPARE, Sort/SELECT, logical reflection, OAA, per-segment boundaries and reusable external control |
| [source_angles.py](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/src/structured_dyson/source_angles.py), [bounds.py](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/src/structured_dyson/bounds.py) | Independent exact factor/rotation reconstruction and conditional whole-access error join |
| [consumer.py](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/src/structured_dyson/consumer.py) | Actual known-input fringe and complete trial source; conditional power/error and repetition ledgers |
| [reference.py](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/src/structured_dyson/reference.py) | Separately authored literal kernel, stable logical completion, cell convolution, exact-H/fringe targets and bounded array metrics |
| [saved.py](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/src/structured_dyson/saved.py) | Bounded byte/QASM/gzip authentication with caller-owned trust anchors |

The independent reference imports neither the model nor circuit/native generator
as its answer. Its finite polynomial is obtained by per-cell coefficient
convolution, not the producer's sorted-word expression. Small logical completions
use a separate stable sort and are embedded with all trace/helper output rows
retained. Raw array equality uses a bounded maximum-entry discrepancy helper,
which is distinct from the separately charged SVD/operator-isometry diagnostics
and supplies no backend-error certificate.

The captured test source covers phase-correct Toffoli and controlled S/Sdg;
controlled RY/RZ inactive angle joins; q=1/q=2 comparison, ties, attached labels,
dirty trace and literal inverse; occupied logical inputs with clean helpers;
spare term versus degree completion; finite signal versus independent convolution;
same-workspace segment reuse; all-column evolution/leakage; full dirty idle phase
and active equality for the small full body; and known-zero Re/Im fringe signs
with p=1 and p=2. Only `small-full-k1-m1` requests full occupied-body operators.
The other cases retain their complete clean input columns, not full nine/ten-wire
operators. A separate negative-g test is block-encoding evidence only. The
complete produced arrays, actual angle fractions, resource records and saved
checks now join the five fixed primary scopes; numerical and mathematical
acceptance layers remain distinct.

The producer outputs and independent saved checks retain exact source, runtime,
specification, proof, input/circuit and manifest anchors. Saved replay incurs its
own reference work and is not free reuse of producer timing. All six new ordinary
CPU invocations completed once, with exit zero, no timeout and no preservation
error. Separate historical failed attempts and spent invocations remain retained;
none is relabeled or reused for this source. Pending article drafts are preserved
before this actual-record update.



## QPE and hybrid-method boundaries


The code includes an explicit **unimplemented** QPE consumer contract proposal,
not inverse-QFT or causal-feedback source. For b phase bits, literal base-access
copies would require $D=2^b-1$ controlled uses per complete trial and a joined
coherent error allowance $D\epsilon_{\rm access}$. The largest power duration,
total evolution exposure, known input/overlap, energy aliasing and readout must
be accounted separately. Retargeting the base time or changing source layout
needs its own common embedding and bound. None of those fields becomes a QPE
success guarantee from the present fringe source. The produced b=2 contract
proposal explicitly declares three base-access calls, while inverse QFT,
causal feedback, aliasing and spectral-overlap premises remain unimplemented or
absent.

Rajput, Roggero and Wiebe's *Hybridized Methods for Quantum Simulation in the
Interaction Picture*, Quantum 6, 780 (August 17, 2022), DOI
`10.22331/q-2022-08-17-780`, uses channel-oriented hybridization including
continuous qDRIFT and qubitization under its access assumptions. U and −U have
the same uncontrolled channel but different coherent-control phase. Its channel
improvement therefore cannot be used here as a phase-oracle, fringe or QPE
advantage claim. The [exact primary retrieval record](#selected-public-evidence)
retains fixed arXiv `2109.03308v3`; no paper figure or source body is copied.

The fixed Low–Wiebe arXiv `1805.00675v2` (June 6, 2019) distinguishes its all-clock
sum from the subsequent strict-distinct-clock approximation. Kieferová–Scherer–
Berry's published Dyson method and fixed `1805.00582v1` describe time ordering.
The original local stable-label preimage proof, clean-C invariant and full
controlled idle contract supply this source's distinct finite bridge
{cite:p}`dyson_reusable_low_wiebe_v2,dyson_reusable_kieferova2019`.

The [current bibliography](../../assets/generated/simulation/interaction-dyson-structured-public-v1/source/references.bib) records primary papers and
exact Qiskit 2.6.2, NumPy 2.5.4 and SciPy 1.18.1 sources/licenses. The current
bounded CPU profile binds Python 3.12.14 executable bytes separately from the
historical predecessor; an executor label is not an executable hash. NumPy/SciPy
provide bounded classical answers for the captured test fixtures; they are not
opaque circuit access or a floating-angle proof
{cite:p}`dyson_reusable_numpy254,dyson_reusable_scipy1181,dyson_reusable_expm2009`.
The implementation is original MIT work; no generic paper implementation,
formal proof, synthesis, physical advantage or publication is claimed.



(selected-public-evidence)=
```{include} ../../fragments/resources/20261125/hamiltonian-structured-dyson-surface.md
```

## Selected public evidence and installation
The [saved-only notebook](../../notebooks/simulation_interaction_dyson_structured_saved.ipynb) is an original **unexecuted draft**. It verifies literal
reader-code and projection-manifest pins before displaying selected historical
metadata. It performs no method import, source generation, numerical/SVD replay,
source-angle recomputation, shot or notebook-kernel inference.

For fresh bounded source tests, numerical replay and source-only generation,
follow the [public reproduction instructions](../../docs/reproduction/structured-dyson.md).
The separate [reproduction manifest](../../assets/generated/simulation/interaction-dyson-structured-reproduction-v1/manifest.json)
records 149 unchanged source tests, 30 freshly reproduced selected arrays, and
a 49-wire, 43,518-primitive generated source. These retained exit-zero results
have their own input and runtime pins; registration does not repeat them or
transfer their acceptance to notebook kernels, synthesis or physical resources.
The tests-mode command uses a separately hash-bound portable temporary-layout
adapter for Linux CI. It redirects only the preserved runner's literal temporary
directory call; its fresh invocation must still pass the original source,
version, runtime and work guards. No earlier execution is transferred to that
new adapter. Source-only generation retains the preserved runner directly.

The [portable numerical replay](../../scripts/reproduce_structured_dyson_replay_portable.py)
authenticates that same runner and all 20 original source inputs. It checks the
exact coefficient masses, loader recipe, axis, wire, inverse sign and scale
before admitting the two diagnosed binary64 word choices at 48 degree-loader
RY occurrences in six primary streams. Gate order, full ledgers and scalar
phase remain fixed; the other 12 evolution/consumer/trial streams require exact
QASM bytes. Each `one-k1-m2` evolution or controlled-evolution stream has the
exact added ideal-program operator bound $3/2^{51}$; each permitted
`small-full-k1-m1` or `two-edge-k1-m1` stream has bound $3/2^{52}$.
The current report keeps these finite coefficient/rotation checks separate
from the original numerical thresholds and retained source-angle budgets.
It changes neither the frozen words nor their historical receipts. The original
exact-text replay command remains available when locally reconstructed angle
words match the snapshot. Both replay routes preserve all output rows, reject
postselection and fitted phase, and keep the original source/runtime/work caps.
These bounds certify neither a floating backend, synthesis, physical faults,
sampled trials nor a general-size guarantee.

The [selected transport](../../assets/generated/simulation/interaction-dyson-structured-public-v1/evidence.json.gz) preserves each five primary case, four known-zero real/
imaginary p1/p2 outcomes, both unsampled fixed-pair proposals and all thirteen
generation-only verdicts, including n8/n12 K1 bound refusals. Its exact raw-array
subset is declared by the new manifest. The original 135-array entrywise replay
and canonical isometry checks are historical provenance, not repeated by this
public reader. Floating error, synthesis, physical resources/faults, a full QPE
consumer and generic optimal/channel-to-phase claims remain absent.

Original module/test/support bytes and exact source/data origin pins accompany
the new schema. The package namespace is structured_dyson under the versioned
asset's source/src root. Fresh scientific use requires a current source/runtime
guard and a separately scoped invocation. Private bootstrap/producer/replay
entries, logs, job contexts, runtime paths, SSH coordinates, Git metadata and
plans are excluded. Historical authoring docstrings do not transfer execution
acceptance to a new caller or installation.

The enumerated midpoint predecessor is a separate historical installation,
identified by the preserved [installation map](../../assets/generated/simulation/interaction-dyson-structured-public-v1/INSTALLATION_MAP.json). Its original failed header attempt is represented only
by sanitized status here; all failed/history bytes remain private. That earlier
transport supplies no physical pricing or real-kernel evidence for this method.
Publication and actual companion execution remain separate integration work.

---
title: "H₂ ground energy from constructed Pauli qubitization"
description: "Full four-qubit H₂ input, explicit coefficient loading and controlled walks, complete Fourier output, and a fresh-trial folded median."
---

:::{note} Current reading chapter
This chapter preserves the original H₂ circuit and output contract while collecting current notebook and resource analysis. The [original recorded chapter](qubitization-h2-energy.md) and its source-bound artifacts remain available unchanged. Later computation and physical-model assumptions have their own scope and evidence.
:::


The application takes a supplied four-qubit molecular Hamiltonian and returns
an estimate of its ground energy. The primary contract is absolute error at
most **0.02 Ha**, with failure at most **0.01** in the specified ideal
emitted-gate model. It uses ten phase bits and 45 independent trials, each
starting from a completely reset Hartree–Fock input.

This connects the [Pauli QSP ingredients](qsp.md) and
[retargetable access](retargetable-qsp.md) to an energy consumer. The quantum
source contains constructed PREPARE, signed SELECT, inverse PREPARE,
reflection, controlled repetitions and inverse Fourier gates. Qubitization
supplies the spectral relation used by the decoder {cite:p}`qhe_qubitization`.
The explicit finite example does not reproduce a general oracle-optimality or
hardware-advantage theorem.

:::{note} Evidence and scope

The [saved evidence](../../assets/generated/simulation/qubitization-h2-energy-20261120/evidence-index.json)
records source generation, exact rational certificates, bounded deterministic
classical checks and source accounting separately. No quantum shots are
sampled. Floating simulation residuals do not certify a numerical backend.
The fourteen-bit 1 mHa profile and noninteracting replica profiles are
generation/error/accounting only; requested profiles that exceed a cap retain
their refusal records. Native Clifford+T synthesis and conditional surface-code pricing are now
computed in the separate resource section below. The
[current saved-data companion](../../notebooks/current/qubitization_h2_energy.ipynb)
ran three code cells successfully in a real Python 3.12.14 kernel in 2.40453
seconds; the [execution profile](../../reproducibility/release-notebook-profiles.json)
records its scope and confirms that the original notebook is unchanged.
Notebook execution supplies saved-data reproduction, while the resource
model carries its own physical assumptions.
:::

## Exact input and preparation

The fixed fixture is neutral H₂ at **0.735 Å**, STO-3G/RHF, charge/spin `0/0`,
with alpha spin orbitals followed by beta spin orbitals. The Qiskit Nature
tutorial fixture is credited at immutable commit
`d86d4a0306f8f4af8918c9eb9e3eae4622192f45`, under Apache-2.0
{cite:p}`qhe_nature_fixture`. Pauli labels read `q3 q2 q1 q0`.

The target retains all fifteen terms and the **full sixteen-dimensional data
space**. Its coefficients are the exact real numbers represented by the
stored binary64 values, after the existing binary64 addition of nuclear energy
to the identity. No decimal replacement, equal-coefficient rounding, singlet
projection or particle-sector projection changes that target.

Write

$$
H=c_I I+H_0,\qquad H_0=\sum_{\ell=0}^{13}c_\ell P_\ell,
$$

$$
c_I=\texttt{-0x1.7302f36f44cc8p-4}\ {\rm Ha}
\approx-0.09057898608834869\ {\rm Ha},\qquad
\alpha=\sum_\ell|c_\ell|
=\frac{68256309126980669}{36028797018963968}\ {\rm Ha}<2\ {\rm Ha}.
$$

The walk uses the fourteen residual terms. The classical decoder adds the
identity value once. The supplied finite-basis Hamiltonian is the input
boundary: fresh SCF, integral, mapping, molecular-basis and experimental-model
errors are neither included in the 0.02 Ha allowance nor priced as free access.

Every trial resets all data, label and clock wires. Hartree–Fock occupation
`[1,0,1,0]` is basis integer **5**, displayed as `|0101>`; its actual preparation
is X on data wires q0 and q2. Classical eigenvectors are comparison objects and
are never loaded into a quantum gate.

## Constructed access and the controlled sign

Four label wires represent the fourteen residual terms and two unused codes.
The captured binary-tree PREPARE unitary targets
`p_ℓ=|c_ℓ|/α`. Its actual logical RY/X records retain the controls, control
states and binary64 angles. The primitive lowering emits every parity compute,
rotation and uncompute. Unprepare is the literal reversed inverse stream.

The nominal signed SELECT is

$$
S=\sum_{\ell=0}^{13}|\ell\rangle\langle\ell|
 \otimes\operatorname{sgn}(c_\ell)P_\ell
+\sum_{\ell=14}^{15}|\ell\rangle\langle\ell|\otimes I.
$$

Each branch masks its zero label bits, applies the explicit X/Y/Z actions and
coefficient-sign phase, then restores the mask. Spare codes apply identity.
No spectral oracle, Hamiltonian matrix or matrix exponential substitutes for
these gates. For the nominal logical loader P and zero-label projector Π₀,

$$
B=P^{-1}SP,\qquad Q=(2\Pi_0-I)B.
$$

Nominal S and B are Hermitian involutions. An eigenvalue x of the nominal
prepared normalized block gives the paired walk phases `±acos(x)`.

The controlled walk has chronological source order

$$
P,\quad S_c,\quad P^{-1},\quad R_c.
$$

Loading and unprepare remain unconditional. The external control appears in
the final Pauli/sign actions. The nominal control-zero branch is identity and
the control-one branch applies Q. The reflector preserves its observable
scalar minus: standalone `2Π₀−I` uses an explicit Z–X–Z–X sequence; the
controlled reflector uses **Z(control)** plus the actual control-and-zero-label
phase. Dropping Z(control) changes Q to −Q, shifts the phase by π and reverses
the residual-energy sign in the cosine decoder.

The primitive grammar is `h,x,z,s,sdg,t,tdg,cx,ry,rz,p`. Named ideal
Clifford/T gates carry their exact meanings. Ordinary rotation parameters are
the exact reals represented by their binary64 values. Fractional-π lowering
has separate source-angle error witnesses, so the emitted SELECT is not
silently declared an exact Hermitian involution. Canonical recipe/span checks
bind those witnesses to the actual Pauli, control, reflection, inverse and
Fourier streams; angle tags alone do not establish oracle semantics.

The [complete workload source](../../assets/generated/simulation/qubitization-h2-energy-20261120/primary/cases/h2-b10-r45/source/workload.qasm)
include actual bodies, literal inverses, trial/workload JSON and OpenQASM 3.
Repeat loops share stored definitions while charging every quantum occurrence.

![Grouped circuit from the complete H₂ source trial](../../assets/generated/h2-surface-resources/source-circuit.svg)

The source-derived figure groups the defined 11,544-primitive controlled-walk
body while retaining its ten actual clock remaps and repeat counts. The
full trial resets all 18 wires, prepares HF with X(q0), X(q2), applies the
actual inverse QFT including swaps and measures every wire. A complete output
uses 45 fresh trials. The grouped boxes are a readable view of the supplied
source, rather than extra oracle gates substituted into its implementation.

## Complete trials and folded median recovery

The data occupy the low wires, then labels, then little-endian clocks. Clock
bit j controls `2**j` repetitions of the same fully defined controlled walk.
Labels survive every call and every clock bit. They are neither reset nor
postselected between calls.

After the actual inverse QFT, including its swaps, **all wires are measured**.
For an all-wire integer record, extract

$$
y=\text{record}\mathbin{\gg}(n+q),\qquad
M=2^b,\qquad z=\min(y,M-y),\qquad
E(z)=c_I+\alpha\cos(2\pi z/M).
$$

Both walk-phase branches map to the same energy. Folded endpoints y=0 and
y=M/2 are retained once; interior bins combine y=z and y=M−z. All final data
and selector outcomes are marginalized. No zero-selector success condition
is introduced.

Recovery validates exactly 45 complete records, retains their original values
and order, folds every phase word, and performs stable insertion sorting. The
odd median has zero-based rank 22. Since the energy map decreases on the
folded interval, decoding that median equals taking the median decoded energy.
The inference does not consume a reference energy. The final decoder uses
outward rational π/Taylor arithmetic and returns an interval and rational
midpoint; its radius is separate from phase resolution and Hamiltonian error.

Fresh complete reset/HF preparation is essential. These are independent
trials, rather than the older retained-target group/min protocol. A
deterministic all-wire fixture exercises the recovery code without probability
or energy input. It is unsampled and supplies no accuracy/confidence evidence.

## Loading, gap and ground-weight bounds

For the fixed H₂ tuple, independent exact Pauli action yields two real 2×2
blocks on pairs (5,10) and (6,9), plus twelve diagonal states. Every state is
retained when enclosing the unique ground energy, gap Δ and HF ground weight
w_H. A separate bounded dense answer cross-checks those intervals. The
primary contract requires `Δ≥1/2 Ha` and `w_H≥49/50`.

Let Â be the block prepared by the nominal logical loader and exact signed
SELECT, including unused-label probability. The fresh logical-weight
certificate supplies

$$
\|\widehat A-H_0/\alpha\|_2\le\delta_A,\qquad
\widehat H=c_I I+\alpha\widehat A,\qquad
\|\widehat H-H\|_2\le\eta=\alpha\delta_A.
$$

A probability L1 bound suffices because every signed Pauli and unused-label
identity has norm one. The actual loader, its interval origin, normalization
and ordered coefficients must be bound to this certificate. The allocation
`η≤1/5000 Ha` is a ceiling, not a substitute for the computed error.

Here H and nominal Ĥ are Hermitian on the same full space, the true ground is
rank one, and `η<Δ/2`. Min-max perturbation bounds each extremal eigenvalue by
η; hence Ĥ has a unique ground and a gap at least `Δ−2η`. For its normalized
ground vector ĝ,

$$
\langle\widehat g|H|\widehat g\rangle
\le\lambda_0(\widehat H)+\eta
\le\lambda_0(H)+2\eta.
$$

The true spectral gap gives

$$
H\succeq\lambda_0(H)P_g+
[\lambda_0(H)+\Delta](I-P_g),\qquad
\|(I-P_g)\widehat g\|^2\le2\eta/\Delta.
$$

For rank-one projectors, their operator distance equals the sine of the
angle between the two ground vectors. Therefore

$$
\|P_{\widehat g}-P_g\|_2\le\sqrt{2\eta/\Delta},\qquad
\widehat w=\langle HF|P_{\widehat g}|HF\rangle
\ge w_H-\sqrt{2\eta/\Delta}.
$$

The primary requires the projector penalty at most 3/100 and loaded ground
weight at least 19/20. This perturbation argument belongs to the **nominal
Hermitian loaded Hamiltonian**. It is not applied to an emitted fractional-π
block merely because a floating Hermiticity residual is small.

## Source realization, resolution and confidence

Let ζ_Q bound the actual controlled-walk body's operator deviation from its
nominal recipe and ζ_F bound the mapped inverse-QFT stream. For a P gate, the
gate error is at most the angle error; for RY/RZ it is at most half that error.
Named ideal gates contribute no angle representation error. Telescoping over
all source operations and repetitions gives the conservative whole-trial
total-variation bound

$$
u_b=(M-1)\zeta_Q+\zeta_F,\qquad
\nu_b\le\min(1,2u_b).
$$

This charges all 1023 calls in a ten-bit trial, including both preparations,
the conditional scalar phase and Fourier angles. The bound separates source
realization from logical loading. The numerical simulation discrepancy is a
third quantity; no floating backend-error certificate is supplied. The primary
requires the computed trial bound `ν_b≤1/100`; its allocation does not replace
the actual source certificate.

The finite nearest-two-bin QPE theorem gives good-bin probability at least

$$
\frac{2}{M^2\sin^2(\pi/(2M))}
\ge\frac8{\pi^2}>\frac45
$$

using the p=1, t=b specialization of Chappell et al., Eq. (20)
{cite:p}`qhe_phase_bins`. The rational checker verifies the final comparison
using an outward upper π endpoint. Circular folding and cosine's Lipschitz
bound make both adjacent bins valid energy outcomes whenever

$$
\eta+\frac{2\pi\alpha}{M}+\epsilon_{\rm decode}
\le1/50\ {\rm Ha},\qquad
\epsilon_{\rm decode}\le10^{-10}\ {\rm Ha}.
$$

The uniform decoder radius is checked over every folded bin. The nominal
loaded-law lower bound `(4/5) ŵ` and the **computed** emitted-source trial TV
remain distinct. The source good-event lower bound is

$$
p_{\rm good}\ge(4/5)\widehat w-\nu_b\ge3/4.
$$

For 45 fresh independent ideal trials, a bad median requires at least half the
records to be bad. Hoeffding yields

$$
\Pr(\text{bad median})
\le\exp\{-2R(p_{\rm good}-1/2)^2\}
\le\exp(-45/8)\le1/200.
$$

The last upper bound is obtained from the reciprocal of a positive
exponential-series lower bound. It fits the requested 1/100 ideal failure
ceiling. It does not include synthesis, reset/readout/controller faults or
factory availability, and trial TV is not subtracted again after applying the
independent-trial median bound.

## Fresh deterministic evidence

| Fresh saved result | Value and scope |
| --- | --- |
| Full sixteen-dimensional ground energy (floating check) | -1.1373060357534 Ha |
| Ground-energy enclosure (rounded endpoints) | ≈ [-1.13730603575, -1.13730603575] Ha |
| Exact true-gap lower bound | 0.600935957199 Ha |
| HF ground-weight enclosure (rounded endpoints) | ≈ [0.987559734367, 0.987559734367] |
| Logical loading energy error upper, $\eta$ | 3.79366196977e-16 Ha |
| Loaded-ground weight lower (from contract floors $w_H=49/50$, $\Delta=1/2$ Ha via $w_H-\sqrt{2\eta/\Delta}$) | 0.979999961045 |
| Whole emitted-trial source TV upper | 1.72431348062e-11 |
| Nominal loaded nearest-bin mass lower | 0.783999968836 |
| Emitted-source good-event mass lower | 0.783999968819 |
| Joined source energy-error upper | 0.0116244643747 Ha |
| 45-trial conditional failure upper | 0.00467182318963 |
| Numerical emitted median bad mass (diagnostic) | -1.53120214166e-16 |
| Floating emitted-vs-nominal phase-TV diagnostic | 5.07333757751e-11 |
| Raw emitted marginal probability mass | 1.0000000001015115 |
| Raw median negative-roundoff mass | 2.22044604925e-16 |
| Modal saved folded-median word (diagnostic; unsampled) | 351 |
| Its saved decoded energy (diagnostic; unsampled) | -1.13341784474898 Ha |
| Actual inverse QFT vs independent FFT vector error (diagnostic) | 1.80254154915e-15 |
| Whole-output expanded primitive occurrences | 531,441,450 |

Displayed decimals are summaries. The authoritative inequality bounds and interval endpoints are the exact rational pairs in the [primary certificate](../../assets/generated/simulation/qubitization-h2-energy-20261120/primary/cases/h2-b10-r45/certificate.json).

The raw floating emitted law has marginal mass slightly above one and a tiny negative median-tail sum. Both are retained, along with the negative PMF roundoff. Its floating phase-TV diagnostic exceeds the ideal source-TV bound; the numerical backend has no error certificate. The source inequality applies to the declared ideal emitted gates, while the stored floating curves and their residuals remain diagnostics. A negative or rounded-zero tail sum establishes no physical zero-failure claim.

The saved study keeps three complete laws: the true supplied-H spectral law,
the nominal logical-loaded law, and the actual emitted-source law. Nominal
loading uses the stored logical RY/X angles and exact signed SELECT; any
unused-label mass contributes `+I` to the loaded residual. The original α and
classical c_I remain the decoder parameters. The emitted lowered block is
never Hermitian-eigensolved as a replacement for that nominal construction.

The assembled full controlled operator retains both diagonal control blocks,
both cross blocks and the scalar phase. Classical cache evaluation evolves those actual
blocks, including any numerical inactive-block residual. Actual inverse-QFT
primitives are checked against an independent complex Fourier answer. The
full phase/label/data tensor and every folded bin are retained without
probability renormalization.

For folded CDF F(z), the complete 45-trial median CDF is

$$
G(z)=\sum_{j=23}^{45}\binom{45}{j}F(z)^j[1-F(z)]^{45-j}.
$$

Adjacent differences give every final folded-word probability, with raw mass
and negative-roundoff diagnostics recorded. This deterministic calculation of
the distribution does not claim that 45 measured quantum trials ran.

Operator creation uses two separately bounded literal column stages. Each
evaluates the **same complete emitted controlled-walk body** on explicit
full-space basis columns: ordered columns 0…255 in `operator-part0` and
256…511 in `operator-part1`. Each result has all 512 output rows and 256
columns. These are numerical operator partitions, with no data-sector
projection and no assumption that an inactive control block is identity.

Authenticated part manifests, exact source digests, ordered column lists and
every saved complex value bind their reconstruction into the 512×512
`operator` artifact. Assembly places the two parts in their original column
order and preserves both control branches, cross blocks and scalar phase;
there is no phase fitting or entry replacement. The primary cache then uses
that authenticated assembled operator for classical evaluation. Each creator,
assembly, cache and verification process retains the unchanged
3,000,000,000-work-unit ceiling. Separate contexts do not reduce the quantum
source count or claim that the expanded controlled-walk trajectory executed.
The receipt summary below identifies actual completed stages.

| Bounded CPU stage | Child wall seconds | Child CPU seconds | Per-process work ceiling |
| --- | --- | --- | --- |
| operator_assembly | 13.6934 | 9.40052 | 3000000000 |
| operator_saved | 16.8695 | 11.6642 | 3000000000 |
| part0_creator | 10.593 | 7.17145 | 3000000000 |
| part0_saved | 13.534 | 8.34427 | 3000000000 |
| part1_creator | 10.5833 | 7.15804 | 3000000000 |
| part1_saved | 13.5519 | 8.35107 | 3000000000 |
| preflight | 17.0182 | 13.5826 | 3000000000 |
| primary_cache | 19.1655 | 16.5233 | 3000000000 |
| primary_saved | 21.5228 | 15.8172 | 3000000000 |
| scaling_generator | 36.6332 | 33.135 | 3000000000 |
| scaling_saved | 42.9383 | 37.6874 | 3000000000 |
| tests | 12.265 | 7.97483 | 3000000000 |

505 tests passed out of 505 collected; 0 skipped. The captured outcome and externally pinned receipt are retained in the evidence index.

## Complete source cost and generation limits

With actual primitive body costs C(P), C(S_c) and C(R_c),

$$
C(Q_c)=2C(P)+C(S_c)+C(R_c),
$$

$$
C_{\rm output}=R\{(2^b-1)C(Q_c)+C_F(b)+b+C_{\rm HF}
+2(n+q+b)\}.
$$

The final term counts reset and readout of every wire. Independent source
recount charges all repetitions, preparation/unprepare, controls, clocks,
inverse QFT and recovery. Stored definition sharing reduces neither quantum
calls nor coherent exposure.

| Primary structural quantity | Value |
|---|---:|
| Data / labels / clocks | 4 / 4 / 10 |
| Live source wires | 18 |
| Fresh complete trials / HF preparations | 45 / 45 |
| Controlled walks per trial / full output | 1023 / 46,035 |
| Largest individual power | 512 |
| Inverse QFTs | 45 |
| Phase / data-and-label readouts | 450 / 360 |
| All-wire reset events / readouts | 810 / 810 |
| HF X gates outside the walk | 90 |

Recovery folds 45 records and uses at most `R(R−1)/2` insertion comparisons
and shifts, followed by one interval cosine decode. Its actual synthetic
record comparison count is separate from that worst-case workload bound.
Walk exposure is not Hamiltonian evolution time or physical nanoseconds.
Original named T/T-dagger counts and rotation occurrences remain separate
source quantities. Actual native synthesis and the complete conditional
physical-runtime estimate appear below.

The generic [access constructor](../../src/qubitized_energy/access.py) accepts
explicit real Pauli inputs; the [controller](../../src/qubitized_energy/controller.py)
generates complete repeated-body trials. Their source caps are 12 data wires,
64 nonzero terms, 16 phase bits, 48 source wires, 100,000 primitives per
defined body and 10¹² expanded primitive occurrences. Unsupported input,
normalization, gap, overlap, perturbation or materialization requests refuse.

Bounded numerical checks have separate caps: full operators at most nine
wires/2¹⁸ complex entries, states at most twenty wires/2²⁰ entries, and
3,000,000,000 charged reference-work units per process. Source construction,
rational certificates and serialization CPU are disclosed outside that
numerical kernel proxy; it is not a measured whole-session FLOP count. The
controlled matrix cache is a classical technique and never enters the
quantum program as a dense or powered oracle.

| Profile | Data | Clock bits | Fresh trials | Expanded source occurrences | Recorded status |
| --- | --- | --- | --- | --- | --- |
| h2-b14-r45-source-only | 4 | 14 | 45 | 8,510,665,590 | Source/error/accounting generated; no numerical trial |
| h2-replica2-source-only | 8 | 11 | 75 | 8,349,637,950 | Source/error/accounting generated; no numerical trial |
| h2-replica3-source-only | 12 | 12 | 99 | — | Refused: AccessRefusal — emitted body exceeds one hundred thousand primitives |

The fourteen-bit fixed-H₂ profile has 22 source wires and targets 1 mHa. It
remains generation/error/accounting only, beyond the twenty-wire full-state
cap. Two and three noninteracting H₂ replicas request eight/twelve data wires,
b=11/12 and R=75/99. Their coefficients, preparation basis, normalization and
conditional weight/gap promises are recorded. These rows are not interacting
molecular-growth validation; an outer size cap does not promise that the
particular control decomposition fits its body cap.

## Native compilation and end-to-end surface-code baseline

The original source packet remains unchanged. The [resource generator](../../scripts/generate_h2_resources.py), [implementation](../../src/openquantum/h2_surface_resources.py) and [saved report](../../assets/generated/h2-surface-resources/report.json) add a separate, executed compilation and conditional physical model for the ten-bit, 45-trial example. They price the complete energy-output protocol, including loading, controls, Fourier gates, fresh resets, every readout and classical recovery.

### Actual Clifford+T words and their error

The source has **103,813,785 P/RY/RZ occurrences**, with 40 signed gate/angle cases and 19 distinct nonzero angle magnitudes. Qiskit 2.6.2's built-in Ross–Selinger compiler actually compiled those nineteen positive RZ magnitudes. Negative angles use literal adjoints; RY uses the chronological Clifford conjugation `Sdg, H, RZ, H, S`. The resulting complete output contains **13,114,245,870 T/T† occurrences**. Sharing a compiled word reduces classical compilation work while retaining every quantum occurrence.

For each emitted binary64 angle, the checker encloses the actual Clifford+T word and its recorded scalar using 90-decimal outward integer intervals, rational sine/cosine Taylor polynomials and explicit remainder bounds. It does not fit a phase or replace a nearly special angle by an exact multiple of π. The sum of all occurrence-weighted operator bounds gives

$$
\epsilon_{\rm synth,out}\le 2\sum_j N_j\epsilon_j
\le 1.6179796455\times10^{-5}<2.5\times10^{-4}.
$$

The known scalar in `P(θ)=exp(iθ/2) RZ(θ)` is retained explicitly in the [compiled OpenQASM](../../assets/generated/h2-surface-resources/native-workload.qasm) and exact phase ledger. The current body is already controlled internally and invoked unconditionally, so this remaining scalar is uniform for the complete trial. Further controlling a compiled body requires restoring its conditional scalar phase. The source reflector's observable `Z(control)` remains present.

The original 411,649,695 CX occurrences are priced on a restored line layout: a CX between positions a and b costs `1+6(|a−b|−1)` adjacent CX operations, including forward and reverse SWAP routing. This gives **13,617,029,475 adjacent CX operations** before the additional T-state transport/injection macros. The OpenQASM retains the original CX operands; the physical ledger prices that explicit routing rule.

### Frozen physical parameters and operational factory assumptions

The baseline keeps physical error `10⁻⁴`, gate/initialization/readout times `100/100/500 ns`, a `1,000 ns` code cycle, `10,000 ns` classical reaction time, threshold `0.01`, and memory/initialization prefactor `0.1`. Controller failure is `10⁻¹⁵` per charged decision. The supported code distances are odd integers from 3 through 49. Lattice-surgery and one serialized, just-in-time factory give a conservative reproducible baseline, rather than an optimized hardware design.

There are `4W−1=71` data/workspace patches for source width W=18; a distance-d patch uses `2d²−1` physical qubits. The macros charge whole-device exposure during active gates, idle periods, factory waits, initialization, decoded measurements, T-state routing and feedback. The physical fault model, QEC decoding and QDK factory-unit schedules are declared assumptions; no hardware calibration or hardware run establishes them here.

Raw magic states are explicit resources. Each pipeline attempt prepares 240 states with three parallel reset/H/physical-T broadcast batches and encoded injection, within the reserved factory footprint. Under independent reset bit-flip probability p and H/T Pauli-depolarizing probability p, their state is exactly a T/ZT mixture with

$$
q_{\rm raw}=\frac{1-(1-2p)(1-4p/3)^2}{2}
\approx2.3329777956\times10^{-4},\qquad p=10^{-4}.
$$

At d=19 this adds **49,300 ns and three controller decisions per pipeline attempt**. Two logical distillation rounds use sixteen parallel first-round units and one final unit. An exhaustive enumeration of all 32,768 fifteen-input Z-error patterns supplies exact acceptance and accepted-bad probabilities. The model then bounds factory patch-cycle, initialization and readout faults and conditions accepted-state error on acceptance. This operational bad-state/channel bound is stronger information than a generic state-infidelity estimate. Inter-round transport and internal factory/QEC decoding remain represented by the cited unit model.

Each T occurrence reserves at most seven complete pipeline attempts. The frozen one-percent rejection ceiling therefore gives whole-output unavailability at most `N_T·0.01⁷=0.0001311424587`. The worst-case schedule prepares **22,031,933,061,600 raw states**. It never treats discarded attempts or input states as free.

### Physical space, time and complete output confidence

The generator searched all 24 supported odd distances, retaining 69 applicable factory/physical points. Forty-eight satisfy the declared allocation and passed a real QDK 1.34.0 direct macro Trace estimate. The three space/time frontier points all use d=19 and exactly one factory:

| Physical qubits | Factory qubits | Charged pipeline ns | Worst-case quantum protocol days | Conditional whole-output failure upper |
| ---: | ---: | ---: | ---: | ---: |
| 296,331 | 245,140 | 543,300 | 1,647.900 | 0.00899982 |
| 423,227 | 372,036 | 505,300 | 1,607.525 | 0.00900063 |
| 431,158 | 379,967 | 467,300 | 1,567.150 | 0.00900018 |

![H₂ physical qubit/time frontier](../../assets/generated/h2-surface-resources/qubit-time-frontier.svg)

These large times reflect generic control lowering, restored line routing, serialized injection and reserved retries. They do not claim that qubitization is an optimized practical method for this small molecule. The [CSV](../../assets/generated/h2-surface-resources/physical-points.csv) and [exact ledgers](../../assets/generated/h2-surface-resources/physical-points.json) retain all applicable points, including those that fail an allocation.

The new allocation reserves 0.00025 each for synthesis output TV, data memory/initialization/readout, accepted-state quality and factory unavailability; 0.0042 for quantum controller faults; and 0.00005 for classical recovery. It leaves the physical parameters unchanged. Together with the source failure bound, the allocations sum to **0.009921823189630354**, below the requested 0.01.

For the first frontier point, the computed data memory/initialization/readout bound is approximately `1.01225×10⁻⁵`, accepted-state quality is `2.56656×10⁻⁶`, and **4,117,979,480,246** controller decisions contribute `0.004117979480246`. Adding the computed source, synthesis, quantum-fault and availability bounds, plus the stated classical-recovery allowance, gives **0.0089998139851** as an outward rounded conditional whole-output failure upper. The source energy-error bound remains **0.0116244643747 Ha**, within 0.02 Ha; synthesis and physical faults enter output probability, rather than silently enlarging the molecular input boundary.

The classical recovery allowance is an explicit assumption. Separately, a deterministic reverse-sorted 45-record fixture executed recovery with 990 comparisons and shifts, retained all 810 wire bits and discarded no records; the observed CPU wall time was **0.07656 seconds**. This timing is not a physical worst-case bound or a measured quantum sample.

### Scaling with the supplied problem

For n data qubits, L explicit Pauli terms, q=ceil(log₂L) labels, b phase bits and R fresh trials, the source width is `W=n+q+b`. The implemented constructor exposes actual loading, selection, reflection and Fourier body costs, so the complete primitive count follows the source-cost formula above. Its walk count is `R(2ᵇ−1)`. Resolving energy to ε requires `2ᵇ=O(α/ε)` under the stated loading/gap/overlap premises; suppressing median failure to δ uses `R=O(log(1/δ)/(p_good−1/2)²)`.

If the constructed walk has N_rot rotation occurrences, the generator must choose synthesis error from the complete occurrence count. Ross–Selinger word length scales as `O(log(N_rot/ε_synth,out))`; it is not a fixed T cost per rotation. Restored line routing adds at most a factor linear in W to each source CX. The serialized T injection/routing cost also depends on the actual operand position, so aggregate T counts alone do not determine runtime.

For a fixed accepted factory, the implemented physical scaling is explicit:

$$
Q_{\rm phys}=(4W-1)(2d^2-1)+Q_F(d),\qquad
\tau_{\rm quantum}=\sum_m N_m\,t_m(d,F,k).
$$

Here the macro counts N_m retain operands, resets, readout and feedback; k is the retry cap needed for `N_T·0.01ᵏ≤ε_available`. Data exposure scales with `(4W−1)·ceil(τ_quantum/τ_cycle)` and logical error per patch-cycle `0.1(10⁻⁴/0.01)^((d+1)/2)`. The chosen distance must satisfy the complete volume-dependent bound. Thus scaling depends on n, L, α, target accuracy, ground overlap, the control decomposition and factory schedule. The separate noninteracting replica profiles supply bounded source-generation examples, not universal interacting-molecule scaling evidence. The current native synthesis/physical table is for the authenticated fixed H₂ case; new inputs need their own source certificate and compiled words.

### Reproduction and references

With the recorded Qiskit 2.6.2 and QDK 1.34.0 dependencies, run `python scripts/generate_h2_resources.py` to replay the captured words and enumerate the bounded physical catalogue; `--compile-words` instead performs new native one-qubit compilation. `python scripts/generate_h2_resources.py --verify-saved` independently checks current source/certificate pins, interval word certificates, operational factory arithmetic, physical ledgers and artifact hashes without new native calls. Optional `python scripts/verify_h2_native_qasm.py` uses `openqasm3[parser]` to check syntax, repeated-body gate counts, exact scalar bookkeeping and all 810 distinct readout destinations.

The native-word capture exited successfully in **1.11743 seconds**. The final catalogue generation exited successfully in **6.79664 seconds**, under separate 240-second CPU and 300-second wall limits. Installed Python executable, package source/backend hashes, commands and streams are retained in the [artifact bundle](../../assets/generated/h2-surface-resources/README.md). Qiskit is Apache-2.0; QDK is MIT. Package-file hashes establish the executed installation; an unrelated QDK source commit is not asserted as wheel-build provenance.

The method follows [Ross and Selinger's rotation synthesis](https://arxiv.org/abs/1403.2975), [Beverland et al.'s resource-estimation framework](https://arxiv.org/abs/2211.07629), [Bravyi and Kitaev's noisy-ancilla distillation](https://arxiv.org/abs/quant-ph/0403025), and [Litinski's lattice-surgery layouts](https://arxiv.org/abs/1808.02892). The used implementations are [Qiskit's compiler wrapper](https://github.com/Qiskit/qiskit/blob/2.6.2/qiskit/synthesis/discrete_basis/ross_selinger.py) and [Microsoft QDK](https://github.com/microsoft/qdk). Complete bibliography records accompany the bundle.


The earlier equal-0.001 allocation proposal remains historical evidence. Its
controller-budget refusal does not establish that every allocation of the
same total 0.01 target is impossible. This analysis uses a separately declared
allocation while retaining the original physical parameters. Comparisons
with other algorithms must freeze the same supplied Hamiltonian, accuracy,
success, preparation and full-workload boundary.

The original MIT source includes the
[input/profile module](../../src/qubitized_energy/model.py), access, primitive
lowering, controller, certificate, reference and resource modules. The original
NumPy/SciPy numerical checks and their raw residuals retain the scopes
described above {cite:p}`qhe_qiskit,qhe_numpy,qhe_scipy`. The
[immutable original study](qubitization-h2-energy.md) and its evidence index
remain available. Rational interval checks are executable certificates, not
Lean/Rocq mechanized proofs or universal floating-backend guarantees.

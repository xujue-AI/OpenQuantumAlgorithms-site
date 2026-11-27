---
title: "Ground-energy output with retained Pauli-access QPE"
description: "Actual retained-target circuits, full median/min output laws and a whole-workload approximation budget."
downloads:
  - file: ../../notebooks/hamiltonian_qpe_full_output.ipynb
    title: "Full retained-target output reader and replay"
  - file: ../../assets/generated/hamiltonian-qpe-full-output-20261118/README.md
    title: "Reproducible full Hamiltonian-QPE packet"
  - file: ../../assets/generated/hamiltonian-qpe-full-output-20261118/reports/h2-r33/complete-workload.qasm
    title: "Complete six-bit H2 source"
  - file: ../../notebooks/energy_estimation_pauli_ground_output.ipynb
    title: "Executable ground-output notebook"
  - file: ../../assets/generated/pauli-ground-output-phase/retained-group-phase.qasm
    title: "Phase-preserving defined-round H2 instrument"
  - file: ../../assets/generated/pauli-ground-output-phase/retained-group-flat-phase.qasm
    title: "Complete flattened phase-preserving H2 instrument"
---

## Motivation and intuition

A single [Pauli-access energy sample](pauli-access.md) need not select the
ground energy. Preparing the same input repeatedly changes the probability
of reaching the ground component, while repeating phase measurements on one
**retained target** suppresses readout outliers conditional on that component.
The two repetitions solve different problems. A median within each retained
group, followed by the minimum across independent groups, supplies a complete
classical ground-energy output {cite:p}`energy_molecular_qpe_2005,prim_qpe_1998`.

Product formulas introduce another distinction: the actual circuit measures
an approximate unitary. Its ground weight cannot simply replace a preparation
promise for the true Hamiltonian. This implementation instead bounds the
difference between the entire approximate and exact output laws, charging
every controlled base access.

:::{note} Executed and conditional scope

The bounded example uses the stored four-spin-orbital H₂ Hamiltonian, actual
Hartree–Fock X preparation, Pauli-controlled evolution, clock resets/readouts
and classical median/min decoding. A seeded seven-wire trajectory executes
the chosen nine-round workload. Small complete joint circuits and actual
reset instruments are compared with independent spectral laws, including a
fresh-target negative. The full default 27-bit joint record space is not
exhaustively simulated. Confidence is conditional on the stated true-H overlap
and ideal analytic-angle gates; physical/synthesis confidence and a reproduced
formal proof remain unavailable.

:::

## Fundamental model and output

The input is an explicit normalized real Pauli coefficient list
$H=\sum_j c_jP_j$. We reuse the original termwise controlled construction:
X/Y basis changes, CX parity accumulation, a controlled central rotation,
and full uncomputation. Identity and energy-shift phases remain on the phase
control. No dense evolution matrix or ground eigenvector is appended as a
quantum gate {cite:p}`sim_trotter_error_2021`.

Write $c_I$ for the identity coefficient and admit a bound
$\beta\ge\sum_{P_j\ne I}|c_j|$. The fixed source uses an outward-rounded
binary64 bound, interpreted exactly as a dyadic rational. With the intended
origin $E_s=c_I-2\beta$ and $W=4\beta$, the usual encoding is

$$U=e^{2\pi i(H-E_sI)/W},\qquad E=E_s+W\phi.$$

The true spectrum has phases in $[1/4,3/4]$. A product formula constructs an
approximation $V$ to this base access; its controlled form retains the whole
relative phase. Each $U^{2^j}$ slot is implemented as $2^j$ **literal base
calls**, not as a free longer-time oracle. One $m$-bit round therefore uses
$2^m-1$ calls and an inverse QFT.

Within a group, prepare the data once, then perform $R$ odd rounds on those
same data. Reset the $m$ clocks before each round and store its output in a
distinct classical-bit segment. Across $K$ groups, initialize and prepare
the data independently. The result is the minimum of the $K$ group medians,
decoded into energy. Measuring/repreparing the data between the $R$ rounds
would change this protocol.

## Confidence and coherent approximation

For an exact-H eigencomponent, the usual two-neighbour-bin QPE event has
probability at least $8/\pi^2$. We use the conservative exact rational
$p_0=4/5$ to calculate

$$b_R=\sum_{j=(R+1)/2}^{R}{R\choose j}(1-p_0)^j p_0^{R-j}.$$

If the prepared state has total true-H ground-space weight at least $w>0$,
the exact-access median/min protocol fails its energy interval
$|\widehat E-E_0|\le W/2^m$ with probability at most

$$F_{\rm exact}\le(1-w)^K+K b_R.$$

This follows from the spectral mixture of conditionally independent round
laws on each retained eigencomponent. Repreparing the target instead produces
products of mixed marginals. They are different joint distributions.

Let $\|V-U\|\le\eta$ include the ideal analytic-angle product-formula and
time/energy-shift normalization bounds.
The controlled difference has the same bound, and the entire workload has
$Q=KR(2^m-1)$ such calls. Replacing these calls one at a time changes the
final classical-event probability by at most $Q\eta$: each intermediate
reset/measurement channel contracts trace distance. Consequently,

$$\boxed{F_{\rm ideal\ angles}\le(1-w)^K+K b_R+
KR(2^m-1)\eta+KR\eta_{\rm QFT}.}$$

Here $\eta$ includes the product-formula bound and the small time/energy-shift
normalization error. An exact rational Machin arctangent interval encloses
$\pi$; known binary64 time/shift differences bound that encoding contribution.
The $m-d$ iQFT controlled-phase parameters at distance $d$ each have an error
bounded by $|\pi_{\rm float}-\pi|/2^d$. Their sum supplies
$\eta_{\rm QFT}$ per round. The recorded energy tolerance also includes the
maximum binary64 classical-decoding error over the bounded word grid.
These normalization bounds do not certify later primitive-lowering angle
arithmetic, hardware rotations or synthesis.

The implementation allocates one third of the requested failure budget each
to missed ground groups, median failures and the combined coherent
contribution. It chooses $K$ and odd $R$, then the product-formula step count
$r$. Overlap powers and binomial tails use exact rational arithmetic.
The existing upward-rounded commutator coefficient gives the remaining
$1/r$ or $1/r^2$ bound. The exported exact fractions are hexadecimal
numerator/denominator strings, avoiding a decimal serialization limit.

This argument does **not** transfer an approximate-U eigenvector weight to
the true-H ground state. A supplied ground-gap lower bound $g$ is optional:
$2W/2^m<g$ records whether the energy intervals resolve that gap. It does not
improve the failure bound. The coarse H₂ example does not resolve its gap.
The output is an energy estimate, not a prepared or certified ground state.

Floating gate-angle/channel errors beyond the ideal analytic-angle model,
incoming coefficient aggregation, synthesis and physical faults are excluded
from this confidence statement. The numerical tests below check actual
binary64 circuits on fixed instances; they do not turn those exclusions into
uniform certificates.

## Small circuits and independent checks

The H₂ input is the same pinned neutral molecule at 0.735 Å in STO-3G used by
the [Pauli-access companion](pauli-access.md). Its 15 stored electronic Pauli
coefficients and separate nuclear repulsion come from Qiskit Nature tag 0.7.2,
commit `d86d4a0306f8f4af8918c9eb9e3eae4622192f45`, under Apache-2.0
{cite:p}`energy_pauli_fixture`. No SCF, integral computation or fermion mapping
is rerun. HF `|0101⟩` is constructed by two X gates. The bounded reference uses
the full four-wire Hamiltonian, without silently restricting a particle sector.

This original diagram is the small **three-round, two-clock-bit** reset
instrument. Every QPE box has a complete primitive gate definition in the
[small QASM](../../assets/generated/pauli-ground-output-phase/small-recycled-group-phase.qasm).
It illustrates the actual source with $r=1$, rather than the separately chosen
default accuracy budget.

![Actual compact H2 retained-target resets, defined Pauli QPE rounds and distinct readout records](../../assets/generated/pauli-ground-output/small-recycled-group.svg)

The following primitive illustration shows every gate in a two-wire
controlled access for $H=-Z-X/8$. It is an access-construction illustration,
not the full molecular workload. The [literal source](../../assets/generated/pauli-ground-output-phase/literal-small-access-phase.qasm)
retains all angles and the coherent energy-shift phase.

![Every lowered primitive of a small controlled Pauli access](../../assets/generated/pauli-ground-output/literal-small-access.svg)

The independent reference constructs Pauli matrix factors analytically, then
uses the normal-unitary Schur spectral law. It calculates **all median/min
output probabilities**, rather than checking only a mean or a ground overlap.
Small ten-wire deferred circuits and six-live-wire reset instruments retain
all 64 three-round records. Compact and fully expanded sources are compared
on small reset instruments, including mixed initial states. An actual
fresh-target reset negative agrees with products of mixed marginals and
differs from the retained law.

Access and round lowering explicitly disable an initially-zero assumption
for borrowed data. Separate full controlled operators and a complete 32-by-32
QPE-round operator are checked on every clock/data basis input and on complex
superpositions, without fitting away a global phase. These are bounded
coherent checks, not an all-size compiler or synthesis certificate.

For the preserved coarse H₂ example, the supplied promises are $w=0.98$ and $g=0.5$ Ha.
The bounded numerical reference reports overlap about 0.9875597344 and gap
about 0.6009359572 Ha; these numerical values are not formal certificates.
The chosen parameters are $m=3$, $K=1$, $R=9$, $r=6$ and order two:

| Quantity | Recorded value |
|---|---|
| Ideal energy-grid tolerance | 0.9472465746 Ha |
| No-ground-group bound | 0.0200000000 |
| Median-tail bound | 0.0195814400 |
| Whole-output evolution bound | 0.0280206950 |
| Total conditional ideal-angle failure bound | 0.0676021350 |
| Independent approximate-circuit output success within the tolerance | 0.9875252871 |
| Seeded gate/projection estimate | −1.0378255607 Ha |
| Independent true-H ground energy | −1.1373060358 Ha |

The seed is 20261118. The seven-wire sampler evolves actual gates, projects
measured clocks, resets their known measured values and retains the target.
It does not draw from the spectral reference. This coarse example is not a
chemical-accuracy or quantum-advantage result.

## End-to-end space/time accounting

The [phase-preserving default source](../../assets/generated/pauli-ground-output-phase/retained-group-phase.qasm)
includes 31 resets, two preparation X gates, 27 phase readouts and 63 controlled
base accesses. Its exact source expansion has 103,974 operations, including
46,953 CX and 20,619 unsynthesized RZ rotations. The conservative whole-group
serial dependency-depth bound is 72,852. All rejected/outlier readouts are
retained; the ledger does not charge only successful outcomes.

Compact QASM defines one complete primitive round and calls it $R$ times.
Reset and readout stay outside that unitary definition. The ledger expands
the actual round counts mathematically and includes every source call. A full
primitive expansion is separately bounded by 500,000 operations; larger
compact exports do not claim a materialized expansion or a large simulation.

Each compact round definition explicitly retains its scalar phase with
OpenQASM 3's `gphase` {cite:p}`szegedy_openqasm3_gphase`; the [flattened companion](../../assets/generated/pauli-ground-output-phase/retained-group-flat-phase.qasm)
retains the composed phase across all nine calls. The pinned stock Qiskit
exporter omitted this scalar inside the legacy custom definition. The
[original packet](../../assets/generated/pauli-ground-output/README.md)
is preserved for provenance; corrected downloads have a separate
[source correspondence record](../../assets/generated/pauli-ground-output-phase/phase-correspondence.json).
The scalar omission left the measured output law and logical counts unchanged,
but those legacy exports did not specify the full phase for later coherent
control. Bounded tests consume the corrected literal definition and compare
complete complex operators, including repeated controlled reuse, without
aligning away a phase. No optional QASM importer round trip is claimed.

Recycled live width is $n+m$, while deferred clocks use $n+Rm$. Independent
groups run serially, so peak width is reused but preparation, resets,
readout and elapsed work multiply by $K$. With Pauli supports $s_j$, primitive
work scales as

$$O\!\left(KR[(2^m-1)r\sum_j s_j+m^2]+Kn\right).$$

Classical decoding sorts $R$ integers per group and takes a minimum, costing
$O(KR\log R)$. The requested absolute error requires $2^m\ge W(n)/\epsilon$;
$m$ is not held fixed when the energy width grows. The whole evolution budget
also depends on $Q\eta(r)$, and a shrinking overlap may require increasing $K$.

Classical setup also reads the explicit Pauli list, constructs commutator
bounds, encloses $\pi$ with 54 rational series terms and scans $2^m$ words for
the decoder-roundoff bound. The nested Pauli bound uses $O(nL^3)$ work for at
most 64 nonidentity terms; the conservative fallback uses $O(nL^2)$. These are
separate from quantum gate counts. Recorded artifact-generation time includes
construction, reference checks and plotting; it is not quantum elapsed time.

The [generated size ledger](../../assets/generated/pauli-ground-output/scaling.csv)
uses $n=1,2,4,8$ independent $-Z-X/8$ spins with a common 1 Ha absolute target,
0.1 failure target, promised overlap $0.99^n$ and gap lower bound 2 Ha.
The model is analytically solvable and classically easy. Each row constructs
actual defined-round source; larger states and physical estimates are
unexecuted. The eight-spin source charges 1,497,886 expanded operations with
14 live logical wires. Its primitive expansion is not materialized.

![Actual generated logical width and complete source workload at matched ideal error and failure targets](../../assets/generated/pauli-ground-output/scaling.svg)

**The original complete-instrument packet supplies no surface-code estimate; the separate source-matched conditional study below evaluates its resource requests.**
The frozen surface-code baseline remains unchanged. Its existing one-shot
Pauli report cannot be multiplied into a certified hardware output: the new
workload needs reset/initialization, all repeats/readouts, concrete coherent
synthesis, routed scheduling, factories and physical-fault allocations at the
same energy task. SCF/mapping, controller/communication and classical
compilation costs remain outside the supplied-Hamiltonian model.

```{include} ../../fragments/resources/20261125/qpe-energy-pauli-ground-output.md
```

## Reproducibility, formalization and limits
The original MIT code uses locked Python 3.12, Qiskit 2.6.2 (Apache-2.0) and
NumPy/SciPy. Exact source hashes, environment versions, seed, parameters,
output hashes and executed/unexecuted flags are in the
[packet](../../assets/generated/pauli-ground-output/README.md).
The [phase companion](../../assets/generated/pauli-ground-output-phase/README.md)
authenticates that original packet, checks its frozen mathematical sources,
recreates its legacy QASM bytes and verifies exact corrected-source
correspondence. It performs no new native synthesis, physical estimation or
full default simulation. Its independent manifest pins are:

- Original packet: `e5bb51a61a8986852170c9493e35ed71c0de2ea926b80793a4be006e20b1ab93`.
- Phase companion: `2ca2e7ce0d43b40841d01308561d033ed7b822269665b516dc8f130d68f6091e`.

The [notebook](../../notebooks/energy_estimation_pauli_ground_output.ipynb)
contains the bounded construction and checks; notebook execution is an
independent publication gate. No Lean or other mechanized theorem has been
reproduced for this protocol.

```bash
python scripts/generate_energy_estimation_pauli_ground_output.py --output-dir artifacts/pauli-ground-replay
pytest tests/test_energy_estimation_pauli_ground_output.py tests/test_energy_estimation_pauli_ground_export.py
python scripts/verify_pauli_ground_output_phase.py \
  --original assets/generated/pauli-ground-output \
  --original-manifest-sha256 e5bb51a61a8986852170c9493e35ed71c0de2ea926b80793a4be006e20b1ab93 \
  --bundle assets/generated/pauli-ground-output-phase \
  --manifest-sha256 2ca2e7ce0d43b40841d01308561d033ed7b822269665b516dc8f130d68f6091e
python scripts/generate_energy_estimation_pauli_ground_output.py --synthetic-spins 8 \
  --phase-bits 6 --no-sim --no-scaling --output-dir artifacts/pauli-ground-n8
```

Outputs must be fresh directories. Complete statevectors stop at 12 wires,
dense references at six data wires, reset-channel checks at six live wires,
and joint tables at 4,096 records. Sequential sampling stops at ten live wires,
128 rounds and 250,000 primitive applications. Generator limits and simulator
limits are separate; accepting circuit parameters does not promise affordable
simulation or physical realization.

Compact export validates at most 31 calls to one literal round and supports
up to 256 source wires without expanding all calls. Full primitive expansion
retains the 500,000-operation cap; its phase-safe literal exporter separately
supports at most 128 wires. Neither bound promises a large statevector check.

(pauli-ground-output-full-task)=
## Complete six-bit retained-target output

The preserved nine-round example above is a coarse circuit and confidence
study with its original packet and phase companion. The new companion keeps
the same actual H₂ Hartree–Fock preparation and Pauli-controlled access while
completing the separately declared **six-bit, 41-round, two-group** task. The
new source, arithmetic certificates and output records have their own hashes;
they do not rewrite or renew the historical packets.

An efficiently prepared input must have a useful true-ground component
{cite:p}`energy_eigenvalues_1999`. HF preparation is an explicit, inexpensive
input for this fixed H₂ example, not a general eigenstate loader. Molecular
phase estimation motivates the application context
{cite:p}`energy_molecular_qpe_2005`; the four-wire STO-3G model is classically
easy and establishes no molecular advantage.

### Actual preparation, access and recovery

The fixed input uses the 15 stored electronic Pauli coefficients and separate
nuclear repulsion from the exact Qiskit Nature snapshot
`d86d4a0306f8f4af8918c9eb9e3eae4622192f45`
{cite:p}`energy_pauli_fixture`. The cached tutorial computation records
Qiskit Nature 0.6.0, Python 3.9.16 and April 6, 2023. This implementation
reruns no SCF, integral calculation or fermion mapping. It uses the full
four-wire Hamiltonian; no particle-sector projection is used in the reference.

For each of two groups, reset all four data wires and apply X on q0 and q2,
giving HF `|0101⟩`. Perform 41 six-clock QPE rounds on those same retained
data, resetting and measuring the clocks each round. Each word has a distinct
six-bit segment. A group median suppresses phase-word outliers; a second
independent preparation improves ground selection.

The source uses a 33-step symmetric Pauli product formula. Each term contains
actual X/Y basis changes, a CX parity ladder, a decomposed controlled central
rotation and full uncomputation. Identity and energy-shift phases remain on
the control. Every power slot repeats the whole base access literally.
The [complete QASM](../../assets/generated/hamiltonian-qpe-full-output-20261118/reports/h2-r33/complete-workload.qasm)
defines these gates and all 82 QPE rounds; it contains no dense evolution or
ground-eigenvector gate.

The fixed decoder uses the admitted outward-rounded binary64 bound
$\beta\ge\sum_{P_j\ne I}|c_j|$, interpreted exactly as a dyadic rational.
Its intended origin is the exact difference $E_s=c_I-2\beta$ and its
positive slope is $W=4\beta$. Decode both group medians as
$E_s+Wy/64$ and take the minimum energy. The same shared rule uses phase
MAX for [the two-spin companion](../qft-qpe/hamiltonian-access.md), whose slope
is negative. The source's rounded binary64 shift differs slightly from the
intended origin; its contribution is charged to access normalization.

### Complete nominal law and saved result

For the source unitary's eigencomponent j, let $P_j(y)$ be its one-round word
law and $w_j$ the actual preparation weight. A retained group has
$\sum_jw_j\prod_rP_j(y_r)$, whereas fresh targets give a product of mixed
marginals. With $F_j(y)=\sum_{z\le y}P_j(z)$, the 41-word median CDF is

$$G(y)=\sum_jw_j\sum_{\ell=21}^{41}{41\choose\ell}
F_j(y)^\ell[1-F_j(y)]^{41-\ell}.$$

The two-group phase-MIN output CDF is $1-[1-G(y)]^2$. This includes all
rounds and groups while evaluating only the 64 possible final words. The
$2^{492}$ raw transcript space is not exhaustively enumerated.

| Fixed full H₂ study | Saved value |
| --- | ---: |
| Phase bits / retained rounds / independent groups | 6 / 41 / 2 |
| Product-formula order / steps | 2 / 33 |
| Group median words, seed `20261118` | 23, 23 |
| Decoded energy | −1.1562313825 Ha |
| Independent true-H ground energy | −1.1373060358 Ha |
| Grid plus decoder-roundoff ceiling | 0.11840582182610393 Ha |
| Computed nominal output failure mass | $1.5479271\times10^{-4}$ |
| Conditional source-level failure upper bound | 0.0763736456 |

The saved CPU sampler consumes source-derived Kraus maps, projects each
selected word and retains the conditional target coherences. It does not
sample a latent eigenstate first or reprepare the target between words.
The independent spectral reference checks each complete 41-word record and
its final conditional density. The observed nominal failure mass is a
numerical law evaluation, not a hardware-confidence experiment.

This energy grid is not chemical accuracy: for $W=7.5779725969$ Ha, a 1 mHa
grid requires at least 13 phase bits. An exact-rational interval audit of the
fixed full Hamiltonian verifies HF overlap above the preserved $w=0.98$
promise and a unique ground gap above $g=0.5$ Ha. No fresh chemical input is
certified by that audit. The present intervals resolve the supplied gap
($2\epsilon<g$), but the gap is not used to improve the failure bound and
the output is not a prepared or certified ground state.

### Full confidence and source arithmetic

Theorem 11 of {cite:p}`prim_amplitude_2002` bounds the two-neighbour phase
event by at least $8/\pi^2$ for $M>2$; use the conservative exact rational
$p_0=4/5$. Define the odd-round majority tail $b_R$ as
above. With true-H ground weight at least w, the exact-access failure is
bounded by $(1-w)^K+Kb_R$.

The workload has $Q=KR(2^m-1)=5166$ controlled base calls. Replacing these
calls one at a time, across the intervening reset/measurement channels, adds
at most $Q\eta$ to a final-event probability; all $KR=82$ Fourier rounds add
$KR\eta_F$. This compares with the true-H task and does not substitute an
approximate-unitary eigenvector weight for the true-H overlap.

For the fixed source, the local certificates combine the commutator-based
order-two bound {cite:p}`sim_trotter_error_2021`, time/shift normalization,
all signed primitive parameter values and full Fourier arithmetic. They give
$\eta\le1.4703237549480672\times10^{-5}$ per controlled base. The full
conditional ceiling is approximately

$$0.0004+0.0000167204+0.0759569252+4.0483\times10^{-14}
=0.0763736456.$$

This concerns the fixed input and nominal gates with the audited source
arithmetic. Unexecuted synthesis, physical and controller allocations are
not zero-error hardware claims. The proposed total 0.1 budget reserves 0.01
for synthesis and 0.01 for physical faults; actual words, schedules, factories,
reset/readout errors and idle/controller latency must close those budgets.

### Complete source resources and n-dependent scaling

The [source ledger](../../assets/generated/hamiltonian-qpe-full-output-20261118/reports/h2-r33/program.json)
charges the whole instrument, including unsuccessful/outlier words:

| Full source resource | Count |
| --- | ---: |
| Controlled base / literal product-step calls | 5,166 / 170,478 |
| Inverse QFTs | 82 |
| Data resets / clock resets / phase measurements | 8 / 492 / 492 |
| HF preparation X gates | 4 |
| H / S / SDG | 10,911,576 / 2,727,648 / 2,727,648 |
| CX | 21,142,470 |
| Unsynthesized RZ / explicit P | 9,205,812 / 14,022 |
| Total primitive operations | 46,730,172 |
| Peak quantum wires / stored classical bits | 10 / 492 |

The total is $1{,}415{,}484r+19{,}200$ for this fixed layout. P remains
explicit; a later P-to-RZ lowering must retain its scalar phase
{cite:p}`szegedy_openqasm3_gphase`. Counts are exact source expansions, not
T counts or elapsed quantum cycles. A serial primitive-depth ceiling uses
the full operation total; it is not routed scheduling.

For a supplied n-wire Pauli list with supports $s_j$, explicit preparation
cost $C_{\rm prep}(n)$, m clock bits, R rounds and K serial groups, quantum
work scales as

$$O\!\left(KR[(2^m-1)r\sum_js_j+m^2]+KC_{\rm prep}(n)\right),$$

with $n+m$ recycled live wires, $KRm$ recorded bits and all $Kn+KRm$ resets
and $KRm$ readouts included. Sorting R words per group and reducing the K
medians costs $O(KR\log R)$. Input reading and commutator/normalization
analysis are separate classical work.

At fixed absolute error, $m$ must grow with $W(n)/\epsilon$. A shrinking
true-ground overlap changes K; median and coherent-error targets change R
and r. The parameterized generator admits explicit normalized Pauli inputs
and primitive preparations within declared size limits. General actual-source
phase windows, preparation overlap and roundoff still require their own
certificates; the fixed H₂ certificate does not certify arbitrary n.

### Verification, reproducibility and pending fault tolerance

The [companion notebook](../../notebooks/hamiltonian_qpe_full_output.ipynb)
authenticates the frozen packet and provides bounded cached-matrix replay.
Its five-cell draft has unexecuted outputs; kernel execution is a later gate.
The source-built primitive step and six-bit Fourier matrix are cached, then
classical powers and Kraus maps replay all 82 rounds. This is not execution
of the literal 46.7 million gates, and no matrix is inserted as an algorithm
gate. Source generation, primitive expansion and dense simulation limits
remain separate.

The saved study uses locked Python 3.12.14, Qiskit 2.6.2, NumPy 2.5.4 and
SciPy 1.18.1. Exact signed gates, source hashes, arithmetic joins and
independent record/density checks accompany the new packet. The old
`pauli-ground-output` and phase-companion files and their original execution
flags remain preserved.

The [portable certificate replay](../../assets/generated/hamiltonian-qpe-full-output-20261118/code/replay_certificates.py)
regenerates four fixed-model certificates through adapters to the archived
original programs. Only the fixed-contract reference uses NumPy, at dimension
16; the other certificate computations use standard-library exact rationals.
The recorded certificate replay preserves angle, source-correspondence and
overlap certificate bytes exactly, and the fixed-contract dictionary agrees
except for its measured `elapsed_seconds`. The corrected v3 study remains
scientific provenance; the notebook authenticates final public report bytes
including the added numerical-reference acceptance fields.

**The captured-source/phase companion supplies no new surface-code estimate or Lean proof; the separate conditional resource increment below has its own scope.** The frozen
surface-code baseline is unchanged; the one-shot or nine-round reports are
not multiplied into a certified full hardware output. Native synthesis and
physical pricing have not executed. Formalization, notebook kernels,
complete book/site checks and deployment remain pending.
